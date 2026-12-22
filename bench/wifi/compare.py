"""Score four overlapping-6-9-v1 receiver captures in counterbalanced order."""
import argparse
import json
from pathlib import Path

CHANNELS = ("6", "9")
WINDOWS = 20
STAGES = ("driver_accepted", "independently_heard", "scanner_returned", "delivered", "alerted")


def count(mask):
    if mask is None:
        return None
    if type(mask) is not int or not 0 <= mask < 1 << WINDOWS:
        raise ValueError("expected a 20-window ordinal mask or null")
    return bin(mask).count("1")


def compare(runs):
    order = [r["configuration"] for r in runs]
    if len(order) != 4 or order != order[::-1] or set(order) != {"normal", "candidate"}:
        raise ValueError("supply four runs in opposite pair order")
    results = []
    for run in runs:
        if run["scenario"] != "overlapping-6-9-v1" or set(run["channels"]) != set(CHANNELS):
            raise ValueError("each run requires the same scenario and both channels")
        channels = {}
        for ch, masks in run["channels"].items():
            if set(masks) - set(STAGES):
                raise ValueError("unknown observation stage")
            channels[ch] = {stage: count(masks.get(stage)) for stage in STAGES}
        results.append(dict(configuration=run["configuration"], scheduled_per_channel=WINDOWS,
                            channels=channels))
    totals = {}
    for config in ("normal", "candidate"):
        pair = [r for r in results if r["configuration"] == config]
        totals[config] = {}
        for ch in CHANNELS:
            values = [r["channels"][ch]["scanner_returned"] for r in pair]
            totals[config][ch] = dict(scheduled=2 * WINDOWS,
                                      scanner_returned=None if None in values else sum(values))
    return dict(scenario="overlapping-6-9-v1", runs=results, totals=totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="JSON array of four ordered runs")
    args = parser.parse_args()
    print(json.dumps(compare(json.loads(args.capture.read_text())), indent=2))
