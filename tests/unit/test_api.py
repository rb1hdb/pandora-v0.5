"""Caracterização da API/páginas do main.py (sem LLM; lifespan não é executado)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main

CONFIG = Path(main.__file__).parent / "config.json"


@pytest.fixture()
def client():
    original = CONFIG.read_bytes()
    try:
        yield TestClient(main.app)
    finally:
        CONFIG.write_bytes(original)


@pytest.mark.parametrize("path", ["/chat", "/admin", "/cursos", "/help"])
def test_paginas(client, path):
    assert client.get(path).status_code == 200


def test_root_redireciona_para_chat(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/chat"


def test_config_get_igual_ao_arquivo(client):
    assert client.get("/api/config").json() == json.loads(CONFIG.read_text(encoding="utf-8"))


def test_config_post_persiste(client):
    cfg = client.get("/api/config").json()
    cfg["llm"]["temperature"] = 0.5
    assert client.post("/api/config", json=cfg).status_code == 200
    assert json.loads(CONFIG.read_text(encoding="utf-8"))["llm"]["temperature"] == 0.5


def test_providers_lista_e_le(client):
    nomes = client.get("/api/admin/providers").json()
    assert nomes and all(n.endswith(".json") for n in nomes)
    assert not any("ollama-local" in n for n in nomes)
    for n in nomes:
        assert "llm" in client.get(f"/api/admin/providers/{n}").json()


def test_provider_inexistente_404(client):
    assert client.get("/api/admin/providers/nao-existe.json").status_code == 404


def test_rag_endpoints_validam_parametro(client):
    assert client.get("/api/admin/rag-embeddings").status_code == 400
    assert client.get("/api/admin/rag-embed-texto").status_code == 400


def test_perfis_usam_so_providers_suportados():
    from providers import PROVIDERS
    pasta = Path(main.__file__).parent / "providers"
    for f in pasta.glob("*.json"):
        cfg = json.loads(f.read_text(encoding="utf-8"))
        for secao in (cfg["llm"], cfg["judge"], cfg["rag"]["embedding"]):
            assert secao["provider"] in PROVIDERS, f.name


def test_json_do_judge_aceita_quebra_de_linha_crua():
    # regressão: judge devolve string com \n literal → json.loads estrito falha (fail-open)
    assert json.loads('{"safe": false, "reason": "a\nb"}', strict=False)["safe"] is False
