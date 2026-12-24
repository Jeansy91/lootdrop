"""Subscriber lifecycle: validation, creation, lookup, preferences and removal."""
from typing import List, Optional

from sqlmodel import Session, select

from ..i18n import normalize_lang
from ..models import Subscriber
from .platforms import SYSTEM_GROUPS

MAX_EMAIL_LEN = 254


def is_valid_email(value: str) -> bool:
    """Linear-time email sanity check (no regex, so no ReDoS)."""
    if len(value) > MAX_EMAIL_LEN or any(c.isspace() for c in value):
        return False
    local, sep, domain = value.partition("@")
    if not sep or not local or "@" in domain:
        return False
    host, dot, tld = domain.rpartition(".")
    return bool(dot and host and tld)


def serialize_platforms(platforms: List[str]) -> str:
    """Comma-separated list of the known system groups; an empty result means all platforms."""
    return ",".join(g for g in platforms if g in SYSTEM_GROUPS)


def get_by_id(session: Session, subscriber_id: int) -> Optional[Subscriber]:
    return session.get(Subscriber, subscriber_id)


def get_by_email(session: Session, email: str) -> Optional[Subscriber]:
    return session.exec(select(Subscriber).where(Subscriber.email == email)).first()


def get_by_token(session: Session, token: str) -> Optional[Subscriber]:
    return session.exec(select(Subscriber).where(Subscriber.token == token)).first()


def create_subscriber(
    session: Session, email: str, language: str, platforms: List[str]
) -> Subscriber:
    """Store a new subscriber. Unknown languages fall back to German, unknown platforms are dropped."""
    subscriber = Subscriber(
        email=email,
        language=normalize_lang(language),
        subscriber_platforms=serialize_platforms(platforms),
    )
    session.add(subscriber)
    session.commit()
    return subscriber


def update_preferences(
    session: Session, subscriber: Subscriber, language: str, platforms: List[str]
) -> None:
    subscriber.language = normalize_lang(language)
    subscriber.subscriber_platforms = serialize_platforms(platforms)
    session.add(subscriber)
    session.commit()


def delete(session: Session, subscriber: Subscriber) -> None:
    session.delete(subscriber)
    session.commit()
