#!/usr/bin/env bash
# Adds (or updates) a "OpenMono-Kinky-Light" profile in GNOME Terminal and makes it the default.
# Palette: the "opencode" screen scheme from openmono.com.
set -euo pipefail
command -v dconf >/dev/null || { echo "dconf not found, skipping terminal profile"; exit 0; }
BASE=/org/gnome/terminal/legacy/profiles:
UUID=$(dconf read "$BASE/openmono-uuid-OpenMono-Kinky-Light" 2>/dev/null | tr -d "'" || true)
if [ -z "$UUID" ]; then
  UUID=$(cat /proc/sys/kernel/random/uuid)
  dconf write "$BASE/openmono-uuid-OpenMono-Kinky-Light" "'$UUID'"
  LIST=$(dconf read "$BASE/list" || echo "[]")
  [ -z "$LIST" ] && LIST="[]"
  if [ "$LIST" = "[]" ] || [ "$LIST" = "@as []" ]; then NEW="['$UUID']"; else NEW="${LIST%]*}, '$UUID']"; fi
  dconf write "$BASE/list" "$NEW"
fi
P="$BASE/:$UUID"
dconf write "$P/visible-name" "'OpenMono-Kinky-Light'"
dconf write "$P/use-system-font" "false"
dconf write "$P/font" "'OpenMono Nerd 11'"
dconf write "$P/use-theme-colors" "false"
dconf write "$P/background-color" "'#fbfbfb'"
dconf write "$P/foreground-color" "'#161616'"
dconf write "$P/bold-color-same-as-fg" "true"
dconf write "$P/cursor-colors-set" "true"
dconf write "$P/cursor-background-color" "'#c83d8b'"
dconf write "$P/cursor-foreground-color" "'#ffffff'"
dconf write "$P/cursor-shape" "'block'"
dconf write "$P/highlight-colors-set" "true"
dconf write "$P/highlight-background-color" "'#c83d8b'"
dconf write "$P/highlight-foreground-color" "'#ffffff'"
dconf write "$P/palette" "['#3a3a3a', '#d1383d', '#2f8a4b', '#a86b00', '#1f6feb', '#7a4fc4', '#1f8a96', '#d2d2d2', '#6b6b6b', '#da6064', '#59a16f', '#b98933', '#4c8cef', '#9572d0', '#4ca1ab', '#eeeeee']"
dconf write "$P/scrollbar-policy" "'never'"
dconf write "$P/audible-bell" "false"
dconf write "$BASE/default" "'$UUID'"
echo "GNOME Terminal profile 'OpenMono-Kinky-Light' set as default."
