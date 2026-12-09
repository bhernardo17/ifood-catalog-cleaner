"""Gera uma planilha fictícia de mercadinho para testar o limpador.

Nenhum dado é de loja real. Os cabeçalhos imitam a exportação de um sistema
qualquer, de propósito diferentes dos nomes que o limpador conhece de cor.
"""

from pathlib import Path

import pandas as pd


def ean13(base: str) -> str:
    """Completa 12 dígitos com o dígito verificador do EAN-13."""
    soma = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(base))
    return base + str((10 - soma % 10) % 10)


PRODUTOS = [
    # Cód., Produto, Vlr. Venda, Qtd, EAN
    ("101", "Arroz Tipo 1 5kg", "24,90", 18, ean13("789100000101")),
    ("102", "Feijão Carioca 1kg", "8,49", 25, ean13("789100000102")),
    ("103", "Óleo de Soja 900ml", "7,99", 0, ean13("789100000103")),
    ("104", "Café Torrado 500g", "", 12, ean13("789100000104")),
    ("105", "Leite Integral 1L", "5,29", 40, ean13("789100000105")),
    ("106", "Leite Integral 1L Caixa", "5,29", 6, ean13("789100000105")),
    ("107", "Refrigerante Cola 2L", "9,99", 20, "7.89E+12"),
    ("108", "Cerveja Lata 350ml", "4,49", -6, ean13("789100000108")),
    ("109", "Vinho Tinto Seco 750ml", "39,90", 7, ean13("789100000109")),
    ("110", "Cerveja Sem Álcool 350ml", "4,99", 10, ean13("789100000110")),
    ("111", "Chocolate ao Leite 90g", "6,50", 30, ""),
    ("112", "Shampoo Seda 325ml", "14,90", 9, ean13("789100000112")),
    ("113", "Dipirona 500mg 10 Comprimidos", "6,90", 15, ean13("789100000113")),
    ("114", "Cigarro Box 20un", "12,00", 30, ean13("789100000114")),
    ("115", "Vape Descartável Menta", "79,90", 4, ""),
    ("116", "Seda Slim 50 Folhas", "3,50", 22, ean13("789100000116")),
    ("117", "Fogos de Artifício 12 Tiros", "45,00", 3, ""),
    ("118", "Vela Estrelinha Aniversário", "4,00", 14, ean13("789100000118")),
    ("119", "TAXA DE ENTREGA", "5,00", 1, ""),
    ("120", "Pão Francês kg", "16,90", "2,5", ""),
]


def main(destino: Path = Path(__file__).with_name("produtos_exemplo.xlsx")) -> Path:
    df = pd.DataFrame(PRODUTOS, columns=["Cód.", "Produto", "Vlr. Venda", "Qtd", "EAN"])
    df.to_excel(destino, index=False)
    print(f"Exemplo salvo em {destino}")
    return destino


if __name__ == "__main__":
    main()
