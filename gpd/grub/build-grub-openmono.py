"""Tema GRUB "OpenMono cards" para el GPD MicroPC 2 (panel vertical 1080x1920 usado en horizontal).

Misma mecanica que build-grub.py (Nord): GRUB no puede girar texto, asi que el fondo y cada tarjeta
(icono + nombre) son imagenes ya giradas 90 grados; el texto propio de GRUB se pinta del color de la
tarjeta (invisible). Aqui con la estetica OpenMono: tarjetas cuadradas, lineas de 1-2 px, un acento azul,
glifos de la fuente OpenMono Nerd y tipografia OpenMono.

  python3 build-grub-openmono.py      -> ./grub-cards-openmono/  (+ grub-preview-openmono.png en horizontal)
"""
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE + "/cards"
os.makedirs(OUT, exist_ok=True)
FONTS = os.path.expanduser("~/.local/share/fonts/OpenMono")
OM_REG, OM_MED = FONTS + "/OpenMono-Regular.ttf", FONTS + "/OpenMono-Medium.ttf"
NERD = FONTS + "/OpenMonoNerd-Regular.ttf"

W, H = 1920, 1080                    # vista horizontal que ve el usuario
CW, CH, GAP = 350, 280, 40           # tarjeta / separacion (horizontal)
N = 4
LX0 = (W - (N * CW + (N - 1) * GAP)) // 2
LY0 = 350
R = 32                               # GRUB suma 2*R al largo de cada caja: los nueve-parches usan R
SS = 4

BG, SURF, LINE = (12, 12, 12, 255), (22, 22, 22, 255), (75, 75, 75, 255)
FG, DIM, ACC = (238, 238, 238, 255), (174, 174, 174, 255), (107, 143, 255, 255)
SEL_FILL = (20, 27, 50, 255)         # tinte oscuro del acento
HEX = lambda c: "#%02x%02x%02x" % c[:3]


def to_portrait(img):                # horizontal -> framebuffer (giro 90 grados a la derecha)
    return img.rotate(-90, expand=True)


def pos_portrait(lx, ly, w, h):      # rectangulo horizontal -> esquina sup. izq. en el framebuffer
    return (H - (ly + h), lx)


# ---------- fuentes de GRUB (pf2): terminal y texto de items (invisible) ----------
for size in (22, 30):
    subprocess.run(["grub-mkfont", "-s", str(size), "-o", "%s/openmono-%d.pf2" % (OUT, size), OM_REG],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pf2_name(path):
    data = open(path, "rb").read()
    i = data.find(b"NAME")
    return data[i + 8:data.find(b"\0", i + 8)].decode() if i >= 0 else "OpenMono Regular 22"


F22 = pf2_name(OUT + "/openmono-22.pf2")


# ---------- fondo: rejilla de puntos como el sitio, con vineteado suave ----------
def background():
    im = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(im)
    for y in range(19, H, 40):
        for x in range(19, W, 40):
            d.rectangle((x, y, x + 1, y + 1), fill=(75, 75, 75, 255))
    # bloque de 12x5 celdas abajo a la derecha, con prompt > y cursor (guino al fondo del sitio)
    bx, by = W - 40 * 12 - 80, H - 40 * 5 - 80
    for i in range(13):
        d.line((bx + i * 40, by, bx + i * 40, by + 200), fill=(30, 30, 30, 255))
    for j in range(6):
        d.line((bx, by + j * 40, bx + 480, by + j * 40), fill=(30, 30, 30, 255))
    d.rectangle((bx, by, bx + 480, by + 200), outline=LINE)
    for x, y in [(40, 40), (80, 80), (40, 120)]:
        d.rectangle((bx + x, by + y, bx + x + 39, by + y + 39), fill=(143, 143, 143, 255))
    d.rectangle((bx + 160, by + 80, bx + 199, by + 159), fill=ACC)
    return im


bgl = background()
to_portrait(bgl).convert("RGB").save(OUT + "/background.png")


# ---------- cajas de los items (nueve-parches), esquinas cuadradas ----------
def ninepatch(prefix, fill, border, bw):
    n = 2 * R + 1
    im = Image.new("RGBA", (n, n), border)
    ImageDraw.Draw(im).rectangle((bw, bw, n - 1 - bw, n - 1 - bw), fill=fill)
    parts = {"nw": (0, 0, R, R), "n": (R, 0, R + 1, R), "ne": (R + 1, 0, n, R),
             "w": (0, R, R, R + 1), "c": (R, R, R + 1, R + 1), "e": (R + 1, R, n, R + 1),
             "sw": (0, R + 1, R, n), "s": (R, R + 1, R + 1, n), "se": (R + 1, R + 1, n, n)}
    for k, box in parts.items():
        im.crop(box).save("%s/%s_%s.png" % (OUT, prefix, k))


ninepatch("item", SURF, LINE, 2)
ninepatch("select", SEL_FILL, ACC, 4)

# ---------- iconos: glifos de OpenMono Nerd (+ logo Mint propio) ----------
ICON = 96


def glyph_icon(cp, size=ICON, px=84):
    big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    f = ImageFont.truetype(NERD, px * SS)
    d = ImageDraw.Draw(big)
    x1, y1, x2, y2 = d.textbbox((0, 0), chr(cp), font=f)
    d.text(((size * SS - (x2 - x1)) / 2 - x1, (size * SS - (y2 - y1)) / 2 - y1), chr(cp), font=f, fill=FG)
    return big.resize((size, size), Image.LANCZOS)


def icon_mint(size=ICON):
    """Logo Mint al estilo OpenMono: marco cuadrado + 'm' de barras + cursor azul."""
    u = size * SS
    big = Image.new("RGBA", (u, u), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    s = u / 24.0
    d.rectangle((1.75 * s, 1.75 * s, 22.25 * s, 22.25 * s), outline=FG, width=int(1.7 * s))
    w = int(2.4 * s)
    d.rectangle((5.5 * s - w / 2, 8.5 * s - w / 2, 18.5 * s + w / 2, 8.5 * s + w / 2), fill=FG)     # barra superior
    for x in (5.5, 12.0, 18.5):                                                                       # tres patas
        d.rectangle((x * s - w / 2, 8.5 * s - w / 2, x * s + w / 2, 16.5 * s), fill=FG)
    d.rectangle((5.5 * s - w / 2, 18.4 * s, 11.5 * s, 20.2 * s), fill=ACC)                            # cursor
    return big.resize((size, size), Image.LANCZOS)


icons = [icon_mint(), glyph_icon(0xF17A), glyph_icon(0xF013), glyph_icon(0xF2DB)]   # Mint, Windows, engrane, chip
labels = ["Linux Mint", "Windows", "Advanced options", "UEFI Firmware"]


def fit(text, maxw):
    s = 32
    f = ImageFont.truetype(OM_MED, s)
    while f.getlength(text) > maxw and s > 18:
        s -= 2
        f = ImageFont.truetype(OM_MED, s)
    return f


for i, (ic, lab) in enumerate(zip(icons, labels)):
    card = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    card.alpha_composite(ic, ((CW - ICON) // 2, 46))
    f = fit(lab, CW - 40)
    d.text(((CW - f.getlength(lab)) / 2, CH - 88), lab, font=f, fill=FG)
    to_portrait(card).save("%s/card%d.png" % (OUT, i))


# ---------- titulo y pista ----------
def title_img():
    f = ImageFont.truetype(OM_MED, 44)
    parts = [("~/boot", DIM), (" > ", ACC), ("select a system", FG)]
    w = int(sum(f.getlength(t) for t, c in parts)) + 40
    im = Image.new("RGBA", (w, 76), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 8
    for t, c in parts:
        d.text((x, 8), t, font=f, fill=c)
        x += f.getlength(t)
    d.rectangle((x + 6, 12, x + 24, 56), fill=ACC)            # cursor de bloque
    return im


def hint_img():
    fw = ImageFont.truetype(OM_REG, 24)
    parts = [("▲", ACC), (" Up: move left", DIM), ("      ", DIM), ("▼", ACC), (" Down: move right", DIM),
             ("      ", DIM), ("Enter", ACC), (": boot", DIM)]
    width = int(sum(fw.getlength(t) for t, c in parts)) + 24
    im = Image.new("RGBA", (width, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 12
    for t, c in parts:
        d.text((x, 8), t, font=fw, fill=c)
        x += fw.getlength(t)
    return im


title, hint = title_img(), hint_img()
tx, ty = (W - title.width) // 2, 190
hx, hy = (W - hint.width) // 2, LY0 + CH + 80
to_portrait(title).save(OUT + "/title.png")
to_portrait(hint).save(OUT + "/hint.png")
tp = pos_portrait(tx, ty, title.width, title.height)
hp = pos_portrait(hx, hy, hint.width, hint.height)

# ---------- theme.txt ----------
cx, cy = H - (LY0 + CH), LX0
ITEM_H = CW - 2 * R
SPACING = (CW + GAP) - ITEM_H
theme = '''# OpenMono GRUB theme "cards": framebuffer vertical (1080x1920), pre-girado para leerse derecho en horizontal.
# Los nombres e iconos son imagenes (GRUB no gira texto); el texto de GRUB va del color de la tarjeta (invisible).
# GRUB pinta los componentes declarados despues POR DEBAJO de los anteriores.
desktop-image: "background.png"
desktop-color: "%s"
title-text: ""
terminal-font: "%s"
terminal-left: "5%%"
terminal-top: "5%%"
terminal-width: "90%%"
terminal-height: "90%%"
terminal-border: "0"
''' % (HEX(BG), F22)
for i in range(N):
    px, py = pos_portrait(LX0 + i * (CW + GAP), LY0, CW, CH)
    theme += '\n+ image {\n    left = %d\n    top = %d\n    file = "card%d.png"\n}\n' % (px, py, i)
theme += '\n+ image {\n    left = %d\n    top = %d\n    file = "title.png"\n}\n' % tp
theme += '\n+ image {\n    left = %d\n    top = %d\n    file = "hint.png"\n}\n' % hp
theme += '''
+ boot_menu {
    left = %d
    top = %d
    width = %d
    height = %d
    item_font = "%s"
    selected_item_font = "%s"
    item_color = "%s"
    selected_item_color = "%s"
    item_height = %d
    item_padding = 0
    item_spacing = %d
    item_icon_space = 0
    icon_width = 1
    icon_height = 1
    item_pixmap_style = "item_*.png"
    selected_item_pixmap_style = "select_*.png"
    scrollbar = false
}
''' % (cx, cy, CH, N * (CW + GAP) + 20, F22, F22, HEX(SURF), HEX(SEL_FILL), ITEM_H, SPACING)
open(OUT + "/theme.txt", "w").write(theme)

# ---------- vista previa horizontal (2a entrada seleccionada) ----------
prev = bgl.copy()
for i in range(N):
    lx = LX0 + i * (CW + GAP)
    d = ImageDraw.Draw(prev)
    sel = (i == 0)
    d.rectangle((lx, LY0, lx + CW - 1, LY0 + CH - 1), fill=SEL_FILL if sel else SURF, outline=ACC if sel else LINE,
                width=4 if sel else 2)
    prev.alpha_composite(Image.open("%s/card%d.png" % (OUT, i)).rotate(90, expand=True), (lx, LY0))
prev.alpha_composite(title, (tx, ty))
prev.alpha_composite(hint, (hx, hy))
prev.convert("RGB").resize((1280, 720), Image.LANCZOS).save(HERE + "/../../docs/screenshots/grub.png")
print("ok: item_height", ITEM_H, "spacing", SPACING, "| fuente", F22)
