#!/usr/bin/env python3
"""Tema de sonidos OpenMono a partir de Kenney Interface Sounds (CC0).

  python3 build-openmono-sounds.py          -> crea ~/.local/share/sounds/openmono y escribe sounds-mapa.md
  python3 build-openmono-sounds.py --apply  -> ademas lo activa en Cinnamon (respaldo en ~/.local/share/openmono-theme-backup)
  python3 build-openmono-sounds.py --demo   -> reproduce uno por uno, indicando cuando sonaria
"""
import os, re, subprocess, sys, time

SRC = os.path.expanduser("~/.local/share/openmono-theme/sounds-src")
OUT = os.path.expanduser("~/.local/share/sounds/openmono")
PEAK_DB = -10.0
PITCH = 0.78     # <1 baja el tono (y alarga un poco)
LOWPASS = 2400   # Hz: recorta los agudos (dos etapas)


# (nombre freedesktop, archivo kenney, cuando suena, activo_hoy)  -- activo_hoy: True/False/None (None = lo disparan apps, no Cinnamon)
M = [
 ("desktop-login",        "select_006",       "Al iniciar sesion: cuando aparece el escritorio", True),
 ("desktop-logout",       "minimize_005",     "Al cerrar sesion, reiniciar o apagar", True),
 ("power-plug",           "confirmation_001", "Al conectar el cargador", True),
 ("power-unplug",         "back_002",         "Al desconectar el cargador", True),
 ("button-pressed",       "tick_001",         "Al acomodar una ventana en mosaico (arrastrarla a un borde o Super+flecha)", True),
 ("button-pressed-modifier", "toggle_002",    "Al cambiar de espacio de trabajo", True),
 ("message-new-instant",  "glass_001",        "Cuando llega una notificacion", True),
 ("maximize",             "maximize_003",     "Al maximizar una ventana", False),
 ("unmaximize",           "minimize_007",     "Al restaurar una ventana maximizada", False),
 ("minimize",             "minimize_003",     "Al minimizar una ventana", False),
 ("map",                  "open_003",         "Al abrirse una ventana nueva", False),
 ("close",                "close_003",        "Al cerrar una ventana", False),
 ("audio-volume-change",  "tick_004",         "Al subir o bajar el volumen con las teclas", None),
 ("bell",                 "bong_001",         "Pitido del terminal (Ctrl+G, Tab sin opciones, error de teclado)", None),
 ("bell-window-system",   "bong_001",         "Aviso de ventana (algunas apps cuando necesitan atencion)", None),
 ("dialog-error",         "error_003",        "Dialogo de error", None),
 ("dialog-error-serious", "error_005",        "Error grave", None),
 ("dialog-error-critical","error_006",        "Error critico", None),
 ("dialog-warning",       "error_001",        "Dialogo de advertencia", None),
 ("dialog-warning-auth",  "error_004",        "Autenticacion fallida (contrasena incorrecta en un dialogo)", None),
 ("dialog-information",   "pluck_001",        "Dialogo informativo", None),
 ("dialog-question",      "question_001",     "Dialogo que hace una pregunta", None),
 ("battery-low",          "error_007",        "Bateria baja", None),
 ("battery-caution",      "error_008",        "Bateria casi agotada", None),
 ("battery-full",         "confirmation_004", "Bateria completamente cargada", None),
 ("device-added",         "open_002",         "Al conectar un USB, tarjeta SD u otro dispositivo", None),
 ("device-removed",       "close_002",        "Al desconectar un dispositivo", None),
 ("trash-empty",          "drop_004",         "Al vaciar la papelera", None),
 ("completion-success",   "confirmation_002", "Una tarea termina bien", None),
 ("outcome-success",      "confirmation_002", "Operacion exitosa", None),
 ("completion-fail",      "error_002",        "Una tarea falla", None),
 ("outcome-failure",      "error_002",        "Operacion fallida", None),
 ("completion-partial",   "confirmation_003", "Una tarea termina parcialmente", None),
 ("completion-rotation",  "scroll_003",       "Al terminar la rotacion de pantalla", None),
 ("complete-media-burn",  "confirmation_004", "Termina de grabarse un disco", None),
 ("complete-media-error", "error_002",        "Falla al grabar un disco", None),
 ("message-sent-instant", "select_003",       "Al enviar un mensaje (apps de chat)", None),
 ("message-contact-in",   "open_001",         "Un contacto se conecta (apps de chat)", None),
 ("message-contact-out",  "close_001",        "Un contacto se desconecta (apps de chat)", None),
 ("message-attention",    "glass_005",        "Un mensaje pide atencion", None),
 ("message-highlight",    "glass_003",        "Te mencionan en un chat", None),
 ("alarm-clock-elapsed",  "glass_004",        "Suena una alarma o temporizador", None),
 ("phone-incoming-call",  "scroll_002",       "Llamada entrante", None),
 ("service-login",        "open_004",         "Un servicio inicia sesion", None),
 ("service-logout",       "close_004",        "Un servicio cierra sesion", None),
 ("media-insert-request", "question_002",     "El sistema pide insertar un medio", None),
 ("game-over-winner",     "confirmation_004", "Fin de partida: ganas", None),
 ("game-over-loser",      "error_005",        "Fin de partida: pierdes", None),
 ("theme-demo",           "confirmation_002", "Vista previa del tema", None),
]
# claves de org.cinnamon.sounds -> nombre del tema
CINNAMON = {"login": "desktop-login", "logout": "desktop-logout", "plug": "power-plug", "unplug": "power-unplug",
            "tile": "button-pressed", "switch": "button-pressed-modifier", "notification": "message-new-instant",
            "maximize": "maximize", "unmaximize": "unmaximize", "minimize": "minimize", "map": "map", "close": "close"}


def sample_rate(path):
    return int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate",
                               "-of", "csv=p=0", path], capture_output=True, text=True).stdout or 44100)


def tone_chain(path):
    return "asetrate=%d,aresample=44100,lowpass=f=%d,lowpass=f=%d,highpass=f=50" % (int(sample_rate(path) * PITCH), LOWPASS, LOWPASS)


def gain_db(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", tone_chain(path) + ",volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"max_volume:\s*(-?[\d.]+) dB", r.stderr)
    return max(min(PEAK_DB - float(m.group(1)), 24.0), -24.0) if m else 0.0


def build():
    os.makedirs(OUT + "/stereo", exist_ok=True)
    open(OUT + "/index.theme", "w").write(
        "[Sound Theme]\nName=OpenMono\nComment=OpenMono: sonidos digitales cortos (Kenney Interface Sounds, CC0)\n"
        "Inherits=freedesktop\nDirectories=stereo\nExample=theme-demo\n\n[stereo]\nOutputProfile=stereo\n")
    cache = {}
    for name, kn, _, _ in M:
        src = "%s/%s.wav" % (SRC, kn)
        if not os.path.exists(src):
            sys.exit("falta " + src)
        g = cache.setdefault(kn, gain_db(src))
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                   capture_output=True, text=True).stdout or 0.1)
        dur = dur / PITCH
        af = "%s,volume=%.2fdB,afade=t=in:d=0.004,afade=t=out:st=%.3f:d=0.015" % (tone_chain(src), g, max(dur - 0.015, 0))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ac", "2", "-ar", "44100",
                        "-c:a", "libvorbis", "-q:a", "5", "%s/stereo/%s.oga" % (OUT, name)], check=True)
    with open(os.path.expanduser("~/.local/share/openmono-theme/sounds-mapa.md"), "w") as f:
        f.write("# Sonidos OpenMono (Kenney Interface Sounds, CC0)\n\n| Evento | Sonido | Cuando suena | Activo hoy |\n|---|---|---|---|\n")
        for name, kn, when, on in M:
            f.write("| %s | %s | %s | %s |\n" % (name, kn, when, {True: "si", False: "no (se puede activar)", None: "lo dispara la app"}[on]))
    print("tema creado:", len(M), "sonidos en", OUT)


def apply():
    def gs(*a): subprocess.run(["gsettings", "set", *a], check=True)
    for k, ev in CINNAMON.items():
        gs("org.cinnamon.sounds", k + "-file", "%s/stereo/%s.oga" % (OUT, ev))
    gs("org.gnome.desktop.sound", "theme-name", "openmono")
    gs("org.cinnamon.desktop.sound", "theme-name", "openmono")
    print("activado en Cinnamon (volver: dconf load /org/cinnamon/sounds/ < ~/.local/share/openmono-theme-backup/cinnamon-sounds.dconf)")


def demo(gap=1.6):
    for i, (name, kn, when, on) in enumerate(M, 1):
        print("[%2d/%d] %-24s %-17s -> %s" % (i, len(M), name, kn, when), flush=True)
        subprocess.run(["pw-play", "%s/stereo/%s.oga" % (OUT, name)], check=False)
        time.sleep(gap)


if __name__ == "__main__":
    if "--demo" in sys.argv: demo()
    elif "--apply-only" in sys.argv: apply()
    else:
        build()
        if "--apply" in sys.argv: apply()
