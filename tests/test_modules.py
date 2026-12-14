import unittest

import tests  # noqa: F401
from PyQt6.QtCore import QProcess

from tests.helpers import app


class OnCloseTests(unittest.TestCase):
    def test_on_close_stops_child_processes(self):
        app()
        from wallswitch.ui.modules.base import BaseModule

        class Sleeper(BaseModule):
            def __init__(self, ctx):
                super().__init__(ctx)
                self.proc = QProcess(self)
                self.proc.start("sleep", ["10"])

        mod = Sleeper({})
        self.assertTrue(mod.proc.waitForStarted(2000))
        mod.on_close()
        self.assertEqual(mod.proc.state(), QProcess.ProcessState.NotRunning)

    def test_window_close_calls_on_close_once_and_survives_errors(self):
        app()
        from wallswitch.ui.window import WallpaperSwitcher
        win = WallpaperSwitcher()
        calls = []

        class Boom:
            def on_close(self):
                calls.append(1)
                raise RuntimeError("broken plugin")

        win.modules = [Boom()]
        win.close()
        win.close()
        self.assertEqual(calls, [1])


if __name__ == "__main__":
    unittest.main()
