"""Daily digest: send all not-yet-mailed giveaways to every subscriber."""
from typing import List, NamedTuple

from sqlmodel import Session, select

from ..models import Giveaway, Subscriber
from .email_service import send_daily_emails
from .giveaway_service import get_unsent_giveaways, mark_as_sent


class DigestResult(NamedTuple):
    giveaways: List[Giveaway]
    subscribers: List[Subscriber]


def send_pending_digest(session: Session, base_url: str) -> DigestResult:
    """Mail the unsent giveaways to all subscribers and mark them as sent.

    Does nothing (and returns empty lists) if there are no unsent giveaways.
    Per-subscriber platform filtering happens inside `send_daily_emails`.
    """
    unsent = get_unsent_giveaways(session)
    if not unsent:
        return DigestResult([], [])
    subscribers = list(session.exec(select(Subscriber)).all())
    send_daily_emails(unsent, subscribers, base_url)
    mark_as_sent(session, unsent)
    return DigestResult(unsent, subscribers)
