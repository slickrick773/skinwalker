# Vendor-prefix transport bench

Use two identified XIAO C5 boards. Build the actor and witness with
`pio run -e bench -e witness` in this directory. Run `run.py` with the USB
identities in `--actor` and `--witness`. Add `--family "EF JOHNSON"`
to select a single family. The default is inventory order.

The actor advertises a local channel-6 test AP with an SSID consisting of
SYNTH OUI and the hexadecimal prefix. The number of digits preserves the
24-, 28- or 36-bit allocation. It starts idle, accepts STOP, and expires each
appearance after 30 seconds. The witness accepts only a matching source,
BSSID, channel, and well-formed fixture label. The host advances after
independent receipt and confirmed actor stop.

This measures descriptor transport. The registered prefix is carried in
the SSID; the AP address remains locally administered. Production Lookout
matches a registered prefix in the AP address. A pass here does not close
native vendor-address or handheld acceptance. Run
`python3 tests/check_receiver_rules.py` from the product root for the
separate native-address desk test.
