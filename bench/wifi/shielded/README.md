# Shielded handheld vendor acceptance

The archived November 20 capture contains one count-only JSON record per case. Run
`python3 verify_evidence.py` from this directory to check its digest, the fixture addresses,
the expected labels and tiers, and the 91 independent positive counts. Each receiver pair
records the row's times-seen count and whether its vendor label, tier and alert flag
all matched. Witness counts are sampled at acceptance. They range from 4 to 10.
These 91 cases used the USB bench entry point. Five earlier pad tests bring radio
coverage to 96. The recorded counts apply only to that historical run.

The verified build used PlatformIO Core 6.2.0. Install Git, Python 3, that PlatformIO version and pyserial. From this directory run
`python3 build.py NEW_DIRECTORY --lookout LOOKOUT_CHECKOUT --skateboard SKATEBOARD_CHECKOUT`.
Use a new destination and checkouts containing the revisions named by the script.
The script clones the two products at the recorded bases, checks out each product's
own kit pin, and builds the three bench images. The archived actor sources, witness
and fixture header are from the measured build. The patch reproduces the Lookout
readout against its actual base. These builds leave the normal product checkouts alone.

Before installing, identify each board with the fleet flasher and verify its restore image.
Use the emulator build for Skinwalker, lookout for the receiver, and bench for the XIAO.
With all three boards in the closed shield box, restart the receivers to clear previous
observations. Run `python3 run.py --actor PORT --receiver PORT --witness PORT --output NEW.jsonl`,
substituting the three identity-checked USB ports and a new output filename.
The runner checks for an empty baseline, waits for both receivers, requests STOP for each
case and retries missed cases once. The actor expires independently. Restore and verify
all three pre-test images after the run. The receiver runs published scan passes on channel 1 throughout the historical batch and DJI test. The bench patch enables Nodes mode, which pins the scan to the report channel. Multichannel sweep coverage requires a separate run.
A desk replay or the XIAO descriptor transport bench does not measure this path.

## Family pad

For the pad measurement keep the production UI on Skinwalker. Use the same two
receiver builds, freshly booted, and select the Families grid and Single timing.
Run `python3 family_pad.py --family DJI --actor PORT --receiver PORT --witness PORT --output NEW.json`.
Any Wi-Fi family with two or more variants in `cases.csv` can be named; the DJI records were made with this runner under its earlier name, `dji_pad.py`.
After READY, tap the family's pad once and let the run expire: 30 seconds under Single, or 30 seconds per variant under Slow. The host records
the distinct witness and Lookout ordinals, how many Lookout classified as expected,
and whether Skinwalker acknowledged the count for that run. The LOOKOUT HEARD row
in Last Run shows the receiver fraction. Displayed alert severity is unmeasured
because this readout checks the rule tier and alert flag rather than the UI tier.

For a multichannel comparison, build into a fresh directory using the additional
`--sweep` option, then run the same pad readout with `--require-sweep`. The
receiver runs with Nodes disabled. Its counter increments only after the Wi-Fi
driver completes a channel scan successfully. The host requires multiple channels,
including channel 1, in each measured pass. The witness stays fixed on channel 1.
