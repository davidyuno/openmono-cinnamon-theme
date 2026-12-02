#!/usr/bin/env bash
# OpenMono for Linux Mint Cinnamon — installer.
#
#   ./install.sh                     install everything, apply "OpenMono" (dark, blue)
#   ./install.sh -v OpenMono-Light   apply another variant
#   ./install.sh -w tree             wallpaper: grid | tree | glyphs | weights
#   ./install.sh --list              list variants
#   ./install.sh --no-apply          only copy files, change no settings
#   ./install.sh --greeter           also theme the login screen (asks for sudo)
#   ./install.sh --uninstall         remove themes, restore settings
#
# Options can be combined: --no-fonts --no-terminal --no-wallpaper --no-gtk4 --no-flatpak
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST="$HERE/dist"
THEMES_DIR="$HOME/.themes"   # read by GTK 2/3/4, Muffin and Cinnamon
FONTS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/OpenMono"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/openmono-theme"
GTK4_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/gtk-4.0"
FONT_URL="https://github.com/anomalyco/openmono/releases/latest/download/OpenMonoAll.zip"

VARIANT="OpenMono"
WALLPAPER="grid"   # grid | tree | glyphs | weights
DO_APPLY=1 DO_FONTS=1 DO_TERMINAL=1 DO_WALLPAPER=1 DO_GTK4=1 DO_FLATPAK=1 DO_GREETER=0 UNINSTALL=0

c_ok=$'\e[32m' c_warn=$'\e[33m' c_dim=$'\e[2m' c_off=$'\e[0m'
say()  { printf '%s▸%s %s\n' "$c_ok" "$c_off" "$*"; }
warn() { printf '%s!%s %s\n' "$c_warn" "$c_off" "$*" >&2; }
has()  { command -v "$1" >/dev/null 2>&1; }

usage() { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    -v|--variant) VARIANT="$2"; shift ;;
    -w|--wallpaper) WALLPAPER="$2"; shift ;;
    --list) ls "$DIST/themes"; exit 0 ;;
    --no-apply) DO_APPLY=0 ;;
    --no-fonts) DO_FONTS=0 ;;
    --no-terminal) DO_TERMINAL=0 ;;
    --no-wallpaper) DO_WALLPAPER=0 ;;
    --no-gtk4) DO_GTK4=0 ;;
    --no-flatpak) DO_FLATPAK=0 ;;
    --greeter) DO_GREETER=1 ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) usage; exit 0 ;;
    *) warn "unknown option: $1"; usage; exit 1 ;;
  esac
  shift
done

# gsettings helpers that never abort on a missing schema/key
gset() { gsettings writable "$1" "$2" >/dev/null 2>&1 && gsettings set "$1" "$2" "$3" || warn "skip $1 $2"; }
greset() { gsettings writable "$1" "$2" >/dev/null 2>&1 && gsettings reset "$1" "$2" || true; }

# ───────────────────────── uninstall ─────────────────────────
if [ "$UNINSTALL" = 1 ]; then
  say "Removing themes"
  rm -rf "$THEMES_DIR"/OpenMono*
  if [ -L "$GTK4_DIR/gtk.css" ] && readlink "$GTK4_DIR/gtk.css" | grep -q OpenMono; then
    rm -f "$GTK4_DIR/gtk.css" "$GTK4_DIR/gtk-dark.css" "$GTK4_DIR/assets"
    for f in gtk.css gtk-dark.css assets; do
      [ -e "$DATA_DIR/backup/gtk-4.0/$f" ] && mv "$DATA_DIR/backup/gtk-4.0/$f" "$GTK4_DIR/$f"
    done
  fi
  say "Resetting appearance settings"
  greset org.cinnamon.desktop.interface gtk-theme
  greset org.cinnamon.desktop.interface icon-theme
  greset org.cinnamon.desktop.interface font-name
  greset org.cinnamon.desktop.wm.preferences theme
  greset org.cinnamon.desktop.wm.preferences titlebar-font
  greset org.cinnamon.theme name
  greset org.gnome.desktop.interface gtk-theme
  greset org.gnome.desktop.interface font-name
  greset org.gnome.desktop.interface monospace-font-name
  greset org.gnome.desktop.interface document-font-name
  greset org.gnome.desktop.interface color-scheme
  greset org.x.apps.portal color-scheme
  greset org.nemo.desktop font
  greset org.x.editor.preferences.editor scheme
  for k in use-custom-format time-format date-format font-time font-date font-message; do greset org.cinnamon.desktop.screensaver $k; done
  greset org.x.editor.preferences.editor editor-font
  greset org.cinnamon.desktop.background picture-uri
  BGLIST="${XDG_CONFIG_HOME:-$HOME/.config}/cinnamon/backgrounds/user-folders.lst"
  [ -f "$BGLIST" ] && { grep -v "openmono-theme/wallpapers" "$BGLIST" > "$BGLIST.tmp" || true; mv "$BGLIST.tmp" "$BGLIST"; }
  rm -f "${XDG_DATA_HOME:-$HOME/.local/share}"/gtksourceview-{3.0,4,5}/styles/OpenMono*.xml
  has flatpak && flatpak override --user --unset-env=GTK_THEME >/dev/null 2>&1 || true
  echo "${c_dim}Fonts left in $FONTS_DIR (delete by hand if you want). GNOME Terminal profile kept.${c_off}"
  say "Done. Log out and back in to clear cached styles."
  exit 0
fi

# ───────────────────────── build if needed ─────────────────────────
if [ ! -d "$DIST/themes/$VARIANT" ]; then
  if [ -f "$HERE/build.py" ] && has python3; then
    say "Building themes"
    python3 "$HERE/build.py"
  fi
fi
[ -d "$DIST/themes/$VARIANT" ] || { warn "variant '$VARIANT' not found. Try --list."; exit 1; }
case "$VARIANT" in *-Light) MODE=light ;; *) MODE=dark ;; esac

# ───────────────────────── themes ─────────────────────────
say "Installing themes into $THEMES_DIR"
mkdir -p "$THEMES_DIR"
for t in "$DIST"/themes/*/; do
  n=$(basename "$t")
  rm -rf "${THEMES_DIR:?}/$n"
  cp -r "$t" "$THEMES_DIR/$n"
done

# GtkSourceView schemes (xed, gedit, gnome-text-editor, builder)
for v in 3.0 4 5; do
  d="${XDG_DATA_HOME:-$HOME/.local/share}/gtksourceview-$v/styles"
  mkdir -p "$d"
  for e in "$DIST"/extras/*/; do cp "$e/gtksourceview/openmono.xml" "$d/$(basename "$e").xml"; done
done

# Wallpapers: ~/.local/share/openmono-theme/wallpapers/<Variant>/{grid,tree,glyphs,weights}.png
for e in "$DIST"/extras/*/; do
  n=$(basename "$e")
  mkdir -p "$DATA_DIR/wallpapers/$n"
  cp "$e"/wallpaper/*.png "$DATA_DIR/wallpapers/$n/" 2>/dev/null || cp "$e"/wallpaper/*.svg "$DATA_DIR/wallpapers/$n/"
done
# Make them show up in System Settings → Backgrounds
BGLIST="${XDG_CONFIG_HOME:-$HOME/.config}/cinnamon/backgrounds/user-folders.lst"
mkdir -p "$(dirname "$BGLIST")"; touch "$BGLIST"
for d in "$DATA_DIR"/wallpapers/*/; do
  d=${d%/}; grep -qxF "$d" "$BGLIST" || echo "$d" >> "$BGLIST"
done

# ───────────────────────── fonts ─────────────────────────
if [ "$DO_FONTS" = 1 ]; then
  if fc-list 2>/dev/null | grep -q "OpenMono"; then
    say "OpenMono fonts already installed"
  else
    say "Downloading OpenMono fonts (SIL OFL 1.1)"
    tmp=$(mktemp -d)
    if has curl; then curl -fsSL "$FONT_URL" -o "$tmp/om.zip"; else wget -qO "$tmp/om.zip" "$FONT_URL"; fi
    mkdir -p "$tmp/x" "$FONTS_DIR"
    if has unzip; then unzip -q "$tmp/om.zip" -d "$tmp/x"; else python3 -c "import zipfile,sys;zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$tmp/om.zip" "$tmp/x"; fi
    # Prefer TTF; skip web fonts.
    find "$tmp/x" -type f -iname '*.ttf' -exec cp {} "$FONTS_DIR/" \;
    [ -n "$(ls -A "$FONTS_DIR")" ] || find "$tmp/x" -type f -iname '*.otf' -exec cp {} "$FONTS_DIR/" \;
    rm -rf "$tmp"
    fc-cache -f "$FONTS_DIR" >/dev/null
    say "Installed $(ls "$FONTS_DIR" | wc -l) font files"
  fi
fi

if [ "$DO_APPLY" = 0 ]; then
  say "Files installed. Pick the theme in System Settings → Themes."
  exit 0
fi

# ───────────────────────── apply ─────────────────────────
say "Applying $VARIANT"
gset org.cinnamon.desktop.interface gtk-theme "$VARIANT"
gset org.gnome.desktop.interface gtk-theme "$VARIANT"
gset org.cinnamon.desktop.wm.preferences theme "$VARIANT"
gset org.cinnamon.theme name "$VARIANT"

# Dark/light preference for libadwaita / portal-aware apps
if [ "$MODE" = dark ]; then CS=prefer-dark; else CS=prefer-light; fi
gset org.x.apps.portal color-scheme "$CS"
gset org.gnome.desktop.interface color-scheme "$CS"

# Fonts: the whole point of the theme
gset org.cinnamon.desktop.interface font-name "OpenMono 10"
gset org.gnome.desktop.interface font-name "OpenMono 10"
gset org.gnome.desktop.interface document-font-name "OpenMono 10"
gset org.gnome.desktop.interface monospace-font-name "OpenMono 11"
gset org.cinnamon.desktop.wm.preferences titlebar-font "OpenMono Bold 10"
gset org.nemo.desktop font "OpenMono 10"
gset org.x.editor.preferences.editor scheme "$VARIANT"
# Lock screen (cinnamon-screensaver): clock and message fonts
gset org.cinnamon.desktop.screensaver use-custom-format true
gset org.cinnamon.desktop.screensaver time-format "%H:%M"
gset org.cinnamon.desktop.screensaver date-format "%a %d %b %Y"
gset org.cinnamon.desktop.screensaver font-time "OpenMono Thin 72"
gset org.cinnamon.desktop.screensaver font-date "OpenMono 18"
gset org.cinnamon.desktop.screensaver font-message "OpenMono 14"
gset org.x.editor.preferences.editor use-default-font true

# Icons: Papirus fits the flat, neutral look; fall back to Mint's grey icons.
if [ "$MODE" = dark ]; then CANDS="Papirus-Dark Mint-Y-Dark-Grey Mint-Y-Grey"; else CANDS="Papirus-Light Papirus Mint-Y-Grey"; fi
ICON=""
for i in $CANDS; do
  for d in /usr/share/icons "$HOME/.local/share/icons" "$HOME/.icons"; do
    [ -d "$d/$i" ] && { ICON=$i; break 2; }
  done
done
if [ -n "$ICON" ]; then
  gset org.cinnamon.desktop.interface icon-theme "$ICON"
else
  warn "No Papirus icons found. For the best match: sudo apt install papirus-icon-theme && ./install.sh -v $VARIANT"
fi

# Wallpaper
if [ "$DO_WALLPAPER" = 1 ]; then
  WP="$DATA_DIR/wallpapers/$VARIANT/$WALLPAPER.png"; [ -f "$WP" ] || WP="$DATA_DIR/wallpapers/$VARIANT/$WALLPAPER.svg"
  if [ -f "$WP" ]; then
    gset org.cinnamon.desktop.background picture-uri "file://$WP"
    gset org.cinnamon.desktop.background picture-options "zoom"
  fi
fi

# GTK 4 / libadwaita apps read ~/.config/gtk-4.0/gtk.css
if [ "$DO_GTK4" = 1 ]; then
  mkdir -p "$GTK4_DIR" "$DATA_DIR/backup/gtk-4.0"
  for f in gtk.css gtk-dark.css assets; do
    if [ -e "$GTK4_DIR/$f" ] && ! { [ -L "$GTK4_DIR/$f" ] && readlink "$GTK4_DIR/$f" | grep -q OpenMono; }; then
      say "Backing up existing $GTK4_DIR/$f"
      mv "$GTK4_DIR/$f" "$DATA_DIR/backup/gtk-4.0/$f"
    fi
    rm -f "$GTK4_DIR/$f"
  done
  ln -s "$THEMES_DIR/$VARIANT/gtk-4.0/gtk.css" "$GTK4_DIR/gtk.css"
  ln -s "$THEMES_DIR/$VARIANT/gtk-4.0/gtk.css" "$GTK4_DIR/gtk-dark.css"
  ln -s "$THEMES_DIR/$VARIANT/gtk-4.0/assets" "$GTK4_DIR/assets"
fi

# Flatpak apps can't see ~/.themes unless told to
if [ "$DO_FLATPAK" = 1 ] && has flatpak; then
  say "Exposing theme to Flatpak apps"
  flatpak override --user --filesystem="$THEMES_DIR":ro --filesystem=xdg-config/gtk-4.0:ro \
    --filesystem=xdg-data/fonts:ro --env=GTK_THEME="$VARIANT" || warn "flatpak override failed"
fi

# Terminal
if [ "$DO_TERMINAL" = 1 ]; then
  bash "$DIST/extras/$VARIANT/terminal/gnome-terminal.sh" || warn "terminal profile failed"
fi

# Login screen (LightDM slick-greeter) — needs root
if [ "$DO_GREETER" = 1 ]; then
  say "Theming the login screen (sudo)"
  sudo mkdir -p /usr/share/themes /usr/local/share/fonts/OpenMono /usr/share/backgrounds/openmono
  sudo rm -rf "/usr/share/themes/$VARIANT"
  sudo cp -r "$THEMES_DIR/$VARIANT" "/usr/share/themes/$VARIANT"
  [ -d "$FONTS_DIR" ] && sudo cp "$FONTS_DIR"/* /usr/local/share/fonts/OpenMono/ && sudo fc-cache -f /usr/local/share/fonts/OpenMono >/dev/null
  WPSYS=""
  if [ -f "$DATA_DIR/wallpapers/$VARIANT/$WALLPAPER.png" ]; then
    WPSYS="/usr/share/backgrounds/openmono/$VARIANT-$WALLPAPER.png"
    sudo cp "$DATA_DIR/wallpapers/$VARIANT/$WALLPAPER.png" "$WPSYS"
  fi
  CONF=/etc/lightdm/slick-greeter.conf
  [ -f "$CONF" ] && sudo cp "$CONF" "$CONF.openmono.bak"
  sudo python3 - "$CONF" "$VARIANT" "${ICON:-}" "$WPSYS" "$MODE" <<'PY'
import configparser, sys, os
path, theme, icon, wp, mode = sys.argv[1:]
c = configparser.ConfigParser(interpolation=None); c.optionxform = str
if os.path.exists(path): c.read(path)
if "Greeter" not in c: c["Greeter"] = {}
g = c["Greeter"]
g["theme-name"] = theme
g["font-name"] = "OpenMono 11"
if icon: g["icon-theme-name"] = icon
if wp:
    g["background"] = wp
    g["draw-user-backgrounds"] = "false"
g["background-color"] = "#0c0c0c" if mode == "dark" else "#fbfbfb"
g["draw-grid"] = "true"
with open(path, "w") as f: c.write(f, space_around_delimiters=False)
PY
  say "Login screen updated (backup: $CONF.openmono.bak)"
fi

cat <<EOF

${c_ok}OpenMono installed.${c_off} Applied: $VARIANT
  • Reload Cinnamon to see the panel/menu changes now:  Ctrl+Alt+Esc  (or log out)
  • Switch variant any time:  ./install.sh -v <name>   (./install.sh --list)
  • Variants also appear in System Settings → Themes.
EOF
