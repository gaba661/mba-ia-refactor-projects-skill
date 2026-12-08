================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 6 | HIGH: 4 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] SQL Injection
File: models.py:47-50
Also at: models.py:28, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297
Description: todas as queries de `models.py` são montadas por concatenação: `criar_produto` faz `"INSERT INTO produtos ... VALUES ('" + nome + "', '" + descricao + "', ..."`, `login_usuario` faz `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` e `buscar_produtos` injeta `termo`/`categoria` da query string em `LIKE '%" + termo + "%'`.
Impact: qualquer cliente lê ou apaga todas as tabelas (ex.: `q=%' UNION SELECT id,nome,email,senha,tipo,criado_em,1,1 FROM usuarios --`) e faz login sem senha com `email = "admin@loja.com' --"`.
Recommendation: usar placeholders `?` com tupla de parâmetros em todas as queries (incluindo LIKE e status) → T-01

### [CRITICAL] Dangerous Endpoint Without Protection
File: app.py:59-78
Also at: app.py:47-57
Description: `POST /admin/query` (`executar_query`) executa com `cursor.execute(query)` qualquer SQL recebido em `dados["sql"]` e faz `commit` de escritas; `POST /admin/reset-db` (`reset_database`) executa `DELETE FROM` nas 4 tabelas. Nenhum dos dois verifica identidade.
Impact: um chamador anônimo apaga todo o banco, altera preços/papéis (`UPDATE usuarios SET tipo='admin'`) ou extrai todas as senhas com uma única requisição.
Recommendation: proteger ambos com o papel `admin` (T-13) e restringir `/admin/query` a um único `SELECT` somente leitura → T-13

### [CRITICAL] Missing Authentication / Authorization
File: controllers.py:167-186
Also at: app.py:14-16, app.py:18-19, app.py:23-26, app.py:28
Description: `login` só devolve os dados do usuário (`{"dados": usuario, ...}`) sem emitir nenhum token, e nenhuma rota verifica identidade. `GET /usuarios`, `GET /usuarios/<id>`, `GET /pedidos`, `GET /pedidos/usuario/<id>` e `GET /relatorios/vendas` são anônimos; escritas de catálogo (`POST/PUT/DELETE /produtos`) e `PUT /pedidos/<id>/status` também; `POST /pedidos` aceita `usuario_id` do corpo (cria pedido em nome de qualquer um). Escalado a CRITICAL: anônimos leem dados pessoais e financeiros de outros usuários.
Impact: qualquer pessoa lista e-mails/senhas de todos os clientes, lê pedidos alheios, aprova/cancela pedidos, altera ou apaga produtos e vê o faturamento.
Recommendation: emitir token assinado no login e aplicar guard por rota — público: `/`, `/health`, `GET /produtos*`, `POST /usuarios`, `POST /login`; autenticado: `POST /pedidos` (usuário do token); dono ou admin: `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`; admin: `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `POST/PUT/DELETE /produtos`, `GET /relatorios/vendas`, `/admin/*` → T-13

### [CRITICAL] Sensitive Data Exposure
File: models.py:72-103
Also at: database.py:31, database.py:75-79, models.py:109-111, models.py:126-129, controllers.py:276-290, controllers.py:10-12
Description: `get_todos_usuarios` e `get_usuario_por_id` incluem `"senha": row["senha"]` no dict devolvido por `/usuarios`; senhas são gravadas e comparadas em texto puro (coluna `senha TEXT`, seed `"admin123"`, `"123456"`); `health_check` devolve `"secret_key": "minha-chave-super-secreta-123"`, `"db_path": "loja.db"` e `"debug": True`; os handlers devolvem `str(e)` ao cliente.
Impact: vazamento de todas as credenciais por uma rota pública e da chave de assinatura da aplicação pelo health check; um dump do banco expõe senhas reutilizáveis.
Recommendation: hash com `werkzeug.security`, serializador sem `senha`, health check só com status/contagens e mensagens de erro genéricas → T-08

### [CRITICAL] Hardcoded Credentials
File: app.py:7
Also at: controllers.py:289, database.py:76-78
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` literal no código e repetido em `health_check`; senhas de seed (`"admin123"` do usuário admin) fixas no código.
Impact: quem tem acesso ao repositório (ou ao `/health`) conhece a chave de assinatura e a senha do administrador.
Recommendation: módulo `config.py` lendo `SECRET_KEY` e senha de seed do ambiente, sem literal fixo para produção → T-02

### [CRITICAL] God Module
File: models.py:1-314
Also at: controllers.py:1-292, app.py:1-88
Description: `models.py` concentra acesso a dados de 4 domínios (produtos, usuários, pedidos, relatórios) e regras de negócio (faixas de desconto, verificação de estoque, criação de pedido); `controllers.py` cobre os mesmos 4 domínios mais health check com SQL; `app.py` mistura configuração, rotas, SQL administrativo e boot.
Impact: qualquer alteração em um domínio toca arquivos compartilhados por todos; impossível testar regras isoladamente.
Recommendation: dividir por entidade (models/, controllers/, routes/ por recurso) com app factory como raiz de composição → T-03

### [HIGH] Business Logic in the Wrong Layer
File: models.py:256-262
Also at: models.py:139-146, app.py:47-78, controllers.py:264-274, controllers.py:208-210, controllers.py:247-250
Description: as faixas de desconto (`faturamento > 10000 → 0.1`, `> 5000 → 0.05`, `> 1000 → 0.02`) e a validação de estoque do pedido estão na camada de dados; SQL cru no entry point (`reset_database`, `executar_query`) e no controller `health_check`; "notificações" (e-mail/SMS/push) inline nos handlers `criar_pedido` e `atualizar_status_pedido`.
Impact: regras não testáveis sem banco/HTTP; mudar a política de desconto ou de notificação exige mexer em SQL e rotas.
Recommendation: mover regras para `services/` (pedido, relatório, notificação), deixar models só com SQL e controllers finos → T-04

### [HIGH] Global Mutable State
File: database.py:4-11
Description: `db_connection = None` em nível de módulo, reatribuído via `global db_connection` e aberto com `sqlite3.connect(db_path, check_same_thread=False)` — uma única conexão compartilhada por todas as threads/requisições; `db_path = "loja.db"` fixo.
Impact: condições de corrida entre requisições concorrentes; uma transação interrompida fica pendente e é commitada pela próxima requisição; impossível trocar o banco em testes.
Recommendation: conexão por requisição via `flask.g` com `teardown_appcontext`, caminho vindo de config → T-05

### [HIGH] Unsafe Runtime Configuration
File: app.py:88
Also at: app.py:8, app.py:9
Description: `app.run(host="0.0.0.0", port=5000, debug=True)` fixo, `app.config["DEBUG"] = True` e `CORS(app)` aberto a qualquer origem.
Impact: o debugger Werkzeug fica acessível em todas as interfaces de rede (execução remota de código); porta sem override por ambiente.
Recommendation: ler `FLASK_DEBUG`, `HOST`, `PORT` e origens CORS do ambiente com defaults seguros (debug desligado) → T-02

### [HIGH] Multi-step Write Without Transaction
File: models.py:133-169
Description: `criar_pedido` valida estoque num laço, depois insere em `pedidos`, insere cada `itens_pedido` e faz `UPDATE produtos SET estoque = estoque - ...` sem `BEGIN/ROLLBACK`; itens repetidos com o mesmo `produto_id` passam na checagem individual e deixam o estoque negativo.
Impact: uma falha no meio deixa pedido sem itens ou estoque baixado sem pedido (e o resto pendente é commitado pela próxima requisição na conexão compartilhada); venda acima do estoque.
Recommendation: executar o fluxo inteiro em uma transação (`with conn:`), agregando quantidades por produto antes de validar → T-09

### [MEDIUM] N+1 Queries
File: models.py:177-200
Also at: models.py:209-232, models.py:139-141, models.py:154-156
Description: para cada pedido, `cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = ...")` e, para cada item, `cursor3.execute("SELECT nome FROM produtos WHERE id = ...")`; `criar_pedido` busca o mesmo produto duas vezes por item.
Impact: 1 + P + I queries por listagem de pedidos; cresce linearmente com o histórico.
Recommendation: uma query de itens com `JOIN produtos` filtrada pelos ids dos pedidos e agrupamento em memória → T-07

### [MEDIUM] Missing Input Validation
File: controllers.py:37-46
Also at: controllers.py:81-90, controllers.py:118-121, controllers.py:169-170, controllers.py:195-201, controllers.py:239-240, app.py:61-62
Description: `preco < 0`/`estoque < 0` comparam valores do JSON sem checar tipo (`"preco": "abc"` → `TypeError` → 500); `atualizar_produto` não valida categoria nem tamanho do nome; `float(preco_min)` sem guarda → 500; `login`, `atualizar_status_pedido` e `executar_query` chamam `dados.get` com corpo possivelmente `None`; itens de `criar_pedido` não validam `produto_id`/`quantidade` (quantidade negativa aumenta o estoque).
Impact: 500 em vez de 400 e dados inválidos gravados (estoque inflado, categoria fora da lista).
Recommendation: validadores únicos por recurso usados em criação e atualização, com checagem de tipo e corpo nulo → T-10

### [MEDIUM] Duplicated Logic
File: models.py:171-233
Also at: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, controllers.py:28-46, controllers.py:72-90
Description: `get_pedidos_usuario` e `get_todos_pedidos` são cópias quase idênticas; o mapeamento row→dict de produto aparece 3 vezes e o de usuário 2 vezes; o bloco de validação de produto é copiado entre `criar_produto` e `atualizar_produto` (e já divergiu: só o primeiro valida categoria).
Impact: correções aplicadas em um lugar e esquecidas no outro, como já ocorreu na validação.
Recommendation: um `row_to_dict`/serializador por entidade, uma função de listagem de pedidos com filtro opcional e um validador compartilhado → T-10

### [MEDIUM] Scattered Error Handling
File: controllers.py:10-12
Also at: controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78
Description: o mesmo `try/except Exception as e: return jsonify({"erro": str(e)}), 500` repetido em 16 handlers, sem `@app.errorhandler` central; o texto da exceção (incluindo erros SQL) vai para o cliente.
Impact: erros de validação viram 500, detalhes internos vazam e o formato de erro varia entre handlers.
Recommendation: middleware `register_error_handlers(app)` com exceções de domínio mapeadas para 400/404 e 500 genérico → T-06

### [LOW] print Used as Logging
File: controllers.py:8
Also at: controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56, app.py:83-86
Description: `print()` para eventos de negócio e erros, incluindo e-mails de usuários (`"Login falhou: " + email`).
Impact: sem nível nem destino configurável; PII em stdout.
Recommendation: `logging.getLogger(__name__)` com níveis, sem e-mail em claro → T-12

### [LOW] Magic Numbers / Magic Strings
File: models.py:257-262
Also at: controllers.py:47-50, controllers.py:52, controllers.py:242, models.py:247-253, app.py:36, controllers.py:285
Description: limiares `10000/5000/1000` e taxas `0.1/0.05/0.02` inline; limites de nome `2`/`200`; listas de categorias e status inline; strings de status `'pendente'`, `'aprovado'`, `'cancelado'` repetidas; versão `"1.0.0"` duplicada.
Impact: regras escondidas em literais e duplicadas quando reutilizadas.
Recommendation: constantes nomeadas em `utils/constants.py` → T-12

### [LOW] Poor Naming
File: models.py:187-193
Also at: models.py:219-225, controllers.py:14, controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:160, models.py:24, models.py:54, models.py:65, models.py:89
Description: `cursor2`/`cursor3`, parâmetro e variável `id` sombreando o builtin, `e`/`prod`/`dados` genéricos.
Impact: leitura mais difícil e risco de sombrear `id()`.
Recommendation: renomear internamente (`produto_id`, `itens_cursor`), sem alterar nomes do contrato → T-12

### [LOW] Dead Code / Unused Imports
File: models.py:2
Also at: database.py:2
Description: `import sqlite3` em `models.py` e `import os` em `database.py` nunca são usados.
Impact: ruído e dependências aparentes falsas.
Recommendation: remover imports não usados → T-12

## Deprecated APIs
None found (checked: Flask 3.1.1 — `before_first_request`, `json_encoder`, `from flask import Markup/escape`, `FLASK_ENV`; flask-cors 5.0.1 `CORS(app)`; Python stdlib — `datetime.utcnow`, `imp`, `distutils`, `pkg_resources`; no lockfile present).

================================
Total: 18 findings
================================
