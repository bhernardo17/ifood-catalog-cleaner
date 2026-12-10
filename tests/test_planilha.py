"""Camada pandas, leitura e escrita de arquivos e linha de comando."""

import pandas as pd
import pytest
from openpyxl import load_workbook

from ifood_cleaner import Opcoes, limpar
from ifood_cleaner.cli import main
from ifood_cleaner.io import escrever, ler
from ifood_cleaner.motor import ean_valido, para_numero


def planilha():
    return pd.DataFrame({
        "Cód.": ["1", "2", "3", "4"],
        "Produto": ["Arroz 5kg", "Cigarro Box", "Cerveja Lata", "Dipirona 10 comprimidos"],
        "Preço Venda": ["24,90", "12", "4,99", "8"],
        "Qtd": ["10", "5", "-2", "3"],
        "EAN": ["7891149103102", "", "7.89E+12", ""],
    })


def test_descobre_colunas_e_separa_o_que_sai():
    res = limpar(planilha())
    assert res.colunas["nome"] == "Produto"
    assert res.catalogo["Produto"].tolist() == ["Arroz 5kg", "Cerveja Lata", "Dipirona 10 comprimidos"]
    assert res.fora["Produto"].tolist() == ["Cigarro Box"]
    assert "tabaco" in res.fora["Motivo"][0]


def test_mantem_colunas_originais_e_acrescenta_explicacoes():
    res = limpar(planilha())
    assert list(res.catalogo.columns[:5]) == ["Cód.", "Produto", "Preço Venda", "Qtd", "EAN"]
    for col in ["Status", "O que fizemos", "Atenção", "Conferir"]:
        assert col in res.catalogo.columns
    cerveja = res.catalogo.set_index("Produto").loc["Cerveja Lata"]
    assert (cerveja["Status"], cerveja["Qtd"], cerveja["Conferir"]) == ("Inativo", 0, "Sim")
    assert pd.isna(cerveja["EAN"])  # 7.89E+12 não é código de barras


def test_farmacia_nao_inativa_remedio():
    normal = limpar(planilha()).catalogo.set_index("Produto")
    farmacia = limpar(planilha(), opcoes=Opcoes(farmacia=True)).catalogo.set_index("Produto")
    assert normal.loc["Dipirona 10 comprimidos", "Status"] == "Inativo"
    assert farmacia.loc["Dipirona 10 comprimidos", "Status"] == "Ativo"


def test_colunas_informadas_tem_prioridade():
    df = pd.DataFrame({"X": ["Arroz"], "Y": ["0"]})
    res = limpar(df, colunas={"nome": "X", "estoque": "Y"})
    assert res.catalogo["Status"].tolist() == ["Inativo"]


def test_sem_coluna_de_nome_da_erro_claro():
    with pytest.raises(ValueError, match="nome dos produtos"):
        limpar(pd.DataFrame({"Qtd": ["1", "2"]}))


@pytest.mark.parametrize("valor,esperado", [("12", 12), ("-3", -3), ("2,5", 2.5), ("1.234,56", 1234.56),
                                            ("R$ 9,90", 9.9), ("abc", None), ("", None), (None, None)])
def test_para_numero(valor, esperado):
    assert para_numero(valor) == esperado


@pytest.mark.parametrize("codigo,valido", [("7891149103102", True), ("7891149103103", False),
                                           ("96385074", True), ("036000291452", True),
                                           ("0000000000000", False), ("123", False), ("7.89E+12", False)])
def test_ean(codigo, valido):
    assert ean_valido(codigo) is valido


def test_escreve_abas_e_destaca_conferencia(tmp_path):
    caminho = tmp_path / "saida.xlsx"
    escrever(limpar(planilha()), caminho)
    wb = load_workbook(caminho)
    assert wb.sheetnames == ["Catálogo", "Resumo", "Fora do catálogo"]
    ws = wb["Catálogo"]
    cab = [c.value for c in ws[1]]
    linha_cerveja = next(r for r in ws.iter_rows(min_row=2) if r[cab.index("Produto")].value == "Cerveja Lata")
    assert linha_cerveja[0].fill.fgColor.rgb.endswith("FFF4CE")


def test_le_csv_com_ponto_e_virgula_sem_perder_zeros(tmp_path):
    caminho = tmp_path / "p.csv"
    caminho.write_text("Produto;EAN\nArroz;0036000291452\n", encoding="utf-8")
    assert ler(caminho)["EAN"][0] == "0036000291452"


def test_le_csv_em_latin1(tmp_path):
    caminho = tmp_path / "p.csv"
    caminho.write_bytes("Cód.;Produto\n1;Feijão\n".encode("latin-1"))
    assert ler(caminho)["Produto"][0] == "Feijão"


def test_linha_de_comando(tmp_path, capsys):
    entrada = tmp_path / "produtos.xlsx"
    planilha().to_excel(entrada, index=False)
    perfil = tmp_path / "perfil.toml"
    perfil.write_text('[regras]\npalavras_remover = ["ARROZ"]\n', encoding="utf-8")
    assert main([str(entrada), "-c", str(perfil)]) == 0
    saida = capsys.readouterr().out
    assert "Produto" in saida and "Fora do catálogo" in saida
    fora = pd.read_excel(tmp_path / "produtos_ifood.xlsx", sheet_name="Fora do catálogo")
    assert set(fora["Produto"]) == {"Arroz 5kg", "Cigarro Box"}


def test_perfil_com_chave_errada_da_erro(tmp_path):
    entrada = tmp_path / "produtos.xlsx"
    planilha().to_excel(entrada, index=False)
    perfil = tmp_path / "perfil.toml"
    perfil.write_text('[regras]\npalavra_remover = ["X"]\n', encoding="utf-8")
    assert main([str(entrada), "-c", str(perfil)]) == 1
