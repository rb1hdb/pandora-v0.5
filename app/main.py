"""Pandora v0.5 — app FastAPI (porta 55000). Rotas em routes/, inicialização em startup.py."""

import logging
import sys
import traceback
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from config import load_config
from logger import init_logger
from rag import ensure_indexed
from routes import admin, api, pages
from startup import preflight, print_banner, probe_url, run_health

BASE_DIR = Path(__file__).parent

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
log = logging.getLogger("pandora")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_logger(BASE_DIR)
    except Exception as e:
        log.error("[Pandora] ✗ Logger falhou: %s", e)

    # Pré-check do MCP no lifespan (garante que está UP antes do App subir)
    cfg = load_config()
    mcp_health_url = cfg.get("mcp", {}).get("base_url", "").rstrip("/") + "/health"
    if mcp_health_url:
        if not probe_url(mcp_health_url, timeout=5):
            log.error("[Pandora] ✗ MCP não está UP em %s", mcp_health_url)
            log.error("[Pandora]   Inicie o MCP Server: cd 'mcp-server' && source ../.venv/bin/activate && python3 server.py")
            sys.exit(1)

    try:
        ensure_indexed()
    except Exception as e:
        log.error("[Pandora] ✗ RAG — falha na indexação: %s", e)

    print_banner(run_health(cfg), cfg.get("app", {}).get("port", 55000))
    yield


app = FastAPI(title="Pandora", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.include_router(pages.router)
app.include_router(api.router)
app.include_router(admin.router)


# Exception handler global: loga o traceback completo e devolve mensagem legível ao frontend
# (sem ele o FastAPI devolve HTTP 500 com body genérico, sem info para diagnóstico).
@app.exception_handler(Exception)
async def _global_exception_handler(request: Request, exc: Exception):
    log.error("[Pandora] ✗ Exceção não tratada em %s %s: %s: %s",
              request.method, request.url.path, type(exc).__name__, exc)
    log.error(traceback.format_exc())
    return JSONResponse(status_code=500, content={"error": f"{type(exc).__name__}: {exc}"})


if __name__ == "__main__":
    import uvicorn
    port = preflight()
    try:
        uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
    except Exception as e:
        log.error("[Pandora] ✗ Falha fatal ao iniciar servidor: %s", e)
        sys.exit(1)
