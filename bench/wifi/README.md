# Synthetic Wi-Fi channel/load fixture

Prepared for spare XIAO ESP32-C5 boards, not the normal reporting nodes.
Starts with the radio stopped. No association to existing networks, scanning,
recording or forwarding of real observations. Configure each physical board
only after reading its identity, then use the fleet flasher.

Serial commands select one role for at most 120 seconds:

- 6: one ordinary BENCH EARLY access point on channel 6.
- t: BENCH LATE on channel 165 with the synthetic service marker that Lookout
  labels DRONE ID HIGH. This is not a valid aircraft Remote ID payload.
- l: channel 6 load: 40 fictional beacon identities, at most 400 submitted
  frames per second, plus the synthetic control access point.
- f and g: channel-1 Flock-SYNTH AP and FlocX-SYNTH near-miss, respectively.
- 2/b, 3/c, and 4/d: channel-1 AB2, AB3, and AB4 fixture pairs. Digits select the hyphenated model name; letters select the X near-miss. Each command uses a distinct synthetic BSSID.
- a and x: channel-1 AXON-SYNTH AP and AXONXSYNTH near-miss, respectively.
- k: channel-6 Fleet name-only control, Cradlepoint SYNTH. It uses the ordinary local fixture address. The pinned receiver should leave this network unmatched.
- p: channel-6 synthetic AP named Pineapple_SYNTH, expected to match Lookout's Pineapple SSID rule.
- n: channel-6 near-miss AP named PineapplX_SYNTH, expected to stay unalerted.
- 0: stop. Startup and automatic expiry also keep/return the radio off.

All names and addresses are fixtures. Channel setup uses the driver's US
country rules, explicitly chooses the band, and verifies the actual channel.
A setup or hard transmit failure faults the run and requests stop. A
no-memory transmit rejection counts as failed/backpressure, and the next
scheduled identity is attempted; it is not counted as transmitted. Stop
failure retries. Console writes are nonblocking so a closed listener cannot
hold the software expiry behind a print.
No driver transmit rejection is silently counted as a successful send.

Accepted transmit submissions do not prove RF airtime or reception. First
verify the isolated target is received on its intended channel. Then compare
channel 165 with and without channel-6 load, initially with one reporting node,
then two. Confirm actual density and truncation counters at the receiver.
The 40-identity profile can exercise the node's 32-AP-per-channel limit; it
does not establish exhaustion of the 160/256-entry aggregate buffers.

Board checks now cover ordinary channel 6, marked channel 165, repeated band
changes, and a two-node/bridge-off target-plus-load run. Owner observed fresh
late-target reception and multiple load rows. Driver submissions and allocation
rejections are counted. Exact received density, RF packet loss and the
receiver's per-channel truncation still require measurement.

### Fixed-channel reception, version 1

Use three XIAO C5s. D runs the windows6 image, E runs windows9, and a
third board runs the passive witness project in this directory. Identify
each physical board before flashing. Each actor starts idle. Build the
actors with `pio run -e windows6 -e windows9` and the witness with
`pio run -d witness`.

With pyserial installed, run both trials using one command. Supply the
confirmed USB serial number of each board.

    python3 fixed_receiver.py --actor6 "$D_SERIAL" --actor9 "$E_SERIAL" --witness "$WITNESS_SERIAL"

Both actors run in each trial. The witness stays on 6 for the first trial
and 9 for the second. Each actor schedules 20 two-second appearances over
120 seconds. In six-second epoch N (starting at zero), the start offset in
milliseconds is (1597 × N + 1381) modulo 3500. The channel-6 actor also
submits background traffic. Each target ordinal contributes at most one
driver-accepted window and one independently heard window on its channel.
The witness checks the receive channel and synthetic source and BSSID. It
retains only the ordinal mask. It does not record surrounding traffic.

Each JSON line reports one trial. A null count means unavailable evidence.
Background rejections are separate from the target-window score. Actors
expire locally at 120 seconds; the host sends STOP and checks idle after
each trial. Run the host desk tests with `python3 tests/fixed_receiver_test.py`.

### Fleet Wi-Fi name control

Use the bench actor and the fixed-channel witness. With the actor idle,
send `k` to the witness. Its `FLEET` report counts only channel-6 beacons
with the expected local source, BSSID, and exact synthetic SSID. Confirm an
empty baseline. Start the actor with `k`, check the count advances, and send
`0` to stop the actor. After the actor reports idle, send `0` then `k` to
the witness to open a fresh quiet window. Finish with `0` on the witness.
This checks the transmitter and on-air control. Handheld classification
requires a separate receiver observation.

### Wildcard probe control

Send `w` to the fixed-channel witness to clear its count and listen on channel
1. With the probe actor idle, confirm the count stays at zero. Send `w` to
the probe actor to start its 30-second wildcard scan. The witness counts a
probe only from the fixture's local sender and only when an SSID element is
present with length zero. A missing SSID element does not count. Send `0` to
stop either board. The actor also stops at expiry.

Lookout discards a random-address wildcard before creating a client row.
Proving this path requires a sender-specific observation at the discard
branch. General probe totals or an empty Probes screen are insufficient.

### Directed-probe fixtures

Build the separate XIAO station firmware with `pio run -d probe`. It boots
idle. Send `p` for the Pineapple SSID or `n` for its one-character near-miss.
Use `f` for Flock-SYNTH or `g` for FlocX-SYNTH.
Use `2`, `3`, or `4` for the corresponding Axon model and `b`, `c`, or `d` for its X-spelled control.
Use `a` for AXON-SYNTH and `x` for AXONXSYNTH.
Each uses a distinct locally administered sender and requests only its test
SSID on channel 1. Each run stops after 30 seconds or on serial command `0`.
Telemetry counts driver-accepted active scans. Establish reception separately
on Lookout's Probes screen using the requested SSID and sender. For the positive,
check the alert's Wi-Fi client kind as well as its Pineapple label and HIGH tier.

### Score a scanner comparison

Run `python3 compare.py capture.json` from this directory. Supply a JSON array of four runs in normal/candidate/candidate/normal order or its reverse. Each run has a configuration, scenario `overlapping-6-9-v1`, and channels `6` and `9`. Each channel maps observation stages to integer masks. Bit zero stands for the first scheduled appearance. Multiple sightings of that appearance set the same bit. A completed capture with zero sightings uses zero. Leave an unavailable stage absent or null. For example, one channel can contain `{"scanner_returned":5,"driver_accepted":7}`. The output preserves each run and totals scanner catches over 40 scheduled appearances per configuration and channel. Current fixed-witness JSON totals cannot reconstruct scanner ordinal masks.

Run `python3 compare.py historical-scanner-comparison.json` to reproduce the historical scanner result. The candidate caught 29 of 40 appearances on channel 6 and 34 of 40 on channel 9. Normal caught 20 and 25 respectively. Only the scanner-returned stage was recovered for these runs.

### Live reporting-scanner capture

Keep the reporting XIAO and both window transmitters on USB. The scanner needs
Lookout's node_return_bench firmware with START and FREEZE support. With the
actors idle, run:

    python3 live_scanner.py --actor6 "$D_SERIAL" --actor9 "$E_SERIAL" --scanner "$SCANNER_SERIAL" --output trial.json

The host confirms that the scanner visited each channel after START and that
both target masks are clear. It then starts the two-minute scenario, checks
expiry on both actors and freezes the scanner under the same run ID. The JSON
contains per-channel ordinal masks and visit counts. A missing handheld capture
leaves delivery unmeasured. For a paired handheld run, pass its numeric run
ID with `--run-id` and keep the complete actor schedule within its capture.

The count-only record for the paired hardware run is in `paired-delivery.json`.
Use the handheld ARM, START and READ procedure in Lookout's
`docs/BATTERY_DELIVERY_BENCH.md`. Confirm finished status 3 and a positive
report count from the selected scanner. Compare the handheld and scanner
masks bit for bit on each channel. Each set bit identifies one scheduled
appearance. The masks matched on all three channel 6 catches and all six
channel 9 catches. Alert classification was outside this capture.
