import os
import tempfile
import unittest
from types import SimpleNamespace

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.services.platforms import _PLATFORM_DETECT, _PLATFORM_MAP, filter_for_subscriber


def _game(gid, platforms):
    return SimpleNamespace(id=gid, platforms=platforms)


class FilterForSubscriberTests(unittest.TestCase):
    def setUp(self):
        self.games = [
            _game(1, "PC, Steam"),
            _game(2, "PS5"),
            _game(3, "Android, iOS"),
            _game(4, ""),
        ]

    def _ids(self, prefs):
        sub = SimpleNamespace(subscriber_platforms=prefs)
        return [g.id for g in filter_for_subscriber(self.games, sub)]

    def test_empty_prefs_means_everything(self):
        self.assertEqual(self._ids(""), [1, 2, 3, 4])

    def test_single_group(self):
        self.assertEqual(self._ids("PC"), [1])
        self.assertEqual(self._ids("PS5"), [2])

    def test_multiple_groups_with_whitespace(self):
        self.assertEqual(self._ids("PC, iOS"), [1, 3])

    def test_unknown_group_matches_nothing(self):
        self.assertEqual(self._ids("Nope"), [])

    def test_only_separators_means_everything(self):
        self.assertEqual(self._ids(","), [1, 2, 3, 4])
        self.assertEqual(self._ids(" , ,"), [1, 2, 3, 4])


class PlatformDetectConsistencyTests(unittest.TestCase):
    def test_every_map_key_is_matched_by_detect_regex(self):
        for key in _PLATFORM_MAP:
            with self.subTest(key=key):
                self.assertIsNotNone(_PLATFORM_DETECT.fullmatch(key))


if __name__ == "__main__":
    unittest.main()
