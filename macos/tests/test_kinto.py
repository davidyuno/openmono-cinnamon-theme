#!/usr/bin/env python3
"""Replay physical Mac-position keys through the Kinto config and check the desktop is bound to the result."""
import ast, os, re, subprocess, sys

CONFIG = os.environ.get("KINTO_CONFIG", "/etc/xkeysnail/kinto.py")
EXT = os.path.expanduser("~/.local/share/cinnamon/extensions/openmono-desktop@local/extension.js")
SIDES = {"C": ("ctrl", None), "LC": ("ctrl", "L"), "RC": ("ctrl", "R"), "M": ("alt", None), "Alt": ("alt", None),
         "LAlt": ("alt", "L"), "RAlt": ("alt", "R"), "Super": ("super", None), "Win": ("super", None),
         "LSuper": ("super", "L"), "RSuper": ("super", "R"), "Shift": ("shift", None),
         "LShift": ("shift", "L"), "RShift": ("shift", "R")}
modmaps, keymaps = [], []

def K(text):
    parts = text.split("-")
    return (tuple(SIDES[p] for p in parts[:-1]), parts[-1].lower())

class Keys:
    def __getattr__(self, name): return name

def noop(*a, **k): return None

def load():
    src = re.sub(r"(?m)^\s*(from|import) xkeysnail.*$", "", open(CONFIG).read())
    ns = {"re": re, "K": K, "Key": Keys(), "pass_through_key": "PASS", "escape_next_key": "ESCAPE",
          "define_modmap": lambda m: modmaps.append((None, m)),
          "define_conditional_modmap": lambda c, m: modmaps.append((c, m)),
          "define_keymap": lambda c, m, name=None: keymaps.append((c, m))}
    for extra in ("define_multipurpose_modmap", "define_conditional_multipurpose_modmap", "define_timeout",
                  "launch", "sleep", "with_mark", "set_mark", "with_or_set_mark", "ignore_key"):
        ns[extra] = noop
    exec(compile(src, CONFIG, "exec"), ns)

def applies(cond, wm):
    if cond is None: return True
    return bool(cond.search(wm)) if hasattr(cond, "search") else bool(cond(wm))

PHYSICAL = {"cmd": "LEFT_ALT", "control": "LEFT_CTRL", "option": "LEFT_META", "shift": "LEFT_SHIFT"}
LOGICAL = {"LEFT_ALT": ("alt", "L"), "RIGHT_ALT": ("alt", "R"), "LEFT_CTRL": ("ctrl", "L"), "RIGHT_CTRL": ("ctrl", "R"),
           "LEFT_META": ("super", "L"), "RIGHT_META": ("super", "R"), "LEFT_SHIFT": ("shift", "L")}

def translate(combo, wm):
    *mods, key = combo.split("+")
    pressed = []
    for m in mods:
        code = PHYSICAL[m]
        for cond, table in modmaps:
            if applies(cond, wm) and code in table:
                code = table[code]; break
        pressed.append(LOGICAL[code])
    key = key.lower()
    for cond, table in keymaps:
        if not applies(cond, wm): continue
        for src, dst in table.items():
            if not isinstance(src, tuple) or src[1] != key or len(src[0]) != len(pressed): continue
            left = list(pressed)
            for kind, side in src[0]:
                hit = next((p for p in left if p[0] == kind and side in (None, p[1])), None)
                if hit is None: break
                left.remove(hit)
            else:
                if dst == "PASS": return pressed, key
                if isinstance(dst, list): dst = dst[0]
                return list(dst[0]), dst[1]
    return pressed, key

SHIFTED = {"key_3": "numbersign", "3": "numbersign", "key_4": "dollar", "4": "dollar"}

def norm(mods, key):
    key = {"above_tab": "grave"}.get(key, key)
    if "shift" in mods: key = SHIFTED.get(key, key)
    return (frozenset(mods), key)

def accel(text):
    mods = [{"primary": "ctrl", "control": "ctrl"}.get(m.lower(), m.lower()) for m in re.findall(r"<(\w+)>", text)]
    return norm(mods, re.sub(r"<\w+>", "", text).lower())

def gs(schema, key):
    out = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True, check=True).stdout.strip()
    return [] if out.startswith("@as") else ast.literal_eval(out)

def hotkeys():
    return {m.group(1): m.group(2).split("::") for m in re.finditer(r"'(om-[a-z]+)':\s*\['([^']+)'", open(EXT).read())}

WM = "org.cinnamon.desktop.keybindings.wm"
MEDIA = "org.cinnamon.desktop.keybindings.media-keys"
CUSTOM = "org.cinnamon.desktop.keybindings.custom-keybinding:/org/cinnamon/desktop/keybindings/custom-keybindings/"

def main():
    load()
    ext = hotkeys()
    cases = [  # mac action, physical keys, accepted bindings
        ("Spotlight / Launchpad", "cmd+space", ext["om-launchpad"]),
        ("Mission Control", "control+up", ext["om-mission"]),
        ("App Expose", "control+down", ext["om-expose"]),
        ("Show desktop", "cmd+f3", ext["om-desktop"]),
        ("Space left", "control+left", gs(WM, "switch-to-workspace-left")),
        ("Space right", "control+right", gs(WM, "switch-to-workspace-right")),
        ("Switch app", "cmd+tab", gs(WM, "switch-windows")),
        ("Switch app back", "cmd+shift+tab", gs(WM, "switch-windows-backward")),
        ("Same app windows", "cmd+grave", gs(WM, "switch-group")),
        ("Quit", "cmd+q", gs(WM, "close")),
        ("Minimize", "cmd+h", gs(WM, "minimize")),
        ("Lock screen", "cmd+control+q", gs(MEDIA, "screensaver")),
        ("Screenshot", "cmd+shift+3", gs(CUSTOM + "om-shot/", "binding")),
        ("Area screenshot", "cmd+shift+4", gs(CUSTOM + "om-shot-area/", "binding")),
        ("New terminal", "cmd+option+t", gs(MEDIA, "terminal")),
        ("New tab (app gets Ctrl+T)", "cmd+t", ["<Primary>t"]),
    ]
    everything = [accel(a) for s in (WM, MEDIA) for k in
                  subprocess.run(["gsettings", "list-keys", s], capture_output=True, text=True).stdout.split()
                  for a in (gs(s, k) if k != "custom-list" else []) if isinstance(a, str) and a.startswith("<")]
    custom = "org.cinnamon.desktop.keybindings.custom-keybinding:/org/cinnamon/desktop/keybindings/custom-keybindings/"
    for name in gs("org.cinnamon.desktop.keybindings", "custom-list"):
        if name != "__dummy__": everything += [accel(a) for a in gs(custom + name + "/", "binding")]
    failed = 0
    for label, wm in (("app", "firefox"), ("terminal", "com.mitchellh.ghostty")):
        for name, keys, accepted in cases:
            mods, key = translate(keys, wm)
            got = norm([m[0] for m in mods], key)
            if name.startswith("New tab"):
                # the app (or ghostty, as Ctrl+Shift+T) must receive it: no desktop shortcut may grab it
                ok = got not in everything and got[1] == "t" and "ctrl" in got[0]
            else:
                ok = got in [accel(a) for a in accepted]
            if name == "Quit" and label == "app":
                ok = ok or got == norm(["ctrl"], "q")        # Firefox quits on Ctrl+Q itself
            failed += not ok
            shown = "".join(f"<{m[0]}>" for m in mods) + key
            print(f"{'PASS' if ok else 'FAIL'}  {label:8} {name:26} {keys:15} -> {shown}")
    # copy / paste / interrupt must reach the program as it expects them
    edit = [("app", "firefox", "cmd+c", ["ctrl"], "c"), ("app", "firefox", "cmd+v", ["ctrl"], "v"),
            ("terminal", "com.mitchellh.ghostty", "cmd+c", ["ctrl", "shift"], "c"),
            ("terminal", "com.mitchellh.ghostty", "cmd+v", ["ctrl", "shift"], "v"),
            ("terminal", "com.mitchellh.ghostty", "control+c", ["ctrl"], "c")]
    for label, wm, keys, want_mods, want_key in edit:
        mods, key = translate(keys, wm)
        ok = norm([m[0] for m in mods], key) == norm(want_mods, want_key)
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {label:8} {'Edit':26} {keys:15} -> {''.join(f'<{m[0]}>' for m in mods)}{key}")
    print("failed:", failed)
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
