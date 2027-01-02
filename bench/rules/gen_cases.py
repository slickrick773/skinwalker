"""Generate the over-the-air case table from RULES.csv and the handheld's own profiles.

Every rule row the Skinwalker handheld can send by itself becomes one case: the profile
whose signal Lookout's rule (by its own precedence) picks for that row. The rule's evidence
comes from RULES.csv; what is sent (address, name, advertisement) comes from src/profiles.h.
Writes cases.csv beside this file and witness/src/cases.h for the XIAO witness.

  python3 bench/rules/gen_cases.py           write both files
  python3 bench/rules/gen_cases.py --check   fail if either file is out of date
"""
import argparse
import csv
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIELDS = ["case", "kind", "rule_group", "match_evidence", "lookout_label", "rule_tier",
          "profile", "radio", "address", "name"]
KINDS = {"Vendor prefix": "vendor", "Wi-Fi name": "wifi", "BLE advertisement": "ble"}
# What Lookout's readout should say: the entry's tier (0 alert, 1 corroborate, 2 warn) and
# whether the row is an alert. "HIGH after 10 min" entries only mark the row at first.
TIERS = {"Alert": (0, 1), "Corroborate": (1, 0), "Warn": (2, 1),
         "Corroborate; HIGH after 10 min": (1, 0)}
RANK = {0: 3, 2: 2, 1: 1}


def number(text):
    text = text.strip()
    kind = re.fullmatch(r"recon::bleFindMy\(recon::FindMy::(\w+)\)", text)
    if kind:
        return 0x1280 | ("AppleDevice", "AirTag", "Accessory", "AirPods").index(kind[1])
    match = re.fullmatch(r"recon::bleDataBegins\((0x[0-9A-Fa-f]+)\)", text)
    return (int(match[1], 16) << 8 | 0xFF) if match else int(text, 0)


def read_profiles(source):
    """The profiles table: id, label, name, service, company, makerData, Wi-Fi address bytes."""
    arrays = {m[1]: bytes(int(b, 16) for b in m[2].split(","))
              for m in re.finditer(r"inline constexpr uint8_t (\w+)\[\] = \{([^}]*)\};", source)}
    block = source[source.index("nameCases[][6] = {"):]
    names = [bytes(int(b, 16) for b in m[1].split(","))
             for m in re.finditer(r"\{(0x[^}]*)\}", block[:block.index("};")])]
    block = source[source.index("vendorCases[] = {"):]
    vendors = [bytes(int(b, 16) for b in m[1].split(","))
               for m in re.finditer(r"\{\{([^}]*)\}, \"[^\"]*\", (?:true|false)\}", block[:block.index("\n};")])]
    block = source[source.index("Profile profiles[] = {"):]
    block = block[:block.index("\n};")]
    profiles = []
    for m in re.finditer(r'\{(\d+),\s*"([^"]*)",\s*"([^"]*)"((?:,\s*[^,}]+)*)\}', block):
        extra = [x.strip() for x in m[4].split(",")[1:]]
        extra += ["0"] * (4 - len(extra))
        service, company, maker = (int(x, 0) for x in extra[:3])
        wifi = extra[3]
        if wifi in ("0", "nullptr"):
            address = None
        elif re.fullmatch(r"vendorCases\[(\d+)\]\.address", wifi):
            address = vendors[int(re.findall(r"\d+", wifi)[0])]
        elif re.fullmatch(r"nameCases\[(\d+)\]", wifi):
            address = names[int(re.findall(r"\d+", wifi)[0])]
        else:
            address = arrays[wifi]
        profiles.append(dict(id=int(m[1]), label=m[2], name=m[3], service=service,
                             company=company, maker=maker, address=address))
    if [p["id"] for p in profiles] != list(range(1, len(profiles) + 1)):
        raise ValueError("profile ids are not 1..n in order")
    return profiles


def ble_address(profile_id):
    """The handheld's static random address for a BLE profile, most significant byte first."""
    n = profile_id + 1
    return bytes([0xC2, 0, 0, 0, 0x20 | (n >> 8), n & 0xFF])


def ble_conditions(evidence):
    """RULES.csv BLE evidence as Lookout's entry fields: company, name start, service, maker bytes."""
    cond = dict(company=None, name=None, service=None, maker=None, dated=False, eight=False)
    for part in evidence.split(" + "):
        if part == "name is a dated serial":
            cond["dated"] = True
            continue
        if part == "then eight letters or digits and no more":
            cond["eight"] = True
            continue
        for key, word in (("name", "name starts "), ("company", "company "), ("service", "service "),
                          ("maker", "maker bytes ")):
            if part.startswith(word):
                value = part[len(word):]
                cond[key] = value if key == "name" else number(value)
                break
        else:
            raise ValueError("Unreadable BLE evidence: " + evidence)
    return cond


def dated_serial(name):
    """Skateboard's bleDatedSerial: ten digits, the first five a year's last digit, a month and a day."""
    return bool(re.fullmatch(r"[2-9](0[1-9]|1[0-2])(0[1-9]|[12][0-9]|3[01])[0-9]{5}", name))


def ble_matches(cond, profile):
    """Lookout's matchBle for one entry, on what the handheld's advertisement carries."""
    company = profile["company"] or None
    maker = profile["maker"] or None
    return ((cond["company"] is None or cond["company"] == company)
            and (cond["name"] is None or profile["name"].startswith(cond["name"]))
            and (not cond["dated"] or dated_serial(profile["name"]))
            and (not cond["eight"] or bool(re.fullmatch(r"[0-9A-Za-z]{8}", profile["name"][len(cond["name"] or ""):])))
            and (cond["service"] is None or cond["service"] == (profile["service"] or None))
            and (cond["maker"] is None or cond["maker"] == maker))


def begins(address, prefix, bits):
    return int.from_bytes(address, "big") >> (48 - bits) == int(prefix, 16)


def build(rules, profiles):
    keys = [(r["rule_group"], r["match_evidence"]) for r in rules]
    if len(set(keys)) != len(keys):
        raise ValueError("RULES.csv rule keys are not unique")
    vendor = [r for r in rules if r["rule_group"] == "Vendor prefix"]
    ble = [r for r in rules if r["rule_group"] == "BLE advertisement"]
    chosen = {}
    for p in profiles:
        a = p["address"]
        if a is None:
            # Lookout's precedence: a stronger tier replaces a match; equal tiers keep the first.
            best = None
            for r in ble:
                if ble_matches(ble_conditions(r["match_evidence"]), p):
                    if best is None or RANK[TIERS[r["rule_tier"]][0]] > RANK[TIERS[best["rule_tier"]][0]]:
                        best = r
            if best:
                chosen.setdefault(id(best), p)
        elif a[0] & 0x02:
            for r in rules:
                if r["rule_group"] == "Wi-Fi name":
                    # Lookout's precedence again: the stronger tier, and the first of equals.
                    shaped = re.fullmatch(r"SSID is (.*) and four digits", r["match_evidence"])
                    start = shaped[1] if shaped else r["match_evidence"].removeprefix("SSID / requested SSID starts ")
                    if p["name"].lower().startswith(start.lower()) and (
                            not shaped or re.fullmatch(r"[0-9]{4}", p["name"][len(start):])):
                        chosen.setdefault(id(r), p)
        else:
            fits = [r for r in vendor if begins(a, *r["match_evidence"].split("/")[:1],
                                                 int(r["match_evidence"].split("/")[1]))]
            if fits:
                chosen.setdefault(id(max(fits, key=lambda r: int(r["match_evidence"].split("/")[1]))), p)
    cases = []
    for r in rules:
        if r["rule_group"] not in KINDS or id(r) not in chosen:
            continue
        p = chosen[id(r)]
        radio = "ble" if p["address"] is None else "wifi"
        address = ble_address(p["id"]) if radio == "ble" else p["address"]
        cases.append({"case": len(cases), "kind": KINDS[r["rule_group"]], "rule_group": r["rule_group"],
                      "match_evidence": r["match_evidence"], "lookout_label": r["lookout_label"],
                      "rule_tier": r["rule_tier"], "profile": p["id"], "radio": radio,
                      "address": address.hex().upper(), "name": p["name"]})
    taken = [c["profile"] for c in cases]
    if len(set(taken)) != len(taken):
        raise ValueError("two rules share one profile")
    return cases


def c_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def header(cases):
    out = ["// Generated by bench/rules/gen_cases.py from RULES.csv and src/profiles.h. Do not edit.",
           "#pragma once", "#include <stdint.h>",
           "// Identity: the address (BSSID as sent; BLE most significant byte first) and, for",
           "// Wi-Fi, the network name. Rule: what RULES.csv says Lookout matches.",
           "struct WifiCase {uint16_t number; uint8_t bssid[6]; const char* ssid;"
           " uint8_t prefix[5]; uint8_t bits; const char* nameStarts;};",
           "struct BleCase {uint16_t number; uint8_t address[6]; int32_t company;"
           " const char* nameStarts; uint16_t service; int32_t maker;};",
           "static constexpr WifiCase wifiCases[]={"]
    def bytes_(b):
        return "{" + ",".join(f"0x{x:02X}" for x in b) + "}"
    for c in cases:
        if c["radio"] != "wifi":
            continue
        if c["kind"] == "vendor":
            prefix, bits = c["match_evidence"].split("/")
            raw = bytes.fromhex(prefix + "0" * (10 - len(prefix)))
            out.append(f'{{{c["case"]},{bytes_(bytes.fromhex(c["address"]))},{c_string(c["name"])},'
                       f'{bytes_(raw)},{bits},nullptr}},')
        else:
            shaped = re.fullmatch(r"SSID is (.*) and four digits", c["match_evidence"])
            start = shaped[1] if shaped else c["match_evidence"].removeprefix("SSID / requested SSID starts ")
            out.append(f'{{{c["case"]},{bytes_(bytes.fromhex(c["address"]))},{c_string(c["name"])},'
                       f'{{0,0,0,0,0}},0,{c_string(start)}}},')
    out.append("};")
    out.append("static constexpr BleCase bleCases[]={")
    for c in cases:
        if c["radio"] != "ble":
            continue
        cond = ble_conditions(c["match_evidence"])
        if cond["dated"]:
            cond["name"] = c["name"]        # The witness is told the whole name.
        out.append(f'{{{c["case"]},{bytes_(bytes.fromhex(c["address"]))},'
                   f'{-1 if cond["company"] is None else cond["company"]},'
                   f'{"nullptr" if cond["name"] is None else c_string(cond["name"])},'
                   f'{cond["service"] or 0},{-1 if cond["maker"] is None else cond["maker"]}}},')
    out.append("};")
    out.append(f"static constexpr unsigned caseCount={len(cases)};")
    return "\n".join(out) + "\n"


def render(rules_path=ROOT / "RULES.csv", profiles_path=ROOT / "src/profiles.h"):
    with open(rules_path, newline="") as source:
        rules = list(csv.DictReader(source))
    cases = build(rules, read_profiles(Path(profiles_path).read_text()))
    table = io.StringIO()
    writer = csv.DictWriter(table, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(cases)
    return cases, table.getvalue(), header(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cases, table, text = render()
    targets = ((HERE / "cases.csv", table), (HERE / "witness/src/cases.h", text))
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, want in targets if not p.exists() or p.read_text() != want]
        if stale:
            sys.exit("out of date, run bench/rules/gen_cases.py: " + ", ".join(stale))
    else:
        for path, want in targets:
            path.write_text(want)
    counts = {k: sum(c["kind"] == k for c in cases) for k in ("vendor", "ble", "wifi")}
    print(f"{len(cases)} cases:", ", ".join(f"{n} {k}" for k, n in counts.items()))


if __name__ == "__main__":
    main()
