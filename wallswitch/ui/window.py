import json
import sys
import shutil
from pathlib import Path
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QApplication
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QRadialGradient, QBrush, QPen, QGuiApplication, QKeyEvent

from wallswitch.config import config

def get_ram_usage() -> str:
    try:
        with open('/proc/self/status') as f:
            for line in f:
                if line.startswith('VmRSS:'):
                    kb = int(line.split()[1])
                    return f"{kb / 1024:.1f} MB"
    except Exception:
        pass
    return "N/A"
from wallswitch.core.state import AppState
from wallswitch.core.loader import ThumbnailLoader
from wallswitch.core.wallpaper import apply_wallpaper, get_wallpapers, resolve_wallpaper_dir
from wallswitch.ui.layouts import get_layout


def get_live_colors():
    colors = {
        "mPrimary": "#63afe8",
        "mOnPrimary": "#181f24",
        "mSecondary": "#4d57e5",
        "mSurface": "#082235",
        "mOnSurface": "#f2f2f3",
    }
    path = Path.home() / ".config" / "noctalia" / "colors.json"
    if path.exists():
        try:
            with open(path, "r") as f:
                colors.update(json.load(f))
        except: pass
    return colors

class WallpaperSwitcher(QWidget):
    def __init__(self):
        super().__init__()
        self.state = AppState()
        self._loader: ThumbnailLoader | None = None

        self._setup_window()
        self._load_list()
        self._build_ui()
        self._center()
        self._start_loader()

        self.stats_timer = QTimer(self)
        self.stats_timer.timeout.connect(self._update_stats)
        self.stats_timer.start(1000)

    def _setup_window(self):
        QGuiApplication.setDesktopFileName("wallpaper-switcher")
        self.setWindowTitle("wallpaper-switcher")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _load_list(self):
        wp_dir = resolve_wallpaper_dir()
        self.state.wallpapers = get_wallpapers(wp_dir)
        self.state.total_wallpapers = len(self.state.wallpapers)

    def _build_ui(self):
        colors = get_live_colors()
        accent_color = QColor(colors["mPrimary"])
        
        items = [{"path": p, "name": Path(p).stem, "pixmap": None, "color": accent_color} for p in self.state.wallpapers]

        font_families = config.get("appearance", "font_family").split(", ")
        primary_font = font_families[0] if font_families else "monospace"
        
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(40, 40, 40, 40)
        self.root.setSpacing(25)
        
        def hex_to_rgba(h, alpha=1.0):
            h = h.lstrip("#")
            if len(h) != 6: return f"rgba(0,0,0,{alpha})"
            r, g, b = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
            return f"rgba({r}, {g}, {b}, {alpha})"
            
        prim_color = colors["mPrimary"]
        sec_color = colors["mSecondary"]
        
        # Configuration properties
        bg_op1 = config.get("appearance", "bg_opacity_row1")
        if bg_op1 is None: bg_op1 = 0.5
        bg_op2 = config.get("appearance", "bg_opacity_row2")
        if bg_op2 is None: bg_op2 = 0.5
        border_type = config.get("appearance", "border_color_type")
        border_col = prim_color if border_type == "primary" else sec_color
        
        # Row 1: Layout Widget
        layout_name = config.get("appearance", "layout") or "carousel"
        is_sidebar = (layout_name == "sidebar")
        
        self.carousel = get_layout(layout_name, items)
        self.carousel.idx_changed.connect(self._update_counter)
        
        layout_container = QFrame()
        layout_container.setStyleSheet(f"background-color: rgba(0, 0, 0, {bg_op1}); border: 2px solid {border_col}; border-radius: 20px;")
        layout_box = QVBoxLayout(layout_container)
        layout_box.setContentsMargins(20, 20, 20, 20)
        layout_box.addWidget(self.carousel)
        
        self.root.addWidget(layout_container, 0, Qt.AlignmentFlag.AlignHCenter)

        # Row 2: Bottom Bar (Title, Controls, Stats)
        row2 = QVBoxLayout() if is_sidebar else QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(10)
        
        bottom_bg_css = f"background-color: rgba(0, 0, 0, {bg_op2}); border: 2px solid {border_col}; border-radius: 16px;"
        
        if not is_sidebar: row2.addStretch()
        
        # 1. Title
        show_title = config.get("appearance", "show_title")
        if show_title is None or show_title:
            ttl_container = QFrame()
            ttl_container.setStyleSheet(bottom_bg_css)
            ttl_layout = QHBoxLayout(ttl_container)
            ttl_layout.setContentsMargins(15, 8, 15, 8)
            ttl_layout.setSpacing(10)
            
            ico = QLabel("")
            ico.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 22px; font-weight: bold; background: transparent; border: none;")
            ttl = QLabel("WallSwitch")
            ttl.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 16px; font-weight: bold; background: transparent; border: none;")
            
            ttl_layout.addWidget(ico)
            ttl_layout.addWidget(ttl)
            if is_sidebar: row2.addWidget(ttl_container, 0, Qt.AlignmentFlag.AlignHCenter)
            else: row2.addWidget(ttl_container)
            
        # 2. Controls
        show_controls = config.get("appearance", "show_controls")
        if show_controls is None or show_controls:
            ctrl_container = QFrame()
            ctrl_container.setStyleSheet(bottom_bg_css)
            ctrl_layout = QHBoxLayout(ctrl_container)
            ctrl_layout.setContentsMargins(15, 8, 15, 8)
            
            hint_text = "  Nav  ·  󰌑 Apply  ·  󱊷 Close  ·  F1 Reload"
            hint = QLabel(hint_text)
            hint.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 13px; font-weight: bold; background: transparent; border: none;")
            ctrl_layout.addWidget(hint)
            if is_sidebar: row2.addWidget(ctrl_container, 0, Qt.AlignmentFlag.AlignHCenter)
            else: row2.addWidget(ctrl_container)
            
        # 3. Stats and Index
        show_stats = config.get("appearance", "show_stats")
        if show_stats is None: show_stats = True
        show_index = config.get("appearance", "show_index")
        if show_index is None: show_index = True
        
        if show_stats or show_index:
            stat_container = QFrame()
            stat_container.setStyleSheet(bottom_bg_css)
            stat_layout = QHBoxLayout(stat_container)
            stat_layout.setContentsMargins(15, 8, 15, 8)
            stat_layout.setSpacing(15)
            
            self.lbl_stats = QLabel("󰘚 -- MB  ·   -- cache")
            self.lbl_stats.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 14px; font-weight: bold; background: transparent; border: none;")
            if not show_stats: self.lbl_stats.hide()
            stat_layout.addWidget(self.lbl_stats)
            
            self.lbl_count = QLabel(f"1 / {self.state.total_wallpapers}" if self.state.total_wallpapers else "0 / 0")
            self.lbl_count.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 15px; font-weight: bold; background: transparent; border: none;")
            if not show_index: self.lbl_count.hide()
            stat_layout.addWidget(self.lbl_count)
            
            if is_sidebar: row2.addWidget(stat_container, 0, Qt.AlignmentFlag.AlignHCenter)
            else: row2.addWidget(stat_container)
        else:
            self.lbl_stats = QLabel()
            self.lbl_count = QLabel()
            
        if not is_sidebar: row2.addStretch()
        
        self.root.addLayout(row2)
        
        self.root.update()
        self.root.activate()
        
        # Adjust Window Size
        if is_sidebar:
            win_w = max(self.carousel.width() + 160, 500, self.root.sizeHint().width())
        else:
            win_w = max(self.carousel.width() + 160, 850, self.root.sizeHint().width())
            
        self.setFixedSize(win_w, self.root.sizeHint().height())

    def _center(self):
        s = QGuiApplication.primaryScreen()
        if s:
            g = s.geometry()
            self.move((g.width() - self.width()) // 2, (g.height() - self.height()) // 2)

    def _update_counter(self, actual_idx: int):
        self.state.current_index = actual_idx
        if self.state.wallpapers:
            self.lbl_count.setText(f"{actual_idx + 1} / {self.state.total_wallpapers}")
            if self._loader:
                self._loader.set_center_index(actual_idx)
                
                # Memory Eviction (mantiene la RAM estable en grandes volúmenes)
                n = self.state.total_wallpapers
                for i in range(n):
                    # Distancia circular
                    dist = min((i - actual_idx) % n, (actual_idx - i) % n)
                    if dist > 25: # Si está muy lejos del foco
                        if self.carousel.items[i]["pixmap"] is not None:
                            self.carousel.items[i]["pixmap"] = None
                            self.carousel.items[i]["color"] = QColor(*config.get("appearance", "card_border_color"))
                            self._loader.loaded_indices.discard(i)
                            
        self._update_stats()

    def _start_loader(self):
        if not self.state.wallpapers: return
        self._loader = ThumbnailLoader(self.state.wallpapers)
        self._loader.loaded.connect(self._on_loaded)
        self._loader.start()
        self._loader.set_center_index(self.state.current_index)

    def _update_stats(self):
        ram = get_ram_usage()
        loaded = len(self._loader.loaded_indices) if self._loader else 0
        self.lbl_stats.setText(f"󰘚 {ram}  ·   {loaded} cache")

    def _on_loaded(self, idx: int, pix, color: QColor):
        if 0 <= idx < len(self.carousel.items):
            h, s, l, a = color.getHsl()
            color.setHsl(h, min(255, int(s * 1.5)), min(255, max(130, int(l * 1.1))), 255)
            self.carousel.items[idx]["pixmap"] = pix
            self.carousel.items[idx]["color"] = color
            self.carousel.update()

    def reload_cache(self):
        if self._loader and self._loader.isRunning():
            self._loader.is_cancelled = True
            self._loader.quit()
            self._loader.wait()

        if config.cache_dir.exists():
            shutil.rmtree(config.cache_dir, ignore_errors=True)

        for item in self.carousel.items:
            item["pixmap"] = None
            item["color"] = QColor(*config.get("appearance", "card_border_color"))

        self.carousel.update()
        self._load_list()
        self._start_loader()

    def apply_current_wallpaper(self):
        if not self.state.wallpapers: return
        real_idx = self.carousel.target_idx % self.state.total_wallpapers
        path = self.state.wallpapers[real_idx]
        apply_wallpaper(path)
        self.close()

    def keyPressEvent(self, event: QKeyEvent):
        if not self.state.wallpapers: return
        
        if self.carousel.handle_key(event):
            return
            
        k = event.key()
        if k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.apply_current_wallpaper()
        elif k == Qt.Key.Key_F1:
            self.reload_cache()
        elif k == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _):
        pass

    def closeEvent(self, event):
        if self._loader and self._loader.isRunning():
            self._loader.is_cancelled = True
            self._loader.quit()
            self._loader.wait(500)
        super().closeEvent(event)
        QApplication.instance().quit()
