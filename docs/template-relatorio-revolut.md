```markdown
**📊 Relatório - Observabilidade | Revolut**
📅 Data: {data}
👤 Responsável: {responsável}
🧩 Aplicação: MIP
🌍 Ambiente: Produção
☁️ Cloud Provider: AWS
⏰ Período: {período}

**Status Geral do Ambiente**
{status_geral}

**📌 Eventos Identificados**
{resumo_dos_eventos}

**⚡ Tempos de Processamento PIX**
Métrica     Pagador         Recebedor
P50         {pagador_p50} {indicador}   {recebedor_p50} {indicador}
P95         {pagador_p95} {indicador}   {recebedor_p95} {indicador}

(Observação: Latência do Pagador apresentou P50 em {pagador_p50} e P95 em {pagador_p95}. No Recebedor, o P50 registrou {recebedor_p50} e o P95 manteve-se em {recebedor_p95}.)

**💰 PIXs recebidos Recebedor (aproximado)**
{janela} - {pix_recebedor}

**💰 PIXs recebidos Pagador (aproximado)**
{janela} - {pix_pagador}

**Quantidade de Erros nos Logs (últimos 15m)**
🔴 **Com Erros**:
{serviço} - {valor} 🔴

✅ **Sem Erros**:
{serviço} {valor} ✅

**🔄 Restarts de Pods**
• {pod}: {reinícios} restarts {indicador}

**🌐 Erros HTTP 5XX**
• {serviço}: {erros_5xx} {indicador}

**📊 Resumo**:
Total de serviços analisados: {total}
Serviços com erro: {com_erro}
Serviços sem erro: {sem_erro}

**🛠️ Comentários Técnicos**
Acompanhamento contínuo. {situação_dos_logs}, com os {total} serviços do SPI analisados. Registrado volume de {pix_recebedor} transações no Recebedor e {pix_pagador} no Pagador na janela {período}, mantendo o acompanhamento das latências (P50 e P95).

**📞 Chamados Acompanhados**
{chamados}

**📊 Status por Horário**
Horário          Status    Eventos Críticos    Intervenção Manual
08:30h - 10:30h  {status}  {eventos_críticos}  Não
10:30h - 13:30h  {status}  {eventos_críticos}  Não
13:30h - 16:30h  {status}  {eventos_críticos}  Não

**🔎 Detalhes dos Eventos Críticos**
• {janela}: {evento} 🔴

**📌 Notas Finais**
Nenhum incidente reportado por clientes. A próxima análise está prevista para {próxima_análise}.

**⚠️ Avisos de Coleta**
• {aviso}
```

O negrito inclui os emojis dos títulos. Nos rótulos `🔴 **Com Erros**:` e `✅ **Sem Erros**:`, apenas o texto do rótulo recebe negrito. Dados do cabeçalho, métricas e detalhes das ocorrências usam texto simples.

Repita as linhas de PIX por janela até o período atual. Em **Status por Horário**, mantenha apenas o horário nas linhas dos períodos futuros. As seções **Detalhes dos Eventos Críticos** e **Avisos de Coleta** aparecem quando há dados para exibir.

Em **Com Erros**, use `Sem erros` quando a lista estiver vazia. Nas seções de restarts e HTTP 5XX, use `Sem ocorrências ✅` quando não houver registros.
