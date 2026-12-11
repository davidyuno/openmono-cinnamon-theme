#!/usr/bin/env bash
# OpenMono system pieces (root). Written for a GPD MicroPC 2 on Linux Mint 22.3.
#
#   sudo ./gpd/install-system.sh --greeter      LightDM login screen (falls back to slick-greeter)
#   sudo ./gpd/install-system.sh --grub         GRUB "cards" menu: ONLY for portrait-native 1080x1920 panels
#   sudo ./gpd/install-system.sh --plymouth     boot / shutdown spinner
#   sudo ./gpd/install-system.sh --lockscreen   let the wallpaper show on the lock screen (70 % shade -> 12 %)
#   sudo ./gpd/install-system.sh --all          everything
#   sudo ./gpd/install-system.sh --undo         revert what this script installed
#
# Run install.sh (and preferably install-desktop.sh) as your user first.
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "run with sudo" >&2; exit 1; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_HOME=$(getent passwd "${SUDO_USER:?run through sudo, not as root directly}" | cut -d: -f6)

BG=/usr/share/backgrounds/openmono/OpenMono-dots.png
GREETER=/usr/local/bin/openmono-greeter
XGREETER=/usr/share/xgreeters/openmono-greeter.desktop
LDCONF=/etc/lightdm/lightdm.conf.d/90-openmono-greeter.conf
GRUB_DIR=/usr/share/grub/themes/openmono-grub-cards
GRUB_DEF=/etc/default/grub
PLY=/usr/share/plymouth/themes/openmono-spinner
SHADE=/usr/share/cinnamon-screensaver/monitorView.py
say() { printf '==> %s\n' "$*"; }

install_greeter() {
  say "LightDM greeter"
  python3 -c 'import gi; gi.require_version("LightDM","1")' || { echo "needs gir1.2-lightdm-1" >&2; exit 1; }
  mkdir -p /usr/local/share/fonts/OpenMono "$(dirname "$BG")"
  cp "$USER_HOME"/.local/share/fonts/OpenMono/* /usr/local/share/fonts/OpenMono/
  chmod 644 /usr/local/share/fonts/OpenMono/*
  fc-cache -f /usr/local/share/fonts/OpenMono >/dev/null
  python3 "$HERE/../desktop/wallpaper/make-openmono-dots.py" "$BG" >/dev/null
  chmod 644 "$BG"
  if [ -d "$USER_HOME/.icons/OpenMono-Cursors" ]; then rm -rf /usr/share/icons/OpenMono-Cursors; cp -a "$USER_HOME/.icons/OpenMono-Cursors" /usr/share/icons/; chmod -R a+rX /usr/share/icons/OpenMono-Cursors; fi
  install -m 755 "$HERE/greeter/openmono-greeter.py" "$GREETER"
  printf '#!/bin/sh\n# falls back to slick-greeter if the OpenMono greeter fails\n%s || exec /usr/sbin/slick-greeter\n' "$GREETER" > "$GREETER-session"
  chmod 755 "$GREETER-session"
  printf '[Desktop Entry]\nName=OpenMono Greeter\nExec=%s\nType=Application\n' "$GREETER-session" > "$XGREETER"
  mkdir -p "$(dirname "$LDCONF")"
  printf '[Seat:*]\ngreeter-session=openmono-greeter\n' > "$LDCONF"
}

install_grub() {
  say "GRUB theme (portrait framebuffer)"
  cp -n "$GRUB_DEF" "$GRUB_DEF.bak-openmono"
  rm -rf "$GRUB_DIR"; mkdir -p "$GRUB_DIR"
  cp -r "$HERE/grub/cards/." "$GRUB_DIR/"
  chmod -R a+rX "$GRUB_DIR"
  for kv in "GRUB_THEME=\"$GRUB_DIR/theme.txt\"" "GRUB_GFXMODE=1080x1920,auto"; do
    k=${kv%%=*}
    if grep -q "^$k=" "$GRUB_DEF"; then sed -i "s|^$k=.*|$kv|" "$GRUB_DEF"; else echo "$kv" >> "$GRUB_DEF"; fi
  done
  update-grub
}

install_plymouth() {
  say "Plymouth boot / shutdown theme"
  rm -rf "$PLY"
  cp -r "$HERE/plymouth/openmono-spinner" "$PLY"
  chmod -R a+rX "$PLY"
  update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth "$PLY/openmono-spinner.plymouth" 400
  update-alternatives --set default.plymouth "$PLY/openmono-spinner.plymouth"
  update-initramfs -u -k all
}

install_lockscreen() {
  say "Lock screen shade (cinnamon-screensaver; a package update reverts it)"
  cp -n "$SHADE" "$SHADE.openmono.bak"
  sed -i 's/cr.set_source_rgba(0.0, 0.0, 0.0, 0.7)/cr.set_source_rgba(0.0, 0.0, 0.0, 0.12)/' "$SHADE"
}

undo() {
  say "Reverting"
  rm -f "$LDCONF" "$XGREETER" "$GREETER" "$GREETER-session"
  rm -rf /usr/share/icons/OpenMono-Cursors
  if [ -f "$GRUB_DEF.bak-openmono" ]; then cp "$GRUB_DEF.bak-openmono" "$GRUB_DEF"; rm -rf "$GRUB_DIR"; update-grub; fi
  if [ -d "$PLY" ]; then
    update-alternatives --remove default.plymouth "$PLY/openmono-spinner.plymouth" || true
    update-alternatives --auto default.plymouth || true
    rm -rf "$PLY"; update-initramfs -u -k all
  fi
  [ -f "$SHADE.openmono.bak" ] && cp "$SHADE.openmono.bak" "$SHADE"
  echo "Done."
}

[ $# -gt 0 ] || { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
for a in "$@"; do
  case "$a" in
    --greeter) install_greeter ;;
    --grub) install_grub ;;
    --plymouth) install_plymouth ;;
    --lockscreen) install_lockscreen ;;
    --all) install_greeter; install_grub; install_plymouth; install_lockscreen ;;
    --undo) undo ;;
    *) echo "unknown option: $a" >&2; exit 1 ;;
  esac
done
echo "OK. Reboot to see boot and login changes."
