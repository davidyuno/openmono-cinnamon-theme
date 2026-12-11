#!/usr/bin/env python3
"""Fondo OpenMono 'puntos' = el mismo del menu de GRUB, en horizontal y a 4K: negro #0c0c0c, rejilla de puntos,
y abajo a la derecha un bloque de 12x5 celdas con el prompt > y el cursor azul. Solo usa cairo.
  python3 make-openmono-dots.py [salida.png]"""
import cairo, sys, os
W, H, U = 3840, 2160, 60            # U = lado de celda; a 2560/1920 de ancho equivale a 40/30 px
rgb = lambda t: tuple(v / 255 for v in t)
BG, DOT, GRID, LINE, GREY, ACC = (12,12,12), (75,75,75), (30,30,30), (75,75,75), (143,143,143), (107,143,255)
s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
c.set_antialias(cairo.ANTIALIAS_NONE)
c.set_source_rgb(*rgb(BG)); c.paint()
c.set_source_rgb(*rgb(DOT)); d = max(2, U // 20)
for y in range(U // 2 - d // 2, H, U):
    for x in range(U // 2 - d // 2, W, U): c.rectangle(x, y, d, d)
c.fill()
bx, by = W - U * 12 - 2 * U, H - U * 5 - 2 * U          # bloque de celdas
c.set_line_width(1); c.set_source_rgb(*rgb(GRID))
for i in range(13): c.move_to(bx + i * U + .5, by); c.line_to(bx + i * U + .5, by + 5 * U)
for j in range(6): c.move_to(bx, by + j * U + .5); c.line_to(bx + 12 * U, by + j * U + .5)
c.stroke(); c.set_source_rgb(*rgb(LINE)); c.set_line_width(2); c.rectangle(bx, by, 12 * U, 5 * U); c.stroke()
c.set_source_rgb(*rgb(GREY))
for col, row in [(1, 1), (2, 2), (1, 3)]: c.rectangle(bx + col * U, by + row * U, U, U)   # chevron >
c.fill(); c.set_source_rgb(*rgb(ACC)); c.rectangle(bx + 4 * U, by + 2 * U, U, 2 * U); c.fill()  # cursor
out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.local/share/openmono-theme/wallpapers/OpenMono/grid-dots.png")
s.write_to_png(out); print(out)
