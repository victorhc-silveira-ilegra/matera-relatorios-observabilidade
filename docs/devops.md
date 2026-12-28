# DevOps, QA, Git Hooks e Matriz de Qualidade

Este documento detalha os estagios de validacao automatizada, ferramentas de QA, linters, git-hooks, governanca de releases e esteira de CI/CD do projeto.

---

## Gates locais e GitHub Actions

O Makefile, os hooks e os jobs de Python, GitHub e Scripts usam o mesmo orquestrador. Instale Python e Node.js, além de `actionlint` e `gitleaks` no PATH. Rode `make app-install` para preparar as dependências do projeto.

| Comando | Verificação |
| --- | --- |
| `make app-pre-commit` | Instala os hooks de commit, mensagem e push |
| `make app-pre-commit-run` | Lint e Validate em todos os arquivos |
| `make app-pre-push-run` | Segurança, Testes e Build em todos os arquivos |
| `make app-gate AREA=python STAGE=test` | Testes e cobertura de 100% na área selecionada |
| `make app-ci` | Lint, Validate, Segurança, Testes e Build |

No GitHub Actions, Commitlint valida as mensagens em ordem e bloqueia os jobs seguintes se encontrar uma falha. Os jobs de tecnologia param no primeiro step que falhar. PRs e pushes para `main` executam a suíte completa. A release roda em pushes elegíveis para `main` e nos disparos após merges automáticos do Dependabot, após aprovação de todos os jobs. `[skip-cd]` mantém o CI e pula a publicação. O [template de PR](../.github/pull_request_template.md) orienta o registro dos resultados.

A cobertura Python inclui linhas e desvios. O build gera o wheel em `dist/`. O caminho legado `scripts/quality_gate.py` delega a `scripts/operations/clean_workspace.py`.

O step `Testes | Scripts` bloqueia a esteira se a cobertura global de linhas ou desvios em `scripts/` ou `linters/quality/` ficar abaixo de 100%. O GitHub publica os relatórios JSON e XML após a aprovação.

## Proteção, documentação e artefatos

As regras de `main` exigem diretamente os checks de Commitlint, SAST e qualidade das áreas do repositório. No push para `main`, a proveniência depende desses jobs, e a release depende da proveniência. A release publica uma tag no commit aprovado e registra o histórico nas notas do GitHub Releases.

O workflow [Auto-merge de patches do Dependabot](../.github/workflows/dependabot-auto-merge.yml) integra por squash PRs do próprio repositório quando todas as atualizações são patch. Ele aguarda os checks obrigatórios e solicita o merge do SHA validado, sob o ruleset que exige a branch atualizada com `main`. Se a revisão mudar, o evento de atualização inicia uma nova avaliação.

Após a confirmação do merge, o workflow envia o evento `dependabot-patch-merged` por `repository_dispatch`. Esse evento inicia o CI/CD da `main`, incluindo proveniência e release, mesmo quando o GitHub suprime o evento de push do `GITHUB_TOKEN`. O pipeline confirma que a revisão da `main` usada pela execução contém o commit do merge. Se o disparo falhar, reexecute os jobs com falha para repetir o envio.

Ruff verifica estilo e formato e Vulture verifica código não usado dentro do escopo Python do projeto. Interrogate exige 100% de docstrings nos símbolos públicos da aplicação e das automações. Testes, nomes privados, métodos especiais e funções locais aninhadas ficam fora do escopo de documentação.

Os builds arquivam seus artefatos e inventários de dependências. Em pushes para `main`, o job de proveniência atesta os artefatos e os SBOMs antes da release.

## Comandos Operacionais (Makefile)

O `Makefile` expoe alvos diretos para desenvolvedores, esteiras de automacao e operacao diaria:

```bash
# Ajuda interativa com menu ANSI
make help

# Matriz de Qualidade & CI/CD (Codigo / App)
make app-quality          # Executa todos os 5 estagios da Matriz de Qualidade (ou app-ci)
make app-lint             # Estagio 1: Ruff check, format, Mypy strict e Vulture
make app-security         # Bandit SAST e Pip-Audit
make app-test             # Pytest com 100% de branch coverage (ou app-tests)
make app-validate         # Valida estrutura e limite de linhas
make app-build            # Estagio 5: Empacota a distribuicao wheel

# Ferramentas individuais de QA
make app-format           # Auto-formatacao e fix de imports com Ruff
make app-dead-code        # Deteccao de codigo morto com Vulture
make app-audit            # Auditoria de vulnerabilidades em dependencias

# Gestao de ambiente e git-hooks
make app-setup            # Bootstrap completo: .venv + deps + git-hooks
make app-install          # Instala dependencias no .venv
make app-pre-commit       # Instala hooks locais (ou app-pre-commit-install)
make app-pre-commit-run   # Lint e Validate
make app-pre-push-run     # Segurança, Testes e Build
make app-clean            # Limpa caches, builds e artefatos temporarios

# Cadeia Operacional - Flagship (DTW)
make report-flagship WINDOW=10:30-13:30   # Janela configuravel
make report-flagship-10:30                # Janela Manha (08:30–10:30) (alias: report-flagship-1030)
make report-flagship-13:30                # Janela Meio-dia (10:30–13:30) (alias: report-flagship-1330)
make report-flagship-16:30                # Janela Tarde (13:30–16:30) (alias: report-flagship-1630)
make report-flagship-fast                 # Execucao rapida (bypass scraping RDS via --skip-rds)
make report-flagship-auto                 # Deteccao automatica da janela pelo relogio
make report-flagship-all                  # Executa toda a cadeia diaria sequencialmente

# Cadeia Operacional - Revolut (MIP)
make report-revolut WINDOW=10:30-13:30    # Janela configuravel
make report-revolut-10:30                 # Janela Manha (08:30–10:30) (alias: report-revolut-1030)
make report-revolut-13:30                 # Janela Meio-dia (10:30–13:30) (alias: report-revolut-1330)
make report-revolut-16:30                 # Janela Tarde (13:30–16:30) (alias: report-revolut-1630)
make report-revolut-auto                  # Deteccao automatica da janela pelo relogio
make report-revolut-all                   # Executa toda a cadeia diaria sequencialmente

# Execucao Consolidada (Ambos os Clientes)
make report-all                           # Executa toda a cadeia diaria de Flagship e Revolut
```

## Gates de risco do CI

- Ruff verifica estilo e formato antes da análise de tipos e da higiene do Python. Mypy usa modo estrito, inclusive para as automações. Vulture e Interrogate verificam código morto e docstrings. Radon bloqueia complexidade acima do grau C em símbolos novos e aumentos nas poucas exceções versionadas.
- Gitleaks confere a área preparada para commit e os commits do CI. Bandit roda no gate local e no CI. CodeQL usa a suíte `security-extended`, publica o SARIF no workflow e bloqueia erros ou severidades de segurança a partir de 7.
- Pip-audit bloqueia CVEs instaladas. O inventário versionado rejeita licenças de runtime novas ou desconhecidas.
- O Dependabot agrupa atualizações minor e patch por ecossistema às segundas-feiras, 09h (São Paulo), com limite de cinco PRs por ecossistema e majors reservados para revisão manual. Restrições homologadas de minor permanecem quando aplicáveis.
- Os testes exigem 100% de cobertura nas linhas executáveis alteradas, além dos limiares globais existentes. O gate de mutação exige que os testes eliminem 100% dos mutantes no módulo crítico configurado.
- Mutmut testa o contrato das janelas do relatório. O artefato é o wheel validado por smoke com SBOM.


DAG canônico: [WORKFLOWS.md](../.github/workflows/WORKFLOWS.md).
