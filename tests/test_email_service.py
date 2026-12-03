import os
import tempfile
import unittest
from types import SimpleNamespace

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.services.email_service import _render, rarity_tag


def _game(worth, **kw):
    base = dict(id=1, title="Demo", worth=worth, platforms="PC, Steam", thumbnail="",
                end_date="N/A", open_giveaway_url="https://example.com/x")
    base.update(kw)
    return SimpleNamespace(**base)


class EmailRarityTests(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(rarity_tag(_game("$25.00"))["color"], "#ffc83d")
        self.assertEqual(rarity_tag(_game("$10.00"))["color"], "#4aa8ff")
        self.assertEqual(rarity_tag(_game("N/A"))["color"], "#b9c0cc")

    def test_render_both_languages(self):
        for lang, label in (("de", "Legendär"), ("en", "Legendary")):
            sub = SimpleNamespace(language=lang, token="tok")
            html = _render([_game("$29.99")], sub, "http://x.test/")
            self.assertIn(label, html)
            self.assertIn("http://x.test/static/email-gem.png", html)
            self.assertIn("unsubscribe?token=tok", html)


if __name__ == "__main__":
    unittest.main()
