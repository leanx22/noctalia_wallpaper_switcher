from PyQt6.QtCore import Qt, QRectF, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QPainterPath, QFontMetrics
from wallswitch.config import config
from wallswitch.ui.layouts.base import BaseLayout

class SidebarLayout(BaseLayout):
    def __init__(self, items):
        super().__init__(items)
        self.thumb_w = 200
        self.thumb_h = 112
        self.spacing = 15
        
        self.setFixedSize(self.thumb_w + 40, 5 * (self.thumb_h + self.spacing))
        
        self._offset = 0.0
        self.anim = QPropertyAnimation(self, b"offset")
        self.anim.setEasingCurve(QEasingCurve.Type.OutExpo)
        self.anim.setDuration(300)

    def set_initial_index(self, index: int):
        self.target_idx = index
        self._offset = float(index)

    @pyqtProperty(float)
    def offset(self):
        return self._offset

    @offset.setter
    def offset(self, val):
        self._offset = val
        self.update()

    def handle_key(self, event) -> bool:
        k = event.key()
        mods = event.modifiers()
        
        if (d := self.tab_delta(event)):
            self.target_idx += d
        elif k == Qt.Key.Key_Down:
            self.target_idx += 1
        elif k == Qt.Key.Key_Up:
            self.target_idx -= 1
        else:
            return False
            
        self.idx_changed.emit(self.get_real_idx())
        
        self.anim.stop()
        self.anim.setStartValue(self._offset)
        self.anim.setEndValue(float(self.target_idx))
        self.anim.start()
        return True

    @property
    def prefers_vertical_ui(self) -> bool:
        return True

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        
        if not self.items: return
        n = len(self.items)
        
        cy = self.height() / 2
        
        font_families = config.get("appearance", "font_family")
        primary_font = font_families.split(", ")[0] if font_families else "monospace"
            
        for i in range(-3, 4):
            idx = int(self._offset) + i
            real_idx = idx % n
            item = self.items[real_idx]
            
            diff = idx - self._offset
            y_shift = diff * (self.thumb_h + self.spacing)
            
            x = 20
            y = cy + y_shift - self.thumb_h / 2
            
            rect = QRectF(x, y, self.thumb_w, self.thumb_h)
            
            path = QPainterPath()
            path.addRoundedRect(rect, 8, 8)
            p.save()
            p.setClipPath(path)
            
            if item["pixmap"]:
                p.drawPixmap(rect.toRect(), item["pixmap"])
            else:
                p.fillRect(rect, QColor(50, 50, 50, 100))
                
            if idx == self.target_idx:
                bg_rect = QRectF(rect.x(), rect.bottom() - 30, self.thumb_w, 30)
                p.fillRect(bg_rect, QColor(0, 0, 0, 200))
                
                font = QFont(primary_font, 11, QFont.Weight.Bold)
                p.setFont(font)
                fm = QFontMetrics(font)
                label = fm.elidedText(item["name"], Qt.TextElideMode.ElideRight, int(self.thumb_w - 16))
                
                p.setPen(QColor(255, 255, 255))
                p.drawText(bg_rect, Qt.AlignmentFlag.AlignCenter, label)
                
            p.restore()
            
            if idx == self.target_idx:
                p.setPen(QPen(item["color"], 4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(rect, 8, 8)
