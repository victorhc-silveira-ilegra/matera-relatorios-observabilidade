# Diretrizes para agentes — Relatórios de Observabilidade

Projeto: Relatorios de Observabilidade (DDD / Arquitetura Hexagonal) — coleta automatizada e geracao de relatorios de observabilidade para os clientes Flagship (DTW) e Revolut (MIP).

## Governanca do Repositorio

Todas as IAs, agentes autonomos e desenvolvedores devem seguir estritamente as regras de arquitetura, qualidade e convencoes estabelecidas em `.agents/rules/` e documentadas em `docs/`.

### Prioridades Absolutas

1. **Arquitetura Hexagonal Estrita**: O código de aplicação reside em `app/` dividido em `domain`, `application`, `infrastructure` e `presentation`. A regra de dependencia flui apenas para dentro (detalhes dependem de abstracoes; o dominio e isolado e puro).
2. **Gates de 100%**. Mantenha 100% de cobertura de linhas e desvios em `app/` com pytest-cov, 100% nas linhas executáveis alteradas e 100% dos mutantes eliminados com Mutmut em `app/domain/time_window.py`. Use testes unitários e de integração para alterações de comportamento.
3. **Higiene do Python 3.13**. Use Ruff em modo de verificação, `mypy --strict`, Vulture, Radon e Interrogate. O gate exige 100% de docstrings concisas nos símbolos públicos do escopo configurado. Preserve o limite de 300 linhas por arquivo em `app/` e o orçamento de complexidade versionado.
4. **Conventional Commits com Escopo Obrigatorio**: Todo commit deve aderir estritamente ao padrao Conventional Commits em portugues brasileiro com escopo obrigatorio no formato `<tipo>(<escopo>): <descricao>` (ex.: `feat(flagship): ...`, `fix(revolut): ...`, `refactor(domain): ...`, `chore(release): ...`). Mensagens sem escopo sao bloqueadas pelo commitlint.
5. **Configuracao Unificada via Ambiente**: Parametros de execucao sao injetados exclusivamente via variaveis de ambiente carregadas de `.env` pela infraestrutura (`Settings`). Mantenha segredos fora de código, logs e commits.
6. **Sincronizacao de Documentacao**: Qualquer alteracao arquitetural, contratual ou comportamental deve ser imediatamente refletida na documentacao correspondente em `docs/`.
7. **Observabilidade e Logs Semanticos**:
   - `INFO`: Apenas eventos de ciclo chave (`report.generation.started`, `report.generation.completed`).
   - `WARNING`: Falhas parciais que admitem continuidade controlada (timeout tolerado, scrapers opcionais).
   - `ERROR`: Falhas criticas que impedem a execucao da CLI.
   - O dominio e a aplicacao nao realizam chamadas de logging nem acessam bibliotecas de infraestrutura.
   - Separacao estrita entre produto final (relatorio entregue em stdout) e logs operacionais.
8. **Regras de Negocio Deterministicas**:
   - **Flagship (DTW)**: PRD e HML incidentes em janela pontual `[30m]` (Painel 6 de `OCgyltPVk`). Restarts filtrados por pods em execucao (`kube_pod_container_status_running > 0`). SAGA (`0lekC7CVk`): `total < 2000` (`🟢`), `2000–9999` (`🟡`), `>= 10000` (`🔴`); `acima_5m`: `0` (`🟢`), `1–99` (`🟡`), `>= 100` (`🔴`). Polling (`BKo_kE8Sz`): `PROCESSED < 8.5M` (`🟢`), `8.5M–10.5M` (`🟡`), `>= 10.5M` (`🔴`); `PROCESSED = 0` (`total < 80` `🟢`, `>= 80` `🔴`).
   - **Revolut (MIP)**: Acesso obrigatorio via proxy HTTP (`REVOLUT_HTTP_PROXY`). Latencias PIX Pagador (P50: < 0.6s verde, 0.6s–0.9s amarelo, >= 0.9s vermelho; P95: < 1.2s verde, 1.2s–1.5s amarelo, >= 1.5s vermelho) e Recebedor (P50: < 1.0s verde, 1.0s–1.3s amarelo, >= 1.3s vermelho; P95: < 2.0s verde, 2.0s–2.4s amarelo, >= 2.4s vermelho). Gatilho progressivo para 12 servicos SPI: janela `[15m]`, refinando para `[5m]` e `[1m]` em caso de spike para detectar normalizacao recente.
9. **Formato Canonico dos Relatorios**:
   - O texto dos relatorios gerados no stdout deve seguir estritamente o layout padronizado de negocio com emojis e marcadores oficiais estabelecidos pelos clientes.
10. **Alinhamento Continuo com Grafana**:
   - Toda query PromQL/SQL, filtro, janela de avaliacao e limiar de cor (`✅`/`🟢`, `🟡`, `🔴`) deve espelhar fielmente os paineis reais dos dashboards do Grafana de cada cliente. Antes de criar ou alterar regras de coleta ou thresholds, os agentes devem consultar os dashboards via API (`/api/dashboards/uid/<uid>`) para validar `targets`, `thresholds.steps` e `reduceOptions.calcs`.

## Contrato da esteira

Rode `make app-ci` para a validação completa na ordem Lint → Validate →
Segurança → Testes → Build. Para uma etapa, use `make app-gate AREA=<área> STAGE=<etapa>`.
O hook de commit roda Lint e Validate. O `commit-msg` roda Commitlint sobre a
mensagem real, e o `pre-push` roda Segurança, Testes e Build. No CI, Commitlint
precede os jobs por tecnologia. Confira o fluxo em [DevOps](docs/devops.md).
Cada etapa encerra na primeira falha inesperada.

## Comandos Operacionais

```bash
# Execucao da Matriz de Qualidade (5 estagios: Lint, Validate, Segurança, Testes e Build)
make app-ci

# Execucoes individuais dos estagios
make app-lint
make app-security
make app-test
make app-validate
make app-build

# Geracao de relatorios operacionais
make report-flagship WINDOW=10:30-13:30
make report-revolut WINDOW=10:30-13:30

# Geracao rapida (ignorando scraping visual do CloudWatch)
.venv/bin/python -m app.presentation.cli --client flagship --window 10:30-13:30 --skip-rds
```

## Regras e referências do projeto

- Regras arquiteturais e governanca: `.agents/rules/`
- Geração de relatórios e diagnóstico: [README.md](README.md).
- Manual de arquitetura do sistema: `docs/arquitetura.md`
- Estrutura completa de diretorios: `docs/structure.md`
- Padroes de desenvolvimento em Python: `docs/engineering-python.md`
- Padroes de logging e observabilidade: `docs/engineering-logging.md`
- Matriz de CI/CD e automacao: `docs/devops.md`

## Escopo e Limitacoes

- Suporte restrito aos clientes homologados: `flagship` e `revolut`.
- Consultas ao cluster Grafana da Revolut exigem presenca do proxy HTTP `10.150.8.18:3128` (rede corporativa / VPN).
- Consultas ao CloudWatch da Flagship utilizam automacao headless via Playwright sobre dashboard publico AWS.

## Skills globais por atividade

Carregue as skills pelo nome no catálogo do assistente. O diretório canônico é
`~/.gemini/config/skills/<nome>/SKILL.md`, disponível no Codex pelo alias
`~/.codex/skills/`. Onde houver entradas em `~/.agents/skills/`, elas também
são globais. Se uma skill aplicável não estiver disponível, informe a ausência
e siga este contrato e os gates versionados. Use as skills conforme a tarefa
e as permissões da sessão.

| Atividade | Skills globais |
|---|---|
| Arquitetura e descoberta | `ddd-hexagonal-architect`, `domain-driven-design`, `brainstorming`, `grill-me` |
| Planejamento e depuração | `using-superpowers`, `writing-plans`, `executing-plans`, `systematic-debugging`, `using-git-worktrees`; para delegação autorizada, `subagent-driven-development` e `dispatching-parallel-agents` |
| Implementação | `python-pro`, `bash-scripting` |
| Testes, cobertura e mutação | `test-driven-development`, `zero-defect-quality-gate`, `python-testing-patterns`, `pytest-skill`, `playwright-skill` |
| CI/CD e artefatos | `github-actions`, `github-actions-templates`. Para tarefas em GitLab, use `gitlab-ci` e `gitlab-ci-patterns`. |
| Segurança e cadeia de suprimentos | `api-security`, `threat-modeling`, `threat-modeling-expert`, `sbom-supply-chain`, `supply-chain-security`, `supply-chain-risk-auditor`. Use `vulnerability-scanner` e `web-security-testing` em verificações defensivas no escopo autorizado. Consulte `linux-privilege-escalation` para revisão defensiva de permissões. |
| Nuvem e observabilidade | `prometheus-grafana`, `aws-observability`, `aws-networking`, `sql-optimization-patterns`. Para tarefas com Terraform no provedor aplicável, use `terraform-specialist`, `terraform-skill`, `terraform-azure` ou `terraform-gcp`. |
| Revisão e entrega | `code-review`, `requesting-code-review`, `receiving-code-review`, `verification-before-completion`, `finishing-a-development-branch`, `handoff`. Use `caveman` apenas quando for solicitado um estilo de resposta conciso. |
