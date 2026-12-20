"""Run the channel 6/9 scenario once from the handheld over USB, and score it.

  python3 bench/scenario/run.py --actor PORT --receiver PORT --label NAME --output RUN.jsonl
                                [--node6 PORT] [--node9 PORT] [--witness6 PORT] [--witness9 PORT]

actor     the Skinwalker handheld, on its Nodes page with both nodes idle (6/9 RUN shows START).
          NODES,START and NODES,STATUS over USB; it starts the nodes as a tap on 6/9 RUN does.
receiver  Lookout with bench/scenario/lookout-f4bc4f8.patch: one LS line per scenario row and
          the SCAN line after each published Wi-Fi pass; with lookout-f4bc4f8-diag.patch also an
          LD line for channels 6 and 9 (kept per pass; a receiver without it gives none).
node6/9   optional: a node on USB, for its start time and the windows its driver took (PULSE).
witness6/9 optional: the fixed-channel witness of bench/wifi/witness on that channel.

The scenario is bench/scenario/overlapping-6-9-v1.json. One run is about two and a half
minutes. Each run is one JSON line appended to --output, made or not; the first line names the
scenario and its SHA-256. Run again with the same --output and another --label for the next
configuration. The report for every run in the file is printed at the end; report.py prints it
again.
"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report  # noqa: E402

CHANNELS = report.CHANNELS
READY_S = 45          # For the handheld to see both nodes idle and Lookout to publish a pass.
ANSWER_S = 3
START_MS = 6000       # The handheld's own limit for both nodes to say they run (nodes/wire.h).
DRAIN_S = 12          # After the run, for Lookout passes that were under way.
POLL_S = 0.5
# The LD line of lookout-f4bc4f8-diag.patch (bench_scenario_diag.h there says what each is).
DIAG_FIELDS = frozenset(("pass", "channel", "visits", "scan_rc", "ap_num", "taken", "records_rc", "heap", "frames",
                         "control_frames", "control_listed", "over"))


def target(bssid):
    """(channel, ordinal) for a scenario target address, ('control', channel), or None."""
    if not bssid.startswith("020000") or bssid[8:10] != "00":
        return None
    kind, last = bssid[6:8], int(bssid[10:12], 16)
    if kind in ("41", "42") and last < 20:
        return ("6" if kind == "41" else "9"), last
    if kind in ("50", "51") and last == 0x6C:
        return "control", ("6" if kind == "50" else "9")
    return None


class Bench:
    """Ports read line by line. Ports need read(n), write(bytes) and nothing else."""

    def __init__(self, ports, clock=time.monotonic, sleep=time.sleep):
        self.ports, self.clock, self.sleep = ports, clock, sleep
        self.buffers = {role: bytearray() for role in ports}
        self.raw = None           # Optional file for the receiver's lines (--raw).
        self.t0 = None
        self.state = self.answer = None
        self.running_ms = None
        self.rows = {}            # address -> times seen, as last listed
        self.pending = []         # (channel or 'control', ordinal or channel) heard in the pass being listed
        self.passes = []          # (pass, ms since START) of published passes after START
        self.sightings = {ch: {} for ch in CHANNELS}
        self.control = {ch: [] for ch in CHANNELS}
        self.early = []           # target appearances Lookout heard before START
        self.published = 0
        self.diag = {ch: [] for ch in CHANNELS}   # LD fields of each published pass after START
        self.pending_diag = []
        self.counters = {}        # replaced / lost: (first after START, last)
        self.node = {ch: {"accepted_mask": None, "started_ms": None, "ended_ms": None, "elapsed_ms": None,
                          "ready": False, "idle": False, "role": None} for ch in CHANNELS}
        self.witness = {ch: None for ch in CHANNELS}
        self.witness_ready = {ch: False for ch in CHANNELS}

    def now_ms(self):
        return None if self.t0 is None else int((self.clock() - self.t0) * 1000)

    def send(self, role, text):
        self.ports[role].write(text.encode("ascii"))

    def consume(self, role, line):
        if role == "actor":
            if line.startswith("NODES,STATE,"):
                self.state = line.split(",", 7)[2:]
                if self.t0 is not None and self.running_ms is None and self.state[1] == "2":
                    self.running_ms = self.now_ms()
            elif line.startswith(("NODES,START,", "NODES,STOP,")):
                self.answer = line
        elif role == "receiver":
            m = re.fullmatch(r"LS,(\d+),([0-9A-F]{12}),(\d+),(\d+),(\d+)", line)
            if m:
                bssid, seen = m[2], int(m[4])
                # Seen more often than at the last pass: heard since. Fewer: the row was dropped
                # and listed again, also heard since.
                if seen and seen != self.rows.get(bssid, 0):
                    what = target(bssid)
                    if what:
                        self.pending.append(what)
                self.rows[bssid] = seen
            elif line.startswith("LD,"):
                fields = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", line)}
                if str(fields.get("channel")) in CHANNELS and DIAG_FIELDS <= fields.keys():
                    self.pending_diag.append(fields)
            elif line.startswith("SCAN,pass="):
                fields = dict(re.findall(r"(\w+)=(-?\d+)", line))
                if fields.get("published") != "1":
                    return
                self.published += 1
                number = int(fields["pass"])
                if self.t0 is None:
                    self.early += [w for w in self.pending if w[0] != "control"]
                else:
                    self.passes.append((number, self.now_ms()))
                    for fields in self.pending_diag:
                        if fields["pass"] == number:
                            self.diag[str(fields["channel"])].append({k: fields[k] for k in sorted(DIAG_FIELDS)})
                    for what, which in self.pending:
                        if what == "control":
                            self.control[which].append(number)
                        else:
                            self.sightings[what].setdefault(which, number)
                    for key in ("replaced", "lost"):
                        if key in fields:
                            first, _ = self.counters.get(key, (int(fields[key]), None))
                            self.counters[key] = (first, int(fields[key]))
                self.pending = []
                self.pending_diag = []
        else:
            ch = role[-1]
            if role.startswith("witness"):
                f = dict(re.findall(r"(\w+)=(\d+)", line)) if line.startswith("WITNESS,") else {}
                if f.get("channel") == ch:
                    self.witness_ready[ch] = f.get("ready") == "1"
                    self.witness[ch] = int(f["heard"])
            else:
                f = dict(re.findall(r"(\w+)=(-?\d+)", line))
                node = self.node[ch]
                if line.startswith("PULSE,"):
                    node["role"] = f.get("role")
                    node["ready"] = f.get("ready") == "1" and f.get("version") == "1"
                    if self.t0 is not None and node["started_ms"] is not None:
                        node["accepted_mask"] = int(f["offered"])
                elif line.startswith("WIFI_BENCH,"):
                    if f.get("started") == "1" and self.t0 is not None and node["started_ms"] is None:
                        node["started_ms"] = self.now_ms()
                    elif "live" in f:
                        node["idle"] = f["live"] == "0"
                        if node["idle"] and node["started_ms"] is not None and node["ended_ms"] is None:
                            node["ended_ms"], node["elapsed_ms"] = self.now_ms(), int(f.get("elapsed_ms", -1))

    def pump(self):
        for role, port in self.ports.items():
            buf = self.buffers[role]
            buf.extend(port.read(16384))
            while b"\n" in buf:
                line, _, rest = buf.partition(b"\n")
                buf[:] = rest
                text = line.rstrip(b"\r").decode("ascii", "replace")
                if self.raw is not None and role == "receiver":
                    self.raw.write(f"{self.now_ms()},{text}\n")
                self.consume(role, text)
            if len(buf) > 16384:
                raise RuntimeError(f"Unterminated serial record on {role}")

    def wait(self, predicate, timeout, poll_status=False):
        deadline = self.clock() + timeout
        asked = -1e9
        while True:
            if poll_status and self.clock() - asked >= POLL_S:
                self.send("actor", "NODES,STATUS\n")
                asked = self.clock()
            self.pump()
            if predicate():
                return True
            if self.clock() >= deadline:
                return False
            self.sleep(0.02)

    def status(self):
        self.state = None
        self.send("actor", "NODES,STATUS\n")
        if not self.wait(lambda: self.state is not None, ANSWER_S):
            raise RuntimeError("The handheld does not answer NODES,STATUS: is it running a build with the scenario bench?")
        return self.state

    def command(self, what):
        self.answer = None
        self.send("actor", f"NODES,{what}\n")
        if not self.wait(lambda: self.answer is not None, ANSWER_S):
            raise RuntimeError(f"No answer to NODES,{what} from the handheld")
        return self.answer


def ready(bench, timeout=READY_S):
    for ch in CHANNELS:
        if f"witness{ch}" in bench.ports:
            bench.send(f"witness{ch}", ch)   # Arms it on its channel and clears its count.
    bench.status()

    def ok():
        s = bench.state
        return (s is not None and s[:4] == ["1", "0", "3", "1"] and bench.published > 0
                and all(bench.witness_ready[ch] and bench.witness[ch] == 0
                        for ch in CHANNELS if f"witness{ch}" in bench.ports)
                and all(bench.node[ch]["ready"] and bench.node[ch]["idle"] and bench.node[ch]["role"] == ch
                        for ch in CHANNELS if f"node{ch}" in bench.ports))
    if bench.wait(ok, timeout, poll_status=True):
        return
    s, parts = bench.state, []
    if s is None or s[0] != "1":
        parts.append("handheld not on its Nodes page")
    elif s[1] != "0":
        parts.append("handheld already running the nodes; wait for it to end")
    elif s[3] != "1":
        parts.append(f"handheld nodes not ready (heard {s[2]} of 3: 1 is channel 6, 2 is channel 9; both must be idle on their channels)")
    if not bench.published:
        parts.append("no published Lookout Wi-Fi pass")
    for ch in CHANNELS:
        if f"witness{ch}" in bench.ports and not (bench.witness_ready[ch] and bench.witness[ch] == 0):
            parts.append(f"witness{ch} not armed on channel {ch} with a clear count")
        node = bench.node[ch]
        if f"node{ch}" in bench.ports:
            if node["role"] not in (None, ch):
                parts.append(f"the board on --node{ch} holds channel {node['role']}; swap the ports or SWAP on the handheld")
            elif not (node["ready"] and node["idle"]):
                parts.append(f"node{ch} not idle and ready on channel {ch}")
    raise RuntimeError("Not ready: " + "; ".join(parts))


def capture(bench, scenario, label, record):
    """One run, into record. Raises before START; after it, a fault is noted in the record and the
    run marked incomplete."""
    ready(bench)
    if bench.early:
        raise RuntimeError("Lookout heard a target before START: is a node already sending?")
    record.update({"label": label, "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
                   "scenario": scenario["scenario"], "version": scenario["version"], "problems": []})
    duration = scenario["duration_ms"]
    bench.t0 = bench.clock()
    answer = bench.command("START")
    if not answer.startswith("NODES,START,1,"):
        bench.t0 = None
        raise RuntimeError(f"The handheld refused START: {answer}")
    run = int(answer.split(",")[3])
    bench.state = None   # The idle state read before START must not count as the run already over.
    problems = record["problems"]
    ended = None
    try:
        if not bench.wait(lambda: bench.running_ms is not None or (bench.state and bench.state[1] == "0"),
                          START_MS / 1000 + 2, poll_status=True) or bench.running_ms is None:
            problems.append("both nodes did not report running")

        def over():
            s = bench.state
            return s is not None and s[1] == "0" and bench.now_ms() > 1000
        if bench.running_ms is not None:
            bench.wait(over, (duration + START_MS) / 1000 + 4, poll_status=True)
        ended = bench.now_ms()
        bench.status()
        if bench.state[1] != "0":
            problems.append("the handheld had not ended the run; sent STOP")
        elif bench.state[5] != "EXPIRED":
            problems.append(f"the run ended {bench.state[5]} at {ended / 1000:.1f} s, not on expiry")
        elif ended < duration:
            problems.append(f"the run ended early, at {ended / 1000:.1f} s")
        drain = bench.passes[-1][0] if bench.passes else None
        bench.wait(lambda: len(bench.passes) >= 2 and bench.passes[-2][0] != drain and bench.passes[-1][0] != drain,
                   DRAIN_S)
    except RuntimeError as error:
        problems.append(str(error))
    except KeyboardInterrupt:
        problems.append("interrupted")
        raise
    finally:
        try:
            s = bench.status()
            if s[1] != "0":
                stop = bench.command("STOP")
                bench.wait(lambda: bench.state is not None and bench.state[1] == "0", START_MS / 1000 + 2, poll_status=True)
                if bench.state[1] != "0":
                    problems.append(f"STOP not confirmed ({stop}); check the handheld's screen")
        except RuntimeError as error:
            problems.append(str(error))
        for ch in CHANNELS:
            if f"witness{ch}" in bench.ports:
                bench.send(f"witness{ch}", "0")
            node = bench.node[ch]
            if f"node{ch}" in bench.ports and node["started_ms"] is None:
                problems.append(f"node{ch} on USB never said it started")
        record.update({
            "handheld": {"run": run, "running_ms": bench.running_ms, "ended_ms": ended,
                         "outcome": bench.state[5] if bench.state else None},
            "nodes": {ch: {k: bench.node[ch][k] for k in ("accepted_mask", "started_ms", "ended_ms", "elapsed_ms")}
                      | {"on_usb": f"node{ch}" in bench.ports} for ch in CHANNELS},
            "witness": {ch: bench.witness[ch] if f"witness{ch}" in bench.ports else None for ch in CHANNELS},
            "lookout": {"passes": bench.passes,
                        "sightings": {ch: {str(n): p for n, p in sorted(bench.sightings[ch].items())} for ch in CHANNELS},
                        "control": bench.control,
                        "diag": bench.diag,
                        **{k: (b - a if b is not None else None) for k, (a, b) in bench.counters.items()}},
            "complete": not problems,
        })
    return record


def open_output(path, digest):
    """Checks an earlier output was made with this scenario file; writes the first line if new."""
    path = Path(path)
    if path.exists() and path.read_text().strip():
        head = json.loads(path.read_text().splitlines()[0])
        if head.get("scenario_sha256") != digest:
            raise RuntimeError(f"{path} was made with another scenario file; use a new --output")
        return open(path, "a")
    output = open(path, "a")
    scenario, _ = report.load_scenario()
    output.write(json.dumps({"bench": "scenario", "scenario": scenario["scenario"], "version": scenario["version"],
                             "scenario_sha256": digest}) + "\n")
    output.flush()
    return output


def run(bench, output_path, label, say=print):
    scenario, digest = report.load_scenario()
    with open_output(output_path, digest) as output:
        say(f"{scenario['scenario']} v{scenario['version']}, label {label}: waiting for the handheld, its nodes and Lookout.")
        record = {}
        try:
            capture(bench, scenario, label, record)
        finally:
            if "handheld" in record:
                output.write(json.dumps(record) + "\n")
                output.flush()
    head, runs = report.read_runs(output_path)
    say(report.text(scenario, runs))
    return record if "handheld" in record else None


def open_bench(stack, args):
    import serial
    roles = {"actor": args.actor, "receiver": args.receiver}
    for ch in CHANNELS:
        for kind in ("node", "witness"):
            name = getattr(args, kind + ch)
            if name:
                roles[kind + ch] = name
    if len({str(Path(n).resolve()) for n in roles.values()}) != len(roles):
        raise ValueError("Each board needs its own port")
    ports = {}
    for role, name in roles.items():
        port = serial.Serial(port=None, baudrate=115200, timeout=0, exclusive=True)
        # Both control lines low on open restarts Lookout and the witnesses: a fresh table and
        # count. The handheld and the nodes are left running: they hold the node link.
        if role == "receiver" or role.startswith("witness"):
            port.dtr = port.rts = False
        port.port = name
        port.open()
        ports[role] = stack.enter_context(port)
        port.reset_input_buffer()
    bench = Bench(ports)
    if args.raw:
        bench.raw = stack.enter_context(open(args.raw, "a"))
    return bench


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("actor", "receiver", "label", "output"):
        parser.add_argument("--" + name, required=True)
    for name in ("node6", "node9", "witness6", "witness9"):
        parser.add_argument("--" + name)
    parser.add_argument("--raw", help="append the receiver's lines to this file, each with ms since START")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,24}", args.label):
        parser.error("--label: letters, digits, . _ - only, at most 24")
    with ExitStack() as stack:
        record = run(open_bench(stack, args), args.output, args.label)
    raise SystemExit(0 if record and record["complete"] else 1)


if __name__ == "__main__":
    main()
