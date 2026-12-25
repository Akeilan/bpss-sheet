#!/bin/bash
# S3-15: the map chart tests, run with no network at all. `unshare -rn` gives the process an empty
# network namespace (no interfaces but loopback, no root needed) so anything that tried to fetch
# a map would fail rather than quietly succeed. Runs the engine's tests in place on this PC.
set -e
R="$(cd "$(dirname "$0")/.." && pwd)"
unshare -rn bash -c '
  ip link show 2>/dev/null | grep -c "^[0-9]" | sed "s/^/network interfaces visible: /"
  "$0/engine/b.sh" test --offline --no-default-features --lib
' "$R" | grep -E "interfaces visible|test result|FAILED|panicked"
