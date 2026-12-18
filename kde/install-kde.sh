#!/usr/bin/env bash
# OpenMono on Kubuntu / KDE Plasma (5.27 or 6). User level, no sudo; root parts are in install-kde-system.sh.
#
#   ./kde/install-kde.sh             theme, icons, pointer, fonts, shortcuts, terminal, VS Code, Firefox
#   ./kde/install-kde.sh --layout    + replace the panels by the top bar and the dock (a backup is made)
#   ./kde/install-kde.sh --undo      put the panels and settings back as they were
set -uo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; REPO="$(dirname "$HERE")"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"; DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
BK="$DATA/openmono-theme-backup/kde"
say() { printf '\033[32m▸\033[0m %s\n' "$*"; }
KW=$(command -v kwriteconfig6 || command -v kwriteconfig5) KR=$(command -v kreadconfig6 || command -v kreadconfig5)
[ -n "${KW:-}" ] || { echo "KDE tools not found (kwriteconfig). Is this Plasma?"; exit 1; }
put() { "$KW" --file "$1" --group "$2" --key "$3" "$4"; }
plasma6=0; [ "$(basename "$KW")" = kwriteconfig6 ] && plasma6=1
bus() { command -v qdbus6 || command -v qdbus-qt5 || command -v qdbus; }

if [ "${1:-}" = --undo ]; then
  [ -d "$BK" ] || { echo "No backup in $BK"; exit 1; }
  cp "$BK"/* "$CONF/" && say "Restored. Log out and in again."
  exit 0
fi

mkdir -p "$BK"
for f in kdeglobals plasmarc kwinrc kcminputrc kglobalshortcutsrc konsolerc plasma-org.kde.plasma.desktop-appletsrc plasmashellrc; do
  [ -f "$CONF/$f" ] && [ ! -f "$BK/$f" ] && cp "$CONF/$f" "$BK/$f"
done

for need in wget xcursorgen; do command -v $need >/dev/null || { echo "Missing $need: run  sudo $HERE/install-kde-system.sh  first (it installs what the builders need)."; exit 1; }; done
say "Fonts, GTK theme, icons, pointer, wallpaper"
"$REPO/install.sh" --no-apply >/dev/null 2>&1 || say "install.sh had problems (fonts need internet); continuing"
python3 "$REPO/desktop/icons/build-openmono-icons.py" >/dev/null 2>&1 || say "icon builder failed (needs python3-cairo); continuing"
python3 "$REPO/desktop/cursors/build-openmono-cursors.py" >/dev/null 2>&1 || say "pointer builder failed; continuing"
mkdir -p "$DATA/openmono-theme/wallpapers/OpenMono"
python3 "$REPO/desktop/wallpaper/make-openmono-dots.py" "$DATA/openmono-theme/wallpapers/OpenMono/grid-dots.png" >/dev/null 2>&1
python3 "$REPO/desktop/wallpaper/make-openmono-dots.py" --light "$DATA/openmono-theme/wallpapers/OpenMono/grid-dots-light.png" >/dev/null 2>&1

say "Colours, Plasma theme, global theme, Konsole"
python3 "$HERE/build-kde.py" "$DATA" || exit 1

say "Applying (dark)"
if command -v plasma-apply-lookandfeel >/dev/null; then plasma-apply-lookandfeel -a org.openmono.dark >/dev/null 2>&1; fi
command -v plasma-apply-colorscheme >/dev/null && plasma-apply-colorscheme OpenMono >/dev/null 2>&1
command -v plasma-apply-cursortheme >/dev/null && plasma-apply-cursortheme OpenMono-Cursors >/dev/null 2>&1
command -v plasma-apply-desktoptheme >/dev/null && plasma-apply-desktoptheme openmono >/dev/null 2>&1
# the same things written to the files, in case the helpers are missing or there is no session
put kdeglobals General ColorScheme OpenMono; put kdeglobals Icons Theme OpenMono-Icons
put kcminputrc Mouse cursorTheme OpenMono-Cursors; put plasmarc Theme name openmono
put kwinrc org.kde.kdecoration2 ButtonsOnLeft XIA; put kwinrc org.kde.kdecoration2 ButtonsOnRight ""
put kdeglobals General font "OpenMono,10,-1,5,50,0,0,0,0,0"; put kdeglobals General menuFont "OpenMono,10,-1,5,50,0,0,0,0,0"
put kdeglobals General toolBarFont "OpenMono,10,-1,5,50,0,0,0,0,0"; put kdeglobals General fixed "OpenMono Nerd,10,-1,5,50,0,0,0,0,0"
put kdeglobals WM activeFont "OpenMono,10,-1,5,50,0,0,0,0,0"
put konsolerc "Desktop Entry" DefaultProfile OpenMono.profile
command -v plasma-apply-wallpaperimage >/dev/null && plasma-apply-wallpaperimage "$DATA/openmono-theme/wallpapers/OpenMono/grid-dots.png" >/dev/null 2>&1
# GTK apps follow the same theme
mkdir -p "$CONF/gtk-3.0"; touch "$CONF/gtk-3.0/settings.ini"
python3 - "$CONF/gtk-3.0/settings.ini" <<'PY'
import configparser, sys
c = configparser.ConfigParser(interpolation=None); c.optionxform = str; c.read(sys.argv[1])
c.setdefault("Settings", {}).update({"gtk-theme-name": "OpenMono", "gtk-icon-theme-name": "OpenMono-Icons", "gtk-cursor-theme-name": "OpenMono-Cursors",
                                     "gtk-font-name": "OpenMono 10", "gtk-application-prefer-dark-theme": "1"})
c.write(open(sys.argv[1], "w"), space_around_delimiters=False)
PY

say "Mac shortcuts (as Kinto sends them: Cmd = Ctrl, Control = Meta)"
G=kglobalshortcutsrc
put $G kwin Overview "Meta+Up,Meta+W,Toggle Overview"                      # Control+Up: Mission Control
put $G kwin ExposeClass "Meta+Down,Ctrl+F7,Toggle Present Windows (Window class)"   # Control+Down: App Expose
put $G kwin "Switch One Desktop to the Left" "Meta+Left,Ctrl+Alt+Left,Switch One Desktop to the Left"
put $G kwin "Switch One Desktop to the Right" "Meta+Right,Ctrl+Alt+Right,Switch One Desktop to the Right"
put $G kwin "Window Quick Tile Left" "Meta+Alt+Left,Meta+Left,Quick Tile Window to the Left"
put $G kwin "Window Quick Tile Right" "Meta+Alt+Right,Meta+Right,Quick Tile Window to the Right"
put $G kwin "Window Minimize" "Meta+H,Meta+PgDn,Minimize Window"                   # Cmd+H
put $G ksmserver "Lock Session" "Ctrl+Meta+Q	Screensaver,Meta+L	Screensaver,Lock Session"   # Cmd+Control+Q
bin=$(bus); [ -n "$bin" ] && "$bin" org.kde.KWin /KWin reconfigure >/dev/null 2>&1

say "Terminal, VS Code, Firefox, Claude Code"
"$REPO/desktop/terminal/install-terminal.sh" >/dev/null 2>&1 || say "terminal theme had problems; continuing"
command -v code >/dev/null && python3 "$REPO/desktop/vscode/build-vscode-theme.py" >/dev/null 2>&1
command -v firefox >/dev/null && "$REPO/desktop/firefox/install-firefox-theme.sh" >/dev/null 2>&1

if [ "${1:-}" = --layout ]; then
  say "Panels: top bar and dock (undo: $0 --undo)"
  bin=$(bus); [ -n "$bin" ] || { echo "qdbus not found"; exit 1; }
  "$bin" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$(cat "$HERE/layout.js")" || echo "plasmashell is not running: log in to Plasma and run this again"
fi
say "Done. Log out and in again for the shortcuts and the pointer; sudo $HERE/install-kde-system.sh does the login screen."
