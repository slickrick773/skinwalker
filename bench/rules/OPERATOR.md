# Unattended rule bench: operator sheet

Sends every rule still marked "Desk rule check only" in RULES.csv over the air, one at a time,
with no taps. The first run (2026-12-13) passed all 146 such rules, so none are left: use `--all`
for all 274 cases, or `--only` for one kind. Your hands are needed for setup and restore only.

That run holds Lookout on channel 1 and sends every Wi-Fi case on channel 1. The channel run
(below) sends the Wi-Fi cases on another channel, with Lookout's scan as shipped.

## Boards

| Role | Board | Image (in BUILD_DIR) | Notes |
|---|---|---|---|
| actor | Skinwalker handheld (Waveshare C5 3.5") | `images/actor` | Skinwalker's own firmware from this branch; it adds the USB `START`/`STOP` commands, and a channel on `START`. Leave it on the pads page (not Settings, not Nodes). |
| receiver | Lookout handheld (Waveshare C5 3.5") | `images/receiver` | Lookout `ce063c2` plus `lookout-ce063c2.patch`: Nodes forced on (scan stays on channel 1), one `LW`/`LB` line per bench row after each pass. Bluetooth scanning must be on. |
| receiver, channel run | the same Lookout handheld | `images/receiver-sweep` | Lookout `ce063c2` plus `lookout-ce063c2-sweep.patch`: the scan as shipped (every channel in turn, Nodes as set on the board), the same lines, and an `LSCAN` line per pass. Nodes must be off. |
| witness | Seeed XIAO ESP32-C5 | `images/witness` | Listens on one Wi-Fi channel (1 unless the run asks for another) and BLE at once; never transmits a fixture. |

All three on USB to one Mac, within a metre of each other (a shield box is better, not required).

## Setup (once)

1. Build, from this repository: `python3 bench/rules/build.py BUILD_DIR` (a new folder each time; a few minutes).
   It prints one `c5flash.py ... write ...` line per image. Write `receiver` or `receiver-sweep` to the receiver board, whichever run is next.
2. For each board in turn, with only that board plugged in:
   - With the fleet flasher (`tools/c5flash/c5flash.py` in the BSP repository): `c5flash.py --port PORT info`, and note the address tail and the port.
   - Receiver and witness only: back up first, `c5flash.py --port PORT read 0x0 0x610000 BACKUP.bin`.
   - Run the printed write line for that role with its port. It verifies after writing.
3. Plug all three in. Note the three ports (`ls /dev/cu.usbmodem*`), matching each to the address tail you read.

## Run (the one command)

On a channel other than 1, `--sample 12` runs all 12 Wi-Fi names and 12 vendor prefixes spread through the list, about 5 to 8 minutes, instead of all the Wi-Fi cases (218 when this was measured, 222 now; about 50 minutes).

```
python3 bench/rules/run_all.py --actor ACTOR_PORT --receiver RECEIVER_PORT --witness WITNESS_PORT --output rules-YYYYMMDD.jsonl
```

- Opening the ports restarts the receiver and the witness; the handheld keeps running.
- It waits for the handheld idle, the witness ready and one published Lookout Wi-Fi and BLE pass, then prints an estimate and one line per case.
- Expect about 15 minutes if every case passes first time; a case that misses costs about 21 s and is tried once more after the rest. Upper bound about 1 h 45 min.
- Interrupted or unplugged: run the same command with the same `--output`; it resumes.
- `--only vendor|ble|wifi` runs one kind; `--all` runs all 274 cases, not only the desk-checked ones.
- It stops with a message, never guesses, if the handheld refuses a start or does not confirm its radio off.

## Channel run (Wi-Fi cases on another channel)

Same three boards, with `images/receiver-sweep` written to the receiver instead. The handheld and
the witness need images from a build of this branch or later (an older handheld refuses the
channel; an older witness does not answer it). On the receiver, Lookout's Nodes setting must be
off (Connections page); the run checks and says so if it is not.

```
python3 bench/rules/run_all.py --actor ACTOR_PORT --receiver RECEIVER_PORT --witness WITNESS_PORT --output channels-YYYYMMDD.jsonl --sweep --channel 6
python3 bench/rules/run_all.py --actor ACTOR_PORT --receiver RECEIVER_PORT --witness WITNESS_PORT --output channels-YYYYMMDD.jsonl --sweep --channel 11
python3 bench/rules/run_all.py --actor ACTOR_PORT --receiver RECEIVER_PORT --witness WITNESS_PORT --output channels-YYYYMMDD.jsonl --sweep --channel 36
python3 bench/rules/run_all.py --actor ACTOR_PORT --receiver RECEIVER_PORT --witness WITNESS_PORT --output channels-YYYYMMDD.jsonl --sweep --channel 149
```

- Each runs the Wi-Fi cases on that channel: 222 today (210 vendor prefixes, 12 Wi-Fi names); the runs of 2026-12-13 recorded here had 218 (206 and 12). One `--output` file holds all channels; each command resumes its own channel only.
- The handheld sends each case with `START,<id>,12 MIN,<channel>`: on until the bench sends `STOP`. The witness is moved to the channel first (`C<channel>`).
- Lookout sweeps 38 channels, about 11 to 12 s a pass, and lists a row when the pass ends. A case waits up to 30 s (two and a half passes; longer if Lookout reports longer passes).
- Estimates, from the pass time and where the channel sits in Lookout's sweep, not measured:

| Channel | Every case passes first time | At most |
|---|---|---|
| 6 | about 1 h 05 min | about 3 h 50 min |
| 11 | about 1 h 00 min | about 3 h 50 min |
| 36 | about 56 min | about 3 h 50 min |
| 149 | about 33 min | about 3 h 50 min |

- The handheld's Wi-Fi country is US (the owner's choice, 2026-12-13). Channels it sends on: 1 to 11, 36 to 48, and 149 to 165. Refused: 12 and 13, the radar channels 52 to 144 (a soft AP may not use them), and 173 to 177. Before the country was set, 149 failed on a board (`START,39,0,radio`): the driver's default country has no 149. Handheld images from `baa65b8` and earlier do not set US.
- `--sweep` alone is channel 1 with Lookout sweeping. A channel other than 1 without `--sweep` is refused.
- 5 GHz sending is untried on a board. If the handheld's Wi-Fi start fails, it answers `START,<id>,0,radio,<call>,0x<error>` (the driver call and its `esp_err_t`) and the run stops. With the radio confirmed off, the next `START` clears that error, so no restart is needed. A stop the driver refuses still needs a restart.

## After

1. `python3 bench/rules/fold.py rules-YYYYMMDD.jsonl` writes results into `RULES.csv` and `COVERAGE.md`. Review the diff.
   For a channel run, `python3 bench/rules/fold.py channels-YYYYMMDD.jsonl`: each rule's evidence keeps its channel 1 text and gains one note, the channels it passed and missed on with Lookout sweeping. A channel once passed stays passed. COVERAGE.md gets a table by channel; the channel 1 section is left alone.
2. Restore the receiver and the witness: `c5flash.py --port PORT write 0x0 BACKUP.bin`. The handheld keeps the bench build (it is the product build).

## What this does not measure

Displayed alert severity and screen behaviour on Lookout (the readout reports the rule tier and alert flag); alert-after-ten-minutes promotion (Find My, Tile, SmartTag, Find Hub are judged at their first tier); channels 12 and 13, and the 5 GHz radar channels; Lookout with Nodes on and nodes sweeping for it; Wi-Fi Remote ID frames and requested-network (probe) names, which the handheld does not send.
