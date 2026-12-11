# OpenMono: ls/eza colours use the terminal palette, so they follow dark and light.
# folders blue bold, programs green, links cyan, metadata dimmed
export EZA_COLORS="reset:di=1;34:ex=32:ln=36:or=31:*.md=1;37:ur=37:uw=37:ux=32:ue=32:gr=90:gw=90:gx=90:tr=90:tw=90:tx=90:sn=37:sb=90:uu=90:gu=90:da=90:hd=4;90"
export LS_COLORS="di=1;34:ex=32:ln=36:or=31:*.zip=33:*.gz=33:*.png=35:*.jpg=35:*.svg=35"
if command -v eza >/dev/null; then
  alias ls='eza --icons=auto --group-directories-first'
  alias ll='eza -l --icons=auto --git --group-directories-first'
  alias la='eza -la --icons=auto --git --group-directories-first'
  alias lt='eza --tree --level=2 --icons=auto'
fi
