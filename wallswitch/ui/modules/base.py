from PyQt6.QtWidgets import QFrame

class BaseModule(QFrame):
    def __init__(self, ctx: dict):
        super().__init__()
        self.ctx = ctx
        self.setMinimumHeight(42)
        
        bg_op = self.ctx.get("bg_opacity", 0.5)
        border_col = self.ctx.get("border_color", "#ffffff")
        win_radius = self.ctx.get("win_radius", 24)
        radius = max(0, win_radius - 4)
        
        self.setStyleSheet(f"background-color: rgba(0, 0, 0, {bg_op}); border: 2px solid {border_col}; border-radius: {radius}px;")
        
    def on_index_changed(self, idx: int):
        """Called when the selected wallpaper changes."""
        pass
        
    def on_stats_updated(self, ram_mb: str, cache_count: int):
        """Called periodically with system/app statistics."""
        pass
