"""Shared Jinja2 environment and the context every page template expects."""
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from .i18n import get_lang, t

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def base_context(request: Request, lang: str | None = None, **extra) -> dict:
    """Common template context: request, language and the `t` translator.

    `lang` defaults to the language resolved from cookie / Accept-Language.
    """
    if lang is None:
        lang = get_lang(request)
    return {"request": request, "lang": lang, "t": lambda key: t(lang, key), **extra}


def render(request: Request, name: str, lang: str | None = None, **extra):
    """Render `name` with the common context plus `extra` variables."""
    return templates.TemplateResponse(
        request=request,
        name=name,
        context=base_context(request, lang, **extra),
    )
