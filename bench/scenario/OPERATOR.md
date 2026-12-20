# Channel 6/9 scenario bench: operator sheet

Runs the scenario in `overlapping-6-9-v1.json` once from the handheld and scores it per channel.
Two nodes send twenty two-second target appearances each, on channels 6 and 9 at the same
times, for 120 s. Channel 6 also carries a 40-beacon load. The report gives, per channel,
appearances expected, sent, heard by a witness and heard by Lookout. For each appearance
Lookout missed it gives the cause, or names the evidence that is missing.

First complete run on boards 2026-12-13. No A B B A comparison yet.

## Boards

| Role | Board | Image (in BUILD_DIR) | Port |
|---|---|---|---|
| actor | Skinwalker handheld (Waveshare C5 3.5") | `images/actor` | required |
| receiver | Lookout handheld (Waveshare C5 3.5") | `images/receiver` | required |
| node 6, node 9 | two XIAO ESP32-C5, added to the handheld | `images/node` | optional |
| witness 6, witness 9 | XIAO ESP32-C5 | `images/witness` | optional |

- Actor: Skinwalker's own build. It adds `NODES,START`, `NODES,STOP` and `NODES,STATUS` over USB. They do what a tap on 6/9 RUN does, and only when a tap would.
- Receiver: Lookout `f4bc4f8` plus `lookout-f4bc4f8.patch`. After each published Wi-Fi pass it prints one `LS` line per scenario row. It does not change how Lookout scans: its Nodes setting and any other setting are the configuration under test.
- Then `lookout-f4bc4f8-diag.patch` (bench only, applied by `build.py` after the first). After each published pass it prints one `LD` line for channel 6 and one for channel 9: what that channel's own scan call came to. The scan calls pass through link wrappers that count and change nothing. The `LS` lines are unchanged.
- Nodes on USB give the exact start and the windows each node's driver took. Without them the start is known only to within the time the handheld took to see both nodes run, and "sent" is unknown.
- A witness on a channel says whether each appearance was on air there. One witness covers one channel. Without one, "heard on air" is unknown for that channel.

## Setup (once)

1. Build: `python3 bench/scenario/build.py BUILD_DIR` (a new folder; several minutes). It prints one `c5flash.py ... write ...` line per image.
2. For each board, with only that board plugged in: `c5flash.py --port PORT info` and note the address tail. Back up any board that is not a Skinwalker board first (`read 0x0 0x610000 BACKUP.bin`). Then run the printed write line for its role. Both nodes take the same node image.
3. On the handheld: Nodes page, NEW NODES → ADD for any node not yet added. Wait until 6/9 RUN shows START. Leave the handheld on that page.

## Run (the one command)

```
python3 bench/scenario/run.py --actor PORT --receiver PORT --label normal --output scenario-YYYYMMDD.jsonl \
    [--node6 PORT] [--node9 PORT] [--witness6 PORT] [--witness9 PORT]
```

- Opening the ports restarts Lookout and the witnesses. The handheld and the nodes keep running.
- It waits up to 45 s for: the handheld on its Nodes page with both nodes idle and ready; one published Lookout pass; each witness armed; each node on USB idle on its channel.
- It stops before START, with a message, if Lookout already hears a target, or if a node on `--node6` holds channel 9.
- Then `NODES,START`. The nodes stop themselves after 120 s. The command waits for the handheld to say EXPIRED and for two more Lookout passes, then prints the report. About two and a half minutes.
- If anything goes wrong after START, the run is still written, marked INCOMPLETE with the reason, and left out of the totals. A run still going at the end gets `NODES,STOP`.
- `--label` names the configuration under test. Use the same `--output` for every run of one comparison.

## A comparison

Run four times into one file, changing Lookout between runs, in opposite order: for example `--label normal`, then `candidate`, `candidate`, `normal`. The report then prints, per label, Lookout's catches per channel out of 40 and in all out of 80, and says the comparison is complete. Print the report again at any time: `python3 bench/scenario/report.py scenario-YYYYMMDD.jsonl` (`--json` for the numbers).

## Reading a miss

Each miss line gives the window (seconds after START), sent, witness and the Lookout passes across it. A pass marked "no ch6 control" did not hear that channel's control network, so Lookout did not visit the channel in that pass.

- `cause: not sent` — the node's driver took no frame in the window. A fixture failure, not a detector miss.
- `cause: not on air at the witness` — sent, but the witness on that channel heard none of it.
- `cause: Lookout did not visit channel N` — no pass across the window heard that channel's control.
- No cause, `missing: visit time within a pass` — Lookout was on the channel at some point in an overlapping pass, but it does not report when. The window and that visit may not have met.
- Other `missing:` lines name what was not attached: a node not on USB, no witness on the channel.

With the `LD` lines, each run also has a `diag ch6` and a `diag ch9` line. Each gives: in how many passes the driver listed the control on the channel's own visit; in how many the listener's tap heard the control's frames during that visit; the driver's record count (`ap_num`), passes where fewer were taken than it had, `get_ap_records` errors, failed scan calls, the lowest internal free memory after the scan, and passes with RECON `over` above 0. Under it, each pass's control is put in one of these:

- `not visited` — no scan call on the channel that pass, or it failed.
- `not heard on air at the visit` — the tap heard no frame of the control while on the channel. Not on air, or not received.
- `on air at the visit, not in the driver's list` — the tap heard it; the driver's records lacked it.
- `in the driver's list, not counted in the table` — taken from the driver; the row's count did not rise.
- `counted from another channel's visit` — not listed on its own visit, but heard on a neighbouring channel's.
- `listed and counted`.

The miss lines' "did not visit" is read from the control row only; the `diag` lines say whether the channel was visited.

## What this does not measure

Alerts and labels (these are ordinary networks); when inside a pass Lookout was on a channel; frame loss in the air beyond what one witness hears; Lookout with Nodes on, where node rows may reach the table without a per-pass count (untried).
