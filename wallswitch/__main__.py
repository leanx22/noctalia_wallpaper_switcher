import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont, QIcon
from wallswitch.config import config
from wallswitch.core.memory import tune_malloc
from wallswitch.ui.window import WallpaperSwitcher

def main():
    tune_malloc()  # before any thread starts
    if os.environ.get("WAYLAND_DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM", "wayland")

    app = QApplication(sys.argv)
    app.setApplicationName("wallpaper-switcher")
    app.setQuitOnLastWindowClosed(True)

    font_families = config.get("appearance", "font_family").split(", ")
    primary_font = font_families[0] if font_families else "monospace"
    fallback_font = font_families[1] if len(font_families) > 1 else None

    app_font = QFont(primary_font, 10)
    if fallback_font:
        app_font.insertSubstitution(primary_font, fallback_font)
    app.setFont(app_font)

    app.setWindowIcon(QIcon.fromTheme("preferences-desktop-wallpaper", QIcon.fromTheme("image-x-generic")))

    win = WallpaperSwitcher()
    win.show()
    win.raise_()
    win.activateWindow()
    win.setFocus()

    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
