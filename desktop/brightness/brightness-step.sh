#!/usr/bin/env bash
# Brillo de pantalla en saltos de 5 % exactos (el paso nativo de csd-power es ~4.8 % y no se puede configurar).
# Uso: brightness-step.sh up|down   (lo llaman las teclas XF86MonBrightnessUp/Down como atajos personalizados)
D=org.cinnamon.SettingsDaemon.Power; O=/org/cinnamon/SettingsDaemon/Power; I=org.cinnamon.SettingsDaemon.Power.Screen
num() { sed -E 's/.*uint32 ([0-9]+).*/\1/'; }   # extrae el valor, no el '32' de 'uint32'
cur=$(timeout 3 gdbus call --session -d $D -o $O -m $I.GetPercentage | num)
[ -z "$cur" ] && exit 1
# GetPercentage redondea hacia abajo (35 se lee 34): un valor a +-1 de un multiplo de 5 cuenta como "en la rejilla"
r=$(( cur % 5 ))
if   [ $r -le 1 ]; then base=$(( cur - r )); on=1
elif [ $r -ge 4 ]; then base=$(( cur + 5 - r )); on=1
else base=$(( cur - r )); on=0; fi
if [ "${1:-up}" = up ]; then new=$(( base + 5 )); else
  if [ $on -eq 1 ]; then new=$(( base - 5 )); else new=$base; fi
fi
[ $new -gt 100 ] && new=100
[ $new -lt 5 ] && new=5            # nunca pantalla negra
res=$(timeout 3 gdbus call --session -d $D -o $O -m $I.SetPercentage "uint32 $new" | num)
timeout 3 gdbus call --session -d org.Cinnamon -o /org/Cinnamon -m org.Cinnamon.ShowOSD \
  "{'icon': <'display-brightness-symbolic'>, 'level': <${res:-$new}>}" >/dev/null 2>&1
echo "${res:-$new}"
