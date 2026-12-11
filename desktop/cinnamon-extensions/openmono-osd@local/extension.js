// OpenMono OSD: reemplaza la barra redondeada de Cinnamon por una cuadrada y muestra el porcentaje.
// Parchea OsdWindow.prototype en caliente; disable() lo deja como estaba.
const Clutter = imports.gi.Clutter;
const St = imports.gi.St;
const OSD = imports.ui.osdWindow;
const Main = imports.ui.main;

const BAR_W = 220;
let _origSetLevel = null;

function _ensure(win) {
    if (win._om) return;
    const track = new St.BoxLayout({ style_class: 'om-osd-track', x_expand: false });
    const fill = new St.Widget({ style_class: 'om-osd-fill', y_expand: true, y_align: Clutter.ActorAlign.FILL });
    fill.set_width(0);
    track.add_child(fill);
    win._vbox.add_child(track);
    win._level.hide();
    win._om = { track, fill };
}

function _contentWidth(track) {
    // ancho util de la pista en pixeles reales (descontando borde y relleno), con la escala de la interfaz
    try {
        const node = track.get_theme_node();
        const cb = node.get_content_box(track.get_allocation_box());
        const w = cb.x2 - cb.x1;
        if (w > 10) return w;
    } catch (e) { /* aun sin asignar */ }
    const sf = St.ThemeContext.get_for_stage(global.stage).scale_factor || 1;
    return BAR_W * sf;
}

function _setLevel(value) {
    _ensure(this);
    const om = this._om;
    if (value == null) {
        om.track.hide();
        return;
    }
    om.track.show();
    // el 100% llena toda la barra; por encima de 100% (volumen amplificado) se queda llena y en ambar
    const frac = Math.max(0, Math.min(1, value / 100));
    const target = Math.round(_contentWidth(om.track) * frac);
    if (this.visible) {
        om.fill.remove_all_transitions();
        om.fill.ease({ width: target, duration: 90, mode: Clutter.AnimationMode.EASE_OUT_QUAD });
    } else {
        om.fill.set_width(target);
    }
    om.fill.style_class = (value / 100 > 1.0001) ? 'om-osd-fill om-over' : 'om-osd-fill';
    this._label.visible = true;
    this._label.style_class = 'om-osd-pct';
    this._label.text = Math.round(value) + '%';
}

function init() {}

function enable() {
    if (_origSetLevel) return;
    _origSetLevel = OSD.OsdWindow.prototype.setLevel;
    OSD.OsdWindow.prototype.setLevel = _setLevel;
}

function disable() {
    if (!_origSetLevel) return;
    OSD.OsdWindow.prototype.setLevel = _origSetLevel;
    _origSetLevel = null;
    try {
        for (const w of Main.osdWindowManager._osdWindows) {
            if (w && w._om) { w._om.track.destroy(); w._level.show(); w._om = null; }
        }
    } catch (e) { /* ignorar */ }
}
