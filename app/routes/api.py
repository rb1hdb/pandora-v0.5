"""API pública: health, chat, config e catálogo."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from catalog import load_catalog_published
from config import load_config, save_config
from llm_wrapper import chat, invalidate_tools_cache
from rag import invalidate_index
from startup import run_health

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    history: list = []


@router.get("/health")
def health_endpoint():
    """Status de todos os componentes (diagnóstico rápido)."""
    return run_health(load_config())


@router.post("/api/chat")
def api_chat(req: ChatRequest):
    return {"response": chat(req.message, req.history or None)}


@router.get("/api/config")
def api_get_config():
    return load_config()


@router.post("/api/config")
async def api_set_config(request: Request):
    data = await request.json()
    try:
        old = load_config()
    except Exception:
        old = {}
    save_config(data)

    invalidated: list[str] = []

    if data.get("rag", {}).get("embedding") != old.get("rag", {}).get("embedding"):
        invalidate_index()
        invalidated.append("rag_index")

    if data.get("mcp", {}).get("base_url") != old.get("mcp", {}).get("base_url"):
        invalidate_tools_cache()
        invalidated.append("mcp_tools")

    needs_restart: list[str] = []
    if data.get("app", {}).get("port") != old.get("app", {}).get("port"):
        needs_restart.append("app.port")

    return {"ok": True, "invalidated": invalidated, "needs_restart": needs_restart}


@router.get("/api/cursos")
def api_cursos():
    try:
        return {"cursos": load_catalog_published()}
    except Exception as e:
        return JSONResponse(status_code=503, content={"error": str(e)})
