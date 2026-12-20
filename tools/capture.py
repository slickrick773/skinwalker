"""Count-only host capture; never flashes, resets or starts a transmitter."""
import argparse
import json
import re
import time

ALLOWED = {
    ("NODE", ""): set("sweeps held sent handheld delivered not_delivered retries assigns over free".split()),
    ("NODE", "assigned"): set("channels dwell_ms active".split()),
    ("NODE_SCAN", ""): set("channels_ok channels_failed ap_over rid_seen rid_over rid_incomplete".split()),
    ("WIFI_BENCH", ""): set("ready live started start_failed channel load requested accepted failed error elapsed_ms stage last_error backpressure".split()),
    ("EMU", ""): set("ready synthetic radio_on ok elapsed_ms phase error unexpected_state expired profile timing duration_ms beat loops worst_ms touch delivered busy input_ready".split()),
    ("HUNT", ""): set("following samples available age_ms accepted table_age_ms".split()),
    ("BLE", ""): set("pass heard random named over published listed found replaced lost matched alerted internal_free internal_low stack_left active all_reports interval window".split()),
    ("BLE", "start"): set("active seconds tracker_bytes internal_free".split()),
    ("SCAN", ""): set("pass ms result heard low_band high_band probe_frames probers_kept drones probers_marked published listed found replaced lost matched alerted worst_loop_us internal_free internal_low psram_free stack_left".split()),
    ("NODES", ""): set("switch link internal_free live restarts hellos reports networks assigns refused no_room frames_in send_failed".split()),
    ("NODES", "node"): set("place live age_ms signal reset starts up_s restarts_seen sweeps sent gave_up channels".split()),
    ("BRIDGE", ""): set("available connected streaming sent queued rx_drops tx_retries connects disconnects last_reason networks_held".split()),
}
for subtype in ["ble", "networks", "probers"]:
    ALLOWED[("RECON", subtype)] = set("heard kept over updated added refused balanced said_nothing drones_over before_callback before_scan".split())
for subtype in ["listener_gate", "ble_gate"]:
    ALLOWED[("RECON", subtype)] = set("admitted turned_away quarantined recovered quarantines".split())

def allowed(line):
    parts = line.split(",")
    if len(parts) < 2:
        return False
    subtype = parts[1] if "=" not in parts[1] else ""
    fields = parts[2:] if subtype else parts[1:]
    permitted = ALLOWED.get((parts[0], subtype))
    if permitted is None or not fields:
        return False
    seen = set()
    for field in fields:
        if field.count("=") != 1:
            return False
        key, value = field.split("=")
        if key not in permitted or key in seen:
            return False
        seen.add(key)
        if not re.fullmatch(r"-?[0-9]+", value):
            if value != "unknown" or key not in {"before_callback", "before_scan"}:
                return False
    return True

def main():
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receiver", required=True)
    parser.add_argument("--emulator", required=True)
    parser.add_argument("--seconds", type=float, default=240)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.receiver == args.emulator or not 1 <= args.seconds <= 3600:
        parser.error("Use distinct ports and a capture length from 1 to 3600 seconds")
    links = {}
    try:
        # Use exclusive locking with other cooperating serial clients.
        for label, port in [("receiver", args.receiver), ("transmitter", args.emulator)]:
            links[label] = serial.Serial(port, 115200, timeout=0, exclusive=True)
        buffers = {label: b"" for label in links}
        began = time.monotonic()
        with open(args.output, "x") as output:
            while time.monotonic() - began < args.seconds:
                for label, link in links.items():
                    buffers[label] += link.read(8192)
                    while b"\n" in buffers[label]:
                        raw, buffers[label] = buffers[label].split(b"\n", 1)
                        line = raw.decode("ascii", "replace").strip()
                        if allowed(line):
                            output.write(json.dumps({"t": round(time.monotonic() - began, 3), "source": label, "line": line}) + "\n")
                            output.flush()
                    # An incomplete diagnostic line cannot grow without bound.
                    if len(buffers[label]) > 16384:
                        buffers[label] = b""
                time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        for link in links.values():
            link.close()

if __name__ == "__main__":
    main()
