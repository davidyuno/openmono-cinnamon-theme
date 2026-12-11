#!/usr/bin/env bash
# Kinto service: pick up keyboards plugged in later (--watch) and stop writing every key
# press to the system log (--quiet). Run with sudo.
set -euo pipefail
f=/etc/systemd/system/xkeysnail.service
[ -f "$f.om-bak" ] || cp "$f" "$f.om-bak"
sed -i -E 's#^ExecStart=/usr/local/bin/xkeysnail( --quiet)?( --watch)? #ExecStart=/usr/local/bin/xkeysnail --quiet --watch #' "$f"
grep -q '^ExecStart=/usr/local/bin/xkeysnail --quiet --watch ' "$f" || { echo "ExecStart not recognised, nothing changed"; exit 1; }
systemctl daemon-reload
systemctl restart xkeysnail
sleep 1; systemctl is-active xkeysnail
