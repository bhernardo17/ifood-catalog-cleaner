# Changelog

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa [versionamento semântico](https://semver.org/lang/pt-BR/).

## [3.0.0] - 2026-12-09

Funciona com a planilha de **qualquer loja de produtos**, não só com o formato de uma conveniência.

### Adicionado
- Detecção automática das colunas pelo cabeçalho (`Produto`, `Vlr. Venda`, `Qtd`, `EAN`, `Cód.`...) e, se o cabeçalho for genérico, pelo conteúdo.
- Regras novas: armas e munições e fogos de artifício saem do catálogo; vela com faísca e remédios (em loja que não é farmácia) ficam inativos para conferir; produto sem preço fica inativo.
- Opção de farmácia (`--farmacia` na linha de comando).
- Avisos de bebida alcoólica, código de barras inválido e código repetido.
- Validação do dígito verificador do EAN.
- Explicação em português simples para cada produto (`O que fizemos`, `Atenção`, `Conferir`).
- Leitura de CSV em Latin-1.
- Ferramenta web refeita em React + Vite, em três etapas: enviar, conferir colunas, ver resultado.
- `regras.json` e `tests/casos.json` compartilhados entre Python e web.

### Mudado
- **Quebra de compatibilidade:** a planilha mantém as colunas originais e acrescenta as explicações. Saíram as colunas `Canal`, `Regra aplicada` e `Origem do código`.
- **Quebra de compatibilidade:** código de barras inválido fica em branco com aviso, em vez de ser trocado pelo código interno.
- **Quebra de compatibilidade:** perfil TOML usa `[colunas]` e `[regras]` com os campos de `perfis/exemplo.toml`; `config.example.toml` e `perfis/exemplo-conveniencia.toml` saíram.
- Abas da planilha: `Catálogo`, `Resumo` e `Fora do catálogo`.

## [2.0.0] - 2026-11-03

Regras separadas em **gerais**, que valem para qualquer loja, e **da loja**, num perfil opcional.

### Adicionado
- Política do iFood: produtos com tabaco ou nicotina (cigarro, cigarro eletrônico, vape, charuto, narguilé e similares) saem do catálogo e vão para a aba **Proibidos iFood**. Fonte: guia oficial de parceiros do iFood, atualizado em 16/02/2026.
- Acessórios de fumo sem tabaco (seda, piteira, filtro, dichavador) ficam inativos, com o estoque mantido, e destacados para revisão no Portal do Parceiro.
- Lista de exceções para evitar falso positivo, como Shampoo Seda.
- Aceita plural com S nas palavras-chave (CIGARRO pega CIGARROS).
- Campos `extra_proibidas`, `extra_revisar` e `extra_excecoes`, que acrescentam às listas padrão.
- Perfil de exemplo em `perfis/exemplo-conveniencia.toml`.
- Demo web: campos de regras da loja, aba Proibidos iFood e seção de regras reorganizada.

### Alterado
- **Quebra de compatibilidade:** `COPÃO` deixou de ser regra padrão. Para manter o comportamento anterior, use `-c perfis/exemplo-conveniencia.toml`.
- O resumo passou a separar "Proibidos pelo iFood" e "Removidos pela loja".
- `Resultado` ganhou o campo `proibidos`.
- O config rejeita seções desconhecidas, além de chaves desconhecidas.

## [1.1.0] - 2026-11-03

### Adicionado
- Demo web estática em `web/`, com as regras portadas para JavaScript e processamento 100% no navegador.
- Testes da versão web com `node --test`, incluindo a conferência do resumo do exemplo contra a versão Python.
- Configuração de deploy no Vercel (`web/vercel.json`, com `web` como diretório raiz).
- Job da versão web no GitHub Actions.

## [1.0.0] - 2026-11-03

### Adicionado
- Regras de limpeza: remoção por palavra-chave, inativação de itens de serviço, tratamento de estoque zero e negativo.
- Uso do código PLU quando o código de barras está vazio ou inválido.
- Canal padrão `iFood App` para todos os produtos mantidos.
- Planilha de saída com abas Catálogo iFood, Relatório e Removidos, e destaque das linhas a conferir.
- Leitura de `.xlsx` e `.csv` preservando códigos como texto.
- Configuração de colunas e palavras-chave por arquivo TOML.
- Interface de linha de comando `ifood-cleaner`.
- Testes com pytest e CI no GitHub Actions.
