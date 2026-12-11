const Applet = imports.ui.applet;
const ByteArray = imports.byteArray;
const Clutter = imports.gi.Clutter;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Interfaces = imports.misc.interfaces
const Lang = imports.lang;
const Mainloop = imports.mainloop;
const St = imports.gi.St;
const Tooltips = imports.ui.tooltips;
const UPowerGlib = imports.gi.UPowerGlib;
const PopupMenu = imports.ui.popupMenu;
const Main = imports.ui.main;
const Settings = imports.ui.settings;

const BrightnessBusName = "org.cinnamon.SettingsDaemon.Power.Screen";
const KeyboardBusName = "org.cinnamon.SettingsDaemon.Power.Keyboard";

const TDP_RAPL_DIR = "/sys/class/powercap/intel-rapl/intel-rapl:0";
const TDP_LIMIT_PATH = TDP_RAPL_DIR + "/constraint_0_power_limit_uw";
const TDP_HELPER = "/usr/local/bin/gpd-set-tdp";
const TDP_MIN_W = 3;
const TDP_MAX_W = 12;
const FAN_HELPER = "/usr/local/bin/gpd-set-fan";
const FAN_MODE_PATH = "/var/lib/gpd-fan/mode";

function readSysfsInt(path) {
    try {
        let [ok, contents] = Gio.File.new_for_path(path).load_contents(null);
        if (!ok)
            return null;
        let n = parseInt(ByteArray.toString(contents).trim(), 10);
        return isNaN(n) ? null : n;
    } catch (e) {
        return null;
    }
}

const CSD_BACKLIGHT_NOT_SUPPORTED_CODE = 1;

const PANEL_EDIT_MODE_KEY = "panel-edit-mode";

const {
    DeviceKind: UPDeviceKind,
    DeviceLevel: UPDeviceLevel,
    DeviceState: UPDeviceState,
    Device: UPDevice
} = UPowerGlib

const POWER_PROFILES = {
    "power-saver": _("Power Saver"),
    "balanced": _("Balanced"),
    "performance": _("Performance")
};

function deviceLevelToString(level) {
    switch (level) {
        case UPDeviceLevel.FULL:
            return _("Battery full");
        case UPDeviceLevel.HIGH:
            return _("Battery almost full");
        case UPDeviceLevel.NORMAL:
            return _("Battery good");
        case UPDeviceLevel.LOW:
            return _("Low battery");
        case UPDeviceLevel.CRITICAL:
            return _("Critically low battery");
        default:
            return _("Unknown");
    }
}

function deviceKindToString(kind) {
    switch (kind) {
        case UPDeviceKind.LINE_POWER:
            return _("AC adapter");
        case UPDeviceKind.BATTERY:
            return _("Laptop battery");
        case UPDeviceKind.UPS:
            return _("UPS");
        case UPDeviceKind.MONITOR:
            return _("Monitor");
        case UPDeviceKind.MOUSE:
            return _("Mouse");
        case UPDeviceKind.KEYBOARD:
            return _("Keyboard");
        case UPDeviceKind.PDA:
            return _("PDA");
        case UPDeviceKind.PHONE:
            return _("Cell phone");
        case UPDeviceKind.MEDIA_PLAYER:
            return _("Media player");
        case UPDeviceKind.TABLET:
            return _("Tablet");
        case UPDeviceKind.COMPUTER:
            return _("Computer");
        case UPDeviceKind.GAMING_INPUT:
            return _("Gaming input");
        case UPDeviceKind.PEN:
            return _("Pen");
        case UPDeviceKind.TOUCHPAD:
            return _("Touchpad");
        case UPDeviceKind.MODEM:
            return _("Modem");
        case UPDeviceKind.NETWORK:
            return _("Network");
        case UPDeviceKind.HEADSET:
            return _("Headset");
        case UPDeviceKind.SPEAKERS:
            return _("Speakers");
        case UPDeviceKind.HEADPHONES:
            return _("Headphones");
        case UPDeviceKind.VIDEO:
            return _("Video");
        case UPDeviceKind.OTHER_AUDIO:
            return _("Audio device");
        case UPDeviceKind.REMOTE_CONTROL:
            return _("Remote control");
        case UPDeviceKind.PRINTER:
            return _("Printer");
        case UPDeviceKind.SCANNER:
            return _("Scanner");
        case UPDeviceKind.CAMERA:
            return _("Camera");
        case UPDeviceKind.WEARABLE:
            return _("Wearable");
        case UPDeviceKind.TOY:
            return _("Toy");
        case UPDeviceKind.BLUETOOTH_GENERIC:
            return _("Bluetooth device");
        default: {
            try {
                return UPDevice.kind_to_string(kind).replaceAll("-", " ").capitalize();
            } catch {
                return _("Unknown");
            }
        }
    }
}

function deviceKindToIcon(kind, icon) {
    switch (kind) {
        case UPDeviceKind.MONITOR:
            return ("xsi-video-display");
        case UPDeviceKind.MOUSE:
            return ("xsi-input-mouse");
        case UPDeviceKind.KEYBOARD:
            return ("xsi-input-keyboard");
        case UPDeviceKind.PHONE:
        case UPDeviceKind.MEDIA_PLAYER:
            return ("xsi-phone-apple-iphone");
        case UPDeviceKind.TABLET:
            return ("xsi-input-tablet");
        case UPDeviceKind.COMPUTER:
            return ("xsi-computer");
        case UPDeviceKind.GAMING_INPUT:
            return ("xsi-input-gaming");
        case UPDeviceKind.TOUCHPAD:
            return ("xsi-input-touchpad");
        case UPDeviceKind.HEADSET:
            return ("xsi-audio-headset");
        case UPDeviceKind.SPEAKERS:
            return ("xsi-audio-speakers");
        case UPDeviceKind.HEADPHONES:
            return ("xsi-audio-headphones");
        case UPDeviceKind.PRINTER:
            return ("xsi-printer");
        case UPDeviceKind.SCANNER:
            return ("xsi-scanner");
        case UPDeviceKind.CAMERA:
            return ("xsi-camera-photo");
        default:
            if (icon) {
                return icon;
            }
            else {
                return ("xsi-battery-level-100");
            }
    }
}

function reportsPreciseLevels(battery_level) {
    return battery_level == UPDeviceLevel.NONE;
}

class DeviceItem extends PopupMenu.PopupBaseMenuItem {
    constructor(device, status, aliases) {
        super({ reactive: false });

        let [device_id, vendor, model, device_kind, icon, percentage, state, battery_level, time] = device;

        this._box = new St.BoxLayout({ style_class: 'popup-device-menu-item' });
        this._vbox = new St.BoxLayout({ style_class: 'popup-device-menu-item', vertical: true });

        let description = deviceKindToString(device_kind);
        if (vendor != "" || model != "") {
            description = "%s %s".format(vendor, model);
        }

        for (let i = 0; i < aliases.length; ++i) {
            let alias = aliases[i];
            try {
                let parts = alias.split(':=');
                if (parts[0] == device_id) {
                    description = parts[1];
                }
            }
            catch (e) {
                // ignore malformed aliases
                global.logError(alias);
            }
        }

        let statusLabel = null;

        if (battery_level == UPDeviceLevel.NONE) {
            this.label = new St.Label({ text: "%s %d%%".format(description, Math.round(percentage)) });
            statusLabel = new St.Label({ text: "%s".format(status), style_class: 'popup-inactive-menu-item' });
        } else {
            this.label = new St.Label({ text: "%s".format(description) });
            statusLabel = new St.Label({ text: "%s".format(deviceLevelToString(battery_level)), style_class: 'popup-inactive-menu-item' });
        }

        let device_icon = deviceKindToIcon(device_kind, icon);
        if (device_icon == icon) {
            this._icon = new St.Icon({ gicon: Gio.icon_new_for_string(icon), icon_type: St.IconType.SYMBOLIC, style_class: 'popup-menu-icon' });
        }
        else {
            this._icon = new St.Icon({ icon_name: device_icon, icon_type: St.IconType.SYMBOLIC, icon_size: 16 });
        }

        this._box.add_actor(this._icon);
        this._box.add_actor(this.label);

        this._vbox.add_actor(this._box);
        this._vbox.add_actor(statusLabel);

        this.addActor(this._vbox);

    }
}

class BrightnessSlider extends PopupMenu.PopupSliderMenuItem {
    constructor(applet, label, icon, busName, minimum_value) {
        super(0);
        this.actor.hide();

        this._applet = applet;
        this._seeking = false;
        this._minimum_value = minimum_value;
        this._step = .05;

        this.connect("drag-begin", Lang.bind(this, function () {
            this._seeking = true;
        }));
        this.connect("drag-end", Lang.bind(this, function () {
            this._seeking = false;
        }));

        this.icon = new St.Icon({ icon_name: icon, icon_type: St.IconType.SYMBOLIC, icon_size: 16 });
        this.removeActor(this._slider);
        this.addActor(this.icon, { span: 0 });
        this.addActor(this._slider, { span: -1, expand: true });

        this.label = label;
        this.tooltipText = label;
        this.tooltip = new Tooltips.Tooltip(this.actor, this.tooltipText);

        Interfaces.getDBusProxyAsync(busName, Lang.bind(this, function (proxy, error) {
            this._proxy = proxy;
            this._proxy.GetPercentageRemote(Lang.bind(this, this._dbusAcquired));
        }));
    }

    _dbusAcquired(b, error) {
        if (error)
            return;

        try {
            this._proxy.GetStepRemote((step, error) => {
                if (error != null) {
                    if (error.code != CSD_BACKLIGHT_NOT_SUPPORTED_CODE) {
                        global.logError(`Could not get backlight step for ${busName}: ${error.message}`);
                        return;
                    } else {
                        this._step = .05;
                    }
                }
                this._step = (step / 100);
            });
        } catch (e) {
            this._step = .05;
        }

        this._updateBrightnessLabel(b);
        this.setValue(b / 100);
        this.connect("value-changed", Lang.bind(this, this._sliderChanged));

        this.actor.show();

        //get notified
        this._proxy.connectSignal('Changed', Lang.bind(this, this._getBrightness));
        this._applet.menu.connect("open-state-changed", Lang.bind(this, this._getBrightnessForcedUpdate));
    }

    _sliderChanged(slider, value) {
        if (value < this._minimum_value) {
            value = this._minimum_value;
        }

        let i = this._minimum_value;
        let v = value;
        let step = this._step;

        while (i < 1.0) {
            if (v > (i + step)) {
                i = i + step;
                continue;
            }

            if (((i + step) - v) < (v - i)) {
                v = i + step;
            } else {
                v = i;
            }

            break;
        }

        this.setValue(v);

        // A non-zero minimum brightness can cause our stepped value
        // to exceed 100, making the slider jitter (because c-s-d rejects
        // the value)
        this._setBrightness(Math.min(100, Math.round(v * 100)));
    }

    _getBrightness() {
        //This func is called when dbus signal is received.
        //Only update items value when slider is not used
        if (!this._seeking)
            this._getBrightnessForcedUpdate();
    }

    _getBrightnessForcedUpdate() {
        this._proxy.GetPercentageRemote(Lang.bind(this, function (b) {
            this._updateBrightnessLabel(b);
            this.setValue(b / 100);
        }));
    }

    _setBrightness(value) {
        this._proxy.SetPercentageRemote(value, Lang.bind(this, function (b) {
            this._updateBrightnessLabel(b);
        }));
    }

    _updateBrightnessLabel(value) {
        this.tooltipText = this.label;
        if (value)
            this.tooltipText += ": " + value + "%";

        this.tooltip.set_text(this.tooltipText);
        if (this._dragging)
            this.tooltip.show();
    }

    /* Overriding PopupSliderMenuItem so we can modify the scroll step */
    _onScrollEvent(actor, event) {
        let direction = event.get_scroll_direction();

        if (direction == Clutter.ScrollDirection.DOWN) {
            this._proxy.StepDownRemote(function () { });
        }
        else if (direction == Clutter.ScrollDirection.UP) {
            this._proxy.StepUpRemote(function () { });
        }

        this._slider.queue_repaint();
    }
}

const TDP_STEPS = TDP_MAX_W - TDP_MIN_W;
const TDP_MID_W = 6;   // sits exactly in the middle of the bar; 3..6 fills the left half, 6..max the right half

function tdpValueForWatts(w) {
    w = Math.max(TDP_MIN_W, Math.min(TDP_MAX_W, w));
    if (w <= TDP_MID_W)
        return 0.5 * (w - TDP_MIN_W) / (TDP_MID_W - TDP_MIN_W);
    return 0.5 + 0.5 * (w - TDP_MID_W) / (TDP_MAX_W - TDP_MID_W);
}

function tdpWattsForValue(v) {
    v = Math.max(0, Math.min(1, v));
    if (v <= 0.5)
        return TDP_MIN_W + Math.round(v / 0.5 * (TDP_MID_W - TDP_MIN_W));
    return TDP_MID_W + Math.round((v - 0.5) / 0.5 * (TDP_MAX_W - TDP_MID_W));
}

// Slider with one exact stop per watt: the handle snaps to each step, ticks mark every watt,
// and the applied value always equals what the handle shows.
class TdpSlider extends PopupMenu.PopupSliderMenuItem {
    constructor() {
        let currentUw = readSysfsInt(TDP_LIMIT_PATH);
        let savedW = readSysfsInt("/var/lib/gpd-tdp/watts");
        let currentW = savedW ? savedW : (currentUw ? Math.round(currentUw / 1000000) : TDP_MAX_W);
        currentW = Math.max(TDP_MIN_W, Math.min(TDP_MAX_W, currentW));

        super(tdpValueForWatts(currentW));

        this._currentWatts = currentW;
        this._applyTimeoutId = 0;

        this.icon = new St.Icon({ icon_name: "power-profile-balanced-symbolic", icon_type: St.IconType.SYMBOLIC, icon_size: 16 });
        this._wLabel = new St.Label({
            text: currentW + "W",
            y_align: Clutter.ActorAlign.CENTER,
            style: "min-width: 2.6em; padding-left: 8px; padding-right: 6px; text-align: right;"
        });
        this.removeActor(this._slider);
        this.addActor(this.icon, { span: 0 });
        this.addActor(this._wLabel, { span: 0 });
        this.addActor(this._slider, { span: -1, expand: true });

        this.label = _("TDP") + ": " + currentW + "W";
        this.tooltipText = this.label;
        this.tooltip = new Tooltips.Tooltip(this.actor, this.tooltipText);

        this.connect("value-changed", Lang.bind(this, this._onValueChanged));
        this.connect("drag-end", Lang.bind(this, this._applyNow));
    }

    _wattsForValue(value) {
        return tdpWattsForValue(value);
    }

    _snapAndEmit(watts, endDrag) {
        watts = Math.max(TDP_MIN_W, Math.min(TDP_MAX_W, watts));
        this._value = tdpValueForWatts(watts);
        this._slider.queue_repaint();
        this.emit("value-changed", this._value);
        if (endDrag)
            this.emit("drag-end");
    }

    // pointer drag: snap to the nearest watt
    _moveHandle(absX, absY) {
        const [sliderX] = this._slider.get_transformed_position();
        const relX = absX - sliderX;
        const width = this._slider.width;
        const r = this._slider.get_theme_node().get_length("-slider-handle-radius");
        let v = (relX - r) / (width - 2 * r);
        v = Math.max(0, Math.min(1, v));
        if (this.actor.get_direction() === St.TextDirection.RTL)
            v = 1 - v;
        this._snapAndEmit(tdpWattsForValue(v));
    }

    // mouse wheel: +-1 W per notch
    _onScrollEvent(actor, event) {
        let direction = event.get_scroll_direction();
        if (direction === Clutter.ScrollDirection.SMOOTH)
            return;
        let w = this._currentWatts;
        if (direction === Clutter.ScrollDirection.UP)
            w += 1;
        else if (direction === Clutter.ScrollDirection.DOWN)
            w -= 1;
        this._snapAndEmit(w);
    }

    // arrow keys: +-1 W
    _onKeyPressEvent(actor, event) {
        const key = event.get_key_symbol();
        if (key === Clutter.KEY_Right || key === Clutter.KEY_Left) {
            let d = key === Clutter.KEY_Right ? 1 : -1;
            if (this.actor.get_direction() === St.TextDirection.RTL)
                d = -d;
            this._snapAndEmit(this._currentWatts + d, true);
            return true;
        }
        return false;
    }

    _onValueChanged(slider, value) {
        let watts = tdpWattsForValue(value);
        this._currentWatts = watts;
        this._wLabel.set_text(watts + "W");
        this.tooltipText = _("TDP") + ": " + watts + "W";
        this.tooltip.set_text(this.tooltipText);
        if (this._dragging)
            this.tooltip.show();

        if (this._applyTimeoutId)
            Mainloop.source_remove(this._applyTimeoutId);
        this._applyTimeoutId = Mainloop.timeout_add(400, Lang.bind(this, function () {
            this._applyTimeoutId = 0;
            this._applyNow();
            return false;
        }));
    }

    _applyNow() {
        if (this._applyTimeoutId) {
            Mainloop.source_remove(this._applyTimeoutId);
            this._applyTimeoutId = 0;
        }
        let watts = this._currentWatts;
        try {
            GLib.spawn_command_line_async("sudo -n " + TDP_HELPER + " " + watts);
        } catch (e) {
            global.logError("TdpSlider: failed to spawn helper: " + e.message);
        }
    }

    // same drawing as PopupSliderMenuItem plus a tick at every watt
    _sliderRepaint(area) {
        const rtl = this.actor.get_direction() === St.TextDirection.RTL;
        const cr = area.get_context();
        const themeNode = area.get_theme_node();
        const [width, height] = area.get_surface_size();

        const handleRadius = themeNode.get_length("-slider-handle-radius");
        const sliderWidth = width - 2 * handleRadius;
        const sliderHeight = themeNode.get_length("-slider-height");
        const sliderBorderWidth = themeNode.get_length("-slider-border-width");
        const sliderBorderRadius = Math.min(width, sliderHeight) / 2;

        const sliderBorderColor = themeNode.get_color("-slider-border-color");
        const sliderColor = themeNode.get_color("-slider-background-color");
        const sliderActiveBorderColor = themeNode.get_color("-slider-active-border-color");
        const sliderActiveColor = themeNode.get_color("-slider-active-background-color");
        const TAU = Math.PI * 2;

        const handleX = rtl ?
            width - handleRadius - sliderWidth * this._value :
            handleRadius + sliderWidth * this._value;
        const handleY = height / 2;

        let leftBorder = sliderActiveBorderColor, leftColor = sliderActiveColor;
        let rightBorder = sliderBorderColor, rightColor = sliderColor;
        if (rtl) {
            leftColor = sliderColor; leftBorder = sliderBorderColor;
            rightColor = sliderActiveColor; rightBorder = sliderActiveBorderColor;
        }

        cr.arc(sliderBorderRadius + sliderBorderWidth, handleY, sliderBorderRadius, TAU * 1 / 4, TAU * 3 / 4);
        cr.lineTo(handleX, (height - sliderHeight) / 2);
        cr.lineTo(handleX, (height + sliderHeight) / 2);
        cr.lineTo(sliderBorderRadius + sliderBorderWidth, (height + sliderHeight) / 2);
        Clutter.cairo_set_source_color(cr, leftColor);
        cr.fillPreserve();
        Clutter.cairo_set_source_color(cr, leftBorder);
        cr.setLineWidth(sliderBorderWidth);
        cr.stroke();

        cr.arc(width - sliderBorderRadius - sliderBorderWidth, handleY, sliderBorderRadius, TAU * 3 / 4, TAU * 1 / 4);
        cr.lineTo(handleX, (height + sliderHeight) / 2);
        cr.lineTo(handleX, (height - sliderHeight) / 2);
        cr.lineTo(width - sliderBorderRadius - sliderBorderWidth, (height - sliderHeight) / 2);
        Clutter.cairo_set_source_color(cr, rightColor);
        cr.fillPreserve();
        Clutter.cairo_set_source_color(cr, rightBorder);
        cr.setLineWidth(sliderBorderWidth);
        cr.stroke();

        // one tick per watt
        const fg = themeNode.get_foreground_color();
        const tick = new Clutter.Color({ red: fg.red, green: fg.green, blue: fg.blue, alpha: 120 });
        Clutter.cairo_set_source_color(cr, tick);
        for (let w = TDP_MIN_W; w <= TDP_MAX_W; w++) {
            let f = tdpValueForWatts(w);
            if (rtl)
                f = 1 - f;
            let x = handleRadius + sliderWidth * f;
            cr.rectangle(x - 0.75, handleY - sliderHeight / 2 - 3, 1.5, sliderHeight + 6);
        }
        cr.fill();

        Clutter.cairo_set_source_color(cr, fg);
        cr.arc(handleX, handleY, handleRadius, 0, TAU);
        cr.fill();

        cr.$dispose();
    }
}

class FanSwitch extends PopupMenu.PopupSwitchMenuItem {
    constructor(applet) {
        super(_("Fan"), FanSwitch.readState());
        this._syncing = false;
        this.connect("toggled", Lang.bind(this, this._onToggled));
        applet.menu.connect("open-state-changed", Lang.bind(this, this._sync));
    }

    static readState() {
        try {
            let [ok, contents] = Gio.File.new_for_path(FAN_MODE_PATH).load_contents(null);
            return !ok || ByteArray.toString(contents).trim() !== "off";
        } catch (e) {
            return true;
        }
    }

    _sync(menu, open) {
        if (!open)
            return;
        this._syncing = true;
        this.setToggleState(FanSwitch.readState());
        this._syncing = false;
    }

    _onToggled(item, state) {
        if (this._syncing)
            return;
        try {
            GLib.spawn_command_line_async("sudo -n " + FAN_HELPER + " " + (state ? "on" : "off"));
        } catch (e) {
            global.logError("FanSwitch: failed to spawn helper: " + e.message);
        }
    }
}

class CinnamonPowerApplet extends Applet.TextIconApplet {
    constructor(metadata, orientation, panel_height, instanceId) {
        super(orientation, panel_height, instanceId);

        this.setAllowedLayout(Applet.AllowedLayout.BOTH);

        this.metadata = metadata;

        this.settings = new Settings.AppletSettings(this, metadata.uuid, instanceId);

        Main.systrayManager.registerTrayIconReplacement("power", metadata.uuid);
        Main.systrayManager.registerTrayIconReplacement("battery", metadata.uuid);

        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);

        this.aliases = global.settings.get_strv("device-aliases");

        this._deviceItems = [];
        this._devices = [];
        this._primaryDeviceId = null;
        this.panel_icon_name = ''; // remember the panel icon name (so we only set it when it actually changes)

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this.brightness = new BrightnessSlider(this, _("Brightness"), "display-brightness", BrightnessBusName, 0);
        this.keyboard = new BrightnessSlider(this, _("Keyboard backlight"), "keyboard-brightness", KeyboardBusName, 0);
        this.menu.addMenuItem(this.brightness);
        this.menu.addMenuItem(this.keyboard);

        if (Gio.File.new_for_path(TDP_LIMIT_PATH).query_exists(null)) {
            this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            this.tdp = new TdpSlider();
            this.menu.addMenuItem(this.tdp);
        }

        if (Gio.File.new_for_path(FAN_HELPER).query_exists(null)) {
            this.fan = new FanSwitch(this);
            this.menu.addMenuItem(this.fan);
        }

        try {
            // Hadess interface
            let PowerProfilesInterface = `<node>
              <interface name="net.hadess.PowerProfiles">
                <property name="ActiveProfile" type="s" access="readwrite" />
                <property name="PerformanceDegraded" type="s" access="read" />
                <property name="Profiles" type="aa{sv}" access="read" />
                <property name="ActiveProfileHolds" type="aa{sv}" access="read" />
              </interface>
            </node>`;
            let PowerProfilesProxy = Gio.DBusProxy.makeProxyWrapper(PowerProfilesInterface);
            this._profilesProxy = new PowerProfilesProxy(Gio.DBus.system, "net.hadess.PowerProfiles", "/net/hadess/PowerProfiles");
            // Upower if hadess doesn't work..
            if (!this._profilesProxy.Profiles) {
                // UPower interface
                let PowerProfilesInterface = `<node>
                  <interface name="org.freedesktop.UPower.PowerProfiles">
                    <property name="ActiveProfile" type="s" access="readwrite" />
                    <property name="PerformanceDegraded" type="s" access="read" />
                    <property name="Profiles" type="aa{sv}" access="read" />
                    <property name="ActiveProfileHolds" type="aa{sv}" access="read" />
                  </interface>
                </node>`;
                let PowerProfilesProxy = Gio.DBusProxy.makeProxyWrapper(PowerProfilesInterface);
                this._profilesProxy = new PowerProfilesProxy(Gio.DBus.system, "org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles");
            }
        } catch {
           this._profilesProxy = null;
        }
        
        if (this._profilesProxy && this._profilesProxy.Profiles) {
            this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            this.contentSection = new PopupMenu.PopupMenuSection();

            this.ActiveProfile = this._profilesProxy.ActiveProfile;
            this.Profiles = this._profilesProxy.Profiles;

            this._proxyId = this._profilesProxy.connect("g-properties-changed", (proxy, changed, invalidated) => {
                for (let [changedProperty, changedValue] of Object.entries(changed.deepUnpack())) {
                    if (["ActiveProfile", "Profiles"].includes(changedProperty))
                        this[changedProperty] = changedValue.deepUnpack();
                    this._updateProfile();
                }
            });

            this._updateProfile();
        }

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this.menu.addSettingsAction(_("Power Settings"), 'power');

        this.actor.connect("scroll-event", Lang.bind(this, this._onScrollEvent));

        this._proxy = null;

        global.settings.connect('changed::' + PANEL_EDIT_MODE_KEY, Lang.bind(this, this._onPanelEditModeChanged));

        this.csd_power_watch_id = Gio.bus_watch_name(Gio.BusType.SESSION, "org.cinnamon.SettingsDaemon.Power", 0, (c, name) => {
            Interfaces.getDBusProxyAsync("org.cinnamon.SettingsDaemon.Power", Lang.bind(this, function (proxy, error) {
                Gio.bus_unwatch_name(this.csd_power_watch_id);
                this.csd_power_watch_id = 0;

                if (error) {
                    global.logError("Could not connect to csd-power", error.message);
                    return;
                }

                this._proxy = proxy;

                this._proxy.connect("g-properties-changed", Lang.bind(this, this._devicesChanged));
                global.settings.connect('changed::device-aliases', Lang.bind(this, this._on_device_aliases_changed));
                this.settings.bind("labelinfo", "labelinfo", this._devicesChanged);
                this.settings.bind("showmulti", "showmulti", this._devicesChanged);

                this._devicesChanged();
            }));
        }, null);

        this.set_show_label_in_vertical_panels(false);
    }

    _onPanelEditModeChanged() {
        if (global.settings.get_boolean(PANEL_EDIT_MODE_KEY)) {
            if (!this.actor.visible) {
                this.set_applet_icon_symbolic_name("xsi-battery-missing");
                this.set_applet_enabled(true);
            }
        }
        else {
            this._devicesChanged();
        }
    }

    _on_device_aliases_changed() {
        this.aliases = global.settings.get_strv("device-aliases");
        this._devicesChanged();
    }

    _onButtonPressEvent(actor, event) {
        //toggle keyboard brightness on middle click
        if (event.get_button() === 2) {
            this.keyboard._proxy.ToggleRemote(function () { });
        }
        return Applet.Applet.prototype._onButtonPressEvent.call(this, actor, event);
    }

    on_applet_clicked(event) {
        this.menu.toggle();
    }

    _onScrollEvent(actor, event) {
        //adjust screen brightness on scroll
        let direction = event.get_scroll_direction();
        if (direction == Clutter.ScrollDirection.UP) {
            this.brightness._proxy.StepUpRemote(function () { });
        } else if (direction == Clutter.ScrollDirection.DOWN) {
            this.brightness._proxy.StepDownRemote(function () { });
        }
        this.brightness._getBrightnessForcedUpdate();
    }

    _getDeviceStatus(device) {
        let status = "";
        let [device_id, vendor, model, device_kind, icon, percentage, state, battery_level, seconds] = device;

        let time = Math.round(seconds / 60);
        let minutes = time % 60;
        let hours = Math.floor(time / 60);

        if (state == UPDeviceState.UNKNOWN) {
            status = "";
        }
        else if (state == UPDeviceState.CHARGING) {
            if (time == 0) {
                status = _("Charging");
            }
            else if (time >= 60) {
                if (minutes == 0) {
                    status = ngettext("Charging - %d hour until fully charged", "Charging - %d hours until fully charged", hours).format(hours);
                }
                else {
                    /* Translators: this is a time string, as in "%d hours %d minutes remaining" */
                    let template = _("Charging - %d %s %d %s until fully charged");
                    status = template.format(hours, ngettext("hour", "hours", hours), minutes, ngettext("minute", "minutes", minutes));
                }
            }
            else {
                status = ngettext("Charging - %d minute until fully charged", "Charging - %d minutes until fully charged", minutes).format(minutes);
            }
        }
        else if (state == UPDeviceState.FULLY_CHARGED) {
            status = _("Fully charged");
        }
        else if (state == UPDeviceState.DISCHARGING) {
            if (time == 0) {
                status = _("Using battery power");
            }
            else if (time >= 60) {
                if (minutes == 0) {
                    status = ngettext("Using battery power - %d hour remaining", "Using battery power - %d hours remaining", hours).format(hours);
                }
                else {
                    /* Translators: this is a time string, as in "%d hours %d minutes remaining" */
                    let template = _("Using battery power - %d %s %d %s remaining");
                    status = template.format(hours, ngettext("hour", "hours", hours), minutes, ngettext("minute", "minutes", minutes));
                }
            }
            else {
                status = ngettext("Using battery power - %d minute remaining", "Using battery power - %d minutes remaining", minutes).format(minutes);
            }
        }
        else if (state == UPDeviceState.EMPTY) {
            status = _("Fully discharged");
        }
        else {
            status = _("Not charging");
        }

        return status;
    }

    on_panel_height_changed() {
        if (this._proxy)
            this._devicesChanged();
    }

    _batteryLevelColors(percentage) {
        // Paleta OpenMono: acento azul normal, ambar medio, rojo bajo
        if (percentage <= 20)
            return { fill: '#e06c75', outline: '#eeeeee' };
        if (percentage <= 50)
            return { fill: '#e5c07b', outline: '#eeeeee' };
        return { fill: '#6b8fff', outline: '#eeeeee' };
    }

    _writeBatteryIcon(percentage, charging) {
        let { fill, outline } = this._batteryLevelColors(percentage);
        let label = String(percentage);
        let fontSize = label.length >= 3 ? 10 : 12;
        let w = Math.max(1, Math.round(21 * Math.min(100, percentage) / 100));
        let bolt = charging ?
            `<path d="M26.4 1.5 L22.2 8.2 L25 8.2 L23.6 13 L29 6.4 L26.1 6.4 Z" fill="#eeeeee"/>` : '';

        // Estilo OpenMono: esquinas cuadradas, linea de 1.5px, barra de nivel
        let svg =
`<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 30 30">
  <rect x="1.75" y="8.75" width="22.5" height="14.5" fill="#0c0c0c" stroke="${outline}" stroke-width="1.5"/>
  <rect x="3" y="10" width="${w}" height="12" fill="${fill}" fill-opacity="0.55"/>
  <rect x="25" y="12.5" width="3" height="7" fill="${outline}"/>
  <text x="13" y="19.6" font-family="OpenMono, monospace" font-weight="700" font-size="${fontSize}"
        fill="#eeeeee" text-anchor="middle">${label}</text>
  ${bolt}
</svg>`;

        let dir = GLib.get_user_cache_dir() + '/cinnamon-power-applet';
        GLib.mkdir_with_parents(dir, 0o755);
        // The path itself must change with the state: St's icon/texture cache
        // keys off the file path, not its contents, so re-writing the same
        // path in place can leave the panel showing a stale cached icon.
        let stateKey = percentage + (charging ? 'c' : 'd');
        let path = dir + '/battery-' + this.instance_id + '-' + stateKey + '.svg';
        let file = Gio.file_new_for_path(path);
        file.replace_contents(svg, null, false, Gio.FileCreateFlags.REPLACE_DESTINATION, null);

        if (this._lastIconPath && this._lastIconPath != path) {
            try {
                Gio.file_new_for_path(this._lastIconPath).delete(null);
            } catch (e) {
                // best-effort cleanup
            }
        }
        this._lastIconPath = path;

        return path;
    }

    showDeviceInPanel(device) {
        let [device_id, vendor, model, device_kind, icon, percentage, state, battery_level, seconds] = device;
        let status = this._getDeviceStatus(device);
        this.set_applet_tooltip(status);
        let labelText = "";
        if (this.labelinfo == "nothing") {
            ;
        }
        else if (this.labelinfo == "time" && seconds != 0) {
            let time = Math.round(seconds / 60);
            let minutes = time % 60;
            let hours = Math.floor(time / 60);
            labelText = C_("time of battery remaining", "%d:%02d").format(hours, minutes);
        }
        else if (this.labelinfo == "percentage" || (this.labelinfo == "percentage_time" && seconds == 0)) {
            labelText = C_("percent of battery remaining", "%d%%").format(Math.round(percentage));
        }
        else if (this.labelinfo == "percentage_time") {
            let time = Math.round(seconds / 60);
            let minutes = Math.floor(time % 60);
            let hours = Math.floor(time / 60);
            labelText = C_("percent of battery remaining", "%d%%").format(Math.round(percentage)) + " (" +
                C_("time of battery remaining", "%d:%02d").format(hours, minutes) + ")";
        }
        this.set_applet_label(labelText);

        let pct = Math.round(percentage);
        let charging = (state == UPDeviceState.CHARGING);
        let cacheKey = pct + ':' + (charging ? 'c' : 'd');

        if (this.panel_icon_name != cacheKey) {
            this.panel_icon_name = cacheKey;
            let iconPath = this._writeBatteryIcon(pct, charging);
            this.set_applet_icon_path(iconPath);
        }

        this._applet_icon.set_style_class_name('system-status-icon');
    }

    _updateProfile() {
        this.contentSection.removeAll();

        for (let profileNum = 0; profileNum < this.Profiles.length; profileNum++) {
            let profileName = this.Profiles[profileNum].Profile.unpack();
            let item;
            if (profileName == this.ActiveProfile) {
                this.profileIndex = profileNum;
                item = new PopupMenu.PopupMenuItem(POWER_PROFILES[profileName], { style_class: 'popup-device-menu-item', reactive: false });
                item.setShowDot(true);
            } else {
                item = new PopupMenu.PopupMenuItem(POWER_PROFILES[profileName]);
                item.connect("activate", Lang.bind(this, function () {
                    this._changeProfile(profileName);
                    this.menu.toggle();
                }));
            }
            this.contentSection.addMenuItem(item);
        }

        this.menu.addMenuItem(this.contentSection);
    }

    _changeProfile(newProfile) {
        this._profilesProxy.ActiveProfile = newProfile;
        this.ActiveProfile = this._profilesProxy.ActiveProfile;
    }

    _devicesChanged() {

        this._devices = [];
        this._primaryDevice = null;
        this._primaryDeviceId = null;

        if (!this._proxy)
            return;

        // Identify the primary battery device
        this._proxy.GetPrimaryDeviceRemote(Lang.bind(this, function (device, error) {
            if (error) {
                this._primaryDeviceId = null;
            }
            else {
                if (device.length == 1) {
                    // Primary Device can be an array of primary devices rather than a single device, in that case, take the first one.
                    device = device[0];
                }
                let [device_id, vendor, model, device_kind, icon, percentage, state, battery_level, seconds] = device
                this._primaryDeviceId = device_id;
            }

            // Scan battery devices
            this._proxy.GetDevicesRemote(Lang.bind(this, function (result, error) {
                this._deviceItems.forEach(function (i) { i.destroy(); });
                this._deviceItems = [];
                let devices_stats = [];
                let pct_support_count = 0;
                let _devices = []; let _deviceItems = [];

                if (!error) {
                    let devices = result[0];
                    let position = 0;
                    for (let i = 0; i < devices.length; i++) {
                        let [device_id, vendor, model, device_kind, icon, percentage, state, battery_level, seconds] = devices[i];

                        // Ignore LINE_POWER devices
                        if (device_kind == UPDeviceKind.LINE_POWER)
                            continue;

                        // Ignore devices which state is unknown
                        if (state == UPDeviceState.UNKNOWN)
                            continue;

                        if (reportsPreciseLevels(battery_level)) {
                            // Devices that give accurate % charge will return this for battery level.
                            pct_support_count++;
                        }

                        let stats = "%s (%d%%)".format(deviceKindToString(device_kind), percentage);
                        devices_stats.push(stats);
                        _devices.push(devices[i]);

                        if (this._primaryDeviceId == null || this._primaryDeviceId == device_id) {
                            // Info for the primary battery (either the primary device, or any battery device if there is no primary device)
                            if (device_kind == UPDeviceKind.BATTERY && this._primaryDevice == null) {
                                this._primaryDevice = devices[i];
                            }
                        }

                        let status = this._getDeviceStatus(devices[i]);
                        let item = new DeviceItem(devices[i], status, this.aliases);
                        this.menu.addMenuItem(item, position);
                        _deviceItems.push(item);
                        position++;
                    }
                }
                else {
                    global.logError(error);
                }


                this._devices = _devices;
                this._deviceItems = _deviceItems;

                // The menu is built. Below, we update the information present in the panel (icon, tooltip and label)
                this.set_applet_enabled(true);
                let panel_device = null;

                // Things should only ever be in the panel if they provide accurate reporting (percentages), otherwise
                // they're probably not likely to drain quickly enough to merit showing except on demand, in the popup menu.

                // One or more devices, one is a real battery, and multi-device is disabled
                if (this._primaryDevice != null && (!this.showmulti || (this._devices.length === 1) && pct_support_count === 1)) {
                    this.showDeviceInPanel(this._primaryDevice);
                }
                else {
                    // One device, not marked primary, but has accurate reporting (not sure this will ever happen).
                    if (this._devices.length === 1 && pct_support_count === 1) {
                        this.showDeviceInPanel(this._devices[0]);
                    }
                    else if (this._devices.length > 0) {
                        // Show a summary
                        let labelText = "";
                        if (this.labelinfo !== "nothing") {
                            let num = 0;

                            for (let i = 0; i < this._devices.length; i++) {
                                let [, , , , , percentage, , battery_level, seconds] = this._devices[i];

                                // Skip devices without accurate reporting
                                if (!reportsPreciseLevels(battery_level)) {
                                    continue;
                                }

                                // Only number them if we'll have multiple items
                                if (pct_support_count > 1) {
                                    labelText += (num++) + ': ';
                                }

                                if (this.labelinfo == "time" && seconds !== 0) {
                                    let time = Math.round(seconds / 60);
                                    let minutes = time % 60;
                                    let hours = Math.floor(time / 60);
                                    labelText += C_("time of battery remaining", "%d:%02d").format(hours, minutes);
                                }
                                else if (this.labelinfo == "percentage" || (this.labelinfo == "percentage_time" && seconds === 0)) {
                                    labelText += C_("percent of battery remaining", "%d%%").format(Math.round(percentage));
                                }
                                else if (this.labelinfo == "percentage_time") {
                                    let time = Math.round(seconds / 60);
                                    let minutes = Math.floor(time % 60);
                                    let hours = Math.floor(time / 60);
                                    labelText += C_("percent of battery remaining", "%d%%").format(Math.round(percentage)) + " (" +
                                        C_("time of battery remaining", "%d:%02d").format(hours, minutes) + ")";
                                }

                                // Only add a gap if we have remaining valid devices to show.
                                if (num < pct_support_count) {
                                    labelText += '  ';
                                }
                            }
                        }

                        this.set_applet_tooltip(devices_stats.join(", "));
                        this.set_applet_label(labelText);
                        let icon = this._proxy.Icon;
                        if (icon) {
                            if (icon != this.panel_icon_name) {
                                this.panel_icon_name = icon;
                                this.set_applet_icon_symbolic_name('xsi-battery-level-100');
                                let gicon = Gio.icon_new_for_string(icon);
                                this._applet_icon.gicon = gicon;
                            }
                        }
                        else {
                            if (this.panel_icon_name != 'xsi-battery-level-100') {
                                this.panel_icon_name = 'xsi-battery-level-100';
                                this.set_applet_icon_symbolic_name('xsi-battery-level-100');
                            }
                        }
                    }
                    else {
                        // If there are no battery devices, show brightness info or disable the applet
                        this.set_applet_label("");
                        if (this.brightness.actor.visible) {
                            // Show the brightness info
                            this.set_applet_tooltip(_("Brightness"));
                            this.panel_icon_name = 'xsi-display-brightness';
                            this.set_applet_icon_symbolic_name('xsi-display-brightness');
                        }
                        else if (this.keyboard.actor.visible) {
                            // Show the brightness info
                            this.set_applet_tooltip(_("Keyboard backlight"));
                            this.panel_icon_name = 'xsi-keyboard-brightness';
                            this.set_applet_icon_symbolic_name('xsi-keyboard-brightness');
                        }
                        else {
                            // Disable the applet
                            this.set_applet_enabled(false);
                        }
                    }
                }
            }));
        }));
    }

    on_applet_removed_from_panel() {
        Main.systrayManager.unregisterTrayIconReplacement(this.metadata.uuid);

        if (!this._profilesProxy)
            return;

        if (this._proxyId)
            this._profilesProxy.disconnect(this._proxyId);
    }
}

function main(metadata, orientation, panel_height, instanceId) {
    return new CinnamonPowerApplet(metadata, orientation, panel_height, instanceId);
}
