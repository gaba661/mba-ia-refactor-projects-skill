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
| `FLASK_DEBUG` | `0` | `1` liga o modo debug (só em desenvolvimento) |
| `SECRET_KEY` | aleatória a cada boot | chave de assinatura do Flask |
| `DB_PATH` | `loja.db` | arquivo SQLite |
| `ADMIN_TOKEN` | (vazio) | habilita `/admin/*` via header `X-Admin-Token`; sem ele essas rotas respondem 403 |
| `CORS_ORIGINS` | `*` | origens permitidas |
