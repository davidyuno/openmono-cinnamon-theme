#!/usr/bin/env bash
# OpenMono for Ghostty, GNOME Terminal, eza/ls and tmux. Safe to run again; originals kept as *.om-bak
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
share="$HOME/.local/share/openmono-theme/terminal"
keep() { if [ -f "$1" ] && [ ! -f "$1.om-bak" ]; then cp "$1" "$1.om-bak"; fi; }
mkdir -p "$share" "$HOME/.config/ghostty/themes"
cp -r "$here/." "$share/"
cp "$here"/ghostty/openmono* "$HOME/.config/ghostty/themes/"

g="$HOME/.config/ghostty/config"; touch "$g"; keep "$g"
sed -i -E '/^# (OpenMono$|with only an image)/d' "$g"
sed -i -E '/^(theme|font-family|font-thicken) *=|^keybind = performable:ctrl\+shift\+v=/d' "$g"
cat >> "$g" <<'CONF'
# OpenMono
theme = dark:openmono,light:openmono-light
font-family = OpenMono
font-family = OpenMono Nerd
# with only an image copied the keys reach the program (Claude Code pastes the image)
keybind = performable:ctrl+shift+v=paste_from_clipboard
CONF

z="$HOME/.zshrc"; keep "$z"
grep -q 'openmono-shell.zsh' "$z" 2>/dev/null || printf '\n# OpenMono terminal colours\nsource "$HOME/.local/share/openmono-theme/terminal/openmono-shell.zsh"\n' >> "$z"
t="$HOME/.tmux.conf"
if [ -f "$t" ]; then
  keep "$t"
  grep -q 'openmono.tmux.conf' "$t" || printf '\nsource-file ~/.local/share/openmono-theme/terminal/openmono.tmux.conf\n' >> "$t"
fi
mkdir -p "$HOME/.claude/themes"
cp "$here"/claude/openmono*.json "$HOME/.claude/themes/"        # pick it with /theme

[ -f "$HOME/.claude/keybindings.json" ] || cp "$here/claude/keybindings.json" "$HOME/.claude/keybindings.json"

mode=dark; gsettings get org.cinnamon.desktop.interface gtk-theme | grep -q Light && mode=light
"$share/gnome-terminal-colors.sh" $mode
echo "Terminal themed. In an open Ghostty press Ctrl+Shift+, to reload."
