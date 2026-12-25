#!/bin/bash
# Every Sheets UI audit and the command walk. Prints one line per script.
#   tests/run_all.sh [--installed] [tests/x_audit.py ...]
# From source: a copy of this checkout with engine/out/bpss_sheet_core.so beside the app
# (engine/sync_app.sh; FS=<folder> to reuse one). --installed: against the installed package.
# Each script runs with a throwaway HOME and XDG folders, in the US region unless REGION is
# set (the audits are written for it; tests/region_run.sh covers a decimal-comma region).
# DISPLAY must be set (Xvfb). Nothing can print: tests/noprint.sh puts fake lp/lpr/lpstat first in
# PATH, points CUPS at a socket that does not exist and gives GTK only its Print to File backend.
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/noprint.sh"
CLEAN="${BPSS_NOPRINT_OWN:-}"
trap 'rm -rf $CLEAN' EXIT
PP=app
if [ "$1" = "--installed" ]; then
  PP=/usr/lib/bpss-sheet; shift
  cd "$HERE/.."
else
  if [ -z "${FS:-}" ]; then
    FS="$(mktemp -d)"; CLEAN="$CLEAN $FS"
    "$HERE/../engine/sync_app.sh" "$FS" >/dev/null || exit 1
  fi
  cd "$FS"
fi
REGION="${REGION:-en_US.UTF-8}"
FAIL=0
for t in ${@:-tests/*_audit.py tests/command_walk.py}; do
  H="$(mktemp -d)"
  noprint_gtk "$H/.config"
  out=$(HOME="$H" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" \
        LANG="$REGION" LC_ALL="$REGION" BPSS_SHEET_REGION="$REGION" \
        BPSS_TEST_SCRIPT=$t PYTHONPATH=$PP timeout 900 python3 -m bpss_sheet 2>&1)
  rc=$?
  rm -rf "$H"
  p=$(echo "$out" | grep -c '^PASS')
  f=$(echo "$out" | grep -c '^FAIL')
  extra=""
  if [ "$(basename $t)" = command_walk.py ]; then extra=" $(echo "$out" | grep -E '^ran |^not yet|^ERRORS' | tr '\n' ' ')"; fi
  echo "$(basename $t .py) rc=$rc pass=$p fail=$f$extra"
  if [ $rc != 0 ] || [ $f != 0 ]; then FAIL=1; echo "$out" | grep -E '^FAIL|^ERROR' | head -8
    echo "$out" | grep -vE 'dbind|dconf-WARNING' | grep -A12 '^Traceback' | head -14; fi
done
exit $FAIL
