================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 6 | HIGH: 5 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] SQL Injection
File: models.py:28
Also at: models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-299
Description: todas as queries são montadas por concatenação de strings com valores da requisição, ex.: `login_usuario` executa `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` e `buscar_produtos` concatena `termo` e `categoria` (query string) em `LIKE '%" + termo + "%'`.
Impact: qualquer cliente faz login sem senha (`email = "admin@loja.com' --"`), lê ou apaga qualquer tabela via `/produtos/busca?q=...` ou pelos campos de `POST /produtos` e `PUT /pedidos/<id>/status`.
Recommendation: usar placeholders `?` com tupla de parâmetros em todas as queries, inclusive no filtro dinâmico de busca → T-01

### [CRITICAL] Dangerous Endpoint Without Protection
File: app.py:59-78
Also at: app.py:47-57
Description: `POST /admin/query` (`executar_query`) executa qualquer SQL recebido em `dados["sql"]` e `POST /admin/reset-db` (`reset_database`) apaga `itens_pedido`, `pedidos`, `produtos` e `usuarios`, ambos sem nenhuma verificação de identidade.
Impact: qualquer pessoa na rede lê senhas, altera preços ou apaga todo o banco com uma única requisição.
Recommendation: remover `/admin/query` e proteger `/admin/reset-db` (desabilitado por padrão, liberado só por flag de ambiente + token de admin) → T-13

### [CRITICAL] Sensitive Data Exposure — Passwords
File: models.py:79-86
Also at: models.py:95-102, models.py:126-129, models.py:109-111, database.py:75-83
Description: a coluna `senha` é gravada em texto puro (`criar_usuario`, seed em `database.py`), comparada em texto puro no SQL de `login_usuario` e devolvida no JSON de `GET /usuarios` e `GET /usuarios/<id>` (`"senha": row["senha"]`).
Impact: `GET /usuarios` entrega a senha de todos os usuários, incluindo `admin123` do administrador; um vazamento do `loja.db` expõe todas as credenciais.
Recommendation: armazenar hash com `werkzeug.security.generate_password_hash`, verificar com `check_password_hash` e remover `senha` dos serializadores → T-08

### [CRITICAL] Sensitive Data Exposure — Secrets in /health
File: controllers.py:285-289
Description: `health_check` devolve `"secret_key": "minha-chave-super-secreta-123"`, `"db_path": "loja.db"`, `"debug": True` e `"ambiente": "producao"` a qualquer cliente; os erros devolvem `str(e)` em `"detalhes"` (controllers.py:292).
Impact: a SECRET_KEY permite forjar sessões/cookies assinados do Flask; caminho do banco e modo debug facilitam outros ataques.
Recommendation: `/health` deve informar só status, conexão e contagens; nada de configuração nem texto de exceção → T-08

### [CRITICAL] Hardcoded Credentials
File: app.py:7
Also at: controllers.py:289, database.py:76-78
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` está no código-fonte e repetido literalmente em `health_check`; as senhas de seed (`admin123`, `123456`, `senha123`) também estão inline.
Impact: qualquer pessoa com acesso ao repositório tem a chave de assinatura e a senha do admin.
Recommendation: módulo `config.py` lendo `SECRET_KEY` do ambiente (valor aleatório gerado no boot se ausente), sem fallback literal → T-02

### [CRITICAL] God Module
File: models.py:1-314
Also at: controllers.py:1-292
Description: `models.py` concentra acesso a dados de 4 domínios (produtos, usuários, pedidos, relatórios) mais regras de negócio (cálculo de total e checagem de estoque em `criar_pedido`, faixas de desconto em `relatorio_vendas`); `controllers.py` concentra os handlers de todos os domínios, além de SQL direto em `health_check`.
Impact: qualquer mudança em um domínio mexe no mesmo arquivo de todos; impossível testar regras sem banco.
Recommendation: dividir em `models/<entidade>.py`, `services/` e `controllers/<recurso>_controller.py` por domínio → T-03

### [HIGH] Unsafe Runtime Configuration
File: app.py:88
Also at: app.py:8, app.py:9, controllers.py:288
Description: `app.run(host="0.0.0.0", port=5000, debug=True)` e `app.config["DEBUG"] = True` fixos no código, com porta sem override por ambiente; `CORS(app)` liberado para qualquer origem.
Impact: o debugger Werkzeug fica acessível em todas as interfaces e permite execução remota de código.
Recommendation: `DEBUG`, `HOST` e `PORT` vindos do ambiente (debug desligado por padrão, porta padrão 5000) → T-02

### [HIGH] Global Mutable State
File: database.py:4-11
Description: `db_connection` é uma global reatribuída em `get_db()` (`global db_connection`) e a conexão única é aberta com `sqlite3.connect(db_path, check_same_thread=False)` e compartilhada por todas as requisições/threads.
Impact: condições de corrida e commits misturados entre requisições concorrentes; impossível trocar o banco em testes.
Recommendation: conexão por requisição via `flask.g` + `teardown_appcontext`, caminho do banco vindo da config → T-05

### [HIGH] Multi-step Write Without Transaction
File: models.py:133-169
Description: `criar_pedido` faz `INSERT INTO pedidos`, N `INSERT INTO itens_pedido` e N `UPDATE produtos SET estoque` sem `BEGIN/ROLLBACK`; a checagem de estoque (models.py:144) ocorre fora de qualquer transação.
Impact: uma falha no meio (ex.: `KeyError` em um item) deixa pedido sem itens ou estoque baixado parcialmente, que outra requisição pode commitar pela conexão compartilhada; vendas concorrentes podem deixar estoque negativo.
Recommendation: executar o fluxo inteiro em uma transação (`with conn:`) num `PedidoService`, com rollback em erro → T-09

### [HIGH] Business Logic in the Wrong Layer
File: models.py:256-262
Also at: models.py:137-146, controllers.py:208-210, controllers.py:247-250, controllers.py:264-274, app.py:47-78
Description: faixas de desconto (10%/5%/2%) dentro do "model" `relatorio_vendas`; cálculo de total e regra de estoque no acesso a dados; notificações de e-mail/SMS/push inline no controller `criar_pedido`; SQL direto em `health_check` e no entry point (`reset_database`, `executar_query`).
Impact: regras não podem ser testadas sem HTTP e banco; mudar uma regra exige mexer em SQL e roteamento juntos.
Recommendation: mover regras para `services/` (pedido, relatório, notificação) e deixar models só com SQL e controllers só com HTTP → T-04

### [HIGH] Missing Authentication/Authorization
File: app.py:11-30
Also at: controllers.py:167-186
Description: nenhuma rota verifica identidade; `POST /login` só devolve os dados do usuário, sem token ou sessão; `GET /usuarios`, `GET /pedidos` e `GET /relatorios/vendas` (dados financeiros) são públicos.
Impact: qualquer cliente lista todos os usuários e pedidos e altera o status de qualquer pedido.
Recommendation: introduzir autenticação por token e checagem de papel (admin) nas rotas sensíveis — altera o contrato, então tende a ser adiado → T-13

### [MEDIUM] N+1 Queries
File: models.py:177-200
Also at: models.py:209-232
Description: em `get_pedidos_usuario` e `get_todos_pedidos`, para cada pedido roda um `SELECT * FROM itens_pedido` (linhas 188/220) e, para cada item, um `SELECT nome FROM produtos` (linhas 192/224).
Impact: 1 + P + I queries por requisição de `GET /pedidos`; degrada linearmente com o volume.
Recommendation: uma única query com `JOIN itens_pedido` e `LEFT JOIN produtos`, agrupando em Python → T-07

### [MEDIUM] Duplicated Logic
File: models.py:12-21
Also at: models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-50, controllers.py:72-90
Description: o mapeamento linha→dict de produto aparece 3 vezes e o de usuário 2 vezes; `get_pedidos_usuario` e `get_todos_pedidos` são cópias diferindo só no `WHERE`; a validação de produto é repetida em `criar_produto` e `atualizar_produto` (e a do update esqueceu as regras de nome e categoria).
Impact: correções precisam ser feitas em vários lugares e já divergiram (update aceita categoria inválida).
Recommendation: helpers `_row_to_dict`/serializadores por entidade e um único validador de produto usado por create e update → T-10

### [MEDIUM] Missing Input Validation
File: controllers.py:169-171
Also at: controllers.py:239-240, app.py:61-62, controllers.py:43-50, controllers.py:118-121, controllers.py:195-201, models.py:144, controllers.py:245
Description: `request.get_json()` usado sem checar `None` antes de `dados.get` (login, status, admin/query); `preco < 0`/`len(nome)` sem checar tipo; `float(preco_min)` sem guarda; itens do pedido sem validação de `produto_id`/`quantidade` (quantidade negativa aumenta o estoque); `atualizar_status_pedido` devolve 200 para pedido inexistente.
Impact: corpo vazio ou tipo errado vira 500 em vez de 400; dados inválidos são gravados.
Recommendation: validadores centralizados (`utils/validators.py`) que retornam 400 com mensagem clara → T-10

### [MEDIUM] Scattered Error Handling
File: controllers.py:10-12
Also at: controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78
Description: o mesmo `try/except Exception as e: return jsonify({"erro": str(e)}), 500` em todos os handlers; não existe `@app.errorhandler`; 404/405 do Flask saem em HTML enquanto o resto é JSON.
Impact: mensagens internas do banco/Python vazam ao cliente; formato de erro inconsistente.
Recommendation: `middlewares/error_handler.py` com handlers centrais (HTTPException e Exception) e erros de domínio tipados → T-06

### [MEDIUM] Responsibility in the Wrong Module
File: database.py:7-86
Description: `get_db()` abre a conexão, cria as 4 tabelas (`CREATE TABLE IF NOT EXISTS`) e insere o seed de produtos e usuários, tudo na mesma função chamada a cada acesso.
Impact: schema e seed acoplados ao acesso à conexão; impossível inicializar ou testar o banco separadamente.
Recommendation: separar `get_db()/close_db()` de `init_db()` e `seed_db()` chamados uma vez no `create_app()` → T-04

### [LOW] Magic Numbers / Magic Strings
File: models.py:257-262
Also at: controllers.py:47-50, controllers.py:52, controllers.py:242, controllers.py:247-250, app.py:36, controllers.py:285
Description: limites `10000`/`5000`/`1000` e taxas `0.1`/`0.05`/`0.02`; tamanhos `2`/`200`; lista `categorias_validas` e lista de status inline; versão `"1.0.0"` duplicada.
Impact: regras escondidas em literais e repetidas quando reaproveitadas.
Recommendation: constantes nomeadas em `utils/constants.py` → T-12

### [LOW] print Used as Logging
File: controllers.py:8
Also at: controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56, app.py:83-86
Description: `print()` para eventos e erros, incluindo e-mails de usuários (`"Login falhou: " + email`).
Impact: sem nível nem destino; PII em stdout.
Recommendation: `logging.getLogger(__name__)` com níveis, sem PII → T-12

### [LOW] Poor Naming
File: controllers.py:14
Also at: controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:136, controllers.py:160, models.py:24, models.py:187, models.py:191
Description: `id` sobrescreve o builtin em handlers e funções de model; `cursor2`/`cursor3` genéricos.
Impact: leitura confusa e risco de usar o builtin por engano.
Recommendation: renomear internamente (`produto_id`, `usuario_id`, `itens_cursor`) mantendo os nomes públicos das rotas → T-12

### [LOW] Dead Code / Unused Imports
File: models.py:2
Also at: database.py:2
Description: `import sqlite3` em `models.py` e `import os` em `database.py` nunca são usados.
Impact: ruído e falsa impressão de dependência.
Recommendation: remover os imports não usados → T-12

## Deprecated APIs
None found (checked: Flask 3.1.1 — `Flask`, `jsonify`, `request`, `add_url_rule`, `app.route`, `app.run`, no `before_first_request`/`Markup`/`json_encoder`/`FLASK_ENV`; flask-cors 5.0.1 — `CORS(app)`; Python stdlib `sqlite3` API; no `datetime.utcnow`, `imp`, `distutils`, `pkg_resources`; no lockfile present)

================================
Total: 20 findings
================================
