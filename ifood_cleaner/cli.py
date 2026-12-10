"""Linha de comando: ifood-cleaner produtos.xlsx [--farmacia] [-c perfil.toml]"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

from . import __version__
from .io import escrever, ler
from .motor import CAMPOS, Opcoes
from .rules import limpar

ROTULOS = {"nome": "Nome", "preco": "Preço", "estoque": "Estoque", "codigo_barras": "Código de barras",
           "codigo_interno": "Código interno", "status": "Status"}


def carregar_perfil(caminho: Path | None) -> tuple[dict, Opcoes]:
    """Perfil TOML opcional: [colunas] para forçar nomes e [regras] para listas da loja."""
    if caminho is None:
        return {}, Opcoes()
    with open(caminho, "rb") as fh:
        dados = tomllib.load(fh)
    desconhecidas = set(dados) - {"colunas", "regras"}
    if desconhecidas:
        raise ValueError(f"Seção desconhecida no perfil: {sorted(desconhecidas)}")
    colunas = dados.get("colunas", {})
    for campo in colunas:
        if campo not in CAMPOS:
            raise ValueError(f"Coluna desconhecida no perfil: {campo!r}. Use uma de {CAMPOS}.")
    opcoes = Opcoes()
    for chave, valor in dados.get("regras", {}).items():
        if not hasattr(opcoes, chave):
            raise ValueError(f"Regra desconhecida no perfil: {chave!r}")
        setattr(opcoes, chave, valor)
    return colunas, opcoes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ifood-cleaner",
        description="Limpa a planilha de produtos de qualquer loja e prepara o catálogo do iFood.",
    )
    parser.add_argument("entrada", type=Path, help="planilha de produtos (.xlsx ou .csv)")
    parser.add_argument("-o", "--saida", type=Path, help="arquivo de saída (padrão: <entrada>_ifood.xlsx)")
    parser.add_argument("--farmacia", action="store_true", help="a loja é farmácia ou drogaria")
    parser.add_argument("-c", "--perfil", type=Path, help="perfil TOML com colunas e regras da loja")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    if not args.entrada.exists():
        parser.error(f"arquivo não encontrado: {args.entrada}")
    saida = args.saida or args.entrada.with_name(f"{args.entrada.stem}_ifood.xlsx")

    try:
        colunas, opcoes = carregar_perfil(args.perfil)
        opcoes.farmacia = opcoes.farmacia or args.farmacia
        resultado = limpar(ler(args.entrada), colunas, opcoes)
    except (KeyError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    escrever(resultado, saida)
    print(f"Catálogo salvo em {saida}\n")
    print("Colunas encontradas:")
    for campo, cab in resultado.colunas.items():
        print(f"  {ROTULOS[campo]:<17} {cab or '(não encontrada)'}")
    print()
    largura = max(len(k) for k in resultado.resumo)
    for indicador, qtd in resultado.resumo.items():
        print(f"  {indicador:<{largura}}  {qtd:>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
