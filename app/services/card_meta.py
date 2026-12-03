"""Presentation helpers for giveaway cards: rarity tier and time-left bar."""
import math
import re
from datetime import datetime, timezone
from typing import Optional

SEGMENTS = 10
_FALLBACK_SPAN_DAYS = 14

_MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "de": ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"],
}


def parse_worth(worth: Optional[str]) -> float:
    """'$14.99' -> 14.99; unknown / 'N/A' / empty -> 0.0"""
    if not worth:
        return 0.0
    m = re.search(r"\d+(?:[.,]\d+)?", worth.replace(",", ""))
    try:
        return float(m.group(0)) if m else 0.0
    except ValueError:
        return 0.0


def rarity_for(worth: Optional[str]) -> str:
    value = parse_worth(worth)
    if value >= 20:
        return "legendary"
    if value >= 10:
        return "rare"
    return "common"


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value or value == "N/A":
        return None
    try:
        dt = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def time_left(end_date: Optional[str], published: Optional[str], lang: str = "en",
              now: Optional[datetime] = None) -> dict:
    """Return {'segments': 0..10, 'unlimited': bool, 'label_date': str}."""
    end = _parse_dt(end_date)
    if end is None:
        return {"segments": SEGMENTS, "unlimited": True, "label_date": ""}
    now = now or datetime.now(timezone.utc)
    start = _parse_dt(published)
    span = (end - start).total_seconds() if start and end > start else _FALLBACK_SPAN_DAYS * 86400
    remaining = (end - now).total_seconds()
    if remaining <= 0:
        segments = 0
    else:
        segments = max(1, min(SEGMENTS, math.ceil(remaining / span * SEGMENTS)))
    months = _MONTHS.get(lang, _MONTHS["en"])
    return {
        "segments": segments,
        "unlimited": False,
        "label_date": f"{end.day:02d} {months[end.month - 1]}",
    }


def card_meta(game, lang: str) -> dict:
    meta = time_left(game.end_date, game.published_date, lang)
    meta["rarity"] = rarity_for(game.worth)
    return meta
