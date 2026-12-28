# Integração contínua e publicação no GitHub Actions

Fluxos de automação, ações compostas e gatilhos de execução do repositório **Relatórios de Observabilidade (Flagship DTW / Revolut MIP)**.

## Esteira principal

O fluxo [ci.yml](workflows/ci.yml) é acionado em PRs e pushes para `main`, após merges automáticos do Dependabot e manualmente. Commitlint valida as mensagens e libera as verificações de Python, GitHub e Scripts. Cada etapa chama a verificação correspondente no Makefile. A publicação depende da aprovação das verificações e da atestação de proveniência. Ela ocorre em pushes elegíveis para `main` e em disparos após merges automáticos do Dependabot.

O [guia de DevOps](../docs/devops.md) documenta os comandos e os hooks locais.


DAG canônico: [WORKFLOWS.md](workflows/WORKFLOWS.md).
