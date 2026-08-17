import os
import subprocess
from pathlib import Path
import json
from wallswitch.config import config

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".avif"}

def resolve_wallpaper_dir() -> str:
    override = config.get("system", "wallpaper_dir_override")
    if override:
        return os.path.expanduser(override)

    settings_path = Path.home() / ".config" / "quickshell" / "noctalia" / "settings.json"
    if settings_path.exists():
        try:
            with open(settings_path) as f:
                data = json.load(f)
            directory = data.get("wallpaper", {}).get("directory", "")
            if directory:
                return os.path.expanduser(directory)
        except Exception:
            pass
    return str(Path.home() / "Imágenes" / "wallpapers")

def get_current_wallpaper() -> str | None:
    path = Path.home() / ".cache" / "noctalia" / "wallpapers.json"
    if path.exists():
        try:
            with open(path) as f:
                data = json.load(f)
            walls = data.get("wallpapers", {})
            for mon, modes in walls.items():
                if "dark" in modes:
                    return modes["dark"]
                if "light" in modes:
                    return modes["light"]
        except:
            pass
    return None

def get_wallpapers(directory: str) -> list[str]:
    if not os.path.exists(directory):
        return []
    
    wallpapers = []
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                if entry.is_file() and os.path.splitext(entry.name)[1].lower() in SUPPORTED_FORMATS:
                    wallpapers.append(entry.path)
    except Exception as e:
        print(f"[ERROR] Error al escanear directorio {directory}: {e}")
        
    return sorted(wallpapers)

def apply_wallpaper(path: str):
    cmd_template = config.get("system", "apply_command")
    if not cmd_template:
        return
    
    cmd = [arg.replace("{path}", path) for arg in cmd_template]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[ERROR] No se pudo aplicar wallpaper: {e}")
