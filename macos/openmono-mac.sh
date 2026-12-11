#!/usr/bin/env bash
# OpenMono mac-like layout for Cinnamon: menu bar on top, Plank dock below, Mission Control.
#   ./openmono-mac.sh enable    switch to the mac layout (current desktop is backed up first)
#   ./openmono-mac.sh disable   restore exactly what you had before
#   ./openmono-mac.sh update    copy the extension/applets/dock theme again, keeping layout and dock
#   ./openmono-mac.sh save-dock remember the current dock items (enable brings them back)
# Needs: plank, and the OpenMono theme installed. No sudo.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
BK="$DATA/openmono-mac-backup"
CMD="gdbus call --session -d org.Cinnamon -o /org/Cinnamon -m org.Cinnamon.Eval"
PLANK=/net/launchpad/plank/docks/dock1/
say() { printf '\033[32m▸\033[0m %s\n' "$*"; }
command -v plank >/dev/null || { echo "plank is not installed: sudo apt install plank" >&2; exit 1; }

copy_files() {
  mkdir -p "$DATA/cinnamon/extensions" "$DATA/cinnamon/applets" "$DATA/plank/themes" "$DATA/applications"
  rm -rf "$DATA/cinnamon/extensions/openmono-desktop@local"
  cp -r "$HERE/extension/openmono-desktop@local" "$DATA/cinnamon/extensions/"
  for a in openmono-apple@local openmono-appname@local openmono-control@local; do
    rm -rf "$DATA/cinnamon/applets/$a"; cp -r "$HERE/applets/$a" "$DATA/cinnamon/applets/"
  done
  rm -rf "$DATA/plank/themes/OpenMono" "$DATA/plank/themes/OpenMono-Light"; cp -r "$HERE/plank/OpenMono" "$HERE/plank/OpenMono-Light" "$DATA/plank/themes/"
  # dark / light switch used by the quick settings panel
  mkdir -p "$DATA/openmono-theme/bin"
  install -m 755 "$HERE/openmono-appearance.sh" "$DATA/openmono-theme/bin/"
  install -m 755 "$HERE/openmono-shot.sh" "$DATA/openmono-theme/bin/"
  install -m 755 "$HERE/openmono-docks.sh" "$DATA/openmono-theme/bin/"
  # dotted wallpaper in both orientations (the extension picks the right one)
  local wp="$DATA/openmono-theme/wallpapers/OpenMono"
  mkdir -p "$wp"
  python3 "$HERE/../desktop/wallpaper/make-openmono-dots.py" "$wp/grid-dots.png" >/dev/null
  python3 "$HERE/../desktop/wallpaper/make-openmono-dots.py" --portrait "$wp/grid-dots-portrait.png" >/dev/null
  python3 "$HERE/../desktop/wallpaper/make-openmono-dots.py" --light "$wp/grid-dots-light.png" >/dev/null
  python3 "$HERE/../desktop/wallpaper/make-openmono-dots.py" --light --portrait "$wp/grid-dots-light-portrait.png" >/dev/null
  # dock buttons for Launchpad, Mission Control and Downloads
  mkdir -p "$DATA/openmono-theme/icons"
  cp "$HERE/icons/"*.svg "$DATA/openmono-theme/icons/"
  local entry
  for entry in "launchpad:Launchpad:launchpad" "mission:Mission Control:mission"; do
    IFS=: read -r id name fn <<< "$entry"
    printf '[Desktop Entry]\nType=Application\nName=%s\nIcon=%s\nExec=%s global.openmono.%s()\nCategories=Utility;\n' \
      "$name" "om-$id" "$CMD" "$fn" > "$DATA/applications/openmono-$id.desktop"
  done
  printf '[Desktop Entry]\nType=Application\nName=Downloads\nIcon=folder-download\nExec=nemo "%s"\nCategories=Utility;\n' \
    "$HOME/Downloads" > "$DATA/applications/openmono-downloads.desktop"
  # Slack ships StartupWMClass=Slack but its window class is "slack": the dock would show it twice
  if [ -f /usr/share/applications/slack.desktop ] && [ ! -e "$DATA/applications/slack.desktop" ]; then
    sed 's/^StartupWMClass=.*/StartupWMClass=slack\nX-OpenMono-Override=true/' /usr/share/applications/slack.desktop > "$DATA/applications/slack.desktop"
  fi
}

# The dock is the user's: remember it exactly (items and order) and never rebuild over it.
SAVED="$DATA/openmono-mac-dock"
save_dock() {
  local dir="$CONF/plank/dock1/launchers" order
  order=$(dconf read "${PLANK}dock-items")
  [ -d "$dir" ] && [ -n "$order" ] || return 0
  rm -rf "$SAVED"; mkdir -p "$SAVED"
  cp -r "$dir" "$SAVED/launchers"; printf '%s\n' "$order" > "$SAVED/order"
}

dock_items() {
  local dir="$CONF/plank/dock1/launchers"
  if [ -f "$SAVED/order" ]; then            # a dock was saved before: bring it back untouched
    rm -rf "$dir"; mkdir -p "$(dirname "$dir")"; cp -r "$SAVED/launchers" "$dir"
    dconf write "${PLANK}dock-items" "$(cat "$SAVED/order")"
    return 0
  fi
  rm -rf "$dir"; mkdir -p "$dir"
  local order=() f n
  add() { # name, uri
    printf '[PlankDockItemPreferences]\nLauncher=%s\n' "$2" > "$dir/$1.dockitem"; order+=("'$1.dockitem'")
  }
  add_app() { # desktop file name
    for f in "$DATA/applications/$1" /usr/share/applications/"$1" /var/lib/snapd/desktop/applications/"$1" /var/lib/flatpak/exports/share/applications/"$1"; do
      if [ -f "$f" ]; then add "${1%.desktop}" "file://$f"; return 0; fi
    done
    return 0
  }
  # one browser (the default one) and one IDE; running apps show up on their own
  local browser; browser=$(xdg-settings get default-web-browser 2>/dev/null || echo firefox.desktop)
  for n in nemo.desktop openmono-launchpad.desktop openmono-mission.desktop "$browser" \
           com.mitchellh.ghostty.desktop org.gnome.Terminal.desktop slack.desktop code.desktop \
           mintinstall.desktop cinnamon-settings.desktop; do
    add_app "$n"
  done
  add_app openmono-downloads.desktop
  add trash "docklet://trash"
  local IFS=,
  dconf write "${PLANK}dock-items" "[${order[*]}]"
}

plank_settings() {
  dconf write /net/launchpad/plank/enabled-docks "['dock1']"
  dconf write "${PLANK}theme" "'OpenMono'"
  dconf write "${PLANK}position" "'bottom'"
  dconf write "${PLANK}alignment" "'center'"
  dconf write "${PLANK}monitor" "''"            # '' = always the primary screen
  dconf write "${PLANK}icon-size" 40
  dconf write "${PLANK}zoom-enabled" true
  dconf write "${PLANK}zoom-percent" 150
  dconf write "${PLANK}hide-mode" "'intelligent'"
  dconf write "${PLANK}unhide-delay" 0
  dconf write "${PLANK}pressure-reveal" false
  dconf write "${PLANK}show-dock-item" false
  dconf write "${PLANK}lock-items" false
}

backup() {
  [ -f "$BK/cinnamon.dconf" ] && return 0     # keep the very first (original) backup
  mkdir -p "$BK"
  dconf dump /org/cinnamon/ > "$BK/cinnamon.dconf"
  dconf dump /net/launchpad/plank/ > "$BK/plank.dconf"
  [ -d "$CONF/plank" ] && cp -r "$CONF/plank" "$BK/plank-config"
  [ -f "$CONF/autostart/plank.desktop" ] && cp "$CONF/autostart/plank.desktop" "$BK/"
  say "Backup of the current desktop: $BK"
}

restore_keys() { # dconf dump of /org/cinnamon/
  python3 - "$1" <<'PY'
import configparser, subprocess, sys
dump = configparser.ConfigParser(interpolation=None, delimiters=("=",)); dump.optionxform = str
dump.read(sys.argv[1])
keys = [("/", k) for k in ("panels-enabled", "panels-height", "panels-autohide", "panels-show-delay", "panels-hide-delay", "enabled-applets", "enabled-extensions", "hotcorner-layout")]
keys.append(("desktop/wm/preferences", "button-layout"))
keys += [("desktop/keybindings/wm", k) for k in ("switch-to-workspace-up", "switch-to-workspace-left", "switch-to-workspace-right", "push-tile-up", "push-tile-down", "push-tile-left", "push-tile-right", "minimize")]
keys += [("desktop/keybindings/media-keys", k) for k in ("screensaver", "screenshot", "area-screenshot")]
keys += [("gestures", k) for k in ("enabled", "swipe-up-3", "swipe-down-3", "pinch-in-4", "pinch-out-4")]
for section, key in keys:
    path = "/org/cinnamon/" + ("" if section == "/" else section + "/") + key
    if dump.has_option(section, key):
        subprocess.run(["dconf", "write", path, dump.get(section, key)], check=True)
    else:
        subprocess.run(["dconf", "reset", path], check=True)
PY
}

panel_layout() {
  python3 - <<'PY'
import ast, subprocess
def get(*a): return subprocess.run(["gsettings", "get", *a], capture_output=True, text=True, check=True).stdout.strip().replace("@as ", "")
def put(*a): subprocess.run(["gsettings", "set", *a], check=True)
applets = ast.literal_eval(get("org.cinnamon", "enabled-applets"))
by = {a.split(":")[3]: a.split(":")[4] for a in applets if a.startswith("panel1:")}
nxt = int(get("org.cinnamon", "next-applet-id"))
def ident(uuid):
    global nxt
    if uuid not in by:
        by[uuid] = str(nxt); nxt += 1
    return by[uuid]
left = ["openmono-apple@local", "openmono-appname@local"]
# keep whatever status applets the user already has, in this order
wanted = ["sysmonitor@orcus", "tray-collapse@david", "xapp-status@cinnamon.org", "systray@cinnamon.org",
          "removable-drives@cinnamon.org", "keyboard@cinnamon.org", "network@cinnamon.org", "sound@cinnamon.org",
          "power@cinnamon.org", "openmono-control@local", "albert-search@david", "notifications@cinnamon.org",
          "calendar@cinnamon.org"]
always = {"openmono-control@local", "network@cinnamon.org", "sound@cinnamon.org", "power@cinnamon.org", "notifications@cinnamon.org", "calendar@cinnamon.org"}
if "tray-collapse@david" not in by:
    always |= {"xapp-status@cinnamon.org", "systray@cinnamon.org"}
import os
if os.path.isdir(os.path.expanduser("~/.local/share/cinnamon/applets/sysmonitor@orcus")):
    always.add("sysmonitor@orcus")          # CPU / memory rings
right = [u for u in wanted if u in by or u in always]
new = [f"panel1:left:{i}:{u}:{ident(u)}" for i, u in enumerate(left)]
new += [f"panel1:right:{i}:{u}:{ident(u)}" for i, u in enumerate(right)]
put("org.cinnamon", "next-applet-id", str(nxt))
put("org.cinnamon", "panels-enabled", "['1:0:top']")
put("org.cinnamon", "panels-height", "['1:28']")
put("org.cinnamon", "panels-autohide", "['1:true']")
put("org.cinnamon", "panels-show-delay", "['1:0']")
put("org.cinnamon", "panels-hide-delay", "['1:300']")
put("org.cinnamon", "enabled-applets", str(new))
ext = ast.literal_eval(get("org.cinnamon", "enabled-extensions"))
if "openmono-desktop@local" not in ext:
    put("org.cinnamon", "enabled-extensions", str(ext + ["openmono-desktop@local"]))
PY
}

# Second screen: its own bar with what Cinnamon allows twice (menu, app name, Control Center, clock)
second_bar() {
  python3 - <<'PY'
import ast, os, shutil, subprocess
def get(*a): return subprocess.run(["gsettings", "get", *a], capture_output=True, text=True, check=True).stdout.strip().replace("@as ", "")
def put(*a): subprocess.run(["gsettings", "set", *a], check=True)
applets = ast.literal_eval(get("org.cinnamon", "enabled-applets"))
old = {a.split(":")[3]: a.split(":")[4] for a in applets if a.startswith("panel2:")}
first = {a.split(":")[3]: a.split(":")[4] for a in applets if a.startswith("panel1:")}
nxt = int(get("org.cinnamon", "next-applet-id"))
new = [a for a in applets if not a.startswith("panel2:")]
for side, uuids in (("left", ["openmono-apple@local", "openmono-appname@local"]),
                    ("right", ["openmono-control@local", "calendar@cinnamon.org"])):
    for i, u in enumerate(uuids):
        if u not in old:
            old[u] = str(nxt); nxt += 1
            conf = os.path.expanduser(f"~/.config/cinnamon/spices/{u}/")
            if u in first and os.path.exists(conf + first[u] + ".json"):
                shutil.copy(conf + first[u] + ".json", conf + old[u] + ".json")     # same clock format
        new.append(f"panel2:{side}:{i}:{u}:{old[u]}")
primary_panel = [p for p in ast.literal_eval(get("org.cinnamon", "panels-enabled")) if p.startswith("1:")][0]
primary = int(primary_panel.split(":")[1])
put("org.cinnamon", "next-applet-id", str(nxt))
put("org.cinnamon", "enabled-applets", str(new))
put("org.cinnamon", "panels-enabled", str([primary_panel, f"2:{0 if primary else 1}:top"]))
for key, val in (("panels-height", "28"), ("panels-autohide", "true"), ("panels-show-delay", "0"), ("panels-hide-delay", "300")):
    put("org.cinnamon", key, str([f"1:{val}", f"2:{val}"]))
PY
}

# Mac shortcuts as they arrive through Kinto: Cmd = Ctrl, Control = Super, Cmd+Space = Alt+F1
shot_key() { # id name binding argument
  local base=org.cinnamon.desktop.keybindings path=/org/cinnamon/desktop/keybindings/custom-keybindings
  local s="$base.custom-keybinding:$path/$1/"
  gsettings set "$s" name "$2"; gsettings set "$s" binding "['$3']"
  gsettings set "$s" command "$DATA/openmono-theme/bin/openmono-shot.sh$4"
  python3 - "$1" <<'PY'
import ast, subprocess, sys
get = subprocess.run(["gsettings", "get", "org.cinnamon.desktop.keybindings", "custom-list"], capture_output=True, text=True, check=True).stdout
names = ast.literal_eval(get.replace("@as ", ""))
if sys.argv[1] not in names:
    subprocess.run(["gsettings", "set", "org.cinnamon.desktop.keybindings", "custom-list", str(names + [sys.argv[1]])], check=True)
PY
}

mac_keys() {
  local wm=org.cinnamon.desktop.keybindings.wm media=org.cinnamon.desktop.keybindings.media-keys
  gsettings set $wm switch-to-workspace-up "['<Control><Alt>Up']"          # frees Alt+F1 for Launchpad
  gsettings set $wm switch-to-workspace-left "['<Control><Alt>Left', '<Super>Left']"
  gsettings set $wm switch-to-workspace-right "['<Control><Alt>Right', '<Super>Right']"
  gsettings set $wm push-tile-up "['<Super><Alt>Up']"
  gsettings set $wm push-tile-down "['<Super><Alt>Down']"
  gsettings set $wm push-tile-left "['<Super><Alt>Left']"
  gsettings set $wm push-tile-right "['<Super><Alt>Right']"
  gsettings set $wm minimize "['<Super>h']"                                # Cmd+H
  gsettings set $media screensaver "['<Control><Alt>l', '<Primary><Super>q', 'XF86ScreenSaver', 'XF86PowerOff']"
  gsettings set $media screenshot "['Print']"
  gsettings set $media area-screenshot "[]"
  shot_key om-shot      'Screenshot'      '<Primary><Shift>numbersign' ""      # Cmd+Shift+3
  shot_key om-shot-area 'Area screenshot' '<Primary><Shift>dollar'     " area" # Cmd+Shift+4
}

shortcuts() {
  mac_keys
  # top-left corner stays free (system menu); bottom-left: Mission Control, bottom-right: desktop
  gsettings set org.cinnamon hotcorner-layout "['expo:false:0', 'scale:false:0', '$CMD global.openmono.mission():true:150', '$CMD global.openmono.showDesktop():true:150']"
  gsettings set org.cinnamon.gestures enabled true
  gsettings set org.cinnamon.gestures swipe-up-3 "EXEC::$CMD global.openmono.mission()::end"
  gsettings set org.cinnamon.gestures swipe-down-3 "EXEC::$CMD global.openmono.appExpose()::end"
  gsettings set org.cinnamon.gestures pinch-in-4 "EXEC::$CMD global.openmono.launchpad()::end"
  gsettings set org.cinnamon.gestures pinch-out-4 "EXEC::$CMD global.openmono.showDesktop()::end"
  gsettings set org.cinnamon.desktop.wm.preferences button-layout "close,minimize,maximize:"
}

start_plank() {
  mkdir -p "$CONF/autostart"
  printf '[Desktop Entry]\nType=Application\nName=Plank\nExec=plank\nX-GNOME-Autostart-enabled=true\nOnlyShowIn=X-Cinnamon;\n' > "$CONF/autostart/plank.desktop"
  pkill -x plank || true
  sleep 0.5
  setsid -f plank >/dev/null 2>&1
}

case "${1:-}" in
  enable)
    [ -f "$BK/cinnamon.dconf" ] && save_dock     # already in mac mode: keep the dock as it is now
    backup
    say "Extension, applets and dock theme"; copy_files
    say "Dock"; pkill -x plank || true; sleep 0.5; dock_items; plank_settings
    say "Menu bar"; panel_layout; second_bar
    say "Shortcuts, hot corners and gestures"; shortcuts
    start_plank
    "$DATA/openmono-theme/bin/openmono-docks.sh"      # second screen, if there is one
    say "Done. Reload Cinnamon (Ctrl+Alt+Esc) if something looks stale." ;;
  update)
    copy_files; save_dock; say "Updated (the dock was left as it is). Reload Cinnamon to load new code."
    mac_keys
    second_bar
    ;;
  save-dock)
    save_dock; say "Dock saved in $SAVED" ;;
  disable)
    [ -f "$BK/cinnamon.dconf" ] || { echo "no backup in $BK" >&2; exit 1; }
    save_dock; pkill -x plank || true
    rm -f "$CONF/autostart/plank.desktop" "$DATA/applications/openmono-launchpad.desktop" "$DATA/applications/openmono-mission.desktop" "$DATA/applications/openmono-downloads.desktop"
    grep -qs X-OpenMono-Override "$DATA/applications/slack.desktop" && rm -f "$DATA/applications/slack.desktop"
    [ -f "$BK/plank.desktop" ] && cp "$BK/plank.desktop" "$CONF/autostart/"
    restore_keys "$BK/cinnamon.dconf"       # only what enable changed; your other settings stay
    dconf reset -f /net/launchpad/plank/ ; dconf load /net/launchpad/plank/ < "$BK/plank.dconf"
    if [ -d "$BK/plank-config" ]; then rm -rf "$CONF/plank"; cp -r "$BK/plank-config" "$CONF/plank"; fi
    mv "$BK" "$BK.restored-$(date +%Y%m%d-%H%M%S)"
    say "Previous desktop restored. Reload Cinnamon (Ctrl+Alt+Esc)." ;;
  *) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
