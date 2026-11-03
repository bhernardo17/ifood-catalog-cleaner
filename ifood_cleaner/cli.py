"""Interface de linha de comando: ifood-cleaner entrada.xlsx -o saida.xlsx"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import Config
from .io import escrever, ler
from .rules import limpar


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ifood-cleaner",
        description="Limpa uma planilha de produtos e prepara o catálogo para importar no iFood.",
    )
    parser.add_argument("entrada", type=Path, help="planilha de produtos (.xlsx ou .csv)")
    parser.add_argument("-o", "--saida", type=Path,
                        help="arquivo de saída (padrão: <entrada>_ifood.xlsx)")
    parser.add_argument("-c", "--config", type=Path,
                        help="arquivo TOML com nomes de colunas e regras")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    if not args.entrada.exists():
        parser.error(f"arquivo não encontrado: {args.entrada}")
    saida = args.saida or args.entrada.with_name(f"{args.entrada.stem}_ifood.xlsx")

    try:
        cfg = Config.load(args.config)
        resultado = limpar(ler(args.entrada, cfg), cfg)
    except (KeyError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    escrever(resultado, saida, cfg)
    largura = max(len(k) for k in resultado.resumo)
    print(f"Catálogo salvo em {saida}\n")
    for indicador, qtd in resultado.resumo.items():
        print(f"  {indicador:<{largura}}  {qtd:>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
