import os
import unittest

import tests  # noqa: F401
from tests import WALL_DIR
from tests.helpers import app, clear_walls, make_image, wait_until


class ReloadTests(unittest.TestCase):
    def setUp(self):
        app()
        clear_walls()
        self.win = None

    def tearDown(self):
        if self.win:
            self.win.close()
        clear_walls()

    def _window(self, *names):
        for n in names:
            make_image(WALL_DIR / n)
        from wallswitch.ui.window import WallpaperSwitcher
        self.win = WallpaperSwitcher()
        return self.win

    def _assert_consistent(self, win):
        self.assertEqual(len(win.carousel.items), len(win.state.wallpapers))
        for item, path in zip(win.carousel.items, win.state.wallpapers):
            self.assertEqual(item["path"], path)

    def test_new_file_before_selection_keeps_selection_and_names(self):
        win = self._window("b.png", "c.png", "d.png")
        win.carousel.set_initial_index(1)
        win.carousel.idx_changed.emit(1)
        make_image(WALL_DIR / "a.png")  # sorts before the selection
        win.reload_cache()
        self._assert_consistent(win)
        self.assertEqual(len(win.carousel.items), 4)
        self.assertTrue(win.state.wallpapers[win.carousel.get_real_idx()].endswith("c.png"))

    def test_apply_uses_the_selected_wallpaper_after_reload(self):
        win = self._window("b.png", "c.png")
        win.carousel.set_initial_index(1)
        make_image(WALL_DIR / "a.png")
        win.reload_cache()
        applied = []
        import wallswitch.ui.window as w
        orig = w.apply_wallpaper
        w.apply_wallpaper = applied.append
        try:
            win.apply_current_wallpaper()
        finally:
            w.apply_wallpaper = orig
        self.assertEqual([os.path.basename(p) for p in applied], ["c.png"])

    def test_deleting_selected_wallpaper_keeps_a_valid_index(self):
        win = self._window("a.png", "b.png", "c.png")
        win.carousel.set_initial_index(2)
        (WALL_DIR / "c.png").unlink()
        win.reload_cache()
        self._assert_consistent(win)
        self.assertLess(win.carousel.get_real_idx(), 2)

    def test_emptying_the_directory_does_not_crash(self):
        win = self._window("a.png", "b.png")
        clear_walls()
        win.reload_cache()
        self.assertEqual(win.carousel.items, [])
        self.assertIsNone(win._loader)
        win._update_stats()

    def test_thumbnails_load_after_reload(self):
        win = self._window("a.png", "b.png")
        make_image(WALL_DIR / "c.png")
        win.reload_cache()
        self.assertTrue(wait_until(lambda: all(i["pixmap"] for i in win.carousel.items)))

    def test_modified_file_gets_a_fresh_thumbnail(self):
        win = self._window("a.png")
        self.assertTrue(wait_until(lambda: win.carousel.items[0]["pixmap"] is not None))
        old_key = win.carousel.items[0]["key"]
        make_image(WALL_DIR / "a.png", "#ff00ff", size=(80, 45))
        st = os.stat(WALL_DIR / "a.png")
        os.utime(WALL_DIR / "a.png", ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
        win.reload_cache()
        self.assertTrue(wait_until(
            lambda: win.carousel.items[0]["pixmap"] is not None
            and win.carousel.items[0]["key"] not in (None, old_key)))


if __name__ == "__main__":
    unittest.main()
