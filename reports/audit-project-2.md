================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1 (^4.18.2)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] God Class
File: src/AppManager.js:1-141
Description: a classe `AppManager` abre a conexão (`new sqlite3.Database(':memory:')`, linha 7), cria as 5 tabelas e faz o seed (`initDb`, linhas 10-23), registra as 3 rotas (`setupRoutes`, linhas 25-138) e ainda contém as regras de pagamento, matrícula, criação de usuário, relatório financeiro e exclusão de usuário — 4 domínios (users, courses/enrollments, payments, relatório) em uma única unidade.
Impact: nenhuma regra pode ser testada sem subir HTTP + banco; qualquer alteração em SQL, roteamento ou regra de negócio toca o mesmo arquivo e o mesmo objeto.
Recommendation: dividir em config, database (connection + schema/seed), models por entidade, services (checkout, relatório), controllers e routes, com `app.js` como composition root → T-03

### [CRITICAL] Hardcoded Credentials
File: src/utils.js:2-5
Description: o objeto `config` contém literais `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave de produção `pk_live_`) e `smtpUser: "no-reply@fullcycle.com.br"`.
Impact: credenciais de produção vazadas para qualquer pessoa com acesso ao repositório; rotação exige alteração de código.
Recommendation: ler segredos de variáveis de ambiente em `src/config/index.js`, sem fallback literal para segredos → T-02

### [CRITICAL] Sensitive Data Exposure (logs)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão (`req.body.card`) e a chave do gateway de pagamento no stdout a cada checkout.
Impact: números de cartão e a chave `pk_live_` ficam em logs (violação PCI-DSS); qualquer acesso aos logs expõe dados de pagamento.
Recommendation: nunca logar cartão nem chave; logar no máximo os 4 últimos dígitos mascarados → T-08

### [CRITICAL] Weak Password Hashing
File: src/utils.js:17-23
Also at: src/AppManager.js:68, src/AppManager.js:18
Description: `badCrypto(pwd)` apenas repete os 2 primeiros caracteres de `Buffer.from(pwd).toString('base64')` e trunca em 10 caracteres — sem sal, reversível e com colisões triviais (toda senha com o mesmo prefixo gera o mesmo "hash"). Em `AppManager.js:68`, usuário sem `pwd` recebe a senha padrão `"123456"`; o seed (linha 18) grava `pass` = `'123'` em texto puro.
Impact: o vazamento da tabela `users` revela as senhas; contas criadas sem senha têm senha conhecida.
Recommendation: usar `crypto.scryptSync` com `randomBytes` (salt) do próprio Node; seed com senha hasheada → T-08

### [HIGH] Business Logic in Route Handlers
File: src/AppManager.js:28-78
Also at: src/AppManager.js:80-129, src/AppManager.js:131-137
Description: o handler de `POST /api/checkout` busca o curso, busca/cria o usuário, decide o pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`), insere matrícula, pagamento e audit log e grava cache — tudo inline com `db.get`/`db.run`. O handler de `GET /api/admin/financial-report` agrega receita por curso com SQL e contadores manuais; `DELETE /api/users/:id` executa SQL direto.
Impact: regras de pagamento e relatório não são testáveis isoladamente; callbacks aninhados em 5 níveis dificultam qualquer manutenção.
Recommendation: mover o fluxo para `CheckoutService` e `ReportService`, SQL para models, deixando controllers finos → T-04

### [HIGH] Multi-step Write Without Transaction
File: src/AppManager.js:50-61
Also at: src/AppManager.js:69, src/AppManager.js:133
Description: `INSERT INTO enrollments` → `INSERT INTO payments` → `INSERT INTO audit_logs` são callbacks encadeados sem `BEGIN/COMMIT/ROLLBACK`. O usuário é criado (linha 69) antes de o pagamento ser avaliado, então um pagamento recusado deixa um usuário órfão. `DELETE FROM users` (linha 133) não remove matrículas/pagamentos, como a própria resposta admite.
Impact: falha no passo 2 deixa matrícula sem pagamento; dados inconsistentes e relatórios financeiros com alunos "Unknown".
Recommendation: validar o pagamento antes de qualquer escrita e executar user + enrollment + payment + audit em uma transação; excluir dependências do usuário na mesma transação → T-09

### [HIGH] Global Mutable State / No Dependency Injection
File: src/utils.js:9-14
Also at: src/utils.js:25, src/AppManager.js:7
Description: `let globalCache = {}` é mutado por `logAndCache` sem limite de tamanho; `let totalRevenue = 0` é exportado como primitivo (nunca atualizável pelos importadores); a conexão é instanciada dentro do construtor (`this.db = new sqlite3.Database(':memory:')`), sem possibilidade de injeção.
Impact: vazamento de memória a cada checkout (uma chave por usuário); impossível substituir o banco em testes.
Recommendation: remover o cache global e o contador; criar a conexão no composition root e injetá-la nos models/services → T-05

### [HIGH] Missing Authentication/Authorization
File: src/AppManager.js:80
Also at: src/AppManager.js:131
Description: `GET /api/admin/financial-report` (receita e nomes de alunos) e `DELETE /api/users/:id` são acessíveis por qualquer cliente; nenhuma rota verifica identidade.
Impact: qualquer pessoa lê dados financeiros e apaga usuários arbitrários.
Recommendation: introduzir autenticação e papel de admin (exige desenho de auth e muda o contrato; normalmente adiado) → T-13

### [HIGH] Unsafe Runtime Configuration
File: src/utils.js:6
Also at: src/app.js:12
Description: `port: 3000` é literal sem override por variável de ambiente; `app.listen(config.port, ...)` não permite configurar a porta em runtime.
Impact: impossível rodar duas instâncias ou ajustar a porta no deploy sem editar código.
Recommendation: `port: Number(process.env.PORT) || 3000` no módulo de config → T-02

### [MEDIUM] N+1 Queries
File: src/AppManager.js:89-127
Description: para cada curso (`courses.forEach`, linha 89) executa `SELECT * FROM enrollments WHERE course_id = ?` (linha 92); para cada matrícula (linha 102) executa `SELECT name, email FROM users WHERE id = ?` (linha 104) e `SELECT amount, status FROM payments WHERE enrollment_id = ?` (linha 106).
Impact: 1 + C + 2E consultas por requisição; a ordem dos cursos no JSON depende da ordem de conclusão dos callbacks.
Recommendation: uma única consulta com `LEFT JOIN` entre courses, enrollments, users e payments, agregada em memória com ordenação determinística → T-07

### [MEDIUM] Scattered / Swallowed Error Handling
File: src/AppManager.js:92-93
Also at: src/AppManager.js:38, src/AppManager.js:57, src/AppManager.js:104, src/AppManager.js:106, src/AppManager.js:133
Description: o `err` dos callbacks é ignorado nas linhas 92 (se falhar, `enrollments.length` lança TypeError dentro do callback e derruba o processo), 57, 104, 106 e 133 (DELETE responde 200 mesmo com erro ou id inexistente). Na linha 38 erro de banco vira 404 "Curso não encontrado". Não existe middleware central `(err, req, res, next)`; mensagens de erro são strings soltas em cada handler.
Impact: erros de banco derrubam o servidor ou retornam status errado; nenhum ponto único para logar/formatar erros.
Recommendation: promisificar o sqlite3, usar `asyncHandler` e um `errorHandler` central registrado após as rotas → T-06

### [MEDIUM] Missing Input Validation
File: src/AppManager.js:35
Also at: src/AppManager.js:46, src/AppManager.js:132
Description: só verifica truthiness de `usr`, `eml`, `c_id`, `card`. Se `card` vier como número, `cc.startsWith("4")` (linha 46) lança TypeError dentro de um callback do sqlite3 e derruba o processo; `eml` não tem formato validado; `req.params.id` (linha 132) não é validado como inteiro.
Impact: um único request malformado (`"card": 4111`) derruba a API inteira; dados inválidos gravados.
Recommendation: validador de checkout (tipos e formato) que responda 400 antes de qualquer acesso ao banco → T-10

### [MEDIUM] Responsibility in the Wrong Module
File: src/utils.js:1-25
Description: `utils.js` mistura configuração (`config`), estado/cache (`globalCache`, `logAndCache`), criptografia de senha (`badCrypto`) e um contador financeiro (`totalRevenue`).
Impact: qualquer módulo que precise da porta importa também cache e cripto; responsabilidades sem dono claro.
Recommendation: separar em `config/index.js`, `utils/password.js` e `utils/logger.js`; remover o resto → T-04

### [MEDIUM] Deprecated Dependency
File: package-lock.json:1569-1573
Also at: package-lock.json:2113-2117, package-lock.json:827-831, package-lock.json:1074-1078, package-lock.json:1718-1722, package-lock.json:1478-1482, package-lock.json:763-767, package-lock.json:160-164, package-lock.json:33-37
Description: `sqlite3@5.1.7` traz pacotes marcados como `"deprecated"` no lockfile: `prebuild-install`, `tar@6`, `glob@7`, `inflight` (vaza memória), `rimraf@3`, `npmlog`, `gauge`, `are-we-there-yet`, `@npmcli/move-file` (via `node-gyp`/`prebuild-install`).
Impact: dependências transitivas sem manutenção, algumas com vulnerabilidades conhecidas (`tar`, `glob`).
Recommendation: atualizar `sqlite3` quando houver versão sem esses transitivos (mudança de versão → provavelmente adiado) → T-11

### [LOW] Poor Naming
File: src/AppManager.js:29-33
Also at: src/AppManager.js:4, src/utils.js:17
Description: variáveis `u`, `e`, `p`, `cid`, `cc`; classe genérica `AppManager`; função `badCrypto`; módulo genérico `utils`. Os campos públicos `usr`, `eml`, `pwd`, `c_id`, `card` fazem parte do contrato e devem ser mantidos.
Impact: código difícil de ler e de buscar.
Recommendation: renomear internamente (`name`, `email`, `password`, `courseId`, `cardNumber`) mantendo os campos do request → T-12

### [LOW] Magic Strings / Numbers
File: src/AppManager.js:46
Also at: src/AppManager.js:48, src/AppManager.js:108, src/AppManager.js:68, src/utils.js:19
Description: status `"PAID"`/`"DENIED"` repetidos inline; regra de aprovação "cartão começa com `"4"`"; senha padrão `"123456"`; laço `10000` em `badCrypto`.
Impact: regra de pagamento escondida em literais; risco de divergência ao reutilizar.
Recommendation: constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) em `utils/constants.js` → T-12

### [LOW] console.log Used as Logging
File: src/utils.js:13
Also at: src/app.js:13
Description: `console.log("[LOG] Salvando no cache: ...")` e a mensagem de boot usam `console.log` sem nível (o log do cartão está no finding de exposição de dados).
Impact: sem níveis nem destino configurável.
Recommendation: pequeno logger em `utils/logger.js` → T-12

### [LOW] Dead Code / Unused Exports
File: src/AppManager.js:2
Also at: src/utils.js:2-3, src/utils.js:5, src/utils.js:25, src/AppManager.js:104
Description: `totalRevenue` é importado e nunca usado; `config.dbUser`, `config.dbPass`, `config.smtpUser` nunca são lidos; `globalCache` é exportado e ninguém importa; a coluna `email` é selecionada no relatório (linha 104) e descartada.
Impact: ruído e falsa impressão de que existem integrações (SMTP, usuário de banco).
Recommendation: remover imports, exports e campos não usados → T-12

## Deprecated APIs
| API | Where | Modern replacement |
|---|---|---|
| `prebuild-install`, `tar@6`, `glob@7`, `inflight`, `rimraf@3`, `npmlog`, `gauge`, `are-we-there-yet`, `@npmcli/move-file` (transitivos de `sqlite3@5.1.7`) | package-lock.json:37, 164, 767, 831, 1078, 1482, 1573, 1722, 2117 | versão de `sqlite3` sem esses transitivos (upgrade da dependência direta) |

Código-fonte: nenhuma API depreciada encontrada (verificado: `body-parser`, `new Buffer`, `url.parse`, `fs.exists`, `crypto.createCipher`, `req.param()`, `res.send(status, body)`, `res.sendfile()`; `Buffer.from` e a API de callbacks do `sqlite3` não são depreciadas).

================================
Total: 18 findings
================================
