"""Build the archived fixture set in isolated pinned checkouts."""
import argparse
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SKINWALKER = "7722e484ac55725ed1953b243e8e4480f2c46fbd"
LOOKOUT = "2b07f1fb639dd7ed27f1c40171c7e810e2ef3b3a"


def checkout(source, destination, revision):
    subprocess.run(["git", "clone", "--quiet", "--no-checkout", str(source), str(destination)], check=True)
    subprocess.run(["git", "-C", destination, "checkout", "--quiet", "--detach", revision], check=True)
    actual = subprocess.check_output(["git", "-C", destination, "rev-parse", "HEAD"], text=True).strip()
    if actual != revision:
        raise RuntimeError(f"Unexpected revision for {destination.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new build directory")
    parser.add_argument("--lookout", type=Path, default=ROOT.parent / "lookout")
    parser.add_argument("--skateboard", type=Path, default=ROOT.parent / "skateboard")
    parser.add_argument("--sweep", action="store_true", help="build the multichannel comparison receiver")
    args = parser.parse_args()
    work = args.destination.resolve()
    work.mkdir(parents=True, exist_ok=False)
    actor = work / "tx" / "skinwalker"
    receiver = work / "rx" / "lookout"
    for repo, dest, rev in ((ROOT, actor, SKINWALKER), (args.lookout, receiver, LOOKOUT)):
        dest.parent.mkdir()
        checkout(repo, dest, rev)
        checkout(args.skateboard, dest.parent / "skateboard", (dest / "skateboard.pin").read_text().strip())
    if not (actor / "kit").is_symlink() and not (actor / "kit").exists():   # A revision with the kit copied in needs no link.
        (actor / "kit").symlink_to("../skateboard")
    for source in (HERE / "actor").glob("*"):
        shutil.copyfile(source, actor / "src" / source.name)
    witness = work / "witness"
    shutil.copytree(HERE / "witness", witness)
    receiver_project = receiver / "firmware/ws_c5_35"
    subprocess.run(["git", "-C", receiver, "apply", HERE / "lookout.patch"], check=True)
    if args.sweep:
        subprocess.run(["git", "-C", receiver, "apply", HERE / "sweep-receiver.patch"], check=True)
        subprocess.run(["git", "-C", receiver.parent / "skateboard", "apply", HERE / "sweep-counts.patch"], check=True)
    for project, env in ((actor, "emulator"), (witness, "bench"), (receiver_project, "lookout")):
        shutil.copyfile(HERE / "batch_cases.h", project / "src/batch_cases.h")
        subprocess.run(["pio", "run", "-e", env], cwd=project, check=True)


if __name__ == "__main__":
    main()
