"""Limpador de planilha de produtos para importação no catálogo do iFood."""

__version__ = "1.1.0"

from .config import Config
from .rules import limpar

__all__ = ["Config", "limpar", "__version__"]
