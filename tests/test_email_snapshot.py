"""Snapshot test for the daily digest HTML (per language, singular and plural header).

Expected files live in tests/snapshots/. Comparison ignores whitespace differences.
"""
import os
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", os.path.join(_test_data.name, "lootdrop.db"))

from app.services.email_service import _render

SNAPSHOT_DIR = Path(__file__).parent / "snapshots"

GAMES = [
    SimpleNamespace(
        id=1, title="Hades & Friends", worth="$29.99", platforms="PC, Steam, Epic Games Store",
        thumbnail="https://img.example/1.jpg", end_date="2030-01-01 23:59:00",
        open_giveaway_url="https://example.com/claim?a=1&b=2",
    ),
    SimpleNamespace(
        id=2, title="Mid Game", worth="$12.00", platforms="PS5",
        thumbnail="", end_date="N/A", open_giveaway_url="https://example.com/2",
    ),
    SimpleNamespace(
        id=3, title="Cheap One", worth="N/A", platforms="",
        thumbnail=None, end_date=None, open_giveaway_url=None,
    ),
]


def render_case(lang: str, games) -> str:
    sub = SimpleNamespace(language=lang, token="tok_en-1")
    return _render(games, sub, "http://lootdrop.example/")


def _norm(html: str) -> str:
    return re.sub(r"\s+", " ", html).strip()


class EmailSnapshotTests(unittest.TestCase):
    def test_snapshots(self):
        for lang in ("de", "en"):
            for name, games in (("one", GAMES[:1]), ("many", GAMES)):
                with self.subTest(lang=lang, case=name):
                    expected = (SNAPSHOT_DIR / f"daily_{lang}_{name}.html").read_text(encoding="utf-8")
                    self.assertEqual(_norm(render_case(lang, games)), _norm(expected))

    def test_unknown_language_falls_back_to_german(self):
        self.assertEqual(
            _norm(render_case("fr", GAMES)),
            _norm(render_case("de", GAMES)),
        )


if __name__ == "__main__":
    unittest.main()
