#!/usr/bin/env bash
# One dock per screen. dock1 (primary) is the master: the second dock is a copy of it, refreshed
# every time this runs (monitor plugged or unplugged, dark/light switch). Then Plank restarts.
D=/net/launchpad/plank/docks
C="${XDG_CONFIG_HOME:-$HOME/.config}/plank"
other=$(xrandr --listmonitors | awk 'NR>1 && $2 !~ /\*/ {print $NF; exit}')
if [ -n "$other" ] && [ -d "$C/dock1/launchers" ]; then
  mkdir -p "$C/dock2/launchers"
  rm -f "$C/dock2/launchers"/*.dockitem
  cp "$C/dock1/launchers"/*.dockitem "$C/dock2/launchers/"
  dconf dump "$D/dock1/" | dconf load "$D/dock2/"
  dconf write "$D/dock2/monitor" "'$other'"
  dconf write /net/launchpad/plank/enabled-docks "['dock1', 'dock2']"
else
  dconf write /net/launchpad/plank/enabled-docks "['dock1']"
fi
pkill -x plank; sleep 0.5; setsid -f plank >/dev/null 2>&1
