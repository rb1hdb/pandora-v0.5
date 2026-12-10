"""Põe app/ no sys.path para os testes importarem os módulos da aplicação."""

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP_DIR))
