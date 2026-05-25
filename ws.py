#!/usr/bin/env python3
"""
╭─────────────────────────────────────────────────────────╮
│   Wallpaper Switcher — Noctalia Shell + Niri            │
│   Theme: Infinite Glassmorphism + Cached Nerd Fonts     │
│                                                         │
│   Tab / Shift+Tab  →  Navegar                           │
│   ← →              →  Navegar                           │
│   Enter            →  Aplicar wallpaper                 │
│   F1               →  Forzar recarga de caché           │
│   Esc              →  Cancelar                          │
╰─────────────────────────────────────────────────────────╯
"""

import sys
import os
import subprocess
import json
import hashlib
import shutil
from pathlib import Path

from PyQt6.QtCore import QTimer, QRectF, Qt, QPropertyAnimation, QEasingCurve, pyqtSignal, QThread, pyqtProperty
from PyQt6.QtWidgets import QApplication, QWidget, QHBoxLayout, QLabel, QVBoxLayout
from PyQt6.QtGui import QPixmap, QColor, QPainter, QPainterPath, QPen, QBrush, QFont, QKeyEvent, QLinearGradient, QRadialGradient, QGuiApplication, QFontMetrics, QIcon, QImage

# ══════════════════════════════════════════════════════════════
#  COLOR CONFIGURATION (RGB, Alpha)
# ══════════════════════════════════════════════════════════════

WINDOW_BG_COLOR     = (255, 255, 255, 45)
WINDOW_BORDER_COLOR = (255, 255, 255, 255)

TEXT_TITLE_COLOR    = (30, 30, 30, 240)
TEXT_COUNT_COLOR    = (60, 60, 60, 220)
TEXT_HINT_COLOR     = (50, 50, 50, 180)
TEXT_NAMES_COLOR    = (20, 20, 20, 240)

CARD_BG_COLOR      = (240, 240, 240, 100)
CARD_BORDER_COLOR  = (255, 255, 255, 100)

# ══════════════════════════════════════════════════════════════
#  FONT SIZES & TYPOGRAPHY
# ══════════════════════════════════════════════════════════════

FONT_FAMILY = "Cascadia Code NF, CaskaydiaCove Nerd Font, monospace"

SIZE_HEADER_ICON  = 22
SIZE_HEADER_TITLE = 13
SIZE_HEADER_COUNT = 11
SIZE_HINT_TEXT    = 13
SIZE_CARD_LOADER  = 46
SIZE_CARD_LABEL   = 9

# ══════════════════════════════════════════════════════════════
#  GENERAL CONFIGURATION
# ══════════════════════════════════════════════════════════════

WALLPAPER_DIR_OVERRIDE = "/home/lean/Imágenes/Wallpapers"
SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".avif"}

THUMB_W        = 272
THUMB_H        = 153
THUMB_RADIUS   = 12
THUMB_SPACING  = 16
VISIBLE_THUMBS = 5
LABEL_H        = 28
PADDING        = 26
WIN_RADIUS     = 16

# Grosor del borde principal de la app
WINDOW_BORDER_WIDTH = 4.5

# Espacio entre el título y las tarjetas
SPACING_HEADER_CAROUSEL = 10

# Paths de Caché
CACHE_DIR   = Path.home() / ".cache" / "wallpaper-switcher"
THUMBS_DIR  = CACHE_DIR / "thumbs"
COLORS_FILE = CACHE_DIR / "colors.json"


def resolve_wallpaper_dir() -> str:
    if WALLPAPER_DIR_OVERRIDE:
        return os.path.expanduser(WALLPAPER_DIR_OVERRIDE)

    settings_path = Path.home() / ".config" / "quickshell" / "noctalia" / "settings.json"
    if settings_path.exists():
        try:
            with open(settings_path) as f:
                data = json.load(f)
            directory = data.get("wallpaper", {}).get("directory", "")
            if directory:
                return os.path.expanduser(directory)
        except Exception:
            pass
    return str(Path.home() / "Imágenes" / "wallpapers")


class ThumbnailLoader(QThread):
    loaded = pyqtSignal(int, QPixmap, QColor)

    def __init__(self, paths: list[str]):
        super().__init__()
        self.paths = paths
        self.is_cancelled = False

    def run(self):
        n = len(self.paths)
        if n == 0: return

        # Creamos los directorios de caché si no existen
        THUMBS_DIR.mkdir(parents=True, exist_ok=True)

        colors_cache = {}
        if COLORS_FILE.exists():
            try:
                with open(COLORS_FILE, "r") as f:
                    colors_cache = json.load(f)
            except Exception:
                pass

        load_order = [0]
        left, right = 1, n - 1
        while left <= right:
            load_order.append(left)
            if left != right:
                load_order.append(right)
            left += 1
            right -= 1

        cache_updated = False

        for idx in load_order:
            if self.is_cancelled: return

            path_str = str(self.paths[idx])
            path_hash = hashlib.md5(path_str.encode()).hexdigest()
            thumb_path = THUMBS_DIR / f"{path_hash}.png"

            try:
                # 1. Intentamos leer desde la caché
                if thumb_path.exists() and path_str in colors_cache:
                    cached_img = QImage(str(thumb_path))
                    color_hex = colors_cache[path_str]
                    self.loaded.emit(idx, QPixmap.fromImage(cached_img), QColor(color_hex))
                    continue

                # 2. Si no está en caché, generamos desde cero
                img = QImage(path_str)
                if img.isNull(): continue

                avg_color = img.scaled(1, 1).pixelColor(0, 0)
                scaled = img.scaled(
                    THUMB_W, THUMB_H,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )

                ox = max(0, (scaled.width()  - THUMB_W) // 2)
                oy = max(0, (scaled.height() - THUMB_H) // 2)
                if ox or oy:
                    scaled = scaled.copy(ox, oy, THUMB_W, THUMB_H)

                # Guardamos en caché
                scaled.save(str(thumb_path))
                colors_cache[path_str] = avg_color.name()
                cache_updated = True

                self.loaded.emit(idx, QPixmap.fromImage(scaled), avg_color)
            except Exception:
                pass

        # Al finalizar, si calculamos algo nuevo, actualizamos el JSON de colores
        if cache_updated and not self.is_cancelled:
            try:
                with open(COLORS_FILE, "w") as f:
                    json.dump(colors_cache, f)
            except Exception:
                pass


class InfiniteCarousel(QWidget):
    idx_changed = pyqtSignal(int)

    def __init__(self, items):
        super().__init__()
        self.items = items
        self.target_idx = 0
        self._visual_idx = 0.0

        self._anim = QPropertyAnimation(self, b"visual_idx")
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setDuration(280)

        self.setFixedHeight(THUMB_H + LABEL_H + 50)

    @pyqtProperty(float)
    def visual_idx(self): return self._visual_idx

    @visual_idx.setter
    def visual_idx(self, val):
        self._visual_idx = val
        self.update()

    def go_next(self):
        self.target_idx += 1
        self._animate_to()

    def go_prev(self):
        self.target_idx -= 1
        self._animate_to()

    def _animate_to(self):
        self._anim.stop()
        self._anim.setStartValue(self._visual_idx)
        self._anim.setEndValue(self.target_idx)
        self._anim.start()

        real_idx = self.target_idx % len(self.items)
        self.idx_changed.emit(real_idx)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)

        n = len(self.items)
        if n == 0: return

        cx = self.width() / 2
        cy = self.height() / 2 - 10

        center_i = int(round(self._visual_idx))
        indices_to_draw = range(center_i - 3, center_i + 4)
        sorted_indices = sorted(indices_to_draw, key=lambda i: abs(i - self._visual_idx), reverse=True)

        for i in sorted_indices:
            actual_idx = i % n
            item = self.items[actual_idx]

            dx = (i - self._visual_idx) * (THUMB_W + THUMB_SPACING)
            x = cx + dx - THUMB_W / 2
            y = cy - THUMB_H / 2

            dist = abs(i - self._visual_idx)
            sel_factor = max(0.0, 1.0 - dist)

            self._draw_card(p, x, y, item, sel_factor)

    def _draw_card(self, p, x, y, item, sel_factor):
        y -= 4 * sel_factor
        img_rect = QRectF(x, y, THUMB_W, THUMB_H)

        if sel_factor > 0:
            glow_c = QColor(item["color"])
            for spread, alpha_m in [(12, 0.1), (8, 0.2), (4, 0.4)]:
                gc = QColor(glow_c)
                gc.setAlpha(int(255 * alpha_m * sel_factor))
                p.setPen(QPen(gc, spread))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(
                    img_rect.adjusted(-spread/2, -spread/2, spread/2, spread/2),
                    THUMB_RADIUS + spread/2, THUMB_RADIUS + spread/2
                )

        clip = QPainterPath()
        clip.addRoundedRect(img_rect, THUMB_RADIUS, THUMB_RADIUS)
        p.save()
        p.setClipPath(clip)

        if item["pixmap"]:
            p.drawPixmap(img_rect.toRect(), item["pixmap"])
            vig = QLinearGradient(x, y + THUMB_H * 0.55, x, y + THUMB_H)
            vig.setColorAt(0, QColor(255, 255, 255, 0))
            vig.setColorAt(1, QColor(255, 255, 255, 60))
            p.fillRect(img_rect, QBrush(vig))
        else:
            p.fillRect(img_rect, QColor(*CARD_BG_COLOR))
            p.setPen(QColor(180, 180, 180))
            nf_font = QFont("Cascadia Code NF", SIZE_CARD_LOADER)
            nf_font.insertSubstitution("Cascadia Code NF", "CaskaydiaCove Nerd Font")
            p.setFont(nf_font)
            p.drawText(img_rect, Qt.AlignmentFlag.AlignCenter, "")
        p.restore()

        bw = 1.5 + (3.5 * sel_factor)
        bc = QColor(item["color"]) if sel_factor > 0.1 else QColor(*CARD_BORDER_COLOR)

        p.setPen(QPen(bc, bw))
        p.setBrush(Qt.BrushStyle.NoBrush)

        border_rect = img_rect.adjusted(-bw/2, -bw/2, bw/2, bw/2)
        p.drawRoundedRect(border_rect, THUMB_RADIUS + bw/2, THUMB_RADIUS + bw/2)

        text_color = QColor(*TEXT_NAMES_COLOR) if sel_factor > 0.5 else QColor(*TEXT_COUNT_COLOR)
        p.setPen(text_color)

        font = QFont("Cascadia Code NF", SIZE_CARD_LABEL)
        font.insertSubstitution("Cascadia Code NF", "CaskaydiaCove Nerd Font")
        font.setWeight(QFont.Weight.Bold if sel_factor > 0.5 else QFont.Weight.Medium)
        p.setFont(font)

        fm = QFontMetrics(font)
        label = fm.elidedText(item["name"], Qt.TextElideMode.ElideRight, THUMB_W - 8)
        text_rect = QRectF(x, y + THUMB_H + 10, THUMB_W, LABEL_H)
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignTop, label)


class WallpaperSwitcher(QWidget):
    def __init__(self, wallpaper_dir: str):
        super().__init__()
        self.wallpaper_dir = wallpaper_dir
        self.wallpapers: list[str] = []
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
            Qt.WindowType.FramelessWindowHint  |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _load_list(self):
        base = Path(self.wallpaper_dir)
        if not base.exists(): return
        self.wallpapers = sorted(
            str(f) for f in base.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
        )

    def _build_ui(self):
        total_wps = len(self.wallpapers)
        items = [{"path": p, "name": Path(p).stem, "pixmap": None, "color": QColor(*CARD_BORDER_COLOR)} for p in self.wallpapers]

        n_vis = min(VISIBLE_THUMBS, max(1, total_wps))
        carousel_w = n_vis * (THUMB_W + THUMB_SPACING) - THUMB_SPACING
        win_w = carousel_w + PADDING * 2

        self.setFixedSize(win_w, THUMB_H + LABEL_H + PADDING*2 + 100)

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(PADDING, PADDING, PADDING, PADDING)
        self.root.setSpacing(0)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(10)

        ico = QLabel("")
        ico.setStyleSheet(f"font-family: {FONT_FAMILY}; font-size: {SIZE_HEADER_ICON}px; background: transparent; color: black;")

        ttl = QLabel("Wallpaper Switcher")
        c_ttl = QColor(*TEXT_TITLE_COLOR)
        ttl.setStyleSheet(f"color: rgba({c_ttl.red()}, {c_ttl.green()}, {c_ttl.blue()}, {c_ttl.alpha()}); font-size: {SIZE_HEADER_TITLE}px; font-weight: 700; font-family: {FONT_FAMILY}; background: transparent; letter-spacing: 0.3px;")

        self.lbl_count = QLabel(f"1 / {total_wps}" if total_wps else "0 / 0")
        c_cont = QColor(*TEXT_COUNT_COLOR)
        self.lbl_count.setStyleSheet(f"color: rgba({c_cont.red()}, {c_cont.green()}, {c_cont.blue()}, {c_cont.alpha()}); font-size: {SIZE_HEADER_COUNT}px; font-weight: 600; font-family: {FONT_FAMILY}; background: transparent;")

        hdr.addWidget(ico)
        hdr.addWidget(ttl)
        hdr.addStretch()
        hdr.addWidget(self.lbl_count)
        self.root.addLayout(hdr)

        self.root.addSpacing(SPACING_HEADER_CAROUSEL)

        # Carrusel
        self.carousel = InfiniteCarousel(items)
        self.carousel.setFixedWidth(carousel_w)
        self.carousel.idx_changed.connect(self._update_counter)
        self.root.addWidget(self.carousel, 0, Qt.AlignmentFlag.AlignHCenter)

        # Hint
        hint = QLabel("󰌑 / 󰘶+󰌑 ·   Navegar  ·  󰌑 Aplicar  ·  󱊷 Cancelar  ·  󱊣 F1 Recargar")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_hint = QColor(*TEXT_HINT_COLOR)
        hint.setStyleSheet(f"color: rgba({c_hint.red()}, {c_hint.green()}, {c_hint.blue()}, {c_hint.alpha()}); font-size: {SIZE_HINT_TEXT}px; font-weight: 600; font-family: {FONT_FAMILY}; letter-spacing: 0.5px; background: transparent;")
        self.root.addWidget(hint)

    def _center(self):
        s = QGuiApplication.primaryScreen()
        if s:
            g = s.geometry()
            self.move((g.width() - self.width()) // 2, (g.height() - self.height()) // 2)

    def _update_counter(self, actual_idx: int):
        if self.wallpapers:
            self.lbl_count.setText(f"{actual_idx + 1} / {len(self.wallpapers)}")

    def _start_loader(self):
        if not self.wallpapers: return
        self._loader = ThumbnailLoader(self.wallpapers)
        self._loader.loaded.connect(self._on_loaded)
        self._loader.start()

    def _on_loaded(self, idx: int, pix: QPixmap, color: QColor):
        if 0 <= idx < len(self.carousel.items):
            h, s, l, a = color.getHsl()
            color.setHsl(h, min(255, int(s * 1.5)), min(255, max(130, int(l * 1.1))), 255)

            self.carousel.items[idx]["pixmap"] = pix
            self.carousel.items[idx]["color"] = color
            self.carousel.update()

    def reload_cache(self):
        """Mata el hilo actual, borra la caché y vuelve a cargar de cero"""
        if self._loader and self._loader.isRunning():
            self._loader.is_cancelled = True
            self._loader.quit()
            self._loader.wait()

        if CACHE_DIR.exists():
            shutil.rmtree(CACHE_DIR, ignore_errors=True)

        for item in self.carousel.items:
            item["pixmap"] = None
            item["color"] = QColor(*CARD_BORDER_COLOR)

        self.carousel.update()

        self._load_list()
        self._start_loader()

    def apply_wallpaper(self):
        if not self.wallpapers: return
        real_idx = self.carousel.target_idx % len(self.wallpapers)
        path = self.wallpapers[real_idx]
        cmd = ["qs", "-c", "noctalia-shell", "ipc", "call", "wallpaper", "set", path, "all"]
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            print(f"[ERROR] {e}")
        self.close()

    def keyPressEvent(self, event: QKeyEvent):
        if not self.wallpapers: return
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
            self.apply_wallpaper()
        elif k == Qt.Key.Key_F1:
            self.reload_cache()
        elif k == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        w, h, r = self.width(), self.height(), WIN_RADIUS

        win_path = QPainterPath()
        win_path.addRoundedRect(0, 0, w, h, r, r)
        p.setClipPath(win_path)

        p.fillRect(self.rect(), QColor(*WINDOW_BG_COLOR))

        hl = QRadialGradient(w * 0.15, 0, w * 0.85)
        hl.setColorAt(0, QColor(255, 255, 255, 120))
        hl.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillPath(win_path, QBrush(hl))

        p.setClipping(False)

        # Borde principal (ahora usa la constante WINDOW_BORDER_WIDTH)
        bw = WINDOW_BORDER_WIDTH
        p.setPen(QPen(QColor(*WINDOW_BORDER_COLOR), bw))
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


def main():
    if os.environ.get("WAYLAND_DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM", "wayland")

    app = QApplication(sys.argv)
    app.setApplicationName("wallpaper-switcher")
    app.setQuitOnLastWindowClosed(True)

    app_font = QFont("Cascadia Code NF", 10)
    app_font.insertSubstitution("Cascadia Code NF", "CaskaydiaCove Nerd Font")
    app.setFont(app_font)

    app.setWindowIcon(QIcon.fromTheme("preferences-desktop-wallpaper", QIcon.fromTheme("image-x-generic")))

    wp_dir = resolve_wallpaper_dir()

    if not os.path.isdir(wp_dir):
        print(f"[ERROR] El directorio de wallpapers no existe: {wp_dir}")
        sys.exit(1)

    win = WallpaperSwitcher(wp_dir)
    win.show()
    win.raise_()
    win.activateWindow()
    win.setFocus()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
