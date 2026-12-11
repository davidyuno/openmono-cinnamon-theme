#!/usr/bin/env bash
# OpenMono, everything in one command.
#
#   ./install-all.sh              new computer: user pieces, then the system ones (asks for sudo)
#   sudo ./install-all.sh --system   only what needs root, then offers to reboot
#
# After the reboot a one-off check runs and writes ~/openmono-check.txt.
set -uo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
FAILED=()
step() { local name=$1; shift; printf '\n\033[34m==>\033[0m %s\n' "$name"; if ! "$@"; then printf '\033[31m!! failed: %s\033[0m\n' "$name"; FAILED+=("$name"); fi; }
ask()  { local r; read -r -p "$1 " r; [[ ${r:-$2} =~ ^[SsYy] ]]; }

# ------------------------------------------------------------------ user part
if [ "${1:-}" != --system ]; then
  [ "$EUID" -ne 0 ] || { echo "run as your user, without sudo (or use --system)"; exit 1; }
  step "theme and fonts"        "$HERE/install.sh"
  step "icons, sounds, applets" "$HERE/install-desktop.sh" --all
  step "app icons"              python3 "$HERE/desktop/icons/build-openmono-icons.py"
  step "pointer"                python3 "$HERE/desktop/cursors/build-openmono-cursors.py"
  step "mac layout"             "$HERE/macos/openmono-mac.sh" enable
  step "terminal"               "$HERE/desktop/terminal/install-terminal.sh"
  command -v code >/dev/null    && step "VS Code" python3 "$HERE/desktop/vscode/build-vscode-theme.py"
  command -v firefox >/dev/null && step "Firefox" "$HERE/desktop/firefox/install-firefox-theme.sh"
  [ ${#FAILED[@]} -eq 0 ] || printf '\nFailed: %s\n' "${FAILED[*]}"
  exec sudo "$HERE/install-all.sh" --system
fi

# ------------------------------------------------------------------ system part
[ "$EUID" -eq 0 ] || { echo "run with sudo: sudo $0 --system"; exit 1; }
USER_NAME=${SUDO_USER:?run through sudo, not as root}
H=$(getent passwd "$USER_NAME" | cut -d: -f6)

gtk_and_icons() {   # login screen and root apps cannot read the home folder
  local t i
  for t in OpenMono OpenMono-Light; do [ -d "$H/.themes/$t" ] && { rm -rf "/usr/share/themes/$t"; cp -r "$H/.themes/$t" /usr/share/themes/; }; done
  for i in OpenMono-Icons OpenMono-Icons-Light; do
    [ -d "$H/.local/share/icons/$i" ] && { rm -rf "/usr/share/icons/$i"; cp -a "$H/.local/share/icons/$i" /usr/share/icons/; chmod -R a+rX "/usr/share/icons/$i"; }
  done
  local c=/etc/lightdm/slick-greeter.conf
  [ ! -f "$c" ] || sed -i 's/^icon-theme-name=.*/icon-theme-name=OpenMono-Icons/' "$c"
}
portrait_panel() { grep -qs '^1080x1920' /sys/class/drm/card*-DSI-*/modes; }

if [ -x /usr/local/bin/macos-greeter ] || [ -x /usr/local/bin/openmono-greeter ]; then
  echo "==> login screen already themed, kept"
else
  step "login screen" "$HERE/gpd/install-system.sh" --greeter
fi
step "themes and icons for login" gtk_and_icons
step "pointer (login, root apps)" "$HERE/gpd/cursor-system.sh"
step "lock screen"                "$HERE/gpd/install-system.sh" --lockscreen
if portrait_panel; then
  if grep -qs 'openmono' /etc/default/grub; then echo "==> GRUB menu already themed"; else step "GRUB menu" "$HERE/gpd/install-system.sh" --grub; fi
fi
if readlink -f /usr/share/plymouth/themes/default.plymouth | grep -q openmono; then echo "==> boot animation already themed"
else step "boot animation" "$HERE/gpd/install-system.sh" --plymouth; fi
if [ -f /etc/xkeysnail/kinto.py ]; then
  step "Kinto: Ghostty is a terminal" "$HERE/macos/kinto-ghostty.sh"
  step "Kinto: hotplug, no key log"   "$HERE/macos/kinto-hotplug.sh"
fi
# personal cleanup list, only where it exists (it asks before removing anything)
[ -x "$H/scripts/remove-extra-apps.sh" ] && step "extra terminals and IDEs" "$H/scripts/remove-extra-apps.sh"
echo
if ask "Delete the old system logs? They still hold the keys typed before the Kinto fix (this removes ALL log history) [y/N]" n; then
  step "old logs" sh -c 'journalctl --rotate && journalctl --vacuum-time=1s'
fi

step "check after reboot" sudo -u "$USER_NAME" sh -c "mkdir -p '$H/.config/autostart' && printf '[Desktop Entry]\nType=Application\nName=OpenMono check\nExec=%s\n' '$HERE/macos/tests/after-reboot.sh' > '$H/.config/autostart/openmono-check.desktop'"

echo
if [ ${#FAILED[@]} -gt 0 ]; then
  printf '\033[31mThese steps failed, so I will not reboot:\033[0m %s\n' "${FAILED[*]}"; exit 1
fi
echo "All done."
if ask "Reboot now? Save your work first. [Y/n]" y; then systemctl reboot; else echo "Reboot when you can."; fi
