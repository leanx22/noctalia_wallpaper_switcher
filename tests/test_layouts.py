import unittest

import tests  # noqa: F401
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtTest import QTest

from tests import WALL_DIR
from tests.helpers import app, clear_walls, make_image


def key(k, mods=Qt.KeyboardModifier.NoModifier):
    return QKeyEvent(QEvent.Type.KeyPress, k, mods)


class TabNavigationTests(unittest.TestCase):
    def setUp(self):
        app()

    def test_tab_and_shift_tab_in_every_builtin_layout(self):
        from wallswitch.ui.layouts import CarouselLayout, CoverFlowLayout, GridLayout, SidebarLayout
        for cls in (CarouselLayout, CoverFlowLayout, GridLayout, SidebarLayout):
            with self.subTest(layout=cls.__name__):
                items = [{"path": f"/x/{i}.png", "name": str(i), "pixmap": None,
                          "color": None} for i in range(5)]
                layout = cls(items)
                layout.set_initial_index(2)
                self.assertTrue(layout.handle_key(key(Qt.Key.Key_Tab)))
                self.assertEqual(layout.get_real_idx(), 3)
                self.assertTrue(layout.handle_key(key(Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier)))
                self.assertEqual(layout.get_real_idx(), 2)
                self.assertTrue(layout.handle_key(key(Qt.Key.Key_Tab, Qt.KeyboardModifier.ShiftModifier)))
                self.assertEqual(layout.get_real_idx(), 1)

    def test_unrelated_key_is_not_consumed(self):
        from wallswitch.ui.layouts import CoverFlowLayout
        layout = CoverFlowLayout([{"path": "p", "name": "n", "pixmap": None, "color": None}])
        self.assertFalse(layout.handle_key(key(Qt.Key.Key_A)))

    def test_tab_reaches_layout_through_the_window(self):
        clear_walls()
        for n in "abc":
            make_image(WALL_DIR / f"{n}.png")
        from wallswitch.ui.window import WallpaperSwitcher
        win = WallpaperSwitcher()
        win.show()
        try:
            QTest.keyClick(win, Qt.Key.Key_Tab)
            self.assertEqual(win.carousel.get_real_idx(), 1)
            QTest.keyClick(win, Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier)
            self.assertEqual(win.carousel.get_real_idx(), 0)
        finally:
            win.close()
            clear_walls()


if __name__ == "__main__":
    unittest.main()
