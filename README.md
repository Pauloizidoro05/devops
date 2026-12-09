# TaskFlow API — Etapa 3: DevSecOps e Observabilidade

Projeto da disciplina **Integração DevOps** — Ciência da Computação 2026/2 (Prof. Danilo Silva).

API de gerenciamento de tarefas em **Python + FastAPI**, evoluída em três fases: CI → IaC/CD → DevSecOps e Observabilidade. Esta etapa adiciona verificações automáticas de segurança ao pipeline e uma stack de observabilidade (métricas, logs e dashboard).

> Pontos marcados com **«CONFIRMAR»** dependem de um dado real do projeto (configuração do workflow, print, resultado de scan). Preencha e apague a marca antes de entregar.

## Sumário

1. [Arquitetura](#1-arquitetura)
2. [Execução local](#2-execução-local)
3. [Pipeline CI/CD](#3-pipeline-cicd)
4. [Segurança (DevSecOps)](#4-segurança-devsecops)
5. [Observabilidade](#5-observabilidade)
6. [Roteiro da demonstração](#6-roteiro-da-demonstração-ao-vivo)
7. [Análise de riscos e post-mortem](#7-análise-de-riscos-e-post-mortem)
8. [Informações da fase 1](#8-informações-da-fase-1)

## 1. Arquitetura

- API FastAPI na porta 8000 e PostgreSQL 16.
- GitHub Actions executa Pytest em Python 3.11 e 3.12.
- Bandit realiza SAST; pip-audit verifica dependências; Trivy verifica repositório e imagem Docker.
- Prometheus coleta métricas HTTP em `/metrics`; Grafana exibe tráfego, latência p95, erros 5xx e memória do processo.
- Middleware gera logs JSON com timestamp, rota, status, duração e request ID.

```mermaid
flowchart LR
    U[Cliente] --> A[API FastAPI :8000]
    A --> D[(PostgreSQL 16)]
    A -- /metrics --> P[Prometheus :9090]
    A -- logs JSON --> S[stdout do contêiner]
    P --> G[Grafana :3000]
```

| Componente | Função | Porta |
|---|---|---|
| API FastAPI | Serviço principal (CRUD de tarefas), expõe `/health` e `/metrics` | 8000 |
| PostgreSQL 16 | Persistência das tarefas | 5432 (interna) |
| Prometheus | Coleta e armazena as métricas da API | 9090 |
| Grafana | Dashboard de visualização | 3000 |

## 2. Execução local

Requisitos: Docker Desktop e Docker Compose.

```bash
docker compose up --build -d
docker compose ps
```

- API/Health: http://localhost:8000/health
- Swagger: http://localhost:8000/docs
- Métricas: http://localhost:8000/metrics
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin, apenas demonstração local)

Para encerrar: `docker compose down`.

### Gerar tráfego para o dashboard

```bash
for i in $(seq 1 50); do curl -s http://localhost:8000/tasks > /dev/null; done
curl -s http://localhost:8000/tasks/999999
```

No Windows (PowerShell): `1..50 | % { Invoke-WebRequest http://localhost:8000/tasks | Out-Null }`

## 3. Pipeline CI/CD

Definido em `.github/workflows/`. Roda a cada `push` ou `pull_request` para a `main`.

```mermaid
flowchart LR
    C[Commit / PR] --> T[Pytest 3.11 e 3.12]
    T --> S[Bandit - SAST]
    S --> V[pip-audit + Trivy]
    V --> B[Build da imagem Docker]
    B --> R[Stack sobe com Docker Compose]
    R --> G[Dados no Grafana]
```

Os estágios de segurança rodam **antes** do build: se uma verificação reprovar, a imagem nem é construída. A tabela da seção 4.1 mostra o critério de cada uma.

## 4. Segurança (DevSecOps)

### 4.1 Visão geral

A abordagem é **shift left**: encontrar problemas de segurança o mais cedo possível, no commit ou no pull request, quando corrigir é barato, em vez de descobri-los depois do deploy. Cada camada abaixo cobre um tipo diferente de risco, e nenhuma substitui as outras.

| Camada | Ferramenta | O que analisa | Risco que cobre |
|---|---|---|---|
| Código-fonte (SAST) | Bandit | Código Python da aplicação, sem executá-lo | Erros nossos: senha fixa no código, uso inseguro de funções, SQL montado por concatenação |
| Dependências | pip-audit | Bibliotecas do `requirements.txt` contra bases de CVEs | Falhas em código de terceiros que a aplicação importa |
| Repositório e imagem | Trivy | Arquivos do repo (segredos, configs) e pacotes da imagem Docker | Falhas no sistema operacional da imagem, segredos esquecidos, Dockerfile inseguro |

Quando cada uma roda e o que acontece se reprovar:

| Ferramenta | Quando roda | Falha o pipeline quando... | Onde ver o resultado |
|---|---|---|---|
| Bandit | A cada push e PR, antes do build | **«CONFIRMAR»** (ex.: achados de severidade média ou alta) | Log do job na aba Actions |
| pip-audit | A cada push e PR, antes do build | **«CONFIRMAR»** (ex.: qualquer dependência com CVE conhecida) | Log do job na aba Actions |
| Trivy | Repositório antes do build; imagem depois | **«CONFIRMAR»** (ex.: vulnerabilidade HIGH ou CRITICAL) | Log do job na aba Actions |

> Como confirmar: abra o arquivo do workflow e procure `exit-code`, `severity` e `continue-on-error`. Se `continue-on-error: true` estiver ativo, a ferramenta só **avisa** e nunca interrompe o pipeline, e a tabela deve dizer isso.

### 4.2 O que cada ferramenta faz

**Bandit (SAST).** Percorre a árvore sintática do código Python procurando padrões conhecidamente perigosos. Cada achado traz uma severidade (LOW, MEDIUM, HIGH) e uma confiança. Limitação: pode gerar falsos positivos, por isso achados são analisados antes de serem corrigidos ou justificados.

**pip-audit.** Compara cada pacote e versão do `requirements.txt` com bases públicas de vulnerabilidades (CVEs). Se há correção, informa a versão corrigida; a resolução normalmente é atualizar o pacote.

**Trivy.** Faz duas varreduras: no repositório (dependências, segredos expostos, arquivos de configuração e Dockerfile) e na imagem construída (pacotes do sistema operacional e bibliotecas dentro da imagem). Mostra a versão corrigida quando existe.

### 4.3 Como reproduzir localmente

Qualquer pessoa do grupo consegue rodar as mesmas verificações antes de abrir o PR:

```bash
pip install bandit pip-audit
bandit -r app
pip-audit -r requirements.txt

trivy fs .
docker build -t taskflow-api .
trivy image taskflow-api --severity HIGH,CRITICAL
```

### 4.4 Como tratamos um achado

1. **Ler** o resultado: qual regra ou CVE, qual arquivo ou pacote, qual severidade.
2. **Classificar**: é um problema real ou falso positivo? Em dependências, vale checar se o código vulnerável é realmente usado.
3. **Corrigir** quando possível: atualizar o pacote, trocar a imagem base, reescrever o trecho inseguro.
4. **Justificar** quando não for possível corrigir: registrar o motivo (por exemplo, sem correção publicada) e a mitigação adotada.
5. **Confirmar** que o pipeline voltou a ficar verde.

**Resultado real das verificações: «CONFIRMAR».** Descreva ao menos um achado (ferramenta, regra ou CVE, severidade, como foi tratado) e inclua o print do relatório. Se nenhuma ferramenta reportou algo, registre isso e mostre o relatório limpo.

### 4.5 Segredos e configuração

- Credenciais (senha do banco, tokens) ficam em **GitHub Secrets** e entram no pipeline como variáveis; nunca são escritas no código.
- `.env.example` lista as variáveis necessárias **sem valores reais**; o `.env` verdadeiro está no `.gitignore`.
- `.dockerignore` evita que arquivos sensíveis entrem na imagem.
- As credenciais padrão do Grafana (admin/admin) são **apenas para demonstração local** e não devem ser usadas fora dela.
- A branch `main` é protegida: merge somente via Pull Request com os checks verdes, então nada passa sem as verificações acima.

## 5. Observabilidade

### 5.1 Visão geral

Observabilidade é a capacidade de entender o que acontece dentro do sistema a partir do que ele emite. Aqui combinamos dois sinais que se complementam:

- **Métricas** respondem *"o quê e quanto?"*: números agregados ao longo do tempo (quantas requisições, quão lentas, quantas falharam).
- **Logs** respondem *"por quê?"*: o registro detalhado de cada requisição, usado para investigar o que as métricas apontaram.

Os quatro painéis do dashboard seguem os chamados **sinais de ouro** do monitoramento de serviços: tráfego, latência, erros e saturação (consumo de recursos).

### 5.2 Métricas

- A API expõe métricas no formato Prometheus em `GET /metrics`.
- O Prometheus faz a coleta (*scrape*) periódica desse endpoint; o intervalo e o alvo ficam no arquivo de configuração do Prometheus **«CONFIRMAR: nome do arquivo e intervalo»**.
- Para ver o que a aplicação expõe: `curl -s http://localhost:8000/metrics | head -50`.
- Para conferir se o Prometheus está coletando: http://localhost:9090/targets (o alvo da API deve aparecer como **UP**).

### 5.3 Logs

Cada requisição gera uma linha JSON no stdout do contêiner, com timestamp, rota, status, duração e request ID. Exemplo do formato (os valores são ilustrativos):

```json
{"timestamp": "2026-12-09T12:00:00Z", "route": "/tasks/999999", "status": 404, "duration_ms": 3.2, "request_id": "a1b2c3"}
```

- Consulta: `docker compose logs api` (ou `docker compose logs -f api` para acompanhar ao vivo). Confirme que `api` é o nome do serviço no `docker-compose.yml`.
- O **request ID** permite ligar uma requisição lenta ou com erro no dashboard à linha exata de log que a descreve.
- Logs em JSON podem ser filtrados e processados por ferramentas, ao contrário de texto livre.

### 5.4 Dashboard no Grafana

| Painel | Indicador | O que mostra | Como interpretar |
|---|---|---|---|
| Tráfego | Requisições por segundo | Volume de uso ao longo do tempo | Picos mostram carga; queda brusca pode indicar que algo parou |
| Latência | p95 do tempo de resposta | Tempo dentro do qual 95% das requisições terminam | Subindo indica lentidão (banco, carga ou código ineficiente) |
| Erros | Taxa de respostas 5xx | Proporção de requisições que falharam por erro do servidor | Aumento persistente indica falha na aplicação; investigar nos logs |
| Recursos | Memória do processo | Quanto de memória a API consome | Crescimento contínuo sugere vazamento e risco de queda |

Exemplos de consultas PromQL por trás dos painéis (os nomes das métricas dependem da biblioteca de instrumentação; confira os nomes reais em `/metrics` e ajuste):

```promql
# Tráfego: requisições por segundo
sum(rate(http_requests_total[1m]))

# Erros: proporção de respostas 5xx
sum(rate(http_requests_total{status=~"5.."}[1m])) / sum(rate(http_requests_total[1m]))

# Latência: p95
histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))

# Recursos: memória do processo
process_resident_memory_bytes
```

**Prints do dashboard com dados: «CONFIRMAR».** Guarde as imagens em `docs/` e referencie, por exemplo: `![Dashboard](docs/dashboard.png)`.

### 5.5 Como ler o dashboard em um incidente

1. O painel de **erros** sobe: algo está falhando.
2. O painel de **latência** mostra se a falha veio com lentidão.
3. O painel de **tráfego** mostra se foi causado por um pico de uso.
4. Com o horário em mãos, filtre os logs (`docker compose logs api`) pelo status 5xx e use o request ID para achar a causa.

## 6. Roteiro da demonstração ao vivo

1. **Commit:** alterar uma linha da API (por exemplo, a mensagem de uma rota) e dar push em uma branch.
2. **Testes e SAST:** abrir a aba Actions e mostrar Pytest, Bandit, pip-audit e Trivy executando.
3. **Build:** mostrar a imagem sendo construída após as verificações passarem.
4. **Execução:** subir a stack com `docker compose up --build -d`.
5. **Dashboard:** gerar tráfego (seção 2), abrir o Grafana e mostrar os quatro painéis reagindo, incluindo o erro provocado de propósito.

## 7. Análise de riscos e post-mortem

### 7.1 Riscos identificados

| Risco | Impacto | Probabilidade | Mitigação |
|---|---|---|---|
| Dependência com vulnerabilidade conhecida | Alto | Média | pip-audit e Trivy no pipeline |
| Vazamento de segredos no repositório | Alto | Baixa | GitHub Secrets, `.gitignore`, `.env.example`, Trivy |
| Deploy com código quebrado | Alto | Média | Testes obrigatórios, branch protegida, [ROLLBACK.md](./ROLLBACK.md) |
| Falha sem ninguém perceber | Médio | Média | Dashboard de erros 5xx e latência, logs com request ID |
| Credenciais padrão do Grafana expostas | Médio | Baixa | Uso restrito a ambiente local de demonstração |

### 7.2 Post-mortem simplificado

Preencha com um incidente real ou simulado (por exemplo, um teste quebrado de propósito ou erros 5xx provocados na demo):

- **O que aconteceu: «CONFIRMAR»**
- **Como foi detectado** (pipeline, scan ou dashboard): **«CONFIRMAR»**
- **Causa raiz: «CONFIRMAR»**
- **Como foi corrigido: «CONFIRMAR»**
- **O que muda para não se repetir: «CONFIRMAR»**

## 8. Informações da fase 1

- **Stack:** Python 3.11+, FastAPI, SQLAlchemy, Pytest, GitHub Actions, Docker e PostgreSQL.
- **Testes:** `pytest tests/ -v`
- **Endpoints:**

| Método | Rota | Descrição |
|---|---|---|
| GET | /health | Health check |
| GET | /metrics | Métricas para o Prometheus |
| POST | /tasks | Cria uma tarefa |
| GET | /tasks | Lista tarefas |
| GET | /tasks/{id} | Busca uma tarefa |
| PATCH | /tasks/{id} | Atualiza uma tarefa |
| DELETE | /tasks/{id} | Remove uma tarefa |

- **Branching (Trunk-Based):** `main` protegida; branches `feature/`, `fix/` e `chore/`; PR obrigatório com CI verde.
- **Commits (Conventional Commits):** `feat`, `fix`, `test`, `chore`, `docs`, `refactor`. Exemplo: `docs(readme): documenta segurança e observabilidade`.
- **Papéis:** Desenvolvimento (endpoints e regras), Qualidade (testes e revisão de PRs) e Operações (pipeline, contêineres, segurança e observabilidade).
