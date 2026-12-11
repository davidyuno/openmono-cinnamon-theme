#!/usr/bin/env bash
# Tell Kinto that Ghostty is a terminal (Cmd+C copies, Control+C interrupts) and keep
# Control+Left/Right switching spaces there too. Run with sudo; a .om-bak copy is kept.
# Usage: sudo kinto-ghostty.sh [config]
set -euo pipefail
f="${1:-/etc/xkeysnail/kinto.py}"
[ -f "$f.om-bak" ] || cp "$f" "$f.om-bak"
python3 - "$f" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
if '"com.mitchellh.ghostty"' not in s:
    assert 'terminals = [\n' in s, "terminals list not found"
    s = s.replace('terminals = [\n', 'terminals = [\n    "com.mitchellh.ghostty",\n', 1)
end = '},"Special overrides for terminals")'
if 'K("LC-Left"): K("Super-Left")' not in s:
    assert end in s, "terminal keymap not found"
    s = s.replace(end, '    K("LC-Left"): K("Super-Left"),\n    K("LC-Right"): K("Super-Right"),\n' + end, 1)
if 'K("LC-RC-q")' not in s:                  # Control+Cmd+Q locks from a terminal too
    s = s.replace(end, '    K("LC-RC-q"): K("Super-RC-q"),\n' + end, 1)
compile(s, p, "exec")
open(p, "w").write(s)
PY
if [ $# -eq 0 ]; then systemctl restart xkeysnail; sleep 1; systemctl is-active xkeysnail; fi
echo "OK: $f"
