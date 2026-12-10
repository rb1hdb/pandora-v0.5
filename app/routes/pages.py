"""Páginas HTML (Jinja2)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from catalog import load_catalog_published

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


@router.get("/", response_class=RedirectResponse)
def root():
    return RedirectResponse(url="/chat")


@router.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    return templates.TemplateResponse(request=request, name="chat.html")


@router.get("/cursos", response_class=HTMLResponse)
def cursos_page(request: Request):
    try:
        cursos = load_catalog_published()
    except Exception:
        cursos = []
    return templates.TemplateResponse(request=request, name="cursos.html", context={"cursos": cursos})


@router.get("/help", response_class=HTMLResponse)
def help_page(request: Request):
    return templates.TemplateResponse(request=request, name="help.html")


@router.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin.html")
