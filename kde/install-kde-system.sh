#!/usr/bin/env bash
# OpenMono for Kubuntu: the parts that need root. Run with sudo.
#
#   sudo ./kde/install-kde-system.sh          packages, login screen (SDDM), pointer and themes for root apps
#   sudo ./kde/install-kde-system.sh --undo   put the login screen back
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "run with sudo: sudo $0 $*"; exit 1; }
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; REPO="$(dirname "$HERE")"
U=${SUDO_USER:?run through sudo, not as root}; H=$(getent passwd "$U" | cut -d: -f6)
BG=/usr/share/backgrounds/openmono/OpenMono-dots.png
SDDM_CONF=/etc/sddm.conf.d/10-openmono.conf
BREEZE=/usr/share/sddm/themes/breeze/theme.conf.user

if [ "${1:-}" = --undo ]; then
  rm -f "$SDDM_CONF" "$BREEZE"; echo "Login screen back to the default."; exit 0
fi

echo "==> packages"
apt-get install -y papirus-icon-theme python3-cairo python3-gi-cairo librsvg2-bin kde-config-gtk-style git curl wget unzip x11-apps >/dev/null

echo "==> themes for root applications"
for t in OpenMono OpenMono-Light; do [ -d "$H/.themes/$t" ] && { rm -rf "/usr/share/themes/$t"; cp -r "$H/.themes/$t" /usr/share/themes/; }; done
for i in OpenMono-Icons OpenMono-Icons-Light; do
  [ -d "$H/.local/share/icons/$i" ] && { rm -rf "/usr/share/icons/$i"; cp -a "$H/.local/share/icons/$i" /usr/share/icons/; chmod -R a+rX "/usr/share/icons/$i"; }
done
[ -d "$H/.icons/OpenMono-Cursors" ] && { rm -rf /usr/share/icons/OpenMono-Cursors; cp -a "$H/.icons/OpenMono-Cursors" /usr/share/icons/; chmod -R a+rX /usr/share/icons/OpenMono-Cursors; }
mkdir -p /usr/local/share/fonts/OpenMono /usr/share/backgrounds/openmono
cp "$H"/.local/share/fonts/OpenMono/* /usr/local/share/fonts/OpenMono/ 2>/dev/null && fc-cache -f /usr/local/share/fonts/OpenMono >/dev/null

echo "==> login screen"
if [ -d /usr/share/sddm/themes/breeze ]; then
  python3 "$REPO/desktop/wallpaper/make-openmono-dots.py" "$BG" >/dev/null && chmod 644 "$BG"
  printf '[General]\ntype=image\nbackground=%s\n' "$BG" > "$BREEZE"       # the Breeze greeter, only the picture changes
  mkdir -p "$(dirname "$SDDM_CONF")"
  printf '[Theme]\nCurrent=breeze\nCursorTheme=OpenMono-Cursors\nFont=OpenMono,10\n' > "$SDDM_CONF"
  echo "SDDM themed (Breeze greeter with the OpenMono background, pointer and font)."
else
  echo "SDDM is not here (a newer Plasma login manager?): login screen left alone."
fi
echo "Done. Undo the login screen with: sudo $0 --undo"
