from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, pyqtSignal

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
        
    @staticmethod
    def tab_delta(event) -> int:
        """-1 for Shift+Tab (Qt sends Key_Backtab), +1 for Tab, 0 otherwise."""
        k = event.key()
        if k == Qt.Key.Key_Backtab or (k == Qt.Key.Key_Tab and event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            return -1
        if k == Qt.Key.Key_Tab:
            return 1
        return 0

    def get_real_idx(self) -> int:
        if not self.items: return 0
        return self.target_idx % len(self.items)
