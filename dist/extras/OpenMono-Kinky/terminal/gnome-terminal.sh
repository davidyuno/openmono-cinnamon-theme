#!/usr/bin/env bash
# Adds (or updates) a "OpenMono-Kinky" profile in GNOME Terminal and makes it the default.
# Palette: the "opencode" screen scheme from openmono.com.
set -euo pipefail
command -v dconf >/dev/null || { echo "dconf not found, skipping terminal profile"; exit 0; }
BASE=/org/gnome/terminal/legacy/profiles:
UUID=$(dconf read "$BASE/openmono-uuid-OpenMono-Kinky" 2>/dev/null | tr -d "'" || true)
if [ -z "$UUID" ]; then
  UUID=$(cat /proc/sys/kernel/random/uuid)
  dconf write "$BASE/openmono-uuid-OpenMono-Kinky" "'$UUID'"
  LIST=$(dconf read "$BASE/list" || echo "[]")
  [ -z "$LIST" ] && LIST="[]"
  if [ "$LIST" = "[]" ] || [ "$LIST" = "@as []" ]; then NEW="['$UUID']"; else NEW="${LIST%]*}, '$UUID']"; fi
  dconf write "$BASE/list" "$NEW"
fi
P="$BASE/:$UUID"
dconf write "$P/visible-name" "'OpenMono-Kinky'"
dconf write "$P/use-system-font" "false"
dconf write "$P/font" "'OpenMono Nerd 11'"
dconf write "$P/use-theme-colors" "false"
dconf write "$P/background-color" "'#0c0c0c'"
dconf write "$P/foreground-color" "'#eeeeee'"
dconf write "$P/bold-color-same-as-fg" "true"
dconf write "$P/cursor-colors-set" "true"
dconf write "$P/cursor-background-color" "'#f64aab'"
dconf write "$P/cursor-foreground-color" "'#0c0c0c'"
dconf write "$P/cursor-shape" "'block'"
dconf write "$P/highlight-colors-set" "true"
dconf write "$P/highlight-background-color" "'#f64aab'"
dconf write "$P/highlight-foreground-color" "'#0c0c0c'"
dconf write "$P/palette" "['#161616', '#e06c75', '#7fd88f', '#e5c07b', '#7699fe', '#9d7cd8', '#56b6c2', '#aeaeae', '#4b4b4b', '#e68991', '#99e0a5', '#eacd95', '#91adfe', '#b196e0', '#78c5ce', '#fafafa']"
dconf write "$P/scrollbar-policy" "'never'"
dconf write "$P/audible-bell" "false"
dconf write "$BASE/default" "'$UUID'"
echo "GNOME Terminal profile 'OpenMono-Kinky' set as default."
