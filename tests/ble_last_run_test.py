import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ble_last_run import ScanReport, run
from unittest.mock import patch

class Port:
    def __init__(self, frames):
        self.frames = list(frames)
        self.sent = []

    def read(self, size):
        return self.frames.pop(0).encode() if self.frames else b""

    def write(self, raw):
        self.sent.append(raw)

def scan(number, mask):
    return [number, 0, mask, 2, 2, 97, 2, -1, -1, -1, -1]

report = ScanReport(10)
report.observe(scan(11, 1), True, {1})
report.observe(scan(12, 2), True, {1})
report.observe(scan(13, 1), False, {1})
assert report.finish([10, 13, 0]) == (2, 0)  # Target absent from the complete interior pass.
for end in ([10, 12, 0], [10, 13, 1]):
    report = ScanReport(10)
    report.observe(scan(11, 0), True, {1})
    report.observe(scan(13, 1), True, {1})
    assert report.finish(end) == (0, 0)

# A missing idle pass does not invalidate a later, uninterrupted transmission.
report = ScanReport(10)
report.observe(scan(12, 0), False, {1})
report.observe(scan(13, 0), True, {1})
report.observe(scan(14, 1), True, {1})
assert report.finish([10, 14, 0]) == (1, 3)
assert report.run_complete and not report.complete

tx = Port(["", "RUN,begin=8,profile=1,individual=0\n", "", "RUN,end=8,fault=0\n", "RUN,receipt=8\n"])
rx = Port(["BF1,SYNC,0\n", "BF1,ARM,11,0\n", "BF1,P,11," + ",".join(map(str,scan(1,0))) + "\n",
           "BF1,P,11," + ",".join(map(str,scan(2,2))) + "\n", "BF1,END,11,0,2,0\n"])
with patch("ble_last_run.time.time", return_value=11):
    result = run(tx,rx,5)
assert result["observed_variants"] == [18] and result["highest_observed_tier"] == "HIGH"
assert rx.sent == [b"SYNC\n", b"ARM,11\n", b"END,11\n"] and tx.sent == [b"RESULT,8,1,3,1,4,1\n"]
print("Last Run bridge: boundaries, dropped passes and grouped receipt verified")

# A fault is cleaned up even when a new client starts within the same second.
bad_tx = Port(["", "RUN,begin=8,profile=1,individual=0\n", "RUN,end=8,fault=1\n"])
bad_rx = Port(["BF1,SYNC,11\n", "BF1,ARM,12,0\n"])
with patch("ble_last_run.time.time", return_value=11):
    try:
        run(bad_tx, bad_rx, 5)
    except RuntimeError as error:
        assert "radio fault" in str(error)
    else:
        raise AssertionError("Faulted run accepted")
assert bad_rx.sent == [b"SYNC\n", b"ARM,12\n", b"END,12\n"]

for mask, expected in [(128,(1,1)), (0,(2,0))]:
    tracker = ScanReport(10)
    for scan_number in (11,12):
        tracker.observe([scan_number,0,mask] + [-1,-1]*7 + [3,0],True,{27})
    assert tracker.finish([10,12,0]) == expected
legacy = ScanReport(10)
legacy.observe(scan(11,0),True,{27})
assert legacy.finish([10,11,0]) == (0,0)

# A Tracker 08C3 capture on the extended receiver yields a run-bound receipt.
tracker_fields = ",".join(map(str, [-1,-1]*7 + [3,0]))
tx = Port(["", "RUN,begin=28,profile=27,individual=1\n", "", "RUN,end=28,fault=0\n", "RUN,receipt=28\n"])
rx = Port(["BF1,SYNC,0\n", "BF1,ARM,11,0\n", f"BF1,P,11,1,0,128,{tracker_fields}\n",
           f"BF1,P,11,2,0,128,{tracker_fields}\n", "BF1,END,11,0,2,0\n"])
with patch("ble_last_run.time.time", return_value=11):
    summary = run(tx,rx,5)
assert summary["run_complete"] and summary["observed_variants"] == [27]
assert tx.sent == [b"RESULT,28,1,1,1,1,1\n"]
