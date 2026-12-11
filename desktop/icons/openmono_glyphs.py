#!/usr/bin/env python3
"""Utilidades: contornos de glifos de OpenMono Nerd -> path SVG (via cairo)."""
import cairo, os, subprocess, re
FONT_FILE = os.path.expanduser("~/.local/share/fonts/OpenMono/OpenMonoNerd-Regular.ttf")
_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10)
_cr = cairo.Context(_surf)
_cr.select_font_face("OpenMono Nerd", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
_cr.set_font_size(100)

def charset():
    out = subprocess.run(["fc-query", "-f", "%{charset}", FONT_FILE], capture_output=True, text=True).stdout
    s = set()
    for part in out.split():
        a, _, b = part.partition("-")
        for c in range(int(a, 16), int(b or a, 16) + 1): s.add(c)
    return s

def glyph_path(cp):
    """-> (path_d, bbox) con coordenadas de glifo; None si no hay contorno."""
    _cr.new_path(); _cr.move_to(0, 0); _cr.text_path(chr(cp))
    x1, y1, x2, y2 = _cr.path_extents()
    if x2 <= x1 or y2 <= y1: return None
    d = []
    for t, pts in _cr.copy_path():
        if t == cairo.PATH_MOVE_TO: d.append("M%.2f %.2f" % pts)
        elif t == cairo.PATH_LINE_TO: d.append("L%.2f %.2f" % pts)
        elif t == cairo.PATH_CURVE_TO: d.append("C%.2f %.2f %.2f %.2f %.2f %.2f" % pts)
        elif t == cairo.PATH_CLOSE_PATH: d.append("Z")
    return " ".join(d), (x1, y1, x2, y2)

def icon_svg(cp, color="#eeeeee", size=16, pad=1.5, extra=""):
    g = glyph_path(cp)
    if not g: return None
    d, (x1, y1, x2, y2) = g
    w, h = x2 - x1, y2 - y1
    s = (size - 2 * pad) / max(w, h)
    tx = (size - w * s) / 2 - x1 * s
    ty = (size - h * s) / 2 - y1 * s
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">\n'
            f'<path transform="translate({tx:.3f} {ty:.3f}) scale({s:.5f})" d="{d}" fill="{color}" {extra}/>\n</svg>\n')
