#!/usr/bin/env bash
# Run every ngspice (.sp) and Python (.py) simulation testbench under sim/.
# Each testbench is expected to exit non-zero on a failed assertion.
set -euo pipefail

cd "$(dirname "$0")/.."

tmp_sp="$(mktemp)"
tmp_py="$(mktemp)"
trap 'rm -f "$tmp_sp" "$tmp_py"' EXIT

find sim -type f -name '*.sp' | sort > "$tmp_sp"
find sim -type f -name '*.py' | sort > "$tmp_py"

if [ ! -s "$tmp_sp" ] && [ ! -s "$tmp_py" ]; then
  echo "No simulation testbenches yet. Add .sp or .py files under sim/."
  exit 0
fi

failed=0

if [ -s "$tmp_sp" ]; then
  if ! command -v ngspice >/dev/null 2>&1; then
    echo "ngspice not found. Install it with: brew install ngspice" >&2
    exit 1
  fi
  while IFS= read -r f; do
    echo "==> $f"
    if ! ngspice -b "$f"; then
      echo "FAILED: $f" >&2
      failed=1
    fi
  done < "$tmp_sp"
fi

if [ -s "$tmp_py" ]; then
  if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 not found." >&2
    exit 1
  fi
  while IFS= read -r f; do
    echo "==> $f"
    if ! python3 "$f"; then
      echo "FAILED: $f" >&2
      failed=1
    fi
  done < "$tmp_py"
fi

if [ "$failed" -ne 0 ]; then
  echo "One or more simulations failed." >&2
  exit 1
fi
echo "All simulations passed."
