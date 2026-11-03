# Como contribuir

Sugestões e correções são bem-vindas.

## Ambiente

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Fluxo

1. Abra uma issue descrevendo o problema ou a ideia.
2. Crie um branch a partir do `main`.
3. Escreva ou ajuste os testes em `tests/` junto com a mudança.
4. Confirme que `pytest` passa.
5. Atualize o `CHANGELOG.md` e, se a regra mudou, o `docs/regras.md`.
6. Abra o pull request.

## Planilhas reais

Não envie planilhas com dados reais de lojas (preços, estoque, fornecedores). Para reproduzir um problema, use ou adapte `examples/gerar_exemplo.py`.
