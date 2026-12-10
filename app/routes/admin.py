"""API do painel Admin: diagnóstico de RAG, perfis de provider e reindexação."""

import json
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from config import load_config
from rag import diagnostico_rag, embed_texto, get_embeddings_diagnostico, reindex

router = APIRouter(prefix="/api/admin")

PROVIDERS_DIR = Path(__file__).parent.parent / "providers"


@router.get("/rag-diagnostico")
def api_rag_diagnostico():
    try:
        return diagnostico_rag()
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.get("/rag-embeddings")
def api_rag_embeddings(query: str = ""):
    if not query.strip():
        return JSONResponse(status_code=400, content={"error": "Parâmetro 'query' é obrigatório"})
    try:
        return get_embeddings_diagnostico(query, load_config())
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.get("/rag-embed-texto")
def api_rag_embed_texto(texto: str = ""):
    if not texto.strip():
        return JSONResponse(status_code=400, content={"error": "Parâmetro 'texto' é obrigatório"})
    try:
        return embed_texto(texto, load_config())
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.get("/providers")
def api_list_providers():
    if not PROVIDERS_DIR.is_dir():
        return []
    return sorted(f.name for f in PROVIDERS_DIR.glob("*.json"))


@router.get("/providers/{filename}")
def api_get_provider(filename: str):
    path = PROVIDERS_DIR / filename
    if not path.is_file() or not path.suffix == ".json" or ".." in filename:
        return JSONResponse(status_code=404, content={"error": "not found"})
    return json.loads(path.read_text(encoding="utf-8"))


@router.post("/reindex-rag")
def api_reindex_rag():
    try:
        n = reindex(load_config())
        return {"ok": True, "chunks": n}
    except Exception as e:
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})
