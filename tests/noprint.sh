# Sourced by the test runners (tests/run_all.sh, tests/region_run.sh, tools/release.sh): no test
# run may ever reach a real printer.
#   . tests/noprint.sh           puts fake lp/lpr/lpstat/... first in PATH, points CUPS at a socket
#                                that does not exist and drops PRINTER/LPDEST
#   noprint_gtk <config folder>  limits GTK's print dialog to "Print to File" for a throwaway
#                                XDG_CONFIG_HOME (no CUPS or lpr backend is loaded)
# The runner that sourced this first removes the shim folder on exit: rm -rf "${BPSS_NOPRINT_OWN:-}".
# The fake commands print nothing to paper: lp/lpr accept the job and throw it away (it is listed
# in $BPSS_NOPRINT_LOG when that is set); lpstat reports no printers.
if [ -z "${BPSS_NOPRINT_DIR:-}" ] || [ ! -x "$BPSS_NOPRINT_DIR/lp" ]; then
  BPSS_NOPRINT_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bpss-noprint.XXXXXX")"
  BPSS_NOPRINT_OWN="$BPSS_NOPRINT_DIR"     # the sourcing script removes it on exit (not exported)
  for c in lp lpr; do
    cat > "$BPSS_NOPRINT_DIR/$c" <<'EOF'
#!/bin/sh
# Test shim: never prints.
[ -n "${BPSS_NOPRINT_LOG:-}" ] && echo "$(basename "$0") $*" >> "$BPSS_NOPRINT_LOG"
[ "$(basename "$0")" = lp ] && echo "request id is noprint-0 (0 file(s))"
exit 0
EOF
  done
  cat > "$BPSS_NOPRINT_DIR/lpstat" <<'EOF'
#!/bin/sh
# Test shim: no printers.
case " $* " in *" -d "*) echo "no system default destination";; *) echo "lpstat: No destinations added." >&2; exit 1;; esac
exit 0
EOF
  for c in cancel lpq lprm lpoptions lpadmin cupsenable cupsaccept; do
    printf '#!/bin/sh\n# Test shim: no printers.\nexit 1\n' > "$BPSS_NOPRINT_DIR/$c"
  done
  chmod 755 "$BPSS_NOPRINT_DIR"/*
fi
case ":$PATH:" in
  "$BPSS_NOPRINT_DIR:"*) ;;
  *) PATH="$BPSS_NOPRINT_DIR:$PATH" ;;
esac
export BPSS_NOPRINT_DIR PATH
export CUPS_SERVER=/nonexistent/socket
export GTK_USE_PORTAL=0
unset PRINTER LPDEST
noprint_gtk() {
  mkdir -p "$1/gtk-3.0" "$1/gtk-4.0"
  printf '[Settings]\ngtk-print-backends = file\n' > "$1/gtk-3.0/settings.ini"
  printf '[Settings]\ngtk-print-backends = file\n' > "$1/gtk-4.0/settings.ini"
}
