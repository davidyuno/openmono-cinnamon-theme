#!/usr/bin/env python3
"""OpenMono LightDM greeter (GTK3): square avatar and fields, dotted background, big clock,
fingerprint prompt and power buttons. The wrapper falls back to slick-greeter if it exits with an error."""
import os
import sys
import time
import math
import traceback

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("LightDM", "1")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, LightDM, Pango  # noqa: E402
import cairo  # noqa: E402

BACKGROUND = os.environ.get("MACGREETER_BG", "/usr/share/backgrounds/openmono/OpenMono-dots.png")
DEFAULT_SESSION = "cinnamon"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def log(*a):
    print("[openmono-greeter]", *a, file=sys.stderr, flush=True)


CSS = """
window.macgreeter {{ background-color: #0c0c0c; }}
.time {{ font-family: "OpenMono"; font-weight: 300; font-size: {t}px; color: #eeeeee;
        text-shadow: 0 2px {sh}px rgba(12,12,12,0.7); }}
.date {{ font-family: "OpenMono"; font-weight: 500; font-size: {d}px; color: #6b8fff;
        text-shadow: 0 1px {sh}px rgba(12,12,12,0.7); }}
.uname {{ font-family: "OpenMono"; font-weight: 500; font-size: {n}px; color: #eeeeee;
         text-shadow: 0 1px {sh}px rgba(12,12,12,0.6); }}
.msg {{ font-family: "OpenMono"; font-size: {m}px; color: #aeaeae; }}
.msg.error {{ color: #e06c75; font-weight: 500; }}
.panel {{ background-color: rgba(12,12,12,0.62); border: 1px solid #4b4b4b;
         border-radius: 0; padding: {pp1}px {pp2}px }}
entry.pw {{ font-family: "OpenMono"; font-size: {m2}px; color: #eeeeee; caret-color: #6b8fff;
           background-image: none; background-color: rgba(22,22,22,0.95);
           border: 1px solid #4b4b4b; border-radius: 0;
           padding: {pv}px {ph}px; min-width: {ew}px; box-shadow: none;
           text-shadow: none; }}
entry.pw:focus {{ background-color: rgba(30,30,30,0.97); border-color: #6b8fff; }}
entry.pw selection {{ background-color: #6b8fff; color: #0c0c0c; }}
entry.pw image {{ color: #6b8fff; }}
button.power {{ background-image: none; background-color: rgba(22,22,22,0.88);
               border: 1px solid #4b4b4b; border-radius: 0; box-shadow: none;
               color: #eeeeee; min-width: {pb}px; min-height: {pb}px; padding: 0; text-shadow: none; }}
button.power:hover {{ background-color: #6b8fff; border-color: #91adfe; }}
button.power image {{ color: #eeeeee; }}
button.linkbtn {{ background-image: none; background-color: transparent; border: none; box-shadow: none;
                 font-family: "OpenMono"; font-size: {m}px; color: #6b8fff; padding: 4px 10px; }}
button.linkbtn:hover {{ color: #91adfe; text-decoration: underline; }}
.plabel {{ font-family: "OpenMono"; font-size: {pl}px; color: #aeaeae;
          text-shadow: 0 1px 4px rgba(12,12,12,0.8); }}
"""


class Avatar(Gtk.DrawingArea):
    def __init__(self, size):
        super().__init__()
        self.size = size
        self.pix = None
        self.set_size_request(size, size)
        self.set_halign(Gtk.Align.CENTER)

    def set_image(self, path):
        self.pix = None
        if path and os.path.isfile(path):
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file(path)
                s = min(pb.get_width(), pb.get_height())
                pb = pb.new_subpixbuf((pb.get_width() - s) // 2, (pb.get_height() - s) // 2, s, s)
                self.pix = pb.scale_simple(self.size * 2, self.size * 2, GdkPixbuf.InterpType.HYPER)
            except Exception:
                log("avatar load failed", path)
        self.queue_draw()

    def do_draw(self, cr):
        s = self.size
        cx = cy = s / 2.0
        r = s / 2.0 - 3
        cr.rectangle(3, 3, s - 6, s - 6)
        cr.save()
        cr.clip_preserve()
        cr.new_path()
        if self.pix is not None:
            cr.scale(0.5, 0.5)
            Gdk.cairo_set_source_pixbuf(cr, self.pix, 0, 0)
            cr.paint()
        else:
            g = cairo.LinearGradient(0, 0, 0, s)
            g.add_color_stop_rgb(0, 0.37, 0.51, 0.67)
            g.add_color_stop_rgb(1, 0.30, 0.34, 0.42)
            cr.set_source(g)
            cr.paint()
            cr.set_source_rgba(0.93, 0.94, 0.96, 0.95)
            cr.arc(cx, s * 0.40, s * 0.17, 0, 2 * math.pi)
            cr.fill()
            cr.save()
            cr.translate(cx, s * 1.02)
            cr.scale(1.0, 0.78)
            cr.arc(0, 0, s * 0.34, 0, 2 * math.pi)
            cr.restore()
            cr.fill()
        cr.restore()
        cr.rectangle(3, 3, s - 6, s - 6)
        cr.set_source_rgba(0.42, 0.56, 1.0, 0.85)
        cr.set_line_width(2)
        cr.stroke()
        return False


class FingerprintIcon(Gtk.DrawingArea):
    """Animated fingerprint glyph: pulsing ripples + scan line. state: idle | fail | ok"""

    def __init__(self, size):
        super().__init__()
        self.size = size
        self.state = "idle"
        self.t0 = time.time()
        self.set_size_request(int(size * 1.7), int(size * 1.7))
        self.set_halign(Gtk.Align.CENTER)
        self.timer = None
        self.connect("map", self._on_map)
        self.connect("unmap", self._on_unmap)

    def _on_map(self, *a):
        if self.timer is None:
            self.timer = GLib.timeout_add(33, self._tick)

    def _on_unmap(self, *a):
        if self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None

    def _tick(self):
        self.queue_draw()
        return True

    def flash(self, state, ms=900):
        self.state = state
        if state == "fail":
            def back():
                self.state = "idle"
                return False
            GLib.timeout_add(ms, back)

    def do_draw(self, cr):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        cx, cy = w / 2.0, h / 2.0
        s = self.size
        t = time.time() - self.t0
        if self.state == "fail":
            col = (0.878, 0.424, 0.459)
        elif self.state == "ok":
            col = (0.498, 0.847, 0.561)
        else:
            col = (0.42, 0.561, 1.0)
        r0 = s * 0.62
        # ripples
        if self.state == "idle":
            for off in (0.0, 0.9):
                p = ((t + off) % 1.8) / 1.8
                rp = r0 * (1.0 + 0.55 * p)
                cr.rectangle(cx - rp, cy - rp, 2 * rp, 2 * rp)
                cr.set_source_rgba(col[0], col[1], col[2], 0.38 * (1 - p))
                cr.set_line_width(2.5)
                cr.stroke()
        # badge
        cr.rectangle(cx - r0, cy - r0, 2 * r0, 2 * r0)
        cr.set_source_rgba(0.05, 0.05, 0.05, 0.55)
        cr.fill_preserve()
        cr.set_source_rgba(col[0], col[1], col[2], 0.55)
        cr.set_line_width(2)
        cr.stroke()
        # ridges
        cr.set_line_cap(cairo.LINE_CAP_BUTT)
        cr.set_source_rgba(col[0], col[1], col[2], 0.96)
        cr.set_line_width(max(2.5, s * 0.045))
        gy = cy - s * 0.05
        for i, (rr, drop) in enumerate(((0.12, 0.10), (0.22, 0.20), (0.32, 0.26), (0.42, 0.24))):
            r = rr * s
            d = drop * s
            cr.new_path()
            cr.move_to(cx - r, gy + d)
            cr.line_to(cx - r, gy)
            cr.line_to(cx - r, gy - r)
            cr.line_to(cx + r, gy - r)
            cr.line_to(cx + r, gy + d)
            if i % 2 == 1:
                cr.set_dash([s * 0.30, s * 0.07], (t * 14) % (s * 0.37) if self.state == "idle" else 0)
            else:
                cr.set_dash([])
            cr.stroke()
        cr.set_dash([])
        # scan line
        if self.state == "idle":
            y = cy + math.sin(t * 2 * math.pi / 1.7) * s * 0.40
            cr.save()
            cr.rectangle(cx - (r0 - 3), cy - (r0 - 3), 2 * (r0 - 3), 2 * (r0 - 3))
            cr.clip()
            g = cairo.LinearGradient(0, y - 10, 0, y + 10)
            g.add_color_stop_rgba(0, 1, 1, 1, 0)
            g.add_color_stop_rgba(0.5, 1, 1, 1, 0.55)
            g.add_color_stop_rgba(1, 1, 1, 1, 0)
            cr.set_source(g)
            cr.rectangle(cx - r0, y - 10, 2 * r0, 20)
            cr.fill()
            cr.restore()
        return False


class Background(Gtk.DrawingArea):
    def __init__(self, path):
        super().__init__()
        self.src = None
        self.cache = None
        self.cache_size = (0, 0)
        try:
            self.src = GdkPixbuf.Pixbuf.new_from_file(path)
        except Exception:
            log("background load failed", path)

    def do_draw(self, cr):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        if self.src is not None:
            if self.cache_size != (w, h):
                sw, sh = self.src.get_width(), self.src.get_height()
                k = max(w / sw, h / sh)
                nw, nh = int(sw * k) + 1, int(sh * k) + 1
                scaled = self.src.scale_simple(nw, nh, GdkPixbuf.InterpType.BILINEAR)
                self.cache = scaled.new_subpixbuf((nw - w) // 2, (nh - h) // 2, w, h)
                self.cache_size = (w, h)
            Gdk.cairo_set_source_pixbuf(cr, self.cache, 0, 0)
            cr.paint()
        else:
            cr.set_source_rgb(0.05, 0.05, 0.05)
            cr.paint()
        # soft darkening so white text stays readable (top and bottom a bit stronger)
        g = cairo.LinearGradient(0, 0, 0, h)
        g.add_color_stop_rgba(0.0, 0.05, 0.05, 0.05, 0.0)
        g.add_color_stop_rgba(0.45, 0.05, 0.05, 0.05, 0.0)
        g.add_color_stop_rgba(1.0, 0.05, 0.05, 0.05, 0.0)
        cr.set_source(g)
        cr.paint()
        return False


class MacGreeter:
    def __init__(self):
        self.greeter = LightDM.Greeter()
        self.greeter.connect("show-prompt", self.on_prompt)
        self.greeter.connect("show-message", self.on_message)
        self.greeter.connect("authentication-complete", self.on_auth_complete)
        self.greeter.connect_to_daemon_sync()

        self.users = [u for u in LightDM.UserList.get_instance().get_users()]
        self.users.sort(key=lambda u: u.get_name())
        if not self.users:
            raise RuntimeError("no users")
        hint = self.greeter.get_select_user_hint()
        self.idx = 0
        for i, u in enumerate(self.users):
            if u.get_name() == hint:
                self.idx = i
        self.pending_text = None
        self.awaiting_prompt = False
        self.session_started = False
        self.confirm = {}
        self.keep_err_until = 0
        self.phase = "fp"
        self.tries = 0
        self.fp_timer = None
        self.fp_deadline = 0
        self.restart_t = 0

        self.build_ui()
        self.select_user(self.idx)

    # ---------- UI ----------
    def build_ui(self):
        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        geo = mon.get_geometry()
        self.W, self.H = geo.width, geo.height
        u = max(self.H / 1080.0, 0.55)

        settings = Gtk.Settings.get_default()
        settings.set_property("gtk-cursor-theme-name", "OpenMono-Cursors")
        settings.set_property("gtk-cursor-theme-size", 24)
        settings.set_property("gtk-icon-theme-name", "Papirus-Dark")
        settings.set_property("gtk-font-name", "OpenMono 11")

        css = CSS.format(t=int(120 * u), d=int(26 * u), n=int(26 * u), m=int(16 * u),
                         m2=int(18 * u), sh=int(14 * u), pv=int(11 * u), ph=int(22 * u),
                         ew=int(250 * u), pb=int(54 * u), pl=int(13 * u),
                         pr=int(30 * u), pp1=int(26 * u), pp2=int(54 * u))
        prov = Gtk.CssProvider()
        prov.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_USER)

        self.win = Gtk.Window()
        self.win.get_style_context().add_class("macgreeter")
        self.win.set_decorated(False)
        self.win.set_default_size(self.W, self.H)
        self.win.move(geo.x, geo.y)
        self.win.connect("destroy", Gtk.main_quit)

        overlay = Gtk.Overlay()
        overlay.add(Background(BACKGROUND))

        # top: date + time
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        top.set_halign(Gtk.Align.CENTER)
        top.set_valign(Gtk.Align.START)
        top.set_margin_top(int(self.H * 0.07))
        self.date_l = Gtk.Label()
        self.date_l.get_style_context().add_class("date")
        self.time_l = Gtk.Label()
        self.time_l.get_style_context().add_class("time")
        top.pack_start(self.date_l, False, False, 0)
        top.pack_start(self.time_l, False, False, 0)
        overlay.add_overlay(top)

        # center: avatar, name, password pill, message
        center = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=int(10 * u))
        center.get_style_context().add_class("panel")
        center.set_halign(Gtk.Align.CENTER)
        center.set_valign(Gtk.Align.CENTER)
        center.set_margin_top(int(self.H * 0.14))
        self.avatar = Avatar(int(140 * u))
        center.pack_start(self.avatar, False, False, 0)
        self.name_l = Gtk.Label()
        self.name_l.get_style_context().add_class("uname")
        self.name_eb = Gtk.EventBox()
        self.name_eb.set_visible_window(False)
        self.name_eb.add(self.name_l)
        self.name_eb.connect("button-press-event", self.on_name_click)
        center.pack_start(self.name_eb, False, False, int(4 * u))

        self.fp_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=int(2 * u))
        self.fp_box.set_halign(Gtk.Align.CENTER)
        self.fp_icon = FingerprintIcon(int(70 * u))
        self.fp_box.pack_start(self.fp_icon, False, False, 0)
        self.fp_link = Gtk.Button(label="Use password")
        self.fp_link.get_style_context().add_class("linkbtn")
        self.fp_link.set_relief(Gtk.ReliefStyle.NONE)
        self.fp_link.set_halign(Gtk.Align.CENTER)
        self.fp_link.connect("clicked", lambda *a: self.show_pw())
        self.fp_box.pack_start(self.fp_link, False, False, 0)
        center.pack_start(self.fp_box, False, False, 0)

        self.entry = Gtk.Entry()
        self.entry.get_style_context().add_class("pw")
        self.entry.set_visibility(False)
        self.entry.set_invisible_char("\u25cf")      # big solid dot
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_scale_new(1.8))
        attrs.insert(Pango.attr_letter_spacing_new(int(2.5 * Pango.SCALE)))
        self.entry.set_attributes(attrs)
        self.entry.set_alignment(0.5)
        self.entry.set_width_chars(1)
        self.entry.set_placeholder_text("Enter password")
        self.entry.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY, "go-next-symbolic")
        self.entry.set_icon_activatable(Gtk.EntryIconPosition.SECONDARY, True)
        self.entry.connect("activate", self.on_activate)
        self.entry.connect("icon-press", lambda *a: self.on_activate(self.entry))
        self.entry.connect("key-release-event", self.on_key)
        self.entry.set_halign(Gtk.Align.CENTER)
        center.pack_start(self.entry, False, False, 0)

        self.msg_l = Gtk.Label()
        self.msg_l.get_style_context().add_class("msg")
        self.msg_l.set_line_wrap(True)
        self.msg_l.set_justify(Gtk.Justification.CENTER)
        self.msg_l.set_max_width_chars(34)
        center.pack_start(self.msg_l, False, False, int(6 * u))
        overlay.add_overlay(center)

        # bottom: power buttons
        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=int(34 * u))
        bottom.set_halign(Gtk.Align.CENTER)
        bottom.set_valign(Gtk.Align.END)
        bottom.set_margin_bottom(int(self.H * 0.06))
        for key, icon, label, can, act in (
            ("suspend", "system-suspend-symbolic", "Sleep", LightDM.get_can_suspend, LightDM.suspend),
            ("restart", "system-reboot-symbolic", "Restart", LightDM.get_can_restart, LightDM.restart),
            ("shutdown", "system-shutdown-symbolic", "Shut Down", LightDM.get_can_shutdown, LightDM.shutdown),
        ):
            try:
                if not can():
                    continue
            except Exception:
                pass
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=int(6 * u))
            btn = Gtk.Button()
            btn.get_style_context().add_class("power")
            img = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR)
            img.set_pixel_size(int(24 * u))
            btn.set_image(img)
            btn.set_halign(Gtk.Align.CENTER)
            lab = Gtk.Label(label=label)
            lab.get_style_context().add_class("plabel")
            btn.connect("clicked", self.on_power, key, lab, label, act)
            col.pack_start(btn, False, False, 0)
            col.pack_start(lab, False, False, 0)
            bottom.pack_start(col, False, False, 0)
        overlay.add_overlay(bottom)

        self.win.add(overlay)
        self.entry.set_no_show_all(True)
        self.win.show_all()
        self.entry.hide()
        self.update_clock()
        GLib.timeout_add_seconds(5, self.update_clock)
        self.fp_link.grab_focus()

    def update_clock(self):
        t = time.localtime()
        self.time_l.set_text("%d:%02d" % (t.tm_hour, t.tm_min))
        self.date_l.set_text("%s, %s %d" % (DAYS[t.tm_wday], MONTHS[t.tm_mon - 1], t.tm_mday))
        return True

    def set_msg(self, text, error=False):
        ctx = self.msg_l.get_style_context()
        (ctx.add_class if error else ctx.remove_class)("error")
        self.msg_l.set_text(text)

    def shake(self):
        self.shake_widget(self.entry)

    def shake_widget(self, widget):
        offs = [-14, 14, -10, 10, -6, 6, 0]
        state = {"i": 0}

        def step():
            if state["i"] >= len(offs):
                widget.set_margin_start(0)
                widget.set_margin_end(0)
                return False
            o = offs[state["i"]]
            widget.set_margin_start(max(o, 0) * 2)
            widget.set_margin_end(max(-o, 0) * 2)
            state["i"] += 1
            return True
        GLib.timeout_add(45, step)

    # ---------- phases ----------
    def show_fp(self):
        self.phase = "fp"
        self.entry.hide()
        self.fp_box.show_all()
        self.fp_icon.state = "idle"
        self.set_msg("Place your finger on the reader")

    def show_pw(self):
        if self.phase == "pw":
            return
        self.phase = "pw"
        self.fp_box.hide()
        self.entry.show()
        self.entry.set_sensitive(True)
        self.entry.grab_focus()
        if not self.msg_l.get_style_context().has_class("error"):
            self.set_msg("Enter your password")

    def restart_fp(self):
        """PAM's fingerprint window is 10s; renew it silently until 3 failed matches or 60s."""
        self.restart_t = time.time()
        self.awaiting_prompt = False
        try:
            if self.greeter.get_in_authentication():
                self.greeter.cancel_authentication()
            self.greeter.authenticate(self.users[self.idx].get_name())
        except Exception:
            log("restart_fp failed")
            self.show_pw()

    def fp_fallback(self):
        self.fp_timer = None
        if self.phase == "fp" and not self.session_started:
            self.show_pw()
        return False

    # ---------- users / auth ----------
    def select_user(self, idx):
        self.idx = idx
        user = self.users[idx]
        self.name_l.set_text(user.get_real_name() or user.get_name())
        self.avatar.set_image(user.get_image())
        self.entry.set_text("")
        self.start_auth()

    def on_name_click(self, *a):
        if len(self.users) > 1:
            self.select_user((self.idx + 1) % len(self.users))

    def start_auth(self, mode="fp"):
        self.pending_text = None
        self.awaiting_prompt = False
        self.tries = 0
        if self.fp_timer is not None:
            GLib.source_remove(self.fp_timer)
            self.fp_timer = None
        if mode == "fp":
            self.show_fp()
            self.fp_deadline = time.time() + 60
            self.fp_timer = GLib.timeout_add_seconds(60, self.fp_fallback)
        else:
            self.phase = "fp"      # force transition
            self.show_pw()
        if self.greeter.get_in_authentication():
            self.greeter.cancel_authentication()
        self.greeter.authenticate(self.users[self.idx].get_name())

    def on_prompt(self, greeter, text, ptype):
        if (self.phase == "fp" and not self.session_started and self.tries < 3
                and time.time() < self.fp_deadline - 1):
            self.restart_fp()
            return
        self.awaiting_prompt = True
        self.show_pw()
        self.entry.set_visibility(ptype == LightDM.PromptType.QUESTION)
        self.entry.set_sensitive(True)
        if self.pending_text is not None:
            txt, self.pending_text = self.pending_text, None
            self.awaiting_prompt = False
            self.greeter.respond(txt)
        else:
            self.entry.grab_focus()

    def on_message(self, greeter, text, mtype):
        low = text.lower()
        if "timed out" in low:
            return
        if "failed to match" in low or "no match" in low:
            self.tries += 1
            if self.phase == "fp":
                self.fp_icon.flash("fail")
                self.shake_widget(self.fp_icon)
                self.set_msg("Fingerprint not recognized · attempt %d of 3" % min(self.tries, 3), True)
                self.keep_err_until = time.time() + 1.6
            return
        if time.time() < self.keep_err_until:
            return
        if "finger" in low or "huella" in low or "swipe" in low or "scan" in low:
            if self.phase == "fp":
                self.set_msg("Place your finger on the reader")
            return
        self.set_msg(text, mtype == LightDM.MessageType.ERROR)

    def on_activate(self, entry):
        txt = entry.get_text()
        if self.session_started or not txt:
            return
        entry.set_text("")
        if self.awaiting_prompt:
            self.awaiting_prompt = False
            self.greeter.respond(txt)
        else:
            self.pending_text = txt  # typed while fingerprint prompt still active
            self.set_msg("Verifying…")

    def on_key(self, w, ev):
        km = Gdk.Keymap.get_for_display(Gdk.Display.get_default())
        if km.get_caps_lock_state():
            self.set_msg("Caps Lock is on", True)
        elif self.msg_l.get_text().startswith("Caps"):
            self.set_msg("")
        return False

    def on_auth_complete(self, greeter):
        if not self.greeter.get_is_authenticated() and time.time() - self.restart_t < 1.0:
            return  # completion of the authentication we just cancelled
        if self.greeter.get_is_authenticated():
            session = self.greeter.get_default_session_hint() or DEFAULT_SESSION
            self.session_started = True
            self.fp_icon.state = "ok"
            self.set_msg("")
            self.entry.set_sensitive(False)
            if not self.greeter.start_session_sync(session):
                self.session_started = False
                self.set_msg("Could not start the session", True)
                GLib.timeout_add(800, lambda: (self.start_auth("pw"), False)[1])
        else:
            self.set_msg("Incorrect password", True)
            self.keep_err_until = time.time() + 3
            self.shake()
            self.entry.set_text("")
            self.pending_text = None
            GLib.timeout_add(700, lambda: (self.start_auth("pw"), False)[1])

    # ---------- power ----------
    def on_power(self, btn, key, lab, label, act):
        if self.confirm.get(key):
            act()
            return
        self.confirm[key] = True
        lab.set_text("Confirm")

        def reset():
            self.confirm[key] = False
            lab.set_text(label)
            return False
        GLib.timeout_add_seconds(3, reset)


def main():
    app = MacGreeter()
    Gtk.main()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
