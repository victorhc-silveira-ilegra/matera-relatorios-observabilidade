---
trigger: model_decision
description: "Use em mudanças ou operação dos relatórios Revolut MIP."
---

# Regra de Negocio: Politica Operacional Revolut (MIP)

Skills globais aplicáveis conforme a [matriz do projeto](../../AGENTS.md). `prometheus-grafana`, `aws-networking`.

Esta regra governa a coleta, comunicacao via proxy e validacao de metricas do cliente Revolut (MIP - Producao AWS).

---

## 1. Conectividade e Proxy HTTP

O cluster de monitoramento da Revolut e acessivel exclusivamente via PrivateLink atraves do proxy HTTP corporativo:
- **URL Base:** `https://grafana-pvtlink.mip.prd.revolut.maas.link`
- **Proxy HTTP:** `http://10.150.8.18:3128` (configurado via `REVOLUT_HTTP_PROXY`)
- **Autenticacao:** Basic Auth via variaveis de ambiente `GRAFANA_REVOLUT_USER` e `GRAFANA_REVOLUT_PASS`.
- **Invariante:** Nenhuma requisicao direta (sem passar pela proxy) tem sucesso para este host. O cliente HTTP deve configurar explicitamente `proxy=settings.revolut_http_proxy`.

---

## 2. Limiares Operacionais de Latencia PIX

Os tempos de processamento das transacoes PIX sao avaliados por percentis (P50 e P95) diretamente alinhados aos `thresholds.steps` dos paineis do Grafana (`t-trHM_Mz` para Pagador e `UesW0m_Mk` para Recebedor):

| Fluxo | Percentil | Verde (✅) | Amarelo (🟡) | Vermelho (🔴) |
| :--- | :--- | :--- | :--- | :--- |
| **Pagador** | P50 | $< 0.60\text{s}$ ($600\text{ms}$) | $0.60\text{s} \le x < 0.90\text{s}$ | $\ge 0.90\text{s}$ |
| **Pagador** | P95 | $< 1.20\text{s}$ ($1200\text{ms}$) | $1.20\text{s} \le x < 1.50\text{s}$ | $\ge 1.50\text{s}$ |
| **Recebedor** | P50 | $< 1.00\text{s}$ ($1000\text{ms}$) | $1.00\text{s} \le x < 1.30\text{s}$ | $\ge 1.30\text{s}$ |
| **Recebedor** | P95 | $< 2.00\text{s}$ ($2000\text{ms}$) | $2.00\text{s} \le x < 2.40\text{s}$ | $\ge 2.40\text{s}$ |

As latencias abaixo de 1s sao exibidas em milissegundos (`254.02ms`), e valores iguais ou superiores a 1s sao exibidos em segundos (`1.643s`).

---

## 3. Classificacao dos 12 Servicos SPI e Gatilho Progressivo

O cluster MIP monitora 12 servicos de mensageria e processamento SPI:
- `spi-addressing`
- `spi-addressing-jobs`
- `spi-addressing-queues`
- `spi-auto-pix-messenger`
- `spi-dispute`
- `spi-main`
- `spi-messaging`
- `spi-messaging-processor`
- `spi-messaging-secondary`
- `spi-messaging-secondary-processor`
- `spi-qrcodes1`
- `spi-qrcodes2`

### Metrica Coletada
Os valores numericos ao lado de cada servico representam taxas de operacao (requisicoes por segundo ou volume medio de processamento/logs).

### Gatilho Progressivo de Validacao (M15 -> M5 / M1)
1. **Janela Inicial (`[15m]`):** Coleta a media dos ultimos 15 minutos que antecedem o fechamento da janela.
2. **Avaliacao de Spike:** Se a taxa registrada em `[15m]` for $\ge 50.0$ (`LOG_SPIKE_TRIGGER_THRESHOLD`), o coletor dispara verificacao progressiva estritamente no fechamento da janela:
   - Consulta `[5m]` imediatamente anterior ao fechamento da janela.
   - Consulta valor pontual mais recente da janela (`[1m]`).
3. **Normalizacao:** Se `M5 < 100.0` (`LOG_M5_NORMALIZED_MAX`) e `M1 < 25.0` (`LOG_CURR_NORMALIZED_MAX`), o servico e considerado normalizado. O valor adotado no relatorio e o valor efetivo estabilizado (`M1`), sem tags poluidoras no texto e com classificacao em **✅ Sem Erros**.
4. **Criterio para 🔴 Com Erros:** Apenas servicos com taxa elevada sustentada que nao atendam aos criterios de normalizacao migram para `🔴 Com Erros`.

---

## 4. Volume de PIXs Recebidos e Pagos

As contagens de transacoes sao aproximadas e acumuladas por bloco de horario do dia:
- `08:30 a 10:30`
- `10:30 a 13:30`
- `13:30 a 16:30`

O relatorio acumula os valores historicos do dia ate a janela corrente.

---

## 5. Classificacao do Status Geral do Ambiente

A avaliacao de saude do ambiente Revolut segue o principio de proporcionalidade ao impacto:
1. **Ambiente estavel ✅**: Ausencia de erros nos logs dos 12 servicos SPI, latencias Pagador/Recebedor dentro dos tetos operacionais e sem chamados ativos.
2. **Ambiente em atencao 🟡**: Presenca de servicos com ocorrencias nos logs (`🔴 Com Erros`), desvios ou violacoes criticas de latencia, ou chamados abertos em acompanhamento.
3. **Ambiente instavel 🔴**: Reservado para indisponibilidade generalizada ou incidentes graves reportados por clientes.
