import pandas as pd
import pytest

from ifood_cleaner import Config, limpar
from ifood_cleaner.cli import main
from ifood_cleaner.rules import codigo_valido, normalizar, para_numero


def catalogo(*linhas):
    return pd.DataFrame(linhas, columns=["Descrição", "Estoque", "Código de Barras", "Código Plu"])


def linha(res, nome):
    return res.catalogo.set_index("Descrição").loc[nome]


@pytest.fixture
def cfg():
    return Config()


def test_estoque_positivo_fica_ativo(cfg):
    res = limpar(catalogo(("Refri 2L", 10, "7890000000017", "1")), cfg)
    assert linha(res, "Refri 2L")["Status"] == "Ativo"
    assert linha(res, "Refri 2L")["Canal"] == "iFood App"


def test_estoque_zero_fica_inativo(cfg):
    res = limpar(catalogo(("Água", 0, "7890000000024", "2")), cfg)
    assert linha(res, "Água")["Status"] == "Inativo"


def test_estoque_negativo_zera_e_marca_para_conferir(cfg):
    res = limpar(catalogo(("Cerveja", -3, "7890000000031", "3")), cfg)
    item = linha(res, "Cerveja")
    assert item["Estoque"] == 0
    assert item["Status"] == "Inativo"
    assert "conferir" in item["Regra aplicada"]


@pytest.mark.parametrize("nome", ["TAXA DE ENTREGA", "Vale Presente", "Gelo avulso"])
def test_itens_de_servico_inativados_e_zerados_mas_mantidos(cfg, nome):
    res = limpar(catalogo((nome, 5, "", "9")), cfg)
    assert linha(res, nome)["Status"] == "Inativo"
    assert linha(res, nome)["Estoque"] == 0


@pytest.mark.parametrize("nome", ["COPÃO Gin", "Copao Whisky", "copão vodka"])
def test_copao_e_removido_com_ou_sem_acento(cfg, nome):
    res = limpar(catalogo((nome, 8, "", "9"), ("Refri", 1, "789", "1")), cfg)
    assert nome not in res.catalogo["Descrição"].values
    assert nome in res.removidos["Descrição"].values
    assert res.resumo["Removidos"] == 1


def test_palavra_chave_nao_pega_parte_de_outra_palavra(cfg):
    res = limpar(catalogo(("Vinho Valentim", 6, "7890000000048", "6")), cfg)
    assert linha(res, "Vinho Valentim")["Status"] == "Ativo"


def test_sem_codigo_de_barras_usa_plu(cfg):
    res = limpar(catalogo(("Salgadinho", 12, "", "1004"), ("Chiclete", 4, "0", "1005")), cfg)
    assert linha(res, "Salgadinho")["Código de Barras"] == "1004"
    assert linha(res, "Chiclete")["Origem do código"] == "código PLU"


def test_resumo_nao_conta_codigo_de_itens_removidos(cfg):
    res = limpar(catalogo(("COPÃO Gin", 1, "", "9"), ("Salgadinho", 2, "", "4")), cfg)
    assert res.resumo["Código PLU no lugar do de barras"] == 1


def test_sem_nenhum_codigo_e_sinalizado(cfg):
    res = limpar(catalogo(("Energético", 0, "", "")), cfg)
    assert linha(res, "Energético")["Origem do código"] == "sem código"


def test_colunas_obrigatorias_ausentes(cfg):
    with pytest.raises(KeyError):
        limpar(pd.DataFrame({"Produto": ["x"]}), cfg)


def test_config_personaliza_colunas(tmp_path):
    toml = tmp_path / "c.toml"
    toml.write_text('[columns]\nnome = "Produto"\nestoque = "Qtd"\n', encoding="utf-8")
    cfg = Config.load(toml)
    res = limpar(pd.DataFrame({"Produto": ["Refri"], "Qtd": [3]}), cfg)
    assert res.catalogo.loc[0, "Status"] == "Ativo"


def test_config_rejeita_chave_desconhecida(tmp_path):
    toml = tmp_path / "c.toml"
    toml.write_text('[columns]\npreco = "Preço"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        Config.load(toml)


@pytest.mark.parametrize("entrada,esperado", [
    ("7891234567890", "7891234567890"), ("7891234567890.0", "7891234567890"),
    ("", None), ("0", None), ("000", None), ("7.89E+12", None), (None, None),
])
def test_codigo_valido(entrada, esperado):
    assert codigo_valido(entrada) == esperado


@pytest.mark.parametrize("entrada,esperado", [
    (5, 5.0), ("-3", -3.0), ("1.234,5", 1234.5), ("2,5", 2.5), ("abc", 0.0), (None, 0.0),
])
def test_para_numero(entrada, esperado):
    assert para_numero(entrada) == esperado


def test_normalizar_remove_acentos():
    assert normalizar("  Copão  ") == "COPAO"


def test_cli_gera_planilha_com_relatorio(tmp_path, capsys):
    entrada = tmp_path / "produtos.xlsx"
    catalogo(("Refri", 3, "789", "1"), ("COPÃO Gin", 1, "", "2")).to_excel(entrada, index=False)
    assert main([str(entrada)]) == 0
    saida = tmp_path / "produtos_ifood.xlsx"
    abas = pd.ExcelFile(saida).sheet_names
    assert abas == ["Catálogo iFood", "Relatório", "Removidos"]
    assert "Catálogo salvo" in capsys.readouterr().out
