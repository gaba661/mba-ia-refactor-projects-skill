# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração (variáveis de ambiente)

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` / `HOST` | `5000` / `0.0.0.0` | endereço do servidor |
| `FLASK_DEBUG` | `0` | `1` liga o modo debug (nunca em produção) |
| `DB_PATH` | `loja.db` | arquivo SQLite |
| `SECRET_KEY` | aleatória a cada boot | assinatura dos tokens de login |
| `TOKEN_TTL_SECONDS` | `3600` | validade do token |
| `CORS_ORIGINS` | `*` | origens permitidas (separadas por vírgula) |
| `SEED_ADMIN_PASSWORD` / `SEED_CLIENT_PASSWORD` | geradas e exibidas no log do primeiro boot | senhas dos usuários de exemplo |

Rotas protegidas exigem `Authorization: Bearer <token>`, com o token devolvido por `POST /login`.
