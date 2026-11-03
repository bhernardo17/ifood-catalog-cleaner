# Changelog

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa [versionamento semântico](https://semver.org/lang/pt-BR/).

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
