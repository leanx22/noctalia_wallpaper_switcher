from PyQt6.QtWidgets import QHBoxLayout, QLabel
from .base import BaseModule

class StatsModule(BaseModule):
    def __init__(self, ctx: dict):
        super().__init__(ctx)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        
        border_col = self.ctx.get("border_color", "#ffffff")
        primary_font = self.ctx.get("primary_font", "monospace")
        
        self.lbl_stats = QLabel("󰘚 -- MB  ·   -- cache")
        self.lbl_stats.setStyleSheet(f"color: {border_col}; font-family: '{primary_font}'; font-size: 14px; font-weight: bold; background: transparent; border: none;")
        layout.addWidget(self.lbl_stats)

    def on_stats_updated(self, ram_mb: str, cache_count: int):
        self.lbl_stats.setText(f"󰘚 {ram_mb} MB  ·   {cache_count} cache")
