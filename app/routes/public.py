import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session

from ..database import get_session
from ..i18n import get_lang, is_supported_lang
from ..services.card_meta import card_meta
from ..services.giveaway_service import get_active_giveaways
from ..services.platforms import STORE_GROUPS, SYSTEM_GROUPS
from ..templating import render

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    lang: str = None,
    session: Session = Depends(get_session),
):
    current_lang = lang if is_supported_lang(lang) else get_lang(request)
    giveaways = get_active_giveaways(session)
    response = render(
        request,
        "index.html",
        lang=current_lang,
        giveaways=giveaways,
        meta={g.id: card_meta(g, current_lang) for g in giveaways},
        system_groups=sorted(SYSTEM_GROUPS.keys(), key=str.casefold),
        store_groups=sorted(STORE_GROUPS.keys(), key=str.casefold),
        system_groups_json=json.dumps(SYSTEM_GROUPS),
        store_groups_json=json.dumps(STORE_GROUPS),
    )
    if is_supported_lang(lang):
        response.set_cookie("lang", lang, max_age=60 * 60 * 24 * 365, httponly=True)
    return response
