# Linters, Git Hooks, QA e Governanca de Releases

Especificacao dos padroes de qualidade de codigo, analise estatica, hooks locais e automacao de releases do projeto **Relatorios de Observabilidade**.

---

## 1. Git hooks e CI

Os hooks interrompem a execução na primeira falha. O `pre-commit` executa Lint e Validate, o `commit-msg` valida a mensagem com Commitlint e o `pre-push` executa Segurança, Testes e Build.

O GitHub Actions começa com Commitlint em PRs e pushes para `main`. Em seguida, os jobs de Python, GitHub e Scripts executam os gates aplicáveis em paralelo. Cada job expõe um step por etapa, com nomes como `Lint | Python`.

## 2. Instalacao e Execucao de Hooks

```bash
# Instalacao dos hooks no repositorio git local
make app-pre-commit

# Execucao manual dos hooks sobre toda a arvore de arquivos
make app-pre-commit-run
make app-pre-push-run
```

---

## 3. Especificacao do Commitlint

A governanca de mensagens exige aderencia estrita a convencao Conventional Commits com **escopo semantico obrigatorio** (`linters/commitlint.config.mjs`):

- **Tipos Permitidos**: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
- **Idioma**: Portugues brasileiro.
- **Estrutura**: `<tipo>(<escopo>): <descricao em letras minusculas>` (o escopo e obrigatorio e deve estar em letras minusculas).
- **Escopos Permitidos**:
  - `app`: Nucleo da aplicacao, entrypoint CLI e configuracoes compartilhadas.
  - `application`: Casos de uso e portas hexagonais.
  - `ci`: Workflows GitHub Actions e composite actions.
  - `deps`: Gestao de dependencias em `requirements*.txt` e `pyproject.toml`.
  - `docs`: Documentacao tecnica em `docs/` e `README.md`.
  - `domain`: Entidades e regras de negocio puras.
  - `flagship`: Coletores, regras e formatacao do cliente Flagship DTW.
  - `harness`: Regras arquiteturais e skills em `.agents/` e `AGENTS.md`.
  - `hooks`: Git hooks e orquestracao do pre-commit.
  - `infra`: Adaptadores de infraestrutura (CloudWatch, Grafana, OpenSearch, Logging).
  - `linters`: Configuracoes de linters, formatadores e commitlint.
  - `makefile`: Alvos operacionais e automacoes no Makefile.
  - `presentation`: Camada CLI e adaptadores de saida.
  - `release`: Automacao de versionamento semantico e geracao de changelog.
  - `reports`: Orquestracao consolidada dos relatorios.
  - `revolut`: Coletores, regras e formatacao do cliente Revolut MIP.
  - `scripts`: Scripts utilitarios e quality gate.
  - `tests`: Suite de testes unitarios e de integracao.
- **Exemplos Validos**:
  - `feat(flagship): adiciona suporte ao coletor de logs`
  - `fix(revolut): corrige consulta progressiva de metricas nos servicos spi`
  - `chore(release): 0.2.0 [skip-cd]`

---

## 4. Analise Estatica e Ferramentas de QA

- **Ruff**: Linter e formatador de altissima performance, configurado com tamanho de linha de 120 caracteres (`pyproject.toml`).
- **Mypy**: Verificacao estatica de tipos com `strict = true` em todas as camadas.
- **Vulture**: Deteccao automatizada de codigo morto ou variaveis nao utilizadas com confianca minima de 80%.
- **Bandit**: Varredura SAST de seguranca em codigo-fonte Python.
- **Pip-Audit**: Auditoria de seguranca contra vulnerabilidades conhecidas (CVEs) no inventario de dependencias.
- **Gitleaks**: Auditoria de credenciais acidentalmente versionadas via `.gitleaks.toml`.

---

## 5. Semantic Release

O arquivo `linters/releaserc.json` rege a automacao de versionamento continuo na branch `main`:
1. Analisa as mensagens de commit desde a ultima release (`@semantic-release/commit-analyzer`).
2. Determina a versao semantica subsequente (Patch, Minor ou Major).
3. Atualiza o arquivo `docs/CHANGELOG.md` com as notas estruturadas da release.
4. Atualiza a variavel `version = "..."` no arquivo `pyproject.toml`.
5. Cria commit e tag Git assinada no repositorio.
