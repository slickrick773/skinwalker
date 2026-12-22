"""Run the v1 overlapping two-channel fixture twice, observing one channel per run."""
import argparse
from contextlib import ExitStack
import json
import re
import time


def field(report, key):
    return next((int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", report) if k == key), None)


def windows(mask):
    if mask is None:
        return None
    if not 0 <= mask < (1 << 20):
        raise ValueError("invalid target-window mask")
    return bin(mask).count("1")


def read_reports(ports, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        for role, port in ports.items():
            line = port.readline().decode("ascii", errors="replace").strip()
            if line.startswith(("WITNESS,", "WIFI_BENCH,", "PULSE,")):
                yield role, line


def stop(ports):
    errors = []
    for role, port in ports.items():
        try:
            port.write(b"0")
        except OSError as exc:
            errors.append(f"{role}: {exc}")
    idle = set()
    for role, line in read_reports(ports, 5):
        if (role == "witness" and field(line, "channel") == 0 or
                role != "witness" and field(line, "live") == 0):
            idle.add(role)
            if len(idle) == len(ports):
                break
    if errors or idle != set(ports):
        raise RuntimeError(f"STOP unconfirmed for {set(ports) - idle}: {errors}")


def trial(ports, channel):
    started, ended = set(), set()
    accepted = heard = background_failed = None
    try:
        stop(ports)
        identified = set()
        for role, line in read_reports(ports, 4):
            if (role in (6, 9) and field(line, "role") == role and
                    field(line, "version") == 1 and field(line, "ready") == 1):
                identified.add(role)
            if identified == {6, 9}:
                break
        if identified != {6, 9}:
            raise RuntimeError("actor role, scenario version or readiness unconfirmed")
        ports["witness"].write(str(channel).encode())
        if not any(role == "witness" and field(line, "ready") == 1 and
                   field(line, "channel") == channel and field(line, "heard") == 0
                   for role, line in read_reports(ports, 4)):
            raise RuntimeError("fixed receiver did not arm")
        begin = time.monotonic()
        for actor in (6, 9):
            ports[actor].write(b"l")
        for role, line in read_reports(ports, 127):
            elapsed = time.monotonic() - begin
            if field(line, "start_failed") or field(line, "error"):
                raise RuntimeError(f"hardware fault on {role}")
            if field(line, "started"):
                if role != field(line, "channel"):
                    raise RuntimeError("actor channel mismatch")
                started.add(role)
            if elapsed > 4 and started != {6, 9}:
                raise RuntimeError("partial group start")
            if role in started and field(line, "live") == 0:
                if field(line, "elapsed_ms") < 120000:
                    raise RuntimeError("early stop")
                ended.add(role)
            if role == channel and role in started and field(line, "offered") is not None:
                accepted = field(line, "offered")
            if role == 6 and role in started and field(line, "failed") is not None:
                background_failed = field(line, "failed")
            if role == "witness" and field(line, "channel") == channel:
                heard = field(line, "heard")
                if ended == {6, 9}:
                    break
        else:
            raise RuntimeError("missing end-of-run evidence")
        if accepted is None or heard is None:
            raise RuntimeError("missing target counters")
    finally:
        print(json.dumps(dict(scenario="overlapping-6-9-v1", channel=channel, scheduled=20,
                              driver_accepted=windows(accepted) if channel in ended else None,
                              independently_heard=windows(heard) if ended == {6, 9} else None,
                              background_rejections=background_failed)), flush=True)
        stop(ports)


def main():
    import serial
    from serial.tools.list_ports import comports
    parser = argparse.ArgumentParser(description=__doc__)
    for role in ("actor6", "actor9", "witness"):
        parser.add_argument("--" + role, required=True, help="confirmed USB serial number")
    args = parser.parse_args()
    devices = {p.serial_number.casefold(): p.device for p in comports() if p.serial_number}
    roles = {6: args.actor6, 9: args.actor9, "witness": args.witness}
    if len(set(s.casefold() for s in roles.values())) != 3:
        parser.error("three distinct boards required")
    with ExitStack() as stack:
        ports = {role: stack.enter_context(serial.Serial(devices[number.casefold()], 115200,
                 timeout=.025, write_timeout=1, exclusive=True)) for role, number in roles.items()}
        for channel in (6, 9):
            trial(ports, channel)


if __name__ == "__main__":
    main()
