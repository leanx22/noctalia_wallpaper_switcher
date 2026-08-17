from PyQt6.QtWidgets import QHBoxLayout, QLabel
from .base import BaseModule

class ControlsModule(BaseModule):
    def __init__(self, ctx: dict):
        super().__init__(ctx)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        
        border_col = self.ctx.get("border_color", "#ffffff")
        primary_font = self.ctx.get("primary_font", "monospace")
        
        hint_text = "  Nav  ·  󰌑 Apply  ·  󱊷 Close  ·  F1 Reload"
        hint = QLabel(hint_text)
        hint.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 13px; font-weight: bold; background: transparent; border: none;")
        layout.addWidget(hint)
