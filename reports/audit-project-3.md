================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   12 analyzed | ~1155 lines of code

## Summary
CRITICAL: 4 | HIGH: 4 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] Missing / Fake Authentication and Authorization
File: routes/user_routes.py:207-211
Also at: routes/user_routes.py:52, routes/user_routes.py:71-72, routes/user_routes.py:119-122, routes/user_routes.py:134-151, routes/user_routes.py:10-40, routes/user_routes.py:92-132, routes/user_routes.py:153-183, routes/task_routes.py:85-238, routes/report_routes.py:12-155, routes/report_routes.py:167-223
Description: o login devolve o token adivinhável 'fake-jwt-token-' + str(user.id), que nenhuma rota verifica; não existe guard/decorator em nenhuma das 22 rotas. POST /users aceita `role` do cliente (data.get('role', 'user') → 'admin' permitido) e PUT /users/<id> permite trocar `role` e `active` sem checagem; DELETE /users/<id> apaga conta e tasks anonimamente; GET /users e /reports/* expõem dados de todos os usuários.
Impact: qualquer cliente anônimo cria um admin para si, apaga contas, lê e altera tasks de outros usuários (sem checagem de ownership) e lê relatórios com e-mails — escalado para CRITICAL.
Recommendation: emitir token assinado e com expiração no /login (itsdangerous, já vem com o Flask), aplicar `require_auth` em todas as rotas fora do conjunto público (/, /health, /login, POST /users) com papel admin para gestão de usuários/categorias/relatórios e ownership nas tasks; ignorar `role` vindo de não-admin → T-13

### [CRITICAL] Sensitive Data Exposure — password hash in responses
File: models/user.py:16-25
Also at: routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: User.to_dict() inclui 'password': self.password, e esse dict é devolvido por GET /users/<id>, POST /users, PUT /users/<id> e POST /login.
Impact: o hash de senha de qualquer usuário vaza pela API (somado ao MD5 sem salt, é quebrável em segundos).
Recommendation: remover `password` do to_dict (serializador público sem segredos) → T-08

### [CRITICAL] Weak Password Hashing (MD5)
File: models/user.py:27-32
Description: set_password/check_password usam hashlib.md5(pwd.encode()).hexdigest(), sem salt e com comparação `==` não constante.
Impact: senhas recuperáveis por rainbow table/brute force em caso de vazamento do banco ou da API.
Recommendation: usar werkzeug.security.generate_password_hash/check_password_hash (já vem com Flask), aceitando hashes MD5 legados com rehash no login → T-08

### [CRITICAL] Hardcoded Credentials
File: app.py:13
Also at: services/notification_service.py:7-10
Description: app.config['SECRET_KEY'] = 'super-secret-key-123' e credenciais SMTP self.email_user = 'taskmanager@gmail.com' / self.email_password = 'senha123' versionadas no código.
Impact: qualquer pessoa com acesso ao repositório pode forjar sessões/tokens assinados e usar a conta de e-mail.
Recommendation: módulo config.py lendo os.environ (sem fallback literal para segredos em produção) → T-02

### [HIGH] Business Logic in Route Handlers
File: routes/report_routes.py:12-101
Also at: routes/report_routes.py:103-155, routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151
Description: os handlers fazem tudo: validação, regras (atraso, taxa de conclusão, contagem por prioridade), consultas Task.query/User.query e db.session.add/commit inline; summary_report tem ~90 linhas de cálculo. A pasta services/ existe mas nenhuma rota a usa.
Impact: regras não testáveis sem HTTP; qualquer mudança mexe em roteamento, ORM e regra ao mesmo tempo.
Recommendation: criar controllers finos e services (task_service, user_service, report_service) com as regras; models ficam com acesso a dados → T-04

### [HIGH] Unsafe Runtime Configuration
File: app.py:34
Also at: app.py:15
Description: app.run(debug=True, host='0.0.0.0', port=5000) fixo no código, e CORS(app) libera todas as origens.
Impact: o debugger do Werkzeug fica exposto na rede (execução remota de código); não há como desligar debug ou trocar a porta sem editar o código.
Recommendation: ler FLASK_DEBUG/HOST/PORT/CORS_ORIGINS do ambiente via config, default debug desligado e porta 5000 → T-02

### [HIGH] Global State / No Application Factory
File: app.py:9-31
Also at: services/notification_service.py:5-10
Description: o app é construído e configurado no import do módulo, e db.create_all() roda como efeito colateral do import (app.py:30-31); não há create_app() para testar com outra config. NotificationService instancia sua própria configuração SMTP no construtor e acumula self.notifications numa lista em memória sem limite.
Impact: impossível subir o app com banco/config de teste; importar app.py (ex.: seed.py) já cria tabelas; estado em memória cresce sem limite e some no restart.
Recommendation: create_app(config) como composition root mantendo `app = create_app()` em nível de módulo; injetar config no serviço → T-05

### [HIGH] Multi-step Write Without Transaction
File: seed.py:11-14
Also at: seed.py:37, seed.py:63, seed.py:92
Description: seed_data apaga Task/User/Category e faz commit (linha 14) e depois insere usuários, categorias e tasks em três commits separados e dependentes (as tasks usam u1.id/c1.id).
Impact: uma falha no meio deixa o banco vazio ou parcialmente populado.
Recommendation: usar db.session.flush() para obter ids e um único commit no fim (rollback em erro) → T-09

### [MEDIUM] N+1 Queries
File: routes/task_routes.py:16-59
Also at: routes/user_routes.py:14-22, routes/report_routes.py:55-68, routes/report_routes.py:161-164, routes/report_routes.py:30-43, routes/report_routes.py:15-28, routes/task_routes.py:281-287
Description: GET /tasks faz User.query.get(t.user_id) (linha 42) e Category.query.get(t.category_id) (linha 51) por task; GET /users usa len(u.tasks) por usuário; summary faz Task.query.filter_by(user_id=u.id).all() por usuário e 12 COUNTs separados; GET /categories conta tasks por categoria em loop; atrasos são calculados carregando Task.query.all() e filtrando em Python.
Impact: 1 + 2N consultas em GET /tasks; tempo de resposta cresce linearmente com o volume.
Recommendation: joinedload/JOIN para usuário e categoria, GROUP BY para contagens, filtro de atraso no SQL → T-07

### [MEDIUM] Missing Input Validation
File: routes/task_routes.py:113
Also at: routes/task_routes.py:96, routes/task_routes.py:167, routes/task_routes.py:182, routes/task_routes.py:261, routes/task_routes.py:264, routes/report_routes.py:196-197, routes/report_routes.py:180, routes/user_routes.py:115, routes/user_routes.py:125
Description: `priority < 1` com priority string ("alta") lança TypeError; len(title) com título numérico idem; int(request.args priority/user_id) sem guarda lança ValueError; update_category usa `'name' in data` com data possivelmente None; color e `active` são gravados sem checagem de tipo/formato (is_valid_color existe mas não é usado); request.get_json() sem silent devolve 415 em vez de 400.
Impact: entradas malformadas retornam 500 em vez de 400, ou dados inválidos são gravados.
Recommendation: validadores únicos (utils/validators.py) usados por create e update, com checagem de tipo → T-10

### [MEDIUM] Duplicated Logic
File: routes/task_routes.py:30-39
Also at: routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-43, routes/report_routes.py:132-135, routes/task_routes.py:17-28, routes/task_routes.py:92-114, routes/task_routes.py:166-184, routes/user_routes.py:61, routes/user_routes.py:106, routes/task_routes.py:275-297, routes/report_routes.py:15-22
Description: a regra "task atrasada" está copiada em 6 lugares enquanto Task.is_overdue (models/task.py:50-60) não é usado; GET /tasks remonta à mão o dict de Task.to_dict (models/task.py:23-36); a validação de create e update de task é duplicada, enquanto utils/helpers.py:57-108 (process_task_data) já faz isso e não é usado; a regex de e-mail aparece duas vezes ignorando validate_email (utils/helpers.py:19-23); contagem por status é repetida em /tasks/stats e /reports/summary.
Impact: correções precisam ser replicadas em vários pontos e divergem facilmente.
Recommendation: centralizar em Task.is_overdue/to_dict, validators e um serviço de estatísticas → T-10

### [MEDIUM] Scattered / Swallowed Error Handling
File: routes/task_routes.py:62-63
Also at: routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, routes/user_routes.py:130, routes/user_routes.py:149, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: `except:` nu em 12 pontos (get_tasks engole qualquer erro e devolve 'Erro interno'); try/except/rollback idêntico em todos os handlers; nenhum @app.errorhandler, então 404/405/500 do Flask saem em HTML enquanto as rotas respondem JSON.
Impact: bugs escondidos (inclusive KeyboardInterrupt/SystemExit capturados), formato de erro inconsistente, diagnóstico impossível.
Recommendation: middlewares/error_handler.py com handlers JSON centrais e exceções de domínio; remover try/except repetidos → T-06

### [MEDIUM] Deprecated API
File: models/task.py:15-16
Also at: models/task.py:52, models/category.py:11, models/user.py:14, routes/task_routes.py:42, routes/task_routes.py:67, routes/user_routes.py:29, routes/report_routes.py:105, routes/report_routes.py:35
Description: datetime.utcnow() (deprecated no Python 3.12, usado em 20 pontos) e Model.query.get(id) (legacy no SQLAlchemy 2.0, 16 pontos) — lista completa na seção Deprecated APIs.
Impact: DeprecationWarning/LegacyAPIWarning hoje e quebra em versões futuras.
Recommendation: helper utc_now() baseado em datetime.now(timezone.utc) para colunas naive e db.session.get(Model, id) → T-11

### [MEDIUM] Responsibility in the Wrong Module
File: routes/report_routes.py:157-223
Also at: services/notification_service.py:4-48, utils/helpers.py:110-116
Description: o CRUD de categorias (/categories GET/POST/PUT/DELETE) está no blueprint `reports`; NotificationService não é importado por ninguém; constantes de domínio (VALID_STATUSES, VALID_ROLES...) moram num helpers genérico e não são usadas.
Impact: estrutura enganosa — quem procura categorias não acha; camada de serviço fantasma.
Recommendation: category_routes/category_controller próprios; constantes em utils/constants.py; remover ou integrar o serviço morto → T-04

### [LOW] Magic Numbers / Magic Strings
File: routes/task_routes.py:110
Also at: routes/task_routes.py:177, routes/user_routes.py:71, routes/user_routes.py:120, models/task.py:39, routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:113, routes/user_routes.py:64, routes/user_routes.py:115, routes/report_routes.py:129
Description: listas ['pending', 'in_progress', 'done', 'cancelled'] e ['user', 'admin', 'manager'] repetidas inline; limites 3, 200, 4, 1..5 e `priority <= 2` como literais — enquanto VALID_STATUSES, MIN_TITLE_LENGTH etc. existem em utils/helpers.py:110-116 sem uso.
Impact: regra espalhada em literais; mudar um status exige caçar todas as cópias.
Recommendation: usar constantes nomeadas num único módulo → T-12

### [LOW] print Used as Logging
File: routes/task_routes.py:149
Also at: routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: print() para eventos de negócio e erros (inclusive e-mail do destinatário em notification_service.py:21).
Impact: sem nível nem destino configurável; ruído e PII no stdout.
Recommendation: logger do módulo (logging.getLogger(__name__)) → T-12

### [LOW] Poor Naming
File: routes/report_routes.py:24-28
Also at: models/category.py:14, models/task.py:45, routes/report_routes.py:161, routes/user_routes.py:14
Description: p1..p5 para contagens por prioridade, `d` em Category.to_dict, parâmetro `p` em validate_priority, variáveis de laço `u`/`t`/`c` em blocos longos.
Impact: leitura mais lenta e propensa a erro.
Recommendation: nomes descritivos internos (campos da API permanecem) → T-12

### [LOW] Dead Code / Unused Imports and Dependencies
File: app.py:7
Also at: routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, utils/helpers.py:2-7, utils/helpers.py:9-108, models/task.py:38-60, models/user.py:34-38, requirements.txt:4-6
Description: imports não usados (os, sys, json, datetime em app.py; json, os, sys, time em task_routes; hashlib, json em user_routes; format_date, calculate_percentage, json em report_routes; json em models/task.py; os, json, sys, math, hashlib em helpers); todas as funções de utils/helpers.py e os métodos validate_status, validate_priority, is_overdue, is_admin nunca são chamados; marshmallow, requests e python-dotenv declarados e nunca importados.
Impact: ruído, falsa impressão de funcionalidade e dependências sem uso para manter.
Recommendation: remover o que continuar sem uso após a refatoração (reaproveitar is_overdue/validações) → T-12

## Deprecated APIs
| API | Where | Modern replacement |
|---|---|---|
| datetime.utcnow() | models/task.py:15, models/task.py:16, models/task.py:52, models/category.py:11, models/user.py:14, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66, seed.py:67, seed.py:69, seed.py:70, seed.py:74 | datetime.now(timezone.utc) (Python 3.12) |
| Model.query.get(id) | routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213 | db.session.get(Model, id) (SQLAlchemy 2.0 legacy) |

================================
Total: 18 findings
================================
