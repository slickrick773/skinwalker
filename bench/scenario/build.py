"""Build the scenario bench images into a new directory, from clean pinned checkouts.

  python3 bench/scenario/build.py NEW_DIRECTORY [--skinwalker REV] [--pio PIO]

actor     Skinwalker's own handheld image (env emulator) at REV, default this checkout's HEAD.
          It has the NODES,START / NODES,STOP / NODES,STATUS commands.
receiver  Lookout at f4bc4f8 with bench/scenario/lookout-f4bc4f8.patch (env lookout):
          an LS line per scenario row after each published Wi-Fi pass; then
          lookout-f4bc4f8-diag.patch: an LD line for channels 6 and 9 after each published pass
          (the scan calls pass through link wrappers to be counted). Nothing else changes.
node      The XIAO node image (bench/wifi, env node) at REV, for both nodes.
witness   The fixed-channel XIAO witness (bench/wifi/witness) at REV; optional on the bench.

The same steps as bench/rules/build.py. Prints each image's c5flash write line at the end.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "bench/rules"))
from build import PIO, checkout, git  # noqa: E402

PATCHES = ("lookout-f4bc4f8.patch", "lookout-f4bc4f8-diag.patch")   # In this order.


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("destination", type=Path, help="new build directory")
    parser.add_argument("--skinwalker", default="HEAD", help="Skinwalker revision for the actor, node and witness")
    parser.add_argument("--lookout", type=Path, default=ROOT.parent / "lookout")
    parser.add_argument("--skateboard", type=Path, default=ROOT.parent / "skateboard")
    parser.add_argument("--pio", default=str(PIO))
    args = parser.parse_args()
    if git("status", "--porcelain", "--", "src", "bench", "nodes", cwd=ROOT) and args.skinwalker == "HEAD":
        print("note: uncommitted changes in src/, nodes/ or bench/ are not in the build", file=sys.stderr)
    work = args.destination.resolve()
    work.mkdir(parents=True, exist_ok=False)
    actor = work / "tx" / "skinwalker"
    receiver = work / "rx" / "lookout"
    lookout_rev = "f4bc4f8b3d78efecb62a4f4e748aff9fdb210ef5"     # What its patches and its results belong to.
    skinwalker_rev = git("rev-parse", args.skinwalker, cwd=ROOT)
    for repo, dest, rev in ((ROOT, actor, skinwalker_rev), (args.lookout, receiver, lookout_rev)):
        dest.parent.mkdir()
        checkout(repo, dest, rev)
        checkout(args.skateboard, dest.parent / "skateboard", (dest / "skateboard.pin").read_text().strip())
    if not (actor / "kit").is_symlink() and not (actor / "kit").exists():   # A revision with the kit copied in needs no link.
        (actor / "kit").symlink_to("../skateboard")
    for patch in PATCHES:
        subprocess.run(["git", "-C", receiver, "apply", HERE / patch], check=True)
    env = dict(os.environ)
    env.pop("PLATFORMIO_BUILD_FLAGS", None)
    images = []
    for role, project, name in (("actor", actor, "emulator"), ("receiver", receiver / "firmware/ws_c5_35", "lookout"),
                                ("node", actor / "bench/wifi", "node"), ("witness", actor / "bench/wifi/witness", "bench")):
        subprocess.run([args.pio, "run", "-e", name], cwd=project, check=True, env=env)
        images.append((role, name, project / ".pio/build" / name / "firmware.bin"))
    (work / "REVISIONS").write_text(f"skinwalker {skinwalker_rev}\nlookout {lookout_rev} + "
                                   + " + ".join(f"bench/scenario/{p}" for p in PATCHES) + "\n")
    # Each board's four pieces in one folder, as the fleet flasher writes them. All four
    # tables put the first app at 0x10000 and the otadata at 0xe000.
    blank = Path.home() / ".platformio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin"
    print()
    for role, name, image in images:
        folder = work / "images" / role
        folder.mkdir(parents=True)
        for piece in ("bootloader.bin", "partitions.bin", "firmware.bin"):
            shutil.copyfile(image.parent / piece, folder / piece)
        shutil.copyfile(blank, folder / "boot_app0.bin")
        digest = hashlib.sha256((folder / "firmware.bin").read_bytes()).hexdigest()[:16]
        print(f"{role:8} ({name}, app {digest}):\n  python3 c5flash.py --port PORT write 0x2000 {folder}/bootloader.bin "
              f"0x8000 {folder}/partitions.bin 0xe000 {folder}/boot_app0.bin 0x10000 {folder}/firmware.bin")


if __name__ == "__main__":
    main()
