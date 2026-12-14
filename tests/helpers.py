import shutil
import time

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from tests import WALL_DIR

_app = None


def app():
    global _app
    _app = QApplication.instance() or QApplication([])
    return _app


def make_image(path, color="#336699", size=(64, 36)):
    img = QImage(size[0], size[1], QImage.Format.Format_RGB32)
    img.fill(QColor(color))
    assert img.save(str(path)), f"could not save {path}"
    return path


def wait_until(cond, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        QCoreApplication.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    return False


def clear_walls():
    for p in WALL_DIR.iterdir():
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()


def clear_cache():
    from wallswitch.config import config
    shutil.rmtree(config.cache_dir, ignore_errors=True)
