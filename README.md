# TaskFlow API — Etapa 3: DevSecOps e Observabilidade

## Arquitetura
- API FastAPI na porta 8000 e PostgreSQL 16.
- GitHub Actions executa Pytest em Python 3.11 e 3.12.
- Bandit realiza SAST; pip-audit verifica dependências; Trivy verifica repositório e imagem Docker.
- Prometheus coleta métricas HTTP em `/metrics`; Grafana exibe tráfego, latência p95, erros 5xx e memória do processo.
- Middleware gera logs JSON com timestamp, rota, status, duração e request ID.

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
- Grafana: http://localhost:3000 (admin/admin, apenas demonstração local).

Gere tráfego:
```bash
curl http://localhost:8000/health
curl http://localhost:8000/tasks
curl -X POST http://localhost:8000/tasks -H "Content-Type: application/json" -d '{"title":"Tarefa de demonstração","priority":"high"}'
```
Logs: `docker compose logs -f api`.

## Pipeline DevSecOps
Arquivo `.github/workflows/ci.yml`: Pytest em duas versões de Python, Bandit (SAST), pip-audit, Trivy no filesystem, build Docker e Trivy na imagem. Scans falham em achados HIGH/CRITICAL; investigue e corrija os alertas em vez de ignorá-los.

## Diagrama
```mermaid
flowchart TD
 A[Commit ou Pull Request] --> B[Checkout]
 B --> C[Testes Pytest]
 B --> D[SAST Bandit]
 B --> E[pip-audit]
 B --> F[Trivy filesystem]
 C --> G{Aprovado?}
 D --> G
 E --> G
 F --> G
 G -->|Sim| H[Build Docker]
 G -->|Não| I[Corrigir alertas]
 H --> J[Trivy imagem]
 J --> K[Imagem validada]
 K --> L[Deploy / homologação]
 L --> M[Prometheus]
 M --> N[Grafana]
```

## Riscos
| Risco | Impacto | Mitigação |
|---|---|---|
| Dependência vulnerável | Alto | pip-audit e atualização controlada |
| Código inseguro | Alto | Bandit e revisão |
| Imagem vulnerável | Alto | Trivy e rebuild corrigido |
| API indisponível | Alto | Testes, health check e logs |
| Latência/erros | Médio/alto | Prometheus e Grafana |
| Credenciais expostas | Alto | GitHub Secrets e `.env` fora do Git |
| Deploy defeituoso | Alto | Smoke test e rollback |

## Live demo
1. Altere um comentário ou descrição no código.
2. `git add .`
3. `git commit -m "feat(devsecops): adiciona seguranca e observabilidade"`
4. `git push origin main`
5. GitHub > Actions: mostre testes e scanners.
6. Abra Grafana e gere requisições para popular os gráficos.
7. Mostre logs com `docker compose logs -f api`.

## Encerrar
`docker compose down`
Para apagar volumes e dados: `docker compose down -v`.

## Observações
O CD existente depende de secrets, ambiente e registry GHCR configurados; o Compose local não publica imagem no GHCR. O painel de memória mede o processo da API, não o host inteiro.
