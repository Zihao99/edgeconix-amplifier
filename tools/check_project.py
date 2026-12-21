"""Check repository links, the native Rev A snapshot and release inventory."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "hardware/amp-core"
PROJECT = CORE / "source/EdgeConix-ECA1-AmpCore"
FAB = ROOT / "fab/ECA-1-RevA"


def docs():
    paths = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "LICENSING.md"]
    for folder in ("docs", "hardware", "sim", "fab", "mechanical", "tools", "firmware", ".github"):
        paths.extend((ROOT / folder).rglob("*.md"))
    for path in paths:
        body = path.read_text()
        if path in (ROOT / "README.md", ROOT / "docs/03-roadmap.md", CORE / "README.md"):
            if "Phase 2.5" not in body or "Rev A" not in body:
                yield f"{path}: missing current Rev A / Phase 2.5 milestone"
        for number, line in enumerate(body.splitlines(), 1):
            for url in re.findall(r"\]\(([^ )]+)", line):
                link = urlsplit(url)
                if not link.scheme and link.path and not (path.parent / unquote(link.path)).exists():
                    yield f"{path.relative_to(ROOT)}:{number}: broken link {url}"


def hardware():
    profile = json.loads((PROJECT / f"{PROJECT.name}.eprj3").read_text())["profile"]
    sheets = profile["sheets"]
    expected = {"01-power", "02-input", "03-amp", "04-protection", "05-connectors"}
    if len(sheets) != 5 or {v["title"] for v in sheets.values()} != expected:
        yield "Rev A requires the five named schematic pages"
    config = PROJECT / "sch/Schematic2/Schematic2.ecfg"
    if not config.is_file() or not config.stat().st_size:
        yield f"Missing schematic configuration {config}"
    for key, directory, suffix, kind in [
        ("sheets", "sch/Schematic2", "esch2", "SCH_PAGE"),
        ("pcbs", "pcb", "epcb2", "PCB"),
        ("panels", "panel", "epan2", "PANEL"),
    ]:
        if not profile[key]:
            yield f"Empty project index section {key}"
        for uuid, meta in profile[key].items():
            path = PROJECT / directory / f"{meta['title']}.{suffix}"
            live = set()
            active = False
            with path.open() as stream:
                for line in stream:
                    header, data = line.rstrip().split("||", 1)
                    meta_record = json.loads(header)
                    record = meta_record["type"]
                    if record == "DOCHEAD":
                        doc = json.loads(data.rstrip("|"))
                        active = doc["docType"] == kind and doc["uuid"] == uuid
                    if active:
                        # Empty payloads in the EasyEDA log remove a primitive.
                        key_id = (record, meta_record.get("id"))
                        if data == "|":
                            live.discard(key_id)
                        else:
                            live.add(key_id)
            counts = Counter(record for record, _ in live)
            if not counts or (kind != "PANEL" and not counts["COMPONENT"]):
                yield f"{path}: missing matching document or components"
            if kind == "PCB":
                print("PCB records", {k: counts[k] for k in ("COMPONENT", "LINE", "VIA", "POUR")})
                if not all(counts[k] for k in ("LINE", "VIA", "POUR")):
                    yield f"{path}: incomplete routing records"


def release(generate=False):
    manifest = json.loads((FAB / "manifest.json").read_text())
    files = [p for p in PROJECT.rglob("*") if p.is_file() and not p.name.startswith(".")]
    files += [ROOT / name for name in manifest["required"]]
    if manifest["revision"] != "RevA" or not manifest["required"]:
        yield "Invalid Rev A manifest"
    files.append(FAB / "manifest.json")
    sums = FAB / "SHA256SUMS"
    lines = []
    missing = False
    for path in sorted(files):
        name = path.relative_to(ROOT)
        if not path.is_file() or not path.stat().st_size:
            missing = True
            yield f"Missing or empty {name}"
        else:
            lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n")
    if generate:
        if not missing:
            sums.write_text("".join(lines))
        return
    if not sums.is_file() or sums.read_text() != "".join(lines):
        yield "Missing or mismatched SHA256SUMS"
    from bom.check_bom import load_bom, validate_bom
    report = validate_bom(load_bom(ROOT / "tools/bom/amp-core-v1.csv"), 300, 800)
    yield from report["warnings"]
    for path in [CORE / "reports/design-review.md", ROOT / "docs/measurements/RevA/report.md"]:
        if "- [ ]" in path.read_text() or "状态：通过" not in path.read_text():
            yield f"Pending review {path.relative_to(ROOT)}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    checks = {"docs": docs, "hardware": hardware, "release": release, "sums": lambda: release(True)}
    parser.add_argument("check", choices=checks)
    args = parser.parse_args()
    errors = list(checks[args.check]())
    for error in errors:
        print(error)
    if errors:
        raise SystemExit(1)
    print(f"PASS: {args.check}")
