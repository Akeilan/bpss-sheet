#!/bin/sh
# X2-01: ui_theme.py under a dark desktop (app dark, and app set to light) and a loud coloured one.
# theme_run.sh [--installed]   (from a copy made by engine/sync_app.sh, or against the installed package)
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/noprint.sh"     # nothing can print (fake lp/lpr/lpstat, no CUPS, GTK Print to File only)
PP="$HERE/../app"
[ "$1" = "--installed" ] && PP=/usr/lib/bpss-sheet
LOG=$(mktemp)
rc=0
for combo in dark: dark:light colour:; do
  t=${combo%%:*}; f=${combo#*:}
  echo "-- theme $t ${f:+(app $f)}"
  TH=$(python3 -c "import sys; sys.path.insert(0, '$HERE'); import themecheck; print(themecheck.theme_env('$t')['GTK_THEME'])")
  H=$(mktemp -d)    # a throwaway HOME: the run never touches the real settings
  noprint_gtk "$H/.config"
  HOME="$H" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" \
  GTK_THEME=$TH BPSS_THEME=$f BPSS_TEST_SCRIPT="$HERE/ui_theme.py" PYTHONPATH="$PP" timeout 900 python3 -m bpss_sheet >"$LOG" 2>&1 || rc=1
  rm -rf "$H"
  grep -E "^FAIL|^theme|dialogs checked|checks,|Traceback" "$LOG" | head -60
done
rm -f "$LOG"
rm -rf ${BPSS_NOPRINT_OWN:-}
exit $rc
