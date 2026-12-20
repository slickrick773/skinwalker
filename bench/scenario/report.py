"""Score the runs of a scenario bench output and print the report.

  python3 bench/scenario/report.py RUN.jsonl [--json]

For each run and each channel: appearances expected, sent (the node's driver took a frame in
the window; only for a node on USB), heard by the witness on that channel (when one was
attached) and heard by Lookout. For each appearance Lookout missed: the evidence present, the
evidence missing, and the cause when the evidence shows one. Then totals by label over the
complete runs, which make the two-configuration comparison when the runs were made in
opposite order (A B B A).

When the receiver had lookout-f4bc4f8-diag.patch, each run also gets a block per channel from
its LD lines: whether the driver listed the channel's control on that channel's own visit,
whether the listener's tap heard the control's frames during the visit, the driver's record
counts and errors, internal memory after the scan, and for each pass where the control was or
was not counted: not on air at the visit, on air but not in the driver's list, or in the list
but not counted in the table.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
SCENARIO = HERE / "overlapping-6-9-v1.json"
CHANNELS = ("6", "9")


def load_scenario(path=SCENARIO):
    raw = Path(path).read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def bits(mask, count):
    return None if mask is None else {n for n in range(count) if mask >> n & 1}


def read_runs(path):
    lines = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    if not lines or lines[0].get("bench") != "scenario":
        raise ValueError(f"{path} is not a scenario bench output")
    return lines[0], lines[1:]


def passes_across(run, start, end):
    """Lookout's published passes whose interval (since the previous one) overlaps [start, end] ms."""
    out, before = [], None
    for number, at in run["lookout"]["passes"]:
        if before is not None and before < end and at > start:
            out.append((number, before, at))
        before = at
    return out


def score_channel(scenario, run, channel):
    apps = scenario["appearances"]
    count = scenario["expected"][channel]
    node = run["nodes"][channel]
    accepted = bits(node.get("accepted_mask"), count)
    witness = bits(run["witness"].get(channel), count)
    lookout = {int(n): p for n, p in run["lookout"]["sightings"][channel].items()}
    pass_at = {number: at for number, at in run["lookout"]["passes"]}
    control = set(run["lookout"]["control"][channel])
    # Window times are from the START command. A node on USB gives its own start; otherwise the
    # start is known only to lie between the command and the handheld seeing both nodes run.
    if node.get("started_ms") is not None:
        shift, spread = node["started_ms"], 0
    else:
        shift, spread = 0, run["handheld"].get("running_ms")
    delays = []
    for n, p in lookout.items():
        if n < len(apps) and p in pass_at:
            delays.append(pass_at[p] - (apps[n]["start_ms"] + shift))
    misses = []
    for a in apps[:count]:
        n = a["ordinal"]
        if n in lookout:
            continue
        start, end = a["start_ms"] + shift, a["end_ms"] + shift + (spread or 0)
        across = passes_across(run, start, end)
        evidence = {"window_ms": [start, end],
                    "sent": None if accepted is None else n in accepted,
                    "witness": None if witness is None else n in witness,
                    "lookout_passes": [{"pass": p, "from_ms": f, "to_ms": t, "control_heard": p in control}
                                       for p, f, t in across]}
        missing = []
        if spread is None:
            missing.append("start time: the handheld never reported both nodes running")
        elif spread:
            missing.append(f"exact start: node {channel} not on USB, start known to {spread} ms")
        if accepted is None:
            missing.append(f"driver acceptance: node {channel} not on USB")
        if witness is None:
            missing.append(f"independent reception: no witness on channel {channel}")
        if evidence["sent"] is False:
            cause = f"not sent: node {channel}'s driver took no frame in this window"
        elif evidence["witness"] is False:
            cause = f"not on air at the witness: the channel {channel} witness heard no frame of it"
        elif not across:
            cause = "Lookout published no pass across the window"
        elif not any(p["control_heard"] for p in evidence["lookout_passes"]):
            cause = (f"Lookout did not visit channel {channel} across the window: its control network "
                     f"was not heard in pass {', '.join(str(p['pass']) for p in evidence['lookout_passes'])}")
        else:
            cause = None
            heard_in = [str(p["pass"]) for p in evidence["lookout_passes"] if p["control_heard"]]
            missing.append(f"visit time within a pass: Lookout heard channel {channel}'s control in pass "
                           f"{', '.join(heard_in)} but does not report when in the pass it was on channel {channel}")
            if evidence["sent"] is None or evidence["witness"] is None:
                missing.append("so whether it was on air is not known")
        misses.append({"ordinal": n, "cause": cause, "evidence": evidence, "missing": missing})
    return {"expected": count,
            "sent": None if accepted is None else len(accepted),
            "witness": None if witness is None else len(witness),
            "lookout": len(lookout),
            "median_delay_ms": None if not delays else int(statistics.median(delays)),
            "misses": misses}


# Why a channel's control was or was not counted in a pass, from the receiver's LD line
# (lookout-f4bc4f8-diag.patch), in the order they are told.
SPLIT = (("no_line", "no LD line"),
         ("not_visited", "not visited (no scan call, or it failed)"),
         ("not_on_air", "not heard on air at the visit"),
         ("not_listed", "on air at the visit, not in the driver's list"),
         ("not_in_table", "in the driver's list, not counted in the table"),
         ("neighbour", "counted from another channel's visit"),
         ("kept", "listed and counted"))


def diagnosis(run, channel):
    """The LD lines of one channel over the run's passes, or None when the receiver gave none."""
    lk = run["lookout"]
    lines = {d["pass"]: d for d in lk.get("diag", {}).get(channel, [])}
    if not any(lk.get("diag", {}).values()):
        return None
    heard = set(lk["control"][channel])
    split = {key: 0 for key, _ in SPLIT}
    passes = [number for number, _ in lk["passes"]]
    for number in passes:
        d = lines.get(number)
        if d is None:
            key = "no_line"
        elif not d["visits"] or d["scan_rc"]:
            key = "not_visited"
        elif d["control_listed"]:
            key = "kept" if number in heard else "not_in_table"
        elif number in heard:
            key = "neighbour"
        elif d["control_frames"]:
            key = "not_listed"
        else:
            key = "not_on_air"
        split[key] += 1
    got = list(lines.values())
    return {"passes": len(passes), "lines": len(got),
            "listed": sum(1 for d in got if d["control_listed"]),
            "tap_heard": sum(1 for d in got if d["control_frames"]),
            "ap_num_median": int(statistics.median(d["ap_num"] for d in got)) if got else None,
            "ap_num_max": max((d["ap_num"] for d in got), default=None),
            "taken_short": sum(1 for d in got if d["taken"] < d["ap_num"]),
            "records_errors": sum(1 for d in got if d["records_rc"] > 0),
            "scan_errors": sum(1 for d in got if d["scan_rc"]),
            "heap_low": min((d["heap"] for d in got if d["visits"]), default=None),
            "frames_median": int(statistics.median(d["frames"] for d in got)) if got else None,
            "over_passes": sum(1 for d in got if d["over"]),
            "split": split}


def diagnosis_lines(run):
    out = []
    for ch in CHANNELS:
        d = diagnosis(run, ch)
        if d is None:
            return []
        n = d["passes"]
        out.append(f"  diag ch{ch}: LD in {d['lines']}/{n} passes; driver listed control {d['listed']}/{n}; "
                   f"tap heard control {d['tap_heard']}/{n}; ap_num median {fmt(d['ap_num_median'])} (max {fmt(d['ap_num_max'])}), "
                   f"taken short {d['taken_short']}; get_ap_records errors {d['records_errors']}; scan errors {d['scan_errors']}; "
                   f"heap low {fmt(d['heap_low'])}; frames median {fmt(d['frames_median'])}; over in {d['over_passes']}")
        out.append("      control by pass: " + ", ".join(f"{text} {d['split'][key]}" for key, text in SPLIT if d["split"][key]))
    return out


def score(scenario, run):
    return {ch: score_channel(scenario, run, ch) for ch in CHANNELS}


def totals(scenario, runs):
    """Lookout and witness counts by label over complete runs, in the order the labels first ran."""
    out = {}
    for run in runs:
        if not run["complete"]:
            continue
        s = score(scenario, run)
        t = out.setdefault(run["label"], {"runs": 0, **{ch: {"expected": 0, "lookout": 0, "witness": 0,
                                                              "witness_expected": 0} for ch in CHANNELS}})
        t["runs"] += 1
        for ch in CHANNELS:
            t[ch]["expected"] += s[ch]["expected"]
            t[ch]["lookout"] += s[ch]["lookout"]
            if s[ch]["witness"] is not None:
                t[ch]["witness"] += s[ch]["witness"]
                t[ch]["witness_expected"] += s[ch]["expected"]
    return out


def opposite_order(runs):
    labels = [r["label"] for r in runs if r["complete"]]
    return len(labels) == 4 and len(set(labels)) == 2 and labels == labels[::-1]


def fmt(value):
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def seconds(ms):
    return f"{ms / 1000:.1f}"


def text(scenario, runs):
    lines = [f"{scenario['scenario']} v{scenario['version']}: {len(runs)} run(s)"]
    for i, run in enumerate(runs, 1):
        h = run["handheld"]
        state = "complete" if run["complete"] else "INCOMPLETE: " + "; ".join(run["problems"])
        lines.append("")
        lines.append(f"Run {i}  label {run['label']}  handheld run {fmt(h.get('run'))}  ended {fmt(h.get('outcome'))}  "
                     f"{run['started']}  {state}")
        lines.append("  ch  expected  sent  witness  lookout  median delay")
        s = score(scenario, run)
        for ch in CHANNELS:
            c = s[ch]
            delay = "-" if c["median_delay_ms"] is None else seconds(c["median_delay_ms"]) + " s"
            lines.append(f"  {ch:<4}{c['expected']:<10}{fmt(c['sent']):<6}{fmt(c['witness']):<9}{c['lookout']:<9}{delay}")
        lk = run["lookout"]
        gaps = [b[1] - a[1] for a, b in zip(lk["passes"], lk["passes"][1:])]
        lines.append(f"  Lookout: {len(lk['passes'])} passes, median {seconds(statistics.median(gaps)) if gaps else '-'} s apart; "
                     f"control heard on 6 in {len(lk['control']['6'])}, on 9 in {len(lk['control']['9'])}; "
                     f"rows replaced {fmt(lk.get('replaced'))}, lost {fmt(lk.get('lost'))}")
        lines.extend(diagnosis_lines(run))
        if h.get("running_ms") is not None:
            lines.append(f"  Start: both nodes running {seconds(h['running_ms'])} s after START"
                         + "".join(f"; node {ch} said started at {seconds(run['nodes'][ch]['started_ms'])} s"
                                   for ch in CHANNELS if run["nodes"][ch].get("started_ms") is not None))
        for ch in CHANNELS:
            for m in s[ch]["misses"]:
                e = m["evidence"]
                passes = ", ".join(f"{p['pass']}{'' if p['control_heard'] else ' (no ch' + ch + ' control)'}"
                                   for p in e["lookout_passes"]) or "none"
                lines.append(f"  miss ch{ch} #{m['ordinal']:02}  {seconds(e['window_ms'][0])}-{seconds(e['window_ms'][1])} s  "
                             f"sent {fmt(e['sent'])}  witness {fmt(e['witness'])}  passes {passes}")
                if m["cause"]:
                    lines.append(f"      cause: {m['cause']}")
                for gap in m["missing"]:
                    lines.append(f"      missing: {gap}")
    t = totals(scenario, runs)
    if t:
        lines.append("")
        lines.append("Totals over complete runs (Lookout; witness where attached)")
        for label, v in t.items():
            both = sum(v[ch]["lookout"] for ch in CHANNELS)
            expected = sum(v[ch]["expected"] for ch in CHANNELS)
            parts = [f"ch{ch} {v[ch]['lookout']}/{v[ch]['expected']}" for ch in CHANNELS]
            witness = [f"ch{ch} {v[ch]['witness']}/{v[ch]['witness_expected']}" for ch in CHANNELS if v[ch]["witness_expected"]]
            lines.append(f"  {label:12} {v['runs']} run(s)  {'  '.join(parts)}  both {both}/{expected}"
                         + (f"   witness {'  '.join(witness)}" if witness else ""))
        complete = [r["label"] for r in runs if r["complete"]]
        if opposite_order(runs):
            lines.append("  Opposite order: " + " ".join(complete) + ". The comparison is complete.")
        else:
            lines.append("  Not yet an opposite-order comparison (want four complete runs, A B B A): have "
                         + (" ".join(complete) or "none") + ".")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path, help="JSONL written by run.py")
    parser.add_argument("--json", action="store_true", help="print the scores as JSON")
    args = parser.parse_args()
    head, runs = read_runs(args.output)
    scenario, digest = load_scenario()
    if head["scenario_sha256"] != digest:
        raise SystemExit(f"{args.output} was made with another version of {SCENARIO.name}")
    if args.json:
        print(json.dumps({"runs": [{"label": r["label"], "complete": r["complete"], "channels": score(scenario, r)}
                                   | {"diagnosis": {ch: diagnosis(r, ch) for ch in CHANNELS}}
                                   for r in runs], "totals": totals(scenario, runs),
                          "opposite_order": opposite_order(runs)}, indent=1))
    else:
        print(text(scenario, runs))


if __name__ == "__main__":
    main()
