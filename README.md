# iFood Catalog Cleaner

[![Testes](https://github.com/bhernardo17/ifood-catalog-cleaner/actions/workflows/tests.yml/badge.svg)](https://github.com/bhernardo17/ifood-catalog-cleaner/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

**[Experimente a demo online](https://ifood-catalog-cleaner.vercel.app)**: envie uma planilha ou use os dados de exemplo, direto no navegador.

Ferramenta que pega a planilha de produtos exportada do sistema de uma loja e devolve um catálogo pronto para importar no iFood. Ela tira o que a política do iFood proíbe, separa o que precisa de revisão, ajusta status e estoque, preenche códigos e gera um relatório do que mudou.

## O problema

O projeto nasceu na importação do catálogo de uma loja de conveniência com cerca de 2.000 itens. A exportação do sistema interno vinha com:

- produtos que o **iFood não permite vender**, como cigarros e outros itens de tabacaria;
- produtos com estoque zerado ou **negativo** (erro de lançamento no caixa);
- itens que não são produtos, como **TAXA**, **VALE** e **AVULSO**, usados só para controle interno;
- produtos **sem código de barras**, ou com o código corrompido pelo Excel (`7.89E+12`).

Esses problemas não são exclusivos de uma loja. Por isso as regras foram separadas em duas partes: **regras gerais**, que valem para qualquer loja que importa no iFood, e **regras da loja**, num perfil opcional.

## As regras

Cada produto passa pelas regras nesta ordem e recebe só a primeira que se encaixa.

### Política do iFood (geral)

| Situação | O que acontece |
|---|---|
| Produto com tabaco ou nicotina: cigarro, cigarro eletrônico, vape, charuto, cigarrilha, fumo, palheiro, narguilé, essência para narguilé | Sai do catálogo e vai para a aba **Proibidos iFood** |
| Acessório de fumo sem tabaco: seda, piteira, filtro slim, dichavador, bolador | Fica **Inativo**, com o estoque mantido, e é destacado para **revisar no Portal do Parceiro** |

A base é o [guia oficial do iFood para parceiros](https://blog-parceiros.ifood.com.br/o-que-vender-no-ifood/) (atualizado em 16/02/2026). Ele proíbe cigarros, cigarros eletrônicos, charutos, narguilés e qualquer produto com tabaco ou nicotina. Seda, piteira e filtro não aparecem nessa lista resumida. Como a lista completa só está no Portal do Parceiro, em **Políticas > Produtos proibidos e ilícitos**, esses acessórios ficam inativos em vez de serem apagados.

Para evitar falso positivo, nomes como **Shampoo Seda**, **filtro de café**, **essência de baunilha** e **chocolate cigarrinho** não entram nessas regras.

### Regras da loja (perfil opcional)

| Situação | O que acontece |
|---|---|
| Nome com uma palavra definida pela loja (ex.: `COPÃO`) | Sai do catálogo e vai para a aba **Removidos** |

Vazia por padrão. Veja [perfis/exemplo-conveniencia.toml](perfis/exemplo-conveniencia.toml).

### Controle de estoque e cadastro (geral)

| Situação | O que acontece |
|---|---|
| Nome com `TAXA`, `VALE` ou `AVULSO` | Fica **Inativo** com estoque **0** (não é excluído) |
| Estoque negativo | Estoque vira **0**, fica **Inativo** e é marcado para conferência |
| Estoque zero | Fica **Inativo** |
| Estoque positivo | Fica **Ativo** |
| Sem código de barras válido | Usa o **Código PLU/interno** no lugar |
| Todos os produtos mantidos | Canal definido como **iFood App** |

O detalhamento e os casos de borda estão em [docs/regras.md](docs/regras.md).

## Antes e depois

Entrada (`examples/produtos_exemplo.xlsx`, dados fictícios, trecho):

| Descrição | Estoque | Código de Barras | Código Plu |
|---|---:|---|---|
| Refrigerante Cola 2L | 24 | 7890000000017 | 1001 |
| Cerveja Lata 350ml | -3 | 7890000000031 | 1003 |
| TAXA DE ENTREGA | 5 | | 9001 |
| Cigarro Box 20un | 30 | 7890000000055 | 2001 |
| Seda Slim 50 Folhas | 25 | 7890000000062 | 2004 |
| Shampoo Seda 325ml | 9 | 7890000000079 | 1008 |
| Isqueiro Pequeno | 15 | 7.89E+12 | 1007 |

Saída (`examples/produtos_exemplo_ifood.xlsx`):

| Descrição | Estoque | Status | Código de Barras | Regra aplicada |
|---|---:|---|---|---|
| Refrigerante Cola 2L | 24 | Ativo | 7890000000017 | Ativo |
| Cerveja Lata 350ml | 0 | Inativo | 7890000000031 | Estoque negativo: zerado e inativado (conferir) |
| TAXA DE ENTREGA | 0 | Inativo | 9001 | Item de serviço: inativado e zerado |
| Seda Slim 50 Folhas | 25 | Inativo | 7890000000062 | Acessório de fumo: inativado, revisar no Portal do Parceiro |
| Shampoo Seda 325ml | 9 | Ativo | 7890000000079 | Ativo |
| Isqueiro Pequeno | 15 | Ativo | 1007 | Ativo |

O `Cigarro Box 20un` vai para a aba **Proibidos iFood**. No terminal sai o resumo:

```
  Total lido                            20
  Ativos                                 9
  Inativados por estoque zero            2
  Estoque negativo (conferir)            1
  Itens de serviço inativados            3
  Acessórios para revisar                2
  Proibidos pelo iFood                   3
  Removidos pela loja                    0
  Código PLU no lugar do de barras       9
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
# Só regras gerais. Saída padrão: <nome>_ifood.xlsx na mesma pasta
ifood-cleaner produtos.xlsx

# Com as regras de uma loja
ifood-cleaner produtos.xlsx -c perfis/exemplo-conveniencia.toml

# Escolhendo o arquivo de saída
ifood-cleaner produtos.xlsx -o catalogo_ifood.xlsx
```

Também funciona sem instalar: `python -m ifood_cleaner produtos.xlsx`.

Aceita `.xlsx` e `.csv` (o separador é detectado sozinho). Os códigos são lidos como texto, então zeros à esquerda não se perdem.

### A planilha gerada

| Aba | Conteúdo |
|---|---|
| **Catálogo iFood** | Produtos que vão para a importação, com `Status`, `Canal`, `Regra aplicada` e `Origem do código`. Linhas em amarelo pedem conferência ou revisão. |
| **Relatório** | As mesmas contagens exibidas no terminal. |
| **Proibidos iFood** | Itens com tabaco ou nicotina, retirados do catálogo. |
| **Removidos** | Itens retirados pelas regras da loja. |

As duas últimas abas só aparecem quando há algum item nelas.

Para testar com os dados de exemplo:

```bash
python examples/gerar_exemplo.py
ifood-cleaner examples/produtos_exemplo.xlsx
```

## Configuração e perfis de loja

Tudo é configurável por um arquivo TOML. Só é preciso escrever o que muda em relação ao padrão. O [config.example.toml](config.example.toml) lista todas as opções.

```toml
[columns]
nome = "Produto"          # se o seu sistema exporta com outros nomes
estoque = "Qtd Atual"

[regras]
palavras_remover = ["COPÃO", "COMBO INTERNO"]   # regras da loja
extra_proibidas = ["POD"]                        # acrescenta à lista do iFood
extra_excecoes = ["SEDA DENTAL"]                 # nomes que caíram numa regra por engano
```

Os campos `extra_*` **acrescentam** às listas padrão. Para substituir uma lista inteira, use `palavras_proibidas_ifood`, `palavras_revisar`, `excecoes` ou `palavras_servico`. Chaves que não existem geram erro, para que um erro de digitação não passe despercebido.

Na demo web, as mesmas três opções de loja ficam em **Regras da sua loja**.

## Demo web

A pasta `web/` tem uma página estática, publicada no Vercel, que aplica as mesmas regras no navegador. A planilha é lida e processada no próprio aparelho e não é enviada a nenhum servidor.

As regras foram portadas para JavaScript em `web/rules.js`. Para garantir que as duas versões não se afastem, `web/rules.test.mjs` cobre os mesmos casos dos testes Python e confere que o exemplo gera exatamente o mesmo resumo, com e sem perfil de loja.

```bash
node --test web/rules.test.mjs        # testes da versão web
python -m http.server -d web 8000     # abrir em http://localhost:8000
```

No Vercel, o projeto usa `web` como diretório raiz e o `web/vercel.json` publica os arquivos sem etapa de build.

## Uso como biblioteca

```python
import pandas as pd
from ifood_cleaner import Config, limpar

cfg = Config(palavras_remover=["COPÃO"])   # ou Config.load("perfil.toml")
resultado = limpar(pd.read_excel("produtos.xlsx", dtype=str), cfg)
resultado.catalogo   # DataFrame pronto para o iFood
resultado.proibidos  # itens barrados pela política do iFood
resultado.removidos  # itens retirados pelas regras da loja
resultado.resumo     # dicionário com as contagens
```

## Estrutura

```
ifood_cleaner/
  config.py    # listas de palavras, colunas e leitura de TOML
  rules.py     # regras de limpeza (núcleo, sem acesso a arquivos)
  io.py        # leitura de xlsx/csv e escrita da planilha com relatório
  cli.py       # interface de linha de comando
perfis/        # perfis com regras de lojas específicas
examples/      # gerador de planilha fictícia
tests/         # testes com pytest
docs/          # documentação das regras
web/           # demo web estática (Vercel)
  rules.js         # regras portadas para JavaScript
  rules.test.mjs   # testes da versão web
```

As regras ficam separadas da leitura e escrita de arquivos, o que permite testá-las com DataFrames em memória e reaproveitá-las em outra interface.

## Testes

```bash
pip install -e ".[dev]"
pytest
```

Os testes rodam automaticamente no GitHub Actions a cada push: a versão Python em 3.11, 3.12 e 3.13, e a versão web em Node 22.

## Limitações

- **A política do iFood muda.** As listas seguem o guia público de fevereiro de 2026. Antes de importar, confira a lista completa no Portal do Parceiro e, se preciso, ajuste com `extra_proibidas`.
- **A identificação é pelo nome do produto.** Um item com nome genérico, como "Pod Menta", pode passar. Revise a aba Catálogo, ou acrescente o termo em `extra_proibidas`.
- **Seda, piteira e filtro ficam para revisão humana.** O programa não decide se eles podem ser vendidos.
- O programa não fala com a API do iFood; ele prepara a planilha para a importação pelo Portal do Parceiro.
- Itens com estoque negativo são zerados por segurança. O estoque real precisa ser conferido e lançado à mão.

## Licença

[MIT](LICENSE) © Bhernardo Ramos Vieira
