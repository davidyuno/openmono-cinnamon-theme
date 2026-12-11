#!/usr/bin/env python3
"""OpenMono cursor theme: sharp shapes, light fill, dark outline; busy = the 3x3 cell spinner.
Draws with cairo and packs with xcursorgen (x11-apps).
  python3 build-openmono-cursors.py            -> ~/.icons/OpenMono-Cursors
  python3 build-openmono-cursors.py --sheet F  -> also writes a preview PNG to F"""
import cairo, math, os, shutil, subprocess, sys, tempfile

OUT = os.path.expanduser("~/.icons/OpenMono-Cursors")
SIZES = (24, 32, 48, 64, 96)
FG, EDGE, ACC, DIM = (0.933, 0.933, 0.933), (0.047, 0.047, 0.047), (0.42, 0.561, 1.0), (0.29, 0.29, 0.29)

def poly(c, pts, fill=FG, edge=EDGE, w=2.6):
    c.new_path(); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path()
    c.set_line_join(cairo.LINE_JOIN_MITER); c.set_line_width(w); c.set_source_rgb(*edge); c.stroke_preserve()
    c.set_source_rgb(*fill); c.fill()

def rect(c, x, y, w, h, fill=FG, edge=EDGE, lw=2.6):
    poly(c, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill, edge, lw)

def union(c, rects, fill=FG, edge=EDGE, lw=2.8):
    # outline first for all, then fill: touching rectangles read as one shape
    for x, y, w, h in rects:
        c.rectangle(x, y, w, h); c.set_source_rgb(*edge); c.set_line_width(lw); c.stroke()
    for x, y, w, h in rects:
        c.rectangle(x, y, w, h); c.set_source_rgb(*fill); c.fill()

# all shapes live on a 32x32 grid
ARROW = [(5, 3), (5, 25), (10.5, 19.8), (14.2, 28.5), (18.6, 26.6), (15, 18.4), (23, 18.4)]
def arrow(c, f=0): poly(c, ARROW)

def hand(c, f=0):       # square-fingered pointing hand, hotspot on the index finger
    union(c, [(11, 3, 4.4, 16), (15.4, 11, 4, 10), (19.4, 12.5, 4, 9), (23.4, 14, 3.4, 8), (11, 17, 15.8, 11), (6.5, 16, 4.5, 7)])
    for x in (15.4, 19.4, 23.4):
        c.rectangle(x - 0.4, 14, 0.9, 6); c.set_source_rgb(*EDGE); c.fill()

def openhand(c, f=0):
    union(c, [(8, 9, 4, 11), (12.2, 5, 4, 15), (16.4, 6, 4, 14), (20.6, 9, 4, 12), (8, 17, 16.6, 11), (4, 17, 4.5, 6)])

def closedhand(c, f=0):
    union(c, [(8, 13, 4, 7), (12.2, 12, 4, 8), (16.4, 12, 4, 8), (20.6, 13, 4, 8), (8, 17, 16.6, 10), (5, 17, 3.5, 6)])

def ibeam(c, f=0): union(c, [(15, 5, 2.4, 22), (11, 4, 10.4, 2.4), (11, 26, 10.4, 2.4)], lw=3)
def vtext(c, f=0): union(c, [(5, 15, 22, 2.4), (4, 11, 2.4, 10.4), (26, 11, 2.4, 10.4)], lw=3)

def spinner(c, f, x=4, y=4, cell=6.6, gap=1.4):
    ring = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)]
    side = 3 * cell + 2 * gap
    c.rectangle(x - 1.6, y - 1.6, side + 3.2, side + 3.2); c.set_source_rgb(*EDGE); c.fill()
    for i, (gx, gy) in enumerate(ring):
        back = (f - i) % 8
        t = max(0.0, 1 - back / 3.5)
        c.rectangle(x + gx * (cell + gap), y + gy * (cell + gap), cell, cell)
        c.set_source_rgb(*[DIM[k] + (ACC[k] - DIM[k]) * t for k in range(3)]); c.fill()

def wait(c, f=0): spinner(c, f, 5, 5, 6.2, 1.6)
def progress(c, f=0):
    arrow(c); spinner(c, f, 18.5, 18.5, 3.2, 0.9)

def cross(c, f=0): union(c, [(15, 4, 2.4, 24), (4, 15, 24, 2.4)], lw=3)
def plus_cell(c, f=0): union(c, [(13, 6, 6, 20), (6, 13, 20, 6)])

def double(c, angle):   # double headed arrow through the centre
    c.save(); c.translate(16, 16); c.rotate(angle); c.translate(-16, -16)
    poly(c, [(2, 16), (9, 9), (9, 13.6), (23, 13.6), (23, 9), (30, 16), (23, 23), (23, 18.4), (9, 18.4), (9, 23)])
    c.restore()
def ew(c, f=0): double(c, 0)
def ns(c, f=0): double(c, math.pi / 2)
def nwse(c, f=0): double(c, math.pi / 4)
def nesw(c, f=0): double(c, -math.pi / 4)

def move(c, f=0):
    poly(c, [(16, 2), (21, 8), (17.6, 8), (17.6, 14.4), (24, 14.4), (24, 11), (30, 16), (24, 21), (24, 17.6), (17.6, 17.6),
             (17.6, 24), (21, 24), (16, 30), (11, 24), (14.4, 24), (14.4, 17.6), (8, 17.6), (8, 21), (2, 16), (8, 11),
             (8, 14.4), (14.4, 14.4), (14.4, 8), (11, 8)])

def colresize(c, f=0):
    union(c, [(13.4, 5, 2, 22), (17.4, 5, 2, 22)])
    poly(c, [(2, 16), (8, 10), (8, 22)]); poly(c, [(30, 16), (24, 10), (24, 22)])
def rowresize(c, f=0):
    union(c, [(5, 13.4, 22, 2), (5, 17.4, 22, 2)])
    poly(c, [(16, 2), (10, 8), (22, 8)]); poly(c, [(16, 30), (10, 24), (22, 24)])

def forbidden(c, f=0):
    rect(c, 6, 6, 20, 20, fill=EDGE, edge=FG, lw=3)
    poly(c, [(8, 11), (11, 8), (24, 21), (21, 24)], fill=(0.878, 0.424, 0.459), w=1.5)

def badge(c, draw_symbol):
    arrow(c); rect(c, 17.5, 18, 12.5, 12.5, fill=ACC, lw=2); c.set_source_rgb(*EDGE); draw_symbol(c)
def _bars(c, bars):
    for b in bars: c.rectangle(*b); c.fill()
def copy(c, f=0): badge(c, lambda c: _bars(c, [(22.7, 20.5, 2.2, 7.6), (20, 23.2, 7.6, 2.2)]))
def alias(c, f=0): badge(c, lambda c: _bars(c, [(20.5, 25, 6, 2.2), (24.5, 21, 2.2, 6), (21, 21, 6, 2.2)]))
def context(c, f=0): badge(c, lambda c: _bars(c, [(20, 20.8, 7.6, 1.8), (20, 23.8, 7.6, 1.8), (20, 26.8, 7.6, 1.8)]))
def helpc(c, f=0): badge(c, lambda c: _bars(c, [(21, 20.4, 5.5, 2), (24.5, 20.4, 2, 4.5), (22.5, 23.6, 4, 2), (22.5, 23.6, 2, 3), (22.5, 27.6, 2, 2)]))
def nodrop(c, f=0): badge(c, lambda c: _bars(c, [(19.5, 23.2, 8.6, 2.2)]))

def zoom(c, sign):
    rect(c, 5, 5, 17, 17, fill=FG)
    c.rectangle(8, 8, 11, 11); c.set_source_rgb(*EDGE); c.fill()
    poly(c, [(19, 22), (22, 19), (29, 26), (26, 29)])
    c.set_source_rgb(*FG); c.rectangle(10, 12.6, 7, 1.8); c.fill()
    if sign > 0: c.rectangle(12.6, 10, 1.8, 7); c.fill()
def zin(c, f=0): zoom(c, 1)
def zout(c, f=0): zoom(c, -1)

# name: (draw, hotspot on the 32 grid, frames, aliases)
CURSORS = {
 "left_ptr": (arrow, (5, 3), 1, "default arrow top_left_arrow X_cursor right_ptr draft_large draft_small".split()),
 "hand2": (hand, (13, 3), 1, "pointer hand1 hand pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106".split()),
 "openhand": (openhand, (16, 15), 1, ["grab"]),
 "closedhand": (closedhand, (16, 18), 1, "grabbing dnd-move dnd-none".split()),
 "xterm": (ibeam, (16, 16), 1, "text ibeam".split()),
 "vertical-text": (vtext, (16, 16), 1, []),
 "watch": (wait, (16, 16), 8, ["wait"]),
 "left_ptr_watch": (progress, (5, 3), 8, "progress half-busy 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599".split()),
 "crosshair": (cross, (16, 16), 1, "cross tcross color-picker".split()),
 "cell": (plus_cell, (16, 16), 1, ["plus"]),
 "sb_h_double_arrow": (ew, (16, 16), 1, "ew-resize e-resize w-resize left_side right_side h_double_arrow size_hor 028006030e0e7ebffc7f7070c0600140".split()),
 "sb_v_double_arrow": (ns, (16, 16), 1, "ns-resize n-resize s-resize top_side bottom_side v_double_arrow size_ver double_arrow 00008160000006810000408080010102".split()),
 "bd_double_arrow": (nwse, (16, 16), 1, "nwse-resize nw-resize se-resize top_left_corner bottom_right_corner size_fdiag c7088f0f3e6c8088236ef8e1e3e70000".split()),
 "fd_double_arrow": (nesw, (16, 16), 1, "nesw-resize ne-resize sw-resize top_right_corner bottom_left_corner size_bdiag fcf1c3c7cd4491d801f1e1c78f100000".split()),
 "fleur": (move, (16, 16), 1, "move all-scroll size_all".split()),
 "col-resize": (colresize, (16, 16), 1, ["split_h"]),
 "row-resize": (rowresize, (16, 16), 1, ["split_v"]),
 "not-allowed": (forbidden, (16, 16), 1, "crossed_circle forbidden circle 03b6e0fcb3499374a867c041f52298f0".split()),
 "copy": (copy, (5, 3), 1, "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872".split()),
 "alias": (alias, (5, 3), 1, "link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f".split()),
 "context-menu": (context, (5, 3), 1, []),
 "question_arrow": (helpc, (5, 3), 1, "help whats_this left_ptr_help d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408".split()),
 "no-drop": (nodrop, (5, 3), 1, ["dnd-no-drop"]),
 "zoom-in": (zin, (13, 13), 1, ["zoom_in"]),
 "zoom-out": (zout, (13, 13), 1, ["zoom_out"]),
}

def render(draw, size, frame):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size); c = cairo.Context(s)
    c.scale(size / 32, size / 32); draw(c, frame)
    return s

def main():
    if not shutil.which("xcursorgen"):
        sys.exit("xcursorgen is missing (package x11-apps)")
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT + "/cursors")
    with tempfile.TemporaryDirectory() as tmp:
        for name, (draw, (hx, hy), frames, aliases) in CURSORS.items():
            lines = []
            for size in SIZES:
                for f in range(frames):
                    png = f"{tmp}/{name}-{size}-{f}.png"
                    render(draw, size, f).write_to_png(png)
                    lines.append("%d %d %d %s%s" % (size, round(hx * size / 32), round(hy * size / 32), png, " 90" if frames > 1 else ""))
            open(f"{tmp}/{name}.cfg", "w").write("\n".join(lines) + "\n")
            subprocess.run(["xcursorgen", f"{tmp}/{name}.cfg", f"{OUT}/cursors/{name}"], check=True)
            for a in aliases:
                os.symlink(name, f"{OUT}/cursors/{a}")
    for fn in ("index.theme", "cursor.theme"):
        open(f"{OUT}/{fn}", "w").write("[Icon Theme]\nName=OpenMono-Cursors\nComment=OpenMono pointer\nInherits=DMZ-White\n")
    print("OpenMono-Cursors:", len(CURSORS), "cursors")

def sheet(path):
    names = list(CURSORS); cols = 9; rows = math.ceil(len(names) / cols)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * 90, rows * 90); c = cairo.Context(s)
    c.set_source_rgb(0.16, 0.18, 0.22); c.paint()
    for i, n in enumerate(names):
        x, y = (i % cols) * 90, (i // cols) * 90
        c.set_source_surface(render(CURSORS[n][0], 64, 2), x + 13, y + 6); c.paint()
        c.set_source_rgb(0.9, 0.9, 0.9); c.set_font_size(9); c.move_to(x + 4, y + 84); c.show_text(n[:17])
    s.write_to_png(path)

if __name__ == "__main__":
    main()
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1])
