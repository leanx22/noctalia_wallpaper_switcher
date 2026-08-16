import os
import sys
from pathlib import Path
import tomllib

DEFAULT_TOML = """[appearance]
# Window
window_bg_color = [255, 255, 255, 45]
window_border_color = [255, 255, 255, 255]
window_border_width = 4.5
win_radius = 16
padding = 26

# Text colors
text_title_color = [30, 30, 30, 240]
text_count_color = [60, 60, 60, 220]
text_hint_color = [50, 50, 50, 180]
text_names_color = [20, 20, 20, 240]

# Cards
card_bg_color = [240, 240, 240, 100]
card_border_color = [255, 255, 255, 100]
thumb_w = 272
thumb_h = 153
thumb_radius = 12
thumb_spacing = 16
visible_thumbs = 5
label_h = 28
spacing_header_carousel = 10

# Fonts
font_family = "Cascadia Code NF, CaskaydiaCove Nerd Font, monospace"
size_header_icon = 22
size_header_title = 13
size_header_count = 11
size_hint_text = 13
size_card_loader = 46
size_card_label = 9

[system]
# Directory to scan for wallpapers. If empty, tries to find noctalia settings or defaults to ~/Imágenes/wallpapers
wallpaper_dir_override = "/home/lean/Imágenes/Wallpapers"
# Command to execute when a wallpaper is selected. Use {path} as placeholder.
apply_command = ["qs", "-c", "noctalia-shell", "ipc", "call", "wallpaper", "set", "{path}", "all"]
"""

class Config:
    def __init__(self):
        self.config_dir = Path.home() / ".config" / "wallpaper-switcher"
        self.config_file = self.config_dir / "config.toml"
        self.cache_dir = Path.home() / ".cache" / "wallpaper-switcher"
        self.thumbs_dir = self.cache_dir / "thumbs"
        self.colors_file = self.cache_dir / "colors.json"
        
        self.data = {}
        self._load_or_create()

    def _load_or_create(self):
        if not self.config_file.exists():
            try:
                self.config_dir.mkdir(parents=True, exist_ok=True)
                with open(self.config_file, "w", encoding="utf-8") as f:
                    f.write(DEFAULT_TOML)
            except Exception as e:
                print(f"[WARN] No se pudo crear config.toml: {e}", file=sys.stderr)
        
        self.data = tomllib.loads(DEFAULT_TOML)
        
        if self.config_file.exists():
            try:
                with open(self.config_file, "rb") as f:
                    user_data = tomllib.load(f)
                    for section, values in user_data.items():
                        if section in self.data and isinstance(self.data[section], dict):
                            self.data[section].update(values)
                        else:
                            self.data[section] = values
            except (PermissionError, tomllib.TOMLDecodeError) as e:
                print(f"[WARN] Falló la lectura de {self.config_file}: {e}. Usando valores por defecto.", file=sys.stderr)

    def get(self, section, key):
        return self.data.get(section, {}).get(key)
        
config = Config()
