"""Configuração do limpador: nomes de colunas e palavras-chave das regras.

Tudo aqui pode ser sobrescrito por um arquivo TOML (veja config.example.toml),
assim o mesmo código serve para exportações de sistemas diferentes.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass
class Columns:
    nome: str = "Descrição"
    estoque: str = "Estoque"
    codigo_barras: str = "Código de Barras"
    codigo_plu: str = "Código Plu"
    status: str = "Status"
    canal: str = "Canal"


@dataclass
class Config:
    columns: Columns = field(default_factory=Columns)
    canal_padrao: str = "iFood App"
    status_ativo: str = "Ativo"
    status_inativo: str = "Inativo"
    # Itens de serviço/controle interno que não são produtos de verdade
    palavras_servico: list[str] = field(default_factory=lambda: ["TAXA", "VALE", "AVULSO"])
    # Itens que devem sair do catálogo de vez
    palavras_remover: list[str] = field(default_factory=lambda: ["COPÃO"])

    @classmethod
    def load(cls, path: str | Path | None) -> "Config":
        cfg = cls()
        if path is None:
            return cfg
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        for key, value in data.get("columns", {}).items():
            if key not in {f.name for f in fields(Columns)}:
                raise ValueError(f"Coluna desconhecida no config: {key!r}")
            setattr(cfg.columns, key, value)
        for key, value in data.get("regras", {}).items():
            if not hasattr(cfg, key) or key == "columns":
                raise ValueError(f"Regra desconhecida no config: {key!r}")
            setattr(cfg, key, value)
        return cfg
