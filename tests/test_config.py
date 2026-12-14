import tomllib
import unittest

import tests  # noqa: F401  (isolated HOME)
from tests.helpers import app


class ConfigTests(unittest.TestCase):
    def test_default_config_does_not_hardcode_wallpaper_dir(self):
        from wallswitch.config import get_default_toml
        data = tomllib.loads(get_default_toml())
        self.assertEqual(data["system"]["wallpaper_dir_override"], "")

    def test_default_apply_command_uses_single_brace_placeholder(self):
        from wallswitch.config import get_default_toml
        cmd = tomllib.loads(get_default_toml())["system"]["apply_command"]
        self.assertIn("{path}", cmd)

    def test_default_config_has_loader_options(self):
        from wallswitch.config import get_default_toml
        system = tomllib.loads(get_default_toml())["system"]
        self.assertEqual(system["loader_threads"], 4)
        self.assertIs(system["precache_thumbnails"], True)


class StatsTests(unittest.TestCase):
    def test_ram_usage_has_no_unit(self):
        from wallswitch.ui.window import get_ram_usage
        value = get_ram_usage()
        self.assertNotIn("MB", value)
        float(value)  # must be numeric on Linux

    def test_stats_label_shows_unit_once(self):
        app()
        from wallswitch.ui.modules.stats import StatsModule
        mod = StatsModule({})
        mod.on_stats_updated("82.6", 5)
        self.assertEqual(mod.lbl_stats.text().count("MB"), 1)


if __name__ == "__main__":
    unittest.main()
