import csv
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "bench/wifi/shielded"))
from family_pad import family_cases, family_pad, measure

assert family_pad("DJI") == (95, 9) and family_pad("MOTOROLA SOL") == (68, 7)
with (root / "bench/wifi/shielded/cases.csv").open() as source:
    labels = {row["label"] for row in csv.DictReader(source)}
for label in labels:
    family_cases(label)
assert family_cases("AXON") == (47, {3})
assert family_cases("WATCHGUARD VID") == (44, {0})
for missing in ("NO SUCH FAMILY", "", "TRACKER"):
    try:
        family_pad(missing)
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown family accepted")


class Bench:
    """A scripted bench: each wait() call plays the next step of one family run."""
    def __init__(self, profile, token, witness, heard, matched, fault=0):
        self.scan = self.witness_ready = True
        self.rows, self.counts, self.sweeps = {}, {}, {}
        self.passes, self.actor_lines, self.sent = [(1, True)], [], []
        self.steps = [
            lambda: None,
            lambda: self.actor_lines.append(f"RUN,begin={token},profile={profile},individual=0"),
            lambda: (self.passes.append((2, True)), self.counts.update({i: 5 for i in witness}),
                     self.rows.update({i: (1, i in matched) for i in heard}),
                     self.actor_lines.extend(["EMU,expired=1", f"RUN,end={token},fault={fault}"])),
            lambda: self.passes.append((3, True)),
            lambda: self.actor_lines.append(f"RUN,receipt={token}"),
        ]

    def send(self, role, message):
        self.sent.append((role, message))

    def wait(self, predicate, timeout):
        if self.steps:
            self.steps.pop(0)()
        return bool(predicate())


profile, single = family_cases("AXON")
for token, heard, receipt in [(20, single, "1,0,1,1,1,1"), (21, set(), "2,0,0,1,0,1")]:
    bench = Bench(profile, token, single, heard, heard)
    result = measure(bench, single, label="AXON", profile=profile)
    assert result["receipt_acknowledged"] and result["expected"] == 1
    assert bench.sent == [("actor", f"RESULT,{token},{receipt}\n")]

# A tap on the BLE AXON family must never produce a Wi-Fi measurement.
bench = Bench(9, 22, single, single, single)
try:
    measure(bench, single, label="AXON", profile=profile)
except RuntimeError:
    assert not bench.sent
else:
    raise AssertionError("BLE AXON accepted by Wi-Fi runner")

indices = set(range(40, 47))
bench = Bench(68, 7, witness=indices, heard={40, 41, 43}, matched={40, 43})
result = measure(bench, indices, label="MOTOROLA SOL", profile=68)
assert bench.sent == [("actor", "RESULT,7,1,0,3,7,2,7\n")]
assert result["family"] == "MOTOROLA SOL" and result["expected"] == 7 and result["receipt_acknowledged"]
assert result["lookout_ordinals"] == [40, 41, 43] and result["classified_as_expected"] == [40, 43]

# Lookout heard none while the witness heard all: observed absent, zero of seven.
bench = Bench(68, 8, witness=indices, heard=set(), matched=set())
measure(bench, indices, label="MOTOROLA SOL", profile=68)
assert bench.sent == [("actor", "RESULT,8,2,0,0,7,0,7\n")]

# Another family's pad, a radio fault, or a silent witness is not a measurement.
for bench in (Bench(95, 9, indices, indices, indices), Bench(68, 9, indices, indices, indices, fault=1),
              Bench(68, 9, set(), indices, indices)):
    try:
        measure(bench, indices, label="MOTOROLA SOL", profile=68)
    except RuntimeError:
        assert not bench.sent
    else:
        raise AssertionError("Invalid run accepted")
print("Family runner: any listed Wi-Fi family, heard, matched and witness counts in the receipt")
