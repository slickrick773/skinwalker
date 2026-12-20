"""Desk tests for the channel 6/9 scenario bench: the scenario file against the node firmware,
Lookout's readout header, and the runner and report against simulated boards."""
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parents[1]
sys.path.insert(0, str(BENCH))
import report  # noqa: E402
import run  # noqa: E402

SCENARIO, DIGEST = report.load_scenario()
APPS = SCENARIO["appearances"]


class ScenarioFile(unittest.TestCase):
    def test_matches_node_firmware(self):
        # The node image sends what the file says: same slots, offsets, lengths and addresses.
        src = (ROOT / "bench/wifi/src/main.cpp").read_text()
        self.assertIn("const unsigned ordinal = elapsed / 6000;", src)
        self.assertIn("const unsigned offset = (ordinal * 1597 + 1381) % 3500;", src)
        self.assertIn("if (ordinal >= 20 || phase < offset || phase >= offset + 2000) return;", src)
        self.assertIn("frame[13] = frame[19] = channel == 6 ? 0x41 : 0x42;", src)
        self.assertIn("millis()-began>=120000", src)
        self.assertIn('if(load && channel==9)name="BENCH SECOND CTRL";', src)
        self.assertIn('"BENCH LOAD CTRL"', src)
        self.assertIn("uint8_t address[]={0x02,0,0,static_cast<uint8_t>(channel==9?0x51:0x50),0,static_cast<uint8_t>(role)};", src)
        self.assertIn("beginRole('l')", (ROOT / "bench/wifi/src/node_role.h").read_text())
        beacon = (ROOT / "bench/wifi/src/beacon.h").read_text()
        self.assertIn("uint8_t address[6]={0x02,0,0,0x40,0,static_cast<uint8_t>(id)};", beacon)
        self.assertIn('"BENCH LOAD %02u"', beacon)
        self.assertEqual(SCENARIO["duration_ms"], 120000)
        self.assertEqual(SCENARIO["expected"], {"6": 20, "9": 20})
        self.assertEqual(len(APPS), 20)
        for n, a in enumerate(APPS):
            offset = (1597 * n + 1381) % 3500
            self.assertEqual(a, {"ordinal": n, "start_ms": 6000 * n + offset, "end_ms": 6000 * n + offset + 2000})
            self.assertLessEqual(a["end_ms"], SCENARIO["duration_ms"])
        self.assertEqual(SCENARIO["channels"]["6"]["control"]["bssid"], "02:00:00:50:00:6C")
        self.assertEqual(SCENARIO["channels"]["9"]["control"]["bssid"], "02:00:00:51:00:6C")

    def test_start_limit_matches_the_link(self):
        wire = (ROOT / "nodes/wire.h").read_text()
        self.assertRegex(wire, rf"startMs = {run.START_MS}\b")
        self.assertRegex(wire, rf"durationMs = {SCENARIO['duration_ms']}\b")

    def test_addresses(self):
        self.assertEqual(run.target("020000410013"), ("6", 19))
        self.assertEqual(run.target("020000420000"), ("9", 0))
        self.assertEqual(run.target("020000410014"), None)        # ordinal 20: not a target
        self.assertEqual(run.target("020000400005"), None)        # background load
        self.assertEqual(run.target("02000050006C"), ("control", "6"))
        self.assertEqual(run.target("02000051006C"), ("control", "9"))
        self.assertEqual(run.target("02000051006B"), None)


class Readout(unittest.TestCase):
    def test_lookout_header_lines(self):
        # The patch's new header, compiled with a stand-in Serial and table: the lines it prints
        # are the ones the runner reads, and only scenario rows are printed.
        patch = (BENCH / "lookout-f4bc4f8.patch").read_text()
        part = patch.split("+++ b/firmware/ws_c5_35/src/bench_scenario_readout.h\n", 1)[1].split("\ndiff --git", 1)[0]
        header = "\n".join(line[1:] for line in part.splitlines()[1:] if line.startswith("+"))
        self.assertIn("benchscenario::networks(static_cast<unsigned long>(r.pass),lease.operator->());", patch)
        self.assertNotIn("want=true", patch)   # Lookout's own Nodes setting stands: it is part of the configuration.
        test = r'''
#include <cstdio>
#include <cstdint>
struct { template<class... T> void printf(const char* f, T... a) { std::printf(f, a...); } } Serial;
''' + header.replace("#include <Arduino.h>", "") + r'''
struct Row { uint8_t bssid[6]; uint8_t channel; uint16_t timesSeen, lastSeconds; };
struct Table { Row rows[5]; std::size_t count; };
int main() {
    Table t{{{{2,0,0,0x41,0,19},6,3,0}, {{2,0,0,0x40,0,1},6,9,0}, {{2,0,0,0x51,0,0x6C},9,4,2},
             {{2,0,0,0x42,0,20},9,1,0}, {{2,0,1,0x42,0,1},9,1,0}}, 5};
    benchscenario::networks(77, &t);
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "t.cpp").write_text(test)
            subprocess.run(["c++", "-std=c++17", str(Path(tmp) / "t.cpp"), "-o", str(Path(tmp) / "t")], check=True)
            out = subprocess.run([str(Path(tmp) / "t")], check=True, capture_output=True, text=True).stdout
        self.assertEqual(out, "LS,77,020000410013,6,3,0\nLS,77,02000051006C,9,4,2\n")


class DiagReadout(unittest.TestCase):
    def test_patch_hooks(self):
        patch = (BENCH / "lookout-f4bc4f8-diag.patch").read_text()
        for flag in ("esp_wifi_scan_start", "esp_wifi_scan_get_ap_num", "esp_wifi_scan_get_ap_records"):
            self.assertIn(f"+    -Wl,--wrap={flag}\n", patch)
        self.assertIn("+    benchdiag::frame(", patch)
        self.assertIn("+    benchdiag::pass(Serial,static_cast<unsigned long>(r.pass),r.published,static_cast<unsigned long>(r.networks.over));", patch)
        build = (BENCH / "build.py").read_text()
        self.assertIn('PATCHES = ("lookout-f4bc4f8.patch", "lookout-f4bc4f8-diag.patch")', build)

    def test_header_lines(self):
        # The diagnostic header, compiled with a stand-in Serial: a busy channel 6 visit with 46
        # records where the tap heard the control but the driver's list lacks it, a quiet channel 9
        # visit that lists it, frames outside a visit or on another channel left out, an
        # unpublished pass printing nothing, and a pass with no visit.
        patch = (BENCH / "lookout-f4bc4f8-diag.patch").read_text()
        part = patch.split("+++ b/firmware/ws_c5_35/src/bench_scenario_diag.h\n", 1)[1].split("\ndiff --git", 1)[0]
        header = "\n".join(line[1:] for line in part.splitlines()[1:] if line.startswith("+"))
        test = r'''
#include <cstdio>
#include <cstdint>
#define BENCHDIAG_NO_WRAP
struct { template<class... T> void printf(const char* f, T... a) { std::printf(f, a...); } } Serial;
''' + header + r'''
static uint8_t list[64][6];
static void beacon(uint8_t ch, const uint8_t* from) { uint8_t f[24]{0x80}; for (int i = 0; i < 6; ++i) f[10 + i] = from[i]; benchdiag::frame(ch, true, f, 24); }
int main() {
    const uint8_t ctrl6[6] = {2,0,0,0x50,0,0x6C}, ctrl9[6] = {2,0,0,0x51,0,0x6C}, load[6] = {2,0,0,0x40,0,1};
    auto at = [](uint16_t i) { return list[i]; };
    benchdiag::scanBegins(5); beacon(5, ctrl6); benchdiag::scanReturned(5, 0, 1);
    benchdiag::apNum(9); benchdiag::records(0, 9, at);                       // channel 5: not kept
    benchdiag::scanBegins(6);
    for (int i = 0; i < 30; ++i) beacon(6, load);
    beacon(6, ctrl6); beacon(6, ctrl6); beacon(7, ctrl6);                    // one on another channel
    benchdiag::frame(6, false, load, 24);                                    // a data frame counts, not as control
    benchdiag::scanReturned(6, 0, 12345);
    beacon(6, ctrl6);                                                        // after the visit: not counted
    for (int i = 0; i < 46; ++i) { uint8_t a[6] = {2,0,0,0x40,0,uint8_t(i)}; for (int j = 0; j < 6; ++j) list[i][j] = a[j]; }
    benchdiag::apNum(46); benchdiag::records(0, 46, at);
    benchdiag::scanBegins(9); beacon(9, ctrl9); benchdiag::scanReturned(9, 0, 11000);
    for (int j = 0; j < 6; ++j) list[2][j] = ctrl9[j];
    benchdiag::apNum(3); benchdiag::records(0, 3, at);
    benchdiag::pass(Serial, 4, true, 0);
    benchdiag::scanBegins(6); beacon(6, ctrl6); benchdiag::scanReturned(6, 0x3001, 9000);
    benchdiag::pass(Serial, 5, false, 0);                                    // unpublished: nothing
    benchdiag::scanBegins(6); benchdiag::scanReturned(6, 0, 8000); benchdiag::apNum(50); benchdiag::records(0x101, 0, at);
    benchdiag::pass(Serial, 6, true, 7);
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "t.cpp").write_text(test)
            subprocess.run(["c++", "-std=c++17", str(Path(tmp) / "t.cpp"), "-o", str(Path(tmp) / "t")], check=True)
            out = subprocess.run([str(Path(tmp) / "t")], check=True, capture_output=True, text=True).stdout
        self.assertEqual(out.splitlines(), [
            "LD,pass=4,channel=6,visits=1,scan_rc=0,ap_num=46,taken=46,records_rc=0,heap=12345,frames=33,control_frames=2,control_listed=0,over=0",
            "LD,pass=4,channel=9,visits=1,scan_rc=0,ap_num=3,taken=3,records_rc=0,heap=11000,frames=1,control_frames=1,control_listed=1,over=0",
            "LD,pass=6,channel=6,visits=1,scan_rc=0,ap_num=50,taken=0,records_rc=257,heap=8000,frames=0,control_frames=0,control_listed=0,over=7",
            "LD,pass=6,channel=9,visits=0,scan_rc=0,ap_num=0,taken=0,records_rc=-1,heap=0,frames=0,control_frames=0,control_listed=0,over=7"])
        # Each line has every field the runner wants.
        for line in out.splitlines():
            self.assertEqual(set(re.findall(r"(\w+)=", line)), set(run.DIAG_FIELDS))


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


def sweep(k):
    """Lookout's default simulated sweep: a 1.5 s pass, channel 6 at 200-450 ms, channel 9 at 600-850 ms."""
    return {"6": (200, 250), "9": (600, 250)}


class World:
    """The boards, simulated on one clock (seconds). Lookout publishes a pass every pass_ms and
    hears what was on air on a channel while its sweep was on that channel."""

    def __init__(self, clock, visits=sweep, pass_ms=1500, unsent=(), unheard=(), ready=True,
                 refuse=False, drop9_at=None, early=False, ready_at=0, diag=None):
        self.clock, self.visits, self.pass_ms = clock, visits, pass_ms
        self.unsent, self.unheard = set(unsent), set(unheard)
        self.ready, self.refuse, self.drop9_at, self.early = ready, refuse, drop9_at, early
        self.ready_at = ready_at
        # None: a receiver without the diagnostic patch. Otherwise LD lines, and {(pass, ch): fault}
        # for visits whose control is lost: "not_on_air" (the tap hears none of its frames) or
        # "not_listed" (the tap hears it, the driver's list lacks it).
        self.diag = diag
        self.deaf = set()          # appearances Lookout does not hear though on air
        self.out = {}
        self.t_start = None        # when the handheld took START
        self.stopped_at = None
        self.next_pass = 1
        self.rows = {}
        self.armed = {}
        self.told = {}
        self.log = []

    # The nodes send from here (seconds), for 120 s, unless the handheld stops them.
    def live(self):
        if self.early:
            return (0, 1e9)
        if self.t_start is None:
            return None
        begin = self.t_start + 0.3
        end = begin + 120
        if self.drop9_at is not None:
            end = min(end, self.t_start + self.drop9_at)
        if self.stopped_at is not None:
            end = min(end, self.stopped_at)
        return (begin, end)

    def sent(self, ch, n):
        return (ch, n) not in self.unsent

    def phase(self, t):
        if self.t_start is None:
            return 0, "NO RUN"
        dt = t - self.t_start
        if self.stopped_at is not None:
            return (3, "STOPPING") if t < self.stopped_at + 0.5 else (0, "STOPPED")
        if self.drop9_at is not None and dt >= self.drop9_at:
            return (3, "STOPPING") if dt < self.drop9_at + 1 else (0, "INCOMPLETE")
        if dt < 0.8:
            return 1, "STARTING"
        if dt < 120.6:
            return 2, "RUNNING"
        return 0, "EXPIRED"

    def port(self, role):
        world = self
        self.out[role] = bytearray()

        class Port:
            def write(self, data):
                world.write(role, data.decode())

            def read(self, n):
                world.tick(role)
                data = bytes(world.out[role][:n])
                del world.out[role][:n]
                return data
        return Port()

    def say(self, role, line):
        self.out[role] += (line + "\n").encode()

    def write(self, role, text):
        t = self.clock()
        if role.startswith("witness"):
            for c in text:
                self.armed[role] = (c == role[-1], t)
            return
        if role != "actor":
            return
        for line in text.splitlines():
            self.log.append(line)
            phase, outcome = self.phase(t)
            if line == "NODES,STATUS":
                heard = 3 if self.ready and t >= self.ready_at else 1
                self.say(role, f"NODES,STATE,1,{phase},{heard},{int(heard == 3 and phase == 0)},{7 if self.t_start else 0},{outcome}")
            elif line == "NODES,START":
                if self.refuse or not self.ready:
                    self.say(role, "NODES,START,0,ready")
                elif phase:
                    self.say(role, "NODES,START,0,busy")
                else:
                    self.t_start = t
                    self.say(role, "NODES,START,1,7")
            elif line == "NODES,STOP":
                if phase in (1, 2):
                    self.stopped_at = t
                    self.say(role, "NODES,STOP,1,7")
                else:
                    self.say(role, "NODES,STOP,0,idle")

    def on_air(self, ch, n, a, b):
        """Whether appearance n on ch was sent during [a, b] (seconds)."""
        live = self.live()
        if live is None or not self.sent(ch, n):
            return False
        app = APPS[n]
        s, e = max(live[0] + app["start_ms"] / 1000, a), min(live[0] + app["end_ms"] / 1000, live[1], b)
        return s < e

    def tick(self, role):
        t = self.clock()
        live = self.live()
        if role == "receiver":
            while t >= self.next_pass * self.pass_ms / 1000:
                k = self.next_pass
                begin = (k - 1) * self.pass_ms / 1000
                lines = []
                visits = self.visits(k)
                for ch, (offset, dwell) in visits.items():
                    a, b = begin + offset / 1000, begin + (offset + dwell) / 1000
                    kind = "41" if ch == "6" else "42"
                    fault = (self.diag or {}).get((k, ch))
                    on_air = bool(live and live[0] < b and live[1] > a)
                    if on_air and not fault:
                        self.rows[f"0200005{0 if ch == '6' else 1}006C"] = self.rows.get(f"0200005{0 if ch == '6' else 1}006C", 0) + 1
                    for n in range(20):
                        if (ch, n) not in self.deaf and self.on_air(ch, n, a, b):
                            key = f"020000{kind}00{n:02X}"
                            self.rows[key] = self.rows.get(key, 0) + 1
                    if self.diag is not None:
                        heard = on_air and fault != "not_on_air"
                        lines.append(f"LD,pass={k},channel={ch},visits=1,scan_rc=0,ap_num={45 if ch == '6' else 3},"
                                     f"taken={45 if ch == '6' else 3},records_rc=0,heap={12000 - k},frames={30 if ch == '6' else 4},"
                                     f"control_frames={2 if heard else 0},control_listed={int(on_air and not fault)},over=0")
                if self.diag is not None:
                    for ch in ("6", "9"):
                        if ch not in visits:
                            lines.append(f"LD,pass={k},channel={ch},visits=0,scan_rc=0,ap_num=0,taken=0,records_rc=-1,heap=0,"
                                         f"frames=0,control_frames=0,control_listed=0,over=0")
                for key, seen in self.rows.items():
                    ch = "6" if key[6:8] in ("41", "50") else "9"
                    self.say(role, f"LS,{k},{key},{ch},{seen},0")
                for line in lines:
                    self.say(role, line)
                self.say(role, f"SCAN,pass={k},ms={self.pass_ms},result=1,published=1,listed={len(self.rows)},found=1,replaced=0,lost=0")
                self.next_pass += 1
        elif role.startswith("witness"):
            ch = role[-1]
            armed, since = self.armed.get(role, (False, 0))
            if t - self.told.get(role, -1) >= 0.25:
                self.told[role] = t
                mask = 0
                if armed:
                    for n in range(20):
                        if (ch, n) not in self.unheard and self.on_air(ch, n, since, t):
                            mask |= 1 << n
                self.say(role, f"WITNESS,ready=1,channel={ch if armed else 0},heard={mask}")
        elif role.startswith("node"):
            ch = role[-1]
            # The node says it started as it starts; its other lines come once a second.
            if live and t >= live[0] and not self.told.get(role + "started"):
                self.told[role + "started"] = True
                self.say(role, f"WIFI_BENCH,started=1,channel={ch},load=1,elapsed_ms=0")
            if t - self.told.get(role, -1) >= 1:
                self.told[role] = t
                mask = 0
                running = live is not None and live[0] <= t < live[1]
                if live and t >= live[0]:
                    for n in range(20):
                        if self.sent(ch, n) and live[0] + APPS[n]["start_ms"] / 1000 < min(t, live[1]):
                            mask |= 1 << n
                self.say(role, f"PULSE,role={ch},version=1,ready=1,offered={mask}")
                elapsed = int((t - live[0]) * 1000) if live and t >= live[0] else 0
                self.say(role, f"WIFI_BENCH,live={int(running)},channel={ch},load=1,elapsed_ms={elapsed}")


def bench_for(world, clock, roles=("actor", "receiver")):
    return run.Bench({r: world.port(r) for r in roles}, clock=clock, sleep=clock.sleep)


def truth(world, ch):
    """The appearances Lookout should list on ch under the simulated sweep."""
    got = set()
    for k in range(1, world.next_pass):
        offset, dwell = world.visits(k).get(ch, (None, None))
        if offset is None:
            continue
        a = (k - 1) * world.pass_ms / 1000 + offset / 1000
        got |= {n for n in range(20) if (ch, n) not in world.deaf and world.on_air(ch, n, a, a + dwell / 1000)}
    return got


class Runner(unittest.TestCase):
    def go(self, world, clock, roles=("actor", "receiver"), path=None, label="normal"):
        with tempfile.TemporaryDirectory() as tmp:
            path = path or Path(tmp) / "run.jsonl"
            said = []
            record = run.run(bench_for(world, clock, roles), path, label, say=said.append)
            text = path.read_text()
        return record, text, said[-1]

    def test_everything_heard(self):
        clock = Clock()
        world = World(clock, visits=lambda k: {"6": (0, 1500), "9": (0, 1500)})
        roles = ("actor", "receiver", "node6", "node9", "witness6", "witness9")
        record, text, said = self.go(world, clock, roles)
        self.assertTrue(record["complete"], record["problems"])
        self.assertEqual(json.loads(text.splitlines()[0])["scenario_sha256"], DIGEST)
        s = report.score(SCENARIO, record)
        for ch in ("6", "9"):
            self.assertEqual((s[ch]["expected"], s[ch]["sent"], s[ch]["witness"], s[ch]["lookout"]), (20, 20, 20, 20))
            self.assertFalse(s[ch]["misses"])
            self.assertIsNotNone(record["nodes"][ch]["started_ms"])
        self.assertEqual(record["handheld"]["outcome"], "EXPIRED")
        self.assertIn("NODES,START", world.log)
        self.assertNotIn("NODES,STOP", world.log)
        self.assertIn("  6   20        20    20       20       ", said)
        self.assertIn("Not yet an opposite-order comparison", said)

    def test_sweep_misses_are_explained(self):
        clock = Clock()
        # Channel 9 only on odd passes: a miss there in a pass with no visit is put down to it.
        world = World(clock, pass_ms=3000, visits=lambda k: {"6": (200, 250), **({"9": (600, 250)} if k % 2 else {})})
        roles = ("actor", "receiver", "node6", "node9", "witness6", "witness9")
        record, _, said = self.go(world, clock, roles)
        s = report.score(SCENARIO, record)
        for ch in ("6", "9"):
            want = truth(world, ch)
            self.assertEqual({int(n) for n in record["lookout"]["sightings"][ch]}, want)
            self.assertEqual(s[ch]["lookout"], len(want))
            self.assertLess(len(want), 20)
            self.assertEqual(len(s[ch]["misses"]), 20 - len(want))
            for m in s[ch]["misses"]:
                self.assertTrue(m["evidence"]["sent"] and m["evidence"]["witness"])
                self.assertTrue(m["evidence"]["lookout_passes"])
                # Everything on air was seen by the witness; what is left is either no visit or
                # a visit at an unknown moment of the pass, said as such.
                if m["cause"] is None:
                    self.assertEqual(len(m["missing"]), 1)
                    self.assertIn("visit time within a pass", m["missing"][0])
                else:
                    self.assertIn(f"did not visit channel {ch}", m["cause"])
        self.assertTrue(any(m["cause"] for m in s["9"]["misses"]))
        self.assertIn("miss ch9", said)

    def test_not_sent_and_not_heard(self):
        clock = Clock()
        world = World(clock, visits=lambda k: {"6": (0, 1500), "9": (0, 1500)},
                      unsent=[("6", 3)], unheard=[("9", 5)])
        # The witness misses #5 on 9, and so does Lookout: the witness's verdict is the cause.
        world.deaf = {("9", 5)}
        roles = ("actor", "receiver", "node6", "node9", "witness6", "witness9")
        record, _, said = self.go(world, clock, roles)
        s = report.score(SCENARIO, record)
        miss6 = {m["ordinal"]: m for m in s["6"]["misses"]}
        miss9 = {m["ordinal"]: m for m in s["9"]["misses"]}
        self.assertEqual(s["6"]["sent"], 19)
        self.assertIn(3, miss6)
        self.assertIn("not sent", miss6[3]["cause"])
        self.assertIn(5, miss9)
        self.assertIn("not on air at the witness", miss9[5]["cause"])
        self.assertEqual(s["9"]["witness"], 19)
        self.assertIn("cause: not sent", said)

    def test_missing_evidence_named(self):
        clock = Clock()
        world = World(clock, pass_ms=3000, visits=lambda k: {"6": (200, 250)})
        record, _, said = self.go(world, clock)     # handheld and Lookout only
        s = report.score(SCENARIO, record)
        self.assertEqual(s["9"]["lookout"], 0)
        self.assertIsNone(s["9"]["sent"])
        self.assertIsNone(s["9"]["witness"])
        m = s["9"]["misses"][0]
        self.assertIn("did not visit channel 9", m["cause"])
        missing = " / ".join(m["missing"])
        self.assertIn("exact start: node 9 not on USB", missing)
        self.assertIn("driver acceptance: node 9 not on USB", missing)
        self.assertIn("no witness on channel 9", missing)
        unexplained = [m for m in s["6"]["misses"] if m["cause"] is None]
        self.assertTrue(unexplained)
        self.assertTrue(all("whether it was on air is not known" in " ".join(m["missing"]) for m in unexplained))
        self.assertIn("ch  expected  sent  witness  lookout", said)
        self.assertIn("  9   20        -     -        0        -", said)

    def test_not_ready(self):
        clock = Clock()
        with self.assertRaisesRegex(RuntimeError, "nodes not ready"):
            self.go(World(clock, ready=False), clock)

    def test_node_on_the_wrong_port(self):
        clock = Clock()
        world = World(clock)
        bench = bench_for(world, clock, ("actor", "receiver", "node6"))
        bench.ports["node6"], swapped = world.port("node9"), bench.ports["node6"]
        with self.assertRaisesRegex(RuntimeError, "holds channel 9"):
            run.ready(bench, timeout=5)

    def test_target_before_start(self):
        clock = Clock()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "before START"):
                run.run(bench_for(World(clock, early=True, ready_at=3, visits=lambda k: {"6": (0, 1500)}), clock), Path(tmp) / "r.jsonl", "x", say=lambda s: None)
            # Nothing ran: only the first line is in the file.
            self.assertEqual(len((Path(tmp) / "r.jsonl").read_text().splitlines()), 1)

    def test_node_lost_mid_run(self):
        clock = Clock()
        world = World(clock, drop9_at=30)
        record, text, said = self.go(world, clock)
        self.assertFalse(record["complete"])
        self.assertEqual(record["handheld"]["outcome"], "INCOMPLETE")
        self.assertIn("INCOMPLETE", said)
        self.assertNotIn("Totals", said)       # an incomplete run is not scored into totals
        self.assertEqual(len(text.splitlines()), 2)

    def test_resume_and_opposite_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cmp.jsonl"
            for label, pass_ms in (("normal", 3000), ("candidate", 1500), ("candidate", 1500), ("normal", 3000)):
                clock = Clock()
                record, _, said = self.go(World(clock, visits=sweep, pass_ms=pass_ms), clock, path=path, label=label)
                self.assertTrue(record["complete"])
            lines = path.read_text().splitlines()
            self.assertEqual(len(lines), 5)
            self.assertEqual(sum("scenario_sha256" in l for l in lines), 1)
            self.assertIn("Opposite order: normal candidate candidate normal", said)
            head, runs = report.read_runs(path)
            t = report.totals(SCENARIO, runs)
            self.assertEqual(t["normal"]["6"]["expected"], 40)
            self.assertGreater(t["candidate"]["6"]["lookout"], t["normal"]["6"]["lookout"])
            path.write_text(lines[0].replace(DIGEST, "0" * 64) + "\n")
            with self.assertRaisesRegex(RuntimeError, "another scenario file"):
                run.open_output(path, DIGEST)


class Diagnosis(unittest.TestCase):
    def test_runner_keeps_ld_lines_and_report_splits_them(self):
        clock = Clock()
        # Channel 6's control lost on passes 20 to 29: the tap hears it on even passes, not on odd.
        faults = {(k, "6"): "not_listed" if k % 2 == 0 else "not_on_air" for k in range(20, 30)}
        world = World(clock, visits=lambda k: {"6": (200, 250), **({"9": (600, 250)} if k % 3 else {})}, diag=faults)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.jsonl"
            said = []
            record = run.run(bench_for(world, clock), path, "normal", say=said.append)
            stored = json.loads(path.read_text().splitlines()[1])
        lk = record["lookout"]
        passes = [p for p, _ in lk["passes"]]
        self.assertEqual(stored["lookout"]["diag"], lk["diag"])
        for ch in ("6", "9"):
            self.assertEqual([d["pass"] for d in lk["diag"][ch]], passes)
        lost = [p for p in passes if (p, "6") in faults]
        self.assertEqual(len(lost), 10)
        d6, d9 = report.diagnosis(record, "6"), report.diagnosis(record, "9")
        on_air = [p for p in passes if world.live() and p not in lost]
        self.assertEqual(d6["split"]["not_listed"], 5)
        self.assertEqual(d6["split"]["not_on_air"] + d6["split"]["kept"], len(passes) - 5)
        self.assertEqual(d6["listed"], len(lk["control"]["6"]))
        self.assertEqual(d6["split"]["kept"], len(lk["control"]["6"]))
        self.assertEqual((d6["ap_num_median"], d6["taken_short"], d6["records_errors"], d6["scan_errors"]), (45, 0, 0, 0))
        self.assertEqual(d6["heap_low"], 12000 - passes[-1])
        # Channel 9 skipped every third pass.
        self.assertEqual(d9["split"]["not_visited"], sum(1 for p in passes if p % 3 == 0))
        self.assertEqual(d9["split"]["not_listed"] + d9["split"]["not_in_table"], 0)
        out = said[-1]
        self.assertIn(f"  diag ch6: LD in {len(passes)}/{len(passes)} passes; driver listed control {d6['listed']}/{len(passes)}; ", out)
        self.assertIn("on air at the visit, not in the driver's list 5", out)
        self.assertIn("ap_num median 45 (max 45), taken short 0", out)
        self.assertTrue(on_air)

    def test_split_cases(self):
        def line(p, **kw):
            d = {"pass": p, "channel": 6, "visits": 1, "scan_rc": 0, "ap_num": 46, "taken": 46, "records_rc": 0,
                 "heap": 9000, "frames": 30, "control_frames": 0, "control_listed": 0, "over": 0}
            d.update(kw)
            return d
        r = {"lookout": {"passes": [[p, p * 1000] for p in range(1, 9)], "control": {"6": [3, 4, 6], "9": []},
                         "diag": {"6": [line(1, visits=0, records_rc=-1, heap=0), line(2, control_frames=2),
                                        line(3, control_listed=1, control_frames=1), line(4),
                                        line(5, control_listed=1, records_rc=0, taken=40),
                                        line(6), line(7, records_rc=0x101, taken=0, heap=7000, over=46)],
                                  "9": []}}}
        d = report.diagnosis(r, "6")
        self.assertEqual(d["split"], {"no_line": 1, "not_visited": 1, "not_on_air": 1, "not_listed": 1,
                                      "not_in_table": 1, "neighbour": 2, "kept": 1})
        self.assertEqual((d["records_errors"], d["taken_short"], d["heap_low"], d["over_passes"]), (1, 2, 7000, 1))
        self.assertEqual(report.diagnosis(r, "9")["lines"], 0)
        # A receiver without the patch: no block.
        r["lookout"]["diag"] = {"6": [], "9": []}
        self.assertIsNone(report.diagnosis(r, "6"))
        del r["lookout"]["diag"]
        self.assertIsNone(report.diagnosis(r, "6"))
        self.assertEqual(report.diagnosis_lines(r), [])


class Report(unittest.TestCase):
    def test_reproduces_the_historical_comparison(self):
        # The four scanner-returned masks behind the 63-of-80 / 45-of-80 example, as runs.
        historical = json.loads((ROOT / "bench/wifi/historical-scanner-comparison.json").read_text())
        runs = []
        for h in historical:
            sightings = {ch: {str(n): 1 for n in range(20) if h["channels"][ch]["scanner_returned"] >> n & 1} for ch in ("6", "9")}
            runs.append({"label": h["configuration"], "complete": True, "problems": [], "started": "-",
                         "handheld": {"run": None, "running_ms": None, "outcome": None},
                         "nodes": {ch: {"accepted_mask": None, "started_ms": None} for ch in ("6", "9")},
                         "witness": {"6": None, "9": None},
                         "lookout": {"passes": [[1, 130000]], "sightings": sightings, "control": {"6": [1], "9": [1]}}})
        t = report.totals(SCENARIO, runs)
        self.assertEqual((t["candidate"]["6"]["lookout"], t["candidate"]["9"]["lookout"]), (29, 34))
        self.assertEqual((t["normal"]["6"]["lookout"], t["normal"]["9"]["lookout"]), (20, 25))
        out = report.text(SCENARIO, runs)
        self.assertIn("candidate    2 run(s)  ch6 29/40  ch9 34/40  both 63/80", out)
        self.assertIn("normal       2 run(s)  ch6 20/40  ch9 25/40  both 45/80", out)
        self.assertIn("Opposite order: normal candidate candidate normal", out)
        # With no node, witness or start evidence, each miss says what is missing.
        m = report.score(SCENARIO, runs[0])["6"]["misses"][0]
        self.assertIn("start time: the handheld never reported both nodes running", m["missing"])

    def test_command_line(self):
        clock = Clock()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.jsonl"
            run.run(bench_for(World(clock), clock), path, "normal", say=lambda s: None)
            out = subprocess.run([sys.executable, BENCH / "report.py", path], check=True, capture_output=True, text=True).stdout
            self.assertIn("Run 1  label normal  handheld run 7  ended EXPIRED", out)
            js = json.loads(subprocess.run([sys.executable, BENCH / "report.py", path, "--json"], check=True,
                                           capture_output=True, text=True).stdout)
            self.assertEqual(js["runs"][0]["channels"]["6"]["expected"], 20)


if __name__ == "__main__":
    unittest.main(verbosity=1)
