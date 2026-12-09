# TaskFlow API — Etapa 3: DevSecOps e Observabilidade

> Itens marcados com «PREENCHER» dependem de algo que só o grupo sabe (print, nome de painel, incidente). Confira e ajuste antes de entregar.

## Arquitetura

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

## Execução local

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

## Gere tráfego

Para o dashboard ganhar dados, chame a API várias vezes e provoque um erro de propósito:

```bash
for i in $(seq 1 50); do curl -s http://localhost:8000/tasks > /dev/null; done
curl -s http://localhost:8000/tasks/999999
```

No Windows (PowerShell): `1..50 | % { Invoke-WebRequest http://localhost:8000/tasks | Out-Null }`

## Pipeline CI/CD

Definido em `.github/workflows/`, roda a cada `push` ou `pull_request` para a `main`.

```mermaid
flowchart LR
    C[Commit / PR] --> T[Pytest 3.11 e 3.12]
    T --> S[Bandit - SAST]
    S --> V[pip-audit + Trivy]
    V --> B[Build da imagem Docker]
    B --> D[Deploy]
    D --> G[Dados no Grafana]
```

## Segurança

| Verificação | Ferramenta | O que analisa | Falha o pipeline quando... |
|---|---|---|---|
| SAST | Bandit | Código Python: padrões inseguros (senhas fixas, uso perigoso de funções) | «PREENCHER: ex. severidade HIGH» |
| Dependências | pip-audit | Bibliotecas do `requirements.txt` com CVEs conhecidas | «PREENCHER: ex. qualquer vulnerabilidade» |
| Repositório e imagem | Trivy | Arquivos do repo e pacotes da imagem Docker | «PREENCHER: ex. HIGH/CRITICAL» |

- Segredos ficam em GitHub Secrets; `.env.example` documenta as variáveis sem valores reais.
- Achado real do scan e como foi tratado: «PREENCHER, com print do relatório».

## Observabilidade

| Painel no Grafana | Indicador | Como interpretar |
|---|---|---|
| Tráfego | Requisições por segundo | Mostra o volume de uso e picos |
| Latência | p95 do tempo de resposta | Valor subindo indica lentidão |
| Erros | Taxa de respostas 5xx | Aumento persistente indica falha na aplicação |
| Recursos | Memória do processo | Uso crescente indica risco de queda |

- Logs: um JSON por requisição; consulte com `docker compose logs api`.
- Prints do dashboard: «PREENCHER».

## Análise de riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| Dependência com vulnerabilidade conhecida | Alto | pip-audit e Trivy no pipeline |
| Vazamento de segredos | Alto | GitHub Secrets, `.gitignore`, `.env.example` |
| Deploy com código quebrado | Alto | Testes obrigatórios, branch protegida, [ROLLBACK.md](./ROLLBACK.md) |
| Falha sem ninguém perceber | Médio | Dashboard de erros 5xx e latência |

## Post-mortem simplificado

- **Incidente:** «PREENCHER: real ou simulado»
- **Detecção:** «PREENCHER: dashboard, pipeline ou scan»
- **Causa raiz:** «PREENCHER»
- **Correção:** «PREENCHER»
- **Prevenção:** «PREENCHER»
