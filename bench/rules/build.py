"""Build the rule-bench images into a new directory, from clean pinned checkouts.

  python3 bench/rules/build.py NEW_DIRECTORY [--skinwalker REV] [--pio PIO]

actor     Skinwalker's own handheld image (env emulator) at REV, default this checkout's HEAD.
          Unchanged firmware: the bench drives it with its START/STOP serial commands.
receiver  Lookout at lookout-rules.pin with lookout-ce063c2.patch (env lookout): Nodes on, so
          the scan stays on channel 1, and an LW/LB line per bench row after each pass.
receiver-sweep
          Lookout at the same pin with lookout-ce063c2-sweep.patch: the scan as shipped (every
          channel, Nodes as set), the same LW/LB lines and an LSCAN line per pass. For
          run_all.py --sweep.
witness   The XIAO witness (env witness) with cases.h as generated from RULES.csv.

Each product builds against the Skateboard its own skateboard.pin names, cloned beside it.
The normal checkouts are only read. Prints each image's path and SHA-256 at the end.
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
PIO = Path.home() / ".venvs/pio313/bin/pio"


def git(*args, cwd=None):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()


def checkout(source, destination, revision):
    subprocess.run(["git", "clone", "--quiet", "--no-checkout", str(source), str(destination)], check=True)
    subprocess.run(["git", "-C", destination, "checkout", "--quiet", "--detach", revision], check=True)
    if git("rev-parse", "HEAD", cwd=destination) != git("rev-parse", revision, cwd=source):
        raise RuntimeError(f"Unexpected revision for {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("destination", type=Path, help="new build directory")
    parser.add_argument("--skinwalker", default="HEAD", help="Skinwalker revision for the actor")
    parser.add_argument("--lookout", type=Path, default=ROOT.parent / "lookout")
    parser.add_argument("--skateboard", type=Path, default=ROOT.parent / "skateboard")
    parser.add_argument("--pio", default=str(PIO))
    args = parser.parse_args()
    subprocess.run([sys.executable, HERE / "gen_cases.py", "--check"], check=True)
    if git("status", "--porcelain", "--", "src", "bench/rules", cwd=ROOT) and args.skinwalker == "HEAD":
        print("note: uncommitted changes in src/ or bench/rules are not in the actor build", file=sys.stderr)
    work = args.destination.resolve()
    work.mkdir(parents=True, exist_ok=False)
    actor = work / "tx" / "skinwalker"
    receiver = work / "rx" / "lookout"
    sweeper = work / "rx-sweep" / "lookout"
    lookout_rev = (ROOT / "lookout-rules.pin").read_text().strip()
    skinwalker_rev = git("rev-parse", args.skinwalker, cwd=ROOT)
    for repo, dest, rev in ((ROOT, actor, skinwalker_rev), (args.lookout, receiver, lookout_rev),
                            (args.lookout, sweeper, lookout_rev)):
        dest.parent.mkdir()
        checkout(repo, dest, rev)
        checkout(args.skateboard, dest.parent / "skateboard", (dest / "skateboard.pin").read_text().strip())
    if not (actor / "kit").is_symlink() and not (actor / "kit").exists():   # A revision with the kit copied in needs no link.
        (actor / "kit").symlink_to("../skateboard")
    subprocess.run(["git", "-C", receiver, "apply", HERE / "lookout-ce063c2.patch"], check=True)
    subprocess.run(["git", "-C", sweeper, "apply", HERE / "lookout-ce063c2-sweep.patch"], check=True)
    witness = work / "witness"
    shutil.copytree(HERE / "witness", witness, ignore=shutil.ignore_patterns(".pio"))
    env = dict(os.environ)
    env.pop("PLATFORMIO_BUILD_FLAGS", None)
    images = []
    for project, name in ((actor, "emulator"), (receiver / "firmware/ws_c5_35", "lookout"),
                          (sweeper / "firmware/ws_c5_35", "lookout"), (witness, "witness")):
        subprocess.run([args.pio, "run", "-e", name], cwd=project, check=True, env=env)
        image = project / ".pio/build" / name / "firmware.bin"
        images.append((name, image))
    (work / "REVISIONS").write_text(f"skinwalker {skinwalker_rev}\nlookout {lookout_rev} + bench/rules/lookout-ce063c2.patch\n"
                                    f"lookout (sweep) {lookout_rev} + bench/rules/lookout-ce063c2-sweep.patch\n")
    # Each board's four pieces in one folder, as the fleet flasher writes them. All the
    # tables put the first app at 0x10000 and the otadata at 0xe000.
    blank = Path.home() / ".platformio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin"
    print()
    for (name, image), role in zip(images, ("actor", "receiver", "receiver-sweep", "witness")):
        folder = work / "images" / role
        folder.mkdir(parents=True)
        for piece in ("bootloader.bin", "partitions.bin", "firmware.bin"):
            shutil.copyfile(image.parent / piece, folder / piece)
        shutil.copyfile(blank, folder / "boot_app0.bin")
        digest = hashlib.sha256((folder / "firmware.bin").read_bytes()).hexdigest()[:16]
        print(f"{role:14} ({name}, app {digest}):\n  python3 c5flash.py --port PORT write 0x2000 {folder}/bootloader.bin "
              f"0x8000 {folder}/partitions.bin 0xe000 {folder}/boot_app0.bin 0x10000 {folder}/firmware.bin")


if __name__ == "__main__":
    main()
