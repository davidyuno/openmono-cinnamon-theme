#!/usr/bin/env python3
"""Genera el tema de iconos OpenMono-Icons con glifos de la fuente OpenMono Nerd.

Hereda de Papirus-Dark: lo que no coincide con ninguna regla queda como Papirus.
  python3 ~/scripts/build-openmono-icons.py            -> reconstruye ~/.local/share/icons/OpenMono-Icons
  python3 ~/scripts/build-openmono-icons.py --sheet    -> ademas, hoja de contacto en /tmp
No toca los iconos de red/volumen/bateria hechos a mano (network-*, audio-volume-*, xsi-*).
"""
import os, re, sys, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openmono_glyphs as G

OUT = os.path.expanduser("~/.local/share/icons/OpenMono-Icons")
PAP = "/usr/share/icons/Papirus-Dark"
FG, ACC, SURF, LINE = "#eeeeee", "#6b8fff", "#161616", "#4b4b4b"
KEEP = re.compile(r"^(xsi-)?(network-(wireless|wired)|audio-volume-|battery)")

# (regex sobre el nombre base, codepoint Nerd/FontAwesome). El primero que coincide gana.
R = [
 # --- modulos de Configuracion de Cinnamon (cs-*): un glifo propio cada uno
 (r"^cs-universal-access|^cs-accessibility", 0xF29A), (r"^cs-user$|^cs-user-accounts|^cs-users|^cs-account", 0xF007),
 (r"^cs-actions", 0xF0E7), (r"^cs-applets|^cs-desklets|^cs-extensions|^cs-spices|^cs-plugins", 0xF12E),
 (r"^cs-backgrounds|^cs-wallpaper", 0xF03E), (r"^cs-themes|^cs-color|^cs-appearance", 0xF1FC),
 (r"^cs-sound|^cs-audio", 0xF028), (r"^cs-power|^cs-battery", 0xF011), (r"^cs-keyboard|^cs-input-sources", 0xF11C),
 (r"^cs-mouse|^cs-touchpad|^cs-gestures", 0xF245), (r"^cs-display|^cs-screen", 0xF108), (r"^cs-date-time|^cs-time", 0xF017),
 (r"^cs-region|^cs-language|^cs-network|^cs-online-accounts|^cs-locale", 0xF0AC), (r"^cs-privacy|^cs-security", 0xF132),
 (r"^cs-notifications", 0xF0F3), (r"^cs-startup-programs|^cs-startup", 0xF135), (r"^cs-fonts|^cs-font", 0xF031),
 (r"^cs-screensaver|^cs-lock", 0xF023), (r"^cs-bluetooth", 0xF293), (r"^cs-printers|^cs-print", 0xF02F),
 (r"^cs-panel|^cs-menu", 0xF0C9), (r"^cs-hotcorner|^cs-overview", 0xF065), (r"^cs-windows|^cs-window-tiling", 0xF2D0),
 (r"^cs-workspaces|^cs-expo", 0xF009), (r"^cs-tiling", 0xF00A), (r"^cs-effects|^cs-animations", 0xF0D0),
 (r"^cs-info|^cs-about|^cs-system-info", 0xF05A), (r"^cs-calendar", 0xF073), (r"^cs-default-applications|^cs-preferred", 0xF0CB),
 (r"^cs-removable-drives|^cs-media", 0xF287), (r"^cs-firewall", 0xF06D), (r"^cs-backup", 0xF1DA), (r"^cs-drivers|^cs-hardware", 0xF2DB),
 (r"^cs-sound-effects", 0xF001), (r"^cs-general|^cs-preferences", 0xF013),
 # --- sistema / sesion
 (r"^system-lock-screen|^changes-prevent|^channel-secure|^emblem-readonly|^lock$|^dialog-password|^object-locked", 0xF023),
 (r"^system-log-out|^application-exit|^gnome-logout", 0xF08B),
 (r"^system-shutdown|^system-hibernate|^gnome-shutdown|^process-stop$", 0xF011),
 (r"^system-reboot|^view-refresh|^reload|^emblem-synchronizing|^sync|^go-jump|^view-restore-refresh|^document-revert", 0xF021),
 (r"^system-suspend|^night-light|^weather-clear-night", 0xF186),
 (r"^system-switch-user|^switch-user|^preferences-system-sharing", 0xF0EC),
 (r"^changes-allow|^channel-insecure|^object-unlocked", 0xF13E),
 # --- ediccion
 (r"^edit-copy|^edit-duplicate|^document-duplicate|^window-duplicate", 0xF0C5),
 (r"^edit-cut", 0xF0C4), (r"^edit-paste", 0xF0EA),
 (r"^edit-undo|^document-revert", 0xF0E2), (r"^edit-redo|^media-playlist-repeat", 0xF01E),
 (r"^edit-find|^system-search|^search|^category-search|^find|^zoom-original", 0xF002),
 (r"^edit-select-all|^object-select", 0xF046),
 (r"^edit-delete|^user-trash|^trash|^edit-clear-all|^list-remove-all|^dialog-delete|^user-trash-full", 0xF1F8),
 (r"^edit-clear|^window-close|^dialog-cancel|^tab-close|^list-remove|^process-stop|^edit-clear-symbolic|^gtk-close|^stock_close", 0xF00D),
 (r"^document-edit|^edit$|^text-editor|^insert-text-|^mail-compose|^draw-|^edit-tag|^applications-engineering|^tool-pencil|^stock_edit", 0xF040),
 (r"^document-save|^media-floppy|^gtk-save|^stock_save", 0xF0C7),
 (r"^document-open-recent|^document-open-recent|^view-history|^history|^go-recent|^recent", 0xF1DA),
 (r"^document-open|^folder-open|^gtk-open", 0xF07C),
 (r"^document-print-preview|^view-reveal|^view-visible|^show|^dialog-ok-eye", 0xF06E),
 (r"^document-print|^printer|^print", 0xF02F),
 (r"^document-send|^mail-send|^send", 0xF1D8),
 (r"^document-export|^document-share|^emblem-shared|^send-to|^share|^emblem-default-share|^mail-forward", 0xF064),
 (r"^document-import|^browser-download|^folder-download|^software-update-available|^download|^go-bottom-download", 0xF019),
 (r"^document-new|^document-page-setup|^text-x-generic-template|^template", 0xF016),
 (r"^document-properties|^help-about|^help-info|^dialog-information|^info|^dialog-info|^help-contents-info", 0xF05A),
 (r"^list-add|^folder-new|^bookmark-new|^insert-object|^tab-new|^window-new|^add|^address-book-new|^appointment-new-add|^view-add|^stock_add|^gtk-add|^document-new-plus", 0xF067),
 # --- navegacion
 (r"^go-up|^pan-up|^arrow-up", 0xF062), (r"^go-down|^pan-down|^arrow-down|^go-bottom", 0xF063),
 (r"^go-next|^pan-end|^arrow-right|^go-right|^goto-next", 0xF061), (r"^go-previous|^pan-start|^arrow-left|^go-left|^goto-previous", 0xF060),
 (r"^go-home|^user-home|^emblem-home|^folder-home|^home", 0xF015),
 (r"^go-first|^media-skip-backward", 0xF048), (r"^go-last|^media-skip-forward", 0xF051),
 (r"^go-top|^pan-up-top", 0xF102),
 (r"^view-fullscreen|^zoom-fit-best|^window-maximize|^view-expand", 0xF065), (r"^view-restore|^window-restore|^zoom-original-fit|^view-collapse", 0xF066),
 (r"^window-minimize", 0xF068),
 (r"^zoom-in", 0xF00E), (r"^zoom-out", 0xF010),
 (r"^view-list|^format-list|^view-list-symbolic", 0xF00B), (r"^view-grid|^view-app-grid|^view-continuous|^view-dual", 0xF00A),
 (r"^view-sort-ascending|^view-sort", 0xF160), (r"^view-more|^overflow-menu|^view-more-horizontal", 0xF141),
 (r"^open-menu|^application-menu|^list-drag-handle|^sidebar|^view-sidebar|^start-here|^menu", 0xF0C9),
 (r"^view-filter|^image-filter|^filter|^edit-filter", 0xF0B0),
 # --- media
 (r"^media-playback-start|^media-play", 0xF04B), (r"^media-playback-pause", 0xF04C), (r"^media-playback-stop", 0xF04D),
 (r"^media-seek-forward", 0xF04E), (r"^media-seek-backward", 0xF04A), (r"^media-eject|^media-eject-", 0xF052),
 (r"^media-record|^user-available|^user-online", 0xF111), (r"^media-playlist-shuffle|^media-playlist-consecutive", 0xF074),
 (r"^media-playlist|^playlist", 0xF03A),
 (r"^audio-headphones|^audio-headset|^audio-card|^multimedia-volume|^headphones", 0xF025),
 (r"^audio-input-microphone-muted|^microphone-sensitivity-muted|^microphone-disabled", 0xF131),
 (r"^audio-input-microphone|^microphone", 0xF130),
 (r"^camera-web|^camera-photo|^camera|^emblem-photos|^applications-photography|^photo", 0xF030),
 (r"^camera-video|^video-camera|^media-video|^emblem-videos|^stock_video", 0xF03D),
 (r"^multimedia-player|^emblem-music|^folder-music|^applications-multimedia|^audio-x-generic|^media-audiocd|^music", 0xF001),
 # --- texto / formato
 (r"^format-text-bold", 0xF032), (r"^format-text-italic", 0xF033), (r"^format-text-underline", 0xF0CD), (r"^format-text-strikethrough", 0xF0CC),
 (r"^format-justify-left", 0xF036), (r"^format-justify-center", 0xF037), (r"^format-justify-right", 0xF038), (r"^format-justify-fill", 0xF039),
 (r"^format-indent-more", 0xF03C), (r"^format-indent-less", 0xF03B), (r"^format-text-larger", 0xF034), (r"^format-text-smaller|^format-text-remove", 0xF035),
 (r"^font-select|^font-x-generic|^preferences-desktop-font|^insert-text|^format-text", 0xF031),
 (r"^insert-image|^image-x-generic|^image-missing|^image-|^folder-pictures|^emblem-pictures|^stock_image|^preferences-desktop-wallpaper|^applications-images", 0xF03E),
 (r"^insert-link|^link|^emblem-symbolic-link|^insert-link-symbolic|^text-x-uri", 0xF0C1),
 (r"^insert-emoticon|^face-|^emoji|^user-status", 0xF118),
 # --- correo / contactos / calendario
 (r"^mail-mark-important|^emblem-important-flag|^mail-flag|^flag", 0xF024),
 (r"^mail-mark-read|^mail-read|^mail-opened|^mail-message-read", 0xF2B6),
 (r"^mail-mark-junk|^mail-mark-notjunk|^dialog-warning|^dialog-error-warning|^software-update-urgent|^network-error|^security-low|^emblem-warning|^dialog-warning-symbolic", 0xF071),
 (r"^mail-attachment|^emblem-attachment|^mail-attach|^paperclip", 0xF0C6),
 (r"^mail-reply-all", 0xF122), (r"^mail-reply|^mail-replied", 0xF112),
 (r"^mail|^internet-mail|^emblem-mail|^applications-email|^email|^envelope|^evolution|^thunderbird", 0xF0E0),
 (r"^contact-new|^user-new|^avatar-default-add|^list-add-user", 0xF234),
 (r"^user-(?!desktop|bookmarks|trash|home|available|online|away|idle|busy|offline|status)|^avatar|^system-users|^preferences-desktop-user|^stock_person|^contact|^address-book|^emblem-people|^person", 0xF007),
 (r"^appointment|^x-office-calendar|^office-calendar|^calendar|^view-calendar|^evolution-calendar|^date", 0xF073),
 (r"^alarm|^clock|^preferences-system-time|^task-due|^appointment-soon|^user-idle|^user-away|^timer|^time|^chronometer", 0xF017),
 (r"^bookmark|^emblem-bookmarked|^bookmarks|^ephy-bookmark", 0xF02E),
 (r"^starred|^emblem-favorite-star|^favorite|^emblem-default|^user-bookmarks", 0xF005), (r"^non-starred|^emblem-unfavorite", 0xF006),
 (r"^emblem-favorite|^heart", 0xF004),
 (r"^notification-disabled|^notification-empty|^preferences-system-notifications-disabled", 0xF1F6),
 (r"^notification|^preferences-system-notifications|^dialog-notification|^bell|^alarm-new|^appointment-soon-bell", 0xF0F3),
 # --- estado / dialogos
 (r"^dialog-ok|^emblem-ok|^emblem-default-ok|^object-select-ok|^task-complete|^tools-check|^gtk-ok|^selection-checked|^checkbox-checked|^emblem-checked|^process-completed|^dialog-apply|^stock_ok", 0xF00C),
 (r"^dialog-error|^error|^emblem-important$|^process-error|^dialog-stop", 0xF06A), (r"^dialog-question|^help-contents|^help|^emblem-question|^dialog-help", 0xF059),
 (r"^bluetooth", 0xF293),
 (r"^airplane-mode|^flight|^plane", 0xF072),
 (r"^network-vpn|^security-high|^security-medium|^emblem-secure|^preferences-system-privacy|^shield|^dialog-authentication|^gcr-|^seahorse", 0xF132),
 (r"^network-server|^folder-remote|^network-workgroup|^server|^computer-server|^drive-network", 0xF233),
 (r"^network-cellular|^network-mobile|^signal|^emblem-network", 0xF012),
 (r"^network-transmit|^network-receive|^network-idle|^network-transmit-receive|^emblem-exchange|^transfer", 0xF0EC),
 (r"^network-offline|^network-no-route|^network-disconnected|^plug|^ac-adapter|^emblem-power|^uninterruptible-power-supply|^power-profile|^preferences-system-power|^power-", 0xF1E6),
 (r"^weather-storm|^weather-severe|^bolt|^flash", 0xF0E7), (r"^weather-snow|^snowflake", 0xF2DC),
 (r"^weather-clear|^display-brightness|^keyboard-brightness-high|^brightness|^weather-sunny|^sun|^night-light-off", 0xF185),
 (r"^weather-|^folder-cloud|^cloud|^emblem-cloud|^online-accounts|^preferences-system-network-cloud|^applications-cloud|^nextcloud|^dropbox|^onedrive|^google-drive", 0xF0C2),
 (r"^image-loading|^content-loading|^process-working|^view-loading|^spinner|^emblem-loading", 0xF110),
 # --- dispositivos / lugares / archivos
 (r"^drive-removable|^media-flash|^usb|^emblem-usb|^drive-usb|^media-removable|^drive-harddisk-usb|^device-usb|^sd-card|^media-sd", 0xF287),
 (r"^drive-harddisk|^drive-multidisk|^drive-|^media-drive|^harddisk|^disk|^partitions", 0xF0A0),
 (r"^drive-optical|^media-optical|^media-cdrom|^media-dvd|^cdrom|^dvd|^disc|^media-cd", 0xF192),
 (r"^computer-laptop|^laptop|^battery-laptop", 0xF109), (r"^computer|^video-display|^user-desktop|^desktop|^preferences-desktop$|^monitor|^video-single-display|^display|^preferences-desktop-display|^video-joined-displays|^screen", 0xF108),
 (r"^phone|^smartphone|^mobile|^call-start|^call-stop|^modem|^emblem-phone|^call-|^calls|^preferences-system-phone", 0xF095),
 (r"^tablet|^input-tablet", 0xF10A),
 (r"^input-keyboard|^keyboard|^preferences-desktop-keyboard|^accessories-keyboard|^kbd", 0xF11C),
 (r"^input-mouse|^mouse|^preferences-desktop-peripherals|^pointer|^input-touchpad|^touchpad", 0xF245),
 (r"^input-gaming|^applications-games|^joystick|^gamepad|^input-dialpad|^steam|^emblem-games", 0xF11B),
 (r"^scanner|^applications-scanner", 0xF02F),
 (r"^thermometer|^sensors|^temperature|^preferences-system-sensors", 0xF2C9),
 (r"^folder-documents|^text-x-generic|^x-office-document|^document|^emblem-documents|^folder-text|^text-plain|^application-x-|^text-x-|^text-|^office-document", 0xF15C),
 (r"^x-office-spreadsheet|^spreadsheet|^application-vnd.ms-excel|^application-vnd.oasis.opendocument.spreadsheet|^libreoffice-calc", 0xF1C3),
 (r"^x-office-presentation|^presentation|^application-vnd.ms-powerpoint|^libreoffice-impress", 0xF1C4),
 (r"^application-pdf|^pdf|^evince|^application-x-pdf", 0xF1C1),
 (r"^package-x-generic|^package|^application-x-deb|^application-x-rpm|^package-|^emblem-package|^applications-packages|^application-vnd.debian", 0xF1B2),
 (r"^application-x-archive|^application-zip|^application-x-compressed|^package-archive|^folder-zip|^archive|^add-files-to-archive|^extract-archive|^application-x-tar|^application-x-7z|^application-x-rar", 0xF187),
 (r"^video-x-generic|^video-|^video$|^folder-videos|^applications-videos|^x-video|^movie", 0xF008),
 (r"^text-html|^text-xml|^application-xml|^application-json|^text-x-script|^text-x-python|^text-x-csrc|^text-x-chdr|^text-x-c|^text-css|^text-x-javascript|^application-x-shellscript|^application-javascript|^applications-development|^applications-programming|^emblem-script|^code|^utilities-terminal-dev|^insert-code", 0xF121),
 (r"^application-x-executable|^application-x-sharedlib|^application-default-icon|^applications-other|^application-x-desktop|^application-x-shared|^application-x|^executable|^exec|^system-run|^application-vnd|^application|^applications-all|^emblem-system", 0xF013),
 (r"^folder-templates|^folder-publicshare|^folder-public|^folder-saved-search|^folder-visiting|^folder-drag-accept|^folder-", 0xF07B),
 (r"^inode-directory|^folder|^stock_folder|^gtk-directory|^directory|^emblem-folder|^applications-folder|^system-file-manager|^nemo", 0xF07B),
 (r"^inode-|^unknown|^application-octet-stream|^emblem-unreadable|^gtk-file|^empty|^file|^emblem-file|^stock_new", 0xF15B),
 (r"^database|^application-sql|^application-x-sqlite|^emblem-database|^libreoffice-base|^org.gnome.Software|^db|^mysql|^postgres", 0xF1C0),
 # --- herramientas / categorias
 (r"^applications-accessories|^applications-utilities|^preferences-other|^applications-tools|^tools|^system-tools|^preferences-system-tools|^wrench|^configure|^build|^emblem-build|^applications-engineering", 0xF0AD),
 (r"^applications-graphics|^applications-design|^applications-drawing|^applications-painting|^paint|^color-select|^color-management|^preferences-color|^preferences-desktop-theme|^preferences-desktop-color|^applications-art|^colors|^draw|^emblem-art|^theme", 0xF1FC),
 (r"^applications-internet|^applications-web|^web-browser|^internet|^emblem-web|^globe|^text-html-web|^preferences-web|^browser|^user-web|^applications-network|^emblem-internet|^preferences-system-network|^network|^world|^website|^emblem-url|^preferences-desktop-locale|^preferences-desktop-language|^locale|^language|^translate|^preferences-system-language|^applications-language|^keyboard-layout|^input-method|^emblem-language|^accessories-dictionary|^x-office-address", 0xF0AC),
 (r"^applications-office|^applications-productivity|^applications-document|^x-office|^office|^emblem-office|^libreoffice|^org.libreoffice", 0xF0F6),
 (r"^applications-science|^applications-education|^applications-mathematics|^science|^education|^emblem-science|^flask|^applications-chemistry|^applications-physics|^applications-biology|^applications-astronomy|^applications-geography", 0xF0C3),
 (r"^applications-system|^preferences-system|^preferences-desktop-default-applications|^preferences-desktop-|^preferences|^cs-|^cinnamon-settings|^settings|^emblem-settings|^gear|^cog|^system-config|^system-preferences|^gnome-settings|^org.gnome.Settings|^control-center|^configuration|^config|^options|^setup|^system-settings|^gtk-preferences|^gnome-control-center|^yast|^emblem-config|^applications-settings", 0xF013),
 (r"^utilities-terminal|^terminal$|^gnome-terminal|^org.gnome.Terminal|^xterm|^alacritty|^konsole|^guake|^tilix|^kitty|^utilities-x-terminal|^applications-terminal|^accessories-terminal|^x-terminal-emulator|^xfce4-terminal|^terminator", 0xF120),
 (r"^accessories-calculator|^calculator|^gnome-calculator|^org.gnome.Calculator|^kcalc|^galculator|^mate-calc|^xfce4-calculator|^emblem-calculator", 0xF1EC),
 (r"^accessories-text-editor|^xed|^gedit|^gnome-text-editor|^org.gnome.TextEditor|^mousepad|^pluma|^kate|^kwrite|^leafpad|^text-editor", 0xF040),
 (r"^accessories-screenshot|^applets-screenshooter|^gnome-screenshot|^org.gnome.Screenshot|^spectacle|^flameshot|^shutter|^screenshot|^selection-|^emblem-screenshot|^image-crop|^crop", 0xF030),
 (r"^accessories-archiver|^file-roller|^org.gnome.FileRoller|^ark|^xarchiver|^engrampa|^emblem-zip", 0xF187),
 (r"^system-software-install|^software-install|^mintinstall|^software-center|^org.gnome.Software|^gnome-software|^appcenter|^discover|^pamac|^synaptic|^gnome-packagekit|^update-manager|^mintupdate|^software-properties|^emblem-updates|^system-software-update|^software-update|^applications-update|^gtk-refresh-software", 0xF1B2),
 (r"^preferences-desktop-accessibility|^accessibility|^emblem-accessibility|^universal-access|^applications-accessibility|^org.gnome.Orca|^orca|^assistive|^access", 0xF29A),
 (r"^utilities-system-monitor|^system-monitor|^gnome-system-monitor|^org.gnome.SystemMonitor|^htop|^resources|^org.gnome.Usage|^performance|^emblem-monitor|^tachometer|^activity|^utilities-monitor|^cpu|^memory|^ram", 0xF0E4),
 (r"^disk-usage|^baobab|^org.gnome.baobab|^disk-analyzer|^filelight|^utilities-disk|^gnome-disks|^org.gnome.DiskUtility|^disks|^gparted|^emblem-disk|^partition|^drive-harddisk-system|^system-disk|^disk-utility", 0xF1C0),
 (r"^help|^system-help|^gnome-help|^org.gnome.Yelp|^yelp|^documentation|^manual|^man$|^manual|^applications-help|^emblem-help|^support|^faq|^book|^reader|^library|^folder-library|^applications-reading|^emblem-library|^ebook|^calibre|^org.gnome.Books|^org.gnome.Evince|^okular|^foliate|^emblem-book|^applications-literature|^accessories-dictionary|^dictionary|^wordbook|^goldendict", 0xF02D),
]
RULES = [(re.compile(p), cp) for p, cp in R]

# Nombres NO simbolicos a sobrescribir: nombre -> (contexto, cp, estilo) ; estilo: fg | acc | tile
NS = {}
for n, cp in {"system-lock-screen": 0xF023, "system-log-out": 0xF08B, "system-shutdown": 0xF011, "system-reboot": 0xF021,
              "system-suspend": 0xF186, "system-switch-user": 0xF0EC, "system-run": 0xF120, "system-search": 0xF002,
              "system-hibernate": 0xF011, "system-restart": 0xF021}.items():
    NS[n] = ("actions", cp, "fg")
for n, cp in {"folder": 0xF07B, "folder-open": 0xF07C, "user-home": 0xF015, "user-desktop": 0xF108, "user-trash": 0xF1F8, "user-trash-full": 0xF1F8,
              "folder-download": 0xF019, "folder-documents": 0xF0F6, "folder-music": 0xF001, "folder-pictures": 0xF03E, "folder-videos": 0xF008,
              "folder-publicshare": 0xF1E0, "folder-templates": 0xF15B, "folder-remote": 0xF0C2, "inode-directory": 0xF07B, "network-workgroup": 0xF0C0,
              "network-server": 0xF233, "folder-saved-search": 0xF002, "folder-recent": 0xF1DA, "folder-github": 0xF09B, "start-here": 0xF0C9,
              "user-bookmarks": 0xF005, "folder-visiting": 0xF07C, "folder-drag-accept": 0xF07C}.items():
    NS[n] = ("places", cp, "tileacc" if n in ("user-trash","user-trash-full","user-desktop","folder-download","folder-documents","folder-music","folder-pictures","folder-videos","folder-publicshare","folder-templates") else "acc")
for n, cp in {"drive-harddisk": 0xF0A0, "drive-removable-media": 0xF287, "drive-optical": 0xF192, "media-optical": 0xF192, "media-flash": 0xF287,
              "computer": 0xF108, "computer-laptop": 0xF109, "input-keyboard": 0xF11C, "input-mouse": 0xF245, "input-gaming": 0xF11B,
              "camera-photo": 0xF030, "camera-video": 0xF03D, "multimedia-player": 0xF001, "phone": 0xF10B, "printer": 0xF02F, "scanner": 0xF02F,
              "audio-card": 0xF025, "video-display": 0xF108, "drive-harddisk-usb": 0xF287, "media-floppy": 0xF0C7, "network-wired": 0xF0EC}.items():
    NS[n] = ("devices", cp, "fg")
for n, cp in {"text-x-generic": 0xF15C, "image-x-generic": 0xF1C5, "audio-x-generic": 0xF1C7, "video-x-generic": 0xF1C8, "application-pdf": 0xF1C1,
              "package-x-generic": 0xF1B2, "application-x-archive": 0xF1C6, "application-zip": 0xF1C6, "text-html": 0xF13B, "text-x-script": 0xF1C9,
              "text-x-python": 0xF1C9, "application-x-executable": 0xF013, "x-office-document": 0xF1C2, "x-office-spreadsheet": 0xF1C3,
              "x-office-presentation": 0xF1C4, "x-office-calendar": 0xF073, "x-office-address-book": 0xF2BB, "font-x-generic": 0xF031,
              "application-x-sharedlib": 0xF013, "text-x-csrc": 0xF1C9, "application-json": 0xF1C9, "application-xml": 0xF1C9,
              "unknown": 0xF128, "application-octet-stream": 0xF016}.items():
    NS[n] = ("mimetypes", cp, "fg")
for n, cp in {"dialog-information": 0xF05A, "dialog-warning": 0xF071, "dialog-error": 0xF06A, "dialog-question": 0xF059, "dialog-password": 0xF084}.items():
    NS[n] = ("status", cp, "tile")
# Apps genericas del sistema: baldosa cuadrada (marco 1px + glifo), como el sitio
for n, cp in {"accessories-calculator": 0xF1EC, "gnome-calculator": 0xF1EC, "org.gnome.Calculator": 0xF1EC, "xed": 0xF040, "accessories-text-editor": 0xF040,
              "org.gnome.TextEditor": 0xF040, "mintinstall": 0xF1B2, "system-software-install": 0xF1B2, "org.gnome.Software": 0xF1B2,
              "preferences-system": 0xF013, "cinnamon-settings": 0xF013, "org.cinnamon.Settings": 0xF013, "preferences-desktop": 0xF013,
              "utilities-terminal": 0xF120, "org.gnome.Terminal": 0xF120, "gnome-terminal": 0xF120, "system-file-manager": 0xF07B, "nemo": 0xF07B,
              "web-browser": 0xF0AC, "internet-mail": 0xF0E0, "accessories-screenshot": 0xF030, "gnome-screenshot": 0xF030, "org.gnome.Screenshot": 0xF030,
              "utilities-system-monitor": 0xF0E4, "gnome-system-monitor": 0xF0E4, "org.gnome.SystemMonitor": 0xF0E4, "org.gnome.baobab": 0xF1C0,
              "baobab": 0xF1C0, "accessories-archiver": 0xF187, "org.gnome.FileRoller": 0xF187, "file-roller": 0xF187, "org.gnome.Calendar": 0xF073,
              "evolution-calendar": 0xF073, "gnome-disks": 0xF0A0, "org.gnome.DiskUtility": 0xF0A0, "preferences-desktop-theme": 0xF1FC,
              "preferences-system-network": 0xF0AC, "preferences-desktop-keyboard": 0xF11C, "preferences-desktop-display": 0xF108,
              "preferences-desktop-sound": 0xF028, "preferences-desktop-wallpaper": 0xF03E, "help-browser": 0xF059, "org.gnome.Yelp": 0xF059,
              "mintupdate": 0xF021, "mintbackup": 0xF1C0, "timeshift": 0xF1DA, "mintreport": 0xF071, "software-properties": 0xF013,
              "org.gnome.font-viewer": 0xF031, "org.gnome.Characters": 0xF031, "gucharmap": 0xF031, "org.gnome.seahorse.Application": 0xF084,
              "seahorse": 0xF084, "gnome-keyring": 0xF084, "org.gnome.Settings": 0xF013, "applications-games": 0xF11B, "steam": 0xF11B,
              "gnome-online-accounts-gtk": 0xF0C2, "gnome-online-accounts": 0xF0C2, "cs-nightlight": 0xF186, "cs-night-light": 0xF186}.items():
    NS[n] = ("apps", cp, "tile")

# Apps genericas del sistema (no marcas): se descubren en Papirus y se pintan como baldosa
GENERIC_APPS = re.compile(r"^(cs-|preferences-|utilities-|accessories-|system-|applications-|org\.cinnamon\.|org\.gnome\.(Settings|Characters|font-viewer|Evince|baobab|Logs|Calendar|Contacts|Maps|Weather|Clocks)|nm-|network-|xapp-|mint|nemo|xed|xviewer|xreader|pix|warpinator|hypnotix|bulky|thingy|gnome-(?!shell))")
BRANDS = re.compile(r"(chrome|firefox|brave|slack|spotify|steam|discord|code|dropbox|telegram|whatsapp|skype|zoom|teams|obs|vlc|gimp|inkscape|blender|libreoffice|thunderbird|opera|vivaldi|signal|docker|postman|notion|albert|alacritty|azahar|aws|insomnia|android|java|python|node|git)", re.I)

TILE_PLACES = {"user-desktop","folder-download","folder-documents","folder-music","folder-pictures","folder-videos","folder-publicshare","folder-templates"}

def style_svg(cp, style):
    if style == "fg":   return G.icon_svg(cp, FG, 16, 1.5)
    if style == "acc":  return G.icon_svg(cp, ACC, 16, 1.2)
    if style in ("tile", "tileacc"):  # baldosa 48: marco cuadrado + glifo centrado
        inner = G.icon_svg(cp, ACC if style == "tileacc" else FG, 48, 11)
        if not inner: return None
        body = inner.split("\n", 1)[1].rsplit("</svg>", 1)[0]
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">\n'
                f'<rect x="2.5" y="2.5" width="43" height="43" fill="{SURF}" stroke="{LINE}" stroke-width="1.5"/>\n'
                f'{body}</svg>\n')

def main(sheet=False):
    cs = G.charset()
    # conservar iconos hechos a mano: se copian aparte antes de limpiar
    keep = {}
    # hand drawn network/volume/battery icons shipped next to this script
    here = os.path.dirname(os.path.abspath(__file__))
    for f in glob.glob(f"{here}/status/*.svg"):
        keep[f"{OUT}/symbolic/status/{os.path.basename(f)}"] = open(f).read()
    for f in glob.glob(f"{OUT}/symbolic/status/*.svg"):
        if KEEP.match(os.path.basename(f)): keep[f] = open(f).read()
    shutil.rmtree(OUT, ignore_errors=True)
    ctxs = ["actions", "apps", "categories", "devices", "mimetypes", "places", "status", "emblems"]
    for c in ctxs:
        os.makedirs(f"{OUT}/symbolic/{c}", exist_ok=True); os.makedirs(f"{OUT}/scalable/{c}", exist_ok=True)
    for f, s in keep.items():
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(s)
    # --- simbolicos a partir de los nombres de Papirus
    n_sym = 0; seen = {}; sheet_items = []
    for c in ctxs:
        for f in sorted(glob.glob(f"{PAP}/symbolic/{c}/*.svg")):
            fn = os.path.basename(f)
            m = re.match(r"^(.*?)-symbolic(-rtl)?\.svg$", fn)
            if not m: continue
            base, rtl = m.group(1), m.group(2) or ""
            if KEEP.match(base): continue
            cp = next((cp for rx, cp in RULES if rx.search(base)), None)
            if cp is None or cp not in cs: continue
            svg = G.icon_svg(cp, FG, 16, 1.5)
            if not svg: continue
            open(f"{OUT}/symbolic/{c}/{base}-symbolic{rtl}.svg", "w").write(svg); n_sym += 1
            sheet_items.append((base, cp))
    # --- no simbolicos
    n_ns = 0
    for name, (ctx, cp, style) in NS.items():
        if cp not in cs: print("sin glifo:", name, hex(cp)); continue
        svg = style_svg(cp, style)
        if svg:
            open(f"{OUT}/scalable/{ctx}/{name}.svg", "w").write(svg); n_ns += 1
            if style != "tile":
                open(f"{OUT}/symbolic/{ctx}/{name}-symbolic.svg", "w").write(G.icon_svg(cp, FG, 16, 1.5))
    # baldosas dinamicas
    n_dyn = 0
    for f in sorted(glob.glob(f"{PAP}/48x48/apps/*.svg")):
        name = os.path.basename(f)[:-4]
        if name in NS or KEEP.match(name) or BRANDS.search(name) or not GENERIC_APPS.search(name): continue
        cp = next((cp for rx, cp in RULES if rx.search(name)), None)
        if cp is None or cp not in cs: continue
        svg = style_svg(cp, "tile")
        if svg:
            open(f"{OUT}/scalable/apps/{name}.svg", "w").write(svg); n_dyn += 1
    print("baldosas dinamicas:", n_dyn)
    dirs = [f"symbolic/{c}" for c in ctxs] + [f"scalable/{c}" for c in ctxs]
    ctxname = lambda c: c.split("/")[1].capitalize()
    with open(f"{OUT}/index.theme", "w") as f:
        f.write("[Icon Theme]\nName=OpenMono-Icons\nComment=OpenMono: iconos con glifos de OpenMono Nerd (hereda de Papirus-Dark)\n"
                "Inherits=Papirus-Dark,breeze-dark,hicolor\nDirectories=" + ",".join(dirs) + "\n\n")
        for d in dirs:
            f.write(f"[{d}]\nContext={ctxname(d)}\nSize=16\nMinSize=8\nMaxSize=512\nType=Scalable\n\n")
    # Cinnamon 6.6 pide muchos iconos con prefijo xsi-: duplicar cada simbolico
    xsi_copy = 0
    for f in glob.glob(f"{OUT}/symbolic/*/*-symbolic*.svg"):
        b = os.path.basename(f)
        if b.startswith("xsi-"): continue
        dst = os.path.join(os.path.dirname(f), "xsi-" + b)
        if not os.path.exists(dst): shutil.copyfile(f, dst); xsi_copy += 1
    print("xsi copiados:", xsi_copy)
    print(f"simbolicos: {n_sym} | no simbolicos: {n_ns} | conservados a mano: {len(keep)}")
    return sheet_items

if __name__ == "__main__":
    main("--sheet" in sys.argv)
    # third party apps (square tiles with their own marks)
    import subprocess
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build-openmono-apps.py")], check=False)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build-openmono-radio.py")], check=False)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build-openmono-light.py")], check=False)
