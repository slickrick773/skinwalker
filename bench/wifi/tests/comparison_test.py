import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare import compare

runs = [dict(configuration=config, scenario="overlapping-6-9-v1",
             channels={"6": {"scanner_returned": mask}, "9": {}})
        for config, mask in zip(("normal", "candidate", "candidate", "normal"), (1, 7, 0, 3))]
result = compare(runs)
assert result["totals"]["normal"]["6"] == {"scheduled": 40, "scanner_returned": 3}
assert result["totals"]["candidate"]["6"]["scanner_returned"] == 3
assert result["runs"][2]["channels"]["6"]["scanner_returned"] == 0
assert result["totals"]["normal"]["9"]["scanner_returned"] is None
for bad in (runs[:3], [runs[0]] * 4):
    try:
        compare(bad)
    except ValueError:
        continue
    raise AssertionError("accepted invalid order")
print("Opposite-order scores, missing captures and zero catches verified.")
