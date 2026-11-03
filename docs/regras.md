# Regras de limpeza

Este documento descreve exatamente o que o limpador faz com cada produto, na ordem em que as regras são avaliadas. O código correspondente está em [`ifood_cleaner/rules.py`](../ifood_cleaner/rules.py).

## Ordem de avaliação

Cada produto passa pelas regras de cima para baixo e recebe **apenas a primeira** que se aplica.

| # | Condição | Status | Estoque | Mantido no catálogo? |
|---|---|---|---|---|
| 1 | Nome contém palavra de remoção (`COPÃO`) | | | Não, vai para a aba Removidos |
| 2 | Nome contém palavra de serviço (`TAXA`, `VALE`, `AVULSO`) | Inativo | 0 | Sim |
| 3 | Estoque menor que zero | Inativo | 0 | Sim, marcado para conferir |
| 4 | Estoque igual a zero | Inativo | 0 | Sim |
| 5 | Estoque maior que zero | Ativo | sem alteração | Sim |

A ordem importa. Um `TAXA DE ENTREGA` com estoque negativo é tratado como item de serviço (regra 2), não como erro de estoque (regra 3), porque o estoque dele nunca fez sentido.

## Por que cada regra existe

**Remoção (COPÃO).** São bebidas montadas no balcão que a loja decidiu não vender pelo app. Não faz sentido mantê-las nem inativas.

**Itens de serviço.** Taxas, vales e lançamentos avulsos são usados no caixa, mas não são produtos. Ficam inativos e zerados em vez de excluídos, para que o histórico continue batendo com o sistema interno.

**Estoque negativo.** Normalmente é venda registrada sem entrada de mercadoria. Ativar esses itens faria o iFood vender algo que talvez não exista, então ficam inativos até alguém conferir a prateleira. A coluna `Regra aplicada` traz a palavra "conferir" e a linha fica em amarelo.

**Estoque zero.** Produto existe, mas acabou. Fica cadastrado e inativo para ser reativado quando chegar reposição.

## Correspondência de palavras

Antes de comparar, o nome do produto e as palavras-chave passam por:

1. remoção de acentos (`Copão` vira `COPAO`);
2. conversão para maiúsculas;
3. remoção de espaços nas pontas.

A comparação usa **palavra inteira**. Por isso:

| Nome | Palavra | Resultado |
|---|---|---|
| `Vale Presente R$50` | VALE | casa |
| `Vinho Valentim Tinto` | VALE | não casa |
| `copão vodka` | COPÃO | casa |
| `Gelo Avulso` | AVULSO | casa |

## Códigos

O iFood usa o código de barras (EAN) para identificar produtos. Um valor é considerado código de barras válido quando:

- contém apenas dígitos, depois de remover um `.0` final que o Excel costuma acrescentar;
- não é formado só por zeros.

Valores como vazio, `0`, `000` e `7.89E+12` (notação científica, quando o Excel já perdeu os dígitos) são inválidos. Nesses casos o programa usa o **Código PLU/interno**. A coluna `Origem do código` informa de onde veio o valor:

| Origem | Significado |
|---|---|
| `código de barras` | O EAN original era válido |
| `código PLU` | Foi usado o código interno da loja |
| `sem código` | Nenhum dos dois existia. A linha fica em amarelo |

## Estoque

O estoque é convertido para número aceitando os formatos `12`, `-3`, `2,5` e `1.234,5`. Textos que não são número viram `0` e o produto cai na regra 4.

## Canal

Todo produto mantido recebe `iFood App` na coluna `Canal`. O valor pode ser trocado em `regras.canal_padrao` no arquivo de configuração.
