from pathlib import Path
import subprocess, tempfile, sys
root = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, str(root / "pin_check.py")], check=True)
with tempfile.TemporaryDirectory() as tmp:
    exe = str(Path(tmp) / "schedule-test")
    subprocess.run(["c++", "-std=c++17", str(root / "tests/schedule_test.cpp"), "-o", exe], check=True)
    subprocess.run([exe], check=True)
    store_exe = str(Path(tmp) / "settings-store-test")
    subprocess.run(["c++", "-std=c++17", "-I" + str(root / "kit/include"), "-I" + str(root / "src"),
                    str(root / "tests/settings_store_test.cpp"), "-o", store_exe], check=True)
    subprocess.run([store_exe], check=True)
    # The node link's tag uses mbedtls on the boards and a desk stand-in here (tests/shim).
    for test in ["node_seal_test", "node_group_test", "node_talk_test", "node_kept_test"]:
        node_exe = str(Path(tmp) / test)
        subprocess.run(["c++", "-std=c++17", "-I" + str(root / "tests/shim"), str(root / "tests" / (test + ".cpp")),
                        "-o", node_exe], check=True)
        subprocess.run([node_exe], check=True)
for name in ["tests/startup_test.py", "tests/node_actor_test.py", "tests/app_test.py", "tests/reset_test.py", "tests/stop_test.py", "tests/glossary_test.py", "tests/crew_test.py", "tests/radio_test.py", "tests/wifi_fixture_test.py", "tests/capture_test.py", "tests/ble_last_run_test.py", "tests/family_pad_test.py", "tests/web_site_test.py",
             # Receiver rules compile against the sibling Lookout checkout at lookout-rules.pin.
             "tests/check_receiver_rules.py",
             "bench/wifi/tests/comparison_test.py", "bench/wifi/tests/driver_test.py",
             "bench/wifi/tests/fixed_receiver_test.py", "bench/wifi/shielded/verify_evidence.py",
             "bench/rules/tests/bench_test.py", "bench/scenario/tests/scenario_test.py",
             "tests/web_checks_test.py", "tests/crew_scan_test.py"]:
    if "crew" in name and not (root / name).exists():
        continue                       # Not in the public copy: they hold the codes as they are typed.
    subprocess.run([sys.executable, str(root / name)], check=True)
# Every page drawn, upright and on its side, as the board paints them (thrown away: tools/release_screens.py keeps them).
with tempfile.TemporaryDirectory() as drawn:
    subprocess.run([sys.executable, str(root / "tests/draw_screens.py"), drawn], check=True, stdout=subprocess.DEVNULL)
print("skinwalker: all desk checks passed")
