"""Ponto de entrada com pandas: aplica o motor a um DataFrame.

O motor (motor.py) trabalha com listas de dicionários. Aqui a planilha vira
essa lista, recebe as decisões e volta a ser DataFrame, com as colunas
originais mais as explicações.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .motor import FORA, INATIVO, Opcoes, decidir, detectar_colunas, resumir

COL_FEITO = "O que fizemos"
COL_ATENCAO = "Atenção"
COL_CONFERIR = "Conferir"
COL_MOTIVO = "Motivo"


@dataclass
class Resultado:
    catalogo: pd.DataFrame
    fora: pd.DataFrame
    resumo: dict[str, int]
    colunas: dict[str, str | None]


def limpar(df: pd.DataFrame, colunas: dict[str, str | None] | None = None,
           opcoes: Opcoes | None = None) -> Resultado:
    """Limpa a planilha. Sem `colunas`, descobre sozinho qual coluna é qual."""
    df = df.astype(object).where(pd.notna(df), None)
    cabecalhos = [str(c) for c in df.columns]
    df.columns = cabecalhos
    linhas = df.to_dict("records")
    mapa = detectar_colunas(cabecalhos, linhas)
    if colunas:
        mapa.update({k: v for k, v in colunas.items() if v is not None})
    decisoes = decidir(linhas, mapa, opcoes)

    saida = df.copy()
    status = mapa["status"] or "Status"
    saida[status] = ["Inativo" if d.situacao == INATIVO else "Ativo" for d in decisoes]
    if mapa["estoque"]:
        saida[mapa["estoque"]] = [_inteiro(d.estoque) for d in decisoes]
    if mapa["codigo_barras"]:
        saida[mapa["codigo_barras"]] = [d.codigo or None for d in decisoes]
    saida[COL_FEITO] = [d.explicacao for d in decisoes]
    saida[COL_ATENCAO] = [" ".join(d.avisos) or None for d in decisoes]
    saida[COL_CONFERIR] = ["Sim" if d.conferir else None for d in decisoes]

    fora = [d.situacao == FORA for d in decisoes]
    manter = [not f for f in fora]
    tabela_fora = df[fora].copy()
    tabela_fora[COL_MOTIVO] = [d.explicacao for d in decisoes if d.situacao == FORA]
    return Resultado(catalogo=saida[manter].reset_index(drop=True),
                     fora=tabela_fora.reset_index(drop=True),
                     resumo=resumir(decisoes), colunas=mapa)


def _inteiro(valor: float | None):
    if valor is None:
        return None
    return int(valor) if float(valor).is_integer() else valor
