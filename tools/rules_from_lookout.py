"""Regenerate RULES.csv from Lookout's shipped rules at the commit in lookout-rules.pin.

Rows already in RULES.csv keep their emitter and board evidence; a rule new to the
pin gets an empty emitter and "Uncovered". Run from anywhere: python3 tools/rules_from_lookout.py
"""
import csv
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root.parent / "lookout"
revision = (root / "lookout-rules.pin").read_text().strip()
TIERS = {"watchAlert": "Alert", "watchWarn": "Warn", "watchCorroborate": "Corroborate"}
FIELDS = ["rule_group", "lookout_label", "match_evidence", "rule_tier",
          "skinwalker_emitter", "controlled_board_evidence", "lookout_source"]


def show(path):
    return subprocess.check_output(["git", "-C", receiver, "show", f"{revision}:{path}"], text=True)


def prefixes():
    for number, line in enumerate(show("firmware/ws_c5_35/src/watchlist_data.h").splitlines(), 1):
        m = re.match(r'\s*\{\{([^}]*)\},"([^"]*)",(\d+),skateboard::core::(\w+)\},\s*//\s*(.*)', line)
        if not m:
            continue
        hexes = "".join(b.strip()[2:] for b in m[1].split(","))
        bits = int(m[3])
        yield ("Vendor prefix", m[2], f"{hexes[:bits // 4]}/{bits}", TIERS[m[4]],
               f"watchlist_data.h L{number}", m[5].split(",")[0].strip())


def ble():
    family = ""
    for number, line in enumerate(show("src/ble_watchlist.h").splitlines(), 1):
        comment = re.match(r"\s*//\s*(.*)", line)
        if comment and comment[1] and comment[1][0].isupper() and ":" in comment[1][:40]:
            family = comment[1].split(":")[0].strip()
        m = re.match(r'\s*\{([^,]+),"([^"]*)","([^"]*)",recon::(\w+)(?:,([^,}]+))?(?:,([^,}]+))?(?:,([^,}]+))?(?:,([^,}]+))?\}', line)
        if not m:
            continue
        company, name, label, tier, service, maker, minutes, shape = m.groups()
        parts = []
        if name:
            parts.append("name starts " + name)
        if company.strip() != "recon::noCompany":
            parts.append("company " + company.strip())
        if service and service.strip() not in ("0",):
            parts.append("service " + service.strip())
        if maker and maker.strip() not in ("0xFFFF",):
            parts.append("maker bytes " + maker.strip())
        if shape:
            shapes = {"recon::nameDatedSerial": "name is a dated serial",
                      "recon::nameEightMore": "then eight letters or digits and no more"}
            if shape.strip() not in shapes:
                raise ValueError("Unknown shape of name: " + shape)
            parts.append(shapes[shape.strip()])
        tier_text = TIERS[tier] + ("; HIGH after 10 min" if minutes and minutes.strip() != "0" else "")
        yield ("BLE advertisement", label, " + ".join(parts), tier_text,
               f"ble_watchlist.h L{number}", family)


def names():
    for number, line in enumerate(show("src/name_watchlist.h").splitlines(), 1):
        m = re.match(r'\s*\{"([^"]*)","([^"]*)",recon::(\w+)(,recon::networkRemoteId)?(,0,recon::nameFourDigits)?\}', line)
        if not m:
            if re.match(r'\s*\{"', line):
                raise ValueError("A name line this does not read: " + line.strip())
            continue
        if m[5]:
            yield ("Wi-Fi name", m[2], "SSID is " + m[1] + " and four digits", TIERS[m[3]], f"name_watchlist.h L{number}", "")
        elif m[4]:
            yield ("Wi-Fi frame", m[2], "Wi-Fi Remote ID flag", TIERS[m[3]], f"name_watchlist.h L{number}", "")
        else:
            yield ("Wi-Fi name", m[2], "SSID / requested SSID starts " + m[1], TIERS[m[3]],
                   f"name_watchlist.h L{number}", "")


def main():
    path = root / "RULES.csv"
    with path.open(newline="") as source:
        old = list(csv.DictReader(source))
    kept = {(r["rule_group"], r["match_evidence"]): r for r in old}
    rows = []
    for group, label, evidence, tier, where, family in (*prefixes(), *ble(), *names()):
        before = kept.get((group, evidence))
        rows.append({"rule_group": group, "lookout_label": label, "match_evidence": evidence,
                     "rule_tier": tier,
                     "skinwalker_emitter": before["skinwalker_emitter"] if before else "",
                     "controlled_board_evidence": before["controlled_board_evidence"] if before else "Uncovered",
                     "lookout_source": where})
    for r in old:
        if "negative control" in r["rule_group"]:
            rows.append({k: r[k] for k in FIELDS})
    with path.open("w", newline="") as target:
        writer = csv.DictWriter(target, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    controls = sum("negative control" in r["rule_group"] for r in rows)
    print(len(rows), "rows:", len(rows) - controls, "rules and", controls, "controls;",
          sum(r["controlled_board_evidence"] == "Uncovered" for r in rows), "uncovered")


main()
