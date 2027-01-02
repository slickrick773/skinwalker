# Skinwalker

Your detector says it sees them. Skinwalker makes it prove it.

<p align="center"><img src="media/skinwalker-boot.png" width="480" alt="Skinwalker's boot screen"></p>

A touchscreen test transmitter for Wi-Fi and Bluetooth detectors, on the Waveshare ESP32-C5-Touch-LCD-3.5. It wears
the signals a detector is meant to catch: trackers, hacker tools, cameras, field gear, fleet routers. No hunting
for the real thing. Tap a pad and the signal goes out, built the same way every time, for a known length of time.

The radio starts silent and every run is set to end. What it sends is made up to match the watch list: real makers'
address blocks, invented devices behind them.

> **For authorized testing only:** your own devices, systems and networks, or those you have explicit permission to
> test. Transmitting signals that imitate other devices may be regulated where you are; you are responsible for
> complying with local law. The author does not condone any illegal use.

**[Flash it](https://slickrick773.github.io/skinwalker/)** · [Get v0.3.0](../../releases/latest) · [Release notes](docs/releases/v0.3.0.md)

## What is in it

<p>
<img src="docs/releases/v0.3.0/skinwalker-0.3.0.gif" width="49%" alt="A quick cut through the pads">
<img src="docs/releases/v0.3.0/04-guided-run.png" width="49%" alt="A guided test running">
</p>

![The landing page, a signal running, a guided test's results](docs/releases/v0.3.0/sheet-1.png)

![Settings, the glossary, one entry](docs/releases/v0.3.0/sheet-2.png)

![New in v0.3.0: the end of CAMERAS, a plate reader maker's 24 address blocks opened, the end of FLEET](docs/releases/v0.3.0/sheet-3.png)

Desk drawings of the firmware's own pages. The film: [watch it](https://slickrick773.github.io/skinwalker/film/skinwalker-0.3.0.mp4) (18 s, no
sound). Upright for a phone: [watch it](https://slickrick773.github.io/skinwalker/film/skinwalker-0.3.0-portrait.mp4).

- 389 signals, one for every entry on Lookout's list. A few are controls that should not alert. Five tabs: Trackers, Hacker, Cameras, Field, Fleet.
- Adult toys, as Lookout tells them. Behind the ADULT TOYS switch in SETTINGS, SIGNALS; off the pads until you turn it on. A
  bench start over USB does not ask the switch.
- A glossary on the board: the pads, the makers, the terms, and why you would want to know.
- Nine colour themes, the same as Lookout's. A new board starts on the first, SIGNAL TRAIL.
- Four timings: 6 x 15 s on/off, one 15 s burst, 12 minutes on (for slow alerts that wait for presence), 15 s per variant
  (Wi-Fi families with more than one variant; anything else started that way runs as one burst).
- A two-channel Wi-Fi test: two battery-powered XIAO ESP32-C5 nodes on channels 6 and 9, one sending background
  load. No computer needed.
- A key for the node link. A node obeys a handheld that holds the key it was given at ADD. That key crosses the air
  unprotected while ADD is open, said again until the node has it: add nodes where nobody is listening. RESET on a
  node keeps the key. Hold BOOT for 3 s while idle to erase
  the pairing, a healthy one too, if storage accepts the change.
- Wi-Fi country US on the handheld. A bench run over USB can pick channel 1 to 11, 36 to 48 or 149 to 165; pads stay
  on channel 1. Anything else is refused, the radar channels included.

## What you need

- A Waveshare ESP32-C5-Touch-LCD-3.5.
- A detector to point it at.
- Optional: two Seeed XIAO ESP32-C5 boards on battery, for the two-channel test.
- Optional: a printed case with room for a battery: [GitHub](https://github.com/slickrick773/waveshare-c5-35-battery-case), [MakerWorld](https://makerworld.com/en/models/3871491-battery-case-for-waveshare-esp32-c5-touch-lcd-3-5).

## The flasher

One click, nothing to install: **[slickrick773.github.io/skinwalker](https://slickrick773.github.io/skinwalker/)**

Open it in desktop Chrome or Edge, plug the board in, write. It flashes the handheld and the node over USB.

- **Checks first.** Connect and it shows the chip and the end of the board's address. Checking changes nothing on
  the board.
- **Asks before it writes.** Type the last three bytes of the address it shows. It reads the address again just
  before it writes and stops if it changed.
- **Saves first.** It reads the first 64 KB of the board and sends it to your downloads folder before anything is
  written. The page cannot see whether your browser kept it. That file holds the board's saved settings and the
  key the handheld and its nodes share: keep it to yourself.
- **Checks its work.** After writing, every piece is read back and compared. Saved settings are kept.
- **Two images.** The handheld and the XIAO node.
- **Listens.** It can show what the board says over USB.
- **Stays with you.** Nothing read from a board leaves the browser.

After writing, press RST. If the chip does not answer, put the board in download mode by hand: hold BOOT, tap RST,
release BOOT, then connect again.

Offline, the same page is in `skinwalker-0.3.0-installer.zip` from [the release](../../releases/latest): unzip it,
run `python3 -m http.server 8765 --bind 127.0.0.1` in that folder and open `http://127.0.0.1:8765`. Opening
`index.html` straight from the folder does not work.

Built on the [ESP32-C5-BSP](https://github.com/slickrick773/ESP32-C5-BSP) web doctor and Espressif's esptool-js.

## Using it

1. Put Skinwalker beside the detector.
2. Choose a timing in the menu, pick a tab, tap a pad. Tap again to stop, or let the run end itself.
3. Read the result on the detector.
4. Channels 6/9: Menu → Device → Nodes, ADD the nodes, START. Two minutes.

The timings, the faults and the nodes in full: [docs/USING.md](docs/USING.md).

## In the release

| File | What |
| --- | --- |
| `skinwalker-0.3.0-installer.zip` | The flasher and its images, to run offline |
| `skinwalker-0.3.0-papers.zip` | The disclaimer, the credits and the licences' texts |
| `skinwalker-0.3.0-handheld-relink.zip` `skinwalker-0.3.0-node-relink.zip` | Each image's compiled parts, the source of the Arduino core and its libraries, and the script that links them again |
| `SHA256SUMS.txt` | Checksums of all of the above |

## How it was checked

- A second receiver stood witness: it heard all 274 cases the handheld could then send, and Lookout matched each on
  the first try.
- The 34 rules added since went out once over the air; each landed in Lookout's alert log with the right name and
  level.
- With Lookout sweeping as shipped, channel 6 passed 218 of 218 Wi-Fi cases.

## Built against Lookout

<p align="center"><img src="media/lookout-boot.png" width="360" alt="Lookout's boot screen"></p>

[Lookout](https://github.com/slickrick773/lookout) is the handheld detector these signals come from: 2.4 and 5 GHz Wi-Fi and Bluetooth, a watch list, graded
alerts. A detector nearby may pick the same signals up too.

## Build it

The source is all here, the kit it is built on included (`kit/`). You need [PlatformIO](https://platformio.org) and,
for the desk checks, a C++17 compiler, Python 3 and Node. The checks use `c++` on your PATH.
They run with GCC on Linux and Apple Clang on macOS. Without Node the flasher's checks are skipped, and say so. One
check is the maintainer's: it compiles against Lookout's and the kit's development checkouts at commits the public
copies do not carry, and says it was skipped without them.

```sh
python3 tests/run.py            # desk checks, no board needed
pio run -e emulator             # the handheld
pio run -d bench/wifi -e node   # a node on a XIAO ESP32-C5
```

| Path | What |
| --- | --- |
| `src/` | The handheld: the pads, the signal library, the pages |
| `nodes/`, `bench/wifi/` | The two-node link and the node's firmware |
| `kit/` | Skateboard: screens, tables and the radio code for the chip |
| `tests/` | Desk checks |
| `web/` | The flasher page |
| `bench/` | The rigs the signals were proven on |

## Send a change

Pull requests are welcome. Run `python3 tests/run.py` first. No real device addresses, places or captures in anything you
send: tests use made-up ones. A change under `kit/` is fine to send; say so and it gets carried into the kit.

## Disclaimer and licences

Skinwalker is free software under the [GNU General Public License, version 3](LICENSE), with no warranty. Copyright
(C) 2026 slickrick773. That covers everything here that is not someone else's, the kit in `kit/` included.

Additional permission under GNU GPL version 3 section 7: if you modify Skinwalker, or any covered work, by linking or
combining it with the libraries Espressif Systems publishes only in compiled form (the Wi-Fi, Bluetooth and radio
libraries of ESP-IDF and of the Arduino core for ESP32), the licensors of Skinwalker grant you additional permission to
convey the resulting work. Corresponding Source for a non-source form of such a combination shall include the source
code of the parts of Skinwalker used, and need not include the source code of those libraries.

Read [the disclaimer](DISCLAIMER.md) before using it. What is in the firmware, whose it is and under which licence
is in [CREDITS.md](CREDITS.md); the licences' texts are in [licenses/](licenses/).
