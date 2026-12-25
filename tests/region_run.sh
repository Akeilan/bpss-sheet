#!/bin/bash
# SR-12: tests/region_audit.py in a decimal-comma region (nl_NL) and in the US one, each from a
# copy of the app with the engine next to it and a throwaway HOME.
#   tests/region_run.sh [engine .so]      (default engine/out/bpss_sheet_core.so; DISPLAY must be set)
R="$(cd "$(dirname "$0")/.." && pwd)"
SO="${1:-$R/engine/out/bpss_sheet_core.so}"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
cp -r "$R/app" "$R/tests" "$T/"
cp "$SO" "$T/app/bpss_sheet_core.so"
FAIL=0
for loc in nl_NL.UTF-8:, en_US.UTF-8:.; do
  region=${loc%%:*}; dec=${loc##*:}
  H="$T/home-$region"; mkdir -p "$H"
  out=$(cd "$T" && HOME="$H" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" \
        LANG="$region" LC_ALL="$region" BPSS_SHEET_REGION="$region" REGION_AUDIT_DECIMAL="$dec" \
        BPSS_TEST_SCRIPT=tests/region_audit.py PYTHONPATH=app timeout 600 python3 -m bpss_sheet 2>&1)
  rc=$?
  echo "== $region rc=$rc pass=$(echo "$out" | grep -c '^PASS') fail=$(echo "$out" | grep -c '^FAIL')"
  echo "$out" | grep -E '^FAIL|^Traceback|Error' | head -20
  [ $rc = 0 ] || FAIL=1
done
exit $FAIL
