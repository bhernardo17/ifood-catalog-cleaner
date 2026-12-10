# iFood Catalog Cleaner

[![Testes](https://github.com/bhernardo17/ifood-catalog-cleaner/actions/workflows/tests.yml/badge.svg)](https://github.com/bhernardo17/ifood-catalog-cleaner/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![React](https://img.shields.io/badge/web-React%20%2B%20Vite-61DAFB)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

**[Use a ferramenta online](https://ifood-catalog-cleaner.vercel.app)**: envie a planilha da sua loja ou teste com um mercadinho de exemplo. Tudo roda no navegador.

Pega a planilha de produtos que o sistema de qualquer loja exporta, do jeito que ela vier, e devolve o catálogo pronto para o iFood. A ferramenta descobre sozinha qual coluna é nome, preço, estoque e código de barras, tira o que o iFood não permite vender, separa o que precisa de atenção e **explica cada mudança em português simples**.

![Resultado da limpeza na ferramenta web](docs/tela.png)

## O problema

O projeto nasceu na importação do catálogo de uma loja de conveniência com cerca de 2.000 itens. A planilha exportada pelo sistema vinha com produtos que o iFood proíbe, estoque negativo, itens que nem são produtos (taxa, vale) e códigos de barras estragados pelo Excel (`7.89E+12`).

A primeira versão resolvia isso para aquela loja. Esta versão resolve para **qualquer loja que vende produtos**: mercado, conveniência, adega, farmácia, pet shop. Cada sistema exporta colunas com nomes diferentes, então a ferramenta não depende de nenhum formato.

## Como funciona

1. **Envie a planilha** (.xlsx, .xls ou .csv, inclusive CSV em Latin-1 com ponto e vírgula, comum em sistemas brasileiros).
2. **Confira as colunas.** A ferramenta reconhece cabeçalhos como `Descrição`, `Produto`, `Vlr. Venda`, `Qtd`, `EAN` e `Cód.`. Se o cabeçalho for genérico (`A`, `B`, `C`), ela olha o conteúdo: a coluna com números de 8 a 14 dígitos é o código de barras, a de textos mais longos é o nome. Você pode trocar qualquer escolha.
3. **Veja o resultado.** Cada produto aparece com a situação (ativo, inativo ou fora do catálogo), o que foi feito e por quê. O filtro "Precisam de conferência" mostra só o que pede seus olhos.
4. **Baixe a planilha.** Ela mantém as suas colunas originais e acrescenta `Status`, `O que fizemos`, `Atenção` e `Conferir`. Os itens retirados vão para a aba **Fora do catálogo**, com o motivo.

## As regras

Cada produto recebe a primeira regra que se encaixa. O detalhe de cada uma está em [docs/regras.md](docs/regras.md).

| Situação | Exemplos | O que acontece |
|---|---|---|
| Proibido pelo iFood | cigarro, vape, narguilé, munição, spray de pimenta, fogos, rojão | Sai do catálogo |
| A loja não quer vender pelo app | palavras que você escolhe | Sai do catálogo |
| Pode ser barrado | seda, piteira, vela estrelinha | Inativo, para conferir |
| Remédio em loja que não é farmácia | dipirona, paracetamol, "10 comprimidos" | Inativo, para conferir |
| Controle do caixa | taxa, vale, avulso | Inativo, estoque zero |
| Sem preço | preço vazio ou zero | Inativo, para conferir |
| Estoque negativo | -3 | Estoque zero, inativo, para conferir |
| Sem estoque | 0 | Inativo |

E avisos que não mudam a situação:

- **Bebida alcoólica**: lembra que o iFood proíbe a venda para menores de 18 anos.
- **Código de barras**: confere o dígito verificador do EAN, pega códigos estragados pelo Excel e códigos repetidos em produtos diferentes.
- **Remédio em farmácia**: continua ativo, com lembrete sobre receita.

Para não errar à toa, **Shampoo Seda**, **filtro de café**, **chocolate cigarrinho**, **cerveja sem álcool** e **vinagre de vinho** passam direto.

A base é o [guia público do iFood para parceiros](https://blog-parceiros.ifood.com.br/o-que-vender-no-ifood/) (fevereiro de 2026). A lista completa só existe no Portal do Parceiro, em **Políticas > Produtos proibidos e ilícitos**, por isso o que é duvidoso fica inativo em vez de ser apagado.

## Uma regra, duas versões

A ferramenta existe em duas formas:

- **Web** (`web/`): React + Vite, publicada no Vercel. Lê e gera a planilha no próprio navegador com SheetJS; nada é enviado a servidor.
- **Linha de comando e biblioteca** (`ifood_cleaner/`): Python, para quem quer automatizar.

As duas leem as mesmas palavras e textos de [`ifood_cleaner/regras.json`](ifood_cleaner/regras.json) e passam pelos mesmos casos de teste de [`tests/casos.json`](tests/casos.json). Se uma regra muda num lugar, muda nos dois, e os testes das duas versões conferem que continuam decidindo igual.

## Linha de comando

Requer Python 3.11 ou superior.

```bash
git clone https://github.com/bhernardo17/ifood-catalog-cleaner.git
cd ifood-catalog-cleaner
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .

ifood-cleaner produtos.xlsx              # gera produtos_ifood.xlsx
ifood-cleaner produtos.csv --farmacia    # loja é farmácia ou drogaria
ifood-cleaner produtos.xlsx -c perfil.toml
```

O terminal mostra quais colunas foram encontradas e o resumo:

```
Colunas encontradas:
  Nome              Produto
  Preço             Vlr. Venda
  Estoque           Qtd
  Código de barras  EAN
  Código interno    Cód.
  Status            (não encontrada)

  Produtos lidos               20
  Prontos para vender          10
  Inativos                      7
  Fora do catálogo              3
  Precisam de conferência       8
  Com avisos                    8
```

O perfil é opcional e só precisa do que muda. Veja [perfis/exemplo.toml](perfis/exemplo.toml):

```toml
[colunas]
nome = "Descrição do item"          # só se a detecção errar

[regras]
farmacia = false
palavras_remover = ["COPÃO"]        # itens que a loja não vende pelo app
extra_proibidas = ["POD"]           # acrescenta às listas padrão
extra_excecoes = ["SEDA DENTAL"]    # nomes que caíram numa regra por engano
```

Para testar com o mercadinho de exemplo:

```bash
python examples/gerar_exemplo.py
ifood-cleaner examples/produtos_exemplo.xlsx
```

### Como biblioteca

```python
import pandas as pd
from ifood_cleaner import Opcoes, limpar

res = limpar(pd.read_excel("produtos.xlsx", dtype=str), opcoes=Opcoes(farmacia=True))
res.colunas    # {"nome": "Produto", "preco": "Vlr. Venda", ...}
res.catalogo   # DataFrame com as colunas originais e as explicações
res.fora       # itens retirados, com o motivo
res.resumo     # contagens
```

## Ferramenta web

```bash
cd web
npm install
npm run dev      # http://localhost:5173
npm test         # casos compartilhados com o Python
npm run build
```

No Vercel, o projeto usa `web` como diretório raiz, e o `web/vercel.json` roda o build do Vite.

## Estrutura

```
ifood_cleaner/
  regras.json   # palavras, sinônimos de colunas e textos (compartilhado com a web)
  motor.py      # detecção de colunas e regras, sem pandas e sem arquivos
  rules.py      # aplica o motor a um DataFrame
  io.py         # leitura de xlsx/csv e escrita da planilha final
  cli.py        # linha de comando
web/src/
  motor.js      # o mesmo motor em JavaScript
  planilha.js   # leitura e escrita de planilhas no navegador
  App.jsx       # as três etapas da interface
tests/
  casos.json    # casos rodados pelas duas versões
examples/       # gerador do mercadinho fictício
perfis/         # perfil de exemplo
docs/           # documentação das regras
```

## Testes

```bash
pip install -e ".[dev]" && pytest     # Python
cd web && npm test                    # web
```

Rodam no GitHub Actions a cada push: Python 3.11, 3.12 e 3.13 e Node 22.

## Limitações

- **A política do iFood muda.** As listas seguem o guia público de fevereiro de 2026. Confira a lista completa no Portal do Parceiro e, se preciso, ajuste com `extra_proibidas`.
- **A identificação é pelo nome do produto.** Um item com nome genérico, como "Pod Menta", pode passar. Revise o catálogo ou acrescente o termo no perfil.
- **Só lojas de produtos.** Cardápio de restaurante, com adicionais e combos, segue outra lógica e não é coberto.
- **Não fala com a API do iFood.** Prepara a planilha; a importação é feita no Portal do Parceiro.
- Estoque negativo é zerado por segurança. O estoque real precisa ser conferido e lançado à mão.

## Licença

[MIT](LICENSE) © Bhernardo Ramos Vieira
