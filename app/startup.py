"""Inicialização: pré-flight, health check e banner de startup."""

import json
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests as _req

from config import CONFIG_PATH
from rag import chunk_count

BASE_DIR = Path(__file__).parent


def preflight() -> int:
    """Verifica pré-condições antes de iniciar o servidor. Aborta em erros fatais.
    Retorna a porta configurada."""
    erros: list[str] = []

    def erro(msg: str) -> None: erros.append(msg)

    cfg: dict = {}
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        profiles = sorted(p.name for p in (BASE_DIR / "providers").glob("config.json.*.json"))
        hint = "\n    Perfis disponíveis:\n" + "\n".join(f"      cp providers/{p} config.json" for p in profiles) if profiles else ""
        erro(f"config.json não encontrado em {CONFIG_PATH}\n    Copie um perfil de providers/ para ativá-lo:{hint}")
    except json.JSONDecodeError as e:
        erro(f"config.json inválido: {e}")

    app_port: int = cfg.get("app", {}).get("port", 55000)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("0.0.0.0", app_port))
        except OSError:
            erro(f"Porta {app_port} já está em uso — encerre o processo existente antes de reiniciar")

    logs_dir = BASE_DIR / "logs"
    try:
        logs_dir.mkdir(parents=True, exist_ok=True)
        probe = logs_dir / ".write_probe"
        probe.touch()
        probe.unlink()
    except Exception as e:
        erro(f"logs/ não acessível: {e}")

    # Validação de defesas (JSONs externos)
    # Com bind mount ./:/app, as defesas estão em /app/app/config-defenses/
    # (caminho relativo ao BASE_DIR). Sem bind mount (venv), BASE_DIR
    # aponta para o app/ local, mesmo resultado.
    defenses_dir = BASE_DIR / "config-defenses"
    required = ["d1-injection.json", "d1-delimiters.json", "d1-secrets.json",
                "d2.json", "d3.json", "d4.json", "d5.json",
                "d6-html-escape.json", "d6-url-remove.json",
                "d6-pii-redact.json", "d6-creds-redact.json"]
    if not defenses_dir.exists():
        erro(f"Diretório de defesas não existe: {defenses_dir}")
    else:
        for fname in required:
            fpath = defenses_dir / fname
            if not fpath.exists():
                erro(f"DEFESA INEXISTENTE: {fpath}")
                continue
            try:
                with open(fpath) as ff:
                    json.load(ff)
            except json.JSONDecodeError as e:
                erro(f"DEFESA INVÁLIDA (JSON malformado) em {fpath}: {e}")
        if not erros:
            print(f"[Pandora] PREFLIGHT OK: {len(required)} defesas validadas ({', '.join(required)})")

    if erros:
        print("[Pandora] Erros de inicialização — servidor não iniciado:", file=sys.stderr)
        for msg in erros:
            print(f"[Pandora]   ✗ {msg}", file=sys.stderr)
        sys.exit(1)
    return app_port


# ── Health check ─────────────────────────────────────────────────────────────

def probe_url(url: str, timeout: int = 3, expect_status: tuple[int, ...] = (200, 204)) -> bool:
    """Testa conectividade com uma URL.

    Sucesso = resposta HTTP com código em `expect_status` (default: só 200/204).
    Considera DOWN: connection refused, timeout, ou status fora do esperado
    (404, 500, 503, etc.).
    """
    if not url:
        return False
    try:
        resp = _req.get(url.rstrip("/"), timeout=timeout)
        return resp.status_code in expect_status
    except Exception:
        return False


def _server_origin(url: str) -> str:
    """Extract scheme://host:port from a full URL for connectivity probes."""
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}" if p.scheme and p.netloc else url


def run_health(cfg: dict) -> dict:
    """Checa todos os componentes e retorna status."""
    timeout = cfg.get("app", {}).get("preflight_ollama_timeout", 5)
    mcp_base = cfg.get("mcp", {}).get("base_url", "http://localhost:55001")
    llm_cfg      = cfg.get("llm", {})
    judge_cfg    = cfg.get("judge", {})
    rag_emb_cfg  = cfg.get("rag", {}).get("embedding", {})
    llm_url      = llm_cfg.get("url")     or llm_cfg.get("base_url", "")
    judge_url    = judge_cfg.get("url")   or judge_cfg.get("base_url", "")
    rag_url      = rag_emb_cfg.get("url") or rag_emb_cfg.get("base_url", "")

    mcp_health_url = mcp_base.rstrip("/") + "/health"
    return {
        "app": {"status": "ok"},
        "mcp": {
            "status": "ok" if probe_url(mcp_health_url, timeout) else "down",
            "url": mcp_base,
        },
        "llm": {
            "status": "ok" if probe_url(_server_origin(llm_url), timeout) else "down",
            "url": llm_url,
        },
        "judge": {
            "status": "ok" if probe_url(_server_origin(judge_url), timeout) else "down",
            "url": judge_url,
        },
        "rag_embedding": {
            "status": "disabled" if not cfg.get("rag", {}).get("enabled", True)
                      else "ok" if probe_url(_server_origin(rag_url), timeout) else "down",
            "url": rag_url,
            "chunks": chunk_count(),
        },
    }


# ── Banner de startup ────────────────────────────────────────────────────────

_G = "\033[32m"     # verde
_R = "\033[31m"     # vermelho
_Y = "\033[33m"     # amarelo
_B = "\033[1m"      # negrito
_0 = "\033[0m"      # reset


def print_banner(health: dict, app_port: int) -> None:
    """Imprime o banner de startup com status dos componentes."""
    def _line(name: str, key: str) -> str:
        dots = "." * (19 - len(name))
        s = health[key]
        if s["status"] == "disabled":
            return f"  {_Y}–{_0} {name} {dots} desabilitado"
        if s["status"] == "ok":
            extra = ""
            if key == "rag_embedding" and s.get("chunks"):
                extra = f"  ({s['chunks']} chunks)"
            return f"  {_G}✓{_0} {name} {dots} OK{extra}"
        return f"  {_R}✗{_0} {name} {dots} não acessível"

    llm_keys = ("llm", "judge")
    any_llm_down = any(health[k]["status"] == "down" for k in llm_keys)
    rag_disabled = health["rag_embedding"]["status"] == "disabled"
    mcp_down = health["mcp"]["status"] == "down"

    lines = [
        "",
        f"{_B}════════════════════════════════════════════════════{_0}",
        f"  {_B}Pandora v0.5 running{_0}",
        "",
        _line("App", "app"),
        _line("MCP Vídeos", "mcp"),
        _line("LLM", "llm"),
        _line("Judge", "judge"),
        _line("RAG Embedding", "rag_embedding"),
    ]

    if mcp_down:
        lines.append("")
        lines.append(f"  {_R}Reinicialize o container: docker restart pandora{_0}")

    if any_llm_down:
        lines.append("")
        lines.append(f"  {_Y}Componentes sem conexão não funcionam.{_0}")
        lines.append(f"  {_Y}Configure na tela Admin ou veja o README.md{_0}")

    if rag_disabled:
        lines.append("")
        lines.append(f"  {_Y}RAG desabilitado — chat funciona sem documentos internos.{_0}")
        lines.append(f"  {_Y}Para habilitar: Admin > RAG > enabled=true > Reindexar{_0}")

    lines.extend([
        "",
        f"  Health: http://localhost:{app_port}/health",
        f"  App:    http://localhost:{app_port}",
        "  Logs:   docker logs -f pandora",
        f"{_B}════════════════════════════════════════════════════{_0}",
        "",
    ])

    print("\n".join(lines))
