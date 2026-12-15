"""Motor do limpador: descobre as colunas e decide o que fazer com cada produto.

Não usa pandas nem arquivos: recebe uma lista de linhas (dicionários) e devolve
uma decisão por linha. A ferramenta web (web/src/motor.js) faz exatamente o
mesmo, e as duas leem as palavras e os textos de regras.json. Os testes das
duas versões rodam os mesmos casos de tests/casos.json.

Cada produto recebe a primeira regra que se aplica:

 1. Sem nome                      -> fora do catálogo
 2. Proibido pelo iFood            -> fora do catálogo (tabaco, armas, fogos)
 3. Retirado pela loja             -> fora do catálogo (lista opcional)
 4. Acessório de fumo              -> inativo, conferir
 5. Medicamento (loja não farmácia) -> inativo, conferir
 6. Item de controle do caixa      -> inativo, estoque 0
 7. Sem preço                      -> inativo, conferir (só se houver coluna de preço)
 8. Estoque negativo               -> inativo, estoque 0, conferir
 9. Estoque zero                   -> inativo
10. Resto                          -> ativo

Além da regra, o produto pode ganhar avisos que não mudam a situação: bebida
alcoólica, medicamento em farmácia e problemas de código de barras.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

REGRAS = json.loads((Path(__file__).with_name("regras.json")).read_text(encoding="utf-8"))
TEXTOS = REGRAS["textos"]
CAMPOS = ["nome", "preco", "estoque", "codigo_barras", "codigo_interno", "status"]
# Ordem de busca: código de barras antes de código interno, para "Código de
# barras" não ser confundido com "Código".
ORDEM_DETECCAO = ["codigo_barras", "nome", "preco", "estoque", "codigo_interno", "status"]

ATIVO, INATIVO, FORA = "ativo", "inativo", "fora"


# --- Texto ------------------------------------------------------------------

def vazio(valor: object) -> bool:
    if valor is None:
        return True
    if isinstance(valor, float) and math.isnan(valor):
        return True
    return str(valor).strip() == ""


def normalizar(valor: object) -> str:
    """Maiúsculas, sem acento e com espaços simples: 'Copão ' vira 'COPAO'."""
    if vazio(valor):
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(valor)).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


def normalizar_cabecalho(valor: object) -> str:
    """Como normalizar, mas troca pontuação por espaço: 'Cód. Barras' vira 'COD BARRAS'."""
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", normalizar(valor)).split())


def padrao(palavras: list[str]) -> re.Pattern[str] | None:
    """Casa a palavra ou expressão inteira, aceitando plural com S.

    O limite de palavra evita falso positivo: VALE não pega VALENTIM e
    CIGARRO não pega CIGARRINHO.
    """
    termos = sorted({normalizar(p) for p in palavras if normalizar(p)}, key=len, reverse=True)
    if not termos:
        return None
    return re.compile(r"\b(?:" + "|".join(re.escape(t) for t in termos) + r")S?\b")


def casa(regex: re.Pattern[str] | None, texto: str) -> bool:
    return bool(regex and regex.search(texto))


# --- Números e códigos --------------------------------------------------------

def para_numero(valor: object) -> float | None:
    """Aceita 12, -3, '2,5', '1.234,56' e 'R$ 9,90'. Devolve None se não for número."""
    if vazio(valor):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).replace("R$", "").replace(" ", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def limpar_codigo(valor: object) -> str:
    """Código como texto. Desfaz o '.0' que o Excel às vezes acrescenta."""
    if vazio(valor):
        return ""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    texto = str(valor).strip()
    return texto[:-2] if re.fullmatch(r"\d+\.0", texto) else texto


def ean_valido(codigo: str) -> bool:
    """EAN-8, UPC-12, EAN-13 ou GTIN-14 com o dígito verificador certo."""
    if not re.fullmatch(r"\d{8}|\d{12,14}", codigo) or set(codigo) == {"0"}:
        return False
    corpo, digito = codigo[:-1], int(codigo[-1])
    soma = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(corpo)))
    return (10 - soma % 10) % 10 == digito


# --- Colunas ------------------------------------------------------------------

def _pontos(cabecalho: str, campo: str) -> int:
    if not cabecalho or any(f" {normalizar_cabecalho(e)} " in f" {cabecalho} "
                            for e in REGRAS["evitar"][campo]):
        return 0
    melhor = 0
    for sinonimo in REGRAS["colunas"][campo]:
        s = normalizar_cabecalho(sinonimo)
        if cabecalho == s:
            return 3
        if f" {s} " in f" {cabecalho} ":
            melhor = 2
    return melhor


def _parece_ean(valores: list[object]) -> bool:
    preenchidos = [limpar_codigo(v) for v in valores if not vazio(v)]
    if not preenchidos:
        return False
    return sum(bool(re.fullmatch(r"\d{8,14}", v)) for v in preenchidos) / len(preenchidos) >= 0.6


def _parece_nome(valores: list[object]) -> float:
    textos = [str(v) for v in valores if not vazio(v)]
    letras = [t for t in textos if para_numero(t) is None and re.search(r"[A-Za-zÀ-ÿ]", t)]
    if not textos or len(letras) / len(textos) < 0.8:
        return 0
    return sum(len(t) for t in letras) / len(letras)


def detectar_colunas(cabecalhos: list[str], linhas: list[dict]) -> dict[str, str | None]:
    """Descobre qual coluna da planilha é nome, preço, estoque etc.

    Primeiro pelo nome do cabeçalho; se não achar o nome do produto ou o código
    de barras, olha o conteúdo. Cada coluna é usada uma vez só.
    """
    usados: set[str] = set()
    mapa: dict[str, str | None] = {c: None for c in CAMPOS}
    for campo in ORDEM_DETECCAO:
        melhor, melhor_pontos = None, 0
        for cab in cabecalhos:
            if cab in usados:
                continue
            pontos = _pontos(normalizar_cabecalho(cab), campo)
            if pontos > melhor_pontos:
                melhor, melhor_pontos = cab, pontos
        if melhor is not None:
            mapa[campo] = melhor
            usados.add(melhor)

    amostra = linhas[:200]
    livres = [c for c in cabecalhos if c not in usados]
    if mapa["codigo_barras"] is None:
        for cab in livres:
            if _parece_ean([l.get(cab) for l in amostra]):
                mapa["codigo_barras"] = cab
                usados.add(cab)
                livres.remove(cab)
                break
    if mapa["nome"] is None and livres:
        notas = {cab: _parece_nome([l.get(cab) for l in amostra]) for cab in livres}
        cab = max(livres, key=lambda c: notas[c])
        if notas[cab] > 0:
            mapa["nome"] = cab
    return mapa


# --- Regras ---------------------------------------------------------------------

@dataclass
class Opcoes:
    farmacia: bool = False
    palavras_remover: list[str] = field(default_factory=list)
    extra_proibidas: list[str] = field(default_factory=list)
    extra_conferir: list[str] = field(default_factory=list)
    extra_excecoes: list[str] = field(default_factory=list)


@dataclass
class Decisao:
    situacao: str
    regra: str
    explicacao: str
    conferir: bool = False
    avisos: list[str] = field(default_factory=list)
    estoque: float | None = None
    codigo: str = ""


def _grupos(chave: str, extra: list[str], explicacao_extra: str) -> list[tuple[str, str, re.Pattern | None, dict]]:
    grupos = [(g["id"], g["explicacao"], padrao(g["palavras"]), g) for g in REGRAS[chave]]
    if extra:
        grupos.append((f"{chave}_loja", explicacao_extra, padrao(extra), {}))
    return grupos


def decidir(linhas: list[dict], colunas: dict[str, str | None], opcoes: Opcoes | None = None) -> list[Decisao]:
    """Uma decisão por linha, na mesma ordem."""
    op = opcoes or Opcoes()
    col = {c: colunas.get(c) for c in CAMPOS}
    if not col["nome"]:
        raise ValueError("Não encontramos a coluna com o nome dos produtos.")

    proibidos = _grupos("proibidos", op.extra_proibidas,
                        "A loja marcou este tipo de item como proibido no iFood.")
    conferir = _grupos("conferir", op.extra_conferir,
                       "A loja marcou este tipo de item para conferir antes de vender.")
    excecoes = padrao(REGRAS["excecoes"] + op.extra_excecoes)
    remover = padrao(op.palavras_remover)
    servico = padrao(REGRAS["servico"])
    avisos = [(g["explicacao"], padrao(g["palavras"]), padrao(g.get("excecoes", []))) for g in REGRAS["avisos"]]
    acessorios = padrao([p for g in REGRAS["conferir"] if g["id"] == "acessorio_fumo" for p in g["palavras"]]
                        + op.extra_conferir)

    decisoes: list[Decisao] = []
    for linha in linhas:
        nome = normalizar(linha.get(col["nome"]))
        estoque = para_numero(linha.get(col["estoque"])) if col["estoque"] else None
        d = _regra(linha, nome, estoque, col, op, proibidos, conferir, excecoes, remover, servico, acessorios)
        if d.situacao != FORA and nome:
            for texto, regex, exc in avisos:
                if casa(regex, nome) and not casa(exc, nome):
                    d.avisos.append(texto)
        decisoes.append(d)

    _codigos(linhas, decisoes, col)
    return decisoes


def _regra(linha, nome, estoque, col, op, proibidos, conferir, excecoes, remover, servico, acessorios) -> Decisao:
    if not nome:
        return Decisao(FORA, "sem_nome", TEXTOS["sem_nome"], estoque=estoque)
    excecao = casa(excecoes, nome)
    # "FILTRO PARA CIGARRO" é acessório, não cigarro: o trecho do acessório sai
    # do nome antes de procurar as palavras proibidas.
    sem_acessorio = acessorios.sub(" ", nome) if acessorios else nome
    if not excecao:
        for gid, texto, regex, _ in proibidos:
            if casa(regex, sem_acessorio):
                return Decisao(FORA, gid, texto, estoque=estoque)
    if casa(remover, nome):
        return Decisao(FORA, "removido_loja", TEXTOS["removido_loja"], estoque=estoque)
    avisos: list[str] = []
    if not excecao:
        for gid, texto, regex, g in conferir:
            if not casa(regex, nome):
                continue
            if gid == "medicamento" and op.farmacia:
                avisos.append(g["explicacao_farmacia"])
                break
            return Decisao(INATIVO, gid, texto, conferir=True, estoque=estoque)
    if casa(servico, nome):
        return Decisao(INATIVO, "servico", TEXTOS["servico"], avisos=avisos, estoque=0.0 if col["estoque"] else None)
    if col["preco"]:
        preco = para_numero(linha.get(col["preco"]))
        if preco is None or preco <= 0:
            return Decisao(INATIVO, "sem_preco", TEXTOS["sem_preco"], conferir=True, avisos=avisos, estoque=estoque)
    if estoque is not None and estoque < 0:
        return Decisao(INATIVO, "estoque_negativo", TEXTOS["estoque_negativo"], conferir=True, avisos=avisos, estoque=0.0)
    if col["estoque"] and (estoque is None or estoque == 0):
        return Decisao(INATIVO, "estoque_zero", TEXTOS["estoque_zero"], avisos=avisos, estoque=0.0)
    return Decisao(ATIVO, "ativo", TEXTOS["ativo"], avisos=avisos, estoque=estoque)


def _codigos(linhas: list[dict], decisoes: list[Decisao], col: dict) -> None:
    """Só olha a coluna de código de barras: válido fica, inválido vira aviso."""
    if not col["codigo_barras"]:
        return
    for linha, d in zip(linhas, decisoes):
        barras = limpar_codigo(linha.get(col["codigo_barras"]))
        if ean_valido(barras):
            d.codigo = barras
        elif d.situacao != FORA:
            d.avisos.append(TEXTOS["codigo_invalido"] if barras else TEXTOS["sem_codigo"])
            d.conferir = d.conferir or bool(barras)

    contagem: dict[str, int] = {}
    for d in decisoes:
        if d.situacao != FORA and ean_valido(d.codigo):
            contagem[d.codigo] = contagem.get(d.codigo, 0) + 1
    for d in decisoes:
        if d.situacao != FORA and contagem.get(d.codigo, 0) > 1:
            d.avisos.append(TEXTOS["codigo_repetido"])
            d.conferir = True


def resumir(decisoes: list[Decisao]) -> dict[str, int]:
    """Contagens que aparecem no terminal, na aba Resumo e na ferramenta web."""
    return {
        "Produtos lidos": len(decisoes),
        "Prontos para vender": sum(d.situacao == ATIVO for d in decisoes),
        "Inativos": sum(d.situacao == INATIVO for d in decisoes),
        "Fora do catálogo": sum(d.situacao == FORA for d in decisoes),
        "Precisam de conferência": sum(d.conferir for d in decisoes if d.situacao != FORA),
        "Com avisos": sum(bool(d.avisos) for d in decisoes if d.situacao != FORA),
    }
