import logging
import re
from typing import List

from sqlmodel import Session, select

from ..models import Giveaway
from .gamerpower import fetch_giveaways
from .platforms import extract_platforms, is_platform_content

log = logging.getLogger(__name__)

# ── Titel-Bereinigung ─────────────────────────────────────────────────────────

_CLAIM_PREFIX    = re.compile(r"^(Claim|Get|Grab|Download)\s+", re.IGNORECASE)
_FOR_FREE_SUFFIX = re.compile(r"\s+for\s+Free\s*$", re.IGNORECASE)
_TRAILING_NOISE  = re.compile(r"\s*[-–|:]\s*(Free\b.*|Giveaway|PC Game)\s*$", re.IGNORECASE)
_GIVEAWAY_SUFFIX = re.compile(r"\s+Giveaway\s*$", re.IGNORECASE)


def clean_title(raw: str) -> str:
    t = raw.strip()
    t = _CLAIM_PREFIX.sub("", t)
    t = _FOR_FREE_SUFFIX.sub("", t)
    t = _TRAILING_NOISE.sub("", t)
    t = _GIVEAWAY_SUFFIX.sub("", t)
    while True:
        m = re.search(r"\s*\(([^)]+)\)\s*$", t)
        if m and is_platform_content(m.group(1)):
            t = t[: m.start()].strip()
        else:
            break
    return t.strip()


# ── Sync ──────────────────────────────────────────────────────────────────────

async def sync_giveaways(session: Session) -> List[Giveaway]:
    raw = await fetch_giveaways()
    new_giveaways: List[Giveaway] = []

    for item in raw:
        raw_title    = item.get("title", "")
        api_platforms = item.get("platforms", "")
        title        = clean_title(raw_title)
        platforms    = ", ".join(extract_platforms(api_platforms, raw_title))

        existing = session.get(Giveaway, item["id"])
        if existing:
            existing.status       = item.get("status", "Active")
            existing.title        = title
            existing.platforms    = platforms
            existing.instructions = item.get("instructions")
            session.add(existing)
        else:
            giveaway = Giveaway(
                id=item["id"],
                title=title,
                worth=item.get("worth"),
                thumbnail=item.get("thumbnail"),
                image=item.get("image"),
                description=item.get("description"),
                instructions=item.get("instructions"),
                open_giveaway_url=item.get("open_giveaway_url"),
                published_date=item.get("published_date"),
                type=item.get("type", "game"),
                platforms=platforms,
                end_date=item.get("end_date"),
                status=item.get("status", "Active"),
                email_sent=False,
            )
            session.add(giveaway)
            new_giveaways.append(giveaway)
            log.info("New giveaway: %s [%s] (id=%d)", title, platforms, giveaway.id)

    session.commit()
    log.info("Sync complete: %d new, %d total fetched", len(new_giveaways), len(raw))
    return new_giveaways


def get_active_giveaways(session: Session) -> List[Giveaway]:
    return list(
        session.exec(
            select(Giveaway)
            .where(Giveaway.status == "Active")
            .order_by(Giveaway.id.desc())
        ).all()
    )


def get_unsent_giveaways(session: Session) -> List[Giveaway]:
    return list(
        session.exec(
            select(Giveaway).where(
                Giveaway.status == "Active", Giveaway.email_sent == False
            )
        ).all()
    )


def mark_as_sent(session: Session, giveaways: List[Giveaway]) -> None:
    for g in giveaways:
        g.email_sent = True
        session.add(g)
    session.commit()
