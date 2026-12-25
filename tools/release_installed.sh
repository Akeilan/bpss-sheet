#!/bin/bash
# Installed-package tests for Spreadsheet:   tools/release_installed.sh VERSION [display]
# On this PC (24.04): checks the installed bpss-sheet is VERSION, then every audit and the
# desktop-theme run against it (tests/run_all.sh --installed, each with a throwaway HOME).
# Installing it is left to you (it needs root): sudo apt install ../build/bpss-sheet_VERSION_amd64.deb
#
# MACHINES="<root> ..." additionally runs the old upgrade checks inside each throwaway system
# root (installed over the last folio-sheet, OLD_DEB=..., then cleanly). That needs root and
# chroots, which the release PC doesn't keep; without MACHINES it is skipped.
R="$(cd "$(dirname "$0")/.." && pwd)"
V=${1:?VERSION}; D=${2:-98}
OUT="${OUT:-$(dirname "$R")/build}"
export DISPLAY=:$D
have="$(dpkg-query -W -f='${Version}' bpss-sheet 2>/dev/null)"
[ "$have" = "$V" ] && echo "installed: bpss-sheet $have" || echo "FAIL the installed bpss-sheet is '${have:-none}', not $V"
echo "command: $(bpss-sheet --version 2>&1)"
[ -f /usr/share/applications/org.bpss.Sheet.desktop ] && echo 'desktop file: ok' || echo 'desktop file: FAIL'
echo "== installed"
bash "$R/tests/run_all.sh" --installed 2>&1 | grep -v dbind
bash "$R/tests/theme_run.sh" --installed 2>&1 | grep -E '^-- |FAIL|checks,|Traceback'
if [ -z "${MACHINES:-}" ]; then
  echo "SKIP upgrade over folio-sheet in throwaway systems (needs root and MACHINES=...)"
  exit 0
fi
OLD=${OLD_DEB:?OLD_DEB: the last release under the old name}
for m in $MACHINES; do
  cp "$OUT/bpss-sheet_${V}_amd64.deb" "$m/tmp/"
  cp "$OLD" "$m/tmp/old-sheet.deb"
  echo "== over the old package, in $m"
  chroot "$m" bash -c "export DEBIAN_FRONTEND=noninteractive
    dpkg -r bpss folio-studio >/dev/null 2>&1
    dpkg -r bpss-sheet folio-sheet folio-sheets >/dev/null 2>&1
    dpkg -i /tmp/old-sheet.deb >/dev/null 2>&1 || apt-get -y -f install >/dev/null 2>&1
    echo \"before: \$(dpkg-query -W -f='\${Package} \${Version}' folio-sheet 2>/dev/null)\"
    apt-get install -y --no-install-recommends /tmp/bpss-sheet_${V}_amd64.deb >/tmp/up.log 2>&1 || echo 'FAIL install (see /tmp/up.log)'
    [ \"\$(dpkg-query -W -f='\${Version}' bpss-sheet)\" = \"${V}\" ] || echo 'FAIL the new version is not the one installed'
    dpkg -l folio-sheet folio-sheets 2>/dev/null | grep -q '^ii' && echo 'FAIL the old package is still installed' || echo 'old package removed: ok'
    echo '== clean install'
    dpkg -r bpss-sheet >/dev/null 2>&1
    apt-get install -y --no-install-recommends /tmp/bpss-sheet_${V}_amd64.deb >/tmp/clean.log 2>&1 || echo 'FAIL clean install (see /tmp/clean.log)'
    echo \"command: \$(bpss-sheet --version)\""
done
