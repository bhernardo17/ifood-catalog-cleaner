# Regras de limpeza

Este documento descreve exatamente o que o limpador faz com cada produto, na ordem em que as regras são avaliadas. O código está em [`ifood_cleaner/rules.py`](../ifood_cleaner/rules.py) e as listas de palavras em [`ifood_cleaner/config.py`](../ifood_cleaner/config.py).

## Regras gerais e regras da loja

O padrão traz só **regras gerais**, que servem para qualquer loja que importa no iFood: a política de produtos proibidos, os itens de controle do caixa, o estoque e os códigos.

Decisões de uma loja específica, como não vender um item pelo app, ficam num **perfil TOML** passado com `-c`. Sem perfil, nenhum item é removido por regra de loja.

## Ordem de avaliação

Cada produto passa pelas regras de cima para baixo e recebe **apenas a primeira** que se aplica.

| # | Grupo | Condição | Status | Estoque | Fica no catálogo? |
|---|---|---|---|---|---|
| 1 | iFood | Tabaco ou nicotina | | | Não, vai para **Proibidos iFood** |
| 2 | iFood | Acessório de fumo sem tabaco | Inativo | sem alteração | Sim, marcado para revisar |
| 3 | Loja | Palavra de remoção do perfil | | | Não, vai para **Removidos** |
| 4 | Geral | Item de serviço (`TAXA`, `VALE`, `AVULSO`) | Inativo | 0 | Sim |
| 5 | Geral | Estoque menor que zero | Inativo | 0 | Sim, marcado para conferir |
| 6 | Geral | Estoque igual a zero | Inativo | 0 | Sim |
| 7 | Geral | Estoque maior que zero | Ativo | sem alteração | Sim |

A ordem importa:

- Um cigarro com estoque negativo é tratado como **proibido** (regra 1), não como erro de estoque. Ele não vai para o app de qualquer forma.
- A política do iFood vem antes das regras da loja. Um perfil não consegue liberar um produto proibido, só acrescentar restrições.

## Política do iFood

### Fonte

O [guia oficial do iFood para parceiros](https://blog-parceiros.ifood.com.br/o-que-vender-no-ifood/), atualizado em 16/02/2026, proíbe cigarros, cigarros eletrônicos, charutos, narguilés e qualquer produto com tabaco ou nicotina na composição. O guia avisa que a política pode mudar sem comunicação prévia e que a lista completa fica no Portal do Parceiro, em **Políticas > Produtos proibidos e ilícitos**.

### Regra 1: proibidos

Palavras padrão: `CIGARRO`, `CIGARRILHA`, `CHARUTO`, `TABACO`, `FUMO`, `PALHEIRO`, `RAPÉ`, `NICOTINA`, `CIGARRO ELETRÔNICO`, `VAPE`, `VAPER`, `PUFF DESCARTÁVEL`, `NARGUILÉ`, `ARGUILE`, `HOOKAH`, `ESSÊNCIA PARA NARGUILÉ`, além de marcas de cigarro eletrônico conhecidas (`IGNITE`, `ELFBAR`, `JUUL`).

Os produtos saem do catálogo e vão para a aba **Proibidos iFood**, para a loja saber exatamente o que ficou de fora.

### Regra 2: revisar

Palavras padrão: `SEDA`, `PITEIRA`, `FILTRO SLIM`, `FILTRO EXTRA SLIM`, `FILTRO PARA CIGARRO`, `TABACARIA`, `DICHAVADOR`, `BOLADOR`, `CARVÃO PARA NARGUILÉ`.

Esses itens não têm tabaco e não aparecem na lista resumida do guia. Como não dá para afirmar se são permitidos, o programa não decide: deixa o item **inativo**, mantém o estoque real e destaca a linha em amarelo. Depois de conferir no Portal do Parceiro, a loja pode ativar o item ou movê-lo para `extra_proibidas`.

Alguns termos de revisão contêm uma palavra proibida, como `FILTRO PARA CIGARRO` e `CARVÃO PARA NARGUILÉ`. Para que eles não caiam na regra 1, o trecho que casou com a lista de revisão é desconsiderado antes de testar a lista de proibidos:

| Nome | Resultado |
|---|---|
| Filtro para Cigarro 100un | revisar (o nome inteiro é um acessório) |
| Carvão para Narguilé 1kg | revisar |
| Kit Seda e Cigarro | proibido (sobra `CIGARRO` depois de tirar `SEDA`) |

### Exceções

Quando o nome tem uma destas palavras, as regras 1 e 2 não se aplicam: `SHAMPOO`, `CONDICIONADOR`, `CREME`, `SABONETE`, `FIO DENTAL`, `CHOCOLATE`, `BALA`, `DOCE`.

| Nome | Sem exceção cairia em | Resultado |
|---|---|---|
| Shampoo Seda 325ml | revisar (`SEDA`) | segue as regras de estoque |
| Condicionador Seda | revisar (`SEDA`) | segue as regras de estoque |

Alguns produtos comuns nem chegam a casar, porque as palavras são específicas:

| Nome | Por que não casa |
|---|---|
| Filtro de Café 103 | a lista tem `FILTRO SLIM`, não `FILTRO` sozinho |
| Essência de Baunilha | a lista tem `ESSÊNCIA PARA NARGUILÉ`, não `ESSÊNCIA` sozinha |
| Chocolate Cigarrinho | `CIGARRINHO` não é a palavra inteira `CIGARRO` |
| Isqueiro Grande | isqueiro não está em nenhuma lista |

## Regras da loja

### Regra 3: remover

Lista vazia por padrão. O perfil [`perfis/exemplo-conveniencia.toml`](../perfis/exemplo-conveniencia.toml) mostra o caso que deu origem ao projeto: bebidas montadas no balcão (`COPÃO`) que a loja decidiu não vender pelo app.

## Controle de estoque e cadastro

### Regra 4: itens de serviço

Taxas, vales e lançamentos avulsos são usados no caixa, mas não são produtos. Ficam inativos e zerados em vez de excluídos, para que o histórico continue batendo com o sistema interno.

### Regra 5: estoque negativo

Normalmente é venda registrada sem entrada de mercadoria. Ativar esses itens faria o iFood vender algo que talvez não exista, então ficam inativos até alguém conferir a prateleira.

### Regras 6 e 7: estoque zero e positivo

Produto sem estoque fica cadastrado e inativo, para ser reativado quando chegar reposição. Com estoque, fica ativo.

## Como as palavras são comparadas

Antes de comparar, o nome do produto e as palavras passam por:

1. remoção de acentos (`Narguilé` vira `NARGUILE`);
2. conversão para maiúsculas;
3. junção de espaços repetidos.

A comparação usa **palavra inteira** e aceita o **plural com S**:

| Nome | Palavra | Resultado |
|---|---|---|
| `CIGARROS MAÇO` | CIGARRO | casa (plural) |
| `Sedas King Size` | SEDA | casa (plural) |
| `Vale Presente R$50` | VALE | casa |
| `Vinho Valentim Tinto` | VALE | não casa |
| `copão vodka` | COPÃO | casa |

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

O estoque é convertido para número aceitando os formatos `12`, `-3`, `2,5` e `1.234,5`. Textos que não são número viram `0`.

## Canal

Todo produto mantido recebe `iFood App` na coluna `Canal`. O valor pode ser trocado em `regras.canal_padrao`.

## Mantendo as listas atualizadas

Quando a política do iFood mudar:

1. Atualize as listas em `ifood_cleaner/config.py` **e** em `web/rules.js`.
2. Acrescente casos em `tests/test_rules.py` e `web/rules.test.mjs`.
3. Atualize este documento e o `CHANGELOG.md`.

Para uma mudança só na sua loja, prefira os campos `extra_*` do perfil, que não exigem mexer no código.
