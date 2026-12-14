import unittest

import tests
from tests import CFG_DIR
from tests.helpers import app

COUNTER_PLUGIN = '''
import os
with open(os.path.join(os.environ["HOME"], "plugin_runs.txt"), "a") as f:
    f.write("run\\n")
from wallswitch.ui.modules.base import BaseModule

class CounterModule(BaseModule):
    pass
'''


class PluginLoadingTests(unittest.TestCase):
    def setUp(self):
        app()
        from wallswitch.ui.modules import load_custom_modules
        self.load = load_custom_modules
        self.mod_dir = CFG_DIR / "modules"
        self.mod_dir.mkdir(exist_ok=True)
        self.plugin = self.mod_dir / "counter.py"
        self.plugin.write_text(COUNTER_PLUGIN)
        self.log = tests._HOME / "plugin_runs.txt"
        self.log.unlink(missing_ok=True)
        self.load.cache_clear()

    def tearDown(self):
        self.plugin.unlink(missing_ok=True)
        self.log.unlink(missing_ok=True)
        self.load.cache_clear()

    def test_custom_module_executes_once_for_many_get_module_calls(self):
        from wallswitch.ui.modules import get_module
        for _ in range(3):
            self.assertIsNotNone(get_module("counter", {}))
        self.assertEqual(len(self.log.read_text().splitlines()), 1)

    def test_builtins_still_resolve(self):
        from wallswitch.ui.modules import get_module
        self.assertIsNotNone(get_module("title", {}))


if __name__ == "__main__":
    unittest.main()
