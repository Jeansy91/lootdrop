import os
import tempfile
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.services.card_meta import card_meta, parse_worth, rarity_for, time_left

NOW = datetime(2025, 1, 10, tzinfo=timezone.utc)


class ParseWorthTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(parse_worth("$14.99"), 14.99)
        self.assertEqual(parse_worth("$1,299.50"), 1299.5)
        for empty in ("N/A", None, "", "abc"):
            self.assertEqual(parse_worth(empty), 0.0)


class RarityTests(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(rarity_for("$20.00"), "legendary")
        self.assertEqual(rarity_for("$19.99"), "rare")
        self.assertEqual(rarity_for("$10.00"), "rare")
        self.assertEqual(rarity_for("$9.99"), "common")
        self.assertEqual(rarity_for("N/A"), "common")
        self.assertEqual(rarity_for(None), "common")


class TimeLeftTests(unittest.TestCase):
    def test_unlimited(self):
        for end in ("N/A", None, "", "garbage"):
            self.assertEqual(
                time_left(end, None, "en", NOW),
                {"segments": 10, "unlimited": True, "label_date": ""},
            )

    def test_partial(self):
        res = time_left("2025-01-20 00:00:00", "2025-01-01 00:00:00", "en", NOW)
        self.assertEqual(res, {"segments": 6, "unlimited": False, "label_date": "20 Jan"})

    def test_german_month_name(self):
        res = time_left("2025-03-05 00:00:00", None, "de", NOW)
        self.assertEqual(res["label_date"], "05 Mär")

    def test_unknown_lang_falls_back_to_english_months(self):
        res = time_left("2025-03-05 00:00:00", None, "xx", NOW)
        self.assertEqual(res["label_date"], "05 Mar")

    def test_expired_has_zero_segments(self):
        res = time_left("2025-01-05 00:00:00", None, "en", NOW)
        self.assertEqual(res["segments"], 0)

    def test_far_future_is_capped_at_ten(self):
        self.assertEqual(time_left("2025-02-03 12:00:00", None, "de", NOW)["segments"], 10)

    def test_at_least_one_segment_while_running(self):
        res = time_left("2025-01-10 00:00:01", "2025-01-01 00:00:00", "en", NOW)
        self.assertEqual(res["segments"], 1)


class CardMetaTests(unittest.TestCase):
    def test_combines_time_left_and_rarity(self):
        game = SimpleNamespace(end_date="N/A", published_date=None, worth="$25.00")
        self.assertEqual(
            card_meta(game, "en"),
            {"segments": 10, "unlimited": True, "label_date": "", "rarity": "legendary"},
        )


if __name__ == "__main__":
    unittest.main()
