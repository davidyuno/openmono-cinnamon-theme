#!/usr/bin/env bash
# Behaviour test of the mac layout on the running desktop. It presses keys for about 40 s:
# do not type meanwhile. Destructive keys are only sent when the focused window is the test one.
pass=0; fail=0
ok()   { pass=$((pass+1)); printf 'PASS  %s\n' "$1"; }
bad()  { fail=$((fail+1)); printf 'FAIL  %s  (%s)\n' "$1" "${2:-}"; }
check(){ if [ "$2" = "$3" ]; then ok "$1"; else bad "$1" "got '$2', wanted '$3'"; fi; }
E()    { timeout 8 gdbus call --session -d org.Cinnamon -o /org/Cinnamon -m org.Cinnamon.Eval "$1" | sed -E "s/^\(true, '\"?//; s/\"?'\)$//"; }
k()    { xdotool key --clearmodifiers "$1"; sleep 1; }
mode() { E 'global.openmono.state()'; }   # "closed" or "<mode>:..." 
ws()   { E 'global.workspace_manager.get_active_workspace_index()'; }
A='imports.ui.appletManager.getRunningInstancesForUuid("openmono-control@local")[0]'
focused() { xdotool getactivewindow getwindowname 2>/dev/null; }
ghosts()  { wmctrl -lx | awk '/com\.mitchellh\.ghostty/ {print $1}' | sort; }
ERR='imports.ui.main._errorLogStack.filter(e=>e.category=="error").length'
errors0=$(E "$ERR")
start_window=$(xdotool getactivewindow 2>/dev/null); start_ws=$(ws)

echo "--- pieces"
check "xkeysnail running"        "$(systemctl is-active xkeysnail)" active
check "Plank dock running"       "$(pgrep -xc plank)" 1
check "desktop extension loaded" "$(E 'typeof global.openmono.mission')" function
for u in openmono-apple@local openmono-appname@local openmono-control@local sysmonitor@orcus notifications@cinnamon.org; do
  check "applet $u" "$(E "imports.ui.appletManager.getRunningInstancesForUuid(\"$u\").length > 0")" true
done
for i in empty-notif-symbolic normal-notif-symbolic blueman-active-symbolic network-wireless-signal-excellent-symbolic om-control-center-symbolic om-launchpad; do
  check "icon $i comes from OpenMono" "$(E "var i=imports.gi.Gtk.IconTheme.get_default().lookup_icon(\"$i\",32,0); i && i.get_filename().indexOf(\"OpenMono\")>0")" true
done

if [ "${1:-}" = --static ]; then     # no keys are pressed
  echo "passed: $pass  failed: $fail"; [ $fail -eq 0 ]; exit
fi

echo "--- shortcuts (as they arrive from Kinto)"
for t in "super+Up:mission:Mission Control" "super+Down:app:App Expose" "alt+F1:launchpad:Launchpad (Cmd+Space)" "F4:launchpad:Launchpad (F4)"; do
  IFS=: read -r key want name <<<"$t"
  k "$key"; got=$(mode); case "$got" in "$want"*) ok "$name opens";; *) bad "$name opens" "mode=$got";; esac
  k Escape; check "$name closes with Esc" "$(mode)" closed
done
k Super_L; check "tapping Control alone does nothing" "$(mode)" closed
added=0; if [ "$(E 'global.workspace_manager.n_workspaces')" -lt 2 ]; then E 'global.workspace_manager.append_new_workspace(false, global.get_current_time()); 1' >/dev/null; added=1; sleep 1; fi
a=$(ws); k super+Right; b=$(ws); k super+Left; check "Control+Right changes space" "$b" "$((a+1))"; check "Control+Left goes back" "$(ws)" "$a"
[ $added = 1 ] && E 'global.workspace_manager.remove_workspace(global.workspace_manager.get_workspace_by_index(global.workspace_manager.n_workspaces - 1), global.get_current_time()); 1' >/dev/null

echo "--- window keys"
python3 - >/dev/null 2>&1 <<'PY' & zp=$!
import gi; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk
w = Gtk.Window(title='om-test'); w.set_default_size(300, 200); w.connect('destroy', Gtk.main_quit); w.show_all(); Gtk.main()
PY
sleep 2
if [ "$(focused)" = om-test ]; then
  id=$(xdotool getactivewindow)
  k super+h; check "Cmd+H minimizes" "$(xprop -id "$id" _NET_WM_STATE | grep -c HIDDEN)" 1
  wmctrl -i -a "$id"; sleep 1
  before=$(ghosts); k ctrl+t; check "Cmd+T no longer opens a terminal" "$(ghosts)" "$before"
  if [ "$(focused)" = om-test ]; then
    k alt+F4; if kill -0 $zp 2>/dev/null; then bad "Cmd+Q closes the window"; else ok "Cmd+Q closes the window"; fi
  else bad "Cmd+Q closes the window" "test window lost focus, key not sent"; fi
else bad "test window focused" "$(focused)"; fi
kill $zp 2>/dev/null

before=$(ghosts); k ctrl+alt+t; sleep 3; new=$(comm -13 <(echo "$before") <(ghosts))
if [ -n "$new" ]; then ok "Cmd+Option+T opens a terminal"; for w in $new; do wmctrl -i -c "$w"; done; else bad "Cmd+Option+T opens a terminal"; fi
sleep 1

pics=$(xdg-user-dir PICTURES); before=$(ls "$pics" | sort)
k ctrl+shift+3; sleep 2; new=$(comm -13 <(echo "$before") <(ls "$pics" | sort))
if [ -n "$new" ]; then ok "Cmd+Shift+3 saves a screenshot"; while read -r f; do rm -f -- "$pics/$f"; done <<<"$new"; else bad "Cmd+Shift+3 saves a screenshot"; fi

echo "--- Control Center"
E "$A.menu.open(); 1" >/dev/null; sleep 2; check "panel opens" "$(E "$A.menu.isOpen")" true
v0=$(pactl get-sink-volume @DEFAULT_SINK@ | grep -oE '[0-9]+%' | head -1)
E "$A.volume.set(0.4); $A.setVolume(0.4); 1" >/dev/null; sleep 1
check "volume slider sets 40%" "$(pactl get-sink-volume @DEFAULT_SINK@ | grep -oE '[0-9]+%' | head -1)" 40%
check "volume slider shows 40%" "$(E "$A.volume.pct.text")" 40%
pactl set-sink-volume @DEFAULT_SINK@ "$v0"
b0=$(E "Math.round($A.state.bright*100)")
E "$A.brightness.set(0.5); $A.setBrightness(0.5); 1" >/dev/null; sleep 1
check "brightness slider shows 50%" "$(E "$A.brightness.pct.text")" 50%
E "$A.setBrightness($b0/100); 1" >/dev/null; sleep 1
for p in wifi bluetooth sound; do
  E "$A.go(\"$p\"); 1" >/dev/null; sleep 4
  n=$(E "($A.items||[]).length"); if [ "${n:-0}" -gt 0 ] 2>/dev/null; then ok "$p list has $n entries"; else bad "$p list" "empty"; fi
done
E "$A.page=\"main\"; $A.menu.close(); 1" >/dev/null; sleep 1
check "panel closes" "$(E "$A.menu.isOpen")" false

echo "--- dark / light"
look=$HOME/.local/share/openmono-theme/bin/openmono-appearance.sh
was=$("$look" status)
for m in light dark; do
  "$look" $m >/dev/null 2>&1; sleep 4
  check "$m mode theme" "$(gsettings get org.cinnamon.desktop.interface gtk-theme)" "'OpenMono$([ $m = light ] && echo -Light)'"
done
[ "$was" = light ] && "$look" light >/dev/null 2>&1

wmctrl -s "$start_ws"; [ -n "$start_window" ] && wmctrl -i -a "$(printf 0x%x "$start_window")" 2>/dev/null
check "no new Cinnamon errors" "$(E "$ERR")" "$errors0"
echo "passed: $pass  failed: $fail"
[ $fail -eq 0 ]
