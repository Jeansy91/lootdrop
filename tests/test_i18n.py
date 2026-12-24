import os
import tempfile
import unittest

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.i18n import T, t


class I18nTests(unittest.TestCase):
    def test_de_en_key_parity(self):
        self.assertEqual(set(T["de"]), set(T["en"]))

    def test_no_empty_texts(self):
        for lang, texts in T.items():
            for key, value in texts.items():
                with self.subTest(lang=lang, key=key):
                    self.assertTrue(value)

    def test_lookup_fallbacks(self):
        self.assertEqual(t("en", "nav_home"), T["en"]["nav_home"])
        # unknown language falls back to German, unknown key returns the key
        self.assertEqual(t("xx", "nav_home"), T["de"]["nav_home"])
        self.assertEqual(t("en", "no_such_key"), "no_such_key")


if __name__ == "__main__":
    unittest.main()
