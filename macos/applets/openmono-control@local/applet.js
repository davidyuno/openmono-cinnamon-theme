// OpenMono Control Center: a macOS-like panel of square tiles. Click a round... square icon to toggle,
// click the arrow to open the detail view (Wi-Fi, Bluetooth, Sound). All text in English.
const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Main = imports.ui.main;
const St = imports.gi.St;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Clutter = imports.gi.Clutter;
const Pango = imports.gi.Pango;

const ROT_SCHEMA = 'org.cinnamon.settings-daemon.peripherals.touchscreen';
const ROT_NORMAL = 'right-up';                  // laptop pose as reported by iio-sensor-proxy
const ROT_INPUTS = ['AT Translated Set 2 keyboard', 'py-evdev-uinput', 'ALPS0001:00 36B6:C001 Touchpad'];
const SLIDER_W = 224;                           // CSS px, must match .om-cc-track width
const APPEARANCE = GLib.get_home_dir() + '/.local/share/openmono-theme/bin/openmono-appearance.sh';

const sf = () => St.ThemeContext.get_for_stage(global.stage).scale_factor || 1;

function run(argv, callback) {
    try {
        const p = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        p.communicate_utf8_async(null, null, (proc, res) => {
            let out = '';
            try { out = proc.communicate_utf8_finish(res)[1] || ''; } catch (e) { /* ignore */ }
            if (callback) callback(out, proc.get_successful());
        });
    } catch (e) {
        global.logError(e);
        if (callback) callback('', false);
    }
}
const sh = (cmd, cb) => run(['bash', '-c', cmd], cb);

const dbus = (name, path, iface, method, params) => Gio.DBus.session.call_sync(
    name, path, iface, method, params, null, Gio.DBusCallFlags.NONE, 300, null).deep_unpack();

// ---------------------------------------------------------------- widgets
function icon(name, size) {
    return new St.Icon({ icon_name: name, icon_type: St.IconType.SYMBOLIC, icon_size: size || 16,
                         y_align: Clutter.ActorAlign.CENTER });
}
function label(text, cls) {
    const l = new St.Label({ text: text || '', style_class: cls || 'om-cc-text', y_align: Clutter.ActorAlign.CENTER });
    l.clutter_text.ellipsize = Pango.EllipsizeMode.END;
    return l;
}
function button(cls, child, onClick) {
    const b = new St.Button({ style_class: cls, reactive: true, can_focus: true, track_hover: true, child });
    if (onClick) b.connect('clicked', onClick);
    return b;
}
function box(cls, vertical, children) {
    const b = new St.BoxLayout({ style_class: cls, vertical: !!vertical });
    (children || []).forEach(c => b.add_child(c));
    return b;
}

class Slider {
    constructor(iconName, onChange) {
        this.value = 0;
        this.onChange = onChange;
        this.drag = false;
        this.track = new St.BoxLayout({ style_class: 'om-cc-track', reactive: true, y_align: Clutter.ActorAlign.CENTER });
        this.fill = new St.Widget({ style_class: 'om-cc-fill', y_expand: true });
        this.track.add_child(this.fill);
        this.pct = label('', 'om-cc-pct');
        this.actor = box('om-cc-slider', false, [icon(iconName, 16), this.track, this.pct]);
        const at = e => {
            const [x] = e.get_coords();
            const [left] = this.track.get_transformed_position();
            const [w] = this.track.get_transformed_size();
            this.set(Math.max(0, Math.min(1, (x - left) / w)));
            this.onChange(this.value);
        };
        this.track.connect('button-press-event', (a, e) => { this.drag = true; Clutter.grab_pointer(this.track); at(e); return true; });
        this.track.connect('motion-event', (a, e) => { if (this.drag) at(e); return true; });
        this.track.connect('button-release-event', () => { this.drag = false; Clutter.ungrab_pointer(); return true; });
        this.track.connect('scroll-event', (a, e) => {
            const d = e.get_scroll_direction();
            if (d === Clutter.ScrollDirection.UP || d === Clutter.ScrollDirection.DOWN) {
                this.set(Math.max(0, Math.min(1, this.value + (d === Clutter.ScrollDirection.UP ? 0.05 : -0.05))));
                this.onChange(this.value);
            }
            return true;
        });
    }
    set(v) {
        this.value = v;
        this.fill.set_width(Math.round(SLIDER_W * sf() * v));
        this.pct.text = Math.round(v * 100) + '%';
    }
}

// ---------------------------------------------------------------- applet
class ControlCenter extends Applet.IconApplet {
    constructor(orientation, height, id) {
        super(orientation, height, id);
        this.set_applet_icon_symbolic_name('om-control-center-symbolic');
        this.set_applet_tooltip('Control Center');
        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);
        const open = this.menu.open.bind(this.menu), close = this.menu.close.bind(this.menu);
        this.menu.open = () => open(false);
        this.menu.close = () => close(false);
        this.root = new St.BoxLayout({ style_class: 'om-cc', vertical: true });
        this.menu.box.add_child(this.root);
        this.state = { wifi: false, ssid: '', bt: false, btName: '', airplane: false };
        this.page = 'main';
        this.menu.connect('open-state-changed', (m, isOpen) => {
            if (isOpen) { this.page = 'main'; this.render(); this.refresh(); }
        });
        this.initRotation();
    }

    on_applet_clicked() { this.menu.toggle(); }

    // ---- rendering ------------------------------------------------------
    render() {
        this.root.destroy_all_children();
        if (this.page === 'main') this.renderMain();
        else this.renderDetail();
    }

    row(iconName, on, title, subtitle, onToggle, onMore) {
        const dot = button(on ? 'om-cc-dot om-on' : 'om-cc-dot', icon(iconName, 16), onToggle);
        const texts = box('om-cc-texts', true, [label(title, 'om-cc-title'), label(subtitle, 'om-cc-sub')]);
        const r = box('om-cc-row', false, [dot]);
        if (onMore) {
            const more = button('om-cc-more', box('', false, [texts, icon('go-next-symbolic', 12)]), onMore);
            r.add_child(more);
        } else {
            r.add_child(texts);
        }
        return r;
    }

    small(iconName, title, on, onClick) {
        const b = box('om-cc-smallbox', true, [icon(iconName, 18), label(title, 'om-cc-smalltext')]);
        b.get_children().forEach(c => c.set_x_align(Clutter.ActorAlign.CENTER));
        return button(on ? 'om-cc-small om-on' : 'om-cc-small', b, onClick);
    }

    renderMain() {
        const s = this.state;
        const iface = new Gio.Settings({ schema_id: 'org.cinnamon.desktop.notifications' });
        const color = new Gio.Settings({ schema_id: 'org.cinnamon.settings-daemon.plugins.color' });
        const theme = new Gio.Settings({ schema_id: 'org.cinnamon.desktop.interface' }).get_string('gtk-theme');
        const dnd = !iface.get_boolean('display-notifications');
        const night = color.get_boolean('night-light-enabled');
        const dark = !theme.includes('Light');
        const rotate = !this.rot.get_boolean('orientation-lock');

        const connect = box('om-cc-tile om-cc-connect', true, [
            this.row('network-wireless-signal-excellent-symbolic', s.wifi, 'Wi-Fi', s.wifi ? (s.ssid || 'Not connected') : 'Off',
                     () => this.setWifi(!s.wifi), () => this.go('wifi')),
            this.row('bluetooth-active-symbolic', s.bt, 'Bluetooth', s.bt ? (s.btName || 'On') : 'Off',
                     () => this.setBluetooth(!s.bt), () => this.go('bluetooth')),
            this.row('airplane-mode-symbolic', s.airplane, 'Airplane Mode', s.airplane ? 'On' : 'Off',
                     () => this.setAirplane(!s.airplane)),
        ]);
        const focus = box('om-cc-tile om-cc-focus', true, [
            this.row('weather-clear-night-symbolic', dnd, 'Focus', dnd ? 'Do Not Disturb' : 'Off', () => {
                iface.set_boolean('display-notifications', dnd); this.render();
            }),
        ]);
        const grid = box('om-cc-col', true, [
            focus,
            box('om-cc-pair', false, [
                this.small('night-light-symbolic', 'Night Light', night, () => { color.set_boolean('night-light-enabled', !night); this.render(); }),
                this.small('preferences-color-symbolic', 'Dark Mode', dark, () => {
                    this.menu.close();
                    run([APPEARANCE, dark ? 'light' : 'dark']);
                }),
            ]),
            box('om-cc-pair', false, [
                this.small('view-refresh-symbolic', 'Auto Rotate', rotate, () => { this.rot.set_boolean('orientation-lock', rotate); this.render(); }),
                this.small('camera-photo-symbolic', 'Screenshot', false, () => { this.menu.close(); run(['gnome-screenshot', '-i']); }),
            ]),
        ]);
        this.root.add_child(box('om-cc-top', false, [connect, grid]));

        this.brightness = new Slider('display-brightness-symbolic', v => this.setBrightness(v));
        this.root.add_child(box('om-cc-tile', true, [label('Display', 'om-cc-title'), this.brightness.actor]));

        this.volume = new Slider('audio-volume-high-symbolic', v => this.setVolume(v));
        const head = box('om-cc-head', false, [label('Sound', 'om-cc-title')]);
        head.add_child(new St.Widget({ x_expand: true }));
        head.add_child(button('om-cc-link', box('', false, [label('Output', 'om-cc-sub'), icon('go-next-symbolic', 12)]), () => this.go('sound')));
        this.root.add_child(box('om-cc-tile', true, [head, this.volume.actor]));

        this.renderPlayer();
        this.brightness.set(this.state.bright || 0);
        this.volume.set(this.state.vol || 0);
    }

    // ---- Now Playing (MPRIS) ---------------------------------------------
    player() {
        try {
            const names = dbus('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'ListNames', null)[0]
                .filter(n => n.startsWith('org.mpris.MediaPlayer2.'));
            let found = null;
            for (const n of names) {
                const get = prop => dbus(n, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'Get',
                    new GLib.Variant('(ss)', ['org.mpris.MediaPlayer2.Player', prop]))[0].deep_unpack();
                const status = get('PlaybackStatus');
                const meta = get('Metadata');
                const val = k => meta[k] ? meta[k].deep_unpack() : '';
                const p = { name: n, playing: status === 'Playing', title: val('xesam:title'),
                            artist: [].concat(val('xesam:artist') || []).join(', ') };
                if (p.playing) return p;
                if (!found && p.title) found = p;
            }
            return found;
        } catch (e) { return null; }
    }

    renderPlayer() {
        const p = this.player();
        const call = method => {
            try { dbus(p.name, '/org/mpris/MediaPlayer2', 'org.mpris.MediaPlayer2.Player', method, null); } catch (e) { /* gone */ }
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, 250, () => { if (this.menu.isOpen && this.page === 'main') this.render(); return false; });
        };
        const texts = box('om-cc-texts', true, [label(p ? (p.title || 'Unknown') : 'Not Playing', 'om-cc-title'),
                                                label(p ? p.artist : '', 'om-cc-sub')]);
        texts.x_expand = true;
        const tile = box('om-cc-tile om-cc-player', false, [texts]);
        [['media-skip-backward-symbolic', 'Previous'], [p && p.playing ? 'media-playback-pause-symbolic' : 'media-playback-start-symbolic', 'PlayPause'],
         ['media-skip-forward-symbolic', 'Next']].forEach(([ic, m]) => {
            const b = button('om-cc-media', icon(ic, 16), p ? () => call(m) : null);
            b.reactive = !!p;
            b.opacity = p ? 255 : 90;
            tile.add_child(b);
        });
        this.root.add_child(tile);
    }

    // ---- detail views -----------------------------------------------------
    go(page) {
        this.page = page;
        this.items = null;
        this.render();
        if (page === 'wifi') this.listWifi();
        else if (page === 'bluetooth') this.listBluetooth();
        else this.listSinks();
    }

    renderDetail() {
        const title = { wifi: 'Wi-Fi', bluetooth: 'Bluetooth', sound: 'Sound Output' }[this.page];
        const back = button('om-cc-back', box('', false, [icon('go-previous-symbolic', 12), label(title, 'om-cc-title')]),
                            () => { this.page = 'main'; this.render(); this.refresh(); });
        const head = box('om-cc-head', false, [back, new St.Widget({ x_expand: true })]);
        if (this.page !== 'sound') {
            const on = this.page === 'wifi' ? this.state.wifi : this.state.bt;
            head.add_child(button(on ? 'om-cc-switch om-on' : 'om-cc-switch', label(on ? 'On' : 'Off'), () => {
                if (this.page === 'wifi') this.setWifi(!on); else this.setBluetooth(!on);
            }));
        }
        const list = box('om-cc-list', true);
        if (this.items === null) list.add_child(label('Searching…', 'om-cc-sub'));
        else if (!this.items.length) list.add_child(label('Nothing found', 'om-cc-sub'));
        else this.items.forEach(it => {
            const row = box('om-cc-itemrow', false, [icon(it.icon, 14), label(it.name, 'om-cc-text')]);
            row.add_child(new St.Widget({ x_expand: true }));
            if (it.note) row.add_child(label(it.note, 'om-cc-sub'));
            const b = button(it.active ? 'om-cc-item om-active' : 'om-cc-item', row, it.action);
            b.x_expand = true;
            row.x_expand = true;
            list.add_child(b);
        });
        const wrap = box('om-cc-tile', true, [head, list]);
        this.root.add_child(wrap);
        const settings = { wifi: ['Network Settings…', ['cinnamon-settings', 'network']],
                           bluetooth: ['Bluetooth Settings…', ['blueman-manager']],
                           sound: ['Sound Settings…', ['cinnamon-settings', 'sound']] }[this.page];
        this.root.add_child(button('om-cc-footer', label(settings[0]), () => { this.menu.close(); run(settings[1]); }));
    }

    show(page, items) {
        if (this.page !== page) return;
        this.items = items;
        if (this.menu.isOpen) this.render();
    }

    listWifi() {
        run(['nmcli', '-t', '-f', 'NAME,TYPE', 'connection', 'show'], saved => {
            const known = saved.split('\n').filter(l => l.endsWith(':802-11-wireless')).map(l => l.slice(0, l.lastIndexOf(':')));
            run(['nmcli', '-t', '-f', 'IN-USE,SIGNAL,SECURITY,SSID', 'device', 'wifi', 'list'], out => {
                const seen = new Set(), items = [];
                out.split('\n').forEach(line => {
                    const m = line.match(/^(.?):(\d+):([^:]*):(.*)$/);
                    if (!m || !m[4] || seen.has(m[4])) return;
                    const ssid = m[4].replace(/\\:/g, ':'), active = m[1] === '*', secure = !!m[3] && m[3] !== '--';
                    seen.add(m[4]);
                    const saved_ = known.includes(ssid);
                    items.push({ name: ssid, active, icon: 'network-wireless-signal-' + (m[2] > 75 ? 'excellent' : m[2] > 50 ? 'good' : m[2] > 25 ? 'ok' : 'weak') + '-symbolic',
                        note: active ? 'Connected' : saved_ ? 'Saved' : secure ? 'Secured' : '',
                        rank: (active ? 0 : saved_ ? 1 : 2) * 1000 - m[2],
                        action: () => {
                            // never ask for passwords here: new secured networks go to the system dialog
                            if (!saved_ && secure) { this.menu.close(); run(['cinnamon-settings', 'network']); return; }
                            run(saved_ ? ['nmcli', 'connection', 'up', 'id', ssid] : ['nmcli', 'device', 'wifi', 'connect', ssid],
                                () => { this.listWifi(); this.refresh(); });
                        } });
                });
                items.sort((a, b) => a.rank - b.rank);
                this.show('wifi', items.slice(0, 8));
            });
        });
    }

    listBluetooth() {
        sh('bluetoothctl devices Paired; echo ---; bluetoothctl devices Connected', out => {
            const [paired, connected] = out.split('---');
            const live = (connected || '').split('\n').map(l => l.split(' ')[1]).filter(Boolean);
            const items = (paired || '').split('\n').map(l => l.match(/^Device (\S+) (.*)$/)).filter(Boolean).map(m => {
                const on = live.includes(m[1]);
                return { name: m[2], active: on, icon: 'bluetooth-active-symbolic', note: on ? 'Connected' : '',
                         action: () => run(['bluetoothctl', on ? 'disconnect' : 'connect', m[1]], () => { this.listBluetooth(); this.refresh(); }) };
            });
            this.show('bluetooth', items);
        });
    }

    listSinks() {
        sh("pactl get-default-sink; echo ---; pactl list sinks | grep -E '^[[:space:]]*(Name|Description):'", out => {
            const [def, rest] = out.split('---');
            const items = [];
            let name = null;
            (rest || '').split('\n').forEach(l => {
                const m = l.trim().match(/^(Name|Description): (.*)$/);
                if (!m) return;
                if (m[1] === 'Name') { name = m[2]; return; }
                const id = name, active = id === def.trim();
                items.push({ name: m[2], active, icon: 'audio-volume-high-symbolic', note: active ? 'Selected' : '',
                             action: () => run(['pactl', 'set-default-sink', id], () => this.listSinks()) });
            });
            this.show('sound', items);
        });
    }

    // ---- state -------------------------------------------------------------
    refresh() {
        const done = () => { if (this.menu.isOpen && this.page === 'main') this.render(); };
        sh("echo W=$(nmcli radio wifi); echo S=$(nmcli -t -f ACTIVE,SSID dev wifi 2>/dev/null | grep '^yes:' | head -1 | cut -d: -f2-); " +
           "echo B=$(bluetoothctl show 2>/dev/null | awk '/Powered:/{print $2}'); echo N=$(bluetoothctl devices Connected 2>/dev/null | head -1 | cut -d' ' -f3-); " +
           "echo V=$(pactl get-sink-volume @DEFAULT_SINK@ | grep -oE '[0-9]+%' | head -1 | tr -d %); " +
           "echo L=$(gdbus call --session -d org.cinnamon.SettingsDaemon.Power -o /org/cinnamon/SettingsDaemon/Power -m org.cinnamon.SettingsDaemon.Power.Screen.GetPercentage | sed -E 's/.*uint32 ([0-9]+).*/\\1/')",
           out => {
               const v = {};
               out.split('\n').forEach(l => { const i = l.indexOf('='); if (i > 0) v[l.slice(0, i)] = l.slice(i + 1); });
               const s = this.state;
               s.wifi = v.W === 'enabled'; s.ssid = v.S || ''; s.bt = v.B === 'yes'; s.btName = v.N || '';
               s.airplane = !s.wifi && !s.bt;
               s.vol = Math.min(1, (parseInt(v.V, 10) || 0) / 100);
               s.bright = Math.min(1, (parseInt(v.L, 10) || 0) / 100);
               done();
           });
    }

    after(page) {
        GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1200, () => {
            this.refresh();
            if (this.page === 'wifi' && page === 'wifi') this.listWifi();
            if (this.page === 'bluetooth' && page === 'bluetooth') this.listBluetooth();
            return false;
        });
    }
    setWifi(on) { this.state.wifi = on; this.render(); run(['nmcli', 'radio', 'wifi', on ? 'on' : 'off'], () => this.after('wifi')); }
    setBluetooth(on) { this.state.bt = on; this.render(); run(['bluetoothctl', 'power', on ? 'on' : 'off'], () => this.after('bluetooth')); }
    setAirplane(on) {
        this.state.airplane = on; this.state.wifi = !on; this.state.bt = !on; this.render();
        sh(on ? 'nmcli radio all off; bluetoothctl power off' : 'nmcli radio all on; bluetoothctl power on', () => this.after());
    }
    setVolume(v) {
        this.state.vol = v;
        this.throttle('vol', () => run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', Math.round(this.state.vol * 100) + '%']));
    }
    setBrightness(v) {
        this.state.bright = Math.max(0.05, v);      // never a black screen
        this.throttle('br', () => run(['gdbus', 'call', '--session', '-d', 'org.cinnamon.SettingsDaemon.Power', '-o', '/org/cinnamon/SettingsDaemon/Power',
            '-m', 'org.cinnamon.SettingsDaemon.Power.Screen.SetPercentage', 'uint32 ' + Math.round(this.state.bright * 100)]));
    }
    throttle(key, fn) {
        this.timers = this.timers || {};
        if (this.timers[key]) return;
        this.timers[key] = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 90, () => { this.timers[key] = 0; fn(); return false; });
    }

    // ---- rotation: keyboard and touchpad off while the screen is flipped --
    initRotation() {
        this.rot = new Gio.Settings({ schema_id: ROT_SCHEMA });
        this.orient = ROT_NORMAL;
        this.inputsOff = false;
        if (global.openmonoRotationOwner) return;   // a second bar has its own copy: one sensor is enough
        global.openmonoRotationOwner = this;
        this.rotId = this.rot.connect('changed::orientation-lock', () => { this.applyInputs(); if (this.menu.isOpen) this.render(); });
        try {
            this.sensor = Gio.Subprocess.new(['monitor-sensor', '--accel'], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            this.stream = new Gio.DataInputStream({ base_stream: this.sensor.get_stdout_pipe() });
            this.readSensor();
        } catch (e) { global.logError(e); }
        this.applyInputs();
    }
    applyInputs() {
        const off = !this.rot.get_boolean('orientation-lock') && this.orient !== ROT_NORMAL;
        if (off === this.inputsOff) return;
        this.inputsOff = off;
        ROT_INPUTS.forEach(n => run(['xinput', off ? 'disable' : 'enable', n]));
        if (off) Main.notify('Screen rotated', 'Keyboard and touchpad disabled');
    }
    readSensor() {
        this.stream.read_line_async(GLib.PRIORITY_DEFAULT, null, (st, res) => {
            try {
                const [line] = st.read_line_finish_utf8(res);
                if (line === null) return;
                const m = line.match(/orientation(?: changed)?: ([a-z-]+)/);
                if (m && m[1] !== 'undefined') { this.orient = m[1]; this.applyInputs(); }
                this.readSensor();
            } catch (e) { /* applet removed */ }
        });
    }
    on_applet_removed_from_panel() {
        if (global.openmonoRotationOwner === this) global.openmonoRotationOwner = null;
        if (this.rotId) this.rot.disconnect(this.rotId);
        if (this.sensor) this.sensor.force_exit();
        if (this.inputsOff) ROT_INPUTS.forEach(n => run(['xinput', 'enable', n]));
    }
}

function main(metadata, orientation, height, id) {
    return new ControlCenter(orientation, height, id);
}
