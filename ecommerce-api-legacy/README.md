# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração (variáveis de ambiente)

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `DB_PATH` | `:memory:` | Arquivo SQLite |
| `SECRET_KEY` | aleatória a cada boot | Assinatura dos tokens |
| `TOKEN_TTL_SECONDS` | `3600` | Validade do token |
| `ADMIN_EMAILS` | vazio (ninguém é admin) | E-mails com papel admin, separados por vírgula |

## Autenticação

`POST /api/login` com `{ "eml", "pwd" }` devolve `{ "token" }`. As rotas `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem `Authorization: Bearer <token>` de um admin. Exemplo local:

```bash
ADMIN_EMAILS=leonan@fullcycle.com.br npm start
```

## Estrutura

`src/app.js` (composition root) → `routes/` → `controllers/` → `services/` → `models/` → `database/`; `config/`, `middlewares/` (auth, erros) e `utils/` são transversais.
