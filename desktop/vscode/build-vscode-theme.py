#!/usr/bin/env python3
"""Build openmono-theme.vsix (dark + light), install it and point VS Code at it."""
import json, os, shutil, subprocess, sys, tempfile, zipfile

PALETTES = {
    "dark": dict(bg="#0c0c0c", panel="#161616", hover="#1a1a1a", line="#4b4b4b", soft="#2e2e2e", dim="#8f8f8f",
                 muted="#aeaeae", fg="#eeeeee", strong="#fafafa", accent="#6b8fff", red="#e06c75", green="#7fd88f",
                 yellow="#e5c07b", blue="#7699fe", purple="#9d7cd8", cyan="#56b6c2", orange="#f5a742", pink="#f64aab"),
    "light": dict(bg="#fbfbfb", panel="#eeeeee", hover="#f5f5f5", line="#d2d2d2", soft="#e0e0e0", dim="#6b6b6b",
                  muted="#5c5c5c", fg="#161616", strong="#0c0c0c", accent="#3b5cf6", red="#d1383d", green="#2f8a4b",
                  yellow="#a86b00", blue="#1f6feb", purple="#7a4fc4", cyan="#1f8a96", orange="#c45a00", pink="#c83d8b"),
}

def theme(mode, p):
    a = p["accent"]
    c = {"focusBorder": a, "foreground": p["fg"], "descriptionForeground": p["dim"], "errorForeground": p["red"],
         "selection.background": a + "55", "widget.shadow": "#00000000", "contrastBorder": None,
         "editor.background": p["bg"], "editor.foreground": p["fg"], "editorCursor.foreground": a,
         "editor.selectionBackground": a + "44", "editor.lineHighlightBackground": p["hover"],
         "editorLineNumber.foreground": p["line"], "editorLineNumber.activeForeground": p["fg"],
         "editorIndentGuide.background1": p["soft"], "editorIndentGuide.activeBackground1": p["line"],
         "editorWhitespace.foreground": p["line"], "editorWidget.background": p["panel"], "editorWidget.border": p["line"],
         "editorSuggestWidget.selectedBackground": a + "33", "editorGroup.border": p["line"],
         "editorGroupHeader.tabsBackground": p["panel"], "editorGroupHeader.tabsBorder": p["line"],
         "tab.activeBackground": p["bg"], "tab.inactiveBackground": p["panel"], "tab.activeForeground": p["strong"],
         "tab.inactiveForeground": p["dim"], "tab.border": p["line"], "tab.activeBorderTop": a,
         "activityBar.background": p["bg"], "activityBar.border": p["line"], "activityBar.foreground": p["fg"],
         "activityBar.inactiveForeground": p["dim"], "activityBar.activeBorder": a,
         "activityBarBadge.background": a, "activityBarBadge.foreground": p["bg"], "badge.background": a, "badge.foreground": p["bg"],
         "sideBar.background": p["bg"], "sideBar.border": p["line"], "sideBarTitle.foreground": p["dim"],
         "sideBarSectionHeader.background": p["panel"], "sideBarSectionHeader.border": p["line"],
         "list.activeSelectionBackground": a + "33", "list.activeSelectionForeground": p["strong"],
         "list.inactiveSelectionBackground": p["soft"], "list.hoverBackground": p["hover"], "list.highlightForeground": a,
         "titleBar.activeBackground": p["bg"], "titleBar.activeForeground": p["fg"], "titleBar.inactiveBackground": p["bg"],
         "titleBar.border": p["line"], "statusBar.background": p["panel"], "statusBar.foreground": p["muted"],
         "statusBar.border": p["line"], "statusBar.noFolderBackground": p["panel"], "statusBar.debuggingBackground": p["orange"],
         "statusBarItem.remoteBackground": a, "statusBarItem.remoteForeground": p["bg"],
         "panel.background": p["bg"], "panel.border": p["line"], "panelTitle.activeBorder": a,
         "panelTitle.activeForeground": p["strong"], "panelTitle.inactiveForeground": p["dim"],
         "input.background": p["panel"], "input.border": p["line"], "input.foreground": p["fg"],
         "dropdown.background": p["panel"], "dropdown.border": p["line"],
         "button.background": a, "button.foreground": p["bg"], "button.hoverBackground": a + "cc",
         "quickInput.background": p["panel"], "quickInputList.focusBackground": a + "33", "menu.background": p["panel"],
         "menu.border": p["line"], "menu.selectionBackground": a + "33", "notifications.background": p["panel"],
         "notifications.border": p["line"], "scrollbarSlider.background": p["line"] + "88", "progressBar.background": a,
         "textLink.foreground": a, "textLink.activeForeground": a, "gitDecoration.modifiedResourceForeground": p["yellow"],
         "gitDecoration.untrackedResourceForeground": p["green"], "gitDecoration.deletedResourceForeground": p["red"],
         "diffEditor.insertedTextBackground": p["green"] + "33", "diffEditor.removedTextBackground": p["red"] + "33",
         "terminal.background": p["bg"], "terminal.foreground": p["fg"], "terminalCursor.foreground": a}
    for name, key in (("Black", "soft"), ("Red", "red"), ("Green", "green"), ("Yellow", "yellow"), ("Blue", "blue"),
                      ("Magenta", "purple"), ("Cyan", "cyan"), ("White", "muted")):
        c["terminal.ansi" + name] = p[key]
        c["terminal.ansiBright" + name] = p["dim" if key == "soft" else "strong" if key == "muted" else key]
    def rule(scope, color, style=None):
        s = {"foreground": p[color]}
        if style: s["fontStyle"] = style
        return {"scope": scope, "settings": s}
    tokens = [
        rule(["comment", "punctuation.definition.comment"], "dim", "italic"),
        rule(["string", "markup.inline.raw"], "green"),
        rule(["constant.numeric", "constant.language", "constant.character", "support.constant"], "orange"),
        rule(["keyword", "storage", "storage.type", "storage.modifier", "keyword.control"], "accent"),
        rule(["keyword.operator", "punctuation", "meta.brace"], "muted"),
        rule(["entity.name.function", "support.function", "meta.function-call.generic"], "strong", "bold"),
        rule(["entity.name.type", "entity.name.class", "support.type", "support.class", "entity.other.inherited-class"], "cyan"),
        rule(["variable", "meta.definition.variable"], "fg"),
        rule(["variable.parameter", "variable.language"], "purple"),
        rule(["entity.name.tag", "support.type.property-name"], "blue"),
        rule(["entity.other.attribute-name"], "yellow"),
        rule(["markup.heading", "entity.name.section"], "accent", "bold"),
        rule(["markup.bold"], "strong", "bold"),
        rule(["markup.inserted"], "green"), rule(["markup.deleted"], "red"), rule(["invalid"], "red"),
    ]
    return {"name": f"OpenMono {mode.title()}", "type": mode, "semanticHighlighting": True,
            "colors": {k: v for k, v in c.items() if v}, "tokenColors": tokens}

def build(path):
    manifest = {"name": "openmono-theme", "displayName": "OpenMono", "publisher": "openmono", "version": "1.0.0",
                "engines": {"vscode": "^1.70.0"}, "categories": ["Themes"],
                "contributes": {"themes": [{"label": f"OpenMono {m.title()}", "uiTheme": "vs-dark" if m == "dark" else "vs",
                                            "path": f"./themes/{m}.json"} for m in PALETTES]}}
    vsix = ('<?xml version="1.0" encoding="utf-8"?><PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">'
            '<Metadata><Identity Language="en-US" Id="openmono-theme" Version="1.0.0" Publisher="openmono"/><DisplayName>OpenMono</DisplayName>'
            '<Description xml:space="preserve">OpenMono dark and light</Description></Metadata><Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>'
            '<Dependencies/><Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets></PackageManifest>')
    types = ('<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension=".json" ContentType="application/json"/><Default Extension=".vsixmanifest" ContentType="text/xml"/></Types>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("extension.vsixmanifest", vsix)
        z.writestr("[Content_Types].xml", types)
        z.writestr("extension/package.json", json.dumps(manifest, indent=2))
        for m, p in PALETTES.items():
            z.writestr(f"extension/themes/{m}.json", json.dumps(theme(m, p), indent=2))

def settings():
    f = os.path.expanduser("~/.config/Code/User/settings.json")
    os.makedirs(os.path.dirname(f), exist_ok=True)
    try:
        s = json.load(open(f)) if os.path.exists(f) else {}
    except ValueError:
        sys.exit("settings.json has comments: pick 'OpenMono Dark' with Ctrl+K Ctrl+T instead")
    if os.path.exists(f) and not os.path.exists(f + ".om-bak"):
        shutil.copy2(f, f + ".om-bak")
    s.pop("workbench.colorCustomizations", None)   # fixed dark colours would override the light variant
    s.update({"workbench.colorTheme": "OpenMono Dark", "window.autoDetectColorScheme": True,
              "workbench.preferredDarkColorTheme": "OpenMono Dark", "workbench.preferredLightColorTheme": "OpenMono Light",
              "editor.fontFamily": "'OpenMono Nerd', monospace", "terminal.integrated.fontFamily": "'OpenMono Nerd'"})
    json.dump(s, open(f, "w"), indent=4)

if __name__ == "__main__":
    out = os.path.join(tempfile.mkdtemp(), "openmono-theme.vsix")
    build(out)
    subprocess.run(["code", "--install-extension", out, "--force"], check=True)
    settings()
