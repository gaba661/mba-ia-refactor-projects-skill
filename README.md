# Skill `refactor-arch` — Auditoria e Refatoração Arquitetural Automatizada

Entrega do desafio "Criação de Skills — Refatoração Arquitetural Automatizada" (MBA Engenharia de Software com IA, Full Cycle). Enunciado original: [devfullcycle/mba-ia-refactor-projects-skill](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).

- **Ferramenta:** Claude Code (skill em `.claude/skills/refactor-arch/`, invocada com `/refactor-arch`).
- **O que tem aqui:**
  - a skill completa dentro dos 3 projetos (cópias idênticas);
  - o código dos 3 projetos já refatorado para MVC pela própria skill;
  - os relatórios da Fase 2 em [`reports/`](reports/);
  - este README.

Sumário: [A) Análise Manual](#a-análise-manual) · [B) Construção da Skill](#b-construção-da-skill) · [C) Resultados](#c-resultados) · [D) Como Executar](#d-como-executar)

---

## A) Análise Manual

Feita lendo o código original (commit `6d1ce62`) antes de escrever a skill. As linhas valem para esse commit, porque a refatoração mudou os arquivos. A severidade segue a escala do enunciado.

### Projeto 1 — `code-smells-project` (Python/Flask, API de e-commerce)

4 arquivos, ~780 linhas, 19 rotas, tabelas `produtos`, `usuarios`, `pedidos`, `itens_pedido`.

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection por concatenação de strings | `models.py:28`, `47-50`, `109-111` (login), `126-129`, `148-166`, `289-299` | O login aceita `' OR '1'='1' --` como e-mail e entra sem senha; qualquer campo vira SQL arbitrário |
| 2 | CRITICAL | Endpoints `/admin/query` (executa SQL recebido) e `/admin/reset-db` sem nenhuma proteção | `app.py:47-78` | Qualquer cliente lê, altera ou apaga o banco inteiro |
| 3 | CRITICAL | Nenhuma autenticação: o login só devolve os dados do usuário, sem token. Usuários, todos os pedidos, relatório de vendas, escrita no catálogo e troca de status são abertos a anônimos, e `POST /pedidos` aceita qualquer `usuario_id` | `controllers.py:167-186`; `app.py:11-30` | Qualquer pessoa lê dados pessoais e financeiros e altera pedidos de outros |
| 4 | CRITICAL | `SECRET_KEY` hardcoded e devolvida pelo `/health` junto com `debug` e caminho do banco | `app.py:7`; `controllers.py:285-289` | Credencial no git e exposta por HTTP |
| 5 | CRITICAL | Senhas em texto puro, devolvidas em `GET /usuarios` | `database.py:75-79`; `models.py:79-99` | Vazamento direto de todas as senhas |
| 6 | CRITICAL | God module: `models.py` tem SQL, regra de negócio e serialização de 4 domínios | `models.py:1-314` | Nada é testável isoladamente; qualquer mudança afeta tudo |
| 7 | HIGH | Conexão SQLite global e mutável, com `check_same_thread=False` | `database.py:4-11` | Estado compartilhado entre threads, impossível injetar outra conexão em teste |
| 8 | HIGH | Regra de negócio na camada errada: faixas de desconto no "model", pedido sem transação, notificações no controller | `models.py:133-169`, `256-262`; `controllers.py:208-210` | Viola MVC; uma falha no meio do pedido deixa estoque e itens inconsistentes |
| 9 | MEDIUM | N+1: para cada pedido, uma consulta de itens e outra por produto | `models.py:171-233` | Custo cresce com pedidos × itens |
| 10 | MEDIUM | Tratamento de erro repetido em todo handler devolvendo `str(e)` | `controllers.py:10-12`, `60-62`, `218-220` | Vaza detalhes internos; não há ponto central |
| 11 | MEDIUM | Validação ausente (corpo nulo, quantidade negativa, status de pedido inexistente) | `controllers.py:169-171`, `239-240`; `models.py:144` | Dados inválidos entram; 500 em vez de 400 |
| 12 | LOW | Magic numbers nas faixas de desconto e listas de valores válidos repetidas | `models.py:257-262`; `controllers.py:52`, `242` | Regra escondida em literal |
| 13 | LOW | `print` como log, inclusive com e-mail de usuário | `controllers.py:8`, `179-182`, `208-210` | Sem nível nem destino; PII no stdout |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

3 arquivos em `src/`, ~180 linhas, 3 rotas, tabelas `users`, `courses`, `enrollments`, `payments`, `audit_logs`, todas em SQLite em memória.

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais hardcoded (`dbPass`, chave `pk_live_…` do gateway, usuário SMTP) | `src/utils.js:1-7` | Chave de produção no repositório |
| 2 | CRITICAL | Número completo do cartão e chave do gateway escritos no log | `src/AppManager.js:45` | Violação de PCI; vazamento por log |
| 3 | CRITICAL | God class `AppManager`: conexão, schema, seed, rotas, pagamento e auditoria | `src/AppManager.js:1-141` | Nada pode ser testado nem trocado isoladamente |
| 4 | CRITICAL | "Hash" de senha = base64 truncado em 10 caracteres, sem salt | `src/utils.js:17-23` | Senha recuperável e colisões triviais |
| 5 | CRITICAL | Nenhuma autenticação: não existe login. O relatório financeiro e o `DELETE /api/users/:id` são abertos, e o checkout com o e-mail de uma conta existente matricula essa conta sem conferir a senha | `src/AppManager.js:80`, `131-137`, `40-74` | Anônimos leem faturamento e dados de alunos e apagam contas |
| 6 | HIGH | Checkout em callbacks aninhados, sem transação; usuário é criado antes de o pagamento ser recusado | `src/AppManager.js:28-78` | Estado parcial no banco; fluxo impossível de testar |
| 7 | HIGH | Estado global mutável (`globalCache` sem limite, `totalRevenue` exportado por valor) | `src/utils.js:9-15` | Vazamento de memória e acoplamento |
| 8 | MEDIUM | N+1 com contadores manuais no relatório financeiro | `src/AppManager.js:83-128` | 1 + N + 2×matrículas consultas; ordem da resposta aleatória |
| 9 | MEDIUM | Erros ignorados ou com status errado; `card` numérico derruba o processo | `src/AppManager.js:38`, `46`, `92-93`, `133` | Uma requisição malformada derruba a API inteira |
| 10 | MEDIUM | `DELETE /api/users/:id` deixa matrículas e pagamentos órfãos (a própria resposta admite) | `src/AppManager.js:131-137` | Banco inconsistente |
| 11 | MEDIUM | Dependências transitivas deprecated no lockfile (`inflight`, `glob@7`, `rimraf@3`, `tar@6`, `npmlog`…) | `package-lock.json` (puxadas por `sqlite3@5.1.7`) | Pacotes sem manutenção, um deles com vazamento de memória conhecido |
| 12 | LOW | Nomes crípticos (`u`, `e`, `p`, `cid`, `cc`) e classe genérica `AppManager` | `src/AppManager.js:29-33` | Legibilidade |
| 13 | LOW | Magic strings `"PAID"`/`"DENIED"` e regra `startsWith("4")` | `src/AppManager.js:46-48` | Regra de pagamento escondida em literal |

### Projeto 3 — `task-manager-api` (Python/Flask + SQLAlchemy, Task Manager)

15 arquivos `.py`, ~1.160 linhas, 22 rotas, tabelas `tasks`, `users`, `categories`. Já tem `models/`, `routes/`, `services/` e `utils/`, mas não tem controllers, config, tratamento central de erros nem app factory.

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Segredos hardcoded (`SECRET_KEY`, usuário e senha SMTP) | `app.py:13`; `services/notification_service.py:7-10` | Credenciais no git |
| 2 | CRITICAL | Senha com MD5 sem salt | `models/user.py:27-32` | Quebrável com tabela pronta |
| 3 | CRITICAL | Hash da senha devolvido em `to_dict()` (usuários, login) | `models/user.py:21` | A API entrega o hash a qualquer cliente |
| 4 | CRITICAL | Autenticação de fachada (`fake-jwt-token-<id>`), nenhuma rota protegida, cliente escolhe o próprio `role` | `routes/user_routes.py:52`, `71-78`, `207-211` | Qualquer um vira admin |
| 5 | HIGH | Rotas gordas com validação, ORM e regra; `services/` existe mas ninguém usa | `routes/task_routes.py:85-154`; `routes/report_routes.py:12-101` | A pasta de camadas existe, a separação não |
| 6 | MEDIUM | N+1 na listagem de tasks (duas consultas por task) e `count()` em laço nos relatórios | `routes/task_routes.py:41-57`; `routes/report_routes.py:15-37` | Cresce linearmente com os dados |
| 7 | MEDIUM | Regra de atraso copiada 6 vezes, com `Task.is_overdue()` pronto e sem uso | `routes/task_routes.py:30-39`, `71-80`; `models/task.py:50-60` | Divergência garantida |
| 8 | MEDIUM | APIs deprecated: `datetime.utcnow()` (23 usos; deprecated no Python 3.12) e `Query.get()` (16 usos; legado no SQLAlchemy 2.x) | `models/task.py:15-16`; `routes/task_routes.py:42`, `67`… | Aviso hoje, remoção depois |
| 9 | MEDIUM | `except:` nu engolindo erro | `routes/task_routes.py:62`, `137`; `routes/user_routes.py:130` | Esconde bugs e captura até `KeyboardInterrupt` |
| 10 | MEDIUM | CRUD de categorias dentro de `report_routes.py` | `routes/report_routes.py:157-223` | Responsabilidade no módulo errado |
| 11 | LOW | Magic numbers/strings (status e prioridades), mesmo com constantes prontas em `utils/helpers.py` | `routes/task_routes.py:110-113`; `utils/helpers.py:110-116` | Regra em literal |
| 12 | LOW | Imports e dependências sem uso (`marshmallow`, `requests`, `python-dotenv`) | `requirements.txt:4-6`; `app.py:7` | Ruído e superfície de ataque |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                         # roteiro das 3 fases + regras globais (~125 linhas)
└── references/
    ├── project-analysis.md          # 1. Análise de projeto
    ├── anti-patterns-catalog.md     # 2. Catálogo de anti-patterns (20, com deprecated e autenticação)
    ├── report-template.md           # 3. Template do relatório
    ├── mvc-guidelines.md            # 4. Guidelines de arquitetura MVC
    ├── refactoring-playbook.md      # 5. Playbook de refatoração (13 padrões, antes/depois em Python e JS, incl. autenticação por token)
    ├── validation.md                # como provar que a app sobe e os endpoints respondem
    └── stacks/
        ├── python-flask.md          # perfil de stack (carregado só se a Fase 1 detectar Flask)
        └── node-express.md          # perfil de stack (carregado só se a Fase 1 detectar Express)
```

| Área obrigatória | Arquivo |
|---|---|
| Análise de projeto | `references/project-analysis.md` (+ `stacks/*.md`) |
| Catálogo de anti-patterns | `references/anti-patterns-catalog.md` |
| Template de relatório | `references/report-template.md` |
| Guidelines de arquitetura | `references/mvc-guidelines.md` |
| Playbook de refatoração | `references/refactoring-playbook.md` |

### Decisões de design

- **O SKILL.md é o roteiro, não a enciclopédia.** Ele só diz o que fazer em cada fase, em que ordem, e o que imprimir. O conhecimento fica nas referências, e cada fase manda ler só os arquivos dela (progressive disclosure). Assim o contexto fica enxuto e o SKILL.md bem abaixo do limite de 500 linhas recomendado na documentação.
- **Frontmatter:**
  - `name: refactor-arch` e uma `description` que diz o quê e quando usar.
  - `argument-hint: "[report-output-path]"`: argumento opcional; quando passado, a Fase 2 grava o relatório nesse caminho.
  - `disable-model-invocation: true`: a skill reescreve o projeto inteiro, então só roda quando alguém digita `/refactor-arch`, nunca por iniciativa do modelo.
  - Sem `allowed-tools`: a documentação diz que essa permissão vale só até a próxima mensagem do usuário. Ela não cobriria a Fase 3 e ainda enfraqueceria o checkpoint.
- **Checkpoint humano obrigatório:** as Fases 1 e 2 são somente leitura (regra global 2). A Fase 2 termina com `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]` e a instrução de **encerrar o turno**. A pausa funciona até com permissões liberadas, porque vem da skill e não do modo de permissão.
- **Evidência exata:** toda linha citada tem de ter sido lida com numeração na mesma sessão, e há uma autoconferência da contagem antes de imprimir. O `File:` sempre traz `arquivo:linha` ou um intervalo; ocorrências repetidas vão em `Also at:`.
- **Contrato público preservado:** rotas, métodos, nomes de campo (até os ruins, como `usr`/`eml`/`pwd`), status e formato das respostas de sucesso, comando de boot e porta padrão. As únicas mudanças permitidas são de segurança: tirar senha da resposta, corrigir injection, 500 virar 400 e exigir autenticação (401 sem token, 403 com papel errado, login devolvendo token assinado). Cada uma tem de aparecer em `## Contract Changes`, junto com a política de acesso de cada rota.
- **Segurança nunca é adiada:** injection, segredo no código, exposição de dado sensível, endpoint perigoso e autenticação ausente (AP-01, 02, 03, 05 e 20) são sempre corrigidos na Fase 3, usando as mudanças de contrato permitidas.
- **Honestidade no fim:** em vez de "Zero anti-patterns remaining", a Fase 3 informa resolvidos × adiados, com o motivo de cada adiamento (por exemplo, subir a versão major de uma dependência).
- **Sem dependências novas e sem scripts:** hash de senha e token assinado com o que já vem na stack (`werkzeug.security` e `itsdangerous` no Flask; `crypto.scrypt` e `crypto.createHmac` no Node). A skill é só Markdown, e os comandos de validação são receitas dentro das referências; assim ela não depende de Python ou Node para rodar.

### Catálogo de anti-patterns (20)

| Severidade | Anti-patterns | Por que estão no catálogo |
|---|---|---|
| CRITICAL (5) | AP-01 Injection · AP-02 Segredo hardcoded · AP-03 Exposição de dado sensível · AP-04 God class/module · AP-05 Endpoint perigoso sem proteção | Os três projetos têm pelo menos dois deles (segredo hardcoded e exposição de senha aparecem em todos): são as falhas de segurança e de separação que o enunciado define como CRITICAL |
| HIGH (5) | AP-06 Regra de negócio na camada errada · AP-07 Estado global/sem DI · AP-08 Configuração insegura (debug, bind) · AP-09 Escrita em vários passos sem transação · **AP-20 Autenticação ausente ou de fachada** | Violações de MVC/SOLID que impedem testar e manter, presentes nos 3 em formas diferentes (callback hell no Node, rotas gordas no Flask). O AP-20 sobe para CRITICAL quando anônimos leem dados pessoais ou financeiros de outros, apagam contas ou se dão papel de admin (foi o caso nos 3 projetos) |
| MEDIUM (6) | AP-10 N+1 · AP-11 Duplicação · AP-12 Validação ausente · AP-13 Erro espalhado/engolido · **AP-14 API ou dependência deprecated** · AP-15 Responsabilidade no módulo errado | Padronização e desempenho; o AP-14 traz uma tabela de APIs obsoletas por stack (Python, SQLAlchemy, Flask, Node, Express, lockfile) com o equivalente moderno |
| LOW (4) | AP-16 Magic numbers/strings · AP-17 Nome ruim · AP-18 `print`/`console.log` como log · AP-19 Código morto | Legibilidade |

Cada entrada tem sinais de detecção concretos (padrões de busca e o que confirmar lendo o código), regras para subir ou descer a severidade, falsos positivos comuns e o padrão do playbook que resolve.

### Playbook (13 transformações)

T-01 consulta parametrizada · T-02 config em módulo + variáveis de ambiente · T-03 quebrar god module por domínio · T-04 controller fino, regra em service · T-05 estado global → fábrica + injeção · T-06 error handler central · T-07 N+1 → JOIN/agregação · T-08 hash de senha real + serializador sem campo sensível · T-09 transação (callbacks → async/await) · T-10 validador e serializador únicos · T-11 troca de API deprecated · T-12 constantes, logger, nomes e código morto · T-13 autenticação por token assinado com checagem de papel. Cada um tem o par antes/depois em **Python e em JavaScript**.

O T-13 generaliza o `require_admin_token` da primeira versão:
- **Token:** o login devolve um token assinado e com validade (`itsdangerous` no Flask, HMAC-SHA256 do `crypto` no Node).
- **Guard:** `require_auth(*papéis)` responde 401 sem token, com token inválido ou expirado, e 403 com papel errado. Ele recarrega o usuário a cada requisição, então o token de uma conta apagada deixa de valer.
- **Dono:** `ensure_owner_or_role` cobre os recursos de cada usuário.
- **Papel:** vem da coluna que o domínio já tem (`role`, `tipo`). Se não houver coluna, vem de `ADMIN_EMAILS`.
- **Auto-cadastro:** quem não é admin não escolhe o próprio papel.
- **Política de acesso:** as guidelines (§5.1) dizem como classificar cada rota em pública, autenticada, do dono ou de papel elevado.

### Como a skill ficou agnóstica de tecnologia

- **Núcleo genérico:** o catálogo, o playbook e as guidelines falam de conceitos (concatenação em SQL, laço com consulta dentro, handler com regra). A detecção traz exemplos para várias stacks: Python, Node, Java, PHP, Ruby, Go e .NET.
- **Perfis de stack sob demanda:** `stacks/python-flask.md` e `stacks/node-express.md` só trazem idioms e pegadinhas. Uma stack sem perfil cai no núcleo genérico.
- **Classificação A/B/C na Fase 1:** decide a Fase 3. **A** (monolito) ganha a árvore MVC completa. **B** (camadas parciais, caso do projeto 3) mantém o que já está certo e só cria as camadas que faltam. **C** só corrige os achados.
- **Nada de nomes dos projetos nas referências:** o exemplo do template usa um domínio inventado (biblioteca), para o relatório não sair "gabaritado".
- A mesma pasta foi copiada sem alteração para os 3 projetos (`diff -r` vazio).

### Desafios encontrados e como resolvi

- **Contexto herdado:** este repositório fica dentro de uma pasta de estudos com `CLAUDE.md` e hooks próprios, que o Claude Code carrega dos diretórios pais. Rodei a skill com `--setting-sources project,local` e um `--settings` com `claudeMdExcludes`, e confirmei antes num teste de fumaça que nenhum `CLAUDE.md` externo entrava.
- **Contagem do resumo:** no primeiro ensaio o projeto 1 imprimiu `MEDIUM: 5` e listou 4. Incluí na Fase 2 uma autoconferência que conta os `### [SEVERIDADE]` antes de imprimir. A partir daí, todos os relatórios bateram no conferidor automático (contagem, ordem e se cada `arquivo:linha` existe no código original).
- **Autenticação adiada (corrigido depois da revisão):** na primeira entrega, a skill relatava a falta de autenticação como HIGH e o catálogo mandava adiar a correção, para não mudar o contrato. Por isso `GET /usuarios` (projeto 1), `DELETE /api/users/:id` (projeto 2) e o login com `fake-jwt-token` (projeto 3) continuavam abertos. Para corrigir:
  - **Catálogo:** saiu a regra de adiar. A falta de autenticação virou um anti-pattern próprio (AP-20), que sobe para CRITICAL quando expõe dados de outros usuários, e entrou na lista de achados de segurança que nunca são adiados.
  - **Playbook:** o T-13 virou o padrão de autenticação por token assinado com checagem de papel, generalizando o `require_admin_token` que a skill já gerava para `/admin`.
  - **Guidelines:** ganharam a política de acesso por rota (§5.1) e a autenticação entrou nas mudanças de contrato permitidas. Uma rota protegida, chamada com token do papel certo, tem de responder igual ao original.
  - **Validação:** passou a refazer as chamadas com token e a testar os casos de 401 e 403.
  - **Reexecução:** voltei os 3 projetos ao código original e rodei a skill do zero (Fases 1, 2 e 3) com a versão nova. Os relatórios e o código deste repositório são dessa execução.
- **Idioma inconsistente:** o projeto 2 saiu em inglês e os outros em português. A regra passou a ser o idioma do pedido do usuário, ou o do README do projeto quando o comando vem sem texto.
- **Porta ocupada:** na minha máquina a porta 3000 já estava em uso, e o projeto 2 tinha a porta fixa no código. A skill aprendeu a nunca matar processo alheio e a validar em outra porta via `PORT`. A configuração refatorada lê `PORT` com o mesmo padrão de antes (3000).
- **Datas no projeto 3:** trocar `datetime.utcnow()` por `datetime.now(timezone.utc)` em colunas sem fuso quebra comparações (aware × naive) e muda o texto das datas. O playbook (T-11) manda usar um helper `utc_now()` sem `tzinfo`.

---

## C) Resultados

### Resumo dos relatórios

| Projeto | Stack detectada (Fase 1) | Arquitetura | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|---|---|
| 1 — code-smells-project | Python + Flask 3.1.1 | A — monolito (4 arquivos, 19 rotas) | 6 | 4 | 4 | 4 | **18** | [audit-project-1.md](reports/audit-project-1.md) |
| 2 — ecommerce-api-legacy | JavaScript (Node.js) + Express 4 (lock 4.22.1) | A — god class (3 arquivos, 3 rotas) | 5 | 4 | 5 | 4 | **18** | [audit-project-2.md](reports/audit-project-2.md) |
| 3 — task-manager-api | Python + Flask 3.0.0 (Flask-SQLAlchemy) | B — camadas parciais (22 rotas) | 4 | 4 | 6 | 4 | **18** | [audit-project-3.md](reports/audit-project-3.md) |

Nos 3 relatórios, a falta de autenticação aparece como **CRITICAL** ("Missing Authentication / Authorization"), com a política de acesso proposta para cada rota, e foi resolvida na Fase 3.

- **APIs deprecated:**
  - projeto 1: "None found", com a lista do que foi checado (não há nada obsoleto nesse código);
  - projeto 2: 9 pacotes transitivos marcados `deprecated` no `package-lock.json`;
  - projeto 3: `datetime.utcnow()` e `Query.get()`.
- **Cruzamento com a análise manual:** todos os problemas que levantei à mão aparecem nos relatórios da skill (13/13, 13/13 e 12/12). Em geral vieram agrupados (`File:` + `Also at:`) e às vezes com mais ocorrências do que eu tinha listado.
- **Conferência automática** dos relatórios contra o código original: todo `arquivo:linha` existe e cai dentro do arquivo; o `## Summary` e o `Total` batem com a lista; a ordem é CRITICAL → LOW. Foram 120, 63 e 126 referências conferidas.
- As linhas dos relatórios valem para o código **antes** da refatoração (commit `6d1ce62`).

### Antes × depois

**Projeto 1 — code-smells-project** (A → MVC completo)
```
ANTES                         DEPOIS
app.py        (rotas+admin)   app.py                  # composition root: create_app()
controllers.py (4 domínios)   config.py               # env: PORT, FLASK_DEBUG, SECRET_KEY, DB_PATH, TOKEN_TTL_SECONDS, SEED_*
models.py     (SQL+regras)    database.py             # conexão por requisição (flask.g), transação, conexão só leitura, seed com hash
database.py   (conexão global)models/{produto,usuario,pedido}_model.py
                              services/{pedido,relatorio,notificacao,token}_service.py
                              controllers/{produto,usuario,pedido,relatorio,admin,sistema}_controller.py
                              routes/{produto,usuario,pedido,relatorio,admin,sistema}_routes.py   # guard visível na tabela de rotas
                              middlewares/{error_handler,auth}.py   # auth: require_auth(*tipos), ensure_owner_or_role
                              utils/{validators,errors,constants}.py
```

**Projeto 2 — ecommerce-api-legacy** (A → MVC completo em `src/`)
```
ANTES                         DEPOIS
src/app.js                    src/app.js              # composition root
src/AppManager.js (god class) src/config/index.js     # env: PORT, DB_PATH, SECRET_KEY, TOKEN_TTL_SECONDS, ADMIN_EMAILS
src/utils.js (config+cache+   src/database/{connection,schema}.js   # promises + transação, schema + seed com hash
             crypto)          src/models/{user,course,enrollment,payment,auditLog}Model.js
                              src/services/{checkout,financialReport,auth,token}Service.js, paymentGateway.js
                              src/controllers/{checkout,report,user,auth}Controller.js
                              src/routes/index.js     # tabela de rotas + política de acesso (requireAuth)
                              src/middlewares/{auth,errorHandler}.js
                              src/utils/{asyncHandler,password,validators,errors,constants,logger}.js
```

**Projeto 3 — task-manager-api** (B → mantém as camadas existentes, completa as que faltavam)
```
ANTES                         DEPOIS
app.py (config inline)        app.py                  # create_app() + `app` no módulo (python seed.py continua igual)
database.py                   config.py               # novo
models/ (MD5, utcnow)         database.py             # sem alteração
routes/ (rotas gordas;        models/                 # werkzeug scrypt, to_dict sem password, consultas no model
  categorias em reports)      controllers/{auth,task,user,category,report,main}_controller.py + request_utils.py   # novo
services/ (sem uso)           routes/ (+ auth_routes.py, category_routes.py, main_routes.py)   # só mapeamento + guard
utils/helpers.py (sem uso)    services/{task,user,category,report,token}_service.py   # novos, usados pelos controllers
seed.py                       middlewares/{auth,error_handler}.py                      # novo
                              utils/{constants,dates,errors,validators}.py            # helpers.py removido
                              seed.py                 # uma transação
```

### Validação de comportamento (antes × depois)

Além da validação que a própria skill faz na Fase 3, montei uma bateria externa de requisições. O roteiro:
1. sobe a app original com o banco recriado (e o seed, no projeto 3);
2. dispara os casos em ordem fixa: caminhos felizes, erros de validação, sondas de segurança e sondas de autenticação;
3. grava status e corpo;
4. repete tudo na app refatorada e compara caso a caso, com as datas normalizadas.

A app original não tem autenticação, então a bateria primeiro faz login com as contas do seed e guarda um token de admin e um de usuário comum. A app original ignora o header `Authorization`.
- Os casos do contrato vão com token de admin e têm de sair iguais ao original.
- As **sondas de autenticação** vão sem token, com token falso, com token adulterado ou com papel/dono errado, e têm de dar 401 ou 403 na versão refatorada. No original, as mesmas chamadas respondiam 200.

| Projeto | Casos | Iguais | Diferenças aceitas (segurança/erro) | Sondas de autenticação ok | Regressões | App viva no fim |
|---|---|---|---|---|---|---|
| 1 | 56 | 31 | 7 | 18/18 | **0** | antes sim · depois sim |
| 2 | 24 | 11 | 2 | 11/11 | **0** | antes **não** (caía) · depois sim |
| 3 | 66 | 43 | 7 | 16/16 | **0** | antes sim · depois sim |

Sondas de autenticação que passaram (exemplos dos 3 pontos da revisão):
- **Projeto 1:**
  - `GET /usuarios` dá 401 sem token e 403 com token de cliente;
  - cliente lendo outro usuário ou os pedidos de outro dá 403, e o próprio cadastro dá 200;
  - escrita no catálogo, relatório de vendas, troca de status e `reset-db` exigem admin;
  - o catálogo (`GET /produtos`) continua público;
  - o `/admin/query` exige admin e recusa escrita com 400 (só `SELECT`, em conexão somente leitura).
- **Projeto 2:**
  - `DELETE /api/users/:id` e o relatório financeiro dão 401 sem token, com token falso ou com assinatura forjada, e 403 com usuário comum;
  - o token de uma conta apagada passa a dar 401;
  - checkout com o e-mail de outra conta e senha errada dá 401 (antes matriculava a conta alheia).
- **Projeto 3:**
  - o login devolve um token assinado no lugar do `fake-jwt-token-<id>`, e o token falso antigo dá 401;
  - usuário comum dá 403 na listagem de usuários, no relatório geral, em categorias e ao apagar conta;
  - quem se cadastra pedindo `role: admin` vira `user` e leva 403 nas rotas de admin.

Diferenças aceitas, todas listadas em `## Contract Changes` pela própria skill:
- **Projeto 1:**
  - `senha` saiu de `GET /usuarios` e `GET /usuarios/<id>`;
  - `secret_key`, `debug` e `db_path` saíram do `/health`;
  - o login devolve o mesmo corpo de antes mais o campo `token`;
  - o login com `' OR '1'='1' --` passou de 200 para 401;
  - nome com apóstrofo passou de 500 para 201;
  - a busca por `'` agora acha produtos com aspas no nome.
- **Projeto 2:**
  - `card` numérico derrubava o processo inteiro (`TypeError` dentro de um callback); agora é tratado como texto e a API continua no ar;
  - o relatório financeiro passou a ter ordem fixa (antes dependia de qual callback terminava primeiro);
  - pagamento recusado não deixa mais usuário órfão;
  - `POST /api/login` é a única rota nova, porque o projeto não tinha login.
- **Projeto 3:**
  - `password` (hash MD5) saiu das respostas de usuário e do login;
  - o token do login passou a ser assinado;
  - entradas inválidas que davam 500 com a página de traceback do debugger agora dão 400 com JSON.

Log de boot das apps refatoradas, sem nenhuma variável de ambiente (o projeto 2 foi para a porta 3105 porque a 3000 estava ocupada na minha máquina):
```
# projeto 1 — python app.py
WARNING __main__: SECRET_KEY não definida; usando chave aleatória (tokens expiram ao reiniciar)
WARNING database: SEED_ADMIN_PASSWORD não definida; senha gerada para os usuários de exemplo: <aleatória>
WARNING database: SEED_CLIENT_PASSWORD não definida; senha gerada para os usuários de exemplo: <aleatória>
INFO __main__: Servidor iniciado em http://localhost:5000

# projeto 2 — PORT=3105 npm start
[WARN] SECRET_KEY não definido; usando uma chave aleatória nesta execução (tokens não sobrevivem a reinícios).
[INFO] Frankenstein LMS rodando na porta 3105...

# projeto 3 — python seed.py && python app.py
Seed concluído com sucesso!
  3 usuários / 4 categorias / 10 tasks
WARNING __main__: SECRET_KEY não definida; usando chave aleatória (tokens expiram ao reiniciar)
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1 — Análise** | | | |
| Linguagem detectada corretamente | ✅ Python | ✅ JavaScript (Node.js) | ✅ Python |
| Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express 4.22.1 | ✅ Flask 3.0.0 + Flask-SQLAlchemy |
| Domínio descrito corretamente | ✅ e-commerce | ✅ LMS com checkout | ✅ Task Manager |
| Nº de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 12 com código (+3 `__init__` vazios) |
| **Fase 2 — Auditoria** | | | |
| Relatório segue o template | ✅ | ✅ | ✅ |
| Cada finding com arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Ordenado CRITICAL → LOW | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 18 | ✅ 18 | ✅ 18 |
| APIs deprecated (se aplicável) | ✅ nenhuma no código (checado) | ✅ lockfile | ✅ `utcnow`, `Query.get` |
| Pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3 — Refatoração** | | | |
| Estrutura de diretórios MVC | ✅ | ✅ | ✅ |
| Configuração em módulo próprio (sem hardcoded) | ✅ `config.py` | ✅ `src/config/` | ✅ `config.py` |
| Models abstraem os dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ `routes/` | ✅ `src/routes/` | ✅ `routes/` |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Autenticação por token com checagem de papel | ✅ `middlewares/auth.py` | ✅ `src/middlewares/auth.js` | ✅ `middlewares/auth.py` |
| Entry point claro | ✅ `app.py` | ✅ `src/app.js` | ✅ `app.py` |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem corretamente | ✅ 19/19 rotas (com token do papel certo) | ✅ 3/3 | ✅ 22/22 |

### Adiado de propósito

- **Dependências deprecated do lockfile (projeto 2):** a correção exige subir a versão major do `sqlite3`. A skill não sobe versão major sem pedido.
- **`NotificationService` do projeto 3:** continua sem ser chamado por nenhuma rota, como no original. A skill tirou as credenciais SMTP do código, mas ligar o envio de e-mail seria comportamento novo.
- **Matrículas de usuário apagado (projeto 2):** o `DELETE /api/users/:id` agora exige admin, mas continua sem apagar matrículas e pagamentos, e a resposta em texto continua a mesma (faz parte do contrato). Apagar histórico de pagamento é decisão de negócio.
- **404/405 do próprio Flask (projeto 1):** continuam em HTML, como no original. No projeto 3, a skill passou a responder em JSON com o mesmo status.

Nenhum achado de segurança ficou adiado.

### Como a skill se comportou em cada stack

- **Flask monolítico (projeto 1):**
  - árvore MVC completa;
  - conexão global trocada por conexão por requisição;
  - SQL todo parametrizado;
  - senhas com hash (o seed grava com hash, e um `loja.db` antigo é migrado no boot);
  - pedido dentro de transação;
  - o papel vem da coluna `tipo` (`admin`/`cliente`) e vai no token;
  - o guard aparece na tabela de rotas de cada blueprint.
- **Express (projeto 2):**
  - foi o caso mais diferente: callbacks aninhados viraram `async/await` sobre um wrapper de promises, com `BEGIN/COMMIT/ROLLBACK` no checkout;
  - o relatório N+1 virou uma consulta com JOIN;
  - erros passaram a ir para o middleware central;
  - sem login nem coluna de papel no original: a skill criou `POST /api/login`, com os mesmos nomes de campo (`eml`, `pwd`), e tirou o papel de admin de `ADMIN_EMAILS`, sem mudar o schema;
  - durante a validação, a skill achou e corrigiu um problema que ela mesma tinha criado: o SQLite reaproveitava o id de um usuário apagado, e o token antigo valia para a conta nova. A correção foi `AUTOINCREMENT` no schema e o e-mail da conta dentro do token;
  - a porta 3000 estava ocupada na minha máquina: a skill não matou o processo alheio, validou em outra porta via `PORT` e usou um preload temporário só para medir o original sem mexer nele.
- **Flask parcialmente organizado (projeto 3):**
  - a classificação **B** fez a skill manter `models/`, `routes/`, `services/` e `utils/` e criar só `controllers/`, `config.py` e `middlewares/`;
  - as categorias saíram de `report_routes.py`;
  - o `Task.is_overdue()` que já existia passou a ser usado no lugar das 6 cópias da regra de atraso;
  - `utcnow` virou um helper `utc_now()` sem fuso, para não quebrar comparações;
  - o `fake-jwt-token` virou um token assinado; o papel `manager` não ganhou poderes, porque o código original não dava nenhum a ele;
  - `marshmallow` e `requests`, sem uso, saíram do `requirements.txt`;
  - o `seed.py` continuou funcionando sem mudança de comando.

---

## D) Como Executar

### Pré-requisitos
- [Claude Code](https://code.claude.com/docs) instalado e autenticado.
- Python 3.10+ (projetos 1 e 3) e Node.js 20+ (projeto 2).

### Executar a skill
Abra o Claude Code **dentro** de cada projeto. Na raiz do repositório as três cópias da skill colidem e o comando ganha prefixo.

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

- A skill imprime a Fase 1 e o relatório da Fase 2 e para em `Proceed with refactoring (Phase 3)? [y/n]`. Responda `y` para refatorar.
- Para gravar o relatório num arquivo, passe o caminho como argumento: `claude "/refactor-arch audit-report.md"`.
- Modo não interativo (como foi feito aqui):
  - `claude -p "/refactor-arch audit-report.md"` roda as Fases 1 e 2;
  - leia o relatório;
  - `claude -p "y" --continue` retoma a mesma sessão na Fase 3.
- Para rodar de novo num projeto já refatorado, volte o código original mantendo a skill (Git 2.23+):
  `git restore --source=6d1ce62 --staged --worktree -- <projeto> ':(exclude)<projeto>/.claude'`.
  Esse comando também apaga os arquivos que a refatoração criou. Um `git checkout 6d1ce62 -- <projeto>` não basta: deixaria `models/` ao lado de `models.py`, e o import pegaria o errado.

### Validar a refatoração
Em cada projeto, suba a app como no README original e faça algumas chamadas. As rotas protegidas pedem `Authorization: Bearer <token>`, e o token vem do login.

```bash
# Projeto 1 (porta 5000). As senhas do seed agora vêm do ambiente; sem elas, são geradas e aparecem no log.
cd code-smells-project && pip install -r requirements.txt
SEED_ADMIN_PASSWORD=admin123 SEED_CLIENT_PASSWORD=123456 python app.py
curl -s localhost:5000/produtos | head -c 200                       # público
curl -s -o /dev/null -w '%{http_code}\n' localhost:5000/usuarios   # 401
TOKEN=$(curl -s -X POST localhost:5000/login -H 'Content-Type: application/json' \
     -d '{"email":"admin@loja.com","senha":"admin123"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s localhost:5000/usuarios -H "Authorization: Bearer $TOKEN"  # 200, sem o campo "senha"

# Projeto 2 (porta 3000; use PORT=3001 se ela estiver ocupada). Requisições prontas em api.http
cd ecommerce-api-legacy && npm ci && ADMIN_EMAILS=leonan@fullcycle.com.br npm start
curl -s -o /dev/null -w '%{http_code}\n' localhost:3000/api/admin/financial-report   # 401
TOKEN=$(curl -s -X POST localhost:3000/api/login -H 'Content-Type: application/json' \
     -d '{"eml":"leonan@fullcycle.com.br","pwd":"123"}' | node -pe 'JSON.parse(require("fs").readFileSync(0)).token')
curl -s localhost:3000/api/admin/financial-report -H "Authorization: Bearer $TOKEN"  # 200

# Projeto 3 (porta 5000)
cd task-manager-api && pip install -r requirements.txt && python seed.py && python app.py
curl -s -o /dev/null -w '%{http_code}\n' localhost:5000/tasks      # 401
TOKEN=$(curl -s -X POST localhost:5000/login -H 'Content-Type: application/json' \
     -d '{"email":"joao@email.com","password":"1234"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s localhost:5000/reports/summary -H "Authorization: Bearer $TOKEN"   # 200 (joao é admin no seed)
```

Variáveis de ambiente (todas opcionais; porta e banco mantêm o padrão do original):
- **Todos os projetos:** `PORT`, `SECRET_KEY` (sem ela, a chave é aleatória a cada boot e os tokens deixam de valer ao reiniciar) e `TOKEN_TTL_SECONDS` (padrão 3600).
- **Flask:** `FLASK_DEBUG`.
- **Projeto 1:** `SEED_ADMIN_PASSWORD` e `SEED_CLIENT_PASSWORD`.
- **Projeto 2:** `ADMIN_EMAILS`. Sem ela, ninguém é admin e as rotas de admin respondem 403.

Os READMEs de cada projeto, atualizados pela skill, trazem a lista completa.
