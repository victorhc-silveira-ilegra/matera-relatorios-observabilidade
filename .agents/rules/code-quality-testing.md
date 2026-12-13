---
trigger: always_on
---

# Regra de Engenharia: Qualidade, Testes e CI/CD

Skills globais aplicáveis conforme a [matriz do projeto](../../AGENTS.md). `zero-defect-quality-gate`, `pytest-skill`, `github-actions`.

Esta regra padroniza as praticas de desenvolvimento orientado a testes (TDD), analises estaticas, convencoes de codigo e matriz de automacao.

---

## 1. Test-Driven Development e Cobertura 100%

1. **Metodologia TDD**:
   - Para alteracoes em regras de status (`status.py`), formatadores (`formatter.py`) ou calculos de tempo (`time_window.py`), escreva primeiro os casos de teste que reproduzem o cenario desejado.
   - Aplique as mudancas no dominio ate a suite passar com 100% de cobertura.
2. **Cobertura Estrita de 100% com Branch Coverage**:
   - Todas as camadas em `app/` exigem **100% de cobertura de linhas e ramos** (`--cov-branch --cov-fail-under=100`).
   - Nenhum desvio condicional (`if/else`, `try/except`) pode ser adicionado sem teste unitario correspondente.
3. **Isolamento de Testes**:
   - A suite de testes unitarios nunca deve depender de configuracoes reais ou conectividade com a rede de producao/VPN.
   - Adaptadores externos em testes devem utilizar mocks deterministas baseados em `unittest.mock` ou `httpx.MockTransport`.

---

## 2. Esteira de validação

- Execute `make app-ci` para rodar Lint → Validate → Segurança → Testes → Build. Use `make app-gate AREA=<área> STAGE=<etapa>` para um gate das áreas `python`, `github` e `scripts`.
- O `pre-commit` roda Lint e Validate. O `commit-msg` valida a mensagem real, e o `pre-push` executa Segurança, Testes e Build. No GitHub, Commitlint precede os jobs de tecnologia.
- Exija 100% nas linhas executáveis alteradas e 100% de mutantes eliminados no módulo configurado em `pyproject.toml`. O Interrogate exige 100% de docstrings concisas nos símbolos públicos do escopo configurado.
- Consulte os validadores e a publicação em [docs/devops.md](../../docs/devops.md).

## 3. Padrao de Estilo e Nomenclatura

- **Linter & Formatador**: `Ruff` com limite de 120 caracteres por linha e regras modernas de tipagem.
- **Tipagem Estrita**: `mypy --strict` em todas as camadas (`app/` e `tests/`).
- **Zero Comentarios**: O codigo-fonte Python nao deve conter comentarios nem docstrings nao essenciais. O codigo expressa suas intencoes por meio de tipagem estrita e nomes semanticos.
- **Tamanho Maximo de Arquivos**: Maximo de 300 linhas de codigo por arquivo em `app/`.

---

## 4. Conventional Commits

- Todas as mensagens de commit devem seguir rigorosamente a especificacao Conventional Commits em portugues com **escopo obrigatorio**:
  ```text
  <tipo>(<escopo>): <descricao em letras minusculas>
  ```
- **Escopos Permitidos**: `app`, `application`, `ci`, `deps`, `docs`, `domain`, `flagship`, `harness`, `hooks`, `infra`, `linters`, `makefile`, `presentation`, `release`, `reports`, `revolut`, `scripts`, `settings`, `tests`.
- **Exemplos Canônicos**:
  ```text
  feat(flagship): ajusta limiar de integracoes saga para ambiente estavel
  fix(revolut): corrige consulta progressiva de metricas nos servicos spi
  refactor(domain): simplifica formatacao de latencias pix
  test(infra): adiciona cobertura para timeout de scraper rds
  docs(docs): atualiza diagrama de camadas e fluxo hexagonal
  chore(release): 0.2.0 [skip-cd]
  ```
