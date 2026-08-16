import sys
from PyQt6.QtWidgets import QApplication
from wallswitch.ui.window import WallpaperSwitcher
import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication(sys.argv)
win = WallpaperSwitcher()
win.show()
print("Stats Label Geometry:", win.lbl_stats.geometry())
print("Stats Label Text:", win.lbl_stats.text())
print("Stats Label is visible:", win.lbl_stats.isVisible())
print("Window Width:", win.width())
