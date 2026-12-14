"""Cold-cache benchmark for ThumbnailLoader.

Uses the REAL wallpaper directory but an isolated temporary cache, so the user's
real cache is never touched.

Usage: python3 scripts/bench_loader.py [workers]
"""
import os
import pathlib
import resource
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from wallswitch.config import config

tmp = pathlib.Path(tempfile.mkdtemp(prefix="wallswitch-bench-"))
config.thumbs_dir, config.colors_file = tmp / "thumbs", tmp / "colors.json"  # never touch the real cache

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from wallswitch.core.loader import ThumbnailLoader
from wallswitch.core.memory import tune_malloc
from wallswitch.core.wallpaper import get_wallpapers, resolve_wallpaper_dir

WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else None
VISIBLE = 31


def rss_mb() -> int:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) // 1024
    return -1


def main():
    tune_malloc()  # same as wallswitch.__main__
    app = QApplication(sys.argv)
    paths = get_wallpapers(resolve_wallpaper_dir())
    if not paths:
        print("No wallpapers found.")
        return 1

    kwargs = {}
    if WORKERS is not None and "workers" in ThumbnailLoader.__init__.__code__.co_varnames:
        kwargs["workers"] = WORKERS
    loader = ThumbnailLoader(paths, **kwargs)

    base_rss = rss_mb()
    times = []
    t0 = time.perf_counter()
    loader.loaded.connect(lambda *a: times.append(time.perf_counter() - t0))
    disk_time = []
    expect_disk = len(paths)

    def check():
        elapsed = time.perf_counter() - t0
        on_disk = len(list(config.thumbs_dir.glob("*.jpg"))) if config.thumbs_dir.exists() else 0
        if not disk_time and on_disk >= expect_disk:
            disk_time.append(elapsed)
        # Without precache the folder never fully lands on disk: stop once the visible set is done.
        visible_done = len(times) >= min(VISIBLE, len(paths))
        if disk_time or elapsed > 120 or (visible_done and elapsed > 20):
            app.quit()

    timer = QTimer()
    timer.timeout.connect(check)
    timer.start(25)
    loader.start()
    loader.set_center_index(0)
    app.exec()
    loader.requestInterruption()
    loader.wait(3000)

    n = len(times)
    print(f"wallpapers: {len(paths)}  workers: {kwargs.get('workers', 'n/a (sequential)')}")
    if n:
        print(f"first thumb:        {times[0] * 1000:7.0f} ms")
    if n >= 10:
        print(f"10 thumbs:          {times[9]:7.2f} s")
    if n >= VISIBLE:
        print(f"{VISIBLE} thumbs:          {times[VISIBLE - 1]:7.2f} s")
    if disk_time:
        print(f"all {expect_disk} on disk:    {disk_time[0]:7.2f} s")
    print(f"emitted: {n}   VmRSS: {rss_mb()} MB (base {base_rss})   peak RSS: "
          f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
