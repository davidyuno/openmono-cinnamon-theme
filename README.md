# OpenMono — tema para Linux Mint Cinnamon

Tema completo, hecho desde cero, basado en el diseño de [openmono.com](https://openmono.com):
grises neutros, celdas cuadradas (radio 0), bordes de 1 px, un solo acento y la fuente
monoespaciada **OpenMono** en toda la interfaz.

## Variantes

Igual que en el sitio, el acento cambia según la familia de la fuente:

| Tema | Modo | Acento |
|---|---|---|
| `OpenMono` | oscuro | azul `#6b8fff` |
| `OpenMono-Light` | claro | azul `#3b5cf6` |
| `OpenMono-Nerd` / `-Light` | oscuro / claro | verde `#7fd88f` / `#2f8a4b` |
| `OpenMono-Kinky` / `-Light` | oscuro / claro | rosa `#f64aab` / `#c83d8b` |

## Qué incluye

| Parte | Archivo | Cubre |
|---|---|---|
| Escritorio Cinnamon | `cinnamon/cinnamon.css` | panel, menú, applets, lista de ventanas, calendario, notificaciones, OSD, alt-tab, expo, diálogos, desklets, Looking Glass |
| Bordes de ventana | `metacity-1/metacity-theme-3.xml` | Muffin: barra de título, botones dibujados como glifos, maximizado y en mosaico |
| Apps GTK 3 | `gtk-3.0/gtk.css` | Nemo, xed, Configuración, Mint Update, etc. (más reglas propias de Nemo y xed) |
| Apps GTK 4 / libadwaita | `gtk-4.0/gtk.css` | se enlaza en `~/.config/gtk-4.0` para que libadwaita también lo use |
| Apps GTK 2 | `gtk-2.0/gtkrc` | apps antiguas, sin motores extra |
| Terminal | perfil de GNOME Terminal | fuente OpenMono Nerd, paleta "opencode" del sitio |
| Editor | esquema GtkSourceView | xed, gedit, gnome-text-editor |
| Fondos | 4 diseños × 6 variantes, 4K | `grid` (cuadrícula de celdas), `tree` (la terminal ámbar del sitio), `glyphs` (campo de glifos), `weights` (los 9 grosores). Aparecen en Configuración → Fondos |
| Pantalla de bloqueo | reglas `.csstage` en `gtk-3.0/gtk.css` | cinnamon-screensaver: campo de contraseña, avatar, botones, paneles; reloj en OpenMono Thin |
| Pantalla de login | slick-greeter | opcional, con `--greeter`: tema, fuente, iconos y fondo |
| Flatpak | overrides | las apps Flatpak también ven el tema |

## Instalar (en Linux Mint)

```bash
cd openmono-cinnamon-theme
./install.sh                       # instala todo y aplica OpenMono (oscuro)
./install.sh -v OpenMono-Light     # otra variante
./install.sh -w tree               # fondo: grid | tree | glyphs | weights
./install.sh --greeter             # además, la pantalla de login (pide sudo)
```

Luego recarga Cinnamon con **Ctrl+Alt+Esc**, o cierra sesión.

Recomendado: `sudo apt install papirus-icon-theme` antes de instalar. El instalador
detecta Papirus y lo aplica; si no está, usa los iconos grises de Mint.

Otras opciones: `--list`, `--no-apply` (solo copia archivos), `--no-fonts`,
`--no-terminal`, `--no-wallpaper`, `--no-gtk4`, `--no-flatpak`.

### Desinstalar

```bash
./install.sh --uninstall
```

Borra los temas, deshace el enlace de GTK 4 (restaura tu `gtk.css` anterior si había
uno) y devuelve la apariencia a los valores por defecto. Deja las fuentes y el perfil
de terminal.

## Modificar

Todo se genera desde `src/` con una sola paleta en `build.py`:

```bash
python3 build.py              # regenera dist/ (las 6 variantes)
python3 build.py OpenMono     # solo una
```

- Colores: `GREYS`, `ACCENTS` y `SEMANTIC` en `build.py` (los valores salen del CSS del sitio).
- Para añadir una variante, agrega una línea en `VARIANTS`.
- Las plantillas (`*.in`) usan `{{clave}}`, `{{clave@0.3}}` (rgba), `{{mix:a:b:0.2}}`
  y bloques `{{#dark}}…{{/dark}}` / `{{#light}}…{{/light}}`.
- Para generar los PNG (miniatura, fondos) hace falta `rsvg-convert` (`sudo apt install librsvg2-bin`)
  y la fuente OpenMono instalada (los fondos llevan texto). Los de `dist/` ya vienen generados.

## Créditos

- Fuente OpenMono, de Anomaly — [SIL Open Font License 1.1](https://github.com/anomalyco/openmono).
  El instalador la descarga del release oficial; no se redistribuye aquí.
- Paleta y estilo tomados de openmono.com. Este tema no es un proyecto oficial de Anomaly.
