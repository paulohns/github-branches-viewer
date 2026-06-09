# GitHub Branches Viewer

Aplicação Flask simples para listar branches de um repositório GitHub e aplicar um filtro.

Uso:

1. Instale dependências:

```bash
pip install -r requirements.txt
```

2. Defina (opcional) `GITHUB_TOKEN` para evitar limites de rate limit:

```bash
export GITHUB_TOKEN=seu_token_aqui
```

3. Execute a aplicação:

```bash
python app.py
```

4. Acesse `http://localhost:5000` e informe a URL completa do repositório GitHub, ou passe como query string, por exemplo:

`http://localhost:5000/?repo_url=https://github.com/octocat/Hello-World`

Você também pode definir a URL do repositório em `GITHUB_REPO_URL`.

Observação sobre o filtro: a aplicação retorna branches que começam com `feature/` ou `bugfix/`, ou que não sejam exatamente `master`, `main`, `desenvolvimento` ou `homologacao`.
