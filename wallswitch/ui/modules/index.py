from PyQt6.QtWidgets import QHBoxLayout, QLabel
from .base import BaseModule

class IndexModule(BaseModule):
    def __init__(self, ctx: dict):
        super().__init__(ctx)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        
        border_col = self.ctx.get("border_color", "#ffffff")
        primary_font = self.ctx.get("primary_font", "monospace")
        
        state = self.ctx.get("state")
        total = state.total_wallpapers if state else 0
        current = (state.current_index + 1) if state and total > 0 else 0
        
        self.lbl_count = QLabel(f"{current} / {total}")
        self.lbl_count.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 15px; font-weight: bold; background: transparent; border: none;")
        layout.addWidget(self.lbl_count)

    def on_index_changed(self, idx: int):
        state = self.ctx.get("state")
        total = state.total_wallpapers if state else 0
        current = (idx + 1) if total > 0 else 0
        self.lbl_count.setText(f"{current} / {total}")
