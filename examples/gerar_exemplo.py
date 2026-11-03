"""Gera uma planilha fictícia para testar o limpador (nenhum dado real de loja)."""

from pathlib import Path

import pandas as pd

PRODUTOS = [
    # Descrição, Estoque, Código de Barras, Código Plu
    ("Refrigerante Cola 2L", 24, "7890000000017", "1001"),
    ("Água Mineral 500ml", 0, "7890000000024", "1002"),
    ("Cerveja Lata 350ml", -3, "7890000000031", "1003"),
    ("Salgadinho Queijo 90g", 12, "", "1004"),
    ("Chiclete Menta", 40, "0", "1005"),
    ("TAXA DE ENTREGA", 5, "", "9001"),
    ("Vale Presente R$50", 2, "", "9002"),
    ("Gelo Avulso", 10, "", "9003"),
    ("COPÃO Gin Tônica", 8, "", "9004"),
    ("Copao Whisky Energético", 3, "", "9005"),
    ("Vinho Valentim Tinto", 6, "7890000000048", "1006"),
    ("Isqueiro Pequeno", 15, "7.89E+12", "1007"),
    ("Energético 473ml", 0, "", ""),
]


def main(destino: Path = Path(__file__).with_name("produtos_exemplo.xlsx")) -> Path:
    df = pd.DataFrame(PRODUTOS, columns=["Descrição", "Estoque", "Código de Barras", "Código Plu"])
    df.to_excel(destino, index=False)
    print(f"Exemplo salvo em {destino}")
    return destino


if __name__ == "__main__":
    main()
