from PyQt6.QtCore import Qt, QRectF, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QPainterPath
from wallswitch.config import config
from wallswitch.ui.layouts.base import BaseLayout

class CoverFlowLayout(BaseLayout):
    def __init__(self, items):
        super().__init__(items)
        self.thumb_w = 400
        self.thumb_h = 225
        self.setFixedSize(800, 320)
        
        self._offset = 0.0
        self.anim = QPropertyAnimation(self, b"offset")
        self.anim.setEasingCurve(QEasingCurve.Type.OutExpo)
        self.anim.setDuration(400)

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
        if (d := self.tab_delta(event)):
            self.target_idx += d
        elif k == Qt.Key.Key_Right:
            self.target_idx += 1
        elif k == Qt.Key.Key_Left:
            self.target_idx -= 1
        else:
            return False
            
        self.idx_changed.emit(self.get_real_idx())
        self.anim.stop()
        self.anim.setStartValue(self._offset)
        self.anim.setEndValue(float(self.target_idx))
        self.anim.start()
        return True

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        
        if not self.items: return
        n = len(self.items)
        
        cx = self.width() / 2
        cy = self.height() / 2
        
        indices = []
        for i in range(-3, 4):
            idx = int(self._offset) + i
            dist = abs(idx - self._offset)
            indices.append((idx, dist))
            
        # Draw from back to front
        indices.sort(key=lambda x: -x[1])
        
        font_families = config.get("appearance", "font_family")
        if font_families:
            primary_font = font_families.split(", ")[0]
        else:
            primary_font = "monospace"
            
        for idx, dist in indices:
            real_idx = idx % n
            item = self.items[real_idx]
            
            diff = idx - self._offset
            
            scale = max(0.5, 1.0 - abs(diff) * 0.2)
            x_shift = diff * 180
            
            w = self.thumb_w * scale
            h = self.thumb_h * scale
            
            x = cx + x_shift - w / 2
            y = cy - h / 2 - 20
            
            rect = QRectF(x, y, w, h)
            
            path = QPainterPath()
            path.addRoundedRect(rect, 8, 8)
            p.save()
            p.setClipPath(path)
            
            if item["pixmap"]:
                p.drawPixmap(rect.toRect(), item["pixmap"])
            else:
                p.fillRect(rect, QColor(50, 50, 50, 100))
                
            if abs(diff) > 0.01:
                dark_alpha = min(200, int(abs(diff) * 100))
                p.fillRect(rect, QColor(0, 0, 0, dark_alpha))
                
            p.restore()
                
            if idx == self.target_idx and dist < 0.1:
                p.setPen(QPen(item["color"], 4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(rect, 8, 8)
                
                font = QFont(primary_font, 12, QFont.Weight.Bold)
                p.setFont(font)
                p.setPen(QColor(255, 255, 255))
                p.drawText(QRectF(cx - 200, y + h + 15, 400, 30), Qt.AlignmentFlag.AlignCenter, item["name"])
