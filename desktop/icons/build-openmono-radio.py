#!/usr/bin/env python3
"""Wi-Fi and Bluetooth status icons: macOS-like fan and plain rune, in OpenMono colours."""
import math, os, re

ROOT = os.path.expanduser("~/.local/share/icons/OpenMono-Icons/symbolic")
ON, DIM = "#eeeeee", "#4b4b4b"

def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">{body}</svg>\n'

def pt(r, deg, cy=13.6):
    a = math.radians(deg)
    return f"{8 + r * math.sin(a):.2f} {cy - r * math.cos(a):.2f}"

def band(outer, inner, color):
    """one slice of the fan: a ring sector, or the wedge at the tip when inner is 0"""
    d = f"M{pt(outer, -47)}A{outer} {outer} 0 0 1 {pt(outer, 47)}"
    d += f"L{pt(inner, 47)}A{inner} {inner} 0 0 0 {pt(inner, -47)}Z" if inner else "L8 13.6Z"
    return f'<path fill="{color}" d="{d}"/>'

def wifi(level, extra=""):
    parts = [(4.1, 0), (7.7, 5.4), (11.3, 9.0)]
    return svg("".join(band(o, i, ON if n < level else DIM) for n, (o, i) in enumerate(parts)) + extra)

SLASH = f'<path stroke="{ON}" stroke-width="1.5" d="M2.5 2.5L13.5 13.5"/>'
LOCK = f'<path fill="{ON}" d="M10.6 11h4.9v4h-4.9z"/><path fill="none" stroke="{ON}" stroke-width="1" d="M11.6 11V9.8h2.9V11"/>'

def rune(color, extra=""):
    return svg(f'<path fill="none" stroke="{color}" stroke-width="1.4" stroke-linejoin="miter" '
               f'd="M4 4.8L11.6 11.4L8 14.6V1.4L11.6 4.6L4 11.2"/>' + extra)

def wifi_for(name):
    if re.search(r"disabled|offline|no-route", name): return wifi(0, SLASH)
    lock = LOCK if "secure" in name or "encrypted" in name else ""
    for key, level in (("signal-none", 0), ("signal-weak", 1), ("signal-ok", 2), ("signal-good", 2), ("acquiring", 1)):
        if key in name: return wifi(level, lock)
    return wifi(3, lock)

def bt_for(name):
    if "disabled" in name: return rune(DIM, SLASH)
    return rune(DIM if "disconnected" in name else ON)

def bell(dot=None):
    """upright macOS-like bell; unread notifications add a dot with a clear ring around it"""
    body = ('M8 1.2C8.6 1.2 9 1.6 9 2.2V2.6C11 3.1 12.3 4.8 12.3 7V10L13.8 11.8V12.5H2.2V11.8'
            'L3.7 10V7C3.7 4.8 5 3.1 7 2.6V2.2C7 1.6 7.4 1.2 8 1.2Z')
    clap = f'<path fill="{ON}" d="M6.3 13.4H9.7C9.5 14.4 8.8 15 8 15S6.5 14.4 6.3 13.4Z"/>'
    if not dot:
        return svg(f'<path fill="{ON}" d="{body}"/>' + clap)
    mask = '<mask id="m"><rect width="16" height="16" fill="#fff"/><circle cx="12" cy="4" r="4.1" fill="#000"/></mask>'
    return svg(f'<defs>{mask}</defs><path fill="{ON}" mask="url(#m)" d="{body}"/>' + clap +
               f'<circle cx="12" cy="4" r="2.8" fill="{dot}"/>')

BELLS = {"empty-notif": None, "low-notif": "#6b8fff", "normal-notif": "#6b8fff",
         "critical-notif": "#ff5f57", "alt-critical-notif": "#6b8fff"}

def main():
    count = 0
    for folder, _, files in os.walk(ROOT):
        for f in files:
            base = f[4:] if f.startswith("xsi-") else f
            if base.startswith("network-wireless"): art = wifi_for(base)
            elif re.match(r"(bluetooth|blueman-(active|tray|disabled))", base): art = bt_for(base)
            else: continue
            open(os.path.join(folder, f), "w").write(art)
            count += 1
    # names the Bluetooth tray icon (blueman) asks for
    for name in ("blueman-active", "blueman-tray", "blueman-disabled", "blueman-active-symbolic",
                 "blueman-tray-symbolic", "blueman-disabled-symbolic"):
        os.makedirs(ROOT + "/status", exist_ok=True)
        open(f"{ROOT}/status/{name}.svg", "w").write(bt_for(name))
    for name, dot in BELLS.items():
        for n in (name, name + "-symbolic"):
            open(f"{ROOT}/status/{n}.svg", "w").write(bell(dot))
    print("status icons:", count + 6 + 2 * len(BELLS))

if __name__ == "__main__":
    main()
