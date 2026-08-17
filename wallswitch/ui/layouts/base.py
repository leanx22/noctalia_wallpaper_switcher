from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import pyqtSignal

class BaseLayout(QWidget):
    idx_changed = pyqtSignal(int)
    
    def __init__(self, items):
        super().__init__()
        self.items = items
        self.target_idx = 0
        
    def set_initial_index(self, index: int):
        self.target_idx = index

    def handle_key(self, event) -> bool:
        """Return True if the key was consumed for navigation."""
        return False
        
    @property
    def prefers_vertical_ui(self) -> bool:
        return False
        
    def get_real_idx(self) -> int:
        if not self.items: return 0
        return self.target_idx % len(self.items)
