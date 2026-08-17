# WallSwitch

**Note:** This project is completely "vibecoded". It was built purely out of experimentation and visual enjoyment rather than following strict software design paradigms.

## Overview
WallSwitch is a lightweight, high-performance wallpaper selector written in Python using PyQt6. It is designed with native Wayland support and automatic Noctalia integration to dynamically adapt its color palette. It offers a smooth 60fps experience with multiple gallery layouts: grid, carousel, coverflow, and sidebar.

## Installation
Ensure you have Python 3.11 or higher installed.

1. Clone this repository.
2. Install the dependencies using the provided `requirements.txt`:
```bash
pip install -r requirements.txt
```

*(Note: Depending on your Linux distribution and Wayland compositor, you may need additional Qt-related system libraries).*

## Usage
To use WallSwitch effectively, you should map it to a keyboard shortcut in your window manager or compositor (e.g., Niri, Hyprland, Sway). 

For example, you can add a keybind in your compositor's configuration file to execute the `ws.py` wrapper script:
```bash
# Example command to bind to your shortcut
python /path/to/WallSwitch/ws.py
```

Once the UI is open, you can navigate it entirely using your keyboard:
- **Arrow Keys / Tab (Nav)**: Navigate through the available wallpapers in the active layout.
- **Enter (Apply)**: Apply the selected wallpaper and close the selector.
- **F1 (Reload)**: Reload the wallpaper directory and regenerate the thumbnail cache.
- **Escape (Close)**: Close the application without making changes.

## Configuration
Upon its first run, WallSwitch generates a default configuration file at `~/.config/wallpaper-switcher/config.toml`. 

Here is an example of the available settings you can tweak to change layouts, appearance, and system paths:

```toml
[appearance]
# Available layouts: "carousel", "grid", "coverflow", "sidebar"
layout = "grid"

# UI visibility options
show_title = true
show_controls = true
show_stats = true
show_index = true

# Thumbnail cache dimensions
cache_thumb_w = 400
cache_thumb_h = 225

[system]
# Directory containing your wallpapers
# If left empty, it will read from Noctalia's config or default to ~/Imágenes/Wallpapers
wallpaper_dir_override = "/home/lean/Imágenes/Wallpapers"

# Command executed when a wallpaper is applied. {{path}} is the absolute path of the chosen image.
apply_command = ["qs", "-c", "noctalia-shell", "ipc", "call", "wallpaper", "set", "{{path}}", "all"]
```
