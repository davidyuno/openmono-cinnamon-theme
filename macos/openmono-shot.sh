#!/usr/bin/env bash
# Mac-like screenshots: save straight to Pictures, no dialog. "area" selects a region first.
dir=$(xdg-user-dir PICTURES); f="$dir/Screenshot $(date '+%Y-%m-%d at %H.%M.%S').png"
if [ "${1:-}" = area ]; then gnome-screenshot -a -f "$f"; else gnome-screenshot -f "$f"; fi
[ -f "$f" ] && notify-send -i camera-photo "Screenshot saved" "${f##*/}"
