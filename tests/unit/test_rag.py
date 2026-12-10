"""Caracterização de rag.py: cosseno e chunking."""

import pytest

from rag import _chunk_document, _cosine


def test_cosine_basico():
    assert _cosine([1, 0], [1, 0]) == pytest.approx(1.0)
    assert _cosine([1, 0], [0, 1]) == pytest.approx(0.0)
    assert _cosine([1, 0], [-1, 0]) == pytest.approx(-1.0)


def test_cosine_vetor_zero():
    assert _cosine([0, 0], [1, 1]) == 0.0


def test_chunk_sem_h2_e_um_chunk_so():
    chunks = _chunk_document("# Titulo\n\ncorpo", "a.md")
    assert len(chunks) == 1
    assert chunks[0]["source"] == "a.md"
    assert chunks[0]["text"].startswith("[documento: a.md]")
    assert "# Titulo" in chunks[0]["text"]


def test_chunk_um_por_h2_com_h1_e_preambulo():
    texto = "# Doc\n\npreambulo\n\n## A\nconteudo a\n\n## B\nconteudo b\n"
    chunks = _chunk_document(texto, "d.md")
    assert len(chunks) == 2
    for c, titulo in zip(chunks, ("## A", "## B")):
        assert "# Doc" in c["text"] and "preambulo" in c["text"] and titulo in c["text"]
    assert "conteudo b" not in chunks[0]["text"]


def test_chunk_vazio():
    assert _chunk_document("", "x.md") == []
