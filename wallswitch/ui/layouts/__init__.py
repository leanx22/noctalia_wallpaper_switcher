import functools
import importlib.util
from pathlib import Path

from .base import BaseLayout
from .carousel import CarouselLayout
from .grid import GridLayout
from .coverflow import CoverFlowLayout
from .sidebar import SidebarLayout

@functools.cache
def load_custom_layouts():
    custom_layouts = {}
    custom_dir = Path.home() / ".config" / "wallpaper-switcher" / "layouts"
    if not custom_dir.exists():
        return custom_layouts
        
    for file in custom_dir.glob("*.py"):
        if file.stem == "__init__": continue
        try:
            spec = importlib.util.spec_from_file_location(file.stem, file)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for name in dir(mod):
                obj = getattr(mod, name)
                if isinstance(obj, type) and issubclass(obj, BaseLayout) and obj is not BaseLayout:
                    custom_layouts[file.stem.lower()] = obj
                    break
        except Exception as e:
            print(f"[WARN] Error loading custom layout {file.name}: {e}")
            
    return custom_layouts

def get_layout(name: str, items: list) -> BaseLayout:
    layouts = {
        "carousel": CarouselLayout,
        "grid": GridLayout,
        "coverflow": CoverFlowLayout,
        "sidebar": SidebarLayout
    }
    cls = {**layouts, **load_custom_layouts()}.get(name.lower(), CarouselLayout)
    return cls(items)
