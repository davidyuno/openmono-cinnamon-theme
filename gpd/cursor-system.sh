#!/usr/bin/env bash
# Puntero OpenMono en lo que necesita root: login, apps como administrador y el predeterminado del sistema.
#   sudo ./gpd/cursor-system.sh          -> aplica
#   sudo ./gpd/cursor-system.sh --undo   -> revierte
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Ejecuta con sudo: sudo $0 $*" >&2; exit 1; }
H=$(getent passwd "${SUDO_USER:?usa sudo}" | cut -d: -f6)
NAME=OpenMono-Cursors
DST=/usr/share/icons/$NAME
SLICK=/etc/lightdm/slick-greeter.conf
GREETER=/usr/local/bin/macos-greeter

if [[ ${1:-} == "--undo" ]]; then
  update-alternatives --remove x-cursor-theme "$DST/cursor.theme" 2>/dev/null || true
  rm -rf "$DST"
  [[ -f $SLICK ]] && sed -i "s/^cursor-theme-name=$NAME/cursor-theme-name=DMZ-Black/" "$SLICK"
  [[ -f $GREETER ]] && sed -i "s/\"$NAME\"/\"DMZ-Black\"/" "$GREETER"
  echo "Revertido."; exit 0
fi

[[ -d $H/.icons/$NAME/cursors ]] || { echo "Falta $H/.icons/$NAME (run desktop/cursors/build-openmono-cursors.py)" >&2; exit 1; }
rm -rf "$DST"; cp -a "$H/.icons/$NAME" "$DST"; chmod -R a+rX "$DST"
update-alternatives --install /usr/share/icons/default/index.theme x-cursor-theme "$DST/cursor.theme" 200
update-alternatives --set x-cursor-theme "$DST/cursor.theme"
[[ -f $SLICK ]] && sed -i "s/^cursor-theme-name=.*/cursor-theme-name=$NAME/" "$SLICK"
if [[ -f $GREETER ]]; then
  sed -i "s/\"DMZ-Black\"/\"$NAME\"/" "$GREETER"
  python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$GREETER"
fi
echo "Listo. Se ve en el login tras cerrar sesion o reiniciar."
