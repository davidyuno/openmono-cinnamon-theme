#!/usr/bin/env bash
# OpenMono colours and font on the default GNOME Terminal profile. Usage: gnome-terminal-colors.sh dark|light
here=$(dirname "$(readlink -f "$0")")
theme="$here/ghostty/openmono"; [ "${1:-dark}" = light ] && theme="$here/ghostty/openmono-light"
id=$(gsettings get org.gnome.Terminal.ProfilesList default 2>/dev/null | tr -d "'") || exit 0
[ -n "$id" ] || exit 0
P="org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$id/"
val() { sed -n "s/^$1 = //p" "$theme"; }
pal=$(sed -n 's/^palette = [0-9]*=\(.*\)$/'\''\1'\''/p' "$theme" | paste -sd,)
gsettings set "$P" use-theme-colors false
gsettings set "$P" background-color "$(val background)"
gsettings set "$P" foreground-color "$(val foreground)"
gsettings set "$P" cursor-colors-set true
gsettings set "$P" cursor-background-color "$(val cursor-color)"
gsettings set "$P" cursor-foreground-color "$(val background)"
gsettings set "$P" bold-is-bright false
gsettings set "$P" palette "[$pal]"
gsettings set "$P" use-system-font false
gsettings set "$P" font 'OpenMono Nerd 12'
