#!/bin/bash
# Build the engine (release) in place and put the module at engine/out/bpss_sheet_core.so.
# Runs the Rust tests first.
set -e
set -o pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
"$HERE/b.sh" test --no-default-features --lib | tail -3
# The shipped module must not carry this PC's paths (SR-50): map the cargo registry and the
# engine's own directory onto neutral prefixes in panic messages and debug info.
CH="${CARGO_HOME:-$HOME/.cargo}"
REMAP="--remap-path-prefix=$CH=/cargo --remap-path-prefix=$HERE=/build"
RUSTFLAGS="${RUSTFLAGS:+$RUSTFLAGS }$REMAP" "$HERE/b.sh" build --release | tail -2
mkdir -p "$HERE/out"
cp "$HERE/target/release/libbpss_sheet_core.so" "$HERE/out/bpss_sheet_core.so"
# (avoid grep -q under pipefail: early exit causes SIGPIPE and misses matches)
if strings "$HERE/out/bpss_sheet_core.so" | grep "^/home/\|$HOME" >/dev/null; then
  echo "engine: the module still carries home-directory paths" >&2; exit 1
fi
echo "engine: $HERE/out/bpss_sheet_core.so"
