================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1)
Files:   12 analyzed | ~1155 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 7 | LOW: 4

## Findings

### [CRITICAL] Sensitive Data Exposure (hash de senha nas respostas)
File: models/user.py:16-26
Also at: routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:207-211
Description: `User.to_dict()` inclui a chave `'password': self.password`, e esse dicionário é devolvido por GET /users/<id>, POST /users, PUT /users/<id> e POST /login (`'user': user.to_dict()`).
Impact: qualquer cliente obtém o hash de senha de qualquer usuário (basta GET /users/1); com MD5 sem salt, o hash é quebrado em segundos (ex.: `1234`, `abcd`, `pass` do seed).
Recommendation: remover `password` do `to_dict()` (serialização pública sem segredos) em todas as respostas → T-08

### [CRITICAL] Sensitive Data Exposure (hash de senha fraco — MD5)
File: models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara MD5 sem salt; o mínimo de senha é 4 caracteres (routes/user_routes.py:64).
Impact: vazamento do banco (ou da API, ver achado anterior) revela as senhas via rainbow table/brute force instantâneo.
Recommendation: usar `werkzeug.security.generate_password_hash`/`check_password_hash` (já vem com o Flask), com verificação legada de MD5 para contas existentes → T-08

### [CRITICAL] Hardcoded Credentials
File: app.py:13
Also at: services/notification_service.py:7-10
Description: `app.config['SECRET_KEY'] = 'super-secret-key-123'` e, no `NotificationService`, `self.email_user = 'taskmanager@gmail.com'` / `self.email_password = 'senha123'` (SMTP `smtp.gmail.com:587`) estão literais no código.
Impact: qualquer pessoa com acesso ao repositório pode forjar sessões/assinaturas Flask e usar a conta SMTP.
Recommendation: mover para `config.py` lendo variáveis de ambiente, sem fallback literal para segredos → T-02

### [HIGH] Business Logic in Route Handlers
File: routes/report_routes.py:12-101
Also at: routes/report_routes.py:103-155, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/user_routes.py:42-151
Description: os handlers fazem tudo inline: `summary_report` (90 linhas) executa 13 `Task.query...count()`, regra de atraso, produtividade por usuário e monta o relatório; `create_task`/`update_task` validam, consultam `User`/`Category`, convertem datas/tags e chamam `db.session.commit()`. Não existe camada de controllers e `services/` contém apenas um `NotificationService` que ninguém usa.
Impact: regras não testáveis sem HTTP; qualquer mudança de regra mexe em rota + ORM ao mesmo tempo; duplicação inevitável (ver achados MEDIUM).
Recommendation: rotas finas → controllers (HTTP) → services (regras, relatórios) → models (acesso a dados) → T-04

### [HIGH] Missing authentication/authorization
File: routes/user_routes.py:207-211
Also at: routes/user_routes.py:52, routes/user_routes.py:134-151, routes/report_routes.py:211-223, routes/task_routes.py:225-238
Description: o login devolve `'token': 'fake-jwt-token-' + str(user.id)`, que nunca é verificado por nenhuma rota; POST /users aceita `role` do corpo (o cliente se cadastra como `admin`); DELETE /users/<id>, DELETE /tasks/<id> e DELETE /categories/<id> são públicos.
Impact: qualquer cliente anônimo pode criar administradores, apagar usuários (e suas tasks em cascata) e categorias.
Recommendation: introduzir autenticação real (token assinado) e checagem de papel nas rotas de escrita; muda o contrato, então deve ser planejado à parte → T-13

### [HIGH] Unsafe Runtime Configuration
File: app.py:34
Also at: app.py:11-15
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` fixo, sem override por ambiente; `SQLALCHEMY_DATABASE_URI` literal; `CORS(app)` libera todas as origens.
Impact: o debugger Werkzeug (execução remota de código) fica exposto em todas as interfaces de rede sempre que o app sobe.
Recommendation: `config.py` com `FLASK_DEBUG`/`HOST`/`PORT`/`DATABASE_URL` vindos do ambiente (default debug desligado, porta 5000 mantida) → T-02

### [HIGH] Global Mutable State / No Dependency Injection
File: app.py:9-31
Also at: services/notification_service.py:5-10
Description: o `app` é criado e configurado no import do módulo (sem `create_app()`), e `db.create_all()` roda como efeito colateral do import (app.py:30-31) — inclusive quando `seed.py` faz `from app import app, db`; `NotificationService` guarda notificações numa lista em memória (`self.notifications`) e instancia sua própria configuração SMTP.
Impact: impossível criar uma instância com outra configuração (testes, banco em memória); importar o módulo já toca o banco.
Recommendation: app factory `create_app(config)` como composition root, mantendo `app = create_app()` para `seed.py`; dependências recebidas por parâmetro → T-05

### [MEDIUM] N+1 Queries
File: routes/task_routes.py:16-57
Also at: routes/user_routes.py:14-22, routes/report_routes.py:53-68, routes/report_routes.py:159-164, routes/report_routes.py:15-28, routes/report_routes.py:30-43, routes/task_routes.py:275-287
Description: GET /tasks faz `User.query.get(t.user_id)` (linha 42) e `Category.query.get(t.category_id)` (linha 51) para cada task; GET /users acessa `len(u.tasks)` por usuário; o relatório faz `Task.query.filter_by(user_id=u.id).all()` por usuário e `Task.query.filter_by(category_id=c.id).count()` por categoria; contagens por status/prioridade são 4–9 queries separadas e o atraso é contado carregando `Task.query.all()` e filtrando em Python.
Impact: 1 + 2N queries em GET /tasks; o custo cresce linearmente com o volume.
Recommendation: `joinedload`/JOIN para nomes, `GROUP BY` para contagens por status/prioridade/usuário/categoria e filtro de atraso no SQL → T-07

### [MEDIUM] Duplicated Logic (regra de atraso)
File: routes/task_routes.py:30-39
Also at: routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-43, routes/report_routes.py:132-135, models/task.py:50-60
Description: o bloco aninhado `if t.due_date: if t.due_date < datetime.utcnow(): if t.status != 'done' and t.status != 'cancelled'` está copiado em 6 handlers, enquanto `Task.is_overdue()` já implementa a mesma regra e nunca é chamado.
Impact: mudar a regra (ex.: considerar fuso) exige editar 7 lugares; divergência silenciosa entre endpoints.
Recommendation: usar um único `Task.is_overdue()` (e uma query de atraso no model) em todos os pontos → T-10

### [MEDIUM] Duplicated Logic (validação e serialização)
File: routes/task_routes.py:92-144
Also at: routes/task_routes.py:166-213, utils/helpers.py:57-108, models/task.py:38-48, routes/user_routes.py:61-72, routes/user_routes.py:105-122, utils/helpers.py:19-23, routes/task_routes.py:17-28, models/task.py:23-36
Description: as validações de título/status/prioridade/data/tags estão repetidas em `create_task` e `update_task`, além de existirem (sem uso) em `process_task_data` e em `Task.validate_status`/`validate_priority`; a regex de e-mail aparece em `create_user`, `update_user` e `validate_email`; GET /tasks remonta à mão o mesmo dicionário de `Task.to_dict()`.
Impact: regras divergem entre criar e editar; três implementações para manter.
Recommendation: um módulo `utils/validators.py` usado por create e update; serialização só via `to_dict()` → T-10

### [MEDIUM] Missing Input Validation
File: routes/task_routes.py:113
Also at: routes/task_routes.py:96-100, routes/task_routes.py:166-184, routes/task_routes.py:260-264, routes/report_routes.py:196-202, routes/user_routes.py:114-125, routes/report_routes.py:177-180
Description: `priority < 1` com `"priority": "alta"` lança `TypeError`; `len(title)` com título numérico lança `TypeError`; `int(priority)`/`int(user_id)` em /tasks/search sem guarda lança `ValueError`; `update_category` usa `'name' in data` sem checar `data` nulo; `len(data['password'])` com número quebra; `active` aceita qualquer tipo; `color` não é validada (o `is_valid_color` existe e não é usado).
Impact: entradas malformadas retornam 500 em vez de 400, ou gravam dados inválidos.
Recommendation: validar presença e tipo de cada campo no validador único, retornando 400 → T-10

### [MEDIUM] Scattered / Swallowed Error Handling
File: routes/task_routes.py:62-63
Also at: routes/task_routes.py:137, routes/task_routes.py:151-154, routes/task_routes.py:204, routes/task_routes.py:221-223, routes/task_routes.py:236, routes/user_routes.py:87-90, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: 15 blocos `except:`/`except Exception as e` copiados em cada handler; `get_tasks` envolve o handler inteiro num `except:` que devolve `'Erro interno'` sem log; não há `@app.errorhandler` central, então 404/405/500 do Flask saem em HTML enquanto as rotas respondem JSON.
Impact: erros reais ficam invisíveis; formato de erro inconsistente para o cliente.
Recommendation: middleware `register_error_handlers(app)` com respostas JSON e log, e remoção dos try/except repetidos (rollback centralizado) → T-06

### [MEDIUM] Deprecated API
File: routes/task_routes.py:67
Also at: routes/task_routes.py:31, models/task.py:15-16, models/user.py:14, models/category.py:11, routes/report_routes.py:105, routes/user_routes.py:29
Description: `Model.query.get(id)` (16 ocorrências) é API legada no SQLAlchemy 2.x (`LegacyAPIWarning`); `datetime.utcnow()` (23 ocorrências em 22 linhas, inclusive como `default=` das colunas) está depreciado desde o Python 3.12 (runtime local: 3.12.3). Lista completa na tabela abaixo.
Impact: warnings em runtime hoje e quebra em versões futuras.
Recommendation: `db.session.get(Model, id)` e um helper `utc_now()` baseado em `datetime.now(timezone.utc)` (naive, mesma representação no banco) → T-11

### [MEDIUM] Responsibility in the Wrong Module
File: routes/report_routes.py:157-223
Also at: services/notification_service.py:1-48, utils/helpers.py:110-116
Description: o CRUD de categorias (GET/POST/PUT/DELETE /categories) está no blueprint `reports`; `services/` existe mas `NotificationService` não é importado por ninguém; `utils/helpers.py` mistura formatação, validação, log e constantes de domínio (`VALID_STATUSES`, `VALID_ROLES`) que ninguém usa.
Impact: difícil achar onde fica cada recurso; camadas que existem só no nome.
Recommendation: `routes/category_routes.py` + controller próprio (mesmos paths); constantes em `utils/constants.py`; validadores em `utils/validators.py` → T-04

### [LOW] Magic Numbers / Magic Strings
File: routes/task_routes.py:110
Also at: routes/task_routes.py:96-99, routes/task_routes.py:113, routes/task_routes.py:177, routes/task_routes.py:182, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:24-28, routes/report_routes.py:129, models/task.py:39
Description: listas `['pending', 'in_progress', 'done', 'cancelled']` e `['user', 'admin', 'manager']` e limites `3`, `200`, `4`, `1..5` literais nos handlers, embora `VALID_STATUSES`, `VALID_ROLES`, `MIN_TITLE_LENGTH`, `MAX_TITLE_LENGTH`, `MIN_PASSWORD_LENGTH` já existam em utils/helpers.py:110-116 sem uso.
Impact: regra escondida em literais e repetida.
Recommendation: usar as constantes nomeadas num único módulo → T-12

### [LOW] print Used as Logging
File: routes/task_routes.py:149
Also at: routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: `print(f"Task criada: ...")`, `print(f"ERRO: {str(e)}")`, `print(f"Email enviado para {to}")` (e-mail do usuário no stdout).
Impact: sem nível nem destino configurável; PII em logs.
Recommendation: `logging.getLogger(__name__)` → T-12

### [LOW] Dead Code / Unused Imports and Dependencies
File: app.py:7
Also at: routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, utils/helpers.py:2-7, utils/helpers.py:9-55, services/notification_service.py:1-48, requirements.txt:4-6
Description: `import os, sys, json` (app.py), `json, os, sys, time` (task_routes), `hashlib, json` (user_routes), `format_date, calculate_percentage, json` (report_routes), `json` (models/task.py), `os, json, sys, math, hashlib` (helpers) nunca usados; funções de `utils/helpers.py` e o `NotificationService` sem chamadas; dependências `marshmallow`, `requests`, `python-dotenv` declaradas e nunca importadas.
Impact: ruído, falsa impressão de funcionalidades e superfície de dependências maior.
Recommendation: remover imports/código morto; documentar ou remover dependências não usadas (sem alterar versões) → T-12

### [LOW] Poor Naming
File: models/task.py:45
Also at: models/category.py:14, routes/report_routes.py:24-28, routes/report_routes.py:55, routes/report_routes.py:161, seed.py:16-57
Description: nomes de 1–2 letras fora de loops curtos (`p`, `d`, `p1`..`p5`, `u`, `c`, `u1`..`c4`); `type(tags) == list` em vez de `isinstance`.
Impact: leitura mais difícil, intenção obscura.
Recommendation: renomear internamente (campos públicos da API permanecem) → T-12

## Deprecated APIs
| API | Where | Modern replacement |
|---|---|---|
| `Model.query.get(id)` | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `db.session.get(Model, id)` (SQLAlchemy 2.0 legacy) |
| `datetime.utcnow()` | models/task.py:15, 16, 52; models/user.py:14; models/category.py:11; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; services/notification_service.py:35; utils/helpers.py:38; seed.py:66, 67, 69, 70, 74 | `datetime.now(timezone.utc)` (Python 3.12) |

================================
Total: 18 findings
================================
