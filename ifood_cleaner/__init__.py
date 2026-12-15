"""Limpa a planilha de produtos de qualquer loja e prepara o catálogo do iFood."""

__version__ = "3.0.0"

from .motor import Opcoes, decidir, detectar_colunas
from .rules import Resultado, limpar

__all__ = ["Opcoes", "Resultado", "decidir", "detectar_colunas", "limpar", "__version__"]
