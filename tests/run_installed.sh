#!/bin/sh
# Run a script inside the installed Spreadsheet, the way every other app in the suite does:
#   run_installed.sh /path/to/script.py
# The suite's release gate (X4-05) uses this to have the app write down its own surface.
HERE="$(cd "$(dirname "$0")" && pwd)"
S="${1:?a script to run}"
export BPSS_TEST_SCRIPT="$S"
OWN_CONF=""; [ -z "${XDG_CONFIG_HOME:-}" ] && OWN_CONF=1
export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$(mktemp -d)}" HOME="${SHEET_TEST_HOME:-$(mktemp -d)}"
export BPSS_TESTS="$HERE"
. "$HERE/noprint.sh"     # nothing can print (fake lp/lpr/lpstat, no CUPS, GTK Print to File only)
[ -n "$OWN_CONF" ] && noprint_gtk "$XDG_CONFIG_HOME"     # only a folder made here, never a given one
timeout "${UI_TIMEOUT:-300}" bpss-sheet
rc=$?
rm -rf ${BPSS_NOPRINT_OWN:-}
exit $rc
