#!/bin/bash
# runui.sh <probe.py> [display]  -- run a UI probe from tests/backlog6 inside the app, from a copy
# of this checkout (engine/sync_app.sh) with a throwaway HOME. Starts Xvfb on the display if
# nothing answers there.
HERE="$(cd "$(dirname "$0")" && pwd)"
D=${2:-96}
DISPLAY=:$D xdpyinfo >/dev/null 2>&1 || { rm -f /tmp/.X$D-lock /tmp/.X11-unix/X$D; setsid -f Xvfb :$D -screen 0 1600x1000x24 -nolisten tcp </dev/null >/dev/null 2>&1; sleep 2; }
FS="$(mktemp -d)"; H="$(mktemp -d)"
trap 'rm -rf "$FS" "$H"' EXIT
"$HERE/../../engine/sync_app.sh" "$FS" >/dev/null || exit 1
cd "$FS" && HOME="$H" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" BPSS_CONFIG_DIR="$H/cfg" \
  BPSS_TEST_SCRIPT="$HERE/$1" DISPLAY=:$D PYTHONPATH=app timeout ${T:-600} python3 -m bpss_sheet ${ARGS:-} 2>&1 \
  | grep -vE 'dbind|dconf|^$|already in the tag table'
