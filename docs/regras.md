# Regras de limpeza

O que o limpador faz com cada produto, na ordem em que as regras são avaliadas. As palavras e os textos ficam em [`ifood_cleaner/regras.json`](../ifood_cleaner/regras.json); a lógica, em [`ifood_cleaner/motor.py`](../ifood_cleaner/motor.py) e no espelho [`web/src/motor.js`](../web/src/motor.js).

## 1. Descobrir as colunas

Cada campo tem uma lista de nomes conhecidos (`colunas` no regras.json). Os cabeçalhos são comparados sem acento, sem pontuação e em maiúsculas, então `Cód. Barras`, `COD BARRAS` e `cód barras` são iguais.

- Nome idêntico a um sinônimo vale mais que nome que só contém o sinônimo (`Descrição` ganha de `Descrição reduzida`).
- Palavras em `evitar` descartam a coluna para aquele campo: `Preço de custo` nunca vira preço de venda, `Estoque mínimo` nunca vira estoque.
- O código de barras é procurado antes do código interno, para `Código de barras` não ser confundido com `Código`.
- Cada coluna é usada uma vez só.
- Se não achar nome ou código de barras pelo cabeçalho, olha o conteúdo: a coluna em que 60% ou mais dos valores têm de 8 a 14 dígitos é o código de barras; a coluna com textos mais longos é o nome.

Na ferramenta web, a pessoa confere e pode trocar cada escolha. Na linha de comando, o perfil pode fixar qualquer coluna em `[colunas]`.

Só o **nome** é obrigatório. Sem coluna de preço, a regra de preço não roda; sem estoque, as regras de estoque não rodam.

## 2. Uma regra por produto

Cada produto recebe **a primeira** regra que se aplica.

| # | Regra | Situação | Estoque | Conferir? |
|---|---|---|---|---|
| 1 | Linha sem nome | Fora do catálogo | | |
| 2 | Proibido pelo iFood: tabaco e nicotina, armas e munições, fogos | Fora do catálogo | | |
| 3 | Palavra que a loja escolheu remover | Fora do catálogo | | |
| 4 | Acessório de fumo (seda, piteira, filtro) | Inativo | mantém | Sim |
| 5 | Vela com faísca (estrelinha) | Inativo | mantém | Sim |
| 6 | Remédio, em loja que não é farmácia | Inativo | mantém | Sim |
| 7 | Controle do caixa (taxa, vale, avulso) | Inativo | 0 | |
| 8 | Preço vazio, zero ou negativo | Inativo | mantém | Sim |
| 9 | Estoque negativo | Inativo | 0 | Sim |
| 10 | Estoque zero ou vazio | Inativo | 0 | |
| 11 | O resto | Ativo | mantém | |

A ordem importa: um cigarro com estoque negativo é **proibido** (regra 2), não erro de estoque, porque não pode ir para o app de jeito nenhum. E as regras do iFood vêm antes das da loja: um perfil acrescenta restrições, não libera o que é proibido.

## 3. Avisos

Avisos aparecem na coluna `Atenção` e não mudam a situação.

| Aviso | Quando | Conferir? |
|---|---|---|
| Bebida alcoólica | cerveja, vinho, vodka, cachaça... (menos "sem álcool", vinagre, molho) | |
| Remédio em farmácia | farmácia marcada e nome de remédio | |
| Código de barras inválido | código preenchido que não é EAN válido; o campo fica em branco | Sim |
| Sem código de barras | campo vazio | |
| Código repetido | o mesmo EAN em mais de um produto | Sim |

O EAN é válido com 8, 12, 13 ou 14 dígitos e o dígito verificador certo. O `.0` que o Excel acrescenta a números é desfeito antes de conferir.

## Como as palavras casam

- Sem acento e sem diferença entre maiúsculas e minúsculas: `Copão`, `COPAO` e `copão` são iguais.
- Palavra inteira, aceitando plural com S: `CIGARRO` pega `CIGARROS`, mas não `CIGARRINHO`; `VALE` não pega `VALENTIM`.
- `excecoes` desligam as regras de proibido e de conferir: `Shampoo Seda`, `Chocolate Cigarrinho`, `Filtro de Café`, `Arma de brinquedo`.
- Um acessório com palavra proibida no nome (`Filtro para Cigarro`) é tratado como acessório, não como cigarro.

## Fonte da política

[Guia público do iFood para parceiros](https://blog-parceiros.ifood.com.br/o-que-vender-no-ifood/), fevereiro de 2026: proíbe produtos com tabaco ou nicotina, armas e munições, fogos de artifício, medicamentos fora da legislação e a venda de bebida alcoólica para menores de 18 anos. A lista completa fica no Portal do Parceiro, em **Políticas > Produtos proibidos e ilícitos**. Por isso o que é duvidoso fica inativo para conferência, em vez de ser apagado.
