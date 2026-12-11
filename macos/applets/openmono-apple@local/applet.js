const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Util = imports.misc.util;
const Gio = imports.gi.Gio;

class SystemMenu extends Applet.IconApplet {
    constructor(metadata, orientation, height, id) {
        super(orientation, height, id);
        this.set_applet_icon_name('om-system-menu');
        this.set_applet_tooltip('System menu');
        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);
        const item = (label, fn) => {
            const it = new PopupMenu.PopupMenuItem(label);
            it.connect('activate', () => { try { fn(); } catch (e) { global.logError(e); } });
            this.menu.addMenuItem(it);
        };
        const run = cmd => Util.spawnCommandLine(cmd);
        const sep = () => this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        item('About This Computer', () => run('cinnamon-settings info'));
        sep();
        item('System Settings…', () => run('cinnamon-settings'));
        item('Software Manager…', () => run('mintinstall'));
        sep();
        item('Mission Control', () => global.openmono && global.openmono.mission());
        item('Launchpad', () => global.openmono && global.openmono.launchpad());
        sep();
        item('Force Quit…', () => run('xkill'));
        sep();
        item('Sleep', () => run('systemctl suspend'));
        item('Restart…', () => run('cinnamon-session-quit --reboot'));
        item('Shut Down…', () => run('cinnamon-session-quit --power-off'));
        sep();
        item('Lock Screen', () => run('cinnamon-screensaver-command --lock'));
        item('Log Out…', () => run('cinnamon-session-quit --logout'));
    }

    on_applet_clicked() {
        this.menu.toggle();
    }
}

function main(metadata, orientation, height, id) {
    return new SystemMenu(metadata, orientation, height, id);
}
