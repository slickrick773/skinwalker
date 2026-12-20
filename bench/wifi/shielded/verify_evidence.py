"""Check the archived count-only records against the fixture table and published rule inventory."""
import csv
import hashlib
import json
from pathlib import Path
import re

here = Path(__file__).resolve().parent
raw = (here / "evidence/2026-11-20.jsonl").read_bytes()
if hashlib.sha256(raw).hexdigest() != "39b845df554e07292c9bcaeb2cd0a9e9940e1f9fcc1b564a106adebc5bd84ca6":
    raise ValueError("Historical capture checksum mismatch")
observations = [json.loads(line) for line in raw.splitlines()]
with (here / "cases.csv").open() as source:
    cases = list(csv.DictReader(source))
with (here.parents[2] / "RULES.csv").open() as source:
    rows = list(csv.DictReader(source))
rules = {row["match_evidence"]: row for row in rows if row["rule_group"] == "Vendor prefix"}
# Prefixes Lookout has since dropped: the capture was made against the earlier rules, so the
# case keeps its archived label and tier, and the inventory must carry it as a control instead.
dropped = {row["match_evidence"].split()[0] for row in rows if row["rule_group"] == "Wi-Fi negative control"}
# Routers alerted when the capture was made and mark the row only since Lookout 9b99930:
# the case keeps its archived tier.
retiered = {"CRADLEPOINT", "AIRLINK", "INSEEGO", "PEPLINK"}
table = re.findall(r'\{\{([\d,]+)\},"SYNTH V(\d+)","([^"]+)",(true|false)\}', (here / "batch_cases.h").read_text())
if len(observations) != 91 or len(cases) != 91 or len(table) != 91 or len({c["prefix"] for c in cases}) != 91:
    raise ValueError("Incomplete or duplicate inventory")
for i, (r, c, t) in enumerate(zip(observations, cases, table)):
    addr, number, label, alert = t
    prefix, bits = c["prefix"].split("/")
    actual = bytes(map(int, addr.split(","))).hex().upper()
    rule = rules.get(c["prefix"]) or (c["prefix"].split("/")[0] in dropped and
                                      {"lookout_label": c["label"], "rule_tier": c["tier"]})
    if not rule:
        raise ValueError(f"Case {i} has neither a rule nor a control row")
    if not (i == r["index"] == int(number) == int(c["index"]) and actual.startswith(prefix) and len(prefix)*4 == int(bits)
            and r["label"] == c["label"] == label == rule["lookout_label"] and r["prefix"] == c["prefix"]
            and (c["tier"] == rule["rule_tier"] or (c["label"] in retiered and c["tier"] == "Alert" and rule["rule_tier"] == "Corroborate"))
            and (alert == "true") == (c["tier"] == "Alert")
            and r["attempt"] == 1 and r["passed"] is True and r["receiver"][1] is True
            and r["receiver"][0] >= 1 and r["beacons"] > 0):
        raise ValueError(f"Inconsistent case {i}")
print("91 unique passes; witness counts", min(r["beacons"] for r in observations), "to", max(r["beacons"] for r in observations))
