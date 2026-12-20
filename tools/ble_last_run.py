"""Join one manually started BLE fixture run to the bench receiver over two USB ports."""
import argparse
import json
import re
import time

FLIPPER = (1, 18, 21, 22)
TRACKER = (24, 25, 26, 27)
VARIANTS = FLIPPER + TRACKER


class ScanReport:
    def __init__(self, base):
        self.base = self.last = base
        self.complete = True
        self.interior = False
        self.run_complete = True
        self.heard = set()
        self.matched = set()
        self.tiers = set()
        self.scans = 0

    def observe(self, values, running, target_ids):
        if len(values) not in (11, 19):
            self.complete = False
            if running:
                self.run_complete = False
            return
        scan, faults, mask, *pairs = values
        supported = VARIANTS[:len(pairs)//2]
        valid = (target_ids.issubset(supported) and scan == self.last + 1 and faults == 0 and 0 <= mask < (1 << len(supported))
                 and all(rule >= -1 and evidence in (-1, 0, 1, 2)
                         for rule, evidence in zip(pairs[::2], pairs[1::2])))
        self.complete &= valid
        if running or self.interior:
            self.run_complete &= valid
        self.last = scan
        if running and self.interior:
            self.scans += 1
            for i, fixture in enumerate(supported):
                if fixture in target_ids and mask & (1 << i):
                    self.heard.add(fixture)
                    rule, evidence = pairs[2*i:2*i+2]
                    if rule > 0 and evidence in (0, 1, 2):
                        self.tiers.add(evidence)
                        self.matched.add(fixture)
        self.interior = running

    def finish(self, end):
        bounds_ok = self.last > self.base and end == [self.base, self.last, 0]
        self.complete &= bounds_ok
        self.run_complete &= bounds_ok
        level = max(self.tiers) + 1 if self.run_complete and self.tiers else 0
        heard = (1 if self.heard else 2) if self.scans and self.run_complete else 0
        return heard, level


def run(tx, rx, wait):
    capture = int(time.time())
    rx.write(b"SYNC\n")
    buffer = bytearray()
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        buffer.extend(rx.read(4096))
        while b"\n" in buffer:
            raw, _, rest = buffer.partition(b"\n")
            buffer[:] = rest
            match = re.fullmatch(rb"BF1,SYNC,(\d{1,10})", raw.rstrip(b"\r"))
            if match:
                capture = max(capture, int(match[1]) + 1)
                if capture > 0xffffffff:
                    raise RuntimeError("Receiver capture IDs exhausted")
                break
        else:
            if len(buffer) > 8192:
                raise RuntimeError("Incomplete receiver synchronization record")
            time.sleep(.01)
            continue
        break
    # Older bench images ignore SYNC; retain their ARM/END protocol.
    try:
        return capture_run(tx, rx, wait, capture)
    except BaseException:
        try:
            rx.write(f"END,{capture}\n".encode())
        except OSError:
            pass  # The next reader can recover the receiver with SYNC.
        raise


def capture_run(tx, rx, wait, capture):
    rx.write(f"ARM,{capture}\n".encode())
    deadline = time.monotonic() + 30
    report = None
    token = None
    receipt_sent = False
    summary = None
    ended = False
    target_ids = set()
    buffers = [bytearray(), bytearray()]
    while time.monotonic() < deadline:
        for index, port in enumerate((tx, rx)):
            buf = buffers[index]
            buf.extend(port.read(4096))
            while b"\n" in buf:
                raw, _, remaining = buf.partition(b"\n")
                buf[:] = remaining
                line = raw.rstrip(b"\r").decode("ascii", "replace")
                if index == 0:
                    start = re.fullmatch(r"RUN,begin=(\d+),profile=(\d+),individual=([01])", line)
                    if start:
                        if report is None or token is not None:
                            raise RuntimeError("Run began outside the armed capture")
                        token, profile, individual = map(int, start.groups())
                        if profile not in VARIANTS:
                            raise RuntimeError("This receipt receiver supports Flipper and Tracker fixtures")
                        family = FLIPPER if profile in FLIPPER else TRACKER
                        target_ids = set(family) if profile == family[0] and not individual else {profile}
                        deadline = time.monotonic() + 740
                    if token and line == f"RUN,end={token},fault=1":
                        raise RuntimeError("Skinwalker reported a radio fault")
                    if token and not ended and line == f"RUN,end={token},fault=0":
                        ended = True
                        deadline = time.monotonic() + 45
                        rx.write(f"END,{capture}\n".encode())
                    if token and ended and line == f"RUN,receipt={token}" and receipt_sent:
                        return summary
                elif line.startswith("BF1,"):
                    fields = line.split(",")
                    if len(fields) < 4 or fields[2] != str(capture):
                        continue
                    if not all(re.fullmatch(r"-?[0-9]{1,10}", v) for v in fields[3:]):
                        raise RuntimeError("Invalid fixture report")
                    values = list(map(int, fields[3:]))
                    if fields[1] == "ARM" and len(values) == 1 and report is None:
                        report = ScanReport(values[0])
                        deadline = time.monotonic() + wait
                        print("Receiver armed. Start a Tracker or Flipper test once on Skinwalker.", flush=True)
                    elif fields[1] == "P" and report:
                        report.observe(values, token is not None and not ended, target_ids)
                    elif fields[1] == "END" and ended and report and not receipt_sent:
                        heard, tier = report.finish(values)
                        summary = dict(complete=report.complete, run_complete=report.run_complete, interior_scans=report.scans,
                                       observed_variants=sorted(report.heard) if report.run_complete else None,
                                       highest_observed_tier=("UNMEASURED","LOW","MEDIUM","HIGH")[tier])
                        # With a complete capture, the fraction of the run's variants heard and how
                        # many matched a rule. No independent witness here, so that count is omitted.
                        counts = f",{len(report.heard)},{len(target_ids)},{len(report.matched)}" if heard else ""
                        tx.write(f"RESULT,{token},{heard},{tier}{counts}\n".encode())
                        receipt_sent = True
                        deadline = time.monotonic() + 5
            if len(buf) > 8192:
                raise RuntimeError("Incomplete serial record")
        time.sleep(.01)
    raise RuntimeError("Capture timed out before a verified receipt")


def main():
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emulator", required=True)
    parser.add_argument("--receiver", required=True)
    args = parser.parse_args()
    if args.emulator == args.receiver:
        parser.error("Two distinct ports are required")
    with serial.Serial(args.emulator, 115200, timeout=0, exclusive=True) as tx, \
         serial.Serial(args.receiver, 115200, timeout=0, exclusive=True) as rx:
        tx.reset_input_buffer()
        rx.reset_input_buffer()
        print(json.dumps(run(tx, rx, 180)))


if __name__ == "__main__":
    main()
