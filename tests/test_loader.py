import unittest

import tests  # noqa: F401
from PyQt6.QtGui import QColor, QImage

from tests import WALL_DIR
from tests.helpers import app, clear_cache, clear_walls, make_image, wait_until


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


class CacheKeyTests(unittest.TestCase):
    def setUp(self):
        app()
        clear_walls()
        clear_cache()

    def test_thumb_key_changes_when_file_changes(self):
        import os
        from wallswitch.core.loader import thumb_key
        p = make_image(WALL_DIR / "a.png", "#ff0000")
        k1 = thumb_key(str(p), 400, 225)
        self.assertEqual(k1, thumb_key(str(p), 400, 225))
        self.assertNotEqual(k1, thumb_key(str(p), 200, 100))
        st = os.stat(p)
        os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
        self.assertNotEqual(k1, thumb_key(str(p), 400, 225))
        self.assertIsNone(thumb_key(str(WALL_DIR / "missing.png"), 400, 225))

    def test_prune_cache_removes_only_orphans(self):
        import json
        from wallswitch.config import config
        from wallswitch.core.loader import prune_cache, thumb_key
        p = make_image(WALL_DIR / "a.png")
        key = thumb_key(str(p), 400, 225)
        config.thumbs_dir.mkdir(parents=True, exist_ok=True)
        (config.thumbs_dir / f"{key}.jpg").write_bytes(b"x")
        (config.thumbs_dir / "orphan.jpg").write_bytes(b"x")
        config.colors_file.write_text(json.dumps({key: "#112233", "orphan": "#000000"}))
        self.assertEqual(prune_cache([str(p)], 400, 225), 1)
        self.assertTrue((config.thumbs_dir / f"{key}.jpg").exists())
        self.assertFalse((config.thumbs_dir / "orphan.jpg").exists())
        self.assertEqual(json.loads(config.colors_file.read_text()), {key: "#112233"})
