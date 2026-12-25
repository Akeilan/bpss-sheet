#!/bin/bash
# Run cargo on the engine in place, on this PC (Ubuntu 24.04; releases are 24.04 only):
#   engine/b.sh <cargo subcommand and args>      e.g. engine/b.sh test --no-default-features --lib
# Uses cargo from PATH, else the distribution's /usr/lib/rust-*/bin. (It used to copy the engine
# into a 22.04 chroot at /srv/jammy and build there; that build root is gone.)
HERE="$(cd "$(dirname "$0")" && pwd)"
if ! command -v cargo >/dev/null 2>&1; then
  for d in $(ls -d /usr/lib/rust-*/bin 2>/dev/null | sort -V -r); do
    [ -x "$d/cargo" ] && { PATH="$d:$PATH"; break; }
  done
fi
command -v cargo >/dev/null 2>&1 || { echo "engine/b.sh: no cargo found (PATH or /usr/lib/rust-*/bin)" >&2; exit 1; }
cd "$HERE" && exec cargo "$@" 2>&1
