#!/usr/bin/env bash
# OpenMono desktop extras (user level, no sudo). Run ./install.sh first (theme + fonts).
#
#   ./install-desktop.sh                icons, menu logo, volume/brightness OSD, sounds, dotted wallpaper
#   ./install-desktop.sh --brightness   + brightness keys in exact 5 % steps
#   ./install-desktop.sh --clock        + panel clock "HH:MM  DD/MM/YY"
#   ./install-desktop.sh --applets      + restyled battery / quick-settings / sysmonitor applets
#   ./install-desktop.sh --all          everything
#
# Settings are dumped to ~/.local/share/openmono-theme-backup/<date>/ before anything changes.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
D="$HERE/desktop"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
BRIGHT=0 CLOCK=0 APPLETS=0
for a in "$@"; do
  case "$a" in
    --brightness) BRIGHT=1 ;;
    --clock) CLOCK=1 ;;
    --applets) APPLETS=1 ;;
    --all) BRIGHT=1 CLOCK=1 APPLETS=1 ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 1 ;;
  esac
done
say() { printf '\033[32m▸\033[0m %s\n' "$*"; }
warn() { printf '\033[33m!\033[0m %s\n' "$*" >&2; }

BK="$DATA/openmono-theme-backup/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BK"
dconf dump /org/cinnamon/ > "$BK/cinnamon.dconf"
dconf dump /org/gnome/desktop/ > "$BK/gnome-desktop.dconf"
say "Backup in $BK (restore: dconf load /org/cinnamon/ < $BK/cinnamon.dconf)"

say "Icon theme (generated from the OpenMono Nerd glyphs)"
if python3 "$D/icons/build-openmono-icons.py"; then
  gsettings set org.cinnamon.desktop.interface icon-theme OpenMono-Icons
else
  warn "icon build failed (needs python3-cairo, the OpenMono Nerd font and papirus-icon-theme)"
fi

say "Menu logo"
mkdir -p "$DATA/openmono-theme/icons"
cp "$D/icons/logos/"*.svg "$DATA/openmono-theme/icons/"
python3 - "$CONF/cinnamon/spices/menu@cinnamon.org" "$DATA/openmono-theme/icons/openmono-mint.svg" "$BK" <<'PY'
import glob, json, os, shutil, sys
d, icon, bk = sys.argv[1:]
for f in glob.glob(d + "/*.json"):
    shutil.copy(f, os.path.join(bk, "menu-" + os.path.basename(f)))
    j = json.load(open(f))
    if "menu-icon" in j:
        j["menu-icon"]["value"] = icon
        json.dump(j, open(f, "w"), indent=4)
PY

say "Volume / brightness OSD extension"
mkdir -p "$DATA/cinnamon/extensions"
cp -r "$D/cinnamon-extensions/openmono-osd@local" "$DATA/cinnamon/extensions/"
python3 - <<'PY'
import ast, subprocess
cur = subprocess.run(["gsettings", "get", "org.cinnamon", "enabled-extensions"], capture_output=True, text=True).stdout
lst = ast.literal_eval(cur.replace("@as ", "").strip() or "[]")
if "openmono-osd@local" not in lst:
    subprocess.run(["gsettings", "set", "org.cinnamon", "enabled-extensions", str(lst + ["openmono-osd@local"])], check=True)
PY

say "Sound theme (Kenney Interface Sounds, CC0)"
mkdir -p "$DATA/sounds/openmono"
cp -r "$D/sounds/theme/." "$DATA/sounds/openmono/"
python3 "$D/sounds/build-openmono-sounds.py" --apply-only >/dev/null

say "Dotted wallpaper"
WP="$DATA/openmono-theme/wallpapers/OpenMono/grid-dots.png"
mkdir -p "$(dirname "$WP")"
python3 "$D/wallpaper/make-openmono-dots.py" "$WP" >/dev/null
gsettings set org.cinnamon.desktop.background picture-uri "file://$WP"
gsettings set org.cinnamon.desktop.background picture-options zoom

if [ "$BRIGHT" = 1 ]; then
  say "Brightness keys: 5 % steps"
  mkdir -p "$DATA/openmono-theme/bin"
  install -m 755 "$D/brightness/brightness-step.sh" "$DATA/openmono-theme/bin/"
  python3 - "$DATA/openmono-theme/bin/brightness-step.sh" <<'PY'
import ast, subprocess, sys
script = sys.argv[1]
def gs(*a): return subprocess.run(["gsettings", *a], capture_output=True, text=True, check=True).stdout.strip()
base = "/org/cinnamon/desktop/keybindings/custom-keybindings"
lst = ast.literal_eval(gs("get", "org.cinnamon.desktop.keybindings", "custom-list").replace("@as ", "") or "[]")
for ident, name, arg, key in (("om-brightness-up", "Brightness +5%", "up", "XF86MonBrightnessUp"),
                              ("om-brightness-down", "Brightness -5%", "down", "XF86MonBrightnessDown")):
    schema = f"org.cinnamon.desktop.keybindings.custom-keybinding:{base}/{ident}/"
    gs("set", schema, "name", name)
    gs("set", schema, "command", f"{script} {arg}")
    gs("set", schema, "binding", f"['{key}']")
    if ident not in lst:
        lst.append(ident)
gs("set", "org.cinnamon.desktop.keybindings", "custom-list", str(lst))
for k in ("screen-brightness-up", "screen-brightness-down"):
    gs("set", "org.cinnamon.desktop.keybindings.media-keys", k, "[]")
PY
fi

if [ "$CLOCK" = 1 ]; then
  say "Panel clock: HH:MM  DD/MM/YY"
  gsettings set org.cinnamon.desktop.interface clock-show-seconds false
  python3 - "$CONF/cinnamon/spices/calendar@cinnamon.org" "$BK" <<'PY'
import glob, json, os, shutil, sys
d, bk = sys.argv[1:]
for f in glob.glob(d + "/*.json"):
    shutil.copy(f, os.path.join(bk, "calendar-" + os.path.basename(f)))
    j = json.load(open(f))
    j["use-custom-format"]["value"] = True
    j["custom-format"]["value"] = "%H:%M  %d/%m/%y"
    j["custom-tooltip-format"]["value"] = "%A, %-d %B %Y  %H:%M"
    json.dump(j, open(f, "w"), indent=4)
PY
fi

if [ "$APPLETS" = 1 ]; then
  say "Restyled applets (existing copies are backed up)"
  mkdir -p "$DATA/cinnamon/applets"
  for a in "$D/applets/"*@*/; do
    n=$(basename "$a")
    [ -d "$DATA/cinnamon/applets/$n" ] && cp -r "$DATA/cinnamon/applets/$n" "$BK/applet-$n"
    mkdir -p "$DATA/cinnamon/applets/$n"
    cp -r "$a." "$DATA/cinnamon/applets/$n/"
  done
  SM="$DATA/cinnamon/applets/sysmonitor@orcus"
  if [ -f "$SM/3.2/graph.js" ]; then
    cp "$SM/3.2/graph.js" "$BK/sysmonitor-graph.js"
    patch -p1 -N -r - -d "$SM" < "$D/applets/sysmonitor-openmono-colors.patch" >/dev/null || warn "sysmonitor already patched or a different version"
    cp "$SM/3.2/applet.js" "$BK/sysmonitor-applet.js"
    patch -p1 -N -r - -d "$SM" < "$D/applets/sysmonitor-panel-size.patch" >/dev/null || warn "sysmonitor ring size already patched or a different version"
  fi
fi

say "Pointer theme"
if python3 "$D/cursors/build-openmono-cursors.py" >/dev/null; then
  gsettings set org.cinnamon.desktop.interface cursor-theme OpenMono-Cursors
  gsettings set org.gnome.desktop.interface cursor-theme OpenMono-Cursors
else
  warn "cursor build failed (needs xcursorgen from x11-apps and python3-cairo)"
fi

say "Done. Reload Cinnamon with Ctrl+Alt+Esc (or log out)."
