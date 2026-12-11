#!/usr/bin/env python3
"""OpenMono-Icons-Light: the same icons with dark marks on white tiles, for the light appearance."""
import os, re, shutil
SRC = os.path.expanduser("~/.local/share/icons/OpenMono-Icons")
OUT = SRC + "-Light"
SWAP = {"#eeeeee": "#161616", "#161616": "#ffffff", "#0c0c0c": "#ffffff", "#4b4b4b": "#d2d2d2", "#6b8fff": "#3b5cf6", "#aeaeae": "#5c5c5c"}
RX = re.compile("|".join(SWAP))
def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SRC, OUT, symlinks=True)
    n = 0
    for root, _, files in os.walk(OUT):
        for f in files:
            p = os.path.join(root, f)
            if f.endswith(".svg") and not os.path.islink(p):
                s = open(p).read()
                open(p, "w").write(RX.sub(lambda m: SWAP[m.group(0)], s)); n += 1
    t = open(OUT + "/index.theme").read()
    t = t.replace("Name=OpenMono-Icons", "Name=OpenMono-Icons-Light").replace("Inherits=Papirus-Dark,breeze-dark,hicolor", "Inherits=Papirus-Light,Papirus,breeze,hicolor")
    open(OUT + "/index.theme", "w").write(t)
    print("OpenMono-Icons-Light:", n, "icons")
if __name__ == "__main__":
    main()
