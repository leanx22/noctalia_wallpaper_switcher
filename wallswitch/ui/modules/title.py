from PyQt6.QtWidgets import QHBoxLayout, QLabel
from .base import BaseModule

class TitleModule(BaseModule):
    def __init__(self, ctx: dict):
        super().__init__(ctx)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        layout.setSpacing(10)
        
        border_col = self.ctx.get("border_color", "#ffffff")
        primary_font = self.ctx.get("primary_font", "monospace")
        
        ico = QLabel("")
        ico.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 22px; font-weight: bold; background: transparent; border: none;")
        ttl = QLabel("WallSwitch")
        ttl.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 16px; font-weight: bold; background: transparent; border: none;")
        
        layout.addWidget(ico)
        layout.addWidget(ttl)
