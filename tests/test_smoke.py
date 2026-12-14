import unittest

from tests import WALL_DIR
from tests.helpers import app, clear_walls, make_image


class Smoke(unittest.TestCase):
    def test_window_builds_with_wallpapers(self):
        app()
        clear_walls()
        make_image(WALL_DIR / "a.png")
        from wallswitch.ui.window import WallpaperSwitcher
        win = WallpaperSwitcher()
        self.assertEqual(len(win.state.wallpapers), 1)
        win.close()


if __name__ == "__main__":
    unittest.main()
