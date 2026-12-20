"""Measure returned ordinals using two window actors and a USB-tethered scanning node."""
import argparse
import json
import re
import time
from contextlib import ExitStack
from pathlib import Path


def fields(line):
    return {key: int(value) for key, value in re.findall(r"(\w+)=(-?\d+)", line)}


def capture(ports, run_id, drain_seconds=10):
    buffers = {role: bytearray() for role in ports}

    def records(seconds):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            for role, port in ports.items():
                buf = buffers[role]
                buf.extend(port.read(4096))
                while b"\n" in buf:
                    raw, _, rest = buf.partition(b"\n")
                    buf[:] = rest
                    text = raw.rstrip(b"\r").decode("ascii", "replace")
                    if text.startswith(("PULSE,", "WIFI_BENCH,", "NR1,", "NODE,")):
                        yield role, text
                if len(buf) > 8192:
                    raise RuntimeError("Incomplete serial record")
            time.sleep(.015)

    def scanner(command, state):
        for attempt in range(4):
            ports["scanner"].write((command + "\n").encode())
            for role, text in records(3):
                if role == "scanner" and re.fullmatch(r"NR1,(?:\d+,){6}\d+", text):
                    ok, token, status, *values = map(int, text.split(",")[1:])
                    if ok == 1 and token == run_id and status == state:
                        return values
        raise RuntimeError("Missing scanner acknowledgment for " + command.split(",")[0])

    def stop():
        idle = set()
        for channel in (6, 9):
            ports[channel].write(b"0")
        for role, text in records(5):
            if role in (6, 9) and text.startswith("WIFI_BENCH,") and fields(text).get("live") == 0:
                idle.add(role)
                if len(idle) == 2:
                    return
        raise RuntimeError("Both actors did not confirm idle")

    stop()
    ready = set()
    for role, text in records(4):
        f = fields(text)
        if role in (6, 9) and f.get("role") == role and f.get("ready") == f.get("version") == 1:
            ready.add(role)
    if ready != {6, 9}:
        raise RuntimeError("Actor role or readiness missing")
    scanner(f"START,{run_id}", 2)
    try:
        baseline = scanner("READ", 2)
        deadline = time.monotonic() + 30
        while True:
            values = scanner("READ", 2)
            if values[:2] != [0, 0]:
                raise RuntimeError("Fixture appeared before transmitter start")
            if all(a > b for a, b in zip(values[2:], baseline[2:])):
                break
            if time.monotonic() > deadline:
                raise RuntimeError("No fresh scan returns on both channels")
            time.sleep(.5)

        print("Fresh scanner visits on both channels; starting actors.", flush=True)
        started, ended, offered = set(), set(), {}
        began = time.monotonic()
        try:
            for channel in (6, 9):
                ports[channel].write(b"l")
            for role, text in records(130):
                if role not in (6, 9):
                    continue
                f = fields(text)
                if f.get("error") or f.get("start_failed"):
                    raise RuntimeError("Transmitter fault")
                if f.get("started") and f.get("channel") == role:
                    started.add(role)
                if time.monotonic() - began > 5 and len(started) != 2:
                    raise RuntimeError("Partial group start")
                if role in started and "offered" in f:
                    offered[role] = f["offered"]
                if role in started and f.get("live") == 0:
                    if f.get("elapsed_ms", 0) < 120000:
                        raise RuntimeError("Early expiry")
                    ended.add(role)
                if len(ended) == 2:
                    break
            if ended != {6, 9} or set(offered) != ended:
                raise RuntimeError("Incomplete actor evidence")
        finally:
            stop()
        for _ in records(drain_seconds):
            pass
    finally:
        mask6, mask9, visits6, visits9 = scanner(f"FREEZE,{run_id}", 3)
    result = {}
    for channel, mask, visits in ((6, mask6, visits6), (9, mask9, visits9)):
        if not (0 <= mask < 1 << 20 and 0 <= offered[channel] < 1 << 20) or mask & ~offered[channel]:
            raise RuntimeError("Inconsistent fixture masks")
        result[channel] = dict(driver_accepted=offered[channel], scanner_returned=mask,
                               visits=visits, delivered=None)
    return dict(scenario="overlapping-6-9-v1", run_id=run_id, channels=result)


def main():
    import serial
    from serial.tools.list_ports import comports
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("actor6", "actor9", "scanner", "output"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--run-id", type=int, default=int(time.time()))
    args = parser.parse_args()
    ids = {6: args.actor6.lower(), 9: args.actor9.lower(), "scanner": args.scanner.lower()}
    if len(set(ids.values())) != 3:
        parser.error("Three distinct USB boards are required")
    paths = {(p.serial_number or "").lower(): p.device for p in comports()}
    with Path(args.output).open("x") as output, ExitStack() as stack:
        ports = {role: stack.enter_context(serial.Serial(paths[number], 115200, timeout=0,
                  write_timeout=1, exclusive=True)) for role, number in ids.items()}
        for port in ports.values():
            port.reset_input_buffer()
        result = capture(ports, args.run_id)
        print(json.dumps(result), file=output)
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
