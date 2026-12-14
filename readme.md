# WallSwitch

![WallSwitch Demo](assets/demo.gif)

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
- **Arrow Keys / Tab / Shift+Tab (Nav)**: Navigate through the available wallpapers in the active layout.
- **Enter (Apply)**: Apply the selected wallpaper and close the selector.
- **F1 (Reload)**: Rescan the wallpaper directory, keep your selection and generate thumbnails only for new or modified files.
- **Escape (Close)**: Close the application without making changes.

## Configuration
Upon its first run, WallSwitch generates a default configuration file at `~/.config/wallpaper-switcher/config.toml`. 

Here is an example of the available settings you can tweak to change layouts, appearance, and system paths:

```toml
[appearance]
# Available layouts: "carousel", "grid", "coverflow", "sidebar"
layout = "grid"

# UI Modules (Order matters)
# Built-in modules: "title", "controls", "stats", "index"
modules = ["title", "controls", "stats", "index"]

# Thumbnail cache dimensions
cache_thumb_w = 400
cache_thumb_h = 225

[system]
# Directory containing your wallpapers
# If left empty, it will read from Noctalia's config or default to ~/Imágenes/Wallpapers
wallpaper_dir_override = ""

# Command executed when a wallpaper is applied. {path} is the absolute path of the chosen image.
apply_command = ["qs", "-c", "noctalia-shell", "ipc", "call", "wallpaper", "set", "{path}", "all"]

# Threads used to generate thumbnails (only matters when the cache is cold). 1 = sequential.
loader_threads = 4

# After the visible thumbnails, keep generating the rest of the folder to disk in the background.
precache_thumbnails = true
```

## Custom Layouts
WallSwitch supports a modular architecture for the community to create and share their own gallery layouts. 

To create a custom layout:
1. Create a `.py` file inside `~/.config/wallpaper-switcher/layouts/` (e.g., `mylayout.py`).
2. Inside the file, create a class that inherits from `BaseLayout` and implement the required methods.
3. Update your `config.toml` to set `layout = "mylayout"`.

Here is a minimal boilerplate for a custom layout:

```python
from PyQt6.QtCore import Qt, QPropertyAnimation, pyqtProperty
from PyQt6.QtGui import QPainter
from wallswitch.ui.layouts.base import BaseLayout

class MyLayout(BaseLayout):
    def __init__(self, items):
        super().__init__(items)
        self.setFixedSize(600, 200) # Define layout dimensions
        self._offset = 0.0
        
        # Optional: Add animation for transitions
        self.anim = QPropertyAnimation(self, b"offset")
        self.anim.setDuration(300)

    # 1. Synchronization (Required):
    # Called by the engine on startup to focus the active wallpaper
    def set_initial_index(self, index: int):
        self.target_idx = index
        self._offset = float(index)

    # Property for animation updates
    @pyqtProperty(float)
    def offset(self): return self._offset
    
    @offset.setter
    def offset(self, val):
        self._offset = val
        self.update() # Trigger repaint

    # 2. Input Handling (Required):
    # Respond to keyboard inputs to move selection.
    # `self.tab_delta(event)` returns +1 for Tab, -1 for Shift+Tab and 0 otherwise.
    def handle_key(self, event) -> bool:
        if (d := self.tab_delta(event)):
            self.target_idx += d
        elif event.key() == Qt.Key.Key_Right:
            self.target_idx += 1
        elif event.key() == Qt.Key.Key_Left:
            self.target_idx -= 1
        else:
            return False # Ignored key
            
        self.idx_changed.emit(self.get_real_idx()) # Notify the core
        
        # Animate the transition
        self.anim.stop()
        self.anim.setEndValue(float(self.target_idx))
        self.anim.start()
        return True

    # 3. Auxiliary UI Setup (Optional):
    # Override this to True if your layout is tall/narrow and requires
    # the auxiliary UI (title, stats, hints) to be stacked vertically.
    @property
    def prefers_vertical_ui(self) -> bool:
        return False

    # 4. Rendering (Required):
    # Paint your layout using QPainter
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing)
        # Access the items via self.items and paint them based on self._offset!
```

## Custom Modules
Just like layouts, the bottom bar (Row 2) is entirely modular! You can create custom UI blocks (like a clock, a visualizer, or custom text) and arrange them in any order.

1. Create a `.py` file inside `~/.config/wallpaper-switcher/modules/` (e.g., `mymodule.py`).
2. Inside the file, create a class that inherits from `BaseModule`.
3. In your `config.toml`, define the `modules` array in the `[appearance]` block to dictate their order:
```toml
[appearance]
modules = ["title", "mymodule", "stats", "index"]
```

Here is a boilerplate for a custom module:

```python
from PyQt6.QtWidgets import QHBoxLayout, QLabel
from wallswitch.ui.modules.base import BaseModule

class MyModule(BaseModule):
    # Note: Context dict contains 'state', 'border_color', 'primary_font', etc.
    def __init__(self, ctx: dict):
        super().__init__(ctx)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        
        self.label = QLabel("Hello World!")
        
        border_col = self.ctx.get("border_color", "#ffffff")
        self.label.setStyleSheet(f"color: {border_col}; font-weight: bold;")
        
        layout.addWidget(self.label)

    # Optional: Update when the user changes wallpaper selection
    def on_index_changed(self, idx: int):
        pass
        
    # Optional: Update every second with system stats.
    # `ram_mb` is just the number (e.g. "82.6"), without the unit.
    def on_stats_updated(self, ram_mb: str, cache_count: int):
        pass

    # Optional: Called once when the switcher closes. The default implementation
    # already stops any QProcess that is a child of the module (e.g. a spawned
    # `cava`); override it only if you need extra cleanup.
    def on_close(self):
        super().on_close()
```

## Development
Run the test suite (it uses a temporary `HOME`, so your real config and cache are never touched):
```bash
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -t . -v
```

Benchmark thumbnail generation with a cold cache (uses your wallpaper folder but an isolated temporary cache):
```bash
python3 scripts/bench_loader.py 4   # argument = number of loader threads
```
