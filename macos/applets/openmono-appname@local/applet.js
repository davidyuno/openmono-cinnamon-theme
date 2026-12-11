const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Main = imports.ui.main;
const Cinnamon = imports.gi.Cinnamon;

class AppName extends Applet.TextApplet {
    constructor(orientation, height, id) {
        super(orientation, height, id);
        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);
        this.win = null;
        this.focusId = global.display.connect('notify::focus-window', () => this.update());
        this._applet_label.style = 'font-weight: bold;';
        this.update();
    }

    update() {
        const w = global.display.get_focus_window();
        const Meta = imports.gi.Meta;
        if (w && Main.isInteresting(w)) {
            this.win = w;
        } else if (w && w.get_window_type() === Meta.WindowType.DESKTOP) {
            this.win = null;                       // clicked the desktop
        } else {
            // menus and the dock take the focus for a moment: keep showing the last app while it is still there
            const alive = global.get_window_actors().some(a => a.meta_window === this.win && !a.meta_window.minimized);
            if (!alive) this.win = null;
        }
        const app = this.win ? Cinnamon.WindowTracker.get_default().get_window_app(this.win) : null;
        let name = app ? app.get_name() : 'Files';
        if (name.length > 24) name = name.slice(0, 23) + '…';
        this.set_applet_label(name);
        this.app = app;
    }

    siblings() {
        const tracker = Cinnamon.WindowTracker.get_default();
        return global.get_window_actors().map(a => a.meta_window)
            .filter(w => w && Main.isInteresting(w) && tracker.get_window_app(w) === this.app);
    }

    fill() {
        this.menu.removeAll();
        const item = (label, fn) => {
            const it = new PopupMenu.PopupMenuItem(label);
            it.connect('activate', () => { try { fn(); } catch (e) { global.logError(e); } });
            this.menu.addMenuItem(it);
        };
        const sep = () => this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const win = this.win, app = this.app, now = () => global.get_current_time();
        if (!win || !app) {
            item('Open Files', () => imports.misc.util.spawnCommandLine('nemo'));
            return;
        }
        item('New Window', () => app.open_new_window(-1));
        item('Show All Windows', () => global.openmono && global.openmono.appExpose());
        sep();
        item('Minimize', () => win.minimize());
        item(win.get_maximized() ? 'Restore' : 'Maximize',
             () => win.get_maximized() ? win.unmaximize(3) : win.maximize(3));
        item('Hide Others', () => global.get_window_actors().map(a => a.meta_window)
            .filter(w => w && Main.isInteresting(w) && w !== win && !this.siblings().includes(w))
            .forEach(w => w.minimize()));
        sep();
        item('Close Window', () => win.delete(now()));
        item('Quit ' + app.get_name(), () => this.siblings().forEach(w => w.delete(now())));
    }

    on_applet_clicked() {
        if (!this.menu.isOpen) this.fill();
        this.menu.toggle();
    }

    on_applet_removed_from_panel() {
        global.display.disconnect(this.focusId);
    }
}

function main(metadata, orientation, height, id) {
    return new AppName(orientation, height, id);
}
