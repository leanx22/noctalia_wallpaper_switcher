import hashlib
import json
from PyQt6.QtCore import QThread, pyqtSignal, QSize, Qt
from PyQt6.QtGui import QPixmap, QColor, QImageReader
from wallswitch.config import config

class ThumbnailLoader(QThread):
    loaded = pyqtSignal(int, QPixmap, QColor)

    def __init__(self, paths: list[str]):
        super().__init__()
        self.paths = paths
        self.is_cancelled = False

    def run(self):
        n = len(self.paths)
        if n == 0: return

        config.thumbs_dir.mkdir(parents=True, exist_ok=True)
        
        colors_cache = {}
        if config.colors_file.exists():
            try:
                with open(config.colors_file, "r") as f:
                    colors_cache = json.load(f)
            except Exception:
                pass

        load_order = [0]
        left, right = 1, n - 1
        while left <= right:
            load_order.append(left)
            if left != right:
                load_order.append(right)
            left += 1
            right -= 1

        cache_updated = False
        thumb_w = config.get("appearance", "thumb_w")
        thumb_h = config.get("appearance", "thumb_h")

        for idx in load_order:
            if self.is_cancelled: return

            path_str = str(self.paths[idx])
            path_hash = hashlib.md5(path_str.encode()).hexdigest()
            thumb_path = config.thumbs_dir / f"{path_hash}.jpg"

            try:
                # 1. From Cache
                if thumb_path.exists() and path_str in colors_cache:
                    cached_img = QImageReader(str(thumb_path)).read()
                    color_hex = colors_cache[path_str]
                    self.loaded.emit(idx, QPixmap.fromImage(cached_img), QColor(color_hex))
                    continue

                # 2. Generate new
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
                colors_cache[path_str] = avg_color.name()
                cache_updated = True

                self.loaded.emit(idx, QPixmap.fromImage(img), avg_color)
            except Exception as e:
                print(f"[Loader Error on {path_str}]: {e}")

        if cache_updated and not self.is_cancelled:
            try:
                with open(config.colors_file, "w") as f:
                    json.dump(colors_cache, f)
            except Exception:
                pass
