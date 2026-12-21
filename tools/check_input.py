"""Run the input test with coupling values from the archived EasyEDA sheet."""
import csv
import json
import re
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from check_project import PROJECT, ROOT


def main():
    parts = defaultdict(dict)
    sheet = PROJECT / "sch/Schematic2/02-input.esch2"
    for line in sheet.read_text().splitlines():
        if line.startswith('{"type":"ATTR"') and "||{" in line:
            attr = json.loads(line.split("||", 1)[1].rstrip("|"))
            parts[attr["parentId"]][attr["key"]] = attr.get("value")
    refs = {f"C{i}" for i in range(50, 56)}
    caps = [p for p in parts.values() if p.get("Designator") in refs]
    if len(caps) != 6 or {p["Designator"] for p in caps} != refs:
        raise SystemExit("Check C50-C55 designators")
    with (ROOT / "tools/bom/amp-core-v1.csv").open() as stream:
        row = next(r for r in csv.DictReader(stream) if r["ref"] == "C50-C55")
    value = row["value"].split()[0]
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?uF", value) or any(
        p["Value"] != value or p["Supplier Part"] != row["lcsc"]
        or p["Manufacturer Part"] != row["mpn"] or p["Manufacturer"] != row["manufacturer"]
        or p["Tolerance"] != "±5%" for p in caps
    ):
        raise SystemExit("C50-C55 value, tolerance or part mismatch between schematic and BOM")
    model = (ROOT / "sim/input/diff_driver.sp").read_text()
    failed = False
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "input.sp"
        for scale in (1, 0.95, 1.05):
            capacitance = f"{float(value[:-2]) * scale:g}u"
            netlist, count = re.subn(r"^(C_(?:in|cp|cn)\s+\S+\s+\S+\s+)\S+",
                                     lambda m: m[1] + capacitance, model, flags=re.M)
            if count != 3:
                raise SystemExit("Check coupling capacitors in diff_driver.sp")
            print(f"Rev A C50-C55 common corner {capacitance}F", flush=True)
            path.write_text(netlist)
            run = subprocess.run(["ngspice", "-b", str(path)])
            failed |= run.returncode != 0
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
