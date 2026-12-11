#!/usr/bin/env python3
"""OpenMono theme builder.

Renders every file under src/theme into dist/themes/<Variant>/ and every
file under src/extras into dist/extras/<Variant>/ for each variant.

Template syntax (only in files ending in `.in`; the suffix is dropped):
  {{key}}              palette colour as #rrggbb
  {{key@0.25}}         palette colour as rgba(r, g, b, 0.25)
  {{mix:a:b:0.3}}      mix of a and b (30 % of b) as #rrggbb
  {{name}} {{mode}} {{accent_name}} {{font}} {{font_mono}}   strings
  {{#dark}}...{{/dark}}  {{#light}}...{{/light}}  conditional blocks
Other files are copied verbatim.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"

# Greys from openmono.com:  --grey-N: light-dark(<light>, <dark>)
GREYS = {
    1: ("#fbfbfb", "#0c0c0c"),
    2: ("#ffffff", "#161616"),
    3: ("#f5f5f5", "#1a1a1a"),
    4: ("#eeeeee", "#242424"),
    5: ("#e0e0e0", "#2e2e2e"),
    6: ("#d2d2d2", "#4b4b4b"),
    7: ("#888888", "#6a6a6a"),
    8: ("#6b6b6b", "#8f8f8f"),
    9: ("#5c5c5c", "#aeaeae"),
    10: ("#3a3a3a", "#dbdbdb"),
    11: ("#161616", "#fafafa"),
}

# Accents: the site switches accent by font family (OpenMono / Nerd / Kinky).
ACCENTS = {
    "blue": ("#3b5cf6", "#6b8fff"),
    "green": ("#2f8a4b", "#7fd88f"),
    "pink": ("#c83d8b", "#f64aab"),
}

# Semantic colours taken from the site's "opencode" terminal scheme.
SEMANTIC = {
    "red": ("#d1383d", "#e06c75"),
    "green": ("#2f8a4b", "#7fd88f"),
    "yellow": ("#a86b00", "#e5c07b"),
    "orange": ("#c45a00", "#f5a742"),
    "blue": ("#1f6feb", "#7699fe"),
    "purple": ("#7a4fc4", "#9d7cd8"),
    "cyan": ("#1f8a96", "#56b6c2"),
    "amber": ("#b07a00", "#ffb000"),
    "peach": ("#c2642a", "#fab283"),
}

VARIANTS = [
    # name,                  mode,    accent
    ("OpenMono", "dark", "blue"),
    ("OpenMono-Light", "light", "blue"),
    ("OpenMono-Nerd", "dark", "green"),
    ("OpenMono-Nerd-Light", "light", "green"),
    ("OpenMono-Kinky", "dark", "pink"),
    ("OpenMono-Kinky-Light", "light", "pink"),
]


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in rgb)


def mix(a, b, t):
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex([x + (y - x) * t for x, y in zip(ra, rb)])


def palette(mode, accent):
    i = 1 if mode == "dark" else 0
    g = {n: v[i] for n, v in GREYS.items()}
    p = {
        # surfaces
        "bg": g[1],  # window background
        "base": g[2],  # views, entries, popovers, menus
        "surface": g[3],  # headerbars, sidebars, panel
        "hover": g[4],
        "press": g[5],
        "border": g[5],
        "border_strong": g[6],
        # text
        "faint": g[7],  # disabled text
        "weak": g[8],  # dim labels, icons
        "text": g[9],  # secondary body text
        "fg": g[10],  # primary label colour
        "strong": g[11],  # titles, emphasis
        # accent
        "accent": ACCENTS[accent][i],
        "accent_fg": "#0c0c0c" if mode == "dark" else "#ffffff",
        # misc
        "shadow": "#000000",
        "white": "#ffffff",
        "black": "#000000",
    }
    p["accent_hover"] = mix(p["accent"], "#ffffff" if mode == "dark" else "#000000", 0.15)
    p["accent_press"] = mix(p["accent"], "#000000", 0.15)
    # Tooltips / OSD are inverted, like the site's dark tiles.
    p["tooltip_bg"] = g[11] if mode == "light" else "#fafafa"
    p["tooltip_fg"] = g[2] if mode == "light" else "#0c0c0c"
    p["osd_bg"] = "#161616"
    p["osd_fg"] = "#fafafa"
    for k, v in SEMANTIC.items():
        p[k] = v[i]
    p["destructive"] = p["red"]
    p["success"] = p["green"]
    p["warning"] = p["yellow"]
    p["error"] = p["red"]
    return p


TOKEN = re.compile(r"\{\{([^{}]+)\}\}")
BLOCK = re.compile(r"\{\{#(dark|light)\}\}(.*?)\{\{/\1\}\}", re.S)


def render(text, ctx, pal, where):
    mode = ctx["mode"]
    text = BLOCK.sub(lambda m: m.group(2) if m.group(1) == mode else "", text)

    def repl(m):
        tok = m.group(1).strip()
        if tok.startswith("mix:"):
            _, a, b, t = tok.split(":")
            return mix(pal[a], pal[b], float(t))
        if "@" in tok:
            k, a = tok.split("@")
            r, gg, b = hex_to_rgb(pal[k])
            return f"rgba({r}, {gg}, {b}, {float(a):g})"
        if tok in ctx:
            return str(ctx[tok])
        if tok in pal:
            return pal[tok]
        sys.exit(f"{where}: unknown token {{{{{tok}}}}}")

    return TOKEN.sub(repl, text)


def build_tree(src, dst, ctx, pal):
    for f in sorted(src.rglob("*")):
        if f.is_dir() or f.name == ".DS_Store":
            continue
        rel = f.relative_to(src)
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix == ".in":
            out = out.with_suffix("")
            out.write_text(render(f.read_text(), ctx, pal, str(rel)))
        else:
            shutil.copy2(f, out)


def rasterize(dist_theme):
    """Render PNG files that some consumers need (needs rsvg-convert)."""
    tool = shutil.which("rsvg-convert")
    if not tool:
        return False
    for svg, png, w, h in [
        ("cinnamon/thumbnail.svg", "cinnamon/thumbnail.png", 256, 160),
    ]:
        s = dist_theme / svg
        if s.exists():
            subprocess.run([tool, "-w", str(w), "-h", str(h), str(s), "-o", str(dist_theme / png)], check=True)
    # System Settings → Themes shows a blank preview for "Applications" without these.
    thumb = dist_theme / "cinnamon/thumbnail.png"
    if thumb.exists():
        for d in ("gtk-3.0", "gtk-4.0", "metacity-1"):
            shutil.copy2(thumb, dist_theme / d / "thumbnail.png")
    return True


def rasterize_wallpaper(extras):
    """Render every wallpaper SVG to a 4K PNG. Text uses the OpenMono font,
    so it must be visible to fontconfig (installed, or via FONTCONFIG_FILE)."""
    tool = shutil.which("rsvg-convert")
    if not tool:
        return
    env = dict(os.environ)
    # On macOS pango defaults to CoreText and ignores fontconfig; force fontconfig.
    env.setdefault("PANGOCAIRO_BACKEND", "fc")
    for s in sorted((extras / "wallpaper").glob("*.svg")):
        subprocess.run(env=env, args=[tool, "-w", "3840", "-h", "2160", str(s), "-o", str(s.with_suffix(".png"))], check=True)


def main():
    only = set(sys.argv[1:])
    if DIST.exists():
        shutil.rmtree(DIST)
    for name, mode, accent in VARIANTS:
        if only and name not in only:
            continue
        pal = palette(mode, accent)
        ctx = {
            "name": name,
            "mode": mode,
            "accent_name": accent,
            "font": "OpenMono",
            "font_mono": "OpenMono",
            "icon_theme": "Papirus-Dark" if mode == "dark" else "Papirus-Light",
        }
        theme_dir = DIST / "themes" / name
        build_tree(SRC / "theme", theme_dir, ctx, pal)
        rasterize(theme_dir)
        extras_dir = DIST / "extras" / name
        if (SRC / "extras").exists():
            build_tree(SRC / "extras", extras_dir, ctx, pal)
            rasterize_wallpaper(extras_dir)
        print(f"built {name}")


if __name__ == "__main__":
    main()
