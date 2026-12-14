import functools
import json
import sys
from pathlib import Path
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QApplication
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QRadialGradient, QBrush, QPen, QGuiApplication, QKeyEvent, QPixmap

from wallswitch.config import config, get_noctalia_colors

def get_ram_usage() -> str:
    try:
        with open('/proc/self/status') as f:
            for line in f:
                if line.startswith('VmRSS:'):
                    kb = int(line.split()[1])
                    return f"{kb / 1024:.1f}"
    except Exception:
        pass
    return "--"
from wallswitch.core.state import AppState
from wallswitch.core.loader import ThumbnailLoader, prune_cache, thumb_key
from wallswitch.core.wallpaper import apply_wallpaper, get_wallpapers, resolve_wallpaper_dir, get_current_wallpaper
from wallswitch.ui.layouts import get_layout
from wallswitch.ui.modules import get_module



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
        
        current = get_current_wallpaper()
        if current and current in self.state.wallpapers:
            self.state.current_index = self.state.wallpapers.index(current)
        else:
            self.state.current_index = 0

    def _build_ui(self):
        colors = get_noctalia_colors()
        accent_color = QColor(colors["mPrimary"])
        
        self._accent_color = accent_color
        items = [self._make_item(p) for p in self.state.wallpapers]

        font_families = config.get("appearance", "font_family").split(", ")
        primary_font = font_families[0] if font_families else "monospace"
        
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(40, 40, 40, 40)
        self.root.setSpacing(25)
        
        prim_color = colors["mPrimary"]
        sec_color = colors["mSecondary"]
        
        # Configuration properties
        bg_op1 = config.get("appearance", "bg_opacity_row1", 0.5)
        bg_op2 = config.get("appearance", "bg_opacity_row2", 0.5)
        border_type = config.get("appearance", "border_color_type", "secondary")
        border_col = prim_color if border_type == "primary" else sec_color
        win_radius = config.get("appearance", "win_radius", 24)
        
        # Row 1: Layout Widget
        layout_name = config.get("appearance", "layout", "carousel")
        
        self.carousel = get_layout(layout_name, items)
        self.carousel.set_initial_index(self.state.current_index)
        self.carousel.idx_changed.connect(self._update_counter)
        
        is_vertical_ui = self.carousel.prefers_vertical_ui
        
        layout_container = QFrame()
        layout_container.setStyleSheet(f"background-color: rgba(0, 0, 0, {bg_op1}); border: 2px solid {border_col}; border-radius: {win_radius}px;")
        layout_box = QVBoxLayout(layout_container)
        layout_box.setContentsMargins(20, 20, 20, 20)
        layout_box.addWidget(self.carousel)
        
        self.root.addWidget(layout_container, 0, Qt.AlignmentFlag.AlignHCenter)

        # Row 2: Bottom Bar (Modules)
        row2 = QVBoxLayout() if is_vertical_ui else QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(10)
        
        if not is_vertical_ui: row2.addStretch()
        
        ctx = {
            "state": self.state,
            "bg_opacity": bg_op2,
            "border_color": border_col,
            "win_radius": win_radius,
            "primary_font": primary_font,
            "is_vertical_ui": is_vertical_ui
        }
        
        module_names = config.get("appearance", "modules", ["title", "controls", "stats", "index"])
        self.modules = []
        
        for m_name in module_names:
            mod = get_module(m_name, ctx)
            if mod:
                self.modules.append(mod)
                if is_vertical_ui:
                    row2.addWidget(mod, 0, Qt.AlignmentFlag.AlignHCenter)
                else:
                    row2.addWidget(mod)
            
        if not is_vertical_ui: row2.addStretch()
        
        self.root.addLayout(row2)
        
        self.root.update()
        self.root.activate()
        
        # Adjust Window Size
        if is_vertical_ui:
            win_w = max(self.carousel.width() + 160, 500, self.root.sizeHint().width())
        else:
            win_w = max(self.carousel.width() + 160, 850, self.root.sizeHint().width())
            
        self.setFixedSize(win_w, self.root.sizeHint().height())

    def _make_item(self, path: str) -> dict:
        return {"path": path, "name": Path(path).stem, "pixmap": None, "color": QColor(self._accent_color)}

    def _thumb_size(self) -> tuple[int, int]:
        return (config.get("appearance", "cache_thumb_w") or 400,
                config.get("appearance", "cache_thumb_h") or 225)

    def _stop_loader(self):
        if self._loader and self._loader.isRunning():
            self._loader.requestInterruption()
            self._loader.quit()
            self._loader.wait()
        self._loader = None

    def _center(self):
        s = QGuiApplication.primaryScreen()
        if s:
            g = s.geometry()
            self.move((g.width() - self.width()) // 2, (g.height() - self.height()) // 2)

    def _update_counter(self, actual_idx: int):
        self.state.current_index = actual_idx
        if self.state.wallpapers:
            for mod in getattr(self, "modules", []):
                mod.on_index_changed(actual_idx)
                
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
        loader = ThumbnailLoader(list(self.state.wallpapers))
        # Bind the loader so late signals from a replaced loader can be ignored.
        loader.loaded.connect(functools.partial(self._on_loaded, loader))
        self._loader = loader
        loader.start()
        loader.set_center_index(self.state.current_index)

    def _update_stats(self):
        ram = get_ram_usage()
        loaded = len(self._loader.loaded_indices) if self._loader else 0
        for mod in getattr(self, "modules", []):
            mod.on_stats_updated(ram, loaded)

    def _on_loaded(self, loader, idx: int, image, color: QColor):
        if loader is not self._loader:
            return
        pix = QPixmap.fromImage(image)
        if 0 <= idx < len(self.carousel.items):
            h, s, l, a = color.getHsl()
            color.setHsl(h, min(255, int(s * 1.5)), min(255, max(130, int(l * 1.1))), 255)
            self.carousel.items[idx]["pixmap"] = pix
            self.carousel.items[idx]["key"] = thumb_key(self.carousel.items[idx]["path"], *self._thumb_size())
            self.carousel.items[idx]["color"] = color
            self.carousel.update()

    def reload_cache(self):
        """Rescan the wallpaper directory, keep the selection and refresh the cache incrementally."""
        old_list = self.state.wallpapers
        selected = old_list[self.carousel.get_real_idx()] if old_list else None
        old_idx = self.carousel.get_real_idx()

        self._stop_loader()
        self._load_list()

        w, h = self._thumb_size()
        old_items = {it["path"]: it for it in self.carousel.items}
        new_items = []
        for p in self.state.wallpapers:
            it = old_items.get(p)
            if it is None:
                it = self._make_item(p)
            elif it.get("key") != thumb_key(p, w, h):
                it["pixmap"] = None
                it["key"] = None
                it["color"] = QColor(self._accent_color)
            new_items.append(it)
        # In-place: the layout shares this list object.
        self.carousel.items[:] = new_items

        n = len(self.state.wallpapers)
        if selected in self.state.wallpapers:
            new_idx = self.state.wallpapers.index(selected)
        else:
            new_idx = min(old_idx, n - 1) if n else 0
        self.state.current_index = new_idx
        self.carousel.set_initial_index(new_idx)
        self.carousel.update()

        prune_cache(self.state.wallpapers, w, h)
        self._start_loader()
        self._update_counter(new_idx)

    def apply_current_wallpaper(self):
        if not self.state.wallpapers: return
        real_idx = self.carousel.get_real_idx()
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
        if not getattr(self, "_closed", False):
            self._closed = True
            for mod in getattr(self, "modules", []):
                try:
                    mod.on_close()
                except Exception as e:
                    print(f"[WARN] on_close failed for {type(mod).__name__}: {e}")
        if self._loader and self._loader.isRunning():
            self._loader.requestInterruption()
            self._loader.quit()
            self._loader.wait(500)
        super().closeEvent(event)
        QApplication.instance().quit()
