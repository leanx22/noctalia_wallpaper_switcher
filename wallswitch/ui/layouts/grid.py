from PyQt6.QtCore import Qt, QRectF, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QPainterPath, QFontMetrics
from wallswitch.config import config
from wallswitch.ui.layouts.base import BaseLayout

class GridLayout(BaseLayout):
    def __init__(self, items):
        super().__init__(items)
        self.cols = 4
        self.rows = 3
        
        self.thumb_w = 200
        self.thumb_h = 112
        self.spacing = 20
        
        self.grid_w = self.cols * self.thumb_w + (self.cols - 1) * self.spacing
        self.grid_h = self.rows * self.thumb_h + (self.rows - 1) * self.spacing
        
        # Add padding to allow the 1.15x scaled selected item to not clip
        self.padding_x = 15
        self.padding_y = 15
        self.setFixedSize(int(self.grid_w + self.padding_x * 2), int(self.grid_h + self.padding_y * 2))
        
        self._offset_y = 0.0
        self.anim = QPropertyAnimation(self, b"offset_y")
        self.anim.setEasingCurve(QEasingCurve.Type.OutExpo)
        self.anim.setDuration(350)

    def set_initial_index(self, index: int):
        self.target_idx = index
        target_row = index // self.cols
        self._offset_y = float((target_row - 1) * (self.thumb_h + self.spacing))

    @pyqtProperty(float)
    def offset_y(self):
        return self._offset_y

    @offset_y.setter
    def offset_y(self, val):
        self._offset_y = val
        self.update()

    def handle_key(self, event) -> bool:
        k = event.key()
        if (d := self.tab_delta(event)):
            self.target_idx += d
        elif k == Qt.Key.Key_Right:
            self.target_idx += 1
        elif k == Qt.Key.Key_Left:
            self.target_idx -= 1
        elif k == Qt.Key.Key_Down:
            self.target_idx += self.cols
        elif k == Qt.Key.Key_Up:
            self.target_idx -= self.cols
        else:
            return False
            
        self.idx_changed.emit(self.get_real_idx())
        
        target_row = self.target_idx // self.cols
        # Mantiene el foco siempre en la fila del medio (row 1 de 3)
        target_scroll = (target_row - 1) * (self.thumb_h + self.spacing)
        
        self.anim.stop()
        self.anim.setStartValue(self._offset_y)
        self.anim.setEndValue(float(target_scroll))
        self.anim.start()
        return True

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        
        if not self.items: return
        n = len(self.items)
        
        start_row = int(self._offset_y // (self.thumb_h + self.spacing)) - 1
        end_row = start_row + self.rows + 3
        
        font_families = config.get("appearance", "font_family")
        primary_font = font_families.split(", ")[0] if font_families else "monospace"
        
        def draw_item(idx, r, c, is_target):
            real_idx = idx % n
            item = self.items[real_idx]
            
            x = self.padding_x + c * (self.thumb_w + self.spacing)
            y = self.padding_y + r * (self.thumb_h + self.spacing) - self._offset_y
            
            scale = 1.15 if is_target else 1.0
            w = self.thumb_w * scale
            h = self.thumb_h * scale
            
            cx = x + self.thumb_w / 2
            cy = y + self.thumb_h / 2
            rect = QRectF(cx - w / 2, cy - h / 2, w, h)
            
            path = QPainterPath()
            path.addRoundedRect(rect, 8, 8)
            p.save()
            p.setClipPath(path)
            
            if item["pixmap"]:
                p.drawPixmap(rect.toRect(), item["pixmap"])
            else:
                p.fillRect(rect, QColor(50, 50, 50, 100))
                
            target_r = self.target_idx // self.cols
            if r != target_r:
                p.fillRect(rect, QColor(0, 0, 0, 150))
                
            if is_target:
                bg_rect = QRectF(rect.x(), rect.bottom() - 32, w, 32)
                p.fillRect(bg_rect, QColor(0, 0, 0, 200))
                
                font = QFont(primary_font, 11, QFont.Weight.Bold)
                p.setFont(font)
                fm = QFontMetrics(font)
                label = fm.elidedText(item["name"], Qt.TextElideMode.ElideRight, int(w - 16))
                p.setPen(QColor(255, 255, 255))
                p.drawText(bg_rect, Qt.AlignmentFlag.AlignCenter, label)
                
            p.restore()
            
            if is_target:
                p.setPen(QPen(item["color"], 4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(rect, 8, 8)
                
        # Draw all non-selected
        for r in range(start_row, end_row):
            for c in range(self.cols):
                idx = r * self.cols + c
                if idx != self.target_idx:
                    draw_item(idx, r, c, False)
                    
        # Draw selected on top
        tr = self.target_idx // self.cols
        tc = self.target_idx % self.cols
        draw_item(self.target_idx, tr, tc, True)
