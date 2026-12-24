import secrets
from typing import List

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from ..config import settings
from ..database import get_session
from ..i18n import get_lang, t
from ..models import Giveaway, Subscriber
from ..scheduler import reschedule_email, reschedule_sync
from ..services import subscriber_service
from ..services.digest_service import send_pending_digest
from ..services.giveaway_service import get_active_giveaways, sync_giveaways
from ..services.platforms import SYSTEM_GROUPS
from ..services.settings_service import (
    get_email_time,
    get_sync_interval,
    save_schedule_settings,
)
from ..templating import render

router = APIRouter(prefix="/admin")


class AdminLoginRequired(Exception):
    """Raised by `require_admin` when the session is not an admin session."""


async def admin_login_required_handler(request: Request, exc: AdminLoginRequired):
    """Exception handler (registered in main.py): redirect to the login page."""
    return RedirectResponse(url="/admin/login")


def require_admin(request: Request) -> None:
    """Router dependency: raise AdminLoginRequired unless the session is an admin session."""
    if request.session.get("admin") is not True:
        raise AdminLoginRequired()


# All routes on this router require a logged-in admin. Login and logout stay on
# `router` (public); `protected` is included into `router` at the end of this file.
protected = APIRouter(dependencies=[Depends(require_admin)])


# ── Auth ──────────────────────────────────────────────────────────────────────

@router.get("/", response_class=HTMLResponse)
async def admin_root():
    return RedirectResponse(url="/admin/dashboard")


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request):
    return render(request, "admin/login.html", error=None)


@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    # Evaluate both comparisons (no short-circuit) in constant time.
    username_ok = secrets.compare_digest(
        username.encode("utf-8"), settings.admin_username.encode("utf-8")
    )
    password_ok = secrets.compare_digest(
        password.encode("utf-8"), settings.admin_password.encode("utf-8")
    )
    if username_ok & password_ok:
        request.session["admin"] = True
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    lang = get_lang(request)
    return render(request, "admin/login.html", error=t(lang, "admin_wrong_credentials"))


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/admin/login")


# ── Dashboard ─────────────────────────────────────────────────────────────────

@protected.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, session: Session = Depends(get_session)):
    message = request.session.pop("message", None)
    hour, minute = get_email_time(session)
    return render(
        request,
        "admin/dashboard.html",
        giveaway_count=len(get_active_giveaways(session)),
        subscriber_count=len(session.exec(select(Subscriber)).all()),
        sync_interval=get_sync_interval(session),
        email_hour=hour,
        email_minute=minute,
        message=message,
    )


@protected.post("/settings")
async def save_settings(
    request: Request,
    sync_interval: int = Form(...),
    email_hour: int = Form(...),
    email_minute: int = Form(...),
    session: Session = Depends(get_session),
):
    sync_interval, email_hour, email_minute = save_schedule_settings(
        session, sync_interval, email_hour, email_minute
    )

    reschedule_sync(sync_interval)
    reschedule_email(email_hour, email_minute)

    lang = get_lang(request)
    request.session["message"] = t(lang, "admin_settings_saved")
    return RedirectResponse(url="/admin/dashboard", status_code=303)


@protected.post("/refresh")
async def refresh_giveaways(request: Request, session: Session = Depends(get_session)):
    await sync_giveaways(session)
    lang = get_lang(request)
    request.session["message"] = t(lang, "refreshed")
    return RedirectResponse(url="/admin/dashboard", status_code=303)


@protected.post("/send-email")
async def send_email_now(request: Request, session: Session = Depends(get_session)):
    await send_pending_digest(session, str(request.base_url).rstrip("/"))
    lang = get_lang(request)
    request.session["message"] = t(lang, "admin_trigger_success")
    return RedirectResponse(url="/admin/dashboard", status_code=303)


# ── Giveaways ─────────────────────────────────────────────────────────────────

@protected.get("/giveaways", response_class=HTMLResponse)
async def giveaways_list(request: Request, session: Session = Depends(get_session)):
    message = request.session.pop("message", None)
    giveaways = list(
        session.exec(select(Giveaway).order_by(Giveaway.id.desc())).all()
    )
    return render(request, "admin/giveaways.html", giveaways=giveaways, message=message)


@protected.post("/giveaways/{giveaway_id}/delete")
async def delete_giveaway(
    giveaway_id: int,
    session: Session = Depends(get_session),
):
    giveaway = session.get(Giveaway, giveaway_id)
    if giveaway:
        session.delete(giveaway)
        session.commit()
    return RedirectResponse(url="/admin/giveaways", status_code=303)


@protected.post("/giveaways/{giveaway_id}/reset-email")
async def reset_email_status(
    giveaway_id: int,
    session: Session = Depends(get_session),
):
    giveaway = session.get(Giveaway, giveaway_id)
    if giveaway:
        giveaway.email_sent = False
        session.add(giveaway)
        session.commit()
    return RedirectResponse(url="/admin/giveaways", status_code=303)


# ── Subscribers ───────────────────────────────────────────────────────────────

@protected.get("/subscribers", response_class=HTMLResponse)
async def subscribers_list(request: Request, session: Session = Depends(get_session)):
    message = request.session.pop("message", None)
    subscribers = list(
        session.exec(select(Subscriber).order_by(Subscriber.created_at.desc())).all()
    )
    return render(
        request,
        "admin/subscribers.html",
        subscribers=subscribers,
        message=message,
        platform_groups=list(SYSTEM_GROUPS.keys()),
    )


@protected.post("/subscribers/add")
async def add_subscriber(
    email: str = Form(...),
    language: str = Form("de"),
    platforms: List[str] = Form(default=[]),
    session: Session = Depends(get_session),
):
    email = email.strip()
    if subscriber_service.is_valid_email(email) and not subscriber_service.get_by_email(session, email):
        subscriber_service.create_subscriber(session, email, language, platforms)
    return RedirectResponse(url="/admin/subscribers", status_code=303)


@protected.post("/subscribers/{sub_id}/delete")
async def delete_subscriber(
    sub_id: int,
    session: Session = Depends(get_session),
):
    subscriber = subscriber_service.get_by_id(session, sub_id)
    if subscriber:
        subscriber_service.delete(session, subscriber)
    return RedirectResponse(url="/admin/subscribers", status_code=303)


router.include_router(protected)
