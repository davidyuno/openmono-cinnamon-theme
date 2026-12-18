// OpenMono layout for Plasma 5.27 and 6: a thin top bar (menu, global menu, tray, clock) and a centred dock.
// Applied with: qdbus org.kde.plasmashell /PlasmaShell evaluateScript "$(cat layout.js)"
var old = panels();
for (var i = 0; i < old.length; i++) old[i].remove();

var top = new Panel();
top.location = "top";
top.height = 28;
try { top.hiding = "autohide"; } catch (e) {}
var menu = top.addWidget("org.kde.plasma.kickoff");
try { menu.currentConfigGroup = ["General"]; menu.writeConfig("icon", "om-system-menu"); } catch (e) {}
top.addWidget("org.kde.plasma.appmenu");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");
var clock = top.addWidget("org.kde.plasma.digitalclock");
try { clock.currentConfigGroup = ["Appearance"]; clock.writeConfig("dateFormat", "shortDate"); clock.writeConfig("showDate", "true"); } catch (e) {}

var dock = new Panel();
dock.location = "bottom";
dock.height = 56;
dock.alignment = "center";
try { dock.floating = true; } catch (e) {}
try { dock.lengthMode = "fit"; } catch (e) {}
try { dock.hiding = "autohide"; } catch (e) {}
var tasks = dock.addWidget("org.kde.plasma.icontasks");
try {
    tasks.currentConfigGroup = ["General"];
    tasks.writeConfig("launchers", ["applications:org.kde.dolphin.desktop", "applications:firefox.desktop",
        "applications:com.mitchellh.ghostty.desktop", "applications:org.kde.konsole.desktop", "applications:code.desktop"]);
    tasks.writeConfig("iconSpacing", "1");
} catch (e) {}
