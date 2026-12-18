#!/usr/bin/env python3
"""OpenMono for KDE Plasma 5.27 and 6: colour schemes, Plasma theme, look-and-feel packages, Konsole.

Writes into ~/.local/share (or the folder given as first argument), from the same palette as the Cinnamon theme.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build  # noqa: E402  (the palette lives in build.py)

OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.expanduser("~/.local/share")
MODES = {"dark": ("OpenMono", "openmono", "org.openmono.dark", "OpenMono dark"),
         "light": ("OpenMonoLight", "openmono-light", "org.openmono.light", "OpenMono light")}

def rgb(h):
    return ",".join(str(int(h.lstrip("#")[i:i + 2], 16)) for i in (0, 2, 4))

def sections(p):
    """KDE colour sets from the OpenMono palette."""
    def block(bg, alt, fg, deco=None):
        return {"BackgroundAlternate": alt, "BackgroundNormal": bg, "DecorationFocus": p["accent"],
                "DecorationHover": p["accent"], "ForegroundActive": p["accent"], "ForegroundInactive": p["weak"],
                "ForegroundLink": p["accent"], "ForegroundNegative": p["red"], "ForegroundNeutral": p["yellow"],
                "ForegroundNormal": fg, "ForegroundPositive": p["green"], "ForegroundVisited": p["purple"]}
    return {
        "Colors:Button": block(p["surface"], p["hover"], p["fg"]),
        "Colors:Complementary": block(p["bg"], p["surface"], p["fg"]),
        "Colors:Header": block(p["surface"], p["hover"], p["fg"]),
        "Colors:Selection": {**block(p["accent"], p["accent_hover"], p["accent_fg"]), "ForegroundInactive": p["accent_fg"],
                             "ForegroundActive": p["accent_fg"], "ForegroundLink": p["accent_fg"], "ForegroundVisited": p["accent_fg"],
                             "ForegroundNegative": p["accent_fg"], "ForegroundNeutral": p["accent_fg"], "ForegroundPositive": p["accent_fg"]},
        "Colors:Tooltip": block(p["tooltip_bg"], p["hover"], p["tooltip_fg"]),
        "Colors:View": block(p["base"], p["surface"], p["fg"]),
        "Colors:Window": block(p["bg"], p["surface"], p["fg"]),
    }

def ini(data):
    return "".join(f"[{s}]\n" + "".join(f"{k}={v}\n" for k, v in kv.items()) + "\n" for s, kv in data.items())

def colors(p, name, with_wm):
    data = {s: {k: rgb(v) for k, v in kv.items()} for s, kv in sections(p).items()}
    data["ColorEffects:Disabled"] = {"Color": rgb(p["weak"]), "ColorAmount": "0", "ColorEffect": "0", "ContrastAmount": "0.65",
                                     "ContrastEffect": "1", "IntensityAmount": "0.1", "IntensityEffect": "2"}
    data["ColorEffects:Inactive"] = {"ChangeSelectionColor": "true", "Color": rgb(p["weak"]), "ColorAmount": "0.025",
                                     "ColorEffect": "2", "ContrastAmount": "0.1", "ContrastEffect": "2", "Enable": "false",
                                     "IntensityAmount": "0", "IntensityEffect": "0"}
    if with_wm:
        data["General"] = {"ColorScheme": name, "Name": name, "shadeSortColumn": "true"}
        data["KDE"] = {"contrast": "4"}
        data["WM"] = {"activeBackground": rgb(p["bg"]), "activeBlend": rgb(p["fg"]), "activeForeground": rgb(p["fg"]),
                      "inactiveBackground": rgb(p["bg"]), "inactiveBlend": rgb(p["weak"]), "inactiveForeground": rgb(p["weak"])}
    return ini(data)

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)

def konsole(mode):
    """Konsole scheme from the same palette the terminals use"""
    theme = {}
    for line in open(os.path.join(os.path.dirname(HERE), "desktop/terminal/ghostty", "openmono" if mode == "dark" else "openmono-light")):
        k, _, v = line.strip().partition(" = ")
        if k == "palette":
            i, _, c = v.partition("=")
            theme[int(i)] = c
        elif k:
            theme[k] = v
    out = [("Background", theme["background"]), ("BackgroundIntense", theme["background"]), ("Foreground", theme["foreground"]),
           ("ForegroundIntense", theme[15])]
    for i in range(8):
        out += [(f"Color{i}", theme[i]), (f"Color{i}Intense", theme[i + 8])]
    text = "".join(f"[{n}]\nColor={rgb(c)}\n\n" for n, c in out)
    return text + "[General]\nBlur=false\nColorRandomization=false\nDescription=OpenMono" + (" light" if mode == "light" else "") + "\nOpacity=1\nWallpaper=\n"

def main():
    for mode, (scheme, slug, lnf, title) in MODES.items():
        p = build.palette(mode, "blue")
        write(f"{OUT}/color-schemes/{scheme}.colors", colors(p, scheme, True))
        # Plasma theme: only the colours, every shape falls back to Breeze and is painted with them
        base = f"{OUT}/plasma/desktoptheme/{slug}"
        write(base + "/colors", colors(p, scheme, False))
        write(base + "/metadata.json", json.dumps({"KPlugin": {"Id": slug, "Name": title, "Description": "OpenMono colours for Plasma",
              "Authors": [{"Name": "OpenMono"}], "License": "MIT", "Version": "1.0"}, "KPackageStructure": "Plasma/Theme"}, indent=2))
        write(base + "/metadata.desktop", f"[Desktop Entry]\nName={title}\nComment=OpenMono colours for Plasma\nX-KDE-PluginInfo-Name={slug}\nX-KDE-PluginInfo-Version=1.0\nX-KDE-PluginInfo-License=MIT\n")
        # look-and-feel: what "Global Theme" applies
        lf = f"{OUT}/plasma/look-and-feel/{lnf}"
        write(lf + "/metadata.json", json.dumps({"KPlugin": {"Id": lnf, "Name": title, "Description": "OpenMono for Plasma",
              "Authors": [{"Name": "OpenMono"}], "License": "MIT", "Version": "1.0"}, "KPackageStructure": "Plasma/LookAndFeel",
              "X-Plasma-APIVersion": "2"}, indent=2))
        write(lf + "/metadata.desktop", f"[Desktop Entry]\nName={title}\nComment=OpenMono for Plasma\nType=Service\nX-KDE-ServiceTypes=Plasma/LookAndFeel\nX-KDE-PluginInfo-Name={lnf}\nX-KDE-PluginInfo-Version=1.0\nX-KDE-PluginInfo-License=MIT\nX-Plasma-APIVersion=2\n")
        write(lf + "/contents/defaults", ini({
            "kdeglobals][General": {"ColorScheme": scheme},
            "kdeglobals][KDE": {"widgetStyle": "Breeze"},
            "kdeglobals][Icons": {"Theme": "OpenMono-Icons" if mode == "dark" else "OpenMono-Icons-Light"},
            "plasmarc][Theme": {"name": slug},
            "kcminputrc][Mouse": {"cursorTheme": "OpenMono-Cursors"},
            "kwinrc][org.kde.kdecoration2": {"library": "org.kde.breeze", "theme": "Breeze", "ButtonsOnLeft": "XIA", "ButtonsOnRight": ""},
        }).rstrip("\n") + "\n")
        write(f"{OUT}/konsole/{scheme}.colorscheme", konsole(mode))
    write(f"{OUT}/konsole/OpenMono.profile", "[Appearance]\nColorScheme=OpenMono\nFont=OpenMono Nerd,12,-1,5,50,0,0,0,0,0\n\n[General]\nName=OpenMono\nParent=FALLBACK/\n\n[Scrolling]\nHistorySize=10000\n")
    print("KDE theme written to", OUT)

if __name__ == "__main__":
    main()
