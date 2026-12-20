"""Send every rule case over the air, unattended, and record who heard it.

  python3 bench/rules/run_all.py --actor PORT --receiver PORT --witness PORT --output RUN.jsonl
                                 [--only vendor|ble|wifi] [--all] [--channel N] [--sweep]

actor     the Skinwalker handheld, its own firmware: START,<profile>,SINGLE and STOP over USB.
receiver  Lookout with bench/rules/lookout-ce063c2.patch: LW/LB lines after each pass.
          With --sweep, the image with lookout-ce063c2-sweep.patch instead: Lookout's scan as
          shipped (every channel, Nodes setting as stored), plus the same lines and an LSCAN
          line per pass.
witness   the XIAO witness: per case, frames from the case's address that satisfy the rule.

--channel N or --sweep runs the Wi-Fi cases only (vendor prefixes on Wi-Fi and Wi-Fi names),
all of them: the handheld sends each on channel N (START,<profile>,12 MIN,N: on until STOP),
the witness listens on N. A channel other than 1 needs --sweep (the pinned receiver stays on 1).
Records carry the channel and receiver mode, so runs on several channels share one --output.

A case passes when, after its START, the witness counted at least one more frame that
satisfies the rule and Lookout listed the case's address with the expected label, tier and
alert flag. A case not passed in its window is stopped, and tried once more after the rest.
By default only rules whose RULES.csv evidence is still "Desk rule check only"; --all for
every case in cases.csv. One JSON line per attempt. Run again with the same --output to
resume: cases already passed or tried twice are skipped. Fold results in with fold.py.
"""
import argparse
import csv
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from gen_cases import TIERS  # noqa: E402

WINDOW = 20.0        # Single: 15 s on, then a pass that was under way gets to publish.
SETTLE = 0.5         # After STOP, before the next START.
TYPICAL = {"wifi": 5.0, "ble": 7.0}   # Seconds per case that passes, for the estimate only.
# Sweep mode. Lookout at f4bc4f8 scans every channel in this order, one driver scan each
# (Skateboard platform/esp32-c5/wifi_scan.h at its pin), and publishes at the end of the pass.
# A full pass took 11.0 to 11.6 s on boards with Nodes off (Lookout's notes; the scenario
# bench's median 11.6 s). A case is heard at the end of the first pass that visits its channel
# while it is on: at most two passes after START. The window allows two and a half.
SWEEP_ORDER = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108,
               112, 116, 120, 124, 128, 132, 136, 140, 144, 149, 153, 157, 161, 165)
SWEEP_S = 12.0
SWEEP_WINDOW = 2.5 * SWEEP_S
# The handheld's channels (src/bench_start.h, fixtureChannelAllowed), under country US.
CHANNELS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 36, 40, 44, 48, 149, 153, 157, 161, 165)


def load_cases(path=HERE / "cases.csv"):
    raw = Path(path).read_bytes()
    return list(csv.DictReader(raw.decode().splitlines())), hashlib.sha256(raw).hexdigest()


def desk_only(rules_path=ROOT / "RULES.csv"):
    with open(rules_path, newline="") as source:
        return {(r["rule_group"], r["match_evidence"]) for r in csv.DictReader(source)
                if r["controlled_board_evidence"].startswith("Desk rule check only")}


def select(cases, only=None, everything=False, rules_path=ROOT / "RULES.csv", wifi=False):
    """wifi: every case sent on Wi-Fi (the channel runs), desk check or not."""
    wanted = None if everything or wifi else desk_only(rules_path)
    return [c for c in cases if (only is None or c["kind"] == only)
            and (not wifi or c["radio"] == "wifi")
            and (wanted is None or (c["rule_group"], c["match_evidence"]) in wanted)]


def sample(chosen, vendors):
    """Every Wi-Fi name case plus `vendors` vendor-prefix cases spread evenly through the list.
    The rules themselves were proven on channel 1; another channel asks only whether Lookout
    hears a network there, which does not change from rule to rule."""
    names = [c for c in chosen if c["kind"] != "vendor"]
    pool = [c for c in chosen if c["kind"] == "vendor"]
    if vendors >= len(pool):
        return chosen
    step = len(pool) / vendors
    keep = {id(pool[int(i * step)]) for i in range(vendors)}
    return [c for c in chosen if c["kind"] != "vendor" or id(c) in keep]


def sweep_typical(channel):
    """Seconds from START to Lookout's line, on average, with Lookout sweeping: the rest of the
    pass under way, and one more pass when the channel was already passed in it."""
    at = SWEEP_ORDER.index(channel) / len(SWEEP_ORDER)
    return SWEEP_S * (1.5 - at)


def expected(case):
    tier, hit = TIERS[case["rule_tier"]]
    return case["lookout_label"], tier, hit


class Bench:
    """Three USB ports, read line by line. Ports need read(n), write(bytes) and nothing else."""

    def __init__(self, ports, clock=time.monotonic, sleep=time.sleep):
        self.ports, self.clock, self.sleep = ports, clock, sleep
        self.buffers = {role: bytearray() for role in ports}
        self.good, self.bad = {}, {}
        self.witness_ready = None
        self._ready = None
        self.lookout = {}         # address -> (seen, tier, hit, label, arrival number)
        self.arrivals = 0
        self.wifi_pass = self.ble_pass = False
        self.state = self.started = self.stopped = None
        self.queried = -1e9
        self.witness_channel = None   # From WREADY; None from a witness that does not say (channel 1).
        self.channel_answer = None
        self.scan_only = None         # Sweep image only: the channel Lookout's scan is held on, 0 for none.
        self.longest_pass_ms = 0

    def send(self, role, text):
        self.ports[role].write(text.encode("ascii"))

    def consume(self, role, line):
        if role == "witness":
            m = re.fullmatch(r"WREADY,(\d),(\d)(?:,(\d+))?", line)
            if m:
                self._ready = (m[1], m[2]) == ("1", "1")
                self.witness_channel = int(m[3]) if m[3] else None
            elif line.startswith("WCHANNEL,"):
                self.channel_answer = line
            elif line == "WEND":
                self.witness_ready = self._ready
            m = re.fullmatch(r"W,(\d+),(\d+),(\d+)", line)
            if m:
                self.good[int(m[1])], self.bad[int(m[1])] = int(m[2]), int(m[3])
        elif role == "receiver":
            w = re.fullmatch(r"LW,([0-9A-F]{12}),(\d+),(\d+),(-?\d),([01]),(.*)", line)
            b = re.fullmatch(r"LB,([0-9A-F]{12}),(\d+),(-?\d),([01]),(.*)", line)
            scan = re.fullmatch(r"LSCAN,only=(\d+),ms=(\d+)", line)
            if w:
                self.arrivals += 1
                self.lookout[w[1]] = (int(w[3]), int(w[4]), int(w[5]), w[6], self.arrivals, int(w[2]))
            elif b:
                self.arrivals += 1
                self.lookout[b[1]] = (int(b[2]), int(b[3]), int(b[4]), b[5], self.arrivals, None)
            elif scan:
                self.scan_only = int(scan[1])
                self.longest_pass_ms = max(self.longest_pass_ms, int(scan[2]))
            elif line.startswith("SCAN,pass=") and ",published=1," in line:
                self.wifi_pass = True
            elif line.startswith("BLE,pass=") and ",published=1," in line:
                self.ble_pass = True
        else:
            if line.startswith("STATE,"):
                self.state = line
            elif line.startswith("START,"):
                self.started = line
            elif line.startswith("STOP,"):
                self.stopped = line

    def pump(self):
        now = self.clock()
        if now - self.queried >= 0.4:
            self.send("witness", "?")
            self.queried = now
        for role, port in self.ports.items():
            buf = self.buffers[role]
            buf.extend(port.read(16384))
            while b"\n" in buf:
                line, _, rest = buf.partition(b"\n")
                buf[:] = rest
                self.consume(role, line.rstrip(b"\r").decode("ascii", "replace"))
            if len(buf) > 16384:
                raise RuntimeError(f"Unterminated serial record on {role}")

    def wait(self, predicate, timeout):
        deadline = self.clock() + timeout
        while True:
            self.pump()
            if predicate():
                return True
            if self.clock() >= deadline:
                return False
            self.sleep(0.02)

    def status(self):
        self.state = None
        self.send("actor", "STATUS\n")
        if not self.wait(lambda: self.state is not None, 3):
            raise RuntimeError("The handheld does not answer STATUS: is it running the bench-capable build?")
        return self.state

    def listen(self, channel):
        """Ask the witness to listen on `channel`; waits for its answer."""
        self.channel_answer = None
        self.send("witness", f"C{channel}\n")
        if not self.wait(lambda: self.channel_answer is not None, 3):
            raise RuntimeError("The witness does not answer a channel: is it running the channel-capable build?")
        if self.channel_answer != f"WCHANNEL,{channel},1":
            raise RuntimeError(f"The witness could not listen on channel {channel}: {self.channel_answer}")

    def stop(self):
        self.stopped = None
        self.send("actor", "STOP\n")
        if not self.wait(lambda: self.stopped is not None, 3):
            raise RuntimeError("Missing STOP answer from the handheld")
        if self.stopped != "STOP,0,0":
            raise RuntimeError(f"Radio not confirmed off after STOP: {self.stopped}")


def ready(bench, timeout=60, channel=1, sweep=False):
    bench.status()
    if channel != 1 or sweep:
        bench.listen(channel)

    def on_channel():
        return bench.witness_channel == channel or (bench.witness_channel is None and channel == 1)

    if not bench.wait(lambda: bench.state == "STATE,0,0,0,1" and bench.witness_ready and on_channel()
                      and bench.wifi_pass and bench.ble_pass and (not sweep or bench.scan_only == 0), timeout):
        parts = []
        if bench.state != "STATE,0,0,0,1":
            parts.append(f"handheld {bench.state} (want idle, radio ready, no error)")
        if not bench.witness_ready:
            parts.append("witness not ready (Wi-Fi and BLE)")
        elif not on_channel():
            parts.append(f"witness on channel {bench.witness_channel}, not {channel}")
        if not bench.wifi_pass:
            parts.append("no published Lookout Wi-Fi pass")
        if not bench.ble_pass:
            parts.append("no published Lookout BLE pass")
        if sweep and bench.scan_only is None:
            parts.append("no LSCAN line from Lookout: is the receiver the sweep image?")
        elif sweep and bench.scan_only:
            parts.append(f"Lookout's scan is held on channel {bench.scan_only}, not sweeping: "
                         "turn Nodes off on the receiver (its Connections page)")
        raise RuntimeError("Not ready: " + "; ".join(parts))


def attempt(bench, case, number, window=WINDOW, channel=1, sweep=False):
    label, tier, hit = expected(case)
    n, address = int(case["case"]), case["address"]
    good0, bad0 = bench.good.get(n, 0), bench.bad.get(n, 0)
    seen0 = bench.lookout.get(address, (0,))[0]
    mark = bench.arrivals
    began = bench.clock()
    bench.started = None
    if sweep or channel != 1:
        # On until STOP, so the fixture is there for every pass in the window.
        bench.send("actor", f"START,{case['profile']},12 MIN,{channel}\n")
        answer = f"START,{case['profile']},1,{channel}"
    else:
        bench.send("actor", f"START,{case['profile']},SINGLE\n")
        answer = f"START,{case['profile']},1"
    if not bench.wait(lambda: bench.started is not None, 4):
        raise RuntimeError(f"No START answer for profile {case['profile']}")
    if bench.started != answer:
        raise RuntimeError(f"Handheld refused profile {case['profile']}: {bench.started}")

    def lookout_row():
        row = bench.lookout.get(address)
        return row if row and row[4] > mark and row[0] > seen0 else None

    def done():
        row = lookout_row()
        return bench.good.get(n, 0) > good0 and row is not None and row[1:4] == (tier, hit, label)

    passed = bench.wait(done, window)
    bench.stop()
    row = lookout_row()
    lookout = None
    if row is not None:
        lookout = {"seen": row[0], "tier": row[1], "alert": row[2], "label": row[3]}
        if row[5] is not None:
            lookout["channel"] = row[5]
    return {"case": n, "kind": case["kind"], "profile": int(case["profile"]), "rule_group": case["rule_group"],
            "match_evidence": case["match_evidence"], "address": address, "attempt": number,
            "channel": channel, "receiver": receiver_mode(sweep),
            "expected": {"label": label, "tier": tier, "alert": hit},
            "witness": {"good": bench.good.get(n, 0) - good0, "bad": bench.bad.get(n, 0) - bad0},
            "lookout": lookout, "passed": passed, "seconds": round(bench.clock() - began, 1)}


def receiver_mode(sweep):
    return "sweep" if sweep else "pinned"


def record_key(record):
    """The channel and receiver mode of a record; records from before channels were channel 1, pinned."""
    return record.get("channel", 1), record.get("receiver", "pinned")


def resume_state(path, digest, channel=1, sweep=False):
    """Attempts so far by case on this channel and receiver mode, from an earlier run into the
    same file; checks it used these cases."""
    tried, passed = {}, set()
    if not Path(path).exists():
        return tried, passed
    lines = Path(path).read_text().splitlines()
    if not lines:
        return tried, passed
    head = json.loads(lines[0])
    if head.get("cases_sha256") != digest:
        raise RuntimeError(f"{path} was made with a different cases.csv; use a new --output")
    for line in lines[1:]:
        record = json.loads(line)
        if "case" in record and record_key(record) == (channel, receiver_mode(sweep)):
            tried[record["case"]] = max(tried.get(record["case"], 0), record["attempt"])
            if record["passed"]:
                passed.add(record["case"])
    return tried, passed


def estimate(cases, channel=1, sweep=False):
    """Seconds if every case passes first time, and at most (every case tried twice, in full)."""
    if sweep:
        best = len(cases) * (sweep_typical(channel) + SETTLE + 1)
        worst = len(cases) * 2 * (SWEEP_WINDOW + SETTLE + 1)
    else:
        best = sum(TYPICAL[c["radio"]] + SETTLE for c in cases)
        worst = len(cases) * 2 * (WINDOW + SETTLE + 1)
    return best, worst


def clock_text(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}"


def run(bench, cases, output, digest, tried, passed, say=print, window=None, channel=1, sweep=False):
    """Every selected case once, then the misses once more. Returns (passed, total)."""
    todo = [c for c in cases if int(c["case"]) not in passed and tried.get(int(c["case"]), 0) < 2]
    best, worst = estimate(todo, channel, sweep)
    say(f"{len(cases)} cases selected on channel {channel}, Lookout {'sweeping' if sweep else 'held on channel 1'}; "
        f"{len(cases) - len(todo)} already settled, {len(todo)} to run. "
        f"Estimate {clock_text(best)} if each passes first time, at most {clock_text(worst)}.")
    if not todo:
        return len([c for c in cases if int(c["case"]) in passed]), len(cases)
    ready(bench, channel=channel, sweep=sweep)
    if output.tell() == 0:
        output.write(json.dumps({"bench": "rules", "cases_sha256": digest,
                                 "started": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
    began = bench.clock()
    finished = 0
    try:
        for round_ in (1, 2):
            for c in todo:
                n = int(c["case"])
                if n in passed or tried.get(n, 0) >= round_:
                    continue
                # Sweep: two and a half passes, of the longest Lookout has reported so far.
                wait = window if window is not None else \
                    max(SWEEP_WINDOW, 2.5 * bench.longest_pass_ms / 1000) if sweep else WINDOW
                record = attempt(bench, c, tried.get(n, 0) + 1, wait, channel, sweep)
                tried[n] = record["attempt"]
                output.write(json.dumps(record) + "\n")
                output.flush()
                if record["passed"]:
                    passed.add(n)
                finished += 1
                elapsed = bench.clock() - began
                left = sum(1 for d in todo if int(d["case"]) not in passed and tried.get(int(d["case"]), 0) < 2)
                why = "" if record["passed"] else "  witness %d, lookout %s" % (
                    record["witness"]["good"], "none" if record["lookout"] is None else
                    f"{record['lookout']['label'] or '-'} tier {record['lookout']['tier']} alert {record['lookout']['alert']}")
                say(f"[{finished:3}] {c['kind']:6} {c['name'][:16]:16} {c['lookout_label'][:14]:14} "
                    f"try {record['attempt']} {'PASS' if record['passed'] else 'MISS'} {record['seconds']:5.1f} s{why}  "
                    f"| {clock_text(elapsed)} gone, ~{clock_text(left * elapsed / finished)} left")
                bench.sleep(SETTLE)
    finally:
        try:
            bench.stop()
        except RuntimeError as error:
            say(f"WARNING: {error}. Check the handheld's screen and press STOP.")
    return len([c for c in cases if int(c["case"]) in passed]), len(cases)


def open_bench(stack, args):
    import serial
    names = [args.actor, args.receiver, args.witness]
    if len({str(Path(name).resolve()) for name in names}) != 3:
        raise ValueError("Three distinct board ports are required")
    ports = {}
    for role, name in zip(("actor", "receiver", "witness"), names):
        port = serial.Serial(port=None, baudrate=115200, timeout=0, exclusive=True)
        # Both control lines low on open restarts the receiver and the witness, which gives
        # them a fresh start. The handheld is left running: it is the operator's touchscreen.
        if role != "actor":
            port.dtr = port.rts = False
        port.port = name
        port.open()
        ports[role] = stack.enter_context(port)
        port.reset_input_buffer()
    return Bench(ports)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("actor", "receiver", "witness", "output"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--only", choices=("vendor", "ble", "wifi"))
    parser.add_argument("--all", action="store_true", help="every case, not only desk-checked rules")
    parser.add_argument("--channel", type=int, help="send the Wi-Fi cases on this channel (default 1)")
    parser.add_argument("--sample", type=int, metavar="N",
                        help="channel runs: every Wi-Fi name case and N vendor cases, evenly spread")
    parser.add_argument("--sweep", action="store_true", help="the receiver is the sweep image: Lookout's scan as shipped")
    args = parser.parse_args()
    channel = 1 if args.channel is None else args.channel
    wifi = args.channel is not None or args.sweep
    if channel not in CHANNELS:
        parser.error(f"channel {channel}: the handheld sends on {', '.join(map(str, CHANNELS))}")
    if channel != 1 and not args.sweep:
        parser.error("the pinned receiver listens on channel 1 only: add --sweep and use the sweep image")
    if wifi and args.only == "ble":
        parser.error("--channel and --sweep run the Wi-Fi cases only")
    cases, digest = load_cases()
    chosen = select(cases, args.only, args.all, wifi=wifi)
    if args.sample:
        chosen = sample(chosen, args.sample)
    tried, passed = resume_state(args.output, digest, channel, args.sweep)
    with ExitStack() as stack:
        output = stack.enter_context(open(args.output, "a"))
        count, total = run(open_bench(stack, args), chosen, output, digest, tried, passed,
                           channel=channel, sweep=args.sweep)
    print(f"{count}/{total} passed on channel {channel}. Fold into RULES.csv: python3 bench/rules/fold.py {args.output}")
    raise SystemExit(count != total)


if __name__ == "__main__":
    main()
