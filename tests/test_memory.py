import sys
import unittest

import tests  # noqa: F401


class MemoryTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith("linux"), "glibc only")
    def test_tune_malloc_succeeds_and_is_idempotent(self):
        from wallswitch.core.memory import tune_malloc
        self.assertTrue(tune_malloc())
        self.assertTrue(tune_malloc())


if __name__ == "__main__":
    unittest.main()
