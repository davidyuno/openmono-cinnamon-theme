// OpenMono Desktop: Mission Control, App Expose, Launchpad, Show Desktop and
// "stay put" handling of the menu bar and Plank when monitors change.
// All geometry is in real stage pixels and recomputed every time a view opens.
const Clutter = imports.gi.Clutter;
const Cinnamon = imports.gi.Cinnamon;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Meta = imports.gi.Meta;
const Pango = imports.gi.Pango;
const St = imports.gi.St;
const Main = imports.ui.main;
const Util = imports.misc.util;

const ANIM = 220;
const HOTKEYS = {
    'om-mission':   ['<Control>Up::<Super>Up::F3', () => toggle('mission')],
    'om-expose':    ['<Control>Down::<Super>Down', () => toggle('app')],
    'om-launchpad': ['F4::<Alt>F1', () => toggle('launchpad')],
    'om-desktop':   ['<Super>d', () => showDesktop()],
};

let view = null;          // the open overlay, if any
let signals = [];
let relayoutId = 0;
let hiddenByShowDesktop = [];

const sc = () => global.ui_scale || 1;
const now = () => global.get_current_time();
const tracker = () => Cinnamon.WindowTracker.get_default();
const wallpaperStyle = () => {
    const uri = new Gio.Settings({ schema_id: 'org.cinnamon.desktop.background' }).get_string('picture-uri');
    return uri.startsWith('file://')
        ? 'background-image: url("' + decodeURIComponent(uri.slice(7)) + '"); background-size: cover;' : '';
};
const workArea = i => global.workspace_manager.get_active_workspace().get_work_area_for_monitor(i);

function windowsFor(filter) {
    return global.get_window_actors()
        .map(a => a.meta_window)
        .filter(w => w && Main.isInteresting(w) && !w.is_skip_taskbar())
        .filter(filter);
}

function appName(win) {
    const app = tracker().get_window_app(win);
    return app ? app.get_name() : (win.get_wm_class() || '');
}

// A clone of a window inside a container sized like its visible frame.
function frameClone(win) {
    const actor = win.get_compositor_private();
    if (!actor) return null;
    const f = win.get_frame_rect(), b = win.get_buffer_rect();
    const box = new Clutter.Actor({ width: f.width, height: f.height });
    const clone = new Clutter.Clone({ source: actor });
    clone.set_position(b.x - f.x, b.y - f.y);
    clone.set_size(b.width, b.height);
    box.add_child(clone);
    return box;
}

class View {
    constructor(mode) {
        this.mode = mode;
        this.drag = null;
        this.cells = [];
        this.selected = -1;
        this.actor = new St.Widget({ style_class: 'om-overlay', reactive: true, can_focus: true });
        this.actor.set_position(0, 0);
        this.actor.set_size(global.screen_width, global.screen_height);
        this.actor.opacity = 0;
        Main.uiGroup.add_child(this.actor);
        if (!Main.pushModal(this.actor)) {
            this.actor.destroy();
            throw new Error('could not grab input');
        }
        this.modal = true;
        this.actor.connect('key-press-event', (a, e) => this.onKey(e));
        this.actor.connect('button-release-event', (a, e) => {
            if (!this.drag) close();
            return Clutter.EVENT_STOP;
        });
        this.actor.connect('captured-event', (a, e) => this.onCaptured(e));
        try {
            this.build();
        } catch (e) {
            this.destroy();     // never leave the keyboard grabbed
            throw e;
        }
        global.stage.set_key_focus(this.keyTarget || this.actor);
        this.actor.ease({ opacity: 255, duration: 150, mode: Clutter.AnimationMode.EASE_OUT_QUAD });
    }

    build() {
        this.actor.destroy_all_children();
        this.cells = [];
        this.spaces = [];
        this.selected = -1;
        const monitors = Main.layoutManager.monitors;
        if (this.mode === 'launchpad') {
            monitors.forEach((m, i) => this.addBackdrop(m));
            this.buildLaunchpad(Main.layoutManager.primaryMonitor, Main.layoutManager.primaryIndex);
            return;
        }
        monitors.forEach((m, i) => {
            this.addBackdrop(m);
            const wa = workArea(i);
            let top = wa.y + 8 * sc();
            if (this.mode === 'mission') top = this.buildSpaces(m, i, top);
            this.buildWindows(m, i, top);
        });
    }

    addBackdrop(m) {
        const bg = new St.Widget({ style_class: 'om-backdrop' });
        bg.set_position(m.x, m.y);
        bg.set_size(m.width, m.height);
        bg.set_style(wallpaperStyle());
        this.actor.add_child(bg);
        const shade = new St.Widget({ style_class: 'om-shade' });
        shade.set_position(m.x, m.y);
        shade.set_size(m.width, m.height);
        this.actor.add_child(shade);
    }

    // ---- spaces bar ------------------------------------------------------
    buildSpaces(m, mi, top) {
        const wm = global.workspace_manager;
        const n = wm.n_workspaces;
        const gap = 14 * sc();
        let th = Math.round(m.height * 0.13);
        let tw = Math.round(th * m.width / m.height);
        const plus = Math.round(th * 0.7);
        const avail = m.width - 4 * gap - plus - gap * n;
        if (tw * n > avail) {
            tw = Math.floor(avail / n);
            th = Math.round(tw * m.height / m.width);
        }
        let x = m.x + Math.round((m.width - (tw * n + gap * n + plus)) / 2);
        const labelH = 20 * sc();
        for (let i = 0; i < n; i++) {
            const ws = wm.get_workspace_by_index(i);
            const active = i === wm.get_active_workspace_index();
            const thumb = new St.Widget({ style_class: 'om-space', reactive: true, track_hover: true, clip_to_allocation: true });
            thumb.set_style(wallpaperStyle());
            const ring = new St.Widget({ style_class: active ? 'om-space-ring om-space-active' : 'om-space-ring' });
            thumb.set_position(x, top);
            thumb.set_size(tw, th);
            const s = tw / m.width;
            windowsFor(w => w.get_workspace() === ws && w.get_monitor() === mi && !w.minimized)
                .sort((a, b) => a.get_stable_sequence() - b.get_stable_sequence())
                .forEach(w => {
                    const c = frameClone(w);
                    if (!c) return;
                    const f = w.get_frame_rect();
                    c.set_position((f.x - m.x) * s, (f.y - m.y) * s);
                    c.set_scale(s, s);
                    thumb.add_child(c);
                });
            thumb.connect('button-release-event', () => {
                if (this.drag) return Clutter.EVENT_PROPAGATE;
                ws.activate(now());
                close();
                return Clutter.EVENT_STOP;
            });
            this.actor.add_child(thumb);
            ring.set_position(x, top);
            ring.set_size(tw, th);
            this.actor.add_child(ring);
            thumb.connect('notify::hover', () => ring.change_style_pseudo_class('hover', thumb.hover));
            const label = new St.Label({ style_class: 'om-space-label', text: 'Desktop ' + (i + 1) });
            this.actor.add_child(label);
            label.set_position(x, top + th + 4 * sc());
            label.set_width(tw);
            if (n > 1) {
                const del = new St.Button({ style_class: 'om-close', label: '×' });
                this.actor.add_child(del);
                del.set_position(x - 8 * sc(), top - 6 * sc());
                del.connect('clicked', () => { Main._removeWorkspace(ws); this.later(); });
                // like macOS: the close button only shows while the pointer is on that space
                del.opacity = 0;
                const reveal = () => { del.opacity = (thumb.hover || del.hover) ? 255 : 0; };
                thumb.connect('notify::hover', reveal);
                del.connect('notify::hover', reveal);
            }
            this.spaces.push({ x: x, y: top, w: tw, h: th, index: i, actor: ring });
            x += tw + gap;
        }
        const add = new St.Button({ style_class: 'om-space-add', label: '+' });
        add.set_position(x, top + Math.round((th - plus) / 2));
        add.set_size(plus, plus);
        add.connect('clicked', () => { Main._addWorkspace(); this.later(); });
        this.actor.add_child(add);
        return top + th + labelH + 10 * sc();
    }

    // ---- window grid -----------------------------------------------------
    buildWindows(m, mi, top) {
        const active = global.workspace_manager.get_active_workspace();
        let wins;
        if (this.mode === 'app') {
            // the focused window, or the most recently used one if the desktop has the focus
            const recent = global.display.get_tab_list(Meta.TabList.NORMAL_ALL, null)
                .filter(w => Main.isInteresting(w) && !w.is_skip_taskbar());
            let focus = this.focusWindow || global.display.get_focus_window();
            if (!focus || !recent.includes(focus)) focus = recent[0] || null;
            this.focusWindow = focus;
            const app = focus ? tracker().get_window_app(focus) : null;
            wins = app ? windowsFor(w => w.get_monitor() === mi && tracker().get_window_app(w) === app) : [];
        } else {
            wins = windowsFor(w => w.get_monitor() === mi && !w.minimized &&
                              (w.get_workspace() === active || w.is_on_all_workspaces()));
        }
        const area = { x: m.x + 32 * sc(), y: top + 8 * sc(), w: m.width - 64 * sc(),
                       h: m.y + m.height - top - 24 * sc() };
        if (!wins.length) {
            const empty = new St.Label({ style_class: 'om-empty', text: 'No windows' });
            this.actor.add_child(empty);
            empty.set_position(area.x, area.y + area.h / 2 - 16 * sc());
            empty.set_width(area.w);
            return;
        }
        wins.sort((a, b) => {
            const p = a.get_frame_rect(), q = b.get_frame_rect();
            return (p.y + p.height / 2) - (q.y + q.height / 2) || (p.x - q.x);
        });
        const gap = 28 * sc(), titleH = 26 * sc();
        const layout = rows => {
            const cols = Math.ceil(wins.length / rows);
            const cw = (area.w - gap * (cols - 1)) / cols;
            const ch = (area.h - gap * (rows - 1)) / rows - titleH;
            const scales = wins.map(w => {
                const f = w.get_frame_rect();
                return Math.min(cw / f.width, ch / f.height, 0.9);
            });
            return { rows, cols, cw, ch, scales, score: Math.min(...scales) * 2 + scales.reduce((s, v) => s + v, 0) / wins.length };
        };
        let best = null;
        for (let r = 1; r <= Math.min(wins.length, 4); r++) {
            const l = layout(r);
            if (!best || l.score > best.score) best = l;
        }
        wins.forEach((w, i) => this.addCell(w, i, best, area, gap, titleH, wins.length));
    }

    addCell(win, i, l, area, gap, titleH, total) {
        const row = Math.floor(i / l.cols), col = i % l.cols;
        const inRow = Math.min(l.cols, total - row * l.cols);
        const rowOffset = (area.w - (inRow * l.cw + (inRow - 1) * gap)) / 2;
        const usedH = l.rows * (l.ch + titleH) + (l.rows - 1) * gap;
        const f = win.get_frame_rect(), s = l.scales[i];
        const w = Math.round(f.width * s), h = Math.round(f.height * s);
        const x = Math.round(area.x + rowOffset + col * (l.cw + gap) + (l.cw - w) / 2);
        const y = Math.round(area.y + (area.h - usedH) / 2 + row * (l.ch + titleH + gap) + (l.ch - h) / 2);
        const box = frameClone(win);
        if (!box) return;
        const ring = new St.Widget({ style_class: 'om-ring' });
        ring.set_position(x - 4 * sc(), y - 4 * sc());
        ring.set_size(w + 8 * sc(), h + 8 * sc());
        ring.opacity = 0;
        this.actor.add_child(ring);
        box.set_position(f.x, f.y);
        this.actor.add_child(box);
        box.ease({ x: x, y: y, scale_x: s, scale_y: s, duration: ANIM, mode: Clutter.AnimationMode.EASE_OUT_QUAD });
        const title = new St.Label({ style_class: 'om-title', text: win.get_title() || appName(win) });
        title.clutter_text.ellipsize = Pango.EllipsizeMode.END;
        this.actor.add_child(title);
        title.set_position(x, y + h + 6 * sc());
        title.set_width(w);
        const hit = new St.Widget({ reactive: true });
        hit.set_position(x, y);
        hit.set_size(w, h);
        this.actor.add_child(hit);
        const closeBtn = new St.Button({ style_class: 'om-close', label: '×', opacity: 0, reactive: true });
        this.actor.add_child(closeBtn);
        closeBtn.set_position(x - 9 * sc(), y - 9 * sc());
        closeBtn.connect('clicked', () => { win.delete(now()); this.later(400); });
        const cell = { win, box, ring, title, hit, closeBtn, x, y, w, h, s };
        this.cells.push(cell);
        hit.connect('enter-event', () => { this.select(this.cells.indexOf(cell)); return Clutter.EVENT_PROPAGATE; });
        hit.connect('button-press-event', (a, e) => {
            if (e.get_button() !== 1) return Clutter.EVENT_STOP;
            const [px, py] = e.get_coords();
            this.drag = { cell, px, py, moved: false };
            return Clutter.EVENT_STOP;
        });
    }

    select(i) {
        this.cells.forEach((c, k) => { c.ring.opacity = k === i ? 255 : 0; c.closeBtn.opacity = k === i ? 255 : 0; });
        this.selected = i;
    }

    activate(win) {
        close();
        Main.activateWindow(win, now());
    }

    // drag a window onto a space, or click it
    onCaptured(e) {
        if (!this.drag) return Clutter.EVENT_PROPAGATE;
        const type = e.type(), d = this.drag, c = d.cell;
        if (type === Clutter.EventType.MOTION) {
            const [px, py] = e.get_coords();
            if (!d.moved && Math.hypot(px - d.px, py - d.py) < 8 * sc()) return Clutter.EVENT_STOP;
            d.moved = true;
            c.box.remove_all_transitions();
            // shrink to roughly a space thumbnail so the drop target stays visible
            const fw = c.w / c.s, fh = c.h / c.s;
            const k = this.spaces.length ? Math.min(this.spaces[0].w / fw, this.spaces[0].h / fh) * 0.8 : c.s * 0.5;
            c.box.set_scale(k, k);
            c.box.set_position(px - fw * k / 2, py - fh * k / 2);
            c.box.opacity = 220;
            c.box.get_parent().set_child_above_sibling(c.box, null);
            this.spaces.forEach(sp => sp.actor.change_style_pseudo_class('drop',
                px >= sp.x && px <= sp.x + sp.w && py >= sp.y && py <= sp.y + sp.h));
            return Clutter.EVENT_STOP;
        }
        if (type === Clutter.EventType.BUTTON_RELEASE) {
            const [px, py] = e.get_coords();
            this.drag = null;
            if (!d.moved) { this.activate(c.win); return Clutter.EVENT_STOP; }
            const sp = this.spaces.find(s => px >= s.x && px <= s.x + s.w && py >= s.y && py <= s.y + s.h);
            if (sp) c.win.change_workspace_by_index(sp.index, false);
            this.later(60);
            return Clutter.EVENT_STOP;
        }
        return Clutter.EVENT_PROPAGATE;
    }

    later(ms = 150) {
        if (this.rebuildId) GLib.source_remove(this.rebuildId);
        this.rebuildId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => {
            this.rebuildId = 0;
            if (view === this) {
                try { this.build(); } catch (e) { global.logError(e); close(); }
            }
            return GLib.SOURCE_REMOVE;
        });
    }

    // ---- launchpad -------------------------------------------------------
    buildLaunchpad(m, mi) {
        const wa = workArea(mi);
        this.apps = Gio.AppInfo.get_all().filter(a => a.should_show())
            .sort((a, b) => a.get_display_name().localeCompare(b.get_display_name()));
        const entry = new St.Entry({ style_class: 'om-search', hint_text: 'Search apps', can_focus: true });
        const ew = Math.round(Math.min(320 * sc(), m.width * 0.4));
        this.actor.add_child(entry);
        entry.set_width(ew);
        entry.set_position(m.x + Math.round((m.width - ew) / 2), wa.y + 18 * sc());
        const scroll = new St.ScrollView({ style_class: 'om-grid-scroll' });
        scroll.set_policy(St.PolicyType.NEVER, St.PolicyType.AUTOMATIC);
        const list = new St.BoxLayout({ vertical: true });
        scroll.add_actor(list);
        const gy = wa.y + 70 * sc();
        this.actor.add_child(scroll);
        scroll.set_position(m.x + 24 * sc(), gy);
        scroll.set_size(m.width - 48 * sc(), m.y + m.height - gy - 16 * sc());
        const cellW = 130 * sc();
        const cols = Math.max(3, Math.min(8, Math.floor((m.width - 48 * sc()) / cellW)));
        const fill = text => {
            list.destroy_all_children();
            const q = text.toLowerCase().trim();
            this.shown = this.apps.filter(a => !q || a.get_display_name().toLowerCase().includes(q) ||
                                               (a.get_executable() || '').toLowerCase().includes(q) ||
                                               (a.get_id() || '').toLowerCase().includes(q));
            let row = null;
            this.shown.forEach((app, i) => {
                if (i % cols === 0) {
                    row = new St.BoxLayout({ x_align: Clutter.ActorAlign.CENTER, x_expand: true });
                    list.add_child(row);
                }
                const box = new St.BoxLayout({ vertical: true });
                const icon = new St.Icon({ icon_size: 52, x_align: Clutter.ActorAlign.CENTER });
                if (app.get_icon()) icon.set_gicon(app.get_icon());
                else icon.set_icon_name('application-x-executable');
                box.add_child(icon);
                const label = new St.Label({ style_class: 'om-app-label', text: app.get_display_name() });
                label.clutter_text.ellipsize = Pango.EllipsizeMode.END;
                box.add_child(label);
                const btn = new St.Button({ style_class: 'om-app', child: box, reactive: true, can_focus: true });
                btn.set_width(cellW);
                btn.connect('clicked', () => this.launch(app));
                row.add_child(btn);
            });
        };
        fill('');
        entry.clutter_text.connect('text-changed', () => fill(entry.get_text()));
        entry.clutter_text.connect('key-press-event', (a, e) => this.onKey(e));
        this.keyTarget = entry.clutter_text;
    }

    launch(app) {
        close();
        try { app.launch([], global.create_app_launch_context()); } catch (e) { global.logError(e); }
    }

    onKey(e) {
        const key = e.get_key_symbol();
        if (key === Clutter.KEY_Escape || key === Clutter.KEY_F3 ||
            (this.mode === 'launchpad' && (key === Clutter.KEY_F4 || (key === Clutter.KEY_F1 && (event.get_state() & Clutter.ModifierType.MOD1_MASK))))) {
            close();
            return Clutter.EVENT_STOP;
        }
        const enter = key === Clutter.KEY_Return || key === Clutter.KEY_KP_Enter;
        if (this.mode === 'launchpad') {
            if (enter && this.shown && this.shown.length) { this.launch(this.shown[0]); return Clutter.EVENT_STOP; }
            return Clutter.EVENT_PROPAGATE;
        }
        const ctrl = e.get_state() & Clutter.ModifierType.CONTROL_MASK;
        if (ctrl && (key === Clutter.KEY_Up || key === Clutter.KEY_Down)) { close(); return Clutter.EVENT_STOP; }
        const n = this.cells.length;
        if (!n) return Clutter.EVENT_STOP;
        if (key === Clutter.KEY_Right || key === Clutter.KEY_Tab) this.select((this.selected + 1) % n);
        else if (key === Clutter.KEY_Left) this.select((this.selected - 1 + n) % n);
        else if (key === Clutter.KEY_Down) this.select(Math.min(n - 1, this.selected + Math.max(1, Math.ceil(Math.sqrt(n)))));
        else if (key === Clutter.KEY_Up) this.select(Math.max(0, this.selected - Math.max(1, Math.ceil(Math.sqrt(n)))));
        else if (enter && this.selected >= 0) this.activate(this.cells[this.selected].win);
        return Clutter.EVENT_STOP;
    }

    destroy() {
        if (this.rebuildId) { GLib.source_remove(this.rebuildId); this.rebuildId = 0; }
        if (this.modal) { Main.popModal(this.actor); this.modal = false; }
        this.actor.destroy();
    }
}

function close() {
    if (!view) return;
    const v = view;
    view = null;
    v.destroy();
}

function toggle(mode) {
    if (view) {
        const same = view.mode === mode;
        close();
        if (same) return;
    }
    if (Main.modalCount > 0) return;   // something else (menu, dialog) owns the keyboard
    try {
        view = new View(mode);
    } catch (e) {
        global.logError(e);
        close();
    }
}

function showDesktop() {
    close();
    const ws = global.workspace_manager.get_active_workspace();
    const open = windowsFor(w => w.get_workspace() === ws && !w.minimized);
    if (open.length) {
        hiddenByShowDesktop = open;
        open.forEach(w => w.minimize());
    } else {
        const alive = windowsFor(() => true);
        hiddenByShowDesktop.filter(w => alive.includes(w)).forEach(w => w.unminimize());
        hiddenByShowDesktop = [];
    }
}

// ---- monitors: keep the menu bar on the primary screen and restart Plank --
function placePanel() {
    const primary = Main.layoutManager.primaryIndex;
    const cur = global.settings.get_strv('panels-enabled');
    // panel 1 follows the primary screen, panel 2 takes the other one (ignored while there is only one)
    const other = primary === 0 ? 1 : 0;
    const next = cur.map(p => {
        const [id, , pos] = p.split(':');
        return pos === 'top' ? id + ':' + (id === '2' ? other : primary) + ':' + pos : p;
    });
    if (next.join() !== cur.join()) global.settings.set_strv('panels-enabled', next);
}

function restartPlank() {
    Util.spawnCommandLine(GLib.get_home_dir() + '/.local/share/openmono-theme/bin/openmono-docks.sh');
}

// The dotted wallpaper has a landscape and a portrait version: follow the primary screen's orientation.
// Any other wallpaper the user picked is left alone.
function matchWallpaper() {
    const settings = new Gio.Settings({ schema_id: 'org.cinnamon.desktop.background' });
    const uri = settings.get_string('picture-uri');
    if (!/\/grid-dots(-light)?(-portrait)?\.png$/.test(uri)) return;
    const m = Main.layoutManager.primaryMonitor;
    const next = uri.replace(/grid-dots(-light)?(-portrait)?\.png$/, (all, light) => 'grid-dots' + (light || '') + (m.height > m.width ? '-portrait' : '') + '.png');
    if (next !== uri && GLib.file_test(decodeURIComponent(next.replace('file://', '')), GLib.FileTest.EXISTS))
        settings.set_string('picture-uri', next);
}

function onMonitorsChanged() {
    close();
    if (relayoutId) GLib.source_remove(relayoutId);
    relayoutId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 2500, () => {
        relayoutId = 0;
        try { placePanel(); matchWallpaper(); restartPlank(); } catch (e) { global.logError(e); }
        return GLib.SOURCE_REMOVE;
    });
}

function init() {}

function enable() {
    for (const name in HOTKEYS) Main.keybindingManager.addHotKey(name, HOTKEYS[name][0], HOTKEYS[name][1]);
    signals.push([Main.layoutManager, Main.layoutManager.connect('monitors-changed', onMonitorsChanged)]);
    signals.push([global.window_manager, global.window_manager.connect('switch-workspace', () => close())]);
    global.openmono = {
        mission: () => toggle('mission'),
        appExpose: () => toggle('app'),
        launchpad: () => toggle('launchpad'),
        showDesktop: () => showDesktop(),
        close: () => close(),
        state: () => view ? view.mode + ':' + view.cells.length + ':' + view.spaces.length + ':' + (view.shown ? view.shown.length : 0) : 'closed',
    };
    placePanel();
    matchWallpaper();
}

function disable() {
    close();
    for (const name in HOTKEYS) Main.keybindingManager.removeHotKey(name);
    signals.forEach(([obj, id]) => obj.disconnect(id));
    signals = [];
    if (relayoutId) { GLib.source_remove(relayoutId); relayoutId = 0; }
    delete global.openmono;
}
