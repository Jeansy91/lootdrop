from typing import List
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session

from ..database import get_session
from ..i18n import get_lang, t
from ..services import subscriber_service
from ..services.platforms import SYSTEM_GROUPS
from ..templating import render

router = APIRouter()

_ALL_GROUPS = sorted(SYSTEM_GROUPS.keys(), key=str.casefold)


def _render(request: Request, name: str, **extra):
    return render(request, name, platform_groups=_ALL_GROUPS, **extra)


@router.get("/subscribe", response_class=HTMLResponse)
async def subscribe_form(request: Request):
    return _render(
        request, "subscribe.html",
        message=None, error=False, selected_platforms=_ALL_GROUPS,
    )


@router.post("/subscribe", response_class=HTMLResponse)
async def subscribe(
    request: Request,
    email: str = Form(...),
    language: str = Form("de"),
    platforms: List[str] = Form(default=[]),
    session: Session = Depends(get_session),
):
    lang = get_lang(request)

    if not subscriber_service.is_valid_email(email):
        return _render(
            request, "subscribe.html",
            message=t(lang, "subscribe_invalid"),
            error=True, selected_platforms=platforms or _ALL_GROUPS,
        )

    if subscriber_service.get_by_email(session, email):
        return _render(
            request, "subscribe.html",
            message=t(lang, "subscribe_exists"),
            error=True, selected_platforms=platforms or _ALL_GROUPS,
        )

    # Leere Auswahl = alle Plattformen
    subscriber_service.create_subscriber(session, email, language, platforms)

    return _render(
        request, "subscribe.html",
        message=t(lang, "subscribe_success"),
        error=False, selected_platforms=platforms or _ALL_GROUPS,
    )


@router.get("/unsubscribe", response_class=HTMLResponse)
async def preferences_page(
    request: Request,
    token: str = None,
    saved: bool = False,
    done: bool = False,
    session: Session = Depends(get_session),
):
    if done:
        return _render(request, "unsubscribe.html", subscriber=None, invalid=False, saved=False, unsubscribed=True)

    if not token:
        return _render(request, "unsubscribe.html", subscriber=None, invalid=True, saved=False, unsubscribed=False)

    subscriber = subscriber_service.get_by_token(session, token)

    if not subscriber:
        return _render(request, "unsubscribe.html", subscriber=None, invalid=True, saved=False, unsubscribed=False)

    return _render(request, "unsubscribe.html", subscriber=subscriber, invalid=False, saved=saved, unsubscribed=False)


@router.post("/unsubscribe/save")
async def save_preferences(
    request: Request,
    token: str = Form(...),
    language: str = Form("de"),
    platforms: List[str] = Form(default=[]),
    session: Session = Depends(get_session),
):
    subscriber = subscriber_service.get_by_token(session, token)

    if not subscriber:
        return RedirectResponse(url="/unsubscribe", status_code=303)

    subscriber_service.update_preferences(session, subscriber, language, platforms)

    # Use the token stored in the DB (not the request value) and URL-encode it.
    return RedirectResponse(
        url=f"/unsubscribe?token={quote(subscriber.token, safe='')}&saved=1",
        status_code=303,
    )


@router.post("/unsubscribe")
async def do_unsubscribe(
    request: Request,
    token: str = Form(...),
    session: Session = Depends(get_session),
):
    subscriber = subscriber_service.get_by_token(session, token)

    if subscriber:
        subscriber_service.delete(session, subscriber)

    return RedirectResponse(url="/unsubscribe?done=1", status_code=303)
