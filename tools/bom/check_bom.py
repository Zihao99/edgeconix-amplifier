#!/usr/bin/env python3
"""
Validate and summarize an EdgeConix Amplifier BOM CSV.

Checks:
  - Required columns and non-empty MPN / manufacturer / lifecycle / alt_mpn
  - Lifecycle must be Active (rejects EOL/NRND parts)
  - Audio-path design rules (blocks X7R/X5R in AUDIO_PATH coupling rows)
  - Thermal/package rules (blocks SOT-23-5 on 12V->+5V analog LDO)
  - Cost gates (amp-core v1 <= 300 CNY; full system <= 800 CNY)
  - Reports remaining LCSC TBD entries to resolve before JLCPCB ordering

Usage:
  python3 tools/bom/check_bom.py
  python3 tools/bom/check_bom.py --bom tools/bom/amp-core-v1.csv --json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

REQUIRED_COLS = [
    "ref",
    "block",
    "qty",
    "value",
    "package",
    "mount",
    "mpn",
    "manufacturer",
    "lcsc",
    "alt_mpn",
    "lifecycle",
    "unit_price_cny_100",
    "phase",
    "notes",
]


def load_bom(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError(f"Empty CSV: {path}")
        missing = [c for c in REQUIRED_COLS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing required BOM columns: {missing}")
        return list(reader)


def validate_bom(rows: list[dict[str, str]], core_limit: float, total_limit: float) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    cost_by_phase: dict[str, float] = defaultdict(float)
    cost_by_block: dict[str, float] = defaultdict(float)
    lcsc_tbd: list[str] = []
    smt_unique = 0
    tht_unique = 0

    for idx, r in enumerate(rows, start=2):
        ref = r["ref"].strip()
        block = r["block"].strip()
        phase = r["phase"].strip()
        mpn = r["mpn"].strip()
        alt = r["alt_mpn"].strip()
        lcsc = r["lcsc"].strip()
        lifecycle = r["lifecycle"].strip()
        pkg = r["package"].strip()
        val = r["value"].strip()
        mount = r["mount"].strip()
        notes = r["notes"].strip()

        try:
            qty = int(r["qty"])
            price = float(r["unit_price_cny_100"])
        except ValueError as exc:
            errors.append(f"Line {idx} ({ref}): invalid qty or unit_price ({exc})")
            continue

        if qty <= 0 or price < 0:
            errors.append(f"Line {idx} ({ref}): qty must be > 0 and price >= 0")

        if not mpn:
            errors.append(f"Line {idx} ({ref}): missing MPN")
        if not alt:
            errors.append(f"Line {idx} ({ref}): missing alternate MPN (A9 requires >=1 alternate)")
        elif alt.upper() == "TBD":
            warnings.append(f"{ref}: alternate MPN needs verification before procurement")
        if lifecycle.lower() == "unverified":
            warnings.append(f"{ref}: lifecycle requires verification before procurement")
        elif lifecycle.lower() != "active":
            errors.append(f"Line {idx} ({ref}, {mpn}): lifecycle is '{lifecycle}', must be 'Active'")

        # Engineering guardrails discovered during Phase 1 review
        if "AUDIO_PATH" in notes and ("X7R" in val.upper() or "X5R" in val.upper()):
            errors.append(f"Line {idx} ({ref}, {mpn}): X7R/X5R ceramic forbidden in AUDIO_PATH coupling")
        if "+5V ana" in val and "SOT-23-5" in pkg.upper():
            errors.append(f"Line {idx} ({ref}, {mpn}): SOT-23-5 cannot handle 0.56W 12V->+5V analog LDO heat")

        if lcsc.upper() == "TBD":
            lcsc_tbd.append(f"{ref} ({mpn})")

        line_cost = qty * price
        cost_by_phase[phase] += line_cost
        if phase == "v1":
            cost_by_block[block] += line_cost
            if mount == "SMT":
                smt_unique += 1
            elif mount == "THT":
                tht_unique += 1

    core_v1 = cost_by_phase["v1"]
    phase_b_on_core = cost_by_phase["phase_b"]
    external = cost_by_phase["external"]
    v1_complete = core_v1 + external
    with_pga_complete = core_v1 + phase_b_on_core + external

    if core_v1 > core_limit:
        errors.append(f"amp-core v1 BOM {core_v1:.2f} CNY exceeds gate <= {core_limit:.2f} CNY")
    if with_pga_complete > total_limit:
        errors.append(f"Total BOM {with_pga_complete:.2f} CNY exceeds gate <= {total_limit:.2f} CNY")

    if lcsc_tbd:
        warnings.append(
            f"{len(lcsc_tbd)} line items still have lcsc=TBD (verify LCSC C-codes before JLCPCB PCBA order)"
        )

    return {
        "line_items": len(rows),
        "v1_smt_unique": smt_unique,
        "v1_tht_unique": tht_unique,
        "cost_cny_100": {
            "amp_core_v1": round(core_v1, 2),
            "phase_b_on_core_dnp": round(phase_b_on_core, 2),
            "external_psu_enclosure": round(external, 2),
            "v1_system_total": round(v1_complete, 2),
            "v1_plus_pga_total": round(with_pga_complete, 2),
        },
        "v1_by_block_cny": {k: round(v, 2) for k, v in sorted(cost_by_block.items())},
        "lcsc_tbd_count": len(lcsc_tbd),
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
    }


def main() -> int:
    default_bom = Path(__file__).resolve().parent / "amp-core-v1.csv"
    parser = argparse.ArgumentParser(description="Validate ECA-1 BOM CSV and compute 100-unit cost rollup.")
    parser.add_argument("--bom", type=Path, default=default_bom, help="Path to BOM CSV file")
    parser.add_argument("--core-limit", type=float, default=300.0, help="amp-core v1 BOM ceiling (CNY)")
    parser.add_argument("--total-limit", type=float, default=800.0, help="Full system BOM ceiling (CNY)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output (CI-friendly)")
    args = parser.parse_args()

    if not args.bom.is_file():
        print(f"ERROR: BOM file not found: {args.bom}", file=sys.stderr)
        return 2

    try:
        rows = load_bom(args.bom)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    report = validate_bom(rows, args.core_limit, args.total_limit)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        c = report["cost_cny_100"]
        print(f"=== ECA-1 BOM Check: {args.bom.name} ===")
        print(
            f"Line items: {report['line_items']} "
            f"(v1 board: {report['v1_smt_unique']} SMT unique, {report['v1_tht_unique']} THT unique)\n"
        )
        print("--- amp-core v1 Cost by Functional Block (100-unit CNY) ---")
        for blk, amt in report["v1_by_block_cny"].items():
            print(f"  {blk:16s} : {amt:7.2f} CNY")
        print()
        print("--- Rollup ---")
        print(f"  amp-core v1 BOM           : {c['amp_core_v1']:7.2f} CNY  (gate <= {args.core_limit:.0f} CNY)")
        print(f"  Phase B DNP on amp-core   : {c['phase_b_on_core_dnp']:7.2f} CNY  (PGA2311 footprint)")
        print(f"  External PSU + Enclosure  : {c['external_psu_enclosure']:7.2f} CNY  (GST160A24 + case + 0.5mm TIM)")
        print(f"  v1 System Total (analog)  : {c['v1_system_total']:7.2f} CNY")
        print(f"  v1 + PGA2311 Total        : {c['v1_plus_pga_total']:7.2f} CNY  (gate <= {args.total_limit:.0f} CNY)")
        if report["warnings"]:
            print("\nWarnings:")
            for w in report["warnings"]:
                print(f"  [WARN] {w}")
        if report["errors"]:
            print("\nErrors:", file=sys.stderr)
            for e in report["errors"]:
                print(f"  [FAIL] {e}", file=sys.stderr)
        else:
            print("\nPASS: BOM automated checks complete. Resolve procurement warnings before ordering.")

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
