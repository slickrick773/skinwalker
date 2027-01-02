# Skinwalker detection coverage

Skinwalker's signal library follows the rules of Lookout, the first detector it was built against. This page maps each signal to the Lookout rule it exercises and records how it was checked; another detector can use the same signals with its own rules.

Rule inventory: last made at Lookout `ce063c2`; `lookout-rules.pin` has moved since with no rule changed. [Rule inventory](RULES.csv) lists each compiled table entry, its exact match, tier, emitter, board evidence and source line; `tools/rules_from_lookout.py` regenerates it from Lookout at the pin.

## Where it stands: 2027-01-01

Lookout `08ae348`, Skateboard `759daf7`. 386 rows: 383 rules and 3 negative controls; every rule has an emitter. 69 signals are new since the last
inventory (321 to 389): 57 makers' addresses (48 of them Tattile's, over two pads), eight Bluetooth signs and four network names. Each was played once from
the cable, 6 s, beside a Lookout 3.5" handheld, and its row in the inventory says what that handheld did; no pad was tapped by hand and no screen was read.
The unattended rule bench has 374 cases; its witness has not been flashed since, and none of the new cases has been through it.

## History: 2026-12-17

**2026-12-18.** Lookout toned down or renamed eight lines (its `docs/DETECTION_COVERAGE.md` lists them), and took one off: a name beginning `Launch`. The inventory is 317 rows since: 314 rules and 3 negative controls, 307 of the rules on the handheld. Signal 276 (Launch) stays as a control with no pad, as 126 is. The bench has 305 cases (210 vendor prefixes, 83 Bluetooth, 12 Wi-Fi names). The changed lines are desk-checked against Lookout's rules at the pin; none has been sent over the air since. The paragraph below is as it stood the day before.

Lookout `ce063c2`, Skateboard `2a34692`. 318 rows: 315 rules and 3 negative controls; every rule has an emitter: 308 on the handheld, six network names on bench access points and Wi-Fi Remote ID on a XIAO. The unattended rule bench has 306 cases today (210 vendor prefixes, 84 Bluetooth, 12 Wi-Fi names). The 34 new ones were sent once over the air on 2026-12-17 and each was in Lookout's alert log with the right name and tier; no witness stood by. New on the handheld, 38 signals (281 to 318): Flock's battery packs by two names, a maker's number and a dated serial alone; a device that asks for Wi-Fi as Flock's cameras do, and one half like it; an AirTag, another's tag, AirPods and an Apple device, told apart; camera glasses by both signs at once, by name, and by one sign; Motorola, Verkada, Axis, PLAUD, DJI and Insta360 by number; four makers' addresses; and a whole Bluetooth Remote ID for a drone that does not exist, over the open sea. Two HACKER pads added 2026-12-21 send from the air itself — a Pwnagotchi beacon and an open evil-twin pair — read from the frame, not the rule inventory, so they are 319 and 320 with no rule row; Lookout caught both on the bench. A deauth flood stays a Lookout-only detector: the C5 radio refuses deauth injection. Everything below is history: it describes `f4bc4f8`, as measured on the dates it gives.

## History: 2026-12-12, Lookout `f4bc4f8`

284 rows: 281 rules and 3 negative controls. Routers (Cradlepoint, AirLink, Inseego, Peplink) mark the row only since `9b99930`; their older evidence says Alert, as measured then. Every rule has an emitter on the handheld.

| Rule group | Rows | With a board result | Desk rule check only |
|---|---|---|---|
| Vendor prefix | 206 | 206 | 0 |
| BLE advertisement | 56 | 56 | 0 |
| Wi-Fi name and frame | 19 | 19 | 0 |
| Negative controls | 3 | 3 | 0 |

- **A board result** is what the row's evidence column says: the shielded USB bench with witness counts, an independent decode on a computer, or a named Lookout row. Those figures are from the dates in the sections below, on the boards and builds named there.
- **Desk rule check only** means the bytes the handheld would send were run through Lookout's own match code at the pin. Nothing was sent.
- **The pads.** Five tabs: TRACKERS 5, HACKER 5 (17 with ADULT TOYS on), CAMERAS 29, FIELD 26, FLEET 18, and five catalog entries that need a XIAO or are planned. A pad holding more than one signal has an OPEN strip to send one alone.
- **Names.** Nothing the handheld sends carries a marker since `4b5d90c`; vendor network names are `Vnn`. Text below that says `SYNTH` describes builds from before that.
- **Independent check.** The shielded bench witness knows only the first 91 vendor signals and has not been flashed since the marker was removed. For everything newer, Lookout is the only receiver that has been asked. The unattended rule bench (`bench/rules`) has a witness for all 274 cases the handheld can send; on 2026-12-13 it heard all 146 rules that had been desk checks only (see Unattended rule bench below).

**Over the air, 2026-12-12.** The mainboard beside a Lookout handheld at rules `abdbd23`: the three Kiiroo names (KEON, Onyx2, Launch) and Kiiroo's maker number 0x05A5 alerted as adult toys; a dash cam pad and a vehicle router pad alerted. Which signals of those two families were sent is not recorded. Everything else new since `df78e54` is desk-checked only.

**Reading the inventory.** Source paths in Lookout are `firmware/ws_c5_35/src/watchlist_data.h` and `src/{ble_watchlist,name_watchlist}.h`. The handheld joins the tables in `firmware/ws_c5_35/src/main.cpp`. Skateboard’s `sightings.h`, `device_kinds.h`, `table_tracker.h` and `wifi_remote_id.h` define match semantics. BLE name prefixes are case-sensitive; network and requested-network prefixes are case-insensitive. All specified fields within one BLE row must match. Alert, Warn and Corroborate are the rule tiers. Tracker persistence is a timed promotion and needs a separate presence test. DJI vendor matches, for example, are corroborating while the Wi-Fi Remote ID flag is an alert.

# Bench history

Each section is as written on its day: counts, pad layouts and names are those of the build it describes, not today's.

## The emission paths as first surveyed (Lookout `df78e54`, Skateboard `c908492`)

| Emission path | Available in this seed | Board evidence and remaining work |
|---|---|---|
| BLE timed target | Waveshare emits the Flipper service 0x3082. | Lookout displayed HIGH; timed appearances, Hunt loss and recovery exercised. The Flipper name and remaining service IDs now have separate desk-tested profiles; Lookout matched all three at HIGH in the short hardware sweep. |
| Wi-Fi Remote ID beacon | XIAO emits a synthetic vendor IE on channel 165. | Lookout showed DRONE ID HIGH locally; separate node-forwarded marker test passed on channel 6. The pinned parser also accepts a NAN service descriptor; that path needs a fixture and board run. A service marker does not establish aircraft identity or position. |
| Ordinary Wi-Fi and load controls | XIAO emits a channel-6 AP or 40 synthetic beacon identities. | Ordinary AP appeared in Nearby. Load and late-channel reception exercised; paired brief-target and scheduling experiments used additional temporary builds. Package those builds before claiming replay from this seed. |
| Other BLE services, names and company data | C5 tracker pack v1 provides five tracker markers and two negative controls. Other combinations remain in the inventory. | Lookout displayed a separate synthetic BLE drone alert using an external advertiser. A passive XIAO verified the Find My fixture over the air. The Lookout fixture row age agreed with the Single run. The operator confirmed the fresh SYNTH FIND MY row changed from LOW CONFIDENCE to HIGH. The first aggregate HIGH increment followed the first match by 602.357 seconds. Other unknown cells require a matched board run. |
| Wi-Fi SSID and probe request names | AP fixtures cover all six prefixes. Directed-probe fixtures cover all six. See the inventory for each receiver result. | Six prefixes apply to both paths. The channel-1 wildcard control passed independent decoding and the Lookout no-alert check. Named near-miss results are tracked per fixture. A real Wi-Fi network or a live Probes row does not validate a particular emitter. |
| Registered vendor prefixes | 96 entries across 24-, 28- and 36-bit prefixes. | Lookout can use the network BSSID, a public BLE address, or a nonrandom probe sender. Locally administered synthetic addresses cannot exercise the registered prefix directly. Use a legitimately assigned test device or desk fixtures; record the precise path tested. Buying another C5 alone does not close this gap. |
| Wi-Fi raw management frames | Two HACKER pads send a Pwnagotchi beacon and an open+locked evil-twin pair (made-up addresses; the Pwnagotchi signer is the real one). | On 2026-12-21 a Lookout handheld beside it told each once, as a MED, each time it was played (85 beacons in two and a half minutes; the twin in twelve passes). On 2026-12-31 Lookout 0.9.0 told the twin once, 35 s after it found the pair; the pair before that date is by one maker, which 0.9 does not tell. Deauth is detector-only: the C5 radio refuses to inject deauth frames. |
| Zigbee, Thread and Matter | Roadmap only. | No shipped matcher identified in these handheld tables. C6 hardware is planned for a separate bench; define the observable protocol evidence and receiver path first. None of the shipped rows currently establishes a requirement for SDR hardware. |

## Handheld UI review before the family-grid revision

The current four-tab grid launches local BLE scenarios. It exposes 26 pads over 33 positive BLE fixtures. Five negative controls stay in the bench library. The grid does not yet provide a family-level view of the complete target inventory.

| Operator surface | Available on the spare | Gap against the specification |
|---|---|---|
| Trackers | Find My, three Tile pads, SmartTag and four generic tracker pads | Service codes dominate the choices. Group related signatures while preserving individual selection for controlled comparisons and continuous presence tests. |
| Cameras | Five Axon BLE pads, BodyWorn and Flock BLE | Axon variants occupy separate pads. Axon and Flock AP names and directed probes require host-controlled XIAOs. The grid provides no indication of those additional paths. |
| Devices | Flipper, Meshtastic, WardriveESP, drone BLE marker and Glasses | Flipper and Glasses cycle signatures. A run cannot isolate one variant from the touchscreen. Pineapple is host-only. DJI vendor evidence, the Wi-Fi beacon marker, NAN and full Remote ID need distinct coverage states. |
| Sensors | Five service-code pads | The operator sees codes instead of the gunshot-sensor family name. Each service is independently selectable. |
| Infrastructure and vehicle equipment | No Samsara, Cradlepoint or AirLink entry | Lookout ships three Samsara, two Cradlepoint and one AirLink vendor-prefix alert rules. The specification requires locally administered synthetic addresses. Exercising a registered prefix over the air needs an approved fixture method or an appropriately assigned test device. The inventory includes 96 vendor-prefix entries overall. |
| Ordinary traffic, control cases and future radios | Bench controls are outside the operator grid | The XIAO bench covers ordinary APs, load and named probes. Wildcard probes, full protocol examples and future Zigbee/Thread/Matter paths need explicit coverage states. |
| Setup and running state | Skateboard category bar, square pads, timing in Settings, same-pad STOP, countdown and expiry | Before START, the grid does not identify duration, signal type, channel or required actor. An operator cannot discover host-run or unavailable paths here. The intermittent touch freeze still lacks a verified root cause. |
| Results | Host comparison scorer and bench records | The grid does not present independent reception, scanner return, handheld delivery or alert outcomes. Preserve unknown stages. Standalone remote actor control is a later milestone. |

The review identified the need for a browsable target-family catalog showing available signals and where each runs. Keep one-tap start for the default local scenario and offer individual signature selection for repeatable tests. Host-only entries should identify the required actor; hardware-blocked entries should explain the missing fixture method. Track this separately from implementing and validating each missing emission path.

## Family grid implementation

The default grid groups Tile, generic trackers, Axon, Flipper, glasses and gunshot sensors by family. Settings offers individual BLE signatures for controlled comparisons. Each runnable pad shows its BLE duration. The five tabs are Trackers, Hacker, Cameras, Field and Fleet. Titles keep a consistent height and wrap between words. Timing, required hardware and planned status use smaller text. The owner approved the appearance on the spare. The catalog includes the host Wi-Fi bench and the registered vendor families from the inventory, with Samsara, Cradlepoint and AirLink first under Fleet. Informational cards do not transmit. The catalog does not supply missing vendor hardware, implement NAN or remote actor control, or validate proposed future radios.

## Tracker profile pack 1

The desk checks cover the bytes passed to the driver, distinct synthetic identities, profile selection, single and repeated appearances, and finite expiry in both orientations. A desk replay decoded the fixtures and fed sightings through the shipped Lookout `9118231` BLE rules and pinned Skateboard tracker. The five tracker fixtures promoted at ten minutes and both controls stayed unalerted.

| ID | Touch profile | Advertisement evidence | Expected Lookout result |
|---|---|---|---|
| 2 | Find My | Company `0x004C` with marker bytes `12 19` | FIND MY TAG, corroborating on first sighting, HIGH on a sighting after ten minutes listed |
| 3 | Tile FEED | Complete 16-bit service `0xFEED` | TILE, same timed promotion |
| 4 | Tile FEEC | Complete 16-bit service `0xFEEC` | TILE, same timed promotion |
| 5 | Tile FD84 | Complete 16-bit service `0xFD84` | TILE, same timed promotion |
| 6 | SmartTag | Complete 16-bit service `0xFD5A` | SMARTTAG, same timed promotion |
| 7 | Battery | Complete 16-bit service `0x180F` | Ordinary BLE sighting with no watchlist match or HIGH promotion |
| 8 | Maker Only | Company `0x004C` with no maker bytes | Ordinary BLE sighting with no watchlist match or HIGH promotion |

Profile 1 retains the timed Flipper service marker `0x3082`. In the resumed portrait test the Mac decoded that service, Lookout's aggregate alert counter incremented on the next scan, and the Mac received zero fixture reports in 83 full one-second bins after STOP.

### Board acceptance procedure

1. Confirm physical board identity before each flash. In both orientations, check silent boot and setup, then verify START, manual STOP during transmission and quiet, and automatic expiry. Use a separate receiver to check for silence and record the observation interval.
2. Independently decode each selected advertisement and verify its name, evidence, random address type and nonconnectable frame. Check the 12-minute controller deadline and UI state against the receiver with the host disconnected.
3. Begin each Lookout trial with a fresh row for that fixture. The fixture identity is stable across runs, so a retained row can carry age from an earlier trial. Use Single to check the first sighting and absence, Timed for repeated appearances and gaps, and 12 min to check the ten-minute boundary measured from Lookout's first sighting. Record the controls through the same interval and score false positives.

Axon BLE pads now cover services FC81, FE6B and FE6C, company 034D, and the Axon Device name prefix. Separate near-miss pads exercise an adjacent service and a one-character name change. The Wi-Fi bench provides Pineapple SSID and near-miss AP commands. Fixture bytes and expected rule tiers passed desk checks against Lookout `052b292`. The owner requires HIGH for Axon. The earlier Lookout build showed BODY CAM with MED evidence for all three service fixtures. On the revised, uncommitted Lookout build, the owner confirmed BODY CAM HIGH for FC81. The owner also observed HIGH on the revised handheld for FE6B, FE6C and company 034D. All four hardware severity checks passed. First-sighting timing was verified at the desk. The earlier build showed MEDIUM for the company fixture; its rule label remains unconfirmed. The name fixture showed BODY CAM HIGH. Lookout received both near-miss fixtures. The operator observed no HIGH for the name control. The service control's alert outcome remains unknown because its Nearby record identifies reception only. Lookout displayed HIGH for the Pineapple AP-name fixture with a reporting node and showed the near-miss in Nearby Networks without a HIGH indication. Lookout also showed PINEAPPLE HIGH with kind WIFI CLIENT for the positive channel-1 directed probe. The operator confirmed the near-miss requested name in Probes; the marked-sender count stayed flat throughout its run. The AXON- AP name produced BODY CAM HIGH. AB2, AB3 and AB4 AP names and directed probes showed HIGH. Lookout confirmed BODY CAM and Wi-Fi Client for each directed probe. The generic AXON- directed probe and individual control checks remain open; see RULES.csv for per-path evidence. Samsara, AirLink and Cradlepoint already have HIGH vendor-prefix rules. Those paths require an approved address fixture or a desk injection and retain their separate evidence status.

Pads 18–38 cover the 21 additional BLE inventory entries previously marked for a C5 profile. The radio-byte test and pinned Lookout matcher check each fixture separately. All 21 now have independent radio decodes and matching Lookout tracked evidence. Four alert rules showed HIGH and 17 corroborating rules showed LOW in the short sweep. A fresh hardware run confirmed LOW to HIGH promotion on all four new tracker rows, 602.4–605.6 seconds after each first observed LOW.

### Family grid STOP and expiry follow-up

On the landscape spare, a single STOP tap returned Find My to idle. The independent receiver missed that transmission. For the Flipper family it decoded all four variants and then saw none for 51 seconds across the next scheduled window after STOP. On a separate 30-second Single run, the operator confirmed automatic return to idle and the independent receiver recorded over three minutes without another Flipper observation. Portrait STOP and expiry passed the desk checks. This trial did not reproduce the intermittent freeze.

On a separate 30-second Single run of the Flipper family, Skinwalker reported one transmission window and automatic expiry. The Mac decoded nine advertisements across the three variants its capture monitored (three name, two service 3081, four service 3083). Lookout reported scanner activity but supplied no fixture-specific row during the capture. Reception and classification on Lookout are unmeasured for this run.

### Flipper family Last Run receipt

In the first paired 30-second Single run, Skinwalker expired and reported idle without a radio fault. Lookout's bench reported HIGH for the original service, the name and both alternate services. All four appeared in complete scan passes inside the transmission run. The host missed one pass before the tap and sent an unmeasured receipt, which Skinwalker acknowledged. Replaying this capture after separating pre-run stream completeness from run completeness recovered all four variants. The receiver's tier is tracker evidence. On-screen notification was outside this check.

A second 30-second Flipper run completed with eight interior scan passes and all four variants observed. Lookout reported HIGH, Skinwalker acknowledged the corresponding Last Run receipt, and automatic expiry returned the transmitter to idle without a fault. The complete capture passed continuity checks. Lookout’s original firmware was restored and verified. Receipt acceptance was observed over USB; the physical Last Run screen was not inspected during this run.

## Fleet Wi-Fi acceptance

Run `python3 tests/check_receiver_rules.py` for Skinwalker's Cradlepoint desk
fixture. It injects four Wi-Fi scan results into the pinned receiver tracker.
Both registered prefixes raised CRADLEPOINT at HIGH. Both locally administered
controls advertised the vendor name, entered the table, and raised no alert.
The test runs entirely in memory. Controlled over-the-air acceptance of a registered-prefix positive remains
open. The operator separately reported a Cradlepoint sighting on Lookout
during a walk. Its prefix, severity, and the other scanner's capture are
unverified.

A two-XIAO hardware run exercised the Cradlepoint name-only control on
channel 6. The fixed-channel witness required the exact fixture SSID, local
source and BSSID. It counted zero matching beacons in a four-second idle
baseline, 76 in eight seconds of transmission, and zero in a fresh five-second
window after the actor acknowledged STOP. The Mac saw no matching SSID in
three scans during an earlier attempt.

In a separate paired run, the Lookout handheld scanned directly with node
forwarding disabled for the test. A temporary count-only readout used the
production network table from Lookout revision `2b07f1f` and selected the
exact synthetic BSSID, SSID and channel. The table began empty for the
fixture, then showed its sighting count advance from one to two. The row's
watch and alert fields stayed zero on both passes. The actor acknowledged
STOP. This verifies the name-only negative control on the handheld.
The original handheld and XIAO firmware were restored and verified.

## Vendor inventory sweep

Skinwalker's USB-driven XIAO bench emitted all 96 reviewed prefix descriptors
in inventory order, beginning with EF JOHNSON. An independent XIAO received
all 96 on channel 6. Each appearance ended with an acknowledged STOP. The
prefix travels in a synthetic SSID and the transmitter uses a local address.
This run establishes descriptor delivery only. The separate native-address
desk sweep checked the same inventory using the pinned Lookout network
tracker. All 27 alert entries and 69 corroborating entries matched their
expected tiers. All 96 local-address controls stayed unmatched. Native
vendor-address RF acceptance on the production handheld remains open.

## Wildcard Wi-Fi probe acceptance

On channel 1, the XIAO actor completed 30 active scans in its 30-second
window with zero driver rejections and returned to idle at expiry. The
independent witness decoded 30 probe requests with the exact local source
and an explicit zero-length SSID element. Both receiver counts started at
zero. A temporary count-only readout on Lookout `2b07f1f` counted 12 frames
from that source at the random-address wildcard discard branch. Its probe
table had zero rows, marks, or alerts for the fixture after expiry. This
establishes the expected no-alert outcome for the wildcard control.


## Handheld-operated EF Johnson

Field → EF JOHNSON starts the handheld's own channel-1 synthetic Wi-Fi AP.
The first family has one vendor-prefix fixture. A second tap stops the run.
The schedule enforces quiet intervals and expiry; a radio timer separately
bounds each on-air window. Desk checks cover the configured address against
the pinned receiver, touch actions in both rotations, and Last Run. Last Run
counts successful driver starts per scheduled window. Reception and severity
remain unmeasured until a receiver receipt for the same run is applied.
In the handheld-operated Single run, the Field pad started transmission.
The independent witness received 144 matching channel-1 beacons, and Lookout
reported a fresh EF JOHNSON match at HIGH with its alert flag set. Skinwalker
entered its quiet interval and expired at 30 seconds with no fault. The
witness count stayed flat for five seconds after expiry, and Skinwalker
acknowledged the HIGH receipt for the same run. In a second Single run the operator tapped the same pad to stop during
the first transmit window. The radio went directly from on to idle without
a fault or expiry event. The independent witness counted 38 matching beacons
and then five seconds with no additional matches. Lookout again reported EF
JOHNSON at HIGH and Skinwalker acknowledged that run's receipt. The physical
Last Run page was not visually inspected.

## Handheld-operated Utility Inc

Cameras → UTILITY INC selects both reviewed vendor prefixes. Each 15-second
transmit window spends its first half on A and its second half on B. In
Signatures view either variant can be selected independently. The A-to-B
change counts as one scheduled window in Last Run. Both address matches
were checked against the pinned receiver. In a handheld-operated Single
run, the independent witness decoded 72 A and 72 B beacons. Lookout reported
a fresh UTILITY INC HIGH alert for each address. The transmitter went quiet,
expired at 30 seconds without a fault, and acknowledged the same-run HIGH
receipt. The witness counts stayed flat for five seconds after expiry.

## Handheld-operated AirLink

The operator tapped Fleet → AIRLINK on Skinwalker. In the Single run the
independent XIAO counted 145 matching beacons. Lookout identified the exact
synthetic AP as AIRLINK at HIGH with its alert flag set. The radio entered
its quiet interval and the run expired at 30 seconds without a fault.
The witness saw no additional matching beacon for five seconds after expiry.
Skinwalker acknowledged the HIGH receiver receipt for the same run. The capture did
not record a paired empty baseline before the tap. The physical Last Run
page and an early STOP were outside this trial.

## Handheld-operated SEON Design

Both receivers started at zero. A tap on the Cameras pad started a 30-second Single run. The independent XIAO counted 145 matching beacons. Lookout raised a fresh SEON DESIGN HIGH alert. Skinwalker expired without a fault and acknowledged the receiver result for that run. The XIAO heard no further matching beacons during the five seconds after expiry.

## Shielded handheld vendor-prefix batch

The fixed bench inventory contained the remaining 91 registered prefixes. Skinwalker began idle with an empty baseline on both receivers. For each fixture the independent XIAO matched the synthetic name, beacon source and BSSID on channel 1. Lookout stayed on channel 1 in Nodes mode and independently matched the address and name, the expected vendor label, rule tier and alert flag. The host required a STOP acknowledgement between fixtures. All 91 passed in 91 appearances. The batch covered 22 alert rules and 69 corroborating rules. RULES.csv gives the witness count at acceptance for each prefix. Later beacons before STOP may increase the final count.

This run exercised the production Wi-Fi fixture driver on Skinwalker through a USB-only bench entry point. It establishes native radio and receiver coverage. Operator pad selection, Last Run receipt delivery and five seconds of post-STOP silence were outside this batch. The three boards were restored to their verified pre-batch images.

The family grid now selects all 96 vendor fixtures. For Axon and Flock, Menu → Signals → AXON / FLOCK selects BLE or Wi-Fi. The other families use their existing category. Families cycles the selected vendor’s prefixes during each transmit window. Signatures exposes individual prefixes. The desk suite checks pad reachability in both orientations, each Wi-Fi family’s rotation, STOP, and unique matches against the pinned receiver inventory. The 91 per-prefix RF measurements above used the USB bench entry point.

On the production grid the operator started Samsara and Cradlepoint from Fleet and saw both appear on Lookout. Cradlepoint showed STOP and TRANSMITTING before the entry appeared on Lookout. The elapsed time, the exact prefix seen and the displayed tier were not measured in this screen check.

The [shielded bench reconstruction](bench/wifi/shielded/README.md) includes the original count-only observation file and a checksum verifier, fixed case table, actor and witness sources, and the Lookout readout patch against its measured base. All three images rebuilt from clean pinned checkouts. The historical counts ranged from 4 to 10 by acceptance.

The BLE Last Run bench accepts a synchronization request from a new USB reader. It releases an orphaned capture and preserves the receiver's last ID so late records cannot close the new run. A two-capture board check deliberately abandoned the first run, synchronized, armed a fresh ID and sent a stale END. The second capture returned a fresh fault-free pass and its own END without reboot. This checks capture recovery independently of radio classification.

## DJI family pad reception

The operator started the DJI family from the Field grid on Skinwalker. The run expired without a fault. The independent XIAO heard all nine variants. Across 26 consecutive published passes with Lookout fixed on channel 1, Lookout reported all nine with the expected vendor label, corroborating tier and alert flag. Skinwalker acknowledged the 9/9 receiver receipt for that run. The physical Last Run screen was not inspected. This single run measures this bench configuration. See the [count-only record](bench/wifi/shielded/evidence/dji-family-pad.json).

## DJI multichannel comparison

In one 30-second DJI family run, the fixed channel-1 witness heard all nine variants. Lookout completed four published passes of 38 channels each, visiting channel 1 on every pass. It heard two variants and correctly classified both as corroborating. Skinwalker acknowledged the 2/9 receipt after expiry. The earlier fixed-channel run yielded 9/9. These are individual trials; a general capture rate remains unmeasured.

[Count-only sweep record](bench/wifi/shielded/evidence/dji-family-sweep.json)

## Slow timing against a sweeping receiver

Three DJI family runs from the pad, one after another, with the boards in the shield box. The witness stayed fixed on channel 1 and heard all nine variants in every run. Skinwalker acknowledged each receipt.

| Run | Skinwalker timing | Lookout scan | Published passes | Lookout heard | Classified as expected |
|---|---|---|---|---|---|
| 1 | Single, 30 s | Fixed on channel 1 | 26 | 9/9 | 9 |
| 2 | Single, 30 s | 38 channels a pass | 3 | 1/9 | 1 |
| 3 | Slow, 4 min 30 s | 38 channels a pass | 26 | 9/9 | 9 |

In run 3 Lookout recorded one or two sightings of each variant while the witness counted 127 to 145 beacons each. Runs 2 and 3 used the sweep bench build, with channel 1 visited on every measured pass. These are single trials on the bench receiver build at its recorded base; they do not give a capture rate, and the product firmware was not the receiver. The physical Last Run screen was not inspected after these runs.

Records: [fixed, fast](bench/wifi/shielded/evidence/dji-family-fixed-ch1-fast.json), [sweep, fast](bench/wifi/shielded/evidence/dji-family-sweep-fast.json), [sweep, slow](bench/wifi/shielded/evidence/dji-family-sweep-slow.json).

A fourth run used the Motorola Sol family, the first family other than DJI through the runner: Slow timing, 3 min 30 s, against the same sweeping receiver build. The witness heard all seven variants, 141 to 145 beacons each. Across 20 published passes of 38 channels, Lookout heard all seven, one or two sightings each, and classified all seven as expected. Skinwalker acknowledged the receipt. One trial; the same limits apply. [Record](bench/wifi/shielded/evidence/motorola-sol-family-sweep-slow.json).

### Repeats

Five more DJI runs against the same sweeping receiver build, each from a restarted receiver and witness. The witness heard 9/9 in all five.

| Timing | Runs | Lookout heard, per run | Variants heard of those sent |
|---|---|---|---|
| Slow | 3 | 9/9, 9/9, 9/9 | 27 of 27 |
| Single | 2 | 1/9, 1/9 | 2 of 18 |

With the earlier runs that makes Slow 4 of 4 runs complete (36 of 36 variants) and Single 3 runs at 1/9 each (3 of 27), all on this bench and this receiver build. Five Single repeats were planned; the series was stopped after two at the owner's request. One Single attempt was discarded before measurement because the receivers had already heard the fixtures. Records are `dji-family-repeat-*.json` beside the others.

<!-- rules-bench:start -->
## Unattended rule bench

Folded 2026-12-13 by `bench/rules/fold.py`. The handheld sent each case alone through its USB `START` command (the opened pad's start), on Wi-Fi channel 1 or BLE; the XIAO witness counted frames from the case's address that meet the rule as written in RULES.csv; Lookout `f4bc4f8` with the readout patch in `bench/rules` listed the row with its label, tier and alert flag. Pass needs both. Alert-after-ten-minutes rules were judged at their first tier only. Two runs on 2026-12-13, both from the same boards and builds: the 146 rules that had been desk checks only (17:02, 146 of 146 on the first try), then all 274 cases with `--all` (18:18, 274 of 274 on the first try, in 19 minutes 44 seconds). The table is the second run.

| Kind | Passed | Run |
|---|---|---|
| Vendor prefix | 206 | 206 |
| BLE advertisement | 56 | 56 |
| Wi-Fi name | 12 | 12 |
<!-- rules-bench:end -->

<!-- rules-bench-channels:start -->
## Unattended rule bench, Lookout sweeping

Folded 2026-12-13 by `bench/rules/fold.py` from runs with `run_all.py --sweep`. Lookout `f4bc4f8` with `bench/rules/lookout-f4bc4f8-sweep.patch`: its scan as shipped, every channel in turn, Nodes off. The handheld sent each Wi-Fi case alone on the channel named, on until STOP; the witness listened on that channel. Pass needs both, as above. Each rule's RULES.csv evidence ends with the channels it passed and missed on. 218 rules have a result. Channel 6 ran all 218 Wi-Fi cases; channels 11, 36, 48 and 149 ran a sample (`--sample 12`: all 12 Wi-Fi names and 12 vendor prefixes spread through the list), since the rules were already proven on channel 1 and another channel only asks whether Lookout hears a network there.

| Channel | Rules passed | Missed on both attempts |
|---|---|---|
| 6 | 218 | 0 |
| 11 | 24 | 0 |
| 36 | 24 | 0 |
| 48 | 24 | 0 |
| 149 | 24 | 0 |
<!-- rules-bench-channels:end -->
