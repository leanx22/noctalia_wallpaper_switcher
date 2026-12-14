import os
import sys
import json
from pathlib import Path
import tomllib

def hex_to_rgb(hex_str, default=(255, 255, 255)):
    if not hex_str or not hex_str.startswith("#"): return default
    hex_str = hex_str.lstrip("#")
    try:
        return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))
    except:
        return default

def get_noctalia_colors():
    colors = {
        "mPrimary": "#63afe8",
        "mOnPrimary": "#181f24",
        "mSecondary": "#4d57e5",
        "mSurface": "#11111b",
        "mOnSurface": "#cdd6f4",
        "mSurfaceVariant": "#1e1e2e",
        "mOnSurfaceVariant": "#a6adc8",
        "mOutline": "#45475a"
    }
    path = Path.home() / ".config" / "noctalia" / "colors.json"
    if path.exists():
        try:
            with open(path, "r") as f:
                colors.update(json.load(f))
        except: pass
    return colors

def get_default_toml():
    colors = get_noctalia_colors()

    surf = hex_to_rgb(colors["mSurface"])
    on_surf = hex_to_rgb(colors["mOnSurface"])
    surf_var = hex_to_rgb(colors["mSurfaceVariant"])
    on_surf_var = hex_to_rgb(colors["mOnSurfaceVariant"])
    outline = hex_to_rgb(colors["mOutline"])

    return f"""[appearance]
# Window
window_bg_color = [{surf[0]}, {surf[1]}, {surf[2]}, 220]
window_border_color = [{outline[0]}, {outline[1]}, {outline[2]}, 150]
window_border_width = 1.5
win_radius = 24
padding = 26

# Text colors
text_title_color = [{on_surf[0]}, {on_surf[1]}, {on_surf[2]}, 255]
text_count_color = [{on_surf_var[0]}, {on_surf_var[1]}, {on_surf_var[2]}, 255]
text_hint_color = [{on_surf_var[0]}, {on_surf_var[1]}, {on_surf_var[2]}, 180]
text_names_color = [{on_surf[0]}, {on_surf[1]}, {on_surf[2]}, 255]

# Cards
card_bg_color = [{surf_var[0]}, {surf_var[1]}, {surf_var[2]}, 150]
card_border_color = [{outline[0]}, {outline[1]}, {outline[2]}, 100]

# Available layouts: carousel, grid, coverflow, sidebar
layout = "grid"
modules = ["title", "controls", "stats", "index"]
bg_opacity_row1 = 0.5
bg_opacity_row2 = 0.5
border_color_type = "secondary"
cache_thumb_w = 400
cache_thumb_h = 225
thumb_w = 272
thumb_h = 153
thumb_radius = 16
thumb_spacing = 16
visible_thumbs = 5
label_h = 28
spacing_header_carousel = 15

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
wallpaper_dir_override = ""
# Command to execute when a wallpaper is selected. Use {{path}} as placeholder.
apply_command = ["qs", "-c", "noctalia-shell", "ipc", "call", "wallpaper", "set", "{{path}}", "all"]
# Threads used to generate thumbnails (only matters when the cache is cold). 1 = sequential.
loader_threads = 4
# After the visible thumbnails, keep generating the rest of the folder to disk in the background.
precache_thumbnails = true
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
        default_toml_str = get_default_toml()
        if not self.config_file.exists():
            try:
                self.config_dir.mkdir(parents=True, exist_ok=True)
                with open(self.config_file, "w", encoding="utf-8") as f:
                    f.write(default_toml_str)
            except Exception as e:
                print(f"[WARN] No se pudo crear config.toml: {e}", file=sys.stderr)
        
        self.data = tomllib.loads(default_toml_str)
        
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

    def get(self, section, key, default=None):
        val = self.data.get(section, {}).get(key)
        return val if val is not None else default
        
config = Config()
