from __future__ import annotations

from app.domain.flagship.models import FlagshipReportData, KafkaLag, PodRestart
from app.domain.flagship.status import (
    INCIDENT_WARNING_THRESHOLD,
    LAG_CRITICAL_THRESHOLD,
    LAG_IGNORE_THRESHOLD,
    LAG_WARNING_THRESHOLD,
    POLLING_CRITICAL_THRESHOLD,
    POLLING_PROCESSED_CRITICAL_THRESHOLD,
    POLLING_PROCESSED_WARNING_THRESHOLD,
    RDS_CPU_CRITICAL_PCT,
    RDS_SUSTAINED_POINTS,
    SAGA_ABOVE_5M_CRITICAL_THRESHOLD,
    SAGA_ABOVE_5M_WARNING_THRESHOLD,
    SAGA_CRITICAL_THRESHOLD,
    SAGA_WARNING_THRESHOLD,
    EnvironmentStatus,
    evaluate_hml_status,
    evaluate_prd_status,
)


def fmt_int(value: int | None) -> str:
    """Formata a contagem com separador de milhar usado no relatório."""
    if value is None:
        return "No Data"
    return f"{value:,}".replace(",", ".")


def fmt_num(value: float | None) -> str:
    """Formata a métrica numérica para apresentação no relatório."""
    if value is None:
        return "No Data"
    if abs(value - round(value)) < 0.05:
        return fmt_int(int(round(value)))
    return f"{value:.1f}"


def inc_badge(val: float | None) -> str:
    """Representa o estado do incidente com o indicador visual do relatório."""
    if val is None:
        return ""
    return " 🟢" if val < INCIDENT_WARNING_THRESHOLD else " 🟡"


def polling_processed_badge(val: int | None) -> str:
    """Classifica o volume processado pelo polling na janela."""
    if val is None or val < POLLING_PROCESSED_WARNING_THRESHOLD:
        return "🟢"
    if val < POLLING_PROCESSED_CRITICAL_THRESHOLD:
        return "🟡"
    return "🔴"


def lag_badge(val: float | None) -> str:
    """Classifica o atraso Kafka para apresentação no relatório."""
    if val is None:
        return ""
    if val >= LAG_CRITICAL_THRESHOLD:
        return "🔴"
    if val >= LAG_WARNING_THRESHOLD:
        return "🟡"
    return "🟢"


def fmt_lag_block(lags: list[KafkaLag]) -> list[str]:
    """Renderiza as medições de atraso Kafka no bloco operacional."""
    relevant = [item for item in lags if item.lag > LAG_IGNORE_THRESHOLD]
    if not relevant:
        return []
    lines = ["**⚠️ Lag Kafka**  "]
    for idx, item in enumerate(relevant):
        if idx > 0:
            lines.append("")
        lines.append(f"{lag_badge(item.lag)} {fmt_num(item.lag)}  ")
        if item.group_id:
            lines.append(f"Tópico: {item.topic}  ")
            lines.append(f"Grupo: {item.group_id}")
        else:
            lines.append(f"Tópico: {item.topic}")
    return lines


def fmt_restarts_block(title: str, restarts: list[PodRestart]) -> list[str]:
    """Renderiza o bloco de reinícios por pod."""
    visible = [r for r in restarts if int(round(r.restarts)) > 0]
    if not visible:
        return [f"{title}: Sem ocorrências"]
    lines = [f"**🔄 {title}**  "]
    for r in visible:
        lines.append(f"• {r.pod}: {int(round(r.restarts))} restarts  ")
    lines[-1] = lines[-1].rstrip()
    return lines


def fmt_status_line(env_label: str, status: EnvironmentStatus) -> str:
    """Renderiza a linha de status de um ambiente com a descrição das métricas."""
    base = f"{status.level.badge} {env_label}: {status.level.text}"
    if not status.reasons:
        return base
    return f"{base} — *{'; '.join(status.reasons)}*"


def format_flagship_report(data: FlagshipReportData) -> str:
    """Renderiza as métricas e os estados de saúde em um relatório Flagship."""
    sep = "\n\n━━━━━━━━━━━━━━━━━━\n\n"
    sections: list[str] = []

    sections.append(f"**📊 RELATÓRIO DTW — {data.date_label} às {data.hour_label}**")
    sections.append("**🏥 SAÚDE DO DTW**")

    hml_logs = data.hml.logs
    hml_inc_txt = fmt_num(data.hml.incidents)
    hml_lines = [
        "**🔧 AMBIENTE DE HOMOLOGAÇÃO (HML)**",
        "",
        "📄 **Logs**  ",
        f"🟢 **INFO**: {hml_logs.pct('INFO'):.2f}%  ",
        f"🟡 **WARN**: {hml_logs.pct('WARN'):.2f}%  ",
        f"🔴 **ERROR**: {hml_logs.pct('ERROR'):.2f}%  ",
        f"🔵 **DEBUG**: {hml_logs.pct('DEBUG'):.2f}%",
        "",
        "**📊 Outras Métricas**",
        "",
        f"Incidentes (últimos 30 min): {hml_inc_txt}{inc_badge(data.hml.incidents)}",
    ]
    hml_lag_lines = fmt_lag_block(data.hml.lags)
    if hml_lag_lines:
        hml_lines.extend(["", *hml_lag_lines])
    hml_lines.extend(["", *fmt_restarts_block("Restarts", data.hml.restarts)])
    sections.append("\n".join(hml_lines))

    prd_logs = data.prd.logs
    prd_err_count = fmt_int(prd_logs.count("ERROR"))
    prd_inc_txt = fmt_num(data.prd.incidents)

    routing_lines = [f"{wc.window_label} → {fmt_int(wc.count)}  " for wc in data.prd.routing_errors_by_window]
    if routing_lines:
        routing_lines[-1] = routing_lines[-1].rstrip()

    prd_lines = [
        "**🚀 AMBIENTE DE PRODUÇÃO (PRD)**",
        "",
        "📄 **Logs**  ",
        f"🟢 **INFO**: {prd_logs.pct('INFO'):.2f}%  ",
        f"🟡 **WARN**: {prd_logs.pct('WARN'):.2f}%  ",
        f"🔴 **ERROR**: {prd_logs.pct('ERROR'):.2f}% ({prd_err_count})",
        "",
        "**🛑 LOGS DE ERRO**  ",
        "Serviço: cc-integration-event-routing-entry-producer  ",
        *routing_lines,
        "",
        "**📊 Outras Métricas**",
        "",
        f"Incidentes (últimos 30 min): {prd_inc_txt}{inc_badge(data.prd.incidents)}",
    ]
    prd_lag_lines = fmt_lag_block(data.prd.lags)
    if prd_lag_lines:
        prd_lines.extend(["", *prd_lag_lines])
    prd_lines.extend(["", *fmt_restarts_block("Restarts", data.prd.restarts)])
    sections.append("\n".join(prd_lines))

    saga_total = data.prd.saga_total
    saga_5m = data.prd.saga_above_5m
    if (saga_total or 0) >= SAGA_CRITICAL_THRESHOLD:
        saga_total_emoji = "🔴"
    elif (saga_total or 0) >= SAGA_WARNING_THRESHOLD:
        saga_total_emoji = "🟡"
    else:
        saga_total_emoji = "🟢"
    if (saga_5m or 0) >= SAGA_ABOVE_5M_CRITICAL_THRESHOLD:
        saga_5m_emoji = "🔴"
    elif (saga_5m or 0) >= SAGA_ABOVE_5M_WARNING_THRESHOLD:
        saga_5m_emoji = "🟡"
    else:
        saga_5m_emoji = "🟢"
    saga_lines = [
        "**🔄 INTEGRAÇÃO SAGA**  ",
        f"Total de integrações: {fmt_int(saga_total)} {saga_total_emoji}  ",
        f"Integrações acima de 5 min: {fmt_int(saga_5m)} {saga_5m_emoji}",
    ]
    sections.append("\n".join(saga_lines))

    api_lines = [f"{wc.window_label} → {fmt_int(wc.count)} hits  " for wc in data.prd.api_hits_by_window]
    if api_lines:
        api_lines[-1] = api_lines[-1].rstrip()

    polling_total = data.prd.polling_total or 0
    polling_emoji = "🔴" if polling_total >= POLLING_CRITICAL_THRESHOLD else "🟢"

    polling_badge = polling_processed_badge(data.prd.polling_processed)
    dados_lines = [
        "**🗃️ MONITORAMENTO DE DADOS**",
        "",
        "**📥 Tabela DTW_TR_POLLING_ENTRY**  ",
        f"Registros PROCESSED: {fmt_int(data.prd.polling_processed)} {polling_badge}  ",
        f"Total de registros: {fmt_int(data.prd.polling_total)} {polling_emoji}",
    ]
    if data.prd.polling_partitions:
        parts_txt = ", ".join(str(p) for p in data.prd.polling_partitions)
        dados_lines[-1] = f"{dados_lines[-1]}  "
        dados_lines.append(f"Partição em uso: {parts_txt}")
    dados_lines.extend(
        [
            "",
            "**📈 API Hits — dtw-transaction-api**  ",
            *api_lines,
        ]
    )
    sections.append("\n".join(dados_lines))

    rds_lines = [
        "**🧠 RDS — CPU UTILIZATION**",
        "",
        f"⏱️ {data.window_label} (picos ≥ 90%)  ",
    ]
    if data.rds.error:
        rds_lines.append(f"Erro na coleta: {data.rds.error}")
    elif data.rds.peaks_above_90:
        for inst in data.rds.peaks_above_90:
            peak_emoji = (
                "🔴"
                if inst.points_above_90 >= RDS_SUSTAINED_POINTS
                or (inst.current_pct is not None and inst.current_pct >= RDS_CPU_CRITICAL_PCT)
                else "🟡"
            )
            rds_lines.append(f"{inst.name}: {inst.peak_pct:.3f}% {peak_emoji}  ")
        rds_lines[-1] = rds_lines[-1].rstrip()
    else:
        rds_lines.append("Sem ocorrências")

    rds_lines.extend(["", "**📉 CONSUMO ATUAL**  "])
    if data.rds.instances:
        for inst in data.rds.instances:
            val_txt = f"{inst.current_pct:.3f}%" if inst.current_pct is not None else "No Data"
            rds_lines.append(f"{inst.name}: {val_txt}  ")
        rds_lines[-1] = rds_lines[-1].rstrip()
    else:
        rds_lines.append("Sem dados disponíveis")
    sections.append("\n".join(rds_lines))

    chamados_lines = [
        "**🧾 CHAMADOS EM ANDAMENTO**  ",
        f"🔹 HML: {data.chamados_hml}  ",
        f"🔹 PRD: {data.chamados_prd}",
    ]
    sections.append("\n".join(chamados_lines))

    prd_status = evaluate_prd_status(data)
    hml_status = evaluate_hml_status(data)

    status_lines = [
        "**📌 STATUS DOS AMBIENTES**  ",
        f"{fmt_status_line('Produção (PRD)', prd_status)}  ",
        fmt_status_line("Homologação (HML)", hml_status),
    ]
    sections.append("\n".join(status_lines))

    if data.collection_warnings:
        warn_lines = ["**⚠️ AVISOS DE COLETA**  ", *[f"• {w}  " for w in data.collection_warnings]]
        warn_lines[-1] = warn_lines[-1].rstrip()
        sections.append("\n".join(warn_lines))

    return sep.join(sections)
