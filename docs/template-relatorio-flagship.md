```markdown
**📊 RELATÓRIO DTW — {data} às {hora}**

━━━━━━━━━━━━━━━━━━

**🏥 SAÚDE DO DTW**

━━━━━━━━━━━━━━━━━━

**🔧 AMBIENTE DE HOMOLOGAÇÃO (HML)**

📄 **Logs**
🟢 **INFO**: {info_hml}%
🟡 **WARN**: {warn_hml}%
🔴 **ERROR**: {error_hml}%
🔵 **DEBUG**: {debug_hml}%

**📊 Outras Métricas**

Incidentes (últimos 30 min): {incidentes_hml}

Restarts: Sem ocorrências

━━━━━━━━━━━━━━━━━━

**🚀 AMBIENTE DE PRODUÇÃO (PRD)**

📄 **Logs**
🟢 **INFO**: {info_prd}%
🟡 **WARN**: {warn_prd}%
🔴 **ERROR**: {error_prd}% ({erros_prd})

**🛑 LOGS DE ERRO**
Serviço: cc-integration-event-routing-entry-producer
{janela} → {erros_de_roteamento}

**📊 Outras Métricas**

Incidentes (últimos 30 min): {incidentes_prd} {indicador}

**⚠️ Lag Kafka**
{indicador} {lag}
Tópico: {tópico}
Grupo: {grupo}

**🔄 Restarts**
• {pod}: {reinícios} restarts

━━━━━━━━━━━━━━━━━━

**🔄 INTEGRAÇÃO SAGA**
Total de integrações: {total} {indicador}
Integrações acima de 5 min: {acima_de_5_min} {indicador}

━━━━━━━━━━━━━━━━━━

**🗃️ MONITORAMENTO DE DADOS**

**📥 Tabela DTW_TR_POLLING_ENTRY**
Registros PROCESSED: {processados} {indicador}
Total de registros: {total} {indicador}

**📈 API Hits — dtw-transaction-api**
{janela} → {quantidade} hits

━━━━━━━━━━━━━━━━━━

**🧠 RDS — CPU UTILIZATION**

⏱️ {janela} (picos ≥ 90%)
Sem ocorrências

**📉 CONSUMO ATUAL**
{instância}: {cpu}%

━━━━━━━━━━━━━━━━━━

**🧾 CHAMADOS EM ANDAMENTO**
🔹 HML: {chamados_hml}
🔹 PRD: {chamados_prd}

━━━━━━━━━━━━━━━━━━

**📌 STATUS DOS AMBIENTES**
{indicador_prd} Produção (PRD): {status_prd}
{indicador_hml} Homologação (HML): {status_hml}
```
