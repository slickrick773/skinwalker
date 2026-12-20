# Skinwalker flasher

A page that writes Skinwalker to its boards from desktop Chrome or Edge over Web
Serial. A release's page is hosted at https://slickrick773.github.io/skinwalker/; this builds the
same page to serve from this computer.

```
python3 tools/web_site.py
cd web/site && python3 -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765`. Connect and check, read the board's address in the report,
choose the image, write, press RST. `web/site/` is built output and is not in the repository.

| File | What it is |
|---|---|
| `index.html`, `app.mjs` | The page, adapted from the ESP32-C5-BSP's web doctor at `805b551` |
| `doctor.mjs`, `rom.mjs` | Unchanged copies from the same commit (MIT, `LICENSE-ESP32-C5-BSP`) |
| `vendor/` | Espressif's esptool-js 0.7.0, unchanged, with its licences |
| `../tools/web_site.py` | Builds both images and lays out the folder to serve |

- **Two images.** `skinwalker` for the Waveshare ESP32-C5-Touch-LCD-3.5 and `skinwalker-node`
  for the Seeed XIAO ESP32-C5. The chip cannot say which board it is on; the choice is yours.
- **Four pieces, nothing at 0x0.** Bootloader at 0x2000, partition table at 0x8000, a blank
  start-up choice at 0xE000 and the program at 0x10000. Saved settings (0x9000) are not written.
- **No home folder in an image.** The images are built in `.pio/web` with it mapped out, and
  one that still names it is refused.
- **Limits carried over from the doctor.** 115200 baud only; press RST afterwards; no list of
  allowed boards.

## What has been tried

2026-12-12, at the desk: both images built and laid out; the page loaded from localhost with
Web Serial offered; each plan passed the page's own check and every piece matched its SHA-256
in the browser.

2026-12-13: two XIAO ESP32-C5 boards written with the node image from Chrome on a Mac, by the
owner; both then answered over USB as the new node build, idle, with no channel and no network.
**Not tried: the handheld image from this page.**
