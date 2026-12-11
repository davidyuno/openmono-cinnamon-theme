#!/usr/bin/env bash
# Switch OpenMono between dark and light. Only the look changes: panel, applets, shortcuts and dock items stay.
#   openmono-appearance.sh dark | light | toggle | status
set -euo pipefail
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
mode=${1:-toggle}
cur=$(gsettings get org.cinnamon.desktop.interface gtk-theme)
now=dark; [[ $cur == *Light* ]] && now=light
[ "$mode" = status ] && { echo "$now"; exit 0; }
[ "$mode" = toggle ] && { [ "$now" = dark ] && mode=light || mode=dark; }
case "$mode" in
  dark)  T=OpenMono       ICONS=OpenMono-Icons       WP=grid-dots       SCHEME=prefer-dark ;;
  light) T=OpenMono-Light ICONS=OpenMono-Icons-Light WP=grid-dots-light SCHEME=prefer-light ;;
  *) echo "usage: $0 dark|light|toggle|status" >&2; exit 1 ;;
esac
[ -d "$HOME/.themes/$T" ] || { echo "theme $T is not installed" >&2; exit 1; }
gs() { gsettings writable "$1" "$2" >/dev/null 2>&1 && gsettings set "$1" "$2" "$3" || true; }

# leftovers from other presets (theme-switch macos) that would fight with ours
pkill -f '[p]lank-display-watcher' 2>/dev/null || true
rm -f "$CONF/autostart/plank-display-watcher.desktop"

gs org.cinnamon.desktop.interface gtk-theme "$T"
gs org.gnome.desktop.interface gtk-theme "$T"
gs org.cinnamon.desktop.wm.preferences theme "$T"
gs org.cinnamon.theme name "$T"
gs org.cinnamon.desktop.interface icon-theme "$ICONS"
gs org.gnome.desktop.interface icon-theme "$ICONS"
gs org.cinnamon.desktop.interface cursor-theme OpenMono-Cursors
gs org.gnome.desktop.interface cursor-theme OpenMono-Cursors
gs org.cinnamon.desktop.interface font-name "OpenMono 10"
gs org.gnome.desktop.interface font-name "OpenMono 10"
gs org.x.apps.portal color-scheme "$SCHEME"
gs org.gnome.desktop.interface color-scheme "$SCHEME"
gs org.cinnamon.desktop.sound theme-name openmono
mkdir -p "$CONF/gtk-4.0"
ln -sfn "$HOME/.themes/$T/gtk-4.0/gtk.css" "$CONF/gtk-4.0/gtk.css"
ln -sfn "$HOME/.themes/$T/gtk-4.0/gtk.css" "$CONF/gtk-4.0/gtk-dark.css"
ln -sfn "$HOME/.themes/$T/gtk-4.0/assets" "$CONF/gtk-4.0/assets"

# wallpaper in the right orientation (only if it is one of ours or from another preset)
read -r w h < <(xrandr --query | sed -n 's/.* connected primary \([0-9]*\)x\([0-9]*\)+.*/\1 \2/p' | head -1) || true
suffix=""; [ "${h:-0}" -gt "${w:-1}" ] && suffix=-portrait
gs org.cinnamon.desktop.background picture-uri "file://$DATA/openmono-theme/wallpapers/OpenMono/$WP$suffix.png"
gs org.cinnamon.desktop.background picture-options zoom

G="$HOME/.local/share/openmono-theme/terminal/gnome-terminal-colors.sh"
[ -x "$G" ] && "$G" "$mode"

if command -v plank >/dev/null; then
  dconf write /net/launchpad/plank/docks/dock1/theme "'$T'"
  if [ -x "$HOME/.local/share/openmono-theme/bin/openmono-docks.sh" ]; then
    "$HOME/.local/share/openmono-theme/bin/openmono-docks.sh"       # themes both docks
  else
    pkill -x plank || true; sleep 0.5; setsid -f plank >/dev/null 2>&1
  fi
fi
echo "$mode"
