"""Compile against the recorded receiver and its own exact Skateboard headers."""
import csv
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root.parent / "lookout"
kit = root.parent / "skateboard"
revision = (root / "lookout-rules.pin").read_text().strip()
if not (receiver / ".git").exists() or not (kit / ".git").exists():
    # This check compiles against the receiver's source at a recorded commit. Without it beside this
    # repository there is nothing to compile against; every other desk check still runs.
    print("receiver rules: SKIPPED. This check is the maintainer's: it needs the receiver's and the kit's\n"
          "development checkouts beside this folder, at commits the public copies do not carry.")
    raise SystemExit(0)
kit_revision = subprocess.check_output(
    ["git", "-C", receiver, "show", f"{revision}:skateboard.pin"], text=True
).strip()
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    for repository, commit, subtree in ((receiver, revision, "src"),
                                        (receiver, revision, "firmware/ws_c5_35/src/watchlist_data.h"),
                                        (kit, kit_revision, "include")):
        if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
            raise ValueError("expected a full commit pin")
        archive = work / "headers.tar"
        subprocess.run(["git", "-C", repository, "archive", "-o", archive, commit, subtree], check=True)
        subprocess.run(["tar", "-xf", archive, "-C", work], check=True)
    binary = work / "check"
    for test in ("profile_rules_test.cpp", "fleet_network_test.cpp", "themes_match_test.cpp"):
        subprocess.run(["c++", "-std=c++17", "-I", work / "src", "-I", work / "include",
                        "-I", work / "firmware/ws_c5_35/src", "-I", root / "src", root / "tests" / test,
                        "-o", binary], check=True)
        subprocess.run([binary], check=True)
    inventory = []
    with (root / "RULES.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            if row["rule_group"] != "Vendor prefix":
                continue
            prefix, width = row["match_evidence"].split("/")
            if int(width) not in (24, 28, 36) or len(prefix) * 4 != int(width):
                raise ValueError("Invalid vendor prefix: " + prefix)
            inventory.append("\t".join((row["lookout_label"], prefix, row["rule_tier"])))
    subprocess.run(["c++", "-std=c++17", "-I", work / "src", "-I", work / "include",
                    "-I", work / "firmware/ws_c5_35/src", root / "tests/vendor_inventory_test.cpp",
                    "-o", binary], check=True)
    subprocess.run([binary], input="\n".join(inventory) + "\n", text=True, check=True)
    # The unattended rule bench's cases: each profile gets its rule's label and tier.
    import sys
    sys.path.insert(0, str(root / "bench/rules"))
    from gen_cases import TIERS
    with (root / "bench/rules/cases.csv").open(newline="") as source:
        lines = [f"{c['profile']}\t{c['lookout_label']}\t{TIERS[c['rule_tier']][0]}" for c in csv.DictReader(source)]
    subprocess.run(["c++", "-std=c++17", "-I", work / "src", "-I", work / "include",
                    "-I", work / "firmware/ws_c5_35/src", root / "tests/rule_cases_test.cpp",
                    "-o", binary], check=True)
    subprocess.run([binary], input="\n".join(lines) + "\n", text=True, check=True)
    # The twin's rule is newer than the rules pin: the pad is held against it as Lookout 0.9.0 has it.
    twin = "c16820653f6dfbc1584709a37d4142af2acd80f2"
    subprocess.run(["git", "-C", receiver, "archive", "-o", work / "twin.tar", twin, "src/twin_watch.h"], check=True)
    subprocess.run(["tar", "-xf", work / "twin.tar", "-C", work], check=True)
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-I", work / "src", "-I", work / "include", "-I", root / "src",
                    root / "tests/twin_rule_test.cpp", "-o", binary], check=True)
    subprocess.run([binary], check=True)
print("Receiver rule checks passed against", revision[:12], "with Skateboard", kit_revision[:12])
