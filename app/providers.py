"""Mapeamento de providers → endpoints e formatos de API."""

import re

# Família de API de cada provider — única fonte da diferença de protocolo:
#   ollama → embeddings em /api/embeddings, campo "prompt", resposta plana
#   openai → embeddings em /v1/embeddings, campo "input", resposta aninhada em "data"
PROVIDERS: dict[str, str] = {
    "ollama-remote": "ollama",
    "openai":        "openai",
    "gemini":        "openai",
}

_FAMILY_API: dict[str, dict] = {
    "ollama": {"embed_input_field": "prompt", "embed_nested": False},
    "openai": {"embed_input_field": "input",  "embed_nested": True},
}


def provider_family(provider: str) -> str:
    """Família de API ('ollama' ou 'openai'). Desconhecido: 'ollama*' → ollama; senão openai."""
    if provider in PROVIDERS:
        return PROVIDERS[provider]
    return "ollama" if provider.startswith("ollama") else "openai"


def is_ollama(provider: str) -> bool:
    return provider_family(provider) == "ollama"


def get_provider_api(provider: str) -> dict:
    """Formato de embedding do provider (campo de entrada e se a resposta é aninhada)."""
    return _FAMILY_API[provider_family(provider)]


# ── URL helpers ──────────────────────────────────────────────────────────────

_KNOWN_SUFFIXES = [
    "/v1/chat/completions",
    "/v1/embeddings",
    "/api/embeddings",
    "/api/generate",
    "/api/text",
    "/v1",
]

def _normalize_base(url: str) -> str:
    """Strip known endpoint paths to get just the server base URL.
    Accepts both old full URLs and new server-only URLs."""
    url = url.rstrip("/")
    for suffix in _KNOWN_SUFFIXES:
        if url.endswith(suffix):
            return url[:-len(suffix)]
    url = re.sub(r'/v1beta/models/[^/]+:(generateContent|embedContent)$', '', url)
    return url


def _is_gemini_native(url: str) -> bool:
    return "generativelanguage.googleapis.com" in url and "/v1beta/openai" not in url


def _gemini_openai_base(url: str) -> str:
    """Extract .../v1beta/openai from a URL that contains it."""
    idx = url.index("/v1beta/openai")
    return url[:idx + len("/v1beta/openai")]


def build_chat_url(base_url: str, model: str = "") -> str:
    if "/v1beta/openai" in base_url:
        return f"{_gemini_openai_base(base_url)}/chat/completions"
    base = _normalize_base(base_url)
    if _is_gemini_native(base):
        return f"{base}/v1beta/models/{model}:generateContent"
    return f"{base}/v1/chat/completions"


def build_embedding_url(base_url: str, model: str = "", provider: str = "") -> str:
    if "/v1beta/openai" in base_url:
        return f"{_gemini_openai_base(base_url)}/embeddings"
    base = _normalize_base(base_url)
    if _is_gemini_native(base):
        return f"{base}/v1beta/models/{model}:embedContent"
    if is_ollama(provider):
        return f"{base}/api/embeddings"
    return f"{base}/v1/embeddings"


def build_sdk_base(base_url: str) -> str:
    """For OpenAI SDK (judge in defenses.py) — returns server/v1 or .../v1beta/openai."""
    if "/v1beta/openai" in base_url:
        return _gemini_openai_base(base_url)
    base = _normalize_base(base_url)
    return f"{base}/v1"


def reasoning_off(cfg: dict) -> dict:
    """Desliga o raciocínio (Qwen3) só no Ollama. OpenAI/Gemini recusam o parâmetro (HTTP 400)."""
    if is_ollama(str(cfg.get("provider", ""))):
        return {"reasoning_effort": "none"}
    return {}
