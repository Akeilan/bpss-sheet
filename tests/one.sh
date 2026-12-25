#!/bin/bash
# One audit from this checkout:   tests/one.sh name [display]      e.g. tests/one.sh data_audit 98
HERE="$(cd "$(dirname "$0")" && pwd)"
DISPLAY=:${2:-${DISPLAY#:}} exec "$HERE/run_all.sh" "tests/$1.py"
