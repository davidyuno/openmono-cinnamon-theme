#!/usr/bin/env bash
# Usage: install-firefox-theme.sh [profile-dir ...]   (default: every profile in ~/.mozilla/firefox)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dirs=("$@")
if [ ${#dirs[@]} -eq 0 ]; then
  while IFS= read -r p; do dirs+=("$HOME/.mozilla/firefox/$p"); done < <(sed -n 's/^Path=//p' "$HOME/.mozilla/firefox/profiles.ini")
fi
for d in "${dirs[@]}"; do
  [ -d "$d" ] || continue
  mkdir -p "$d/chrome"
  for f in chrome/userChrome.css chrome/userContent.css user.js; do
    [ -f "$d/$f" ] && [ ! -f "$d/$f.pre-openmono" ] && cp "$d/$f" "$d/$f.pre-openmono"
    cp "$HERE/$f" "$d/$f"
  done
  echo "OpenMono -> $d"
done
