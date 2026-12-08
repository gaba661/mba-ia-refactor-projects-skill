================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] Hardcoded Credentials
File: src/utils.js:2-5
Description: o objeto `config` contém literais `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (chave com prefixo de produção `pk_live_`), `dbUser: "admin_master"` e `smtpUser: "no-reply@fullcycle.com.br"`.
Impact: qualquer pessoa com acesso ao repositório obtém a chave do gateway de pagamento de produção e a senha do banco; rotacionar exige novo deploy.
Recommendation: mover para um módulo `config/` que lê `process.env` sem fallback literal para segredos; remover os campos não usados → T-02

### [CRITICAL] Sensitive Data Exposure (card number and gateway key in logs)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão (PAN) e a chave do gateway em stdout a cada checkout.
Impact: vazamento de dados de cartão (violação PCI-DSS) e da chave de produção para qualquer agregador de logs.
Recommendation: remover o log ou logar apenas o cartão mascarado (últimos 4 dígitos) via logger, nunca a chave → T-08

### [CRITICAL] Sensitive Data Exposure (weak password hashing)
File: src/utils.js:17-23
Also at: src/AppManager.js:68, src/AppManager.js:18
Description: `badCrypto` concatena 10000 vezes os 2 primeiros caracteres de `Buffer.from(pwd).toString('base64')` e trunca em 10 — o "hash" depende só dos 2 primeiros bytes da senha, sem salt; o checkout usa a senha padrão `"123456"` quando `pwd` falta e o seed grava `pass` `'123'` em texto puro.
Impact: senhas reversíveis/colidem trivialmente (toda senha começando com "se" gera o mesmo valor); vazamento do banco expõe credenciais.
Recommendation: `crypto.scryptSync` com salt aleatório (`randomBytes`) e comparação com `timingSafeEqual`; exigir senha no cadastro; seed com hash → T-08

### [CRITICAL] God Class / God Method
File: src/AppManager.js:1-141
Description: a classe `AppManager` abre a conexão (`new sqlite3.Database(':memory:')`), cria o schema das 5 tabelas, faz o seed, registra as 3 rotas, processa pagamento, matrícula, auditoria, relatório financeiro e exclusão de usuários — 4 domínios (usuários, cursos, matrículas/pagamentos, relatórios) e todas as camadas numa unidade.
Impact: nenhuma parte pode ser testada ou alterada isoladamente; qualquer mudança arrisca o sistema inteiro.
Recommendation: dividir em config, database/connection + schema, models por entidade, services (checkout, relatório), controllers e routes → T-03

### [CRITICAL] Missing Authentication / Authorization
File: src/AppManager.js:80
Also at: src/AppManager.js:131-137, src/AppManager.js:40-74
Description: não existe login nem nenhum guard; `GET /api/admin/financial-report` devolve nomes de alunos e valores pagos a qualquer anônimo; `DELETE /api/users/:id` apaga qualquer conta sem identificação; no checkout, informar o `eml` de um usuário existente matricula/cobra nessa conta sem verificar `pwd`.
Impact: anônimos leem dados financeiros e pessoais e excluem contas (escalado a CRITICAL); terceiros associam compras a contas alheias.
Recommendation: T-13 com token assinado (HMAC, `crypto` nativo); política proposta: `POST /api/checkout` → público (cliente existente precisa da senha correta), `GET /api/admin/financial-report` → admin, `DELETE /api/users/:id` → admin → T-13

### [HIGH] Business Logic in Route Handlers
File: src/AppManager.js:28-78
Also at: src/AppManager.js:80-129
Description: o handler de `/api/checkout` contém a regra de aprovação de pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`), cria usuário, insere matrícula, pagamento e auditoria com `db.run` inline; o handler do relatório calcula receita (`courseData.revenue += payment.amount`) e monta o agregado.
Impact: regras não podem ser testadas sem HTTP; SQL, regra e resposta HTTP estão acoplados em callbacks aninhados.
Recommendation: `CheckoutService` e `FinancialReportService` com models por entidade; controllers finos → T-04

### [HIGH] Global Mutable State / No Dependency Injection
File: src/utils.js:9-14
Also at: src/utils.js:10, src/utils.js:25, src/AppManager.js:7, src/AppManager.js:59
Description: `let globalCache = {}` é mutado por `logAndCache` a cada checkout e nunca lido nem limitado; `let totalRevenue = 0` é exportado como primitivo; a conexão é instanciada dentro do construtor (`new sqlite3.Database(':memory:')`) sem possibilidade de injeção.
Impact: vazamento de memória ilimitado; estado global compartilhado entre requisições; impossível trocar o banco em testes.
Recommendation: remover o cache/estado global e criar a conexão na composition root, injetando-a em models/services → T-05

### [HIGH] Multi-step Write Without Transaction
File: src/AppManager.js:50-61
Also at: src/AppManager.js:66-71, src/AppManager.js:131-137
Description: `INSERT INTO enrollments` → `INSERT INTO payments` → `INSERT INTO audit_logs` em callbacks encadeados sem `BEGIN/COMMIT/ROLLBACK`; o usuário é criado (linha 69) antes da decisão de pagamento, então um cartão recusado deixa um usuário órfão; `DELETE FROM users` não remove matrículas e pagamentos (a própria resposta admite "ficaram sujos no banco").
Impact: falha no passo 2 deixa matrícula sem pagamento (acesso grátis); dados inconsistentes e órfãos.
Recommendation: validar o pagamento antes de qualquer escrita e executar usuário + matrícula + pagamento + auditoria numa transação; exclusão em cascata dentro de transação → T-09

### [HIGH] Unsafe Runtime Configuration
File: src/utils.js:6
Also at: src/app.js:12
Description: `port: 3000` é literal, sem override por variável de ambiente, e usado diretamente em `app.listen(config.port, ...)`.
Impact: impossível executar em outra porta (testes, contêineres, porta ocupada) sem editar código.
Recommendation: `Number(process.env.PORT) || 3000` no módulo de config → T-02

### [MEDIUM] N+1 Queries
File: src/AppManager.js:89-128
Also at: src/AppManager.js:92, src/AppManager.js:104, src/AppManager.js:106
Description: para cada curso um `SELECT * FROM enrollments WHERE course_id = ?`, e para cada matrícula um `SELECT name, email FROM users` e um `SELECT amount, status FROM payments`; a ordem de `report.push` depende da ordem de término dos callbacks.
Impact: 1 + C + 2E consultas por requisição; ordem do relatório não determinística.
Recommendation: uma consulta com `LEFT JOIN` courses/enrollments/users/payments ordenada, agregada no service → T-07

### [MEDIUM] Missing Input Validation
File: src/AppManager.js:35
Also at: src/AppManager.js:46, src/AppManager.js:132
Description: o checkout só testa truthiness de `usr`, `eml`, `c_id`, `card`; `card` numérico faz `cc.startsWith` lançar `TypeError` dentro do callback do sqlite3; `c_id` e o `:id` do DELETE não têm tipo validado; e-mail não tem formato verificado.
Impact: `{"card": 4111...}` derruba o processo inteiro (exceção não capturada em callback); dados inválidos gravados.
Recommendation: validador único do payload de checkout (strings não vazias, `c_id` inteiro positivo, cartão só dígitos) retornando 400 → T-10

### [MEDIUM] Scattered or Swallowed Error Handling
File: src/AppManager.js:92-93
Also at: src/AppManager.js:38, src/AppManager.js:57, src/AppManager.js:104, src/AppManager.js:106, src/AppManager.js:133-135
Description: `err` ignorado e `enrollments.length` acessado mesmo com erro (crash); erro de banco no SELECT de cursos vira 404 "Curso não encontrado"; erro do INSERT em `audit_logs` e dos SELECTs de users/payments ignorados; o DELETE responde sucesso mesmo com erro ou id inexistente; não há middleware central `(err, req, res, next)`.
Impact: crashes do processo, status HTTP incorretos e falhas silenciosas.
Recommendation: promisificar o acesso ao banco, `asyncHandler` nas rotas e um error handler central registrado após as rotas → T-06

### [MEDIUM] Deprecated Dependency
File: package-lock.json:1074
Also at: package-lock.json:827, package-lock.json:1718, package-lock.json:2113, package-lock.json:1478, package-lock.json:763, package-lock.json:160, package-lock.json:1569, package-lock.json:33
Description: pacotes marcados `"deprecated"` no lockfile (`inflight@1.0.6` — vaza memória, `glob@7.2.3`, `rimraf@3`, `tar@6.2.1`, `npmlog@6`, `gauge@4`, `are-we-there-yet@3`, `prebuild-install@7.1.3`, `@npmcli/move-file@1`), todos transitivos de `sqlite3@5.1.7` (via `node-gyp@8.4.1` / `prebuild-install`).
Impact: dependências sem manutenção e com vulnerabilidades conhecidas (glob/tar) na cadeia de build.
Recommendation: atualizar `sqlite3` para a próxima major quando possível (fora do escopo: upgrade major) → T-11

### [MEDIUM] Responsibility in the Wrong Module
File: src/utils.js:1-25
Description: `utils.js` mistura configuração (`config`), cache global (`globalCache`, `logAndCache`), criptografia de senha (`badCrypto`) e estado de domínio (`totalRevenue`).
Impact: módulo "lixeira" acoplado a tudo; mudar config ou hashing afeta o mesmo arquivo.
Recommendation: separar em `config/index.js`, `utils/password.js` e `utils/logger.js`; remover cache e estado → T-04

### [LOW] Magic Numbers / Magic Strings
File: src/AppManager.js:46
Also at: src/AppManager.js:48, src/AppManager.js:108, src/AppManager.js:21, src/AppManager.js:37, src/AppManager.js:68, src/utils.js:19
Description: status `"PAID"`/`"DENIED"` repetidos como literais, prefixo de cartão `"4"`, `active = 1`, senha padrão `"123456"` e `10000` iterações.
Impact: regras escondidas em literais e duplicadas.
Recommendation: constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) num módulo de constantes → T-12

### [LOW] Poor Naming
File: src/AppManager.js:29-33
Also at: src/AppManager.js:26, src/AppManager.js:4, src/utils.js:17
Description: variáveis `u`, `e`, `p`, `cid`, `cc`; `const self = this` misturado com `this`; classe genérica `AppManager`; função `badCrypto`.
Impact: leitura difícil e intenção obscura.
Recommendation: nomes descritivos internamente (`name`, `email`, `password`, `courseId`, `cardNumber`), mantendo os campos públicos `usr/eml/pwd/c_id/card` → T-12

### [LOW] console.log Used as Logging
File: src/utils.js:13
Also at: src/app.js:13
Description: `console.log(\`[LOG] Salvando no cache: ${key}\`)` para eventos de negócio e mensagem de boot sem logger.
Impact: sem níveis nem destino configurável; ruído em produção.
Recommendation: logger mínimo em `utils/logger.js` → T-12

### [LOW] Dead Code / Unused Imports
File: src/AppManager.js:2
Also at: src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:9, src/AppManager.js:104
Description: `totalRevenue` importado e nunca usado; `dbUser`, `dbPass`, `smtpUser` nunca lidos; `globalCache` só escrito; coluna `email` selecionada no relatório e descartada.
Impact: ruído e falsa impressão de funcionalidade.
Recommendation: remover símbolos e campos não utilizados → T-12

## Deprecated APIs
| API | Where | Modern replacement |
|---|---|---|
| inflight@1.0.6 (via sqlite3 → node-gyp → glob@7) | package-lock.json:1074 | lru-cache / upgrade de sqlite3 (pacote deprecated) |
| glob@7.2.3, rimraf@3, tar@6.2.1 (via sqlite3 → node-gyp) | package-lock.json:827, package-lock.json:1718, package-lock.json:2113 | versões atuais via upgrade major de sqlite3 (deprecated) |
| npmlog@6, gauge@4, are-we-there-yet@3, @npmcli/move-file@1, prebuild-install@7 | package-lock.json:1478, package-lock.json:763, package-lock.json:160, package-lock.json:33, package-lock.json:1569 | sem substituto direto; saem com upgrade de sqlite3 (deprecated) |

Código-fonte verificado sem uso de APIs legadas: `body-parser`, `new Buffer`, `url.parse`, `req.param()`, `res.send(status, body)` — nenhum encontrado (`express.json()` e `Buffer.from` já são os modernos).

================================
Total: 18 findings
================================
