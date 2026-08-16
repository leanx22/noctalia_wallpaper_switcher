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

def get_wallpapers(directory: str) -> list[str]:
    base = Path(directory)
    if not base.exists():
        return []
    return sorted(
        str(f) for f in base.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
    )

def apply_wallpaper(path: str):
    cmd_template = config.get("system", "apply_command")
    if not cmd_template:
        return
    
    cmd = [arg.replace("{path}", path) for arg in cmd_template]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[ERROR] No se pudo aplicar wallpaper: {e}")
