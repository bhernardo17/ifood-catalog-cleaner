# iFood Catalog Cleaner

[![Testes](https://github.com/bhernardo17/ifood-catalog-cleaner/actions/workflows/tests.yml/badge.svg)](https://github.com/bhernardo17/ifood-catalog-cleaner/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

**[Experimente a demo online](https://ifood-catalog-cleaner.vercel.app)**: envie uma planilha ou use os dados de exemplo, direto no navegador.

Ferramenta de linha de comando que pega a planilha de produtos exportada do sistema da loja e devolve um catálogo pronto para importar no iFood: status certo, estoque coerente, códigos preenchidos e um relatório do que foi alterado.

## O problema

Uma loja de conveniência com cerca de 2.000 itens precisava subir o catálogo no iFood. A exportação do sistema interno vinha com:

- produtos com estoque zerado ou **negativo** (erro de lançamento no caixa);
- itens que não são produtos, como **TAXA**, **VALE** e **AVULSO**, usados só para controle interno;
- itens que não devem ir para o app de jeito nenhum;
- produtos **sem código de barras**, ou com o código corrompido pelo Excel (`7.89E+12`).

Corrigir isso à mão, linha por linha, levaria horas e erraria fácil. Este projeto transforma as regras combinadas com a loja em código testado.

## O que ele faz

| Situação na planilha | O que acontece |
|---|---|
| Nome com `COPÃO` (com ou sem acento) | Sai do catálogo e vai para a aba **Removidos** |
| Nome com `TAXA`, `VALE` ou `AVULSO` | Fica **Inativo** com estoque **0** (não é excluído) |
| Estoque negativo | Estoque vira **0**, fica **Inativo** e é marcado para conferência |
| Estoque zero | Fica **Inativo** |
| Estoque positivo | Fica **Ativo** |
| Sem código de barras válido | Usa o **Código PLU/interno** no lugar |
| Todos os produtos mantidos | Canal definido como **iFood App** |

As regras são aplicadas nessa ordem, e cada produto recebe só a primeira que se encaixa. O detalhamento e os casos de borda estão em [docs/regras.md](docs/regras.md).

## Antes e depois

Entrada (`examples/produtos_exemplo.xlsx`, dados fictícios):

| Descrição | Estoque | Código de Barras | Código Plu |
|---|---:|---|---|
| Refrigerante Cola 2L | 24 | 7890000000017 | 1001 |
| Cerveja Lata 350ml | -3 | 7890000000031 | 1003 |
| Salgadinho Queijo 90g | 12 | | 1004 |
| TAXA DE ENTREGA | 5 | | 9001 |
| COPÃO Gin Tônica | 8 | | 9004 |
| Isqueiro Pequeno | 15 | 7.89E+12 | 1007 |

Saída (`examples/produtos_exemplo_ifood.xlsx`):

| Descrição | Estoque | Status | Código de Barras | Regra aplicada |
|---|---:|---|---|---|
| Refrigerante Cola 2L | 24 | Ativo | 7890000000017 | Ativo |
| Cerveja Lata 350ml | 0 | Inativo | 7890000000031 | Estoque negativo: zerado e inativado (conferir) |
| Salgadinho Queijo 90g | 12 | Ativo | 1004 | Ativo |
| TAXA DE ENTREGA | 0 | Inativo | 9001 | Item de serviço: inativado e zerado |
| Isqueiro Pequeno | 15 | Ativo | 1007 | Ativo |

O `COPÃO Gin Tônica` aparece na aba **Removidos**. No terminal sai o resumo:

```
Catálogo salvo em examples/produtos_exemplo_ifood.xlsx

  Total lido                            13
  Ativos                                 5
  Inativados por estoque zero            2
  Estoque negativo (conferir)            1
  Itens de serviço inativados            3
  Removidos                              2
  Código PLU no lugar do de barras       6
  Sem nenhum código                      1
```

## Instalação

Requer Python 3.11 ou superior.

```bash
git clone https://github.com/bhernardo17/ifood-catalog-cleaner.git
cd ifood-catalog-cleaner
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
```

## Uso

```bash
# Saída padrão: <nome>_ifood.xlsx na mesma pasta
ifood-cleaner produtos.xlsx

# Escolhendo o arquivo de saída
ifood-cleaner produtos.xlsx -o catalogo_ifood.xlsx

# Planilha com nomes de coluna diferentes
ifood-cleaner produtos.csv -c config.toml
```

Também funciona sem instalar: `python -m ifood_cleaner produtos.xlsx`.

Aceita `.xlsx` e `.csv` (o separador é detectado sozinho). Os códigos são lidos como texto, então zeros à esquerda não se perdem.

### A planilha gerada

| Aba | Conteúdo |
|---|---|
| **Catálogo iFood** | Produtos mantidos, com `Status`, `Canal`, `Regra aplicada` e `Origem do código`. Linhas em amarelo pedem conferência manual. |
| **Relatório** | As mesmas contagens exibidas no terminal. |
| **Removidos** | Itens retirados do catálogo (só aparece se houver algum). |

Para testar com os dados de exemplo:

```bash
python examples/gerar_exemplo.py
ifood-cleaner examples/produtos_exemplo.xlsx
```

## Demo web

A pasta `web/` tem uma página estática, publicada no Vercel, que aplica as mesmas regras no navegador. A planilha é lida e processada no próprio aparelho e não é enviada a nenhum servidor.

As regras foram portadas para JavaScript em `web/rules.js`. Para garantir que as duas versões não se afastem, `web/rules.test.mjs` cobre os mesmos casos dos testes Python e confere que o exemplo gera exatamente o mesmo resumo.

```bash
node --test web/rules.test.mjs        # testes da versão web
python -m http.server -d web 8000     # abrir em http://localhost:8000
```

No Vercel, o projeto usa `web` como diretório raiz e o `web/vercel.json` publica os arquivos sem etapa de build.

## Configuração

Por padrão o programa espera as colunas `Descrição`, `Estoque`, `Código de Barras` e `Código Plu`. Se o seu sistema exporta com outros nomes, ou se as palavras-chave forem diferentes, copie o [config.example.toml](config.example.toml) e ajuste:

```toml
[columns]
nome = "Produto"
estoque = "Qtd Atual"

[regras]
palavras_servico = ["TAXA", "VALE", "AVULSO", "BRINDE"]
palavras_remover = ["COPÃO", "COMBO INTERNO"]
```

Chaves que não existem geram erro, para que um erro de digitação não passe despercebido.

## Uso como biblioteca

```python
import pandas as pd
from ifood_cleaner import Config, limpar

resultado = limpar(pd.read_excel("produtos.xlsx", dtype=str), Config())
resultado.catalogo   # DataFrame pronto para o iFood
resultado.removidos  # itens retirados
resultado.resumo     # dicionário com as contagens
```

## Estrutura

```
ifood_cleaner/
  config.py    # colunas e palavras-chave, com leitura de TOML
  rules.py     # regras de limpeza (núcleo, sem acesso a arquivos)
  io.py        # leitura de xlsx/csv e escrita da planilha com relatório
  cli.py       # interface de linha de comando
examples/      # gerador de planilha fictícia
tests/         # testes com pytest
docs/          # documentação das regras
web/           # demo web estática (Vercel)
  rules.js         # regras portadas para JavaScript
  rules.test.mjs   # testes da versão web
```

As regras ficam separadas da leitura e escrita de arquivos, o que permite testá-las com DataFrames em memória e reaproveitá-las em outra interface no futuro.

## Testes

```bash
pip install -e ".[dev]"
pytest
```

Os testes rodam automaticamente no GitHub Actions a cada push: a versão Python em 3.11, 3.12 e 3.13, e a versão web em Node 22.

## Limitações

- O programa não fala com a API do iFood; ele prepara a planilha para a importação pelo Portal do Parceiro.
- Os itens com estoque negativo são zerados por segurança. O estoque real precisa ser conferido e lançado à mão.
- A identificação de itens de serviço é por palavra no nome. Um produto legítimo com "VALE" no nome seria inativado; nesse caso, ajuste `palavras_servico` no config.

## Licença

[MIT](LICENSE) © Bhernardo Ramos Vieira
