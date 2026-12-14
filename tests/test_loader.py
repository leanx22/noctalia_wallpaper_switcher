import unittest

import tests  # noqa: F401
from PyQt6.QtGui import QColor, QImage

from tests import WALL_DIR
from tests.helpers import app, clear_walls, make_image, wait_until


class LoaderTests(unittest.TestCase):
    def test_loader_emits_qimage_not_qpixmap(self):
        app()
        clear_walls()
        paths = [str(make_image(WALL_DIR / f"{n}.png", c)) for n, c in
                 [("a", "#ff0000"), ("b", "#00ff00"), ("c", "#0000ff")]]
        from wallswitch.core.loader import ThumbnailLoader
        got = []
        loader = ThumbnailLoader(paths)
        loader.loaded.connect(lambda i, img, col: got.append((i, img, col)))
        loader.start()
        loader.set_center_index(0)
        try:
            self.assertTrue(wait_until(lambda: len(got) == 3))
        finally:
            loader.requestInterruption()
            loader.wait(2000)
        for _, img, col in got:
            self.assertIsInstance(img, QImage)
            self.assertFalse(img.isNull())
            self.assertIsInstance(col, QColor)


if __name__ == "__main__":
    unittest.main()
