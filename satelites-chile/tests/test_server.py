import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server  # noqa: E402

TLE = """SSOT
1 38011U 11076E   26350.91555852 -.00000011  00000+0  50222-5 0  9992
2 38011  97.7838  46.7534 0001268  85.5532  29.3630 14.82807221811458
"""


class GetTleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        server.CACHE = Path(self.tmp.name) / "tle.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def test_downloads_and_caches(self):
        out = server.get_tle(fetch=lambda ids: TLE)
        self.assertEqual(out["source"], "celestrak")
        self.assertEqual(server.CACHE.read_text(), TLE)

    def test_fresh_cache_skips_download(self):
        server.CACHE.write_text(TLE)

        def boom(ids):
            raise AssertionError("should not download")

        self.assertEqual(server.get_tle(fetch=boom)["tle"], TLE)

    def test_stale_cache_used_when_download_fails(self):
        server.CACHE.write_text(TLE)
        old = server.CACHE.stat().st_mtime - server.TTL - 10
        os.utime(server.CACHE, (old, old))

        def fail(ids):
            raise OSError("offline")

        self.assertEqual(server.get_tle(fetch=fail)["source"], "cache")

    def test_bundled_when_nothing_else(self):
        def fail(ids):
            raise OSError("offline")

        out = server.get_tle(fetch=fail)
        self.assertEqual(out["source"], "bundled")
        self.assertTrue(server.valid_tle(out["tle"]))

    def test_valid_tle(self):
        self.assertTrue(server.valid_tle(TLE))
        self.assertFalse(server.valid_tle("No GP data found"))


if __name__ == "__main__":
    unittest.main()
