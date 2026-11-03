"""Regras de limpeza do catálogo.

Cada produto passa pelas regras nesta ordem e para na primeira que se aplica:

Política do iFood (geral)
1. Produto com tabaco ou nicotina           -> sai do catálogo (aba Proibidos iFood)
2. Acessório de fumo sem tabaco             -> Inativo, marcado para revisar no Portal

Regras da loja (perfil, opcional)
3. Palavra de remoção definida pela loja    -> sai do catálogo (aba Removidos)

Controle interno (geral)
4. Item de serviço (TAXA, VALE, AVULSO)     -> Inativo, estoque 0

Estoque (geral)
5. Estoque negativo                         -> Inativo, estoque 0, marcado para conferir
6. Estoque zero                             -> Inativo
7. Estoque positivo                         -> Ativo

Independente da regra, todo produto mantido recebe o canal padrão e, se não
tiver código de barras válido, usa o código PLU/interno no lugar.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import pandas as pd

from .config import Config

PROIBIDO = "proibido"
REVISAR = "revisar"
REMOVIDO = "removido"
SERVICO = "servico"
NEGATIVO = "estoque_negativo"
ZERADO = "estoque_zero"
ATIVO = "ativo"

DESCRICAO_REGRA = {
    PROIBIDO: "Proibido pelo iFood (tabaco ou nicotina)",
    REVISAR: "Acessório de fumo: inativado, revisar no Portal do Parceiro",
    REMOVIDO: "Removido pela regra da loja",
    SERVICO: "Item de serviço: inativado e zerado",
    NEGATIVO: "Estoque negativo: zerado e inativado (conferir)",
    ZERADO: "Sem estoque: inativado",
    ATIVO: "Ativo",
}

# Regras que pedem uma pessoa olhando o item antes da importação
PEDEM_CONFERENCIA = {REVISAR, NEGATIVO}


def normalizar(texto: object) -> str:
    """Maiúsculas e sem acento, para comparar 'Copão', 'COPAO' e 'copão' igual."""
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


def padrao(palavras: list[str]) -> re.Pattern[str]:
    """Casa a palavra inteira, aceitando plural com S (CIGARRO e CIGARROS).

    \\b evita falso positivo: VALE não pega VALENTIM e CIGARRO não pega CIGARRINHO.
    """
    termos = sorted({normalizar(p) for p in palavras if normalizar(p)}, key=len, reverse=True)
    if not termos:
        return re.compile(r"(?!x)x")  # nunca casa
    return re.compile(r"\b(?:" + "|".join(re.escape(t) for t in termos) + r")S?\b")


def codigo_valido(valor: object) -> str | None:
    """Devolve o código limpo se for um código de barras plausível, senão None."""
    texto = normalizar(valor)
    if texto.endswith(".0"):  # Excel às vezes transforma 7891234567890 em 7891234567890.0
        texto = texto[:-2]
    if not texto.isdigit() or set(texto) == {"0"}:
        return None
    return texto


def para_numero(valor: object) -> float:
    """Aceita 12, -3, '2,5' e '1.234,5'. Texto que não é número vira 0."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return 0.0
    texto = str(valor).strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return 0.0


@dataclass
class Resultado:
    catalogo: pd.DataFrame
    proibidos: pd.DataFrame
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

    excecao = nomes.str.contains(padrao(cfg.todas_excecoes))
    # "FILTRO PARA CIGARRO" é acessório, não cigarro: o trecho que casou com a
    # lista de revisão sai do nome antes de testar a lista de proibidos.
    re_revisar = padrao(cfg.revisar)
    sem_acessorio = nomes.map(lambda n: re_revisar.sub(" ", n))
    proibido = sem_acessorio.str.contains(padrao(cfg.proibidas)) & ~excecao
    revisar = nomes.str.contains(re_revisar) & ~excecao & ~proibido
    livre = ~(proibido | revisar)
    removido = nomes.str.contains(padrao(cfg.palavras_remover)) & livre
    livre &= ~removido
    servico = nomes.str.contains(padrao(cfg.palavras_servico)) & livre
    livre &= ~servico
    negativo = (estoque < 0) & livre
    zerado = (estoque == 0) & livre

    regra = pd.Series(ATIVO, index=df.index)
    for mascara, nome in [(zerado, ZERADO), (negativo, NEGATIVO), (servico, SERVICO),
                          (removido, REMOVIDO), (revisar, REVISAR), (proibido, PROIBIDO)]:
        regra[mascara] = nome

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

    fora = proibido | removido
    resumo = {
        "Total lido": len(df),
        "Ativos": int((regra == ATIVO).sum()),
        "Inativados por estoque zero": int(zerado.sum()),
        "Estoque negativo (conferir)": int(negativo.sum()),
        "Itens de serviço inativados": int(servico.sum()),
        "Acessórios para revisar": int(revisar.sum()),
        "Proibidos pelo iFood": int(proibido.sum()),
        "Removidos pela loja": int(removido.sum()),
        "Código PLU no lugar do de barras": int(((origem_codigo == "código PLU") & ~fora).sum()),
        "Sem nenhum código": int(((origem_codigo == "sem código") & ~fora).sum()),
    }
    return Resultado(catalogo=df[~fora].reset_index(drop=True),
                     proibidos=df[proibido].reset_index(drop=True),
                     removidos=df[removido].reset_index(drop=True),
                     resumo=resumo)
