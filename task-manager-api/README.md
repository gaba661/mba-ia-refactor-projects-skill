# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração (variáveis de ambiente ou `.env`)

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória por execução (com aviso) | assina os tokens de acesso |
| `TOKEN_TTL_SECONDS` | `3600` | validade do token |
| `PORT` / `HOST` | `5000` / `0.0.0.0` | endereço do servidor |
| `FLASK_DEBUG` | `0` | modo debug (nunca em produção) |
| `DATABASE_URL` | `sqlite:///tasks.db` | banco de dados |
| `CORS_ORIGINS` | `*` | origens permitidas (separadas por vírgula) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | vazio / `587` | envio de e-mails |

## Autenticação

`POST /login` devolve um `token`; envie-o como `Authorization: Bearer <token>`. Rotas públicas: `/`, `/health`, `POST /login` e `POST /users` (auto-cadastro com papel `user`). Listagem/exclusão de usuários, escrita de categorias e `/reports/summary` exigem `admin`; dados de um usuário (`/users/<id>`, `/users/<id>/tasks`, `/reports/user/<id>`) exigem o próprio usuário ou `admin`.
