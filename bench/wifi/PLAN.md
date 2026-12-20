# Wi-Fi bench sequence

Use two spare C5s. Their WarDrive ESP firmware is not backed up;
those spares may be repurposed. Keep normal reporting-node firmware unchanged.
Confirm each physical address before the fleet flash. Three host USB ports are
sufficient: during Wi-Fi testing, keep the detector and both transmitter
actors on USB. Unplug the spare emulator screen to free its port; the current
Wi-Fi fixture is controlled from the host, not that screen. Normal nodes can
remain powered separately. Moving an actor to battery power reboots it into
stopped state, so do not assume it resumes a serial-started role.

## Test order

1. Both nodes and Phone Bridge off. Actor A emits one ordinary BENCH EARLY
   network on channel 6. Confirm it appears with a recent age in NEARBY, then
   stop. An ordinary test AP is not expected to match a detector rule.
2. The same actor A emits BENCH LATE with the synthetic service marker on channel 165.
   Confirm its actual channel in fixture telemetry and NEARBY, plus a fresh
   DRONE ID HIGH match. Driver rejection is a failed fixture, not a missed
   detection. Stop and retain counts.
3. Enable one normal node. Repeat the isolated late target and capture reports
   and sweep progression. Phone Bridge stays off to isolate node forwarding.
4. Add actor B's 40 synthetic channel-6 identities while actor A emits the same
   late target. Check actual received density, per-channel truncation, target
   recency and node health. A load profile that does not measurably exceed
   collection capacity does not establish an overflow test.
5. Repeat with two reporting nodes, then with Phone Bridge streaming.

Each role has a 120-second software expiry and explicit stop. Names and
addresses are made up. Do not connect the phone to the test APs. All actual
RF behavior, channel-165 support and achieved frame density remain unknown
until measured. Accepted driver submissions do not prove transmitted packets.

Record capture-window bounds, target appearances, observed first reception,
last-heard ages and explicit loss/queue counters. Current five-second Hunt
reports cannot establish exact latency or longest gaps. No raw field captures
belong in any repository. Leave each actor stopped after testing. Original
WarDrive ESP images were not backed up.

This profile targets the node's 32-AP-per-channel collection. Full aggregate
buffer exhaustion requires a separate denser/multichannel profile and remains
pending; forty identities alone cannot prove that condition.
