#!/usr/bin/env bash
# Run ERC or DRC on every KiCad project in hardware/.
# Usage: ./tools/kicad_check.sh {erc|drc}
set -euo pipefail

cd "$(dirname "$0")/.."

mode="${1:-}"
case "$mode" in
  erc|drc) ;;
  *) echo "Usage: $0 {erc|drc}" >&2; exit 2 ;;
esac

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "kicad-cli not found. Install KiCad 8/9 or add it to PATH." >&2
  exit 1
fi

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
find hardware -type f -name '*.kicad_pro' | sort > "$tmp"

if [ ! -s "$tmp" ]; then
  echo "No KiCad projects found under hardware/ yet."
  exit 0
fi

failed=0
while IFS= read -r proj; do
  dir="$(dirname "$proj")"
  base="$(basename "$proj" .kicad_pro)"
  sch="$dir/$base.kicad_sch"
  pcb="$dir/$base.kicad_pcb"
  echo "==> $base ($mode)"
  if [ "$mode" = "erc" ]; then
    if [ ! -f "$sch" ]; then echo "  skip: no schematic"; continue; fi
    kicad-cli sch erc --output "$dir/erc-report.txt" "$sch" || failed=1
  else
    if [ ! -f "$pcb" ]; then echo "  skip: no PCB"; continue; fi
    kicad-cli pcb drc --output "$dir/drc-report.txt" "$pcb" || failed=1
  fi
done < "$tmp"

if [ "$failed" -ne 0 ]; then
  echo "One or more checks reported violations." >&2
  exit 1
fi
