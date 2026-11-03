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


@pytest.fixture
def cfg_loja():
    return Config(palavras_remover=["COPÃO"])


# --- Política do iFood ------------------------------------------------------

@pytest.mark.parametrize("nome", [
    "Cigarro Box 20un", "CIGARROS MAÇO", "Charuto Cubano", "Fumo de Rolo", "Palheiro Tradicional",
    "Vape Descartável Menta", "Cigarro Eletrônico Pod", "Narguilé Pequeno", "Essência para Narguilé Uva",
    "Ignite V50", "Cigarrilha Sabor Café", "Tabaco para Enrolar",
])
def test_produtos_com_tabaco_ou_nicotina_saem_do_catalogo(cfg, nome):
    res = limpar(catalogo((nome, 10, "789", "1")), cfg)
    assert res.catalogo.empty
    assert res.proibidos["Descrição"].tolist() == [nome]
    assert res.resumo["Proibidos pelo iFood"] == 1


@pytest.mark.parametrize("nome", ["Seda Slim 50 Folhas", "SEDAS KING SIZE", "Piteira de Papel",
                                  "Filtro Slim 150un", "Dichavador Metal"])
def test_acessorios_sem_tabaco_ficam_inativos_para_revisar(cfg, nome):
    res = limpar(catalogo((nome, 25, "789", "1")), cfg)
    item = linha(res, nome)
    assert item["Status"] == "Inativo"
    assert item["Estoque"] == 25  # o estoque é real, só falta confirmar se pode anunciar
    assert "revisar" in item["Regra aplicada"]


@pytest.mark.parametrize("nome", ["Filtro para Cigarro 100un", "Carvão para Narguilé 1kg"])
def test_acessorio_com_palavra_proibida_no_nome_vai_para_revisar(cfg, nome):
    res = limpar(catalogo((nome, 7, "789", "1")), cfg)
    assert res.proibidos.empty
    assert "revisar" in linha(res, nome)["Regra aplicada"]


def test_kit_com_acessorio_e_cigarro_continua_proibido(cfg):
    res = limpar(catalogo(("Kit Seda e Cigarro", 2, "789", "1")), cfg)
    assert res.proibidos["Descrição"].tolist() == ["Kit Seda e Cigarro"]


@pytest.mark.parametrize("nome", ["Shampoo Seda 325ml", "Condicionador Seda", "Chocolate Cigarrinho",
                                  "Filtro de Café 103", "Essência de Baunilha", "Isqueiro Grande"])
def test_produtos_comuns_nao_caem_nas_regras_de_fumo(cfg, nome):
    res = limpar(catalogo((nome, 5, "789", "1")), cfg)
    assert linha(res, nome)["Status"] == "Ativo"


def test_politica_vem_antes_do_estoque(cfg):
    res = limpar(catalogo(("Cigarro Box", -2, "789", "1"), ("Seda Slim", 0, "789", "2")), cfg)
    assert res.resumo["Proibidos pelo iFood"] == 1
    assert res.resumo["Acessórios para revisar"] == 1
    assert res.resumo["Estoque negativo (conferir)"] == 0


def test_extra_proibidas_e_extra_excecoes_acrescentam_ao_padrao():
    cfg = Config(extra_proibidas=["POD"], extra_excecoes=["SEDA DENTAL"])
    res = limpar(catalogo(("Pod Menta", 3, "", "1"), ("Seda Dental 50m", 3, "", "2"),
                          ("Cigarro Box", 3, "", "3")), cfg)
    assert sorted(res.proibidos["Descrição"]) == ["Cigarro Box", "Pod Menta"]
    assert linha(res, "Seda Dental 50m")["Status"] == "Ativo"


def test_politica_pode_ser_desligada():
    res = limpar(catalogo(("Cigarro Box", 3, "", "1")), Config(aplicar_politica_ifood=False))
    assert linha(res, "Cigarro Box")["Status"] == "Ativo"


# --- Regras da loja ---------------------------------------------------------

def test_sem_perfil_nenhum_item_e_removido_pela_loja(cfg):
    res = limpar(catalogo(("COPÃO Gin", 8, "", "9")), cfg)
    assert linha(res, "COPÃO Gin")["Status"] == "Ativo"
    assert res.resumo["Removidos pela loja"] == 0


@pytest.mark.parametrize("nome", ["COPÃO Gin", "Copao Whisky", "copão vodka"])
def test_perfil_da_loja_remove_com_ou_sem_acento(cfg_loja, nome):
    res = limpar(catalogo((nome, 8, "", "9"), ("Refri", 1, "789", "1")), cfg_loja)
    assert nome not in res.catalogo["Descrição"].values
    assert res.removidos["Descrição"].tolist() == [nome]


# --- Controle interno e estoque ---------------------------------------------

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


def test_palavra_chave_nao_pega_parte_de_outra_palavra(cfg):
    res = limpar(catalogo(("Vinho Valentim", 6, "7890000000048", "6")), cfg)
    assert linha(res, "Vinho Valentim")["Status"] == "Ativo"


# --- Códigos ----------------------------------------------------------------

def test_sem_codigo_de_barras_usa_plu(cfg):
    res = limpar(catalogo(("Salgadinho", 12, "", "1004"), ("Chiclete", 4, "0", "1005")), cfg)
    assert linha(res, "Salgadinho")["Código de Barras"] == "1004"
    assert linha(res, "Chiclete")["Origem do código"] == "código PLU"


def test_resumo_nao_conta_codigo_de_itens_fora_do_catalogo(cfg_loja):
    res = limpar(catalogo(("COPÃO Gin", 1, "", "9"), ("Cigarro", 1, "", "8"),
                          ("Salgadinho", 2, "", "4")), cfg_loja)
    assert res.resumo["Código PLU no lugar do de barras"] == 1


def test_sem_nenhum_codigo_e_sinalizado(cfg):
    res = limpar(catalogo(("Energético", 0, "", "")), cfg)
    assert linha(res, "Energético")["Origem do código"] == "sem código"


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


def test_normalizar_remove_acentos_e_espacos_extras():
    assert normalizar("  Copão   Gin ") == "COPAO GIN"


# --- Configuração e CLI -----------------------------------------------------

def test_colunas_obrigatorias_ausentes(cfg):
    with pytest.raises(KeyError):
        limpar(pd.DataFrame({"Produto": ["x"]}), cfg)


def test_config_personaliza_colunas(tmp_path):
    toml = tmp_path / "c.toml"
    toml.write_text('[columns]\nnome = "Produto"\nestoque = "Qtd"\n', encoding="utf-8")
    res = limpar(pd.DataFrame({"Produto": ["Refri"], "Qtd": [3]}), Config.load(toml))
    assert res.catalogo.loc[0, "Status"] == "Ativo"


@pytest.mark.parametrize("conteudo", ['[columns]\npreco = "Preço"\n', '[regras]\ncor = "azul"\n',
                                      '[outra]\nx = 1\n'])
def test_config_rejeita_chave_desconhecida(tmp_path, conteudo):
    toml = tmp_path / "c.toml"
    toml.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ValueError):
        Config.load(toml)


def test_perfil_de_exemplo_carrega():
    cfg = Config.load("perfis/exemplo-conveniencia.toml")
    assert cfg.palavras_remover == ["COPÃO"]
    assert cfg.aplicar_politica_ifood


def test_cli_gera_planilha_com_relatorio(tmp_path, capsys):
    entrada = tmp_path / "produtos.xlsx"
    catalogo(("Refri", 3, "789", "1"), ("Cigarro Box", 1, "", "2"),
             ("COPÃO Gin", 1, "", "3")).to_excel(entrada, index=False)
    assert main([str(entrada), "-c", "perfis/exemplo-conveniencia.toml"]) == 0
    abas = pd.ExcelFile(tmp_path / "produtos_ifood.xlsx").sheet_names
    assert abas == ["Catálogo iFood", "Relatório", "Proibidos iFood", "Removidos"]
    assert "Catálogo salvo" in capsys.readouterr().out
