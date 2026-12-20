"""Send reviewed prefix descriptors in catalog order and verify independent reception."""
import argparse
import csv
import re
import time
from pathlib import Path

import serial
from serial.tools.list_ports import comports


def port(identifier):
    paths = [p.device for p in comports() if (p.serial_number or "").lower() == identifier.lower()]
    if len(paths) != 1:
        raise ValueError("Expected one connected board for the supplied identity")
    return paths[0]


def expect(link, target, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        line = link.readline().strip()
        if line == target:
            return
        if line in (b"V1,FAULT", b"V1,START_FAILED", b"V1,INVALID"):
            raise RuntimeError(line.decode())
    raise TimeoutError(target.decode())


def run(actor, witness, entries):
    for family, prefix in entries:
        actor.reset_input_buffer()
        witness.reset_input_buffer()
        try:
            actor.write(f"START {prefix}\n".encode())
            expect(actor, f"V1,LIVE,{prefix}".encode(), 5)
            expect(witness, f"V1,HEARD,{prefix}".encode(), 8)
        finally:
            actor.write(b"STOP\n")
            expect(actor, b"V1,IDLE", 5)
        print(f"{family} {prefix}/{4 * len(prefix)} received", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", required=True)
    parser.add_argument("--witness", required=True)
    parser.add_argument("--family", help="Select one catalog family, e.g. EF JOHNSON")
    args = parser.parse_args()
    inventory = Path(__file__).resolve().parents[3] / "RULES.csv"
    entries = []
    with inventory.open(newline="") as source:
        for row in csv.DictReader(source):
            if row["rule_group"] != "Vendor prefix":
                continue
            family = row["lookout_label"]
            if args.family and family.casefold() != args.family.casefold():
                continue
            prefix, width = row["match_evidence"].split("/")
            if not re.fullmatch(r"[0-9A-F]+", prefix) or int(width) != 4 * len(prefix) or len(prefix) not in (6, 7, 9):
                raise ValueError("Malformed vendor prefix in inventory")
            entries.append((family, prefix))
    if not entries or args.actor.casefold() == args.witness.casefold():
        parser.error("Select an existing family and two distinct boards")
    with serial.Serial(port(args.actor), 115200, timeout=.2, exclusive=True) as actor, \
         serial.Serial(port(args.witness), 115200, timeout=.2, exclusive=True) as witness:
        actor.write(b"STOP\n")
        expect(actor, b"V1,IDLE", 5)
        run(actor, witness, entries)
    print(f"{len(entries)} prefix descriptors received; actor stopped")
