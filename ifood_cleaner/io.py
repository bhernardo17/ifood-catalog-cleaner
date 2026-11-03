"""Leitura da planilha de entrada e escrita da planilha final com relatório."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .config import Config
from .rules import DESCRICAO_REGRA, PEDEM_CONFERENCIA, Resultado

CONFERIR = {DESCRICAO_REGRA[r] for r in PEDEM_CONFERENCIA}

DESTAQUE = PatternFill("solid", fgColor="FFF4CE")  # amarelo claro: conferir


def ler(caminho: str | Path, cfg: Config) -> pd.DataFrame:
    """Lê .xlsx ou .csv mantendo códigos como texto (evita 7.89E+12 e zeros perdidos)."""
    caminho = Path(caminho)
    texto = {cfg.columns.codigo_barras: str, cfg.columns.codigo_plu: str}
    if caminho.suffix.lower() == ".csv":
        return pd.read_csv(caminho, dtype=texto, sep=None, engine="python", encoding="utf-8-sig")
    return pd.read_excel(caminho, dtype=texto)


def _ajustar_larguras(ws) -> None:
    for i, coluna in enumerate(ws.iter_cols(values_only=True), start=1):
        maior = max((len(str(v)) for v in coluna if v is not None), default=8)
        ws.column_dimensions[get_column_letter(i)].width = min(maior + 2, 60)


def escrever(resultado: Resultado, caminho: str | Path, cfg: Config) -> None:
    with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
        resultado.catalogo.to_excel(xw, sheet_name="Catálogo iFood", index=False)
        pd.DataFrame(list(resultado.resumo.items()), columns=["Indicador", "Quantidade"]).to_excel(
            xw, sheet_name="Relatório", index=False)
        if not resultado.proibidos.empty:
            resultado.proibidos.to_excel(xw, sheet_name="Proibidos iFood", index=False)
        if not resultado.removidos.empty:
            resultado.removidos.to_excel(xw, sheet_name="Removidos", index=False)

        for ws in xw.book.worksheets:
            for cel in ws[1]:
                cel.font = Font(bold=True)
            ws.freeze_panes = "A2"
            _ajustar_larguras(ws)

        # Destaca as linhas que pedem conferência manual
        ws = xw.book["Catálogo iFood"]
        cab = [c.value for c in ws[1]]
        i_regra, i_origem = cab.index("Regra aplicada"), cab.index("Origem do código")
        for linha in ws.iter_rows(min_row=2):
            if linha[i_regra].value in CONFERIR or linha[i_origem].value == "sem código":
                for cel in linha:
                    cel.fill = DESTAQUE
