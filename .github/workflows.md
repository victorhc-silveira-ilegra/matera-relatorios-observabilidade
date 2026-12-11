# Workflows de Integracao Continua e Release (GitHub Actions)

Especificacao tecnica dos workflows de automacao, composite actions e gatilhos de execucao configurados no GitHub Actions para o repositorio **Relatorios de Observabilidade (Flagship DTW / Revolut MIP)**.

## Pipeline principal

O workflow [ci.yml](workflows/ci.yml) é acionado em PRs e pushes para `main` e manualmente. Commitlint valida as mensagens e libera os jobs de Python, GitHub e Scripts. Cada step chama o gate correspondente no Makefile. A release depende de todos os gates e está disponível em pushes elegíveis para `main`.

O [guia de DevOps](../docs/devops.md) documenta os comandos e os hooks locais.
