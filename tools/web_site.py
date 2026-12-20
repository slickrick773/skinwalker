#!/usr/bin/env python3
"""Put Skinwalker's flasher together as a folder to serve from this computer or to host.

  python3 tools/web_site.py            build both images, then lay out web/site
  python3 tools/web_site.py --no-build lay out web/site from the last such build

The page (web/) writes four pieces a board: the bootloader at 0x2000, the partition table at
0x8000, a blank start-up choice (otadata) and the program in the first app slot. It refuses
anything aimed below 0x2000, so the merged image written at 0x0 by esptool is not used here.

The images are built apart from the everyday build, in .pio/web, with the home folder mapped
out of every recorded path; an image that still names it is refused. A release's folder is
what gets hosted; anything else is served on localhost only.

  cd web/site && python3 -m http.server 8765 --bind 127.0.0.1
"""
import hashlib, json, os, re, shutil, struct, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOTLOADER_AT, TABLE_AT = 0x2000, 0x8000
PAGE = ("index.html", "app.mjs", "doctor.mjs", "checks.mjs", "rom.mjs", "LICENSE-ESP32-C5-BSP")
# board name on the page, project folder, PlatformIO environment, what it is
IMAGES = (("skinwalker", ".", "emulator", "Skinwalker handheld"),
          ("skinwalker-node", "bench/wifi", "node", "Skinwalker node"))


def table(raw):
    """The partition table's entries: (type, subtype, offset, size)."""
    found = []
    for at in range(0, len(raw) - 31, 32):
        if raw[at:at + 2] != b"\xAA\x50":
            break
        found.append(struct.unpack_from("<BBII", raw, at + 2))
    return found


def plan(bootloader, partitions, firmware):
    """What goes where: [(file, offset, bytes)]. Exits if the table cannot take it."""
    entries = table(partitions)
    choice = [e for e in entries if e[0] == 1 and e[1] == 0]
    apps = sorted((e for e in entries if e[0] == 0), key=lambda e: e[2])
    if not choice or not apps:
        sys.exit("the partition table has no start-up choice (otadata) or no app slot")
    if len(firmware) > apps[0][3]:
        sys.exit("the program is larger than its slot")
    firmware += b"\xFF" * (-len(firmware) % 4)
    return [("bootloader.bin", BOOTLOADER_AT, bootloader), ("partitions.bin", TABLE_AT, partitions),
            ("otadata.bin", choice[0][2], b"\xFF" * choice[0][3]), ("firmware.bin", apps[0][2], firmware)]


IMAGE_MARK = re.compile(rb"(LOOKOUT|SKINWALKER)-IMAGE kind=([a-z-]{1,20}) build=([0-9A-Za-z.+-]{1,40})\x00")


def image_mark(firmware, board, commit):
    """The program's own word for what it is: Skinwalker's, for this board, from this commit. Exits otherwise."""
    found = set(IMAGE_MARK.findall(firmware))
    if len(found) != 1:
        sys.exit("refused: the %s program carries no single SKINWALKER-IMAGE mark; build it again" % board)
    product, said, build = (x.decode() for x in found.pop())
    if product != "SKINWALKER":
        sys.exit("refused: that is a %s program, not Skinwalker's" % product.capitalize())
    if said != board:
        sys.exit("refused: the program is marked for %s, not %s" % (said, board))
    if build != commit[:7].upper():
        sys.exit("refused: the %s program is build %s, not %s, the commit checked out now; build it again"
                 % (board, build, commit[:7].upper()))
    return build


def lay_out(out, board, program, pieces, home, commit="", now=None):
    folder = os.path.join(out, "packs", board)
    os.makedirs(folder, exist_ok=True)
    listed = []
    for name, offset, data in pieces:
        if home and home in data:
            sys.exit("%s: %s names this computer's home folder; it was not built by this tool" % (board, name))
        with open(os.path.join(folder, name), "wb") as piece:
            piece.write(data)
        listed.append({"file": name, "offset": offset, "bytes": len(data),
                       "sha256": hashlib.sha256(data).hexdigest(), "md5": hashlib.md5(data).hexdigest()})
    with open(os.path.join(folder, "plan.json"), "w") as said:
        # commit and assembledAt: the page asks again before writing whether the folder still holds this image.
        json.dump({"chip": "esp32c5", "board": board, "program": program, "commit": commit,
                   "assembledAt": int(time.time() if now is None else now), "parts": listed}, said, indent=2)
        said.write("\n")
    return sum(p["bytes"] for p in listed)


def main(argv):
    if any(a not in ("--no-build",) for a in argv):
        sys.exit(__doc__)
    home = os.path.expanduser("~")
    out = os.path.join(ROOT, "web", "site")
    commit = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--untracked-files=no"], text=True).strip():
        sys.exit("refused: tracked files have changes not committed; an image would not be its commit's")
    version = commit[:7]
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for name in PAGE:
        shutil.copyfile(os.path.join(ROOT, "web", name), os.path.join(out, name))
    shutil.copytree(os.path.join(ROOT, "web", "vendor"), os.path.join(out, "vendor"))
    # The images hold the LGPL Arduino core and other people's code: the credits and every licence's text
    # go with each copy of the page, as the page itself says.
    shutil.copyfile(os.path.join(ROOT, "CREDITS.md"), os.path.join(out, "CREDITS.md"))
    shutil.copyfile(os.path.join(ROOT, "LICENSE"), os.path.join(out, "LICENSE"))
    shutil.copyfile(os.path.join(ROOT, "DISCLAIMER.md"), os.path.join(out, "DISCLAIMER.md"))
    shutil.copytree(os.path.join(ROOT, "licenses"), os.path.join(out, "licenses"))
    for board, project, env, what in IMAGES:
        where = os.path.join(ROOT, project)
        built = os.path.join(where, ".pio", "web")
        if "--no-build" not in argv:
            subprocess.run(["pio", "run", "-s", "-d", where, "-e", env], check=True,
                           env=dict(os.environ, PLATFORMIO_BUILD_DIR=built,
                                    PLATFORMIO_BUILD_FLAGS="-ffile-prefix-map=%s=/b" % home))
        parts = []
        for piece in ("bootloader.bin", "partitions.bin", "firmware.bin"):
            path = os.path.join(built, env, piece)
            if not os.path.exists(path):
                sys.exit("%s is missing; run without --no-build" % os.path.relpath(path, ROOT))
            with open(path, "rb") as f:
                parts.append(f.read())
        # With or without a build just now, what is laid out is what the program itself says it is: an image
        # left from an earlier commit was once named after the checkout.
        image_mark(parts[2], board, commit)
        total = lay_out(out, board, "%s %s" % (what, version), plan(*parts), home.encode(), commit)
        print("%s: %s %s, %d bytes in 4 pieces" % (board, what, version, total))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import crew_scan                                 # No crew name or code as text in anything published.
    except ImportError:
        crew_scan = None                                 # The scan is not in the public copy.
    for name, data in (crew_scan.blobs(os.path.join(ROOT, "web", "site")) if crew_scan else ()):
        if crew_scan.found(data, name):
            sys.exit("refused: a crew name or code in %s: %s" % (name, ", ".join(crew_scan.found(data, name))))
    print("serve it: cd web/site && python3 -m http.server 8765 --bind 127.0.0.1")


if __name__ == "__main__":
    main(sys.argv[1:])
