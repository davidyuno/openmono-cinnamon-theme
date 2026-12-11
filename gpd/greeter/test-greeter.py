#!/usr/bin/env python3
"""simula el login: ejecuta el greeter contra un LightDM falso y saca capturas.
  MACGREETER_BG=dots.png python3 test-greeter.py [greeter.py] [output_dir]   (ocupa la pantalla ~8 s; no envia nada real)"""
import os, sys, types, subprocess, runpy
import gi
_orig = gi.require_version
gi.require_version = lambda ns, ver: None if ns == "LightDM" else _orig(ns, ver)
from gi.repository import GLib
import gi.repository as R

class PromptType: QUESTION, SECRET = 0, 1
class MessageType: INFO, ERROR = 0, 1
class User:
    def get_name(self): return "demo"
    def get_real_name(self): return "Demo User"
    def get_image(self): return None
class _UL:
    def get_users(self): return [User()]
class UserList:
    @staticmethod
    def get_instance(): return _UL()
class Greeter:
    def __init__(self): self.cbs = {}; self._in = False
    def connect(self, sig, cb): self.cbs[sig] = cb
    def connect_to_daemon_sync(self): return True
    def get_select_user_hint(self): return "demo"
    def get_in_authentication(self): return self._in
    def authenticate(self, name):
        self._in = True
        GLib.timeout_add(300, lambda: (self.cbs["show-prompt"](self, "Password: ", PromptType.SECRET), False)[1])
    def cancel_authentication(self): self._in = False
    def respond(self, t): pass
    def get_is_authenticated(self): return False
    def get_default_session_hint(self): return "cinnamon"
    def start_session_sync(self, s): return True
mod = types.ModuleType("LightDM")
mod.Greeter, mod.UserList, mod.PromptType, mod.MessageType = Greeter, UserList, PromptType, MessageType
for n in ("get_can_suspend", "get_can_restart", "get_can_shutdown"): setattr(mod, n, lambda: True)
for n in ("suspend", "restart", "shutdown"): setattr(mod, n, lambda: None)
sys.modules["gi.repository.LightDM"] = mod; R.LightDM = mod

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "openmono-greeter.py")
out = sys.argv[2] if len(sys.argv) > 2 else "."
os.environ.setdefault("MACGREETER_BG", "/usr/share/backgrounds/openmono/OpenMono-dots.png")
ns = runpy.run_path(path, run_name="greeter_test")
app = ns["MacGreeter"]()
Gtk = ns["Gtk"]
def shot(name): subprocess.run(["import", "-window", "root", "-resize", "50%", os.path.join(out, name)])
def typed():
    try:
        app.start_auth("pw")
        GLib.timeout_add(900, lambda: (app.entry.set_text("hunter2x"), False)[1])
    except Exception as e: print("no se pudo escribir:", e)
    return False
GLib.timeout_add(3500, lambda: (shot("login_idle.png"), False)[1])
GLib.timeout_add(4500, typed)
GLib.timeout_add(7000, lambda: (shot("login_typed.png"), False)[1])
GLib.timeout_add(7800, lambda: (Gtk.main_quit(), False)[1])
Gtk.main()
print("simulacion terminada")
