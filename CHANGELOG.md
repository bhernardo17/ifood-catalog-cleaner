# Changelog

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa [versionamento semântico](https://semver.org/lang/pt-BR/).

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
