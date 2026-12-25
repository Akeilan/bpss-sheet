#!/bin/bash
# Copy the app, tests and packaging with the freshly built engine into a test copy, for
# tests/run_all.sh:   engine/sync_app.sh [folder]      (default $FS, else /tmp/bpss-sheet-fs-$USER)
# The engine is engine/out/bpss_sheet_core.so (engine/build.sh); BPSS_SHEET_ENGINE overrides it.
R="$(cd "$(dirname "$0")/.." && pwd)"
FS="${1:-${FS:-/tmp/bpss-sheet-fs-$USER}}"
SO="${BPSS_SHEET_ENGINE:-$R/engine/out/bpss_sheet_core.so}"
[ -f "$SO" ] || { echo "no engine at $SO: run engine/build.sh" >&2; exit 1; }
rm -rf "$FS"; mkdir -p "$FS"
cp -r "$R/app" "$R/tests" "$R/packaging" "$FS/"
cp "$SO" "$FS/app/bpss_sheet_core.so"
echo "$FS"
