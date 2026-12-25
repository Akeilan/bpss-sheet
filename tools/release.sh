#!/bin/bash
# Spreadsheet release checks, run on the release PC itself (Ubuntu 24.04; releases are 24.04
# only). Everything is relative to this repository; no chroots, no root.
#
#   tools/release.sh                  the engine's Rust tests and a fresh engine build, every audit
#                                     and the command walk from source, the decimal-comma region
#                                     run, the launcher check, the desktop-theme run, then the .deb
#                                     (into ../build beside the suite's other debs; OUT=... overrides)
#   INSTALLED_ONLY=1 tools/release.sh the audits against the installed package (install the
#                                     candidate first; tools/release_installed.sh)
#   XD=<display>                      the Xvfb display to use (default 98; started if not running)
#
# Not run here, because it needs root or a throwaway 22.04/24.04 system that no longer exists:
#   - installing the .deb over the last folio-sheet and cleanly (tools/release_installed.sh with
#     MACHINES=... set to such systems);
#   - X4-05, the suite's compare-release.sh against the app this replaces: it still installs into a
#     chroot (/srv/jammy). It runs only when that exists or X405=1 is set (with OLD_SRC, PREV).
#   - the Wayland pass (the suite's tests/wl.sh, on the installed package).
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
# Nothing in a release run can print: fake lp/lpr/lpstat first in PATH, CUPS pointed at a socket
# that does not exist, no PRINTER/LPDEST; every runner below inherits it.
. "$R/tests/noprint.sh"
trap 'rm -rf ${BPSS_NOPRINT_OWN:-}' EXIT
XD=${XD:-98}
OUT="${OUT:-$(dirname "$R")/build}"
V=$(sed -n 's/^Version: //p' "$R/packaging/DEBIAN/control")
mkdir -p "$OUT"
DISPLAY=:$XD xdpyinfo >/dev/null 2>&1 || { rm -f /tmp/.X$XD-lock /tmp/.X11-unix/X$XD
  setsid -f Xvfb :$XD -screen 0 1600x1000x24 -nolisten tcp </dev/null >/dev/null 2>&1; sleep 1; }
export DISPLAY=:$XD
if [ -n "${INSTALLED_ONLY:-}" ]; then
  exec bash "$R/tools/release_installed.sh" "$V" "$XD"
fi
echo "== engine (Rust): built fresh, so the package cannot ship an older one"
bash "$R/engine/build.sh" 2>&1 | grep -E "test result|^error|engine:" | tail -3
FS="$(mktemp -d)"
trap 'rm -rf "$FS" ${BPSS_NOPRINT_OWN:-}' EXIT
bash "$R/engine/sync_app.sh" "$FS" >/dev/null || exit 1
echo "== audits and the walk (source)"
FS="$FS" bash "$R/tests/run_all.sh" 2>&1 | grep -vE 'dbind|^$'
echo "== decimal-comma region (nl_NL) and en_US"
bash "$R/tests/region_run.sh" 2>&1 | grep -vE 'dbind|^$'
echo "== launcher"
sh "$R/tests/launcher_test.sh"
echo "== desktop themes (source)"
bash "$FS/tests/theme_run.sh" 2>&1 | grep -E '^-- |FAIL|checks,|Traceback'
echo "== deb"
sh "$R/build-deb.sh" "$OUT" && ls -la "$OUT/bpss-sheet_${V}_amd64.deb"
echo "== X4-05: against the app it replaces"
if [ -d /srv/jammy ] || [ -n "${X405:-}" ]; then
  SUITE="${SUITE:-$(dirname "$R")/suite}"
  OLD_SRC=${OLD_SRC:?OLD_SRC: the source tree of the app it replaces} bash "$SUITE/tools/compare-release.sh" bpss-sheet "$R" \
    "$OUT/bpss-sheet_${V}_amd64.deb" ${PREV:-} || echo "X4-05 FAILED: this candidate shows less than the app it replaces"
else
  echo "SKIP X4-05 needs the suite's /srv/jammy chroot (set X405=1 to try anyway)"
fi
echo "== installed package"
echo "SKIP install the candidate, then: INSTALLED_ONLY=1 tools/release.sh"
exit 0
