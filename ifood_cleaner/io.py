"""Leitura da planilha da loja e escrita da planilha final com resumo."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .rules import COL_CONFERIR, Resultado

DESTAQUE = PatternFill("solid", fgColor="FFF4CE")  # amarelo claro: conferir


def ler(caminho: str | Path) -> pd.DataFrame:
    """Lê .xlsx ou .csv com tudo como texto, para códigos não virarem 7.89E+12."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".csv":
        # Muito sistema brasileiro exporta CSV em Latin-1, não em UTF-8.
        for codificacao in ("utf-8-sig", "cp1252"):
            try:
                return pd.read_csv(caminho, dtype=str, sep=None, engine="python", encoding=codificacao)
            except UnicodeDecodeError:
                continue
    return pd.read_excel(caminho, dtype=str)


def _ajustar_larguras(ws) -> None:
    for i, coluna in enumerate(ws.iter_cols(values_only=True), start=1):
        maior = max((len(str(v)) for v in coluna if v is not None), default=8)
        ws.column_dimensions[get_column_letter(i)].width = min(maior + 2, 60)


def escrever(resultado: Resultado, caminho: str | Path) -> None:
    with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
        resultado.catalogo.to_excel(xw, sheet_name="Catálogo", index=False)
        pd.DataFrame(list(resultado.resumo.items()), columns=["Indicador", "Quantidade"]).to_excel(
            xw, sheet_name="Resumo", index=False)
        if not resultado.fora.empty:
            resultado.fora.to_excel(xw, sheet_name="Fora do catálogo", index=False)

        for ws in xw.book.worksheets:
            for cel in ws[1]:
                cel.font = Font(bold=True)
            ws.freeze_panes = "A2"
            _ajustar_larguras(ws)

        ws = xw.book["Catálogo"]
        i_conferir = [c.value for c in ws[1]].index(COL_CONFERIR)
        for linha in ws.iter_rows(min_row=2):
            if linha[i_conferir].value == "Sim":
                for cel in linha:
                    cel.fill = DESTAQUE
