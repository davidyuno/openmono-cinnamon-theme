# OpenMono, mac-like layout for Cinnamon

Menu bar on top, Plank dock below, and Mission Control, App Exposé and Launchpad written for Cinnamon.

```bash
./openmono-mac.sh enable    # current desktop is backed up first
./openmono-mac.sh disable   # restores the panel, applets, shortcuts and dock settings it changed
./openmono-mac.sh update    # reinstall code after editing (then reload Cinnamon)
```

Needs `plank` and the OpenMono theme (`../install.sh`). Tested on Linux Mint 22.3, Cinnamon 6.6.

| Action | How |
|---|---|
| Mission Control | `Ctrl+Up`, `F3`, 3 fingers up, bottom-left corner, dock button |
| App Exposé | `Ctrl+Down`, 3 fingers down, app menu → Show All Windows |
| Launchpad | `Super`, `F4`, 4 finger pinch, dock button |
| Show desktop | `Super+D`, 4 finger spread, bottom-right corner |

Inside Mission Control: click a window to focus it, drag it onto a desktop to move it, `+` adds a
desktop, `×` (on hover) removes it, arrows and Enter select, Esc leaves.

Dark / light: `openmono-appearance.sh dark|light|toggle` changes only the look (theme, icons, wallpaper,
dock theme, pointer); panel, applets, shortcuts and dock items stay. The quick settings "Dark Mode"
switch calls it.

Monitors: the menu bar is kept on the primary screen, Plank restarts when the layout changes and every
view is computed per monitor when it opens.

Not done: a global menu (File, Edit… in the bar) needs `appmenu` packages and per-toolkit support.
Touchpad gestures and a physical second monitor have not been tested.

## Control Center

`openmono-control@local` replaces the quick settings applet: Wi-Fi, Bluetooth, Airplane Mode, Focus,
Night Light, Dark Mode, Auto Rotate, Screenshot, Display and Sound sliders (with %), Now Playing, and
detail views for networks, devices and audio outputs. Wi-Fi/Bluetooth status icons come from
`desktop/icons/build-openmono-radio.py`.

## Mac shortcuts (with Kinto)

Cmd+Space Launchpad, Control+Up Mission Control, Control+Down App Expose, Control+Left/Right spaces,
Cmd+H minimize, Cmd+Control+Q lock, Cmd+Shift+3/4 screenshot, Cmd+F3 desktop. Window tiling moves to
Control+Option+arrows.

## Two screens

The other screen gets its own top bar (menu, app name, Control Center, clock; Cinnamon's status icons can only be
in one bar) and a copy of the dock, kept by `openmono-docks.sh` on every monitor change.
