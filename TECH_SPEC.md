# Skinwalker — test transmitter for detectors

Technical specification. First draft 2026-11-19; brought up to date 2026-12-13. Screen labels use plain task names.

## Product decision

Skinwalker is a touchscreen test transmitter for Wi-Fi and Bluetooth detectors. It sends made-up, controlled signals that look like what a detector is meant to find, so a detector can be tested without hunting for a real device. Lookout is the first detector it was built against, and its signal library follows Lookout's rules; any detector in range hears the same signals.

An operator should also be able to pick a scenario, run it twice against two scanner configurations, and see which target appearances each caught, how long detection took, and what coverage it gave up elsewhere. Lookout's own detection and recording run independently of Skinwalker.

**Product coverage requirement:** Skinwalker must be able to emit a controlled over-the-air example of every RF signal Lookout is intended to detect. The operator picks a target family and signal type as well as a timing scenario. Timing and load are ways to exercise that library. The first release below is a delivery milestone; full signal coverage is the product acceptance criterion.

### Target library and coverage accounting

Maintain a coverage matrix keyed to the Lookout build under test. Populate it from the shipped BLE, Wi-Fi name, vendor-prefix, probe and protocol matchers, plus the owner's intended targets that still lack a detector rule. Each row records target family, band, frame type, evidence that should trigger the rule, transmitter capability, expected detector outcome, and last independent over-the-air check. Report missing rules, desk-only fixtures, hardware-blocked emissions and board-tested paths explicitly. A new detection rule must appear as a coverage gap until exercised. Compare observed outcomes against reviewed expectations so a shared mistake in generator and detector cannot silently pass.

| Target family or behavior | Emission coverage required |
|---|---|
| Find My, Tile, SmartTag and other trackers | Separate BLE fixtures for each supported evidence path. Exercise isolated sightings, absence, and repeated presence through the ten-minute promotion rule. |
| Samsara, Axon/body cameras, Flock, AirLink and Cradlepoint | Separate fixtures for each applicable Wi-Fi or BLE evidence type, plus ambiguous manufacturer-only cases. A name-only pass covers only the name rule. |
| Flipper, Wi-Fi Pineapple, Meshtastic, wardrive rigs, glasses and sensors | Exercise the actual discovery signal consumed by each enabled matcher and a similar ordinary signal that should remain unalerted. |
| DJI and other drone detections | Distinguish manufacturer evidence from protocol evidence. Exercise supported Wi-Fi and BLE Remote ID paths separately; track full protocol examples separately from marker-only cases. |
| Ordinary traffic and probes | Generate background APs, advertisements, wildcard and directed probes, and supported watchlisted probe cases. Score false positives as well as expected alerts. |
| Future radios | Add Zigbee/Thread fixtures when the C6 emitter and detector paths exist. Track Matter by its underlying transport and observable evidence. For any requested band or modulation beyond the installed radios, specify the required external emitter and receiver validation. |

Verify each profile on two levels: an independent receiver decodes the intended discovery evidence, then Lookout hears it and displays the expected category, severity and age. For vendor-prefix-only rules, locally administered fixture addresses cannot exercise a registered vendor prefix. For the owner-directed handheld Wi-Fi vendor bench, use the selected family’s registered prefix, an invented suffix, and an SSID with no marker. Require explicit pad START, same-pad STOP and bounded expiry; verify the actual address and channel. Other paths retain the locally administered address policy. Record native RF coverage only after independent reception and Lookout classification; a desk injection cannot close it. Keep real device identities and recorded field payloads out of the library.

**Where coverage stands (2026-12-13).** `RULES.csv` has 284 rows against Lookout `f4bc4f8`: 281 rules and 3 negative controls, every rule with an emitter on the handheld. Every row now has a board result: the last 146 came from the unattended rule bench on 2026-12-13 (`COVERAGE.md`). The newest pads are the two FIND HUB tag signals under TRACKERS; on boards, Lookout marked a FIND HUB TAG row and later alerted after its tracker minutes (owner's reading).

**Release scope.** The touchscreen unit runs its local BLE and Wi-Fi fixtures. For the channel 6/9 scenario the handheld finds two battery-powered XIAO nodes, gives each its channel, shows readiness, starts the bounded two-minute run and confirms STOP or expiry over the air, with no computer. There is no pairing step: each handheld makes a network number and a key once, NEW NODES → ADD gives both to nodes that have none, and a node then obeys only orders tagged with that key (wire version 4; ADD, signed START/STOP and BOOT forget checked on boards, a wrong key refused on the desk only). The key travels in the clear once, during ADD. A private local browser page (`web/`) writes the handheld and node images. USB stays for bench automation and independent scoring. Other host-driven scenarios keep their existing scope.

## Hardware and ownership

| Component | Responsibility |
|---|---|
| Waveshare ESP32-C5 Touch LCD 3.5 | Touch-only pad selection, standalone control of the 6/9 nodes, local BLE and Wi-Fi transmission, actual radio state, countdown and stop in either orientation. |
| XIAO ESP32-C5 node | One image for both. Takes a network number on ADD and its channel from the handheld; emits one synthetic Wi-Fi scenario on that channel. Each enforces its own two-minute expiry. Holding BOOT three seconds while idle forgets the handheld. |
| Host tool | Identify transmitters by bench role, check readiness, start and stop the group, collect bounded count-only telemetry, score comparisons. Start with USB serial. |
| Receiver under test | Supply available observations from radio callbacks, scan results, node delivery or user-visible alerts. An optional fixed-channel witness supplies independent reception evidence. |
| Skateboard | Own reusable screen layouts and chip-specific radio drivers. Skinwalker consumes a pinned version and owns fixtures, schedules, device roles and scoring. Lookout owns detection rules and alert meanings. |

## Current evidence

- **Measured on boards.** The touchscreen BLE prototype starts silent, runs six 15-second transmit / 15-second quiet cycles and returns to idle. A known synthetic target exercised Hunt reception, loss and recovery. Wi-Fi bench actors have exercised an ordinary channel-6 network, a marked channel-165 target, a 40-identity load and overlapping two-second targets on channels 6 and 9.
- **Standalone nodes, measured once each (2026-12-13).** On battery with the handheld as controller: ADD, SWAP, START, STOP, two-minute expiry, BOOT forget, a third node left out and then taking a lost node's row, and a handheld with another network number taking nothing. Channel and network read back over USB (`TX6,network=1`, `TX9,network=1`). One sitting with no computer attached. A Lookout handheld listed both nodes' networks during a run and saw them stop updating after expiry (owner's reading of its screen). One run each is not proof.
- **Measured example.** In two opposite-order comparisons of alternating versus normal scanning, C returned 63 of 80 scheduled appearances with alternating visits and 45 of 80 with normal visits. These are receiver scan results for those trials. They illustrate the score this product must reproduce; they are unsuitable as a universal performance threshold.
- **Design intent.** Move the successful host-driven experiments into versioned scenarios with common controls and consistent reports. Some successful experiments used temporary bench firmware and scripts. Each scenario needs a reproducible build and acceptance run before release.
- **Unknown.** Timing accuracy across units, field recall and C6 Zigbee/Thread scenarios still need their own measurements.

## Scenario contract

Each versioned scenario declares a duration, required actors, channels and bands, synthetic target ordinals, appearance start offsets and durations, background load, and expected receiver observation. Replaying a scenario uses identical offsets or a recorded seed. Use made-up names and locally administered addresses except for the explicit handheld vendor-prefix bench above. Fixture names carry no marker. For example, a matching vendor marker exercises classification without claiming a complete aircraft Remote ID transmission.

| First-release scenario | What it tests |
|---|---|
| Timed BLE | Six on/off cycles over three minutes. Score each appearance once and check Hunt goes quiet during loss and recovers without reselection. |
| Ordinary and marked Wi-Fi | Run an ordinary channel-6 AP as a negative alert control. Run a marked channel-165 target and score discovery, forwarding and classification separately. |
| Brief targets under load | Run a two-minute channel-6 background load and twenty distinct two-second appearances per target channel. Support overlapping 6/9 and a 6-to-9 handoff. Compare normal and candidate sweeps in both orders. |

## Execution and operator controls

Boot into IDLE with transmission off. Before START, show scenario, duration, channels and required actors. The handheld grid identifies fixtures by pad name. Its header shows SKINWALKER, battery status and Menu, and omits the persistent SYNTHETIC label. During execution, show TRANSMITTING or QUIET, cycle count, time remaining and a STOP target on the active pad. Tap that pad again to stop. A quiet interval is part of a running schedule. Keep text legible in portrait and landscape.

For a group start, require every actor to report the intended role, idle state and supported channel. Record each actual start separately. If any actor fails to start, stop the group and mark the run incomplete. Repeated commands for the same run must be idempotent. Every actor stops locally at its deadline even if the host disappears. Reboot returns to IDLE. After STOP, distinguish confirmed idle, fault and lost contact. Show results only for scenarios the current controller can actually run.

## Measurement and report

Record the scenario version, firmware builds, scanner count, channel assignments, dwell settings, bridge state, run order and capture bounds. Use synthetic ordinals to join records. Keep timestamps on monotonic clocks. Report the clock-alignment method and uncertainty before comparing events across boards.

- **Target opportunities:** distinguish scheduled, driver-accepted, independently heard, returned by the scanner, delivered to the handheld and alerted. Repeated frames for one appearance earn one catch per stage. A scheduled window with no accepted transmission is a fixture failure. A missing receiver capture makes the corresponding score unknown.
- **Timing:** report first observed reception delay from a stated reference event, channel-visit count, median revisit and longest complete gap by channel. Mark edge overlaps uncertain at the measured timing resolution. A scan call includes driver overhead. Coarse status sampling cannot establish individual packet gaps.
- **Capacity and health:** record excess AP records, failed scans, queue drops, transmitter allocation rejections, restarts and free heap when available. Keep repeated excess records separate from unique targets missed.
- **Comparison:** show numerator and denominator by channel, extra visits per channel, and the coverage cost on ordinary channels. Include a normal sweep, repeat in reverse order, and present the individual runs before totals.

Use an allowlisted, count-only capture format. Keep field identities, coordinates, credentials and raw traffic outside fixtures, reports and repositories. Store captures locally outside version control.

## Release gates

1. **Desk — met.** `python3 tests/run.py` covers schedule replay, clock wrap, duplicate commands, no start with a node missing, wrong-run stop, stop and expiry, START/STOP in both orientations, opposite-order scores, missing captures and zero catches, the node link, and Lookout's match code against every rule at the pin.
2. **Board — met.** Board identity read before each flash. Silent boot, manual stop, autonomous expiry, channel readback and recovery from a lost node shown once each (see Current evidence). Quiet on an independent receiver: on 2026-12-13 a HackRF tuned to channel 6 saw the 6/9 run end two minutes after START, back to the room's level.
3. **End to end — met.** `bench/scenario/run.py` runs the versioned `overlapping-6-9` scenario with one host command and scores each channel; each miss names its cause or the missing evidence. First opposite-order comparison on boards 2026-12-13: Lookout as it is against a turn-taking scan candidate, 4 runs, the candidate worse.
4. **Witness coverage — met.** The unattended rule bench's witness (`bench/rules/witness`, a XIAO on Wi-Fi channel 1 and BLE at once) knows all 274 cases the handheld can send. On 2026-12-13 it heard every one of the 146 rules that had been desk checks only, and Lookout matched each (`COVERAGE.md`, Unattended rule bench). Not covered: Wi-Fi channels other than 1.

**Next implementation step:** package one existing two-channel comparison as a versioned scenario with one host command and a per-channel score. Use it to settle the event format before building touchscreen fleet control. Keep C6 support and additional protocols on the roadmap until their own bench results exist.
