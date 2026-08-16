class AppState:
    def __init__(self):
        self.wallpapers: list[str] = []
        self.current_index: int = 0
        self.total_wallpapers: int = 0
