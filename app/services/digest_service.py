"""Daily digest: send all not-yet-mailed giveaways to every subscriber."""
import asyncio
from typing import List, NamedTuple

from sqlmodel import Session, select

from ..models import Giveaway, Subscriber
from .email_service import send_daily_emails
from .giveaway_service import get_unsent_giveaways, mark_as_sent


class DigestResult(NamedTuple):
    giveaways: List[Giveaway]
    subscribers: List[Subscriber]


async def send_pending_digest(session: Session, base_url: str) -> DigestResult:
    """Mail the unsent giveaways to all subscribers and mark them as sent.

    Does nothing (and returns empty lists) if there are no unsent giveaways.
    Per-subscriber platform filtering happens inside `send_daily_emails`.

    The blocking SMTP work runs in a worker thread so the event loop stays free.
    The ORM objects are fully loaded and not expired at that point (no commit
    happens before `send_daily_emails` returns), so the thread only reads plain
    attributes; `mark_as_sent` runs afterwards in the calling thread.
    """
    unsent = get_unsent_giveaways(session)
    if not unsent:
        return DigestResult([], [])
    subscribers = list(session.exec(select(Subscriber)).all())
    await asyncio.to_thread(send_daily_emails, unsent, subscribers, base_url)
    mark_as_sent(session, unsent)
    return DigestResult(unsent, subscribers)
