#!/bin/sh
# SR-25: the launcher must not import modules from the folder it is started in. A folder holding a
# planted gi.py and bpss_sheet/ is the working folder; the launcher, pointed at the source tree,
# must still start the real app (--version) and never run the planted code.
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$(cd "$HERE/../app" && pwd)"
T="$(mktemp -d)"
rc=0
sed "s#/usr/lib/bpss-sheet#$APP#; s#/usr/share/bpss-sheet#$HERE/../share#" \
  "$HERE/../packaging/root/usr/bin/bpss-sheet" > "$T/launcher"
mkdir -p "$T/cwd/bpss_sheet"
printf 'import sys\nprint("PLANTED gi")\nsys.exit(3)\n' > "$T/cwd/gi.py"
printf 'print("PLANTED package")\n' > "$T/cwd/bpss_sheet/__init__.py"
printf 'print("PLANTED main")\n' > "$T/cwd/bpss_sheet/__main__.py"
out=$(cd "$T/cwd" && sh "$T/launcher" --version 2>&1)
echo "$out" | grep -q PLANTED && { echo "FAIL a module from the working folder was run: $out"; rc=1; } \
  || echo "ok   no module taken from the working folder"
echo "$out" | grep -q "^Spreadsheet " && echo "ok   the real app started ($out)" \
  || { echo "FAIL the app did not start: $out"; rc=1; }
grep -q -- ' -P -m bpss_sheet' "$HERE/../packaging/root/usr/bin/bpss-sheet" && echo "ok   launcher uses python3 -P" \
  || { echo "FAIL launcher does not use -P"; rc=1; }
rm -rf "$T"
exit $rc
