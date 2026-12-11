# OpenMono for Linux Mint Cinnamon

A complete desktop theme, built from scratch, based on the look of
[openmono.com](https://openmono.com): neutral greys, square cells (zero border
radius), 1 px rules, a single accent colour, and the **OpenMono** monospace font
across the whole interface.

![OpenMono dark](docs/screenshots/dark.png)
![OpenMono light](docs/screenshots/light.png)

> These screenshots are GTK 4 widgets rendered with the theme. Screenshots of the
> Cinnamon panel, menu and lock screen are still to come. Contributions welcome.

## Variants

As on the website, the accent colour follows the font family: OpenMono (blue),
OpenMono Nerd (green) and OpenMono Kinky (pink). Each comes in dark and light.

| Theme | Mode | Accent |
|---|---|---|
| `OpenMono` / `OpenMono-Light` | dark / light | blue `#6b8fff` / `#3b5cf6` |
| `OpenMono-Nerd` / `-Light` | dark / light | green `#7fd88f` / `#2f8a4b` |
| `OpenMono-Kinky` / `-Light` | dark / light | pink `#f64aab` / `#c83d8b` |

![All six variants](docs/screenshots/variants.png)

## What's included

| Part | File | Covers |
|---|---|---|
| Cinnamon desktop | `cinnamon/cinnamon.css` | panel, menu, applets, window list, calendar, notifications, OSD, alt-tab, expo, dialogs, desklets, Looking Glass |
| Window borders | `metacity-1/metacity-theme-3.xml` | Muffin title bars, buttons drawn as glyphs, maximized and tiled states |
| GTK 3 apps | `gtk-3.0/gtk.css` | Nemo, xed, System Settings, Update Manager and more, with extra rules for Nemo and xed |
| GTK 4 / libadwaita apps | `gtk-4.0/gtk.css` | linked into `~/.config/gtk-4.0` so libadwaita apps follow the theme too |
| GTK 2 apps | `gtk-2.0/gtkrc` | legacy apps, no extra engines needed |
| Lock screen | `.csstage` rules in `gtk-3.0/gtk.css` | cinnamon-screensaver: password field, avatar, buttons and panels; clock in OpenMono Thin |
| Login screen | slick-greeter | optional, with `--greeter`: theme, font, icons and background |
| Terminal | GNOME Terminal profile | OpenMono Nerd font, the site's "opencode" palette |
| Text editor | GtkSourceView scheme | xed, gedit, GNOME Text Editor |
| Wallpapers | 4 designs × 6 variants, 4K | shown in System Settings → Backgrounds |
| Flatpak | overrides | Flatpak apps see the theme too |

## Wallpapers

`grid` (the site's cell grid), `tree` (the site's amber terminal, paper scheme in
light variants), `glyphs` (a field of box-drawing glyphs) and `weights` (all nine
weights of the font). Each one is rendered for every variant.

![Wallpapers](docs/screenshots/wallpapers.png)

## Install (on Linux Mint)

```bash
git clone https://github.com/davidyuno/openmono-cinnamon-theme
cd openmono-cinnamon-theme
./install.sh                       # install everything and apply OpenMono (dark)
./install.sh -v OpenMono-Light     # pick another variant
./install.sh -w tree               # wallpaper: grid | tree | glyphs | weights
./install.sh --greeter             # also theme the login screen (asks for sudo)
```

Then reload Cinnamon with **Ctrl+Alt+Esc**, or log out and back in.

Recommended: run `sudo apt install papirus-icon-theme` first. The installer
detects Papirus and applies it; without it, it falls back to Mint's grey icons.

The installer downloads the OpenMono fonts from the official release. It also sets
the UI, document, monospace, title bar, desktop and lock screen clock fonts.

Other options: `--list`, `--no-apply` (copy files only), `--no-fonts`,
`--no-terminal`, `--no-wallpaper`, `--no-gtk4`, `--no-flatpak`.

### Uninstall

```bash
./install.sh --uninstall
```

This removes the themes, unlinks GTK 4 (restoring your previous `gtk.css` if there
was one), removes the wallpapers from the Backgrounds picker and resets appearance
settings to their defaults. Fonts and the terminal profile are kept.

## Customize

Everything is generated from `src/` with a single palette in `build.py`:

```bash
python3 build.py              # regenerate dist/ (all six variants)
python3 build.py OpenMono     # just one
```

- Colours live in `GREYS`, `ACCENTS` and `SEMANTIC` in `build.py`. The values come from the website's CSS.
- To add a variant, add a line to `VARIANTS`.
- Templates (`*.in`) use `{{key}}`, `{{key@0.3}}` (rgba), `{{mix:a:b:0.2}}`
  and `{{#dark}}…{{/dark}}` / `{{#light}}…{{/light}}` blocks.
- Rendering the PNGs (thumbnail, wallpapers) needs `rsvg-convert`
  (`sudo apt install librsvg2-bin`) and the OpenMono font installed, because the
  wallpapers contain text. The PNGs in `dist/` are already built.

## Desktop extras

The theme alone covers GTK, Cinnamon and window borders. These go further (user level, no sudo):

```bash
./install.sh                      # theme and fonts first
./install-desktop.sh              # icons, menu logo, OSD, sounds, dotted wallpaper
./install-desktop.sh --all        # + 5 % brightness keys, DD/MM/YY clock, restyled applets
```

| Part | What it does |
|---|---|
| `OpenMono-Cursors` | Pointer theme: sharp shapes, the cell spinner as the busy cursor |
| `OpenMono-Icons` | Generated on your machine from the OpenMono Nerd glyphs (status, actions, places, devices, system apps as square tiles). Inherits Papirus-Dark; brand logos are left alone |
| `openmono-osd@local` | Volume / brightness popup with a percentage and a square bar |
| Application menu | Square lock / log out / shut down buttons (part of the theme itself) |
| Sounds | `openmono` sound theme: Kenney Interface Sounds, pitched down and low-passed |
| Wallpaper | Dotted grid with the prompt cursor, same as the GRUB menu |
| `--brightness` | Brightness keys in exact 5 % steps |
| `--clock` | Panel clock `HH:MM  DD/MM/YY` |
| `--applets` | Battery and quick-settings applets, sysmonitor ring colours (replaces local copies, backed up) |

Settings are dumped to `~/.local/share/openmono-theme-backup/<date>/` before anything changes.
`desktop/apps/` has matching snippets for Qt (qt5ct), Alacritty, VS Code and the GTK 3 password
prompt; copy them by hand.

## Boot, login and lock screen (GPD MicroPC 2)

`gpd/install-system.sh` needs root and was written for a GPD MicroPC 2, whose panel is
natively portrait (1080x1920).

![GRUB cards](docs/screenshots/grub.png)

```bash
sudo ./gpd/install-system.sh --greeter      # LightDM greeter, falls back to slick-greeter
sudo ./gpd/install-system.sh --grub         # ONLY for portrait framebuffers: images are pre-rotated
sudo ./gpd/install-system.sh --plymouth     # boot / shutdown spinner
sudo ./gpd/install-system.sh --lockscreen   # lighter lock screen shade, so the wallpaper shows
sudo ./gpd/install-system.sh --undo
```

On the GRUB menu **Up** moves left and **Down** moves right. To change it, edit
`gpd/grub/build-grub-openmono.py` (needs Pillow and `grub-mkfont`) and run it again.

**Status:** `install-desktop.sh` was run end to end in a throwaway `HOME`. `gpd/install-system.sh`
packages scripts that were used on the author's machine but has not been run in this form: read it
before using it. The GTK 3 password prompt snippet has not been verified visually.

## Mac-like layout

Menu bar, Plank dock, Mission Control and Launchpad in the OpenMono style: see [`macos/`](macos/README.md).

## License

The theme is licensed under the [GNU General Public License v3.0](LICENSE).

The OpenMono font is by Anomaly, under the
[SIL Open Font License 1.1](https://github.com/anomalyco/openmono). It is not
included in this repository: the installer downloads it from the official release.

The palette and style are based on openmono.com. This is not an official Anomaly project.

Third-party pieces: the sounds are [Kenney Interface Sounds](https://kenney.nl/assets/interface-sounds)
(CC0, see `desktop/sounds/KENNEY-LICENSE.txt`); `desktop/applets/power@cinnamon.org` is a modified copy
of Cinnamon's power applet (GPL). Icons are rendered locally from the glyphs of the installed font.

## Terminal

`desktop/terminal/install-terminal.sh` themes Ghostty (dark and light), GNOME Terminal, `ls`/eza, tmux and
Claude Code (then pick *OpenMono* in `/theme`).

## Everything at once

`./install-all.sh` installs every piece (theme, mac layout, terminal, VS Code, Firefox, login, boot) and offers to
reboot; `sudo ./install-all.sh --system` runs only the root steps. The new-computer path has not been tried on a
fresh install.
