"""Desk tests for the unattended rule bench: generated cases, the witness's judgement, the
runner against simulated boards, and folding results into RULES.csv and COVERAGE.md."""
import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parents[1]
# RULES.csv as it stood before the first run on boards (2026-12-13): 146 rows were desk checks only.
BEFORE = Path(__file__).resolve().parent / "rules-before-first-run.csv"
# RULES.csv and COVERAGE.md as they stood before the first channel runs on boards (2026-12-13).
RULES_BEFORE_CHANNELS = Path(__file__).resolve().parent / "rules-before-channels.csv"
COVERAGE_BEFORE = Path(__file__).resolve().parent / "coverage-before-channels.md"
sys.path.insert(0, str(BENCH))
import gen_cases  # noqa: E402
import run_all  # noqa: E402
import fold  # noqa: E402

CASES, DIGEST = run_all.load_cases()


class Generated(unittest.TestCase):
    def test_files_are_current(self):
        subprocess.run([sys.executable, BENCH / "gen_cases.py", "--check"], check=True, stdout=subprocess.DEVNULL)

    def test_every_desk_rule_has_a_case(self):
        desk = run_all.desk_only(BEFORE)
        keys = {(c["rule_group"], c["match_evidence"]) for c in CASES}
        self.assertEqual(len(desk), 146)
        # One of them is a rule no longer: a name beginning Launch came off Lookout's list on 2026-12-18.
        self.assertEqual(desk - keys, {("BLE advertisement", "name starts Launch")})
        chosen = run_all.select(CASES, rules_path=BEFORE)
        self.assertEqual(len(chosen), 145)
        self.assertEqual([len(run_all.select(CASES, k, rules_path=BEFORE)) for k in ("vendor", "ble", "wifi")], [111, 22, 12])
        self.assertEqual(sum(c["kind"] == "vendor" for c in CASES), 267)

    def test_identities_unique_and_unmarked(self):
        self.assertEqual(len({c["address"] for c in CASES}), len(CASES))
        self.assertEqual(len({c["profile"] for c in CASES}), len(CASES))
        for c in CASES:
            self.assertNotIn("SYNTH", c["name"])
            if c["kind"] == "vendor" and int(c["profile"]) >= 44:
                self.assertRegex(c["name"], r"^V\d{2,3}$")

    def test_known_mappings(self):
        by_rule = {c["match_evidence"]: c for c in CASES}
        self.assertEqual(by_rule["company 0x02F2"]["profile"], "258")
        self.assertEqual(by_rule["name starts SF  + company 0x005D"]["name"], "SF ")
        self.assertEqual(by_rule["service 0xFEAA + maker bytes recon::bleDataBegins(0x41)"]["address"], "C20000002119")
        self.assertEqual(by_rule["SSID / requested SSID starts GoPro"]["address"], "025A4E000B0B")

    def test_tables_from_altered_rules(self):
        # Generated from the CSV, not typed: a rule that no profile sends gets no case.
        rules = list(csv.DictReader(io.StringIO(BEFORE.read_text())))
        rules.append(dict(rules[-1], rule_group="Vendor prefix", match_evidence="FEDCBA/24", lookout_label="NOBODY"))
        profiles = gen_cases.read_profiles((ROOT / "src/profiles.h").read_text())
        cases = gen_cases.build(rules, profiles)
        self.assertEqual(len(cases), 274)       # BEFORE is the inventory of 2026-12-12, at Lookout f4bc4f8.
        self.assertNotIn("NOBODY", {c["lookout_label"] for c in cases})


class Witness(unittest.TestCase):
    def test_handheld_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "witness-test"
            subprocess.run(["c++", "-std=c++17", "-I", BENCH / "witness/src", "-I", ROOT / "src",
                            HERE / "witness_test.cpp", "-o", exe], check=True)
            pairs = "".join(f"{c['case']} {c['profile']}\n" for c in CASES)
            subprocess.run([exe], input=pairs, text=True, check=True)


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


class World:
    """The three boards, simulated. `lookout(case)` says what Lookout reports for a case
    (None: not listed); `heard(case, attempt)` whether the witness hears it."""

    def __init__(self, cases, lookout=None, heard=None, refuse=False, stuck=False, sweep=None,
                 old_witness=False, witness_channels=range(1, 178)):
        """sweep: None for the pinned receiver, else the channel its scan is held on (0: none)."""
        self.sweep, self.old_witness, self.witness_channels = sweep, old_witness, witness_channels
        self.listening = 1
        self.channel = 1
        self.cases = {int(c["profile"]): c for c in cases}
        self.lookout = lookout or (lambda c: run_all.expected(c))
        self.heard = heard or (lambda c, attempt: True)
        self.refuse, self.stuck = refuse, stuck
        self.on = None
        self.attempts = {}
        self.good = {}
        self.seen = {}
        self.out = {r: bytearray() for r in ("actor", "receiver", "witness")}
        self.out["receiver"] += b"SCAN,pass=1,ms=900,published=1,listed=0\nBLE,pass=1,heard=0,published=1,listed=0\n"
        if sweep is not None:
            self.out["receiver"] += f"LSCAN,only={sweep},ms=11400\n".encode()
        self.log = []

    def port(self, role):
        world = self

        class Port:
            def write(self, data):
                world.write(role, data.decode())

            def read(self, n):
                world.tick(role)
                data = bytes(world.out[role][:n])
                del world.out[role][:n]
                return data
        return Port()

    def write(self, role, text):
        if role == "witness":
            if text.startswith("C"):
                self.log.append("witness " + text.strip())
                if self.old_witness:
                    return
                wanted = int(text[1:])
                ok = wanted in self.witness_channels
                if ok:
                    self.listening = wanted
                self.out[role] += f"WCHANNEL,{wanted},{int(ok)}\n".encode()
                return
            if self.on is not None:
                c = self.cases[self.on]
                if self.heard(c, self.attempts[self.on]) and (c["radio"] == "ble" or self.channel == self.listening):
                    self.good[int(c["case"])] = self.good.get(int(c["case"]), 0) + 1
            head = "WREADY,1,1" if self.old_witness else f"WREADY,1,1,{self.listening}"
            lines = [head] + [f"W,{k},{v},0" for k, v in self.good.items()] + ["WEND"]
            self.out[role] += ("\n".join(lines) + "\n").encode()
            return
        if role != "actor":
            return
        for line in text.splitlines():
            self.log.append(line)
            if line == "STATUS":
                self.out[role] += f"STATE,{int(self.on is not None)},{int(self.on is not None)},0,1\n".encode()
            elif line.startswith("START,"):
                profile = int(line.split(",")[1])
                if self.refuse:
                    self.out[role] += f"START,{profile},0,busy\n".encode()
                    continue
                parts = line.split(",")
                self.on = profile
                self.channel = int(parts[3]) if len(parts) > 3 else 1
                self.attempts[profile] = self.attempts.get(profile, 0) + 1
                self.out[role] += (f"START,{profile},1,{self.channel}\n" if len(parts) > 3 else f"START,{profile},1\n").encode()
            elif line == "STOP":
                self.on = None if not self.stuck else self.on
                self.out[role] += f"STOP,{int(self.stuck)},0\n".encode()

    def tick(self, role):
        if role != "receiver" or self.on is None:
            return
        c = self.cases[self.on]
        said = self.lookout(c)
        if said is None:
            return
        label, tier, hit = said
        a = c["address"]
        self.seen[a] = self.seen.get(a, 0) + 1
        if c["radio"] == "wifi":
            if self.sweep is None and self.channel != 1:
                return                               # The pinned receiver hears channel 1 only.
            self.out[role] += f"LW,{a},{self.channel},{self.seen[a]},{tier},{hit},{label}\n".encode()
        else:
            self.out[role] += f"LB,{a},{self.seen[a]},{tier},{hit},{label}\n".encode()


def three():
    kinds = {}
    for c in run_all.select(CASES, rules_path=BEFORE):
        kinds.setdefault(c["kind"], c)
    return [kinds["vendor"], kinds["wifi"], kinds["ble"]]


def wifi_two():
    """A vendor prefix and a Wi-Fi name case."""
    kinds = {}
    with open(RULES_BEFORE_CHANNELS, newline="") as source:      # Cases the kept sheets already hold.
        held = {(r["rule_group"], r["match_evidence"]) for r in csv.DictReader(source)}
    for c in run_all.select(CASES, wifi=True):
        if (c["rule_group"], c["match_evidence"]) in held:
            kinds.setdefault(c["kind"], c)
    return [kinds["vendor"], kinds["wifi"]]


def bench_for(world):
    clock = Clock()
    ports = {r: world.port(r) for r in ("actor", "receiver", "witness")}
    return run_all.Bench(ports, clock=clock, sleep=clock.sleep)


def records(text):
    return [json.loads(line) for line in text.splitlines()[1:]]


class Runner(unittest.TestCase):
    def run_world(self, world, cases, output=None, quiet=True, channel=1, sweep=False):
        output = output if output is not None else io.StringIO()
        tried, passed = run_all.resume_state("/nonexistent", DIGEST)
        lines = []
        result = run_all.run(bench_for(world), cases, output, DIGEST, tried, passed, say=lines.append,
                             channel=channel, sweep=sweep)
        return result, output.getvalue(), lines

    def test_all_pass_first_time(self):
        cases = three()
        world = World(cases)
        (count, total), text, lines = self.run_world(world, cases)
        self.assertEqual((count, total), (3, 3))
        self.assertEqual(json.loads(text.splitlines()[0])["cases_sha256"], DIGEST)
        got = records(text)
        self.assertTrue(all(r["passed"] and r["attempt"] == 1 for r in got))
        self.assertEqual(got[2]["lookout"]["label"], cases[2]["lookout_label"])
        self.assertIn("Estimate", lines[0])
        self.assertEqual([l for l in world.log if l.startswith("START")],
                         [f"START,{c['profile']},SINGLE" for c in cases])
        self.assertEqual(world.log[-1], "STOP")

    def test_wrong_label_misses_twice(self):
        cases = three()
        wrong = cases[0]
        world = World(cases, lookout=lambda c: ("OTHER", 1, 0) if c is wrong else run_all.expected(c))
        (count, total), text, lines = self.run_world(world, cases)
        self.assertEqual((count, total), (2, 3))
        misses = [r for r in records(text) if not r["passed"]]
        self.assertEqual([r["attempt"] for r in misses], [1, 2])
        self.assertEqual(misses[0]["lookout"]["label"], "OTHER")
        self.assertGreater(misses[0]["witness"]["good"], 0)
        self.assertTrue(any("MISS" in line for line in lines))

    def test_witness_deaf_first_then_retry_passes(self):
        cases = three()
        world = World(cases, heard=lambda c, attempt: attempt > 1 or c["kind"] != "ble")
        (count, total), text, _ = self.run_world(world, cases)
        self.assertEqual((count, total), (3, 3))
        ble = [r for r in records(text) if r["kind"] == "ble"]
        self.assertEqual([(r["attempt"], r["passed"]) for r in ble], [(1, False), (2, True)])
        self.assertEqual(ble[0]["witness"]["good"], 0)

    def test_not_listed(self):
        cases = three()[:1]
        world = World(cases, lookout=lambda c: None)
        (count, _), text, _ = self.run_world(world, cases)
        self.assertEqual(count, 0)
        self.assertIsNone(records(text)[0]["lookout"])

    def test_resume(self):
        cases = three()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.jsonl"
            wrong = cases[1]
            world = World(cases, lookout=lambda c: None if c is wrong else run_all.expected(c))
            with open(path, "a") as output:
                tried, passed = run_all.resume_state(path, DIGEST)
                run_all.run(bench_for(world), cases[:2], output, DIGEST, tried, passed, say=lambda s: None)
            # A second sitting: the vendor case passed, the Wi-Fi name case has used both tries,
            # so only the BLE case is sent.
            world = World(cases)
            with open(path, "a") as output:
                tried, passed = run_all.resume_state(path, DIGEST)
                count, total = run_all.run(bench_for(world), cases, output, DIGEST, tried, passed, say=lambda s: None)
            self.assertEqual((count, total), (2, 3))
            self.assertEqual([l for l in world.log if l.startswith("START")], [f"START,{cases[2]['profile']},SINGLE"])
            lines = path.read_text().splitlines()
            self.assertEqual(sum("cases_sha256" in l for l in lines), 1)
            with self.assertRaises(RuntimeError):
                run_all.resume_state(path, "0" * 64)

    def test_refused_start_stops_the_run(self):
        cases = three()
        with self.assertRaisesRegex(RuntimeError, "refused"):
            self.run_world(World(cases, refuse=True), cases)

    def test_radio_left_on_stops_the_run(self):
        cases = three()
        with self.assertRaisesRegex(RuntimeError, "not confirmed off"):
            self.run_world(World(cases, stuck=True), cases)

    def test_old_witness_on_channel_1(self):
        # A witness built before channels says no channel: still fine for the pinned run.
        cases = three()
        (count, total), _, _ = self.run_world(World(cases, old_witness=True), cases)
        self.assertEqual((count, total), (3, 3))

    def test_channel_sweep(self):
        cases = wifi_two()
        for channel in (6, 36, 149, 165):
            world = World(cases, sweep=0)
            (count, total), text, lines = self.run_world(world, cases, channel=channel, sweep=True)
            self.assertEqual((count, total), (2, 2))
            self.assertIn(f"witness C{channel}", world.log)
            self.assertEqual([l for l in world.log if l.startswith("START")],
                             [f"START,{c['profile']},12 MIN,{channel}" for c in cases])
            got = records(text)
            self.assertTrue(all(r["channel"] == channel and r["receiver"] == "sweep" for r in got))
            self.assertTrue(all(r["lookout"]["channel"] == channel for r in got))
            self.assertIn(f"channel {channel}, Lookout sweeping", lines[0])

    def test_pinned_receiver_misses_other_channels(self):
        # The simulated pinned receiver hears channel 1 only; the runner refuses that pairing
        # (main), but if driven anyway the cases miss rather than pass.
        cases = wifi_two()[:1]
        (count, _), text, _ = self.run_world(World(cases), cases, channel=6)
        self.assertEqual(count, 0)
        self.assertIsNone(records(text)[0]["lookout"])

    def test_sweep_needs_a_sweeping_receiver(self):
        cases = wifi_two()
        with self.assertRaisesRegex(RuntimeError, "held on channel 1.*Nodes off"):
            self.run_world(World(cases, sweep=1), cases, channel=6, sweep=True)
        with self.assertRaisesRegex(RuntimeError, "sweep image"):
            self.run_world(World(cases), cases, channel=6, sweep=True)

    def test_witness_refuses_channel(self):
        cases = wifi_two()
        with self.assertRaisesRegex(RuntimeError, "could not listen on channel 36"):
            self.run_world(World(cases, sweep=0, witness_channels=range(1, 14)), cases, channel=36, sweep=True)
        with self.assertRaisesRegex(RuntimeError, "channel-capable"):
            self.run_world(World(cases, sweep=0, old_witness=True), cases, channel=6, sweep=True)

    def test_window_follows_lookout_pass(self):
        cases = wifi_two()[:1]
        world = World(cases, sweep=0, lookout=lambda c: None)
        world.out["receiver"] += b"LSCAN,only=0,ms=16000\n"
        (_, _), text, _ = self.run_world(world, cases, channel=11, sweep=True)
        got = records(text)
        self.assertGreaterEqual(got[0]["seconds"], 2.5 * 16.0)
        self.assertEqual(len(got), 2)

    def test_resume_by_channel(self):
        cases = wifi_two()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.jsonl"
            for channel, sweep in ((1, False), (6, True), (36, True)):
                with open(path, "a") as output:
                    tried, passed = run_all.resume_state(path, DIGEST, channel, sweep)
                    self.assertEqual(passed, set())
                    run_all.run(bench_for(World(cases, sweep=0 if sweep else None)), cases, output, DIGEST,
                                tried, passed, say=lambda s: None, channel=channel, sweep=sweep)
            for channel, sweep in ((1, False), (6, True), (36, True)):
                _, passed = run_all.resume_state(path, DIGEST, channel, sweep)
                self.assertEqual(passed, {int(c["case"]) for c in cases})
            self.assertEqual(run_all.resume_state(path, DIGEST, 11, True), ({}, set()))
            self.assertEqual(run_all.resume_state(path, DIGEST, 1, True), ({}, set()))
            lines = path.read_text().splitlines()
            self.assertEqual(sum("cases_sha256" in l for l in lines), 1)
            self.assertEqual(len(lines), 7)

    def test_channels_match_the_handheld(self):
        text = (ROOT / "src/bench_start.h").read_text()
        body = text[text.index("fixtureChannelAllowed"):text.index("fiveGhzChannel")]
        low, high = map(int, __import__("re").search(r"channel >= (\d+) && channel <= (\d+)", body).groups())
        five = [int(n) for n in __import__("re").findall(r"case (\d+):", body)]
        self.assertEqual(run_all.CHANNELS, tuple(range(low, high + 1)) + tuple(five))
        self.assertTrue(set(run_all.CHANNELS) <= set(run_all.SWEEP_ORDER))

    def test_command_line_refusals(self):
        base = [sys.executable, str(BENCH / "run_all.py"), "--actor", "a", "--receiver", "b", "--witness", "c",
                "--output", "/nonexistent/x.jsonl"]
        for extra, said in ((["--channel", "6"], "add --sweep"), (["--channel", "12", "--sweep"], "channel 12"),
                            (["--channel", "52", "--sweep"], "channel 52"),
                            (["--channel", "13", "--sweep"], "channel 13"), (["--channel", "173", "--sweep"], "channel 173"), (["--sweep", "--only", "ble"], "Wi-Fi cases only")):
            done = subprocess.run(base + extra, capture_output=True, text=True)
            self.assertEqual(done.returncode, 2)
            self.assertIn(said, done.stderr)

    def test_wifi_selection(self):
        chosen = run_all.select(CASES, wifi=True)
        self.assertEqual(len(chosen), 283)
        self.assertEqual(len(run_all.select(CASES, "vendor", wifi=True)), 267)
        self.assertTrue(all(c["radio"] == "wifi" for c in chosen))

    def test_sweep_estimate(self):
        chosen = run_all.select(CASES, wifi=True)
        for channel in (6, 11, 36, 48, 149):
            best, worst = run_all.estimate(chosen, channel, sweep=True)
            self.assertLess(best, 90 * 60)      # 283 cases: about 85 minutes.
            self.assertLess(worst, 5 * 3600)
            # Every case's window holds two full passes.
            self.assertGreaterEqual(run_all.SWEEP_WINDOW, 2 * run_all.SWEEP_S)

    def test_estimate(self):
        best, worst = run_all.estimate(run_all.select(CASES, rules_path=BEFORE))
        self.assertLess(best, 20 * 60)
        self.assertGreater(worst, best)


class Fold(unittest.TestCase):
    def test_fold(self):
        cases = three()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rules, coverage = tmp / "RULES.csv", tmp / "COVERAGE.md"
            shutil.copy(BEFORE, rules)
            shutil.copy(COVERAGE_BEFORE, coverage)
            with open(BEFORE, newline="") as source:
                held = {(r["rule_group"], r["match_evidence"]) for r in csv.DictReader(source)}
            earlier = next(c for c in CASES if (c["rule_group"], c["match_evidence"]) in held
                           and not c["match_evidence"] in {k[1] for k in run_all.desk_only(BEFORE)})
            results = tmp / "run.jsonl"
            lines = [json.dumps({"bench": "rules", "cases_sha256": DIGEST})]
            for c, ok in ((cases[0], True), (cases[1], False), (earlier, True)):
                label, tier, hit = run_all.expected(c)
                for attempt in ((1,) if ok else (1, 2)):
                    lines.append(json.dumps({"case": int(c["case"]), "kind": c["kind"], "rule_group": c["rule_group"],
                                             "match_evidence": c["match_evidence"], "attempt": attempt,
                                             "witness": {"good": 7, "bad": 0},
                                             "lookout": {"seen": 2, "tier": tier, "alert": hit, "label": label} if ok else None,
                                             "passed": ok}))
            results.write_text("\n".join(lines) + "\n")
            before = {(r["rule_group"], r["match_evidence"]): r for r in csv.DictReader(io.StringIO(rules.read_text()))}
            changed, passed, total = fold.fold([results], "2026-12-20", rules, coverage)
            self.assertEqual((changed, passed, total), (2, 2, 3))
            after = {(r["rule_group"], r["match_evidence"]): r for r in csv.DictReader(io.StringIO(rules.read_text()))}
            key = lambda c: (c["rule_group"], c["match_evidence"])
            self.assertTrue(after[key(cases[0])]["controlled_board_evidence"].startswith("Unattended bench 2026-12-20: witness 7"))
            self.assertIn(cases[0]["lookout_label"], after[key(cases[0])]["controlled_board_evidence"])
            self.assertTrue(after[key(cases[1])]["controlled_board_evidence"].startswith("Desk rule check only; unattended bench"))
            self.assertEqual(after[key(earlier)], before[key(earlier)])
            self.assertEqual(len(after), len(before))
            text = coverage.read_text()
            self.assertIn("| Vendor prefix | 206 | 96 | 110 |", text)
            self.assertEqual(text.count("<!-- rules-bench:start -->"), 1)
            fold.fold([results], "2026-12-20", rules, coverage)
            self.assertEqual(coverage.read_text().count("## Unattended rule bench"), 1)

    def test_fold_channels(self):
        cases = wifi_two()
        key = lambda c: (c["rule_group"], c["match_evidence"])

        def write(path, outcomes):
            lines = [json.dumps({"bench": "rules", "cases_sha256": DIGEST})]
            for c, channel, ok in outcomes:
                label, tier, hit = run_all.expected(c)
                for attempt in ((1,) if ok else (1, 2)):
                    lines.append(json.dumps({"case": int(c["case"]), "kind": c["kind"], "rule_group": c["rule_group"],
                                             "match_evidence": c["match_evidence"], "attempt": attempt,
                                             "channel": channel, "receiver": "sweep",
                                             "witness": {"good": 4, "bad": 0},
                                             "lookout": {"seen": 1, "tier": tier, "alert": hit, "label": label,
                                                         "channel": channel} if ok else None,
                                             "passed": ok}))
            path.write_text("\n".join(lines) + "\n")

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rules, coverage = tmp / "RULES.csv", tmp / "COVERAGE.md"
            shutil.copy(RULES_BEFORE_CHANNELS, rules)
            shutil.copy(COVERAGE_BEFORE, coverage)
            before = {key(r): r for r in csv.DictReader(io.StringIO(rules.read_text()))}
            pinned = coverage.read_text()
            pinned = pinned[pinned.index("<!-- rules-bench:start -->"):pinned.index("<!-- rules-bench:end -->")]
            # Channel 6 and 36 in one file: both pass; then 44 alone, a miss, and 6 missed later.
            first, second = tmp / "a.jsonl", tmp / "b.jsonl"
            write(first, [(cases[0], 6, True), (cases[1], 6, True), (cases[0], 36, True)])
            write(second, [(cases[0], 44, False), (cases[0], 6, False)])
            self.assertEqual(fold.fold([first], "2026-12-20", rules, coverage), (2, 3, 3))
            after = {key(r): r for r in csv.DictReader(io.StringIO(rules.read_text()))}
            one = after[key(cases[0])]["controlled_board_evidence"]
            self.assertTrue(one.startswith(before[key(cases[0])]["controlled_board_evidence"]))
            self.assertTrue(one.endswith("; Lookout sweeping, unattended bench as of 2026-12-20: passed on channels 6, 36"))
            self.assertTrue(after[key(cases[1])]["controlled_board_evidence"].endswith("passed on channel 6"))
            fold.fold([second], "2026-12-21", rules, coverage)
            after = {key(r): r for r in csv.DictReader(io.StringIO(rules.read_text()))}
            one = after[key(cases[0])]["controlled_board_evidence"]
            self.assertTrue(one.endswith("as of 2026-12-21: passed on channels 6, 36; missed on channel 44"))
            self.assertEqual(one.count("Lookout sweeping"), 1)
            # Rows without a sweep result, and the channel-1 text, are as they were.
            for k, r in before.items():
                if k not in {key(c) for c in cases}:
                    self.assertEqual(after[k], r)
            text = coverage.read_text()
            self.assertIn(pinned, text)
            self.assertEqual(text.count("<!-- rules-bench-channels:start -->"), 1)
            self.assertIn("| 6 | 2 | 0 |", text)
            self.assertIn("| 36 | 1 | 0 |", text)
            self.assertIn("| 44 | 0 | 1 |", text)
            self.assertLess(text.index("<!-- rules-bench:end -->"), text.index("<!-- rules-bench-channels:start -->"))
            # Folding the same files again changes nothing but the date.
            fold.fold([first, second], "2026-12-21", rules, coverage)
            self.assertEqual(coverage.read_text(), text)
            # A pinned channel-1 run folded after keeps the notes.
            self.assertEqual(fold.read_note(one)[2:], ({6, 36}, {44}))
            bad = tmp / "c.jsonl"
            bad.write_text(json.dumps({"bench": "rules", "cases_sha256": DIGEST}) + "\n" + json.dumps(
                {"case": 0, "rule_group": "x", "match_evidence": "y", "channel": 6, "receiver": "pinned", "passed": True}) + "\n")
            with self.assertRaises(ValueError):
                fold.fold([bad], "2026-12-21", rules, coverage)

    def test_fold_desk_row_keeps_note(self):
        # A rule still desk-checked with a sweep note, then passing the pinned run: the note stays.
        cases = three()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rules, coverage = tmp / "RULES.csv", tmp / "COVERAGE.md"
            shutil.copy(BEFORE, rules)
            shutil.copy(COVERAGE_BEFORE, coverage)
            c = cases[0]
            label, tier, hit = run_all.expected(c)
            row = {"case": int(c["case"]), "kind": c["kind"], "rule_group": c["rule_group"],
                   "match_evidence": c["match_evidence"], "attempt": 1, "witness": {"good": 2, "bad": 0},
                   "lookout": {"seen": 1, "tier": tier, "alert": hit, "label": label}, "passed": True}
            sweep, pinned = tmp / "s.jsonl", tmp / "p.jsonl"
            head = json.dumps({"bench": "rules", "cases_sha256": DIGEST})
            sweep.write_text(head + "\n" + json.dumps(dict(row, channel=11, receiver="sweep")) + "\n")
            pinned.write_text(head + "\n" + json.dumps(row) + "\n")
            fold.fold([sweep], "2026-12-20", rules, coverage)
            fold.fold([pinned], "2026-12-21", rules, coverage)
            got = {(r["rule_group"], r["match_evidence"]): r for r in csv.DictReader(io.StringIO(rules.read_text()))}
            text = got[(c["rule_group"], c["match_evidence"])]["controlled_board_evidence"]
            self.assertTrue(text.startswith("Unattended bench 2026-12-21: witness 2"))
            self.assertTrue(text.endswith("as of 2026-12-20: passed on channel 11"))



class Sample(unittest.TestCase):
    def test_sample_keeps_names_and_spreads_vendors(self):
        chosen = run_all.select(CASES, wifi=True)
        picked = run_all.sample(chosen, 12)
        self.assertEqual(sum(c["kind"] == "vendor" for c in picked), 12)
        self.assertEqual([c for c in picked if c["kind"] != "vendor"],
                         [c for c in chosen if c["kind"] != "vendor"])
        vendors = [c for c in chosen if c["kind"] == "vendor"]
        self.assertIs(picked[0], vendors[0])
        self.assertEqual(run_all.sample(chosen, 1000), chosen)

if __name__ == "__main__":
    unittest.main(verbosity=1)
