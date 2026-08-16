import sys
import shutil
from pathlib import Path
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QRadialGradient, QBrush, QPen, QGuiApplication, QKeyEvent

from wallswitch.config import config
from wallswitch.core.state import AppState
from wallswitch.core.loader import ThumbnailLoader
from wallswitch.core.wallpaper import apply_wallpaper, get_wallpapers, resolve_wallpaper_dir
from wallswitch.ui.carousel import InfiniteCarousel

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
        items = [{"path": p, "name": Path(p).stem, "pixmap": None, "color": QColor(*config.get("appearance", "card_border_color"))} for p in self.state.wallpapers]

        thumb_w = config.get("appearance", "thumb_w")
        thumb_h = config.get("appearance", "thumb_h")
        thumb_spacing = config.get("appearance", "thumb_spacing")
        label_h = config.get("appearance", "label_h")
        padding = config.get("appearance", "padding")
        visible_thumbs = config.get("appearance", "visible_thumbs")
        font_families = config.get("appearance", "font_family").split(", ")
        primary_font = font_families[0] if font_families else "monospace"
        
        n_vis = min(visible_thumbs, max(1, self.state.total_wallpapers))
        carousel_w = n_vis * (thumb_w + thumb_spacing) - thumb_spacing
        win_w = carousel_w + padding * 2

        self.setFixedSize(int(win_w), int(thumb_h + label_h + padding * 2 + 100))

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(int(padding), int(padding), int(padding), int(padding))
        self.root.setSpacing(0)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(10)

        ico = QLabel("")
        ico.setStyleSheet(f"font-family: '{primary_font}'; font-size: {config.get('appearance', 'size_header_icon')}px; background: transparent; color: black;")

        ttl = QLabel("Wallpaper Switcher")
        c_ttl = QColor(*config.get("appearance", "text_title_color"))
        ttl.setStyleSheet(f"color: rgba({c_ttl.red()}, {c_ttl.green()}, {c_ttl.blue()}, {c_ttl.alpha()}); font-size: {config.get('appearance', 'size_header_title')}px; font-weight: 700; font-family: '{primary_font}'; background: transparent; letter-spacing: 0.3px;")

        self.lbl_count = QLabel(f"1 / {self.state.total_wallpapers}" if self.state.total_wallpapers else "0 / 0")
        c_cont = QColor(*config.get("appearance", "text_count_color"))
        self.lbl_count.setStyleSheet(f"color: rgba({c_cont.red()}, {c_cont.green()}, {c_cont.blue()}, {c_cont.alpha()}); font-size: {config.get('appearance', 'size_header_count')}px; font-weight: 600; font-family: '{primary_font}'; background: transparent;")

        hdr.addWidget(ico)
        hdr.addWidget(ttl)
        hdr.addStretch()
        hdr.addWidget(self.lbl_count)
        self.root.addLayout(hdr)

        self.root.addSpacing(int(config.get("appearance", "spacing_header_carousel")))

        # Carousel
        self.carousel = InfiniteCarousel(items)
        self.carousel.setFixedWidth(int(carousel_w))
        self.carousel.idx_changed.connect(self._update_counter)
        self.root.addWidget(self.carousel, 0, Qt.AlignmentFlag.AlignHCenter)

        # Hint
        hint = QLabel("󰌑 / 󰘶+󰌑 ·   Navegar  ·  󰌑 Aplicar  ·  󱊷 Cancelar  ·  󱊣 F1 Recargar")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_hint = QColor(*config.get("appearance", "text_hint_color"))
        hint.setStyleSheet(f"color: rgba({c_hint.red()}, {c_hint.green()}, {c_hint.blue()}, {c_hint.alpha()}); font-size: {config.get('appearance', 'size_hint_text')}px; font-weight: 600; font-family: '{primary_font}'; letter-spacing: 0.5px; background: transparent;")
        self.root.addWidget(hint)

    def _center(self):
        s = QGuiApplication.primaryScreen()
        if s:
            g = s.geometry()
            self.move((g.width() - self.width()) // 2, (g.height() - self.height()) // 2)

    def _update_counter(self, actual_idx: int):
        self.state.current_index = actual_idx
        if self.state.wallpapers:
            self.lbl_count.setText(f"{actual_idx + 1} / {self.state.total_wallpapers}")

    def _start_loader(self):
        if not self.state.wallpapers: return
        self._loader = ThumbnailLoader(self.state.wallpapers)
        self._loader.loaded.connect(self._on_loaded)
        self._loader.start()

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
        k = event.key()
        mods = event.modifiers()

        if k == Qt.Key.Key_Tab:
            if mods & Qt.KeyboardModifier.ShiftModifier:
                self.carousel.go_prev()
            else:
                self.carousel.go_next()
        elif k == Qt.Key.Key_Right:
            self.carousel.go_next()
        elif k == Qt.Key.Key_Left:
            self.carousel.go_prev()
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.apply_current_wallpaper()
        elif k == Qt.Key.Key_F1:
            self.reload_cache()
        elif k == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        r = config.get("appearance", "win_radius")

        win_path = QPainterPath()
        win_path.addRoundedRect(0, 0, w, h, r, r)
        p.setClipPath(win_path)

        p.fillRect(self.rect(), QColor(*config.get("appearance", "window_bg_color")))

        hl = QRadialGradient(w * 0.15, 0, w * 0.85)
        hl.setColorAt(0, QColor(255, 255, 255, 120))
        hl.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillPath(win_path, QBrush(hl))

        p.setClipping(False)

        bw = config.get("appearance", "window_border_width")
        p.setPen(QPen(QColor(*config.get("appearance", "window_border_color")), bw))
        p.setBrush(Qt.BrushStyle.NoBrush)

        half = bw / 2.0
        p.drawRoundedRect(QRectF(half, half, w - bw, h - bw), r, r)

    def closeEvent(self, event):
        if self._loader and self._loader.isRunning():
            self._loader.is_cancelled = True
            self._loader.quit()
            self._loader.wait(500)
        super().closeEvent(event)
        QApplication.instance().quit()
