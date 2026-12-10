"""Caracterização de providers.py: URLs e formato de API por provider."""

import pytest

from providers import (
    build_chat_url, build_embedding_url, build_sdk_base,
    get_provider_api, is_ollama, provider_family, reasoning_off,
)

OLLAMA = "http://10.0.0.30:11434"
GEMINI_OPENAI = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_NATIVE = "https://generativelanguage.googleapis.com"
OPENAI = "https://api.openai.com"


@pytest.mark.parametrize("base", [OLLAMA, OLLAMA + "/", OLLAMA + "/v1", OLLAMA + "/v1/chat/completions"])
def test_chat_url_normaliza_ollama(base):
    assert build_chat_url(base) == OLLAMA + "/v1/chat/completions"


def test_chat_url_gemini_openai_compat():
    assert build_chat_url(GEMINI_OPENAI + "/chat/completions") == GEMINI_OPENAI + "/chat/completions"


def test_chat_url_gemini_nativo():
    assert build_chat_url(GEMINI_NATIVE, "gem-x") == GEMINI_NATIVE + "/v1beta/models/gem-x:generateContent"


def test_embedding_url_ollama_usa_api_embeddings():
    assert build_embedding_url(OLLAMA, provider="ollama-remote") == OLLAMA + "/api/embeddings"


def test_embedding_url_openai_usa_v1_embeddings():
    assert build_embedding_url(OPENAI, provider="openai") == OPENAI + "/v1/embeddings"


def test_embedding_url_gemini():
    assert build_embedding_url(GEMINI_OPENAI) == GEMINI_OPENAI + "/embeddings"
    assert build_embedding_url(GEMINI_NATIVE, "emb") == GEMINI_NATIVE + "/v1beta/models/emb:embedContent"


def test_sdk_base():
    assert build_sdk_base(OLLAMA + "/v1/chat/completions") == OLLAMA + "/v1"
    assert build_sdk_base(GEMINI_OPENAI + "/chat/completions") == GEMINI_OPENAI


def test_reasoning_off_so_no_ollama():
    assert reasoning_off({"provider": "ollama-remote"}) == {"reasoning_effort": "none"}
    assert reasoning_off({"provider": "openai"}) == {}
    assert reasoning_off({"provider": "gemini"}) == {}
    assert reasoning_off({}) == {}


def test_formato_de_api():
    assert get_provider_api("ollama-remote")["embed_input_field"] == "prompt"
    assert get_provider_api("ollama-remote")["embed_nested"] is False
    for p in ("openai", "gemini", "desconhecido"):
        api = get_provider_api(p)
        assert api["embed_input_field"] == "input"
        assert api["embed_nested"] is True


def test_familia_dos_providers():
    assert provider_family("ollama-remote") == "ollama"
    assert provider_family("openai") == provider_family("gemini") == "openai"
    assert provider_family("ollama") == "ollama"       # nome genérico ollama*
    assert provider_family("qualquer-coisa") == "openai"
    assert is_ollama("ollama-remote") and not is_ollama("gemini")


def test_default_consistente_entre_url_e_formato():
    # provider "ollama" (default de rag._embed) usa URL e campo do mesmo formato
    assert build_embedding_url(OLLAMA, provider="ollama").endswith("/api/embeddings")
    assert get_provider_api("ollama")["embed_input_field"] == "prompt"
