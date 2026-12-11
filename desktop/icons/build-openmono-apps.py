#!/usr/bin/env python3
"""Icons for third party apps, so none is left with its round original or a generic glyph.

  B (active): ~/.local/share/icons/OpenMono-Icons        square tile + monochrome mark
  A (extra):  ~/.local/share/icons/OpenMono-Icons-Color  square tile + the original logo (inherits B)

Marks come from OpenMono Nerd glyphs, OpenMono lettering, or the pixel drawings below.
Run after build-openmono-icons.py (which calls it). Apps whose .desktop points at an image file get a
user override with a themed icon name; the original path is kept in X-OpenMono-Icon.
  --revert-overrides   remove those overrides"""
import base64, glob, os, shutil, sys
import cairo, gi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openmono_glyphs as G
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, Gio

DATA = os.path.expanduser("~/.local/share")
B_DIR, A_DIR = DATA + "/icons/OpenMono-Icons", DATA + "/icons/OpenMono-Icons-Color"
APPS = DATA + "/applications"
FG, SURF, LINE = "#eeeeee", "#161616", "#4b4b4b"

# ---------- pixel drawings, 12x12 ('#' light, '+' accent, '.' empty) ----------
P = {
"book_pen": """.######.....
.#....#...++
.#.##.#..++.
.#....#.++..
.#.##.#++...
.#....##....
.#.##.#.....
.#....#.....
.#.##.#.....
.#....#.....
.######.....
..#..#......""",
"book_eye": """..########..
..#......#..
..#.####.#..
..#......#..
..#.####.#..
..########..
............
...++++++...
.++..##..++.
++..####..++
.++..##..++.
...++++++...""",
"ipod": """..########..
..#......#..
..#.++++.#..
..#.++++.#..
..#......#..
..#..##..#..
..#.#..#.#..
..##.++.##..
..##.++.##..
..#.#..#.#..
..#..##..#..
..########..""",
"floppy": """###########.
##.++++++.##
##.++++++.##
##.++++++.##
##........##
############
##........##
##.######.##
##.#..###.##
##.#..###.##
##.######.##
############""",
"screens": """########....
#......#....
#......#....
#...########
#...#++++++#
####+++++++#
.##.#++++++#
....#++++++#
....########
.......##...
.....######.
............""",
"lion": """..#......#..
.###....###.
.##########.
############
##..####..##
##..####..##
.####++####.
.###++++###.
..###..###..
..#......#..
...######...
....####....""",
"doom": """#..........#
##........##
###......###
.##########.
.##########.
.#++####++#.
.#++####++#.
.##########.
..###..###..
..########..
..#.#..#.#..
...######...""",
"heretic": """.....##.....
....####....
...##++##...
..##++++##..
.##++##++##.
##++####++##
##++####++##
.##++##++##.
..##++++##..
...##++##...
....####....
.....##.....""",
"hexen": """.....##.....
.....##.....
############
.##.....##..
..##...##...
...##.##....
....###.....
...##.##....
..##...##...
.##.....##..
############
.....++.....""",
"strife": """..########..
..#++++++#..
..#++##++#..
..#++##++#..
############
############
..###..###..
..###..###..
..###..###..
..########..
...######...
....####....""",
"wrench_doom": """#........###
##......##..
.###....##..
..###..###..
...######...
....####....
....####....
...######...
..###..###..
.###....###.
###......##.
##........##""",
"dolphin": """............
......##....
.....###....
...######...
.##########.
##+########.
####...#####
........####
.......###.#
......###...
.....##.##..
....##...##.""",
"invader": """..#......#..
...#....#...
..########..
.##.####.##.
############
#.########.#
#.#......#.#
...##..##...
............
............
.....++.....
....++++....""",
"arcade": """..########..
..#++++++#..
..########..
..#......#..
..#.++++.#..
..#.++++.#..
..#......#..
..########..
..#.#..#.#..
..########..
..##....##..
..##....##..""",
"swirl": """...######...
..##....##..
.##..##..##.
##..####..##
##.##..##.##
##.##.+##.##
##.##.+++.##
##..##....##
.##..######.
..##........
...#########
............""",
"ds": """..########..
..#++++++#..
..#++++++#..
..#++++++#..
..########..
............
..########..
.#..####..#.
#...#++#...#
.#..#++#..#.
#...####...#
############""",
"gamepad_u": """############
#..######..#
#..#++++#..#
#.##++++##.#
#..#++++#..#
##.######.##
#..........#
#..........#
############
............
.##......##.
.##......##.""",
"dos": """############
#..........#
#.##.......#
#..##......#
#...##.....#
#..##......#
#.##..++++.#
#..........#
#..........#
############
....####....
..########..""",
"staging": """############
#..........#
#.#######..#
#.#.....#..#
#.#.+++.#..#
#.#.+++.#..#
#.#.....#..#
#.#######..#
#..........#
############
.#........#.
############""",
"tentacle": """....####....
...######...
..##.##.##..
..########..
...##++##...
....####....
...####.....
..####....#.
..####...##.
..#####.##..
...######...
....####....""",
"strawberry": """....#..#....
.....##.....
..##.##.##..
...######...
.++++++++++.
++#++++#++++
++++#++++#++
+#++++#+++#.
.++#++++#++.
..++++#+++..
...++++++...
.....++.....""",
"turtle": """....####....
...#....#...
..##.++.##..
..#.++++.#..
..#.++++.#..
..##.++.##..
...#....#...
....####....
.....##.....
..########..
.##..##..##.
.....##.....""",
"fz": """############
#..........#
#.####.###.#
#.#......#.#
#.#.....#..#
#.###..#...#
#.#...#....#
#.#..###.+.#
#........+.#
#.......+++#
#........+.#
############""",
"loop": """............
............
..###..###..
.#...##...#.
#.....#....#
#....#+#...#
#...#...#..#
#..#.....##.
.##.......#.
..##########
............
............""",
"jet": """############
############
##++++++++##
######++####
######++####
######++####
##++##++####
##++++++####
############
##........##
##........##
############""",
"min": """############
#..........#
#.##....##.#
#.###..###.#
#.#.####.#.#
#.#..##..#.#
#.#......#.#
#.#......#.#
#..........#
#.++++++++.#
#..........#
############""",
"rocket": """..........##
........####
......##.##.
.....##..##.
..#.##++##..
.#####++#...
######.##...
..######....
...####.#...
...###..##..
.++#.....#..
++..........""",
"grub": """............
.####..####.
.#.....#..#.
.#.##..####.
.#..#..#.#..
.####..#..#.
............
.#..#..###..
.#..#..#..#.
.#..#..###..
.#..#..#..#.
..##...###..""",
"stick": """....####....
....#++#....
....####....
..########..
..#......#..
..#..++..#..
..#.++++.#..
..#..++..#..
..#..++..#..
..#......#..
..########..
............""",
"impression": """.....++.....
.....++.....
.....++.....
..++.++.++..
...++++++...
....++++....
.....++.....
############
#..........#
#.########.#
#..........#
############""",
"rhythm": """....########
....########
....##....##
....##....##
....##....##
....##....##
....##....##
..####..####
.#####.#####
.####..####.
............
+.+.++.+.+.+""",
}

# icon name (or file base name) -> ("g", codepoint) | ("t", "LETTERS") | ("p", drawing)
M = {
 "albert": ("p","loop"), "acvc-64": ("g",0xF0E0F), "org.azahar_emu.Azahar": ("t","3DS"), "blueman": ("g",0xF00B2),
 "brave-browser": ("p","lion"), "calibre-gui": ("g",0xF125F), "calibre-viewer": ("p","book_eye"), "calibre-ebook-edit": ("p","book_pen"),
 "io.github.celluloid_player.Celluloid": ("g",0xF0FCE), "info.cemu.Cemu": ("p","gamepad_u"),
 "chocolate-doom": ("p","doom"), "chocolate-heretic": ("p","heretic"), "chocolate-hexen": ("p","hexen"), "chocolate-strife": ("p","strife"),
 "chocolate-setup": ("p","wrench_doom"), "io.github.freedoom.Phase1": ("t","FD1"), "io.github.freedoom.Phase2": ("t","FD2"),
 "org.gnome.SimpleScan": ("g",0xF06AB), "xreader": ("g",0xF0219), "org.DolphinEmu.dolphin-emu": ("p","dolphin"),
 "com.dosbox_x.DOSBox-X": ("p","dos"), "io.github.dosbox-staging": ("p","staging"),
 "com.github.maoschanz.drawing": ("g",0xF03EB), "mintdrivers": ("g",0xF08AE), "bulky": ("g",0xF0455), "filezilla": ("p","fz"),
 "fingwit": ("g",0xF0237), "firefox": ("g",0xF269), "gufw": ("g",0xF1A11), "org.flycast.Flycast": ("p","swirl"),
 "com.mitchellh.ghostty": ("g",0xF02A0), "io.github.webterminal.App": ("g",0xF120), "google-chrome": ("g",0xF268), "grub-customizer": ("p","grub"), "gtkpod": ("p","ipod"),
 "hypnotix": ("g",0xF0502), "xviewer": ("g",0xF02E9), "io.gitlab.adhami3310.Impression": ("p","impression"), "mintlocale-im": ("g",0xF05CA),
 "toolbox": ("p","jet"), "ukuu-gtk": ("g",0xF17C), "kinto-color-48": ("g",0xF0633), "thingy": ("g",0xF02D),
 "libreoffice-startcenter": ("g",0xF376), "libreoffice-calc": ("g",0xF378), "libreoffice-draw": ("g",0xF379),
 "libreoffice-impress": ("g",0xF37A), "libreoffice-writer": ("g",0xF37C), "lightdm-settings": ("g",0xF0342),
 "org.mamedev.MAME": ("p","arcade"), "mintchat": ("g",0xF0B79), "net.kuribo64.melonDS": ("p","ds"), "micro-logo-mark": ("t","µ"),
 "min": ("p","min"), "sticky": ("g",0xF039A), "onboard": ("g",0xF030C), "io.github.cray2015.OpenDisplayX11": ("p","screens"),
 "net.pcsx2.PCSX2": ("t","PS2"), "picom": ("g",0xF0328), "pix": ("g",0xF02F9), "plank": ("g",0xF10A9), "icon": ("p","rocket"),
 "org.ppsspp.PPSSPP": ("t","PSP"), "org.remmina.Remmina": ("g",0xF08B9), "retroarch": ("p","invader"),
 "org.gnome.Rhythmbox3": ("p","rhythm"), "net.rpcs3.RPCS3": ("t","PS3"), "org.scummvm.ScummVM": ("p","tentacle"), "slack": ("g",0xF198),
 "mintsources": ("g",0xF0CCF), "strawberry": ("p","strawberry"), "mintsysadm": ("g",0xF0493), "thunderbird": ("g",0xF370),
 "cs-thunderbolt": ("g",0xF140B), "transmission": ("p","turtle"), "cura-icon": ("g",0xF0E5B), "mintstick": ("p","stick"),
 "cinnamon-virtual-keyboard": ("g",0xF097B), "vscode": ("g",0xF0A1E), "visual-studio-code": ("g",0xF0A1E), "vlc": ("g",0xF057C),
 "org.x.Warpinator": ("g",0xF04E1), "webapp-manager": ("g",0xF059F), "mintwelcome": ("g",0xF1821),
 "cursor": ("p","jet"), "spotify": ("g",0xF1BC), "steam": ("g",0xF1B6), "telegram": ("g",0xF2C6), "discord": ("g",0xF392),
}
M["USB Stick Formatter"] = ("g",0xF129E)      # shares an icon name with the image writer
M["DOS Games"] = ("p","floppy")               # shares an icon name with DOSBox-X

def paths_text(txt, size=48, width=30):
    c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    c.select_font_face("OpenMono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(100)
    c.move_to(0, 0); c.text_path(txt); x1, y1, x2, y2 = c.path_extents()
    k = min(width / (x2 - x1), 20 / (y2 - y1))
    d = []
    for t, p in c.copy_path():
        if t == cairo.PATH_MOVE_TO: d.append("M%.2f %.2f" % p)
        elif t == cairo.PATH_LINE_TO: d.append("L%.2f %.2f" % p)
        elif t == cairo.PATH_CURVE_TO: d.append("C%.2f %.2f %.2f %.2f %.2f %.2f" % p)
        elif t == cairo.PATH_CLOSE_PATH: d.append("Z")
    return '<path transform="translate(%.3f %.3f) scale(%.5f)" d="%s" fill="%s"/>' % (
        size / 2 - (x1 + x2) / 2 * k, size / 2 - (y1 + y2) / 2 * k, k, " ".join(d), FG)

def mark(spec):
    kind, v = spec
    if kind == "t": return paths_text(v)
    if kind == "p":
        rows = P[v].split("\n"); cell = 30 / 12.0; out = []
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"/>' % (
                        9 + x * cell, 9 + y * cell, cell + 0.06, cell + 0.06, FG if ch == "#" else "#6b8fff"))
        return "".join(out)
    g = G.glyph_path(v)
    if not g: return None
    d, (x1, y1, x2, y2) = g
    k = 27.0 / max(x2 - x1, y2 - y1)
    return '<path transform="translate(%.3f %.3f) scale(%.5f)" d="%s" fill="%s"/>' % (
        24 - (x1 + x2) / 2 * k, 24 - (y1 + y2) / 2 * k, k, d, FG)

def tile_svg(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">\n'
            f'<rect x="2.5" y="2.5" width="43" height="43" fill="{SURF}" stroke="{LINE}" stroke-width="1.5"/>\n{body}\n</svg>\n')

def color_png(src, out):
    """square tile with the original logo inside"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 256, 256); c = cairo.Context(s)
    c.rectangle(13, 13, 230, 230); c.set_source_rgb(0.086, 0.086, 0.086); c.fill_preserve()
    c.set_source_rgb(0.294, 0.294, 0.294); c.set_line_width(8); c.stroke()
    pb = GdkPixbuf.Pixbuf.new_from_file_at_size(src, 164, 164)
    Gdk.cairo_set_source_pixbuf(c, pb, (256 - pb.get_width()) / 2, (256 - pb.get_height()) / 2); c.paint()
    s.write_to_png(out)

def key_of(icon):
    if icon.startswith("/"): return os.path.splitext(os.path.basename(icon))[0]
    return icon[:-4] if icon.endswith(".png") else icon

def revert_overrides():
    for f in glob.glob(APPS + "/*.desktop"):
        txt = open(f, errors="replace").read()
        if "X-OpenMono-Icon=" not in txt: continue
        if "X-OpenMono-Copy=true" in txt: os.remove(f); continue
        orig = [l.split("=", 1)[1] for l in txt.splitlines() if l.startswith("X-OpenMono-Icon=")][0]
        lines = [("Icon=" + orig) if l.startswith("Icon=om-") else l for l in txt.splitlines() if not l.startswith("X-OpenMono-Icon=")]
        open(f, "w").write("\n".join(lines) + "\n")

def override(app, icon, name):
    """point a .desktop that uses an image file at a themed icon (user copy, reversible)"""
    src = app.get_filename(); dst = os.path.join(APPS, os.path.basename(src))
    txt = open(dst if os.path.exists(dst) else src, errors="replace").read()
    if "X-OpenMono-Icon=" in txt: return
    copied = not os.path.exists(dst)
    out, done = [], False
    for line in txt.splitlines():
        if line.startswith("Icon=") and not done:
            out += ["Icon=" + name, "X-OpenMono-Icon=" + icon] + (["X-OpenMono-Copy=true"] if copied else []); done = True
        else:
            out.append(line)
    os.makedirs(APPS, exist_ok=True)
    open(dst, "w").write("\n".join(out) + "\n")

def main():
    if "--revert-overrides" in sys.argv: revert_overrides(); return
    cs = G.charset()
    originals = Gtk.IconTheme.new(); originals.set_custom_theme("Papirus-Dark")
    os.makedirs(B_DIR + "/scalable/apps", exist_ok=True)
    shutil.rmtree(A_DIR, ignore_errors=True); os.makedirs(A_DIR + "/scalable/apps")
    open(A_DIR + "/index.theme", "w").write(
        "[Icon Theme]\nName=OpenMono-Icons-Color\nComment=OpenMono: original logos in square tiles\nInherits=OpenMono-Icons,Papirus-Dark,hicolor\n"
        "Directories=scalable/apps\n\n[scalable/apps]\nContext=Apps\nSize=48\nMinSize=8\nMaxSize=512\nType=Scalable\n")
    done, missing = {}, []
    for app in Gio.AppInfo.get_all():
        if not app.should_show() or not app.get_filename(): continue
        icon = app.get_string("Icon") or ""
        txt = open(app.get_filename(), errors="replace").read()
        if "X-OpenMono-Icon=" in txt:
            icon = [l.split("=", 1)[1] for l in txt.splitlines() if l.startswith("X-OpenMono-Icon=")][0]
        if not icon or "openmono-theme/icons" in icon: continue
        key = key_of(icon)
        spec = M.get(app.get_display_name()) or M.get(key)
        if spec is None: continue
        if spec[0] == "g" and spec[1] not in cs:
            missing.append((app.get_display_name(), hex(spec[1]))); continue
        own_name = app.get_display_name() in M
        themed = icon.startswith("/") or icon.endswith(".png") or own_name
        name = ("om-" + (app.get_id()[:-8] if own_name else key)) if themed else icon
        open(f"{B_DIR}/scalable/apps/{name}.svg", "w").write(tile_svg(mark(spec)))
        # version A: find the real logo
        src = None
        if icon.startswith("/") and os.path.exists(icon):
            src = icon
        else:
            info = originals.lookup_icon(key, 256, Gtk.IconLookupFlags.FORCE_SIZE)
            if info: src = info.get_filename()
        if src:
            try: color_png(src, f"{A_DIR}/scalable/apps/{name}.png")
            except Exception as e: print("no color logo for", key, e)
        if themed: override(app, icon, name)
        done[name] = spec
    # menu bar logo as a themed icon, so the light theme gets a dark version of it
    logo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logos", "openmono-mint.svg")
    if not os.path.exists(logo): logo = DATA + "/openmono-theme/icons/openmono-mint.svg"
    if os.path.exists(logo): shutil.copy2(logo, B_DIR + "/scalable/apps/om-system-menu.svg")
    # launcher icons of the mac layout, themed too (dock buttons must follow dark/light)
    for ident in ("launchpad", "mission"):
        f = DATA + f"/openmono-theme/icons/{ident}.svg"
        if os.path.exists(f): shutil.copy2(f, f"{B_DIR}/scalable/apps/om-{ident}.svg")
    # Control Center menu bar icon
    cc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logos", "control-center-symbolic.svg")
    if not os.path.exists(cc): cc = DATA + "/openmono-theme/icons/control-center-symbolic.svg"
    if os.path.exists(cc):
        os.makedirs(B_DIR + "/symbolic/status", exist_ok=True)
        shutil.copy2(cc, B_DIR + "/symbolic/status/om-control-center-symbolic.svg")
    print("app icons:", len(done), "| missing glyph:", missing or "none")
    return done

if __name__ == "__main__":
    main()
