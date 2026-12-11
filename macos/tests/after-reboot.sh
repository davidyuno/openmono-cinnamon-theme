#!/usr/bin/env bash
# Runs once at the first login after install-all.sh: checks, writes ~/openmono-check.txt, removes itself.
here=$(dirname "$(readlink -f "$0")")
rm -f "$HOME/.config/autostart/openmono-check.desktop"
sleep 30
{ date; "$here/test_desktop.sh" --static; echo "--- Kinto"; python3 "$here/test_kinto.py" | grep -E "FAIL|failed"; } > "$HOME/openmono-check.txt" 2>&1
n=$(grep -c '^FAIL' "$HOME/openmono-check.txt")
notify-send -i dialog-information "OpenMono after reboot" "$([ "$n" = 0 ] && echo 'Everything is in place' || echo "$n checks failed") - see openmono-check.txt"
