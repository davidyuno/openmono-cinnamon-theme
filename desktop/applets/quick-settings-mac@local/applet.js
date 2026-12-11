const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Slider = imports.ui.slider;
const Util = imports.misc.util;
const St = imports.gi.St;
const GLib = imports.gi.GLib;
const Gio = imports.gi.Gio;
const Lang = imports.lang;
const Mainloop = imports.mainloop;
const Main = imports.ui.main;

const ROT_SCHEMA = "org.cinnamon.settings-daemon.peripherals.touchscreen";
const ROT_NORMAL = "right-up"; // pose normal de laptop (iio-sensor-proxy)
const ROT_INPUTS = ["AT Translated Set 2 keyboard", "py-evdev-uinput", "ALPS0001:00 36B6:C001 Touchpad"];

function _spawnAsyncOutput(cmd, callback) {
    try {
        let proc = Gio.Subprocess.new(
            ["bash", "-c", cmd],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE
        );
        proc.communicate_utf8_async(null, null, function (proc, res) {
            try {
                let [, stdout] = proc.communicate_utf8_finish(res);
                callback(stdout || "");
            } catch (e) {
                callback("");
            }
        });
    } catch (e) {
        global.logError("QuickSettings spawn: " + e);
        callback("");
    }
}

function _runShell(cmd) {
    try {
        Gio.Subprocess.new(["bash", "-c", cmd],
            Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE);
        global.log("[QS] " + cmd);
    } catch (e) {
        global.logError("[QS] failed: " + cmd + " => " + e);
    }
}

class QuickSettingsApplet extends Applet.IconApplet {
    constructor(orientation, panel_height, instance_id) {
        super(orientation, panel_height, instance_id);
        this.setAllowedLayout(Applet.AllowedLayout.BOTH);
        this.set_applet_icon_symbolic_name("mactahoe-control-center-symbolic");
        this.set_applet_tooltip("Quick Settings");
        this.actor.add_style_class_name("quick-settings-applet");

        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);
        this.menu.actor.add_style_class_name("qs-popup");

        // sin animacion al abrir/cerrar (tambien al cerrar con clic fuera o Esc)
        let _open = this.menu.open.bind(this.menu), _close = this.menu.close.bind(this.menu);
        this.menu.open = function () { _open(false); };
        this.menu.close = function () { _close(false); };

        this._hasBacklight = this._detectBacklight();
        this._buildMenu();
        this._initRotation();

        this.menu.connect("open-state-changed", Lang.bind(this, this._onMenuOpenStateChanged));
    }

    // ---- Girar pantalla + desactivar teclado/touchpad al voltear ----
    _initRotation() {
        this._rot = new Gio.Settings({ schema_id: ROT_SCHEMA });
        this._orient = ROT_NORMAL;
        this._inputsOff = false;
        this._rotSigId = this._rot.connect("changed::orientation-lock", Lang.bind(this, this._onRotChanged));
        try {
            this._sensor = Gio.Subprocess.new(["monitor-sensor", "--accel"],
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            this._sensorStream = new Gio.DataInputStream({ base_stream: this._sensor.get_stdout_pipe() });
            this._readSensor();
        } catch (e) { global.logError("[QS] sensor: " + e); }
        this._onRotChanged();
    }

    _onRotChanged() {
        let on = !this._rot.get_boolean("orientation-lock");
        if (this._refs.rot.item) this._refs.rot.item.setToggleState(on);
        this._applyInputs();
    }

    _applyInputs() {
        let off = !this._rot.get_boolean("orientation-lock") && this._orient !== ROT_NORMAL;
        if (off === this._inputsOff) return;
        this._inputsOff = off;
        ROT_INPUTS.forEach(n => _runShell("xinput " + (off ? "disable" : "enable") + " '" + n + "'"));
        if (off) Main.notify("Pantalla girada", "Teclado y touchpad desactivados");
    }

    _readSensor() {
        this._sensorStream.read_line_async(GLib.PRIORITY_DEFAULT, null, (st, res) => {
            try {
                let [line] = st.read_line_finish_utf8(res);
                if (line === null) return;
                let m = line.match(/orientation(?: changed)?: ([a-z-]+)/);
                if (m && m[1] !== "undefined") { this._orient = m[1]; this._applyInputs(); }
                this._readSensor();
            } catch (e) {}
        });
    }

    on_applet_removed_from_panel() {
        if (this._rotSigId) this._rot.disconnect(this._rotSigId);
        if (this._sensor) this._sensor.force_exit();
        if (this._inputsOff) ROT_INPUTS.forEach(n => _runShell("xinput enable '" + n + "'"));
    }

    _detectBacklight() {
        try {
            let dir = Gio.File.new_for_path("/sys/class/backlight");
            let en = dir.enumerate_children("standard::name", 0, null);
            return en.next_file(null) !== null;
        } catch (e) {
            return false;
        }
    }

    _addSliderRow(iconName, initial, onChange, store) {
        let item = new PopupMenu.PopupBaseMenuItem({ reactive: false });
        let icon = new St.Icon({
            icon_name: iconName,
            icon_type: St.IconType.SYMBOLIC,
            style_class: "popup-menu-icon",
        });
        item.addActor(icon);
        let slider = new Slider.Slider(initial);
        slider.connect("value-changed", function (s, value) {
            onChange(value);
        });
        // Cinnamon 6.x: Slider IS el actor (no .actor wrapper)
        let sliderActor = slider.actor || slider;
        item.addActor(sliderActor, { expand: true });
        this.menu.addMenuItem(item);
        store.slider = slider;
        return slider;
    }

    _addSwitchRow(label, iconName, onToggle, store) {
        // Cinnamon 6.x soporta PopupSwitchIconMenuItem
        let SwitchCls = PopupMenu.PopupSwitchIconMenuItem || PopupMenu.PopupSwitchMenuItem;
        let item;
        if (PopupMenu.PopupSwitchIconMenuItem) {
            item = new PopupMenu.PopupSwitchIconMenuItem(
                label, false, iconName, St.IconType.SYMBOLIC
            );
        } else {
            item = new PopupMenu.PopupSwitchMenuItem(label, false);
        }
        item.connect("toggled", function (it, state) {
            onToggle(state);
        });
        this.menu.addMenuItem(item);
        store.item = item;
        return item;
    }

    _powerButton(iconName, tooltip, onClick) {
        let btn = new St.Button({
            style_class: "qs-power-btn",
            reactive: true,
            can_focus: true,
            track_hover: true,
            child: new St.Icon({
                icon_name: iconName,
                icon_type: St.IconType.SYMBOLIC,
                icon_size: 22,
            }),
        });
        btn.connect("clicked", function () { onClick(); });
        return btn;
    }

    _buildMenu() {
        this._refs = { vol: {}, br: {}, wifi: {}, bt: {}, nl: {}, dark: {}, rot: {} };

        // Volumen
        this._addSliderRow(
            "audio-volume-high-symbolic",
            0.5,
            function (v) {
                let pct = Math.round(v * 100);
                _runShell("pactl set-sink-volume @DEFAULT_SINK@ " + pct + "%");
            },
            this._refs.vol
        );

        // Brillo (si hay backlight)
        if (this._hasBacklight) {
            this._addSliderRow(
                "display-brightness-symbolic",
                0.5,
                function (v) {
                    let pct = Math.max(1, Math.round(v * 100));
                    _runShell("brightnessctl set " + pct + "%");
                },
                this._refs.br
            );
        }

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        // Wi-Fi
        this._addSwitchRow(
            "Wi-Fi",
            "network-wireless-signal-good-symbolic",
            function (state) {
                _runShell("nmcli radio wifi " + (state ? "on" : "off"));
            },
            this._refs.wifi
        );

        // Bluetooth
        this._addSwitchRow(
            "Bluetooth",
            "bluetooth-active-symbolic",
            function (state) {
                _runShell("bluetoothctl power " + (state ? "on" : "off"));
            },
            this._refs.bt
        );

        // Night Light
        this._addSwitchRow(
            "Night Light",
            "night-light-symbolic",
            function (state) {
                _runShell(
                    "gsettings set org.cinnamon.settings-daemon.plugins.color night-light-enabled " +
                    (state ? "true" : "false")
                );
            },
            this._refs.nl
        );

        // Girar pantalla (auto-rotate). Al voltear: teclado y touchpad off
        this._addSwitchRow(
            "Girar pantalla",
            "object-rotate-right-symbolic",
            Lang.bind(this, function (state) {
                this._rot.set_boolean("orientation-lock", !state);
            }),
            this._refs.rot
        );

        // Dark Mode: OpenMono oscuro <-> claro. Solo cambia la apariencia (no toca barra, applets ni dock)
        this._addSwitchRow(
            "Dark Mode",
            "weather-clear-night-symbolic",
            function (state) {
                _runShell(GLib.get_home_dir() + "/.local/share/openmono-theme/bin/openmono-appearance.sh " + (state ? "dark" : "light"));
            },
            this._refs.dark
        );

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        // Fila de power: lock, logout, restart, shutdown
        let powerItem = new PopupMenu.PopupBaseMenuItem({ reactive: false });
        let row = new St.BoxLayout({ style_class: "qs-power-row" });
        row.add(this._powerButton("system-lock-screen-symbolic", "Lock", function () {
            _runShell("cinnamon-screensaver-command -l");
        }));
        row.add(this._powerButton("system-log-out-symbolic", "Logout", function () {
            _runShell("cinnamon-session-quit --logout");
        }));
        row.add(this._powerButton("system-reboot-symbolic", "Restart", function () {
            _runShell("cinnamon-session-quit --reboot");
        }));
        row.add(this._powerButton("system-shutdown-symbolic", "Shutdown", function () {
            _runShell("cinnamon-session-quit --power-off");
        }));
        powerItem.addActor(row, { expand: true });
        this.menu.addMenuItem(powerItem);
    }

    _onMenuOpenStateChanged(menu, open) {
        if (open) Mainloop.timeout_add(250, () => { if (this.menu.isOpen) this._refresh(); return false; });
    }

    _refresh() {
        let refs = this._refs;

        // Volumen
        _spawnAsyncOutput(
            "pactl get-sink-volume @DEFAULT_SINK@ 2>/dev/null | grep -oP '[0-9]+(?=%)' | head -n1",
            function (out) {
                let v = parseInt(out.trim(), 10);
                if (!isNaN(v) && refs.vol.slider) refs.vol.slider.setValue(Math.min(1, v / 100));
            }
        );

        // Brillo
        if (refs.br.slider) {
            _spawnAsyncOutput(
                "echo $(brightnessctl get) $(brightnessctl max)",
                function (out) {
                    let parts = out.trim().split(/\s+/);
                    if (parts.length === 2) {
                        let cur = parseInt(parts[0], 10);
                        let max = parseInt(parts[1], 10);
                        if (max > 0) refs.br.slider.setValue(cur / max);
                    }
                }
            );
        }

        // Wi-Fi
        _spawnAsyncOutput("nmcli radio wifi 2>/dev/null", function (out) {
            if (refs.wifi.item)
                refs.wifi.item.setToggleState(out.trim() === "enabled");
        });

        // Bluetooth
        _spawnAsyncOutput(
            "bluetoothctl show 2>/dev/null | grep -i 'Powered:' | awk '{print $2}'",
            function (out) {
                if (refs.bt.item) refs.bt.item.setToggleState(out.trim() === "yes");
            }
        );

        // Night Light
        _spawnAsyncOutput(
            "gsettings get org.cinnamon.settings-daemon.plugins.color night-light-enabled 2>/dev/null",
            function (out) {
                if (refs.nl.item) refs.nl.item.setToggleState(out.trim() === "true");
            }
        );

        // Dark Mode: encendido salvo que el tema activo sea una variante clara
        _spawnAsyncOutput(
            "gsettings get org.cinnamon.desktop.interface gtk-theme",
            function (out) {
                if (refs.dark.item)
                    refs.dark.item.setToggleState(out.indexOf("Light") === -1);
            }
        );
    }

    on_applet_clicked() {
        // sin animacion de apertura: en esta pantalla (2560x1440) el fade tarda ~1s
        if (this.menu.isOpen) this.menu.close(false);
        else this.menu.open(false);
    }
}

function main(metadata, orientation, panel_height, instance_id) {
    return new QuickSettingsApplet(orientation, panel_height, instance_id);
}
