#!/usr/bin/env bash
# Run every ngspice testbench under sim/.
# Each testbench is expected to exit non-zero on a failed assertion.
set -euo pipefail

cd "$(dirname "$0")/.."

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
find sim -type f -name '*.sp' | sort > "$tmp"

if [ ! -s "$tmp" ]; then
  echo "No simulation testbenches yet. Add .sp files under sim/."
  exit 0
fi

if ! command -v ngspice >/dev/null 2>&1; then
  echo "ngspice not found. Install it with: brew install ngspice" >&2
  exit 1
fi

failed=0
while IFS= read -r f; do
  echo "==> $f"
  if ! ngspice -b "$f"; then
    echo "FAILED: $f" >&2
    failed=1
  fi
done < "$tmp"

if [ "$failed" -ne 0 ]; then
  echo "One or more simulations failed." >&2
  exit 1
fi
echo "All simulations passed."
