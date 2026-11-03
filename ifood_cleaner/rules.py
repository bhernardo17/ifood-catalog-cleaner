"""Regras de limpeza do catálogo.

Cada produto passa pelas regras nesta ordem e para na primeira que se aplica:

1. Nome com palavra de remoção (ex.: COPÃO)        -> sai do catálogo
2. Nome com palavra de serviço (TAXA/VALE/AVULSO)  -> Inativo, estoque 0
3. Estoque negativo                                -> Inativo, estoque 0, marcado para conferência
4. Estoque zero                                    -> Inativo
5. Estoque positivo                                -> Ativo

Independente da regra, todo produto mantido recebe o canal padrão e, se não
tiver código de barras válido, usa o código PLU/interno no lugar.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import pandas as pd

from .config import Config

REMOVIDO = "removido"
SERVICO = "servico"
NEGATIVO = "estoque_negativo"
ZERADO = "estoque_zero"
ATIVO = "ativo"

DESCRICAO_REGRA = {
    REMOVIDO: "Removido do catálogo",
    SERVICO: "Item de serviço: inativado e zerado",
    NEGATIVO: "Estoque negativo: zerado e inativado (conferir)",
    ZERADO: "Sem estoque: inativado",
    ATIVO: "Ativo",
}


def normalizar(texto: object) -> str:
    """Maiúsculas e sem acento, para comparar 'Copão', 'COPAO' e 'copão' igual."""
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return sem_acento.upper().strip()


def _padrao(palavras: list[str]) -> re.Pattern[str]:
    # \b evita falso positivo: "VALE" não pode pegar "VALENTINA" ou "ORVALHO"
    termos = "|".join(re.escape(normalizar(p)) for p in palavras if p)
    return re.compile(rf"\b(?:{termos})\b") if termos else re.compile(r"(?!x)x")


def codigo_valido(valor: object) -> str | None:
    """Devolve o código limpo se for um código de barras plausível, senão None."""
    texto = normalizar(valor)
    if texto.endswith(".0"):  # Excel às vezes transforma 7891234567890 em 7891234567890.0
        texto = texto[:-2]
    if not texto.isdigit() or set(texto) == {"0"}:
        return None
    return texto


def para_numero(valor: object) -> float:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return 0.0
    texto = str(valor).strip().replace(".", "").replace(",", ".") if "," in str(valor) else str(valor).strip()
    try:
        return float(texto)
    except ValueError:
        return 0.0


@dataclass
class Resultado:
    catalogo: pd.DataFrame
    removidos: pd.DataFrame
    resumo: dict[str, int]


def limpar(df: pd.DataFrame, cfg: Config) -> Resultado:
    c = cfg.columns
    faltando = [col for col in (c.nome, c.estoque) if col not in df.columns]
    if faltando:
        raise KeyError(f"Colunas obrigatórias não encontradas: {faltando}. Ajuste o config.")

    df = df.copy()
    nomes = df[c.nome].map(normalizar)
    estoque = df[c.estoque].map(para_numero)

    remover = nomes.str.contains(_padrao(cfg.palavras_remover))
    servico = nomes.str.contains(_padrao(cfg.palavras_servico)) & ~remover
    negativo = (estoque < 0) & ~remover & ~servico
    zerado = (estoque == 0) & ~remover & ~servico

    regra = pd.Series(ATIVO, index=df.index)
    regra[zerado] = ZERADO
    regra[negativo] = NEGATIVO
    regra[servico] = SERVICO
    regra[remover] = REMOVIDO

    df[c.estoque] = estoque.where(~(servico | negativo), 0)
    df[c.status] = cfg.status_inativo
    df.loc[regra == ATIVO, c.status] = cfg.status_ativo
    df[c.canal] = cfg.canal_padrao

    origem_codigo = pd.Series("código de barras", index=df.index)
    if c.codigo_barras in df.columns:
        barras = df[c.codigo_barras].map(codigo_valido)
    else:
        barras = pd.Series(None, index=df.index, dtype=object)
    if c.codigo_plu in df.columns:
        plu = df[c.codigo_plu].map(lambda v: normalizar(v).removesuffix(".0") or None)
        usar_plu = barras.isna() & plu.notna()
        barras = barras.where(~usar_plu, plu)
        origem_codigo[usar_plu] = "código PLU"
    origem_codigo[barras.isna()] = "sem código"
    df[c.codigo_barras] = barras

    df["Regra aplicada"] = regra.map(DESCRICAO_REGRA)
    df["Origem do código"] = origem_codigo

    resumo = {
        "Total lido": len(df),
        "Ativos": int((regra == ATIVO).sum()),
        "Inativados por estoque zero": int(zerado.sum()),
        "Estoque negativo (conferir)": int(negativo.sum()),
        "Itens de serviço inativados": int(servico.sum()),
        "Removidos": int(remover.sum()),
        "Código PLU no lugar do de barras": int(((origem_codigo == "código PLU") & ~remover).sum()),
        "Sem nenhum código": int(((origem_codigo == "sem código") & ~remover).sum()),
    }
    return Resultado(catalogo=df[~remover].reset_index(drop=True),
                     removidos=df[remover].reset_index(drop=True),
                     resumo=resumo)
