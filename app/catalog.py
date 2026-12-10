"""Catálogo de cursos/vídeos publicados (lido de mcp-server/catalog.json)."""

import json
from pathlib import Path

CATALOG_PATH = Path(__file__).parent.parent / "mcp-server" / "catalog.json"


def load_catalog_published() -> list[dict]:
    data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return [
        {**c, "videos": [v for v in c["videos"] if v["status"] == "publicado"]}
        for c in data.get("cursos", [])
    ]
