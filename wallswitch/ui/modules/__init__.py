import functools
import importlib.util
from pathlib import Path

from .base import BaseModule
from .title import TitleModule
from .controls import ControlsModule
from .stats import StatsModule
from .index import IndexModule

@functools.cache
def load_custom_modules():
    custom_modules = {}
    custom_dir = Path.home() / ".config" / "wallpaper-switcher" / "modules"
    if not custom_dir.exists():
        return custom_modules
        
    for file in custom_dir.glob("*.py"):
        if file.stem == "__init__": continue
        try:
            spec = importlib.util.spec_from_file_location(file.stem, file)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for name in dir(mod):
                obj = getattr(mod, name)
                if isinstance(obj, type) and issubclass(obj, BaseModule) and obj is not BaseModule:
                    custom_modules[file.stem.lower()] = obj
                    break
        except Exception as e:
            print(f"[WARN] Error loading custom module {file.name}: {e}")
            
    return custom_modules

def get_module(name: str, ctx: dict) -> BaseModule | None:
    modules = {
        "title": TitleModule,
        "controls": ControlsModule,
        "stats": StatsModule,
        "index": IndexModule
    }
    cls = {**modules, **load_custom_modules()}.get(name.lower())
    if cls:
        return cls(ctx)
    return None
