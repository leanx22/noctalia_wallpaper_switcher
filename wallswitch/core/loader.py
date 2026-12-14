import hashlib
import json
import os
import queue
from PyQt6.QtCore import QThread, pyqtSignal, QSize, Qt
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


class ThumbnailLoader(QThread):
    loaded = pyqtSignal(int, QImage, QColor)

    def __init__(self, paths: list[str]):
        super().__init__()
        self.paths = paths
        self.queue = queue.Queue()
        self.loaded_indices = set()
        self.colors_cache = {}

    def set_center_index(self, index: int):
        self.queue.put(index)

    def run(self):
        if not self.paths: return

        config.thumbs_dir.mkdir(parents=True, exist_ok=True)
        if config.colors_file.exists():
            try:
                with open(config.colors_file, "r") as f:
                    self.colors_cache = json.load(f)
            except Exception:
                pass

        thumb_w = config.get("appearance", "cache_thumb_w") or 400
        thumb_h = config.get("appearance", "cache_thumb_h") or 225

        while not self.isInterruptionRequested():
            try:
                center_idx = self.queue.get(timeout=0.1)
                while not self.queue.empty():
                    center_idx = self.queue.get_nowait()
            except queue.Empty:
                continue

            n = len(self.paths)
            
            load_order = [center_idx]
            left = center_idx - 1
            right = center_idx + 1
            
            for _ in range(15):
                l_idx = left % n
                r_idx = right % n
                if l_idx not in load_order:
                    load_order.append(l_idx)
                if r_idx not in load_order:
                    load_order.append(r_idx)
                left -= 1
                right += 1

            cache_updated = False
            
            for idx in load_order:
                if self.isInterruptionRequested(): break
                
                if not self.queue.empty():
                    break
                    
                if idx in self.loaded_indices:
                    continue

                path_str = str(self.paths[idx])
                key = thumb_key(path_str, thumb_w, thumb_h)
                if key is None:
                    continue
                thumb_path = config.thumbs_dir / f"{key}.jpg"

                try:
                    if thumb_path.exists() and key in self.colors_cache:
                        cached_img = QImageReader(str(thumb_path)).read()
                        if not cached_img.isNull():
                            color_hex = self.colors_cache[key]
                            self.loaded.emit(idx, cached_img, QColor(color_hex))
                            self.loaded_indices.add(idx)
                            continue

                    reader = QImageReader(path_str)
                    orig_size = reader.size()
                    if orig_size.isValid():
                        orig_size.scale(thumb_w, thumb_h, Qt.AspectRatioMode.KeepAspectRatioByExpanding)
                        reader.setScaledSize(orig_size)
                    
                    img = reader.read()
                    if img.isNull(): continue
                    
                    avg_color = img.scaled(1, 1).pixelColor(0, 0)
                    
                    ox = max(0, (img.width() - thumb_w) // 2)
                    oy = max(0, (img.height() - thumb_h) // 2)
                    if ox or oy or img.width() != thumb_w or img.height() != thumb_h:
                        img = img.copy(ox, oy, thumb_w, thumb_h)

                    img.save(str(thumb_path), "JPG", 85)
                    self.colors_cache[key] = avg_color.name()
                    cache_updated = True

                    self.loaded.emit(idx, img, avg_color)
                    self.loaded_indices.add(idx)
                except Exception as e:
                    print(f"[Loader Error on {path_str}]: {e}")

            if cache_updated and not self.isInterruptionRequested():
                try:
                    with open(config.colors_file, "w") as f:
                        json.dump(self.colors_cache, f)
                except Exception:
                    pass
