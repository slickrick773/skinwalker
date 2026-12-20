"""Measure one touchscreen Wi-Fi family run on a fresh shielded receiver and witness."""
import argparse
from contextlib import ExitStack
import csv
import json
import re

from run import HERE, open_bench


def family_pad(label, source=None):
    """The pad's profile number and variant count, from the product's own family table."""
    text = (source or HERE.parents[2] / "src/profiles.h").read_text()
    table = text[text.index("ProfileFamily families[]"):]
    table = table[:table.index("};")]
    # A shielded Wi-Fi case uses a vendorCases address. The BLE pad can
    # have the same display label but its profiles have no such address.
    wifi_ids = {int(profile) for profile in
                re.findall(r'^\s*\{(\d+),[^{}\n]*vendorCases\[\d+\]\.address\}', text, re.M)}
    found = [(int(first), int(count)) for name, first, count in
             re.findall(r'\{"([^"]+)",\s*\{(\d+)[^}]*\},\s*(\d+)\}', table)
             if name == label and int(first) in wifi_ids]
    if len(found) != 1:
        raise ValueError(f"Expected exactly one shielded Wi-Fi family named {label}")
    return found[0]


def family_ids(label):
    text = (HERE.parents[2] / "src/profiles.h").read_text()
    table = text[text.index("ProfileFamily families[]"):]
    for name, ids in re.findall(r'\{"([^"]+)",\s*\{([\d, ]+)\}', table[:table.index("};")]):
        if name == label and 44 <= int(ids.split(",")[0]) < 135:
            return {int(i) for i in ids.split(",")}
    return set()


def family_cases(label):
    profile, variants = family_pad(label)
    with (HERE / "cases.csv").open() as source:
        indices = {int(row["index"]) for row in csv.DictReader(source) if row["label"] == label}
    # A case the product turned into a control (no longer in the family) is not part of the run.
    indices = {i for i in indices if 44 + i in family_ids(label)}
    if not indices or len(indices) != variants:
        raise ValueError(f"{label}: the pad has {variants} variants and the bench cases list {len(indices)}")
    return profile, indices


def measure(bench, indices, require_sweep=False, label="DJI", profile=95):
    if not bench.wait(lambda: bench.scan and bench.witness_ready, 45):
        raise RuntimeError("Receivers did not become ready")
    if require_sweep and not bench.wait(lambda: any(n > 1 and ch1 for n, ch1 in bench.sweeps.values()), 30):
        raise RuntimeError("No completed multichannel pass that visited channel one")
    if indices.intersection(bench.rows) or indices.intersection(bench.counts):
        raise RuntimeError(f"{label} baseline is occupied; restart both receivers")
    bench.actor_lines.clear()
    print(f"READY: tap the {label} pad once in family mode and let the run expire.", flush=True)
    begin = re.compile(rf"RUN,begin=(\d+),profile={profile},individual=0")
    def find_start():
        return next((m for line in bench.actor_lines if (m := begin.fullmatch(line))), None)
    if not bench.wait(find_start, 300):
        raise RuntimeError(f"{label} family start was not observed")
    token = int(find_start()[1])
    first_pass = len(bench.passes)
    def finished():
        return any(line.startswith(f"RUN,end={token},fault=") for line in bench.actor_lines)
    if not bench.wait(finished, 735) or f"RUN,end={token},fault=0" not in bench.actor_lines:
        raise RuntimeError("Run failed or ended without a matching token")
    if "EMU,expired=1" not in bench.actor_lines:
        raise RuntimeError("Stopped before automatic expiry")
    cutoff = len(bench.passes)
    if not bench.wait(lambda: len(bench.passes) > cutoff, 25):
        raise RuntimeError("Missing final receiver scan")
    passes = bench.passes[first_pass:]
    if len(passes) < 2 or any(not ok for _, ok in passes) or any(b[0] != a[0]+1 for a,b in zip(passes, passes[1:])):
        raise RuntimeError("Receiver scan continuity incomplete")
    visits = [bench.sweeps.get(number, (0, False)) for number, _ in passes]
    if require_sweep and not all(n > 1 and ch1 for n, ch1 in visits):
        raise RuntimeError("Multichannel coverage missing on a measured pass")
    witness = sorted(indices.intersection(bench.counts))
    heard = sorted(indices.intersection(bench.rows))
    matched = sorted(i for i in heard if bench.rows[i][1])
    # Zero sightings with no independent observation cannot establish a working run.
    if not witness:
        raise RuntimeError(f"Independent witness heard no {label} fixture")
    counts = {i:bench.counts.get(i,0) for i in sorted(indices)}
    sightings = {i:bench.rows.get(i,(0,False))[0] for i in sorted(indices)}
    # Heard and matched are Lookout's; the last count is the independent witness's.
    bench.send("actor", f"RESULT,{token},{1 if heard else 2},0,{len(heard)},{len(indices)},{len(matched)},{len(witness)}\n")
    ack = bench.wait(lambda: f"RUN,receipt={token}" in bench.actor_lines, 5)
    result = dict(family=label, expected=len(indices), witness_ordinals=witness, lookout_ordinals=heard,
                  classified_as_expected=matched, receiver_passes=len(passes), receipt_acknowledged=ack)
    if require_sweep:
        result.update(channels_scanned_per_pass=[n for n, _ in visits], visited_channel_one_each_pass=True,
                      witness_beacons=counts, lookout_sightings=sightings,
                      actor_run=token, timing_records=[line for line in bench.actor_lines if line.startswith("EMU,profile=")])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for role in ("actor", "witness", "receiver", "output"):
        parser.add_argument("--"+role, required=True)
    parser.add_argument("--family", required=True, help="family label as the pad shows it, for example DJI")
    parser.add_argument("--require-sweep", action="store_true")
    args = parser.parse_args()
    profile, indices = family_cases(args.family)
    with ExitStack() as stack:
        out = stack.enter_context(open(args.output,"x"))
        result = measure(open_bench(stack,args),indices,args.require_sweep,args.family,profile)
        json.dump(result,out,indent=2)
        out.write("\n")
        print(result)
        if not result["receipt_acknowledged"]:
            raise SystemExit("Skinwalker did not acknowledge the run receipt")
