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


class JobTests(unittest.TestCase):
    def setUp(self):
        app()
        clear_walls()
        clear_cache()
        from wallswitch.config import config
        config.thumbs_dir.mkdir(parents=True, exist_ok=True)
        self.thumbs = config.thumbs_dir

    def test_render_thumb_covers_and_crops_to_exact_size(self):
        from wallswitch.core.loader import render_thumb
        src = make_image(WALL_DIR / "wide.png", size=(800, 200))
        out = self.thumbs / "wide.jpg"
        img, color = render_thumb(str(src), out, 400, 225)
        self.assertEqual((img.width(), img.height()), (400, 225))
        self.assertTrue(out.exists())
        self.assertEqual(list(self.thumbs.glob("*.tmp")), [])
        self.assertIsInstance(color, QColor)

    def test_render_thumb_returns_none_for_garbage(self):
        from wallswitch.core.loader import render_thumb
        bad = WALL_DIR / "bad.png"
        bad.write_bytes(b"not an image")
        self.assertIsNone(render_thumb(str(bad), self.thumbs / "bad.jpg", 400, 225))
        self.assertFalse((self.thumbs / "bad.jpg").exists())

    def test_load_job_generates_then_reads_cache(self):
        from wallswitch.core.loader import load_job, thumb_key
        src = make_image(WALL_DIR / "a.png")
        key = thumb_key(str(src), 400, 225)
        img, color, is_new = load_job(str(src), key, None, 400, 225)
        self.assertTrue(is_new)
        img2, color2, is_new2 = load_job(str(src), key, color.name(), 400, 225)
        self.assertFalse(is_new2)
        self.assertFalse(img2.isNull())
        self.assertEqual(color2.name(), color.name())

    def test_prune_cache_removes_orphan_tmp_files(self):
        from wallswitch.core.loader import prune_cache
        (self.thumbs / "x.jpg.tmp").write_bytes(b"partial")
        prune_cache([], 400, 225)
        self.assertFalse((self.thumbs / "x.jpg.tmp").exists())


def make_many(n, size=(64, 36)):
    paths = []
    for i in range(n):
        color = f"#{(i * 37) % 256:02x}{(i * 91) % 256:02x}{(i * 17) % 256:02x}"
        paths.append(str(make_image(WALL_DIR / f"img{i:03d}.png", color, size)))
    return paths


class ParallelLoaderTests(unittest.TestCase):
    def setUp(self):
        app()
        clear_walls()
        clear_cache()
        self.loader = None

    def tearDown(self):
        if self.loader:
            self.loader.requestInterruption()
            self.loader.quit()
            self.loader.wait(3000)

    def _start(self, paths, workers, precache=False, center=0):
        from wallswitch.core.loader import ThumbnailLoader
        self.got = []
        self.loader = ThumbnailLoader(paths, workers=workers, precache=precache)
        self.loader.loaded.connect(lambda i, img, col: self.got.append(i))
        self.loader.start()
        self.loader.set_center_index(center)

    def test_emits_exactly_the_visible_window_once_each(self):
        paths = make_many(40)
        self._start(paths, workers=4)
        expected = set(range(0, 16)) | set(range(25, 40))
        self.assertTrue(wait_until(lambda: len(self.got) >= len(expected)))
        wait_until(lambda: False, timeout=0.3)  # let any duplicate show up
        self.assertEqual(sorted(self.got), sorted(expected))
        self.assertEqual(len(self.got), len(set(self.got)))

    def test_parallel_matches_sequential(self):
        paths = make_many(40)
        results = {}
        for workers in (1, 4):
            clear_cache()
            self._start(paths, workers=workers)
            self.assertTrue(wait_until(lambda: len(self.got) >= 31))
            wait_until(lambda: False, timeout=0.2)
            results[workers] = set(self.got)
            self.loader.requestInterruption()
            self.loader.wait(3000)
        self.assertEqual(results[1], results[4])

    def test_reprioritizes_when_center_moves(self):
        paths = make_many(60)
        self._start(paths, workers=2)
        self.assertTrue(wait_until(lambda: len(self.got) >= 1))
        self.loader.set_center_index(30)
        self.assertTrue(wait_until(lambda: 30 in self.got))
        mark = len(self.got)
        self.assertTrue(wait_until(lambda: len(self.got) >= mark + 5))
        window = {i % 60 for i in range(30 - 15, 30 + 16)}
        # Anything emitted after the center moved belongs to the new window (or was already decoding).
        late = self.got[self.got.index(30):]
        self.assertTrue(all(i in window for i in late), late)

    def test_stops_quickly_even_with_cold_cache(self):
        paths = make_many(12, size=(3000, 2000))
        self._start(paths, workers=4)
        wait_until(lambda: False, timeout=0.05)
        self.loader.requestInterruption()
        self.loader.quit()
        self.assertTrue(self.loader.wait(1500))

    def test_corrupt_image_is_skipped_without_blocking_others(self):
        paths = make_many(5)
        (WALL_DIR / "img002.png").write_bytes(b"not an image")
        self._start(paths, workers=3)
        self.assertTrue(wait_until(lambda: len(self.got) >= 4))
        wait_until(lambda: False, timeout=0.3)
        self.assertEqual(sorted(self.got), [0, 1, 3, 4])


class PrecacheTests(unittest.TestCase):
    def setUp(self):
        app()
        clear_walls()
        clear_cache()
        self.loader = None

    def tearDown(self):
        if self.loader:
            self.loader.requestInterruption()
            self.loader.quit()
            self.loader.wait(3000)

    def _start(self, paths, precache):
        from wallswitch.core.loader import ThumbnailLoader
        self.got = []
        self.loader = ThumbnailLoader(paths, workers=4, precache=precache)
        self.loader.loaded.connect(lambda i, img, col: self.got.append(i))
        self.loader.start()
        self.loader.set_center_index(0)

    def _jpgs(self, paths=None):
        """Thumbnail files on disk. With `paths`, only those belonging to them: workers of a loader
        stopped by an earlier test may still finish writing stray files for other keys."""
        from wallswitch.config import config
        from wallswitch.core.loader import thumb_key
        files = list(config.thumbs_dir.glob("*.jpg"))
        if paths is None:
            return files
        keys = {thumb_key(p, 400, 225) for p in paths}
        return [f for f in files if f.stem in keys]

    def test_precache_writes_whole_folder_but_emits_only_visible(self):
        import json
        from wallswitch.config import config
        paths = make_many(40)
        self._start(paths, precache=True)
        self.assertTrue(wait_until(lambda: len(self._jpgs(paths)) == 40, timeout=15))
        from wallswitch.core.loader import thumb_key
        keys = {thumb_key(p, 400, 225) for p in paths}

        def colors_saved():
            try:
                return keys <= set(json.loads(config.colors_file.read_text()))
            except (OSError, ValueError):
                return False
        self.assertTrue(wait_until(colors_saved, timeout=5))
        self.assertEqual(len(self.got), 31)

    def test_without_precache_only_visible_window_is_generated(self):
        paths = make_many(40)
        self._start(paths, precache=False)
        self.assertTrue(wait_until(lambda: len(self.got) >= 31))
        wait_until(lambda: False, timeout=0.4)
        self.assertEqual(len(self._jpgs(paths)), 31)

    def test_warm_cache_run_does_not_rewrite_thumbnails(self):
        paths = make_many(40)
        self._start(paths, precache=True)
        self.assertTrue(wait_until(lambda: len(self._jpgs(paths)) == 40, timeout=15))
        wait_until(lambda: False, timeout=0.5)  # colors.json flush
        self.loader.requestInterruption()
        self.loader.wait(3000)
        before = {f.name: f.stat().st_mtime_ns for f in self._jpgs(paths)}
        self._start(paths, precache=True)
        self.assertTrue(wait_until(lambda: len(self.got) >= 31))
        wait_until(lambda: False, timeout=0.5)
        after = {f.name: f.stat().st_mtime_ns for f in self._jpgs(paths)}
        self.assertEqual(before, after)
