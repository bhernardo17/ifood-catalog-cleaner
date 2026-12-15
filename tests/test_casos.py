"""Casos compartilhados com a ferramenta web (tests/casos.json)."""

import json
from pathlib import Path

import pytest

from ifood_cleaner.motor import Opcoes, decidir, detectar_colunas

CASOS = json.loads(Path(__file__).with_name("casos.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("caso", CASOS["deteccao"], ids=lambda c: c["caso"])
def test_detecta_colunas(caso):
    linhas = [dict(zip(caso["cabecalhos"], l)) for l in caso.get("linhas", [])]
    assert detectar_colunas(caso["cabecalhos"], linhas) == caso["esperado"]


def _rodar(caso):
    colunas = {"nome": "Nome", "estoque": "Estoque",
               "preco": "Preço" if "preco" in caso else None,
               "codigo_barras": "EAN" if "codigo" in caso else None,
               "codigo_interno": None, "status": None}
    linha = {"Nome": caso["nome"], "Estoque": caso.get("estoque"),
             "Preço": caso.get("preco"), "EAN": caso.get("codigo")}
    opcoes = Opcoes(farmacia=caso.get("farmacia", False), palavras_remover=caso.get("remover", []))
    return decidir([linha], colunas, opcoes)[0]


@pytest.mark.parametrize("caso", CASOS["regras"],
                         ids=lambda c: f'{c["nome"] or "(vazio)"} -> {c["regra"]}')
def test_regras(caso):
    d = _rodar(caso)
    assert (d.regra, d.situacao) == (caso["regra"], caso["situacao"])
    assert d.conferir == caso.get("conferir", False)
    if "estoque_final" in caso:
        assert d.estoque == caso["estoque_final"]
    if "codigo_final" in caso:
        assert d.codigo == caso["codigo_final"]
    esperados = caso.get("avisos_com", [])
    assert len(d.avisos) == len(esperados)
    for trecho in esperados:
        assert any(trecho in a for a in d.avisos), d.avisos


def test_codigo_repetido_pede_conferencia():
    rep = CASOS["repetidos"]
    linhas = [{"Nome": n, "Estoque": e, "EAN": c} for n, e, c in rep["linhas"]]
    colunas = {"nome": "Nome", "estoque": "Estoque", "codigo_barras": "EAN"}
    assert [d.conferir for d in decidir(linhas, colunas)] == rep["conferir"]
