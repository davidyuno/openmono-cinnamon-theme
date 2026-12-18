# OpenMono for KDE Plasma (Kubuntu)

```
sudo ./kde/install-kde-system.sh      packages the builders need, login screen (SDDM), root-level themes
./kde/install-kde.sh                  colours, Plasma theme, icons, pointer, fonts, shortcuts, terminals, VS Code, Firefox
./kde/install-kde.sh --layout         + top bar and centred dock (backup in ~/.local/share/openmono-theme-backup/kde)
./kde/install-kde.sh --undo           restore the panels and settings
```

What is ported: colour schemes (dark and light), a Plasma theme and two global themes (`org.openmono.dark`,
`org.openmono.light`), Konsole, icons, pointer, wallpaper, window buttons on the left, Mission Control and spaces
shortcuts (Control+Up/Down/Left/Right as Kinto delivers them), the Ghostty / VS Code / Firefox / Claude Code themes.

What is not: Cinnamon's applets, the Control Center and Launchpad (Plasma has Overview, KRunner and its own
widgets), the square window frames (Plasma's shapes come from Breeze; only its colours are ours) and the GRUB /
Plymouth pieces in `gpd/`, which are for the GPD's portrait panel.

Tested only in a Plasma 6.6.7 session on Ubuntu 26.04 inside a container (installer, theme switching, panel layout,
shortcut names). Not tested on a real Kubuntu install, on Plasma 5.27, on Wayland, or the SDDM login screen.
