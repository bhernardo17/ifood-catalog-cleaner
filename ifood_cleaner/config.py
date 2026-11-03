"""Configuração do limpador: nomes de colunas e listas de palavras de cada regra.

O padrão traz só regras gerais, que servem para qualquer loja:
- política do iFood (produtos com tabaco ou nicotina são proibidos);
- itens de fumo sem tabaco, que precisam ser conferidos no Portal do Parceiro;
- itens de controle interno do caixa (taxas, vales, lançamentos avulsos).

Regras de uma loja específica (por exemplo, retirar um item que ela não quer
vender pelo app) ficam num perfil TOML. Veja perfis/exemplo-conveniencia.toml.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

# Fonte: blog oficial de parceiros do iFood (16/02/2026), que proíbe cigarros,
# cigarros eletrônicos, charutos, narguilés e qualquer produto com tabaco ou
# nicotina. A lista completa fica no Portal do Parceiro, em Políticas >
# Produtos proibidos e ilícitos.
PROIBIDOS_IFOOD = [
    "CIGARRO", "CIGARRILHA", "CHARUTO", "TABACO", "FUMO", "PALHEIRO", "RAPÉ",
    "NICOTINA", "CIGARRO ELETRÔNICO", "VAPE", "VAPER", "PUFF DESCARTÁVEL",
    "NARGUILÉ", "NARGUILE", "ARGUILE", "HOOKAH", "ESSÊNCIA PARA NARGUILÉ",
    "IGNITE", "ELFBAR", "ELF BAR", "JUUL",
]

# Acessórios sem tabaco que não aparecem na lista resumida do iFood.
# Ficam inativos e marcados até alguém confirmar no Portal do Parceiro.
REVISAR = ["SEDA", "PITEIRA", "FILTRO SLIM", "FILTRO EXTRA SLIM", "FILTRO PARA CIGARRO",
           "TABACARIA", "DICHAVADOR", "BOLADOR", "CARVÃO PARA NARGUILÉ"]

# Quando o nome tem uma destas palavras, as regras de proibido e revisar não
# se aplicam. Evita pegar o shampoo da marca Seda, por exemplo.
EXCECOES = ["SHAMPOO", "CONDICIONADOR", "CREME", "SABONETE", "FIO DENTAL",
            "CHOCOLATE", "BALA", "DOCE"]

SERVICO = ["TAXA", "VALE", "AVULSO"]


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
    aplicar_politica_ifood: bool = True
    palavras_proibidas_ifood: list[str] = field(default_factory=lambda: list(PROIBIDOS_IFOOD))
    palavras_revisar: list[str] = field(default_factory=lambda: list(REVISAR))
    excecoes: list[str] = field(default_factory=lambda: list(EXCECOES))
    palavras_servico: list[str] = field(default_factory=lambda: list(SERVICO))
    # Regras da loja: itens que ela decidiu não vender pelo app
    palavras_remover: list[str] = field(default_factory=list)
    # Acrescentam às listas padrão em vez de substituí-las
    extra_proibidas: list[str] = field(default_factory=list)
    extra_revisar: list[str] = field(default_factory=list)
    extra_excecoes: list[str] = field(default_factory=list)

    @property
    def proibidas(self) -> list[str]:
        if not self.aplicar_politica_ifood:
            return []
        return self.palavras_proibidas_ifood + self.extra_proibidas

    @property
    def revisar(self) -> list[str]:
        return self.palavras_revisar + self.extra_revisar

    @property
    def todas_excecoes(self) -> list[str]:
        return self.excecoes + self.extra_excecoes

    @classmethod
    def load(cls, path: str | Path | None) -> "Config":
        cfg = cls()
        if path is None:
            return cfg
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        nomes_colunas = {f.name for f in fields(Columns)}
        nomes_regras = {f.name for f in fields(cls)} - {"columns"}
        for secao in data:
            if secao not in ("columns", "regras"):
                raise ValueError(f"Seção desconhecida no config: [{secao}]")
        for key, value in data.get("columns", {}).items():
            if key not in nomes_colunas:
                raise ValueError(f"Coluna desconhecida no config: {key!r}")
            setattr(cfg.columns, key, value)
        for key, value in data.get("regras", {}).items():
            if key not in nomes_regras:
                raise ValueError(f"Regra desconhecida no config: {key!r}")
            setattr(cfg, key, value)
        return cfg
