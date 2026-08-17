from PyQt6.QtWidgets import QWidget
from wallswitch.ui.layouts.base import BaseLayout
from PyQt6.QtCore import pyqtSignal, QPropertyAnimation, QEasingCurve, pyqtProperty, QRectF, Qt
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QPen, QBrush, QLinearGradient, QFont, QFontMetrics
from wallswitch.config import config

class CarouselLayout(BaseLayout):
    def __init__(self, items):
        super().__init__(items)
        self.items = items
        self.target_idx = 0
        self._visual_idx = 0.0

        self._anim = QPropertyAnimation(self, b"visual_idx")
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setDuration(280)

        self.thumb_h = config.get("appearance", "thumb_h")
        self.thumb_w = config.get("appearance", "thumb_w")
        self.thumb_spacing = config.get("appearance", "thumb_spacing")
        self.thumb_radius = config.get("appearance", "thumb_radius")
        self.label_h = config.get("appearance", "label_h")
        self.card_bg_color = config.get("appearance", "card_bg_color")
        self.card_border_color = config.get("appearance", "card_border_color")
        self.size_card_loader = config.get("appearance", "size_card_loader")
        self.size_card_label = config.get("appearance", "size_card_label")
        self.text_names_color = config.get("appearance", "text_names_color")
        self.text_count_color = config.get("appearance", "text_count_color")

        font_families = config.get("appearance", "font_family").split(", ")
        self.primary_font = font_families[0] if font_families else "monospace"
        self.fallback_font = font_families[1] if len(font_families) > 1 else None

        visible_thumbs = config.get("appearance", "visible_thumbs")
        n_vis = min(visible_thumbs, max(1, len(items)))
        carousel_w = n_vis * (self.thumb_w + self.thumb_spacing) - self.thumb_spacing
        self.setFixedSize(int(carousel_w), int(self.thumb_h + self.label_h + 50))

    def set_initial_index(self, index: int):
        self.target_idx = index
        self._visual_idx = float(index)

    @pyqtProperty(float)
    def visual_idx(self): return self._visual_idx

    @visual_idx.setter
    def visual_idx(self, val):
        self._visual_idx = val
        self.update()


    def handle_key(self, event) -> bool:
        k = event.key()
        mods = event.modifiers()
        
        if k == Qt.Key.Key_Tab:
            if mods & Qt.KeyboardModifier.ShiftModifier:
                self.target_idx -= 1
            else:
                self.target_idx += 1
        elif k == Qt.Key.Key_Right:
            self.target_idx += 1
        elif k == Qt.Key.Key_Left:
            self.target_idx -= 1
        else:
            return False
            
        self._animate_to()
        return True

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

            dx = (i - self._visual_idx) * (self.thumb_w + self.thumb_spacing)
            x = cx + dx - self.thumb_w / 2
            y = cy - self.thumb_h / 2

            dist = abs(i - self._visual_idx)
            sel_factor = max(0.0, 1.0 - dist)

            self._draw_card(p, x, y, item, sel_factor)

    def _draw_card(self, p, x, y, item, sel_factor):
        y -= 4 * sel_factor
        img_rect = QRectF(x, y, self.thumb_w, self.thumb_h)

        if sel_factor > 0:
            glow_c = QColor(item["color"])
            for spread, alpha_m in [(12, 0.1), (8, 0.2), (4, 0.4)]:
                gc = QColor(glow_c)
                gc.setAlpha(int(255 * alpha_m * sel_factor))
                p.setPen(QPen(gc, spread))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(
                    img_rect.adjusted(-spread/2, -spread/2, spread/2, spread/2),
                    self.thumb_radius + spread/2, self.thumb_radius + spread/2
                )

        clip = QPainterPath()
        clip.addRoundedRect(img_rect, self.thumb_radius, self.thumb_radius)
        p.save()
        p.setClipPath(clip)

        if item["pixmap"]:
            p.drawPixmap(img_rect.toRect(), item["pixmap"])
            vig = QLinearGradient(x, y + self.thumb_h * 0.55, x, y + self.thumb_h)
            vig.setColorAt(0, QColor(255, 255, 255, 0))
            vig.setColorAt(1, QColor(255, 255, 255, 60))
            p.fillRect(img_rect, QBrush(vig))
        else:
            p.fillRect(img_rect, QColor(*self.card_bg_color))
            p.setPen(QColor(180, 180, 180))
            font = QFont(self.primary_font, self.size_card_loader)
            if self.fallback_font: font.insertSubstitution(self.primary_font, self.fallback_font)
            p.setFont(font)
            p.drawText(img_rect, Qt.AlignmentFlag.AlignCenter, "")
        p.restore()

        bw = 1.5 + (3.5 * sel_factor)
        bc = QColor(item["color"]) if sel_factor > 0.1 else QColor(*self.card_border_color)

        p.setPen(QPen(bc, bw))
        p.setBrush(Qt.BrushStyle.NoBrush)

        border_rect = img_rect.adjusted(-bw/2, -bw/2, bw/2, bw/2)
        p.drawRoundedRect(border_rect, self.thumb_radius + bw/2, self.thumb_radius + bw/2)

        text_color = QColor(*self.text_names_color) if sel_factor > 0.5 else QColor(*self.text_count_color)
        p.setPen(text_color)

        font = QFont(self.primary_font, self.size_card_label)
        if self.fallback_font: font.insertSubstitution(self.primary_font, self.fallback_font)
        font.setWeight(QFont.Weight.Bold if sel_factor > 0.5 else QFont.Weight.Medium)
        p.setFont(font)

        fm = QFontMetrics(font)
        label = fm.elidedText(item["name"], Qt.TextElideMode.ElideRight, int(self.thumb_w - 8))
        text_rect = QRectF(x, y + self.thumb_h + 10, self.thumb_w, self.label_h)
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignTop, label)
