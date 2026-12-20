"""Fold rule-bench results into RULES.csv's evidence column and COVERAGE.md.

  python3 bench/rules/fold.py RUN.jsonl [MORE.jsonl ...] [--date YYYY-MM-DD]

For each rule with a result, its controlled_board_evidence becomes what the run showed:
the witness count and Lookout's label, tier and alert flag. A rule that missed on both
attempts says so and keeps its desk check. Only rows still desk-checked are rewritten; an
earlier board result is never replaced. Rules without a result are left alone, so a
partial run folds in cleanly. COVERAGE.md's "Where it stands" counts are recomputed and its
unattended-bench section (between the rules-bench markers) is rewritten.

Results with Lookout sweeping (run_all.py --sweep, any channel) do not touch that text. Each
such rule gets one note at the end of its evidence, kept up to date across folds: the channels
it passed on and the channels it missed on. A channel once passed stays passed. COVERAGE.md's
channel section (between the rules-bench-channels markers) is rebuilt from those notes, so
folding one channel's file keeps what earlier folds recorded.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from run_all import load_cases, record_key  # noqa: E402

TIER_WORDS = {0: "Alert", 1: "Corroborate", 2: "Warn", -1: "no match"}
START, END = "<!-- rules-bench:start -->", "<!-- rules-bench:end -->"
DESK = "Desk rule check only"
CH_START, CH_END = "<!-- rules-bench-channels:start -->", "<!-- rules-bench-channels:end -->"
NOTE = re.compile(r"; Lookout sweeping, unattended bench as of (\d{4}-\d{2}-\d{2}): (.*)$")


def results(paths, digest):
    """The deciding attempt per rule key, channel and receiver mode: the passing one, else the last miss."""
    final = {}
    for path in paths:
        lines = Path(path).read_text().splitlines()
        if not lines or json.loads(lines[0]).get("cases_sha256") != digest:
            raise ValueError(f"{path}: not made with the current bench/rules/cases.csv")
        for line in lines[1:]:
            r = json.loads(line)
            key = (r["rule_group"], r["match_evidence"]) + record_key(r)
            if key[3] == "pinned" and key[2] != 1:
                raise ValueError(f"{path}: a result on channel {key[2]} with Lookout held on channel 1")
            if key not in final or not final[key]["passed"]:
                final[key] = r
    return final


def evidence(r, date, receiver):
    w = r["witness"]["good"]
    if r["passed"]:
        lk = r["lookout"]
        alert = "alert" if lk["alert"] else "row marked, no alert"
        return (f"Unattended bench {date}: witness {w} frames meeting the rule; Lookout {receiver} "
                f"{lk['label']} {TIER_WORDS[lk['tier']]}, {alert}; attempt {r['attempt']}")
    lk = r["lookout"]
    said = "not listed" if lk is None else f"{lk['label'] or 'no label'} {TIER_WORDS[lk['tier']]}"
    return (f"{DESK}; unattended bench {date} missed twice: witness {w} frames meeting the rule, "
            f"{r['witness']['bad']} not; Lookout {receiver} {said}")


def stand_table(rows):
    groups = [("Vendor prefix", ("Vendor prefix",)), ("BLE advertisement", ("BLE advertisement",)),
              ("Wi-Fi name and frame", ("Wi-Fi name", "Wi-Fi frame")),
              ("Negative controls", ("BLE negative control", "Wi-Fi negative control"))]
    lines = ["| Rule group | Rows | With a board result | Desk rule check only |", "|---|---|---|---|"]
    for title, members in groups:
        mine = [r for r in rows if r["rule_group"] in members]
        desk = sum(r["controlled_board_evidence"].startswith(DESK) for r in mine)
        lines.append(f"| {title} | {len(mine)} | {len(mine) - desk} | {desk} |")
    return "\n".join(lines)


def section(final, date, receiver):
    by_kind = {}
    for r in final.values():
        k = by_kind.setdefault(r["kind"], [0, 0])
        k[0] += r["passed"]
        k[1] += 1
    names = {"vendor": "Vendor prefix", "ble": "BLE advertisement", "wifi": "Wi-Fi name"}
    out = [START, "## Unattended rule bench", "",
           f"Folded {date} by `bench/rules/fold.py`. The handheld sent each case alone through its USB "
           f"`START` command (the opened pad's start), on Wi-Fi channel 1 or BLE; the XIAO witness counted "
           f"frames from the case's address that meet the rule as written in RULES.csv; Lookout {receiver} "
           "with the readout patch in `bench/rules` listed the row with its label, tier and alert flag. "
           "Pass needs both. Alert-after-ten-minutes rules were judged at their first tier only.", "",
           "| Kind | Passed | Run |", "|---|---|---|"]
    for kind in ("vendor", "ble", "wifi"):
        if kind in by_kind:
            out.append(f"| {names[kind]} | {by_kind[kind][0]} | {by_kind[kind][1]} |")
    misses = [r for r in final.values() if not r["passed"]]
    if misses:
        out += ["", "Missed on both attempts: " + "; ".join(
            f"{r['match_evidence']} (witness {r['witness']['good']}, Lookout "
            f"{'not listed' if r['lookout'] is None else (r['lookout']['label'] or 'no label')})" for r in misses) + "."]
    out.append(END)
    return "\n".join(out)


def channel_words(channels):
    return ("channel " if len(channels) == 1 else "channels ") + ", ".join(map(str, sorted(channels)))


def read_note(text):
    """The evidence without its sweep note, and the note's (date, passed, missed) channel sets."""
    m = NOTE.search(text)
    if not m:
        return text, None, set(), set()
    found = {}
    for part in m[2].split("; "):
        word, _, rest = part.partition(" on ")
        found[word] = {int(n) for n in re.findall(r"\d+", rest)}
    return text[:m.start()], m[1], found.get("passed", set()), found.get("missed", set())


def write_note(text, date, passed, missed):
    parts = []
    if passed:
        parts.append("passed on " + channel_words(passed))
    if missed:
        parts.append("missed on " + channel_words(missed))
    return f"{text}; Lookout sweeping, unattended bench as of {date}: " + "; ".join(parts)


def channel_section(rows, date, receiver):
    passed, missed, noted = {}, {}, 0
    for row in rows:
        _, _, ok, miss = read_note(row["controlled_board_evidence"])
        noted += bool(ok or miss)
        for c in ok:
            passed[c] = passed.get(c, 0) + 1
        for c in miss:
            missed[c] = missed.get(c, 0) + 1
    out = [CH_START, "## Unattended rule bench, Lookout sweeping", "",
           f"Folded {date} by `bench/rules/fold.py` from runs with `run_all.py --sweep`. Lookout {receiver} "
           "with `bench/rules/lookout-f4bc4f8-sweep.patch`: its scan as shipped, every channel in turn, Nodes off. "
           "The handheld sent each Wi-Fi case alone on the channel named, on until STOP; the witness listened "
           "on that channel. Pass needs both, as above. Each rule's RULES.csv evidence ends with the channels "
           f"it passed and missed on. {noted} rules have a result.", "",
           "| Channel | Rules passed | Missed on both attempts |", "|---|---|---|"]
    for c in sorted(set(passed) | set(missed)):
        out.append(f"| {c} | {passed.get(c, 0)} | {missed.get(c, 0)} |")
    out.append(CH_END)
    return "\n".join(out)


def fold(paths, date, rules_path=ROOT / "RULES.csv", coverage_path=ROOT / "COVERAGE.md"):
    _, digest = load_cases()
    everything = results(paths, digest)
    final = {k[:2]: r for k, r in everything.items() if k[2:] == (1, "pinned")}
    swept = {}
    for k, r in everything.items():
        if k[3] == "sweep":
            swept.setdefault(k[:2], {})[k[2]] = r["passed"]
    receiver = "`" + (ROOT / "lookout-rules.pin").read_text().strip()[:7] + "`"
    with open(rules_path, newline="") as source:
        reader = csv.DictReader(source)
        fields, rows = reader.fieldnames, list(reader)
    changed = 0
    for row in rows:
        before = row["controlled_board_evidence"]
        key = (row["rule_group"], row["match_evidence"])
        r = final.get(key)
        if r is not None and row["controlled_board_evidence"].startswith(DESK):
            # Only desk-checked rows are rewritten; an earlier board result stays. A sweep note stays.
            body, when, ok, miss = read_note(row["controlled_board_evidence"])
            text = evidence(r, date, receiver.strip("`"))
            row["controlled_board_evidence"] = write_note(text, when, ok, miss) if when else text
        if key in swept:
            body, _, ok, miss = read_note(row["controlled_board_evidence"])
            ok = ok | {c for c, p in swept[key].items() if p}
            miss = (miss | {c for c, p in swept[key].items() if not p}) - ok
            row["controlled_board_evidence"] = write_note(body, date, ok, miss)
        changed += row["controlled_board_evidence"] != before
    with open(rules_path, "w", newline="") as target:
        writer = csv.DictWriter(target, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    text = Path(coverage_path).read_text()
    text = re.sub(r"\| Rule group \| Rows \| With a board result \| Desk rule check only \|\n(?:\|.*\|\n)+",
                  stand_table(rows) + "\n", text, count=1)
    if final:
        block = section(final, date, receiver)
        if START in text:
            text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
        else:
            text = text.rstrip("\n") + "\n\n" + block + "\n"
    if swept:
        block = channel_section(rows, date, receiver)
        if CH_START in text:
            text = text[:text.index(CH_START)] + block + text[text.index(CH_END) + len(CH_END):]
        elif END in text:
            at = text.index(END) + len(END)
            text = text[:at] + "\n\n" + block + text[at:]
        else:
            text = text.rstrip("\n") + "\n\n" + block + "\n"
    Path(coverage_path).write_text(text)
    passed = sum(r["passed"] for r in everything.values())
    return changed, passed, len(everything)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="+")
    parser.add_argument("--date", default=time.strftime("%Y-%m-%d"))
    args = parser.parse_args()
    changed, passed, total = fold(args.results, args.date)
    print(f"{passed}/{total} results passed (a rule on each channel counts once); "
          f"{changed} RULES.csv rows rewritten; COVERAGE.md updated")


if __name__ == "__main__":
    main()
