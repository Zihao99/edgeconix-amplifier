"""Static packaging checks in mm for ECA-1 Rev A. No native DRC claims."""
import json
from collections import defaultdict

from check_project import PROJECT

MIL = 0.0254


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def main():
    parts = defaultdict(dict)
    devices = {}
    pads = defaultdict(list)
    holes = {}
    pours = {}
    outline = None
    with (PROJECT / "pcb/PCB2.epcb2").open() as stream:
        for line in stream:
            header, data = line.rstrip().split("||", 1)
            if data == "|":
                continue
            h = json.loads(header)
            kind = h["type"]
            if kind not in {"DOCHEAD", "COMPONENT", "ATTR", "POLY", "PAD", "META", "POUR"}:
                continue
            a = json.loads(data.rstrip("|"))
            if kind == "DOCHEAD":
                doc = a
            elif doc["docType"] == "DEVICE" and kind == "META":
                devices[doc["uuid"]] = a["attributes"]
            elif doc["docType"] == "FOOTPRINT" and kind == "PAD":
                pads[doc["uuid"]].append(a)
            elif doc["docType"] == "PCB":
                if kind == "COMPONENT":
                    parts[h["id"]].update(a)
                elif kind == "ATTR":
                    parts[a["parentId"]][a["key"]] = a["value"]
                elif kind == "PAD" and a["num"].startswith("MH"):
                    holes[a["num"]] = (a["centerX"], a["centerY"], a["hole"]["width"])
                elif kind == "POLY" and a["layerId"] == 11:
                    outline = a["path"]
                elif kind == "POUR":
                    pours[a["name"]] = (a["layerId"], a["netName"])

    check(outline == [0, 0, "L", 0, 3740, 3937, 3740, 3937, 0, 0, 0], "Review board outline")
    check(set(holes.values()) == {(x, y, 126) for x in (177, 3760) for y in (177, 3563)},
          "Review M3 mounting pattern")
    # 200 x 150 x 60 shell, front 3, rear 2, base 2, lid 3, side walls 2.
    x_gap = (196 - 3937 * MIL) / 2
    y_gap = 145 - 3740 * MIL
    z_gap = 55 - 6 - 1.6 - 38  # reserve 38 for bulk caps including tolerance
    check(min(x_gap, y_gap, z_gap) > 0, "Insufficient envelope")
    print(f"Envelope mm: side {x_gap:.2f} each, depth spare {y_gap:.2f}, overhead {z_gap:.2f}")
    refs = {p["Designator"]: p for p in parts.values() if "Designator" in p}
    for ref in range(30, 34):
        check(devices[refs[f"C{ref}"]["Device"]]["Manufacturer Part"] == "EEUFR1V222L",
              "Recheck bulk capacitor height")
    for ref in range(50, 56):
        part = refs[f"C{ref}"]
        device = devices[part["Device"]]
        check(device["Manufacturer Part"] == "MKS2B043301H00JO00" and device["Value"] == "3.3uF",
              f"Review C{ref} device")
        footprint = pads[part["Footprint"]]
        check(len(footprint) == 2 and {p["centerX"] for p in footprint} == {-100, 100}
              and all(p["centerY"] == 0 and p["hole"]["width"] >= 39.36 for p in footprint),
              f"Review C{ref} pad pitch/drill")
    expected = {"IN1_AGND": (15, "AGND"), "IN1_PGND": (15, "PGND"),
                "IN2_PVDD": (16, "PVDD"), "IN2_12V": (16, "+12V"),
                "IN2_5VA": (16, "+5V_ANA"), "BOT_AGND": (2, "AGND"), "BOT_PGND": (2, "PGND")}
    check(pours == expected, "Review copper region assignments")
    print("PASS: outline, mounting pattern, C50-C55 pads, seven pour definitions (static only)")


if __name__ == "__main__":
    main()
