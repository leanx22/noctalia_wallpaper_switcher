"""Isolated test environment: must run before any `wallswitch` import."""
import os
import pathlib
import tempfile

_HOME = pathlib.Path(tempfile.mkdtemp(prefix="wallswitch-test-home-"))
os.environ["HOME"] = str(_HOME)
os.environ["QT_QPA_PLATFORM"] = "offscreen"

WALL_DIR = _HOME / "walls"
WALL_DIR.mkdir()

CFG_DIR = _HOME / ".config" / "wallpaper-switcher"
CFG_DIR.mkdir(parents=True)
(CFG_DIR / "config.toml").write_text(
    '[appearance]\nlayout = "carousel"\nmodules = ["title", "stats", "index"]\n'
    f'[system]\nwallpaper_dir_override = "{WALL_DIR}"\napply_command = ["true"]\n'
)
