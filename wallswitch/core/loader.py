import hashlib
import json
import os
import queue
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtGui import QImage, QColor, QImageReader
from wallswitch.config import config

def thumb_key(path: str, w: int, h: int) -> str | None:
    """Cache key that changes when the file is modified (mtime/size) or the thumb size changes."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    raw = f"{path}|{st.st_mtime_ns}|{st.st_size}|{w}x{h}"
    return hashlib.md5(raw.encode()).hexdigest()


def prune_cache(paths: list[str], w: int, h: int) -> int:
    """Delete thumbnails and color entries that don't belong to `paths`. Returns files removed."""
    valid = {k for k in (thumb_key(str(p), w, h) for p in paths) if k}
    removed = 0
    if config.thumbs_dir.exists():
        for f in config.thumbs_dir.glob("*.jpg"):
            if f.stem not in valid:
                try:
                    f.unlink()
                    removed += 1
                except OSError:
                    pass
    if config.thumbs_dir.exists():
        for f in config.thumbs_dir.glob("*.jpg.tmp"):
            try:
                f.unlink()
            except OSError:
                pass
    if config.colors_file.exists():
        try:
            with open(config.colors_file, "r") as f:
                colors = json.load(f)
            kept = {k: v for k, v in colors.items() if k in valid}
            if len(kept) != len(colors):
                with open(config.colors_file, "w") as f:
                    json.dump(kept, f)
        except Exception:
            pass
    return removed


def render_thumb(path: str, thumb_path: Path, w: int, h: int):
    """Decode `path` scaled to cover w×h, center-crop, save atomically to `thumb_path`.
    Returns (QImage, QColor) or None if the image can't be decoded."""
    reader = QImageReader(path)
    size = reader.size()
    if size.isValid():
        size.scale(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        reader.setScaledSize(size)
    img = reader.read()
    if img.isNull():
        return None
    color = img.scaled(1, 1).pixelColor(0, 0)
    ox, oy = max(0, (img.width() - w) // 2), max(0, (img.height() - h) // 2)
    if ox or oy or img.width() != w or img.height() != h:
        img = img.copy(ox, oy, w, h)
    tmp = thumb_path.with_name(thumb_path.name + ".tmp")
    if img.save(str(tmp), "JPG", 85):
        os.replace(tmp, thumb_path)  # never leave a half-written .jpg
    return img, color


def load_job(path: str, key: str, cached_color: str | None, w: int, h: int):
    """Worker entry point (safe to run in any thread).
    Returns (QImage | None, QColor | None, is_new: bool)."""
    thumb_path = config.thumbs_dir / f"{key}.jpg"
    if cached_color and thumb_path.exists():
        img = QImageReader(str(thumb_path)).read()
        if not img.isNull():
            return img, QColor(cached_color), False
    res = render_thumb(path, thumb_path, w, h)
    if res is None:
        return None, None, False
    return res[0], res[1], True


VISIBLE_RADIUS = 15  # thumbnails kept in RAM: selected index +- 15


class ThumbnailLoader(QThread):
    """Coordinator thread: keeps the thumbnails closest to the selection loading first and feeds a
    bounded pool of decoder threads. Only this thread touches `colors_cache`, `loaded_indices`
    bookkeeping and emits `loaded`; the pool workers just run `load_job`."""

    loaded = pyqtSignal(int, QImage, QColor)

    def __init__(self, paths: list[str], workers: int | None = None, precache: bool | None = None):
        super().__init__()
        self.paths = paths
        self.queue = queue.Queue()
        self.loaded_indices = set()     # read/discarded by the UI thread (eviction, stats)
        self.colors_cache = {}          # only touched by the coordinator thread
        cfg_workers = workers if workers is not None else config.get("system", "loader_threads", 4)
        self.workers = max(1, min(int(cfg_workers or 1), os.cpu_count() or 1))
        self.precache = precache if precache is not None else bool(config.get("system", "precache_thumbnails", True))
        self._visible: set[int] = set()
        self._on_disk: set[int] = set()

    def set_center_index(self, index: int):
        self.queue.put(index)

    def _next_center(self, block: bool):
        """Latest queued center (drains the queue) or None. Blocks up to 0.1 s if `block`."""
        try:
            center = self.queue.get(timeout=0.1) if block else self.queue.get_nowait()
        except queue.Empty:
            return None
        while True:
            try:
                center = self.queue.get_nowait()
            except queue.Empty:
                return center

    def _order(self, center: int) -> list[int]:
        """Indices by circular distance to center. The visible window comes first; with `precache`
        the rest of the folder follows (those are only written to disk, never emitted)."""
        n = len(self.paths)
        center %= n
        out, seen = [], set()
        reach = n // 2 if self.precache else min(VISIBLE_RADIUS, n // 2)
        visible_count = 0
        for d in range(reach + 1):
            for i in ((center + d) % n, (center - d) % n):
                if i not in seen:
                    seen.add(i)
                    out.append(i)
            if d == min(VISIBLE_RADIUS, n // 2):
                visible_count = len(out)
        self._visible = set(out[:visible_count])
        return out

    def _load_colors(self):
        if config.colors_file.exists():
            try:
                with open(config.colors_file, "r") as f:
                    self.colors_cache = json.load(f)
            except Exception:
                pass

    def _save_colors(self):
        try:
            with open(config.colors_file, "w") as f:
                json.dump(self.colors_cache, f)
        except Exception:
            pass

    def run(self):
        if not self.paths:
            return

        config.thumbs_dir.mkdir(parents=True, exist_ok=True)
        self._load_colors()
        w = config.get("appearance", "cache_thumb_w") or 400
        h = config.get("appearance", "cache_thumb_h") or 225

        pool = ThreadPoolExecutor(max_workers=self.workers, thread_name_prefix="thumb")
        in_flight: dict = {}            # future -> (idx, key)
        busy: set[int] = set()          # indices currently in flight
        order: list[int] = []
        pos = 0
        dirty = False
        try:
            while not self.isInterruptionRequested():
                center = self._next_center(block=not in_flight and pos >= len(order))
                if center is not None:
                    order, pos = self._order(center), 0

                # Keep at most `workers` jobs in flight so a new center re-prioritizes quickly.
                while len(in_flight) < self.workers and pos < len(order):
                    idx = order[pos]
                    pos += 1
                    if idx in busy or idx in self.loaded_indices:
                        continue
                    visible = idx in self._visible
                    if not visible and idx in self._on_disk:
                        continue
                    path = str(self.paths[idx])
                    key = thumb_key(path, w, h)
                    if key is None:
                        continue
                    if (not visible and key in self.colors_cache
                            and (config.thumbs_dir / f"{key}.jpg").exists()):
                        self._on_disk.add(idx)  # precache target already cached: nothing to do
                        continue
                    fut = pool.submit(load_job, path, key, self.colors_cache.get(key), w, h)
                    in_flight[fut] = (idx, key)
                    busy.add(idx)

                if not in_flight:
                    if dirty:
                        self._save_colors()
                        dirty = False
                    continue

                done, _ = wait(list(in_flight), timeout=0.1, return_when=FIRST_COMPLETED)
                for fut in done:
                    idx, key = in_flight.pop(fut)
                    busy.discard(idx)
                    try:
                        img, color, is_new = fut.result()
                    except Exception as e:
                        print(f"[Loader Error on {self.paths[idx]}]: {e}")
                        continue
                    if img is None:
                        continue
                    self._on_disk.add(idx)
                    if is_new:
                        self.colors_cache[key] = color.name()
                        dirty = True
                    # Decide at completion time: the center may have moved while it was decoding.
                    if (idx in self._visible and idx not in self.loaded_indices
                            and not self.isInterruptionRequested()):
                        self.loaded.emit(idx, img, color)
                        self.loaded_indices.add(idx)
        finally:
            # Don't block: running decodes finish on their own; queued ones are cancelled.
            pool.shutdown(wait=False, cancel_futures=True)
            if dirty:
                self._save_colors()
