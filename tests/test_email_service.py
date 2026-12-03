import os
import tempfile
import unittest
from types import SimpleNamespace

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.services.email_service import _build_message, _render, rarity_tag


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
        self.assertEqual(rarity_tag(_game("$25.00"))["text"], "#0f1220")

    def test_build_message_inline_gem(self):
        msg = _build_message("a@b.test", "Subj", '<img src="cid:lootdrop-gem">')
        self.assertEqual(msg.get_content_type(), "multipart/related")
        parts = msg.get_payload()
        self.assertEqual(parts[0].get_content_type(), "multipart/alternative")
        html = parts[0].get_payload()[0].get_payload(decode=True).decode()
        self.assertIn("cid:lootdrop-gem", html)
        img = parts[1]
        self.assertEqual(img.get_content_type(), "image/png")
        self.assertEqual(img["Content-ID"], "<lootdrop-gem>")
        self.assertIn("inline", img["Content-Disposition"])
        self.assertIn("lootdrop-gem.png", img["Content-Disposition"])

    def test_render_both_languages(self):
        for lang, label in (("de", "Legendär"), ("en", "Legendary")):
            sub = SimpleNamespace(language=lang, token="tok")
            html = _render([_game("$29.99")], sub, "http://x.test/")
            self.assertIn(label, html)
            self.assertIn("cid:lootdrop-gem", html)
            self.assertNotIn("static/email-gem.png", html)
            self.assertIn("unsubscribe?token=tok", html)


if __name__ == "__main__":
    unittest.main()
