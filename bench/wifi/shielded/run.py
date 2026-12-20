"""Read count-only observations from the shielded bench over three identified USB ports."""
import argparse
from contextlib import ExitStack
import csv
import json
from pathlib import Path
import re
import time


HERE = Path(__file__).resolve().parent


class Bench:
    def __init__(self, ports):
        self.ports = ports
        self.buffers = {key: bytearray() for key in ports}
        self.counts = {}
        self.rows = {}
        self.witness_ready = self.scan = self.stopped = False
        self._witness_header_ok = False
        self.state = self.started = None
        self.passes = []
        self.sweeps = {}
        self.queried = 0
        self.actor_lines = []

    def send(self, role, message):
        self.ports[role].write(message.encode("ascii"))

    def consume(self, role, line):
        if role == "witness":
            if line.startswith("WREADY,"):
                self._witness_header_ok = line == "WREADY,1"
            elif line == "WEND":
                self.witness_ready = self._witness_header_ok
            match = re.fullmatch(r"W,(\d+),(\d+)", line)
            if match:
                self.counts[int(match[1])] = int(match[2])
        elif role == "receiver":
            sweep = re.fullmatch(r"SWEEP,(\d+),(\d+),([01])", line)
            if sweep:
                self.sweeps[int(sweep[1])] = (int(sweep[2]), bool(int(sweep[3])))
            if line.startswith("SCAN,pass="):
                self.scan = True
                fields = dict(field.split("=", 1) for field in line.split(",")[1:] if "=" in field)
                self.passes.append((int(fields["pass"]), fields.get("published") == "1"))
            match = re.fullmatch(r"L,(\d+),(\d+),([01]),([01]),([01])", line)
            if match:
                self.rows[int(match[1])] = (int(match[2]), match.groups()[2:] == ("1", "1", "1"))
        elif line.startswith("STATE,"):
            self.state = line
        elif line.startswith("ON,"):
            self.started = line
        elif line == "OFF,1":
            self.stopped = True
        elif line.startswith(("RUN,", "EMU,")):
            self.actor_lines.append(line)

    def wait(self, predicate, timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            now = time.monotonic()
            if now - self.queried >= 0.4:
                self.send("witness", "?")
                self.queried = now
            for role, port in self.ports.items():
                buf = self.buffers[role]
                buf.extend(port.read(16384))
                while b"\n" in buf:
                    line, _, rest = buf.partition(b"\n")
                    buf[:] = rest
                    self.consume(role, line.rstrip(b"\r").decode("ascii", "replace"))
                if len(buf) > 16384:
                    raise RuntimeError(f"Incomplete serial record on {role}")
            if predicate():
                return True
            time.sleep(.015)
        return False

    def stop(self):
        self.stopped = False
        self.send("actor", "STOP\n")
        if not self.wait(lambda: self.stopped, 3):
            raise RuntimeError("Missing STOP acknowledgement")


def open_bench(stack, args):
    import serial
    ports = {}
    names = [args.actor, args.receiver, args.witness]
    if len({Path(name).resolve() for name in names}) != 3:
        raise ValueError("Three distinct board ports are required")
    for role, name in zip(("actor", "receiver", "witness"), names):
        port = serial.Serial(port=None, baudrate=115200, timeout=0, exclusive=True)
        # Opening with both control lines low restarts a board. The receiver and witness
        # need that, to start from an empty baseline. The actor must keep running: it is
        # the operator's touchscreen, and a restart blanks it and drops what it was doing.
        if role != "actor":
            port.dtr = port.rts = False
        port.port = name
        port.open()
        ports[role] = stack.enter_context(port)
        port.reset_input_buffer()
    return Bench(ports)


def run(bench, inventory, output):
    bench.send("actor", "STATUS\n")
    if not bench.wait(lambda: bench.state == "STATE,-1,0,0" and bench.witness_ready and bench.scan, 45):
        raise RuntimeError("Incomplete readiness or actor already active")
    if bench.counts or bench.rows:
        raise RuntimeError("Baseline includes previous fixtures")
    passed = set()
    try:
        for attempt in (1, 2):
            for i, row in enumerate(inventory):
                if i in passed:
                    continue
                before = bench.counts.get(i, 0)
                seen = bench.rows.get(i, (0, False))[0]
                bench.started = None
                bench.send("actor", f"SHIELDED {i}\n")
                if not bench.wait(lambda: bench.started is not None, 4) or bench.started != f"ON,{i},1":
                    raise RuntimeError(f"Fixture {i} failed to start")
                def matched():
                    received, correct = bench.rows.get(i, (0, False))
                    return bench.counts.get(i, 0) > before and received > seen and correct
                ok = bench.wait(matched, 17.5)
                bench.stop()
                record = dict(index=i, label=row["label"], prefix=row["prefix"], attempt=attempt,
                              beacons=bench.counts.get(i, 0)-before, receiver=bench.rows.get(i), passed=ok)
                output.write(json.dumps(record) + "\n")
                output.flush()
                if ok:
                    passed.add(i)
                elif i == 0 and attempt == 1:
                    raise RuntimeError("First end-to-end case was incomplete")
    finally:
        bench.stop()
    return len(passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("actor", "receiver", "witness", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    with (HERE / "cases.csv").open() as source:
        cases = list(csv.DictReader(source))
    with ExitStack() as stack:
        output = stack.enter_context(open(args.output, "x"))
        count = run(open_bench(stack, args), cases, output)
    print(f"{count}/{len(cases)} passed")
    raise SystemExit(count != len(cases))


if __name__ == "__main__":
    main()
