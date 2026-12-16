from app.domain.revolut.formatter import (
    PAGADOR_P50_THRESHOLD,
    PAGADOR_P95_THRESHOLD,
    RECEBEDOR_P50_THRESHOLD,
    RECEBEDOR_P95_THRESHOLD,
    fmt_duration,
    format_revolut_report,
    latency_badge,
)
from app.domain.revolut.models import (
    RevolutHttpError,
    RevolutLatency,
    RevolutPodRestart,
    RevolutReportData,
    RevolutServiceError,
    RevolutWindowStatus,
)
from app.domain.time_window import WindowCount


def test_revolut_helpers() -> None:
    assert fmt_duration(None) == "No Data"
    assert fmt_duration(0.5) == "500ms"
    assert latency_badge(None, PAGADOR_P50_THRESHOLD) == "⚠️"
    assert latency_badge(0.59, PAGADOR_P50_THRESHOLD) == "✅"
    assert latency_badge(0.6, PAGADOR_P50_THRESHOLD) == "🟡"
    assert latency_badge(0.9, PAGADOR_P50_THRESHOLD) == "🔴"
    assert latency_badge(1.19, PAGADOR_P95_THRESHOLD) == "✅"
    assert latency_badge(1.2, PAGADOR_P95_THRESHOLD) == "🟡"
    assert latency_badge(1.5, PAGADOR_P95_THRESHOLD) == "🔴"
    assert latency_badge(0.99, RECEBEDOR_P50_THRESHOLD) == "✅"
    assert latency_badge(1.0, RECEBEDOR_P50_THRESHOLD) == "🟡"
    assert latency_badge(1.3, RECEBEDOR_P50_THRESHOLD) == "🔴"
    assert latency_badge(1.99, RECEBEDOR_P95_THRESHOLD) == "✅"
    assert latency_badge(2.0, RECEBEDOR_P95_THRESHOLD) == "🟡"
    assert latency_badge(2.4, RECEBEDOR_P95_THRESHOLD) == "🔴"


def test_format_revolut_report_healthy() -> None:
    data = RevolutReportData(
        date_full="11/11/2026",
        period_label="13:30h - 16:30h",
        current_window_label="13:30–16:30",
        responsavel="Victor Silveira",
        pagador_latency=RevolutLatency(p50_seconds=0.25418, p95_seconds=0.63365),
        recebedor_latency=RevolutLatency(p50_seconds=0.9115, p95_seconds=1.375),
        recebedor_pix_by_window=[
            WindowCount("08:30 à 10:30", 7338),
            WindowCount("10:30 à 13:30", 13265),
            WindowCount("13:30 à 16:30", 12613),
        ],
        pagador_pix_by_window=[
            WindowCount("08:30 à 10:30", 10414),
            WindowCount("10:30 à 13:30", 19088),
            WindowCount("13:30 à 16:30", 18775),
        ],
        services_with_errors=[],
        services_without_errors=[
            RevolutServiceError("spi-addressing", 51.9),
            RevolutServiceError("spi-main", 0.0),
        ],
        chamados="Sem ocorrências.",
        next_analysis_label="11/11/2026 às 16:30h",
    )

    rendered = format_revolut_report(data)
    assert "**📊 Relatório - Observabilidade | Revolut**" in rendered
    assert "📅 Data: 11/11/2026" in rendered
    assert "**⚡ Tempos de Processamento PIX**" in rendered
    assert "🔴 **Com Erros**:\nSem erros" in rendered
    assert "✅ **Sem Erros**:" in rendered
    assert "**📊 Resumo**:\nTotal de serviços analisados: 2" in rendered
    assert "Ambiente estável ✅" in rendered
    assert "254.18ms ✅" in rendered
    assert "1.375s ✅" in rendered


def test_format_revolut_report_warning_and_critical() -> None:
    warn_data = RevolutReportData(
        date_full="12/11/2026",
        period_label="08:30h - 10:30h",
        current_window_label="08:30–10:30",
        pagador_latency=RevolutLatency(p50_seconds=0.5, p95_seconds=1.0),
        recebedor_latency=RevolutLatency(p50_seconds=0.9, p95_seconds=1.4),
        services_without_errors=[
            RevolutServiceError("spi-addressing-queues", 2.67),
            RevolutServiceError("spi-main", 15.0),
        ],
        chamados="SOL-123 em analise",
        next_analysis_label="12/11/2026 às 13:30h",
    )
    rendered_warn = format_revolut_report(warn_data)
    assert "Ambiente em atenção 🟡" in rendered_warn
    assert "spi-addressing-queues" in rendered_warn

    service_warn_data = RevolutReportData(
        date_full="13/11/2026",
        period_label="13:30h - 16:30h",
        current_window_label="13:30–16:30",
        pagador_latency=RevolutLatency(p50_seconds=0.25, p95_seconds=0.63),
        recebedor_latency=RevolutLatency(p50_seconds=0.88, p95_seconds=1.44),
        services_with_errors=[RevolutServiceError("spi-dispute", 223.7)],
        services_without_errors=[RevolutServiceError("spi-main", 26.4)],
        chamados="Sem ocorrências.",
        next_analysis_label="16/11/2026 às 10:30h",
    )
    rendered_service_warn = format_revolut_report(service_warn_data)
    assert "Ambiente em atenção 🟡" in rendered_service_warn
    assert "Identificados 1 serviço(s) com erros nos logs em acompanhamento contínuo." in rendered_service_warn
    assert "13:30h - 16:30h  🟡         1                   Não" in rendered_service_warn
    assert "• 13:30h - 16:30h: spi-dispute: 223.7 🔴" in rendered_service_warn

    crit_data = RevolutReportData(
        date_full="12/11/2026",
        period_label="08:30h - 10:30h",
        current_window_label="08:30–10:30",
        pagador_latency=RevolutLatency(p50_seconds=1.5, p95_seconds=2.5),
        recebedor_latency=RevolutLatency(p50_seconds=0.9, p95_seconds=1.4),
        services_with_errors=[
            RevolutServiceError("spi-main", 250.0),
            RevolutServiceError("spi-dispute", 120.0),
        ],
        next_analysis_label="12/11/2026 às 13:30h",
    )
    rendered_crit = format_revolut_report(crit_data)
    assert "Ambiente em alerta 🔴 (Ocorrências críticas identificadas no período)." in rendered_crit
    assert "Identificados 2 serviço(s) com erros nos logs e latência fora do limite crítico." in rendered_crit
    assert "spi-main - 250.0 🔴" in rendered_crit
    assert "spi-dispute - 120.0 🔴" in rendered_crit

    recebedor_crit_data = RevolutReportData(
        date_full="23/11/2026",
        period_label="13:30h - 16:30h",
        current_window_label="13:30–16:30",
        pagador_latency=RevolutLatency(p50_seconds=0.3, p95_seconds=0.7),
        recebedor_latency=RevolutLatency(p50_seconds=1.4, p95_seconds=2.468),
        recebedor_pix_by_window=[
            WindowCount("08:30 à 10:30", 7000),
            WindowCount("10:30 à 13:30", 14000),
            WindowCount("13:30 à 16:30", 15000),
        ],
        services_without_errors=[RevolutServiceError("spi-main", 0.0)],
        window_statuses=[
            RevolutWindowStatus("08:30h - 10:30h", "🔴", 1, ("Recebedor P50: 1.362s",)),
            RevolutWindowStatus("10:30h - 13:30h", "🔴", 1, ("Recebedor P50: 1.380s",)),
            RevolutWindowStatus("13:30h - 16:30h", "🔴", 2, ("Recebedor P50: 1.400s", "Recebedor P95: 2.468s")),
        ],
        next_analysis_label="próximo dia útil às 10:30h",
    )
    rendered_rec_crit = format_revolut_report(recebedor_crit_data)
    assert "Ambiente em alerta 🔴 (Ocorrências críticas identificadas no período)." in rendered_rec_crit
    assert "Ocorrência crítica identificada no período (sem erros nos logs)." in rendered_rec_crit
    assert "1.400s 🔴" in rendered_rec_crit
    assert "2.468s 🔴" in rendered_rec_crit
    assert "08:30h - 10:30h  🔴         1                   Não" in rendered_rec_crit
    assert "10:30h - 13:30h  🔴         1                   Não" in rendered_rec_crit
    assert "13:30h - 16:30h  🔴         2                   Não" in rendered_rec_crit
    assert "**🔎 Detalhes dos Eventos Críticos**" in rendered_rec_crit
    assert "• 08:30h - 10:30h: Recebedor P50: 1.362s 🔴" in rendered_rec_crit
    assert "• 10:30h - 13:30h: Recebedor P50: 1.380s 🔴" in rendered_rec_crit
    assert "• 13:30h - 16:30h: Recebedor P50: 1.400s 🔴 | Recebedor P95: 2.468s 🔴" in rendered_rec_crit

    recebedor_warn_data = RevolutReportData(
        date_full="23/11/2026",
        period_label="10:30h - 13:30h",
        current_window_label="10:30–13:30",
        pagador_latency=RevolutLatency(p50_seconds=0.3, p95_seconds=0.7),
        recebedor_latency=RevolutLatency(p50_seconds=1.1, p95_seconds=2.2),
        services_without_errors=[RevolutServiceError("spi-main", 0.0)],
        next_analysis_label="23/11/2026 às 16:30h",
    )
    rendered_rec_warn = format_revolut_report(recebedor_warn_data)
    assert "Ambiente em atenção 🟡" in rendered_rec_warn
    assert "1.100s 🟡" in rendered_rec_warn
    assert "2.200s 🟡" in rendered_rec_warn
    assert "Sem ocorrências ✅" in rendered_rec_warn

    restarts_5xx_data = RevolutReportData(
        date_full="24/11/2026",
        period_label="08:30h - 10:30h",
        current_window_label="08:30–10:30",
        pagador_latency=RevolutLatency(p50_seconds=0.3, p95_seconds=0.7),
        recebedor_latency=RevolutLatency(p50_seconds=0.5, p95_seconds=1.0),
        services_without_errors=[RevolutServiceError("spi-main", 0.0)],
        restarts=[RevolutPodRestart("spi-main-abc", 3.0), RevolutPodRestart("spi-msg-xyz", 1.0)],
        http_5xx_errors=[RevolutHttpError("spi-main", 85), RevolutHttpError("spi-qrcodes1", 5)],
        next_analysis_label="24/11/2026 às 13:30h",
        collection_warnings=["Não foi possível gerar dashboard de Logs SPI no cliente Revolut por timeout."],
    )
    rendered_r5 = format_revolut_report(restarts_5xx_data)
    assert "**⚠️ Avisos de Coleta**" in rendered_r5
    assert "• Não foi possível gerar dashboard de Logs SPI no cliente Revolut por timeout." in rendered_r5
    assert "• spi-main-abc: 3 restarts 🔴" in rendered_r5
    assert "• spi-msg-xyz: 1 restarts 🟢" in rendered_r5
    assert "• spi-main: 85 🔴" in rendered_r5
    assert "• spi-qrcodes1: 5 🟢" in rendered_r5
    assert "08:30h - 10:30h  🔴         2                   Não" in rendered_r5
    assert "• 08:30h - 10:30h: spi-main-abc restarts: 3 🔴 | spi-main 5XX: 85 🔴" in rendered_r5

    minor_noise_data = RevolutReportData(
        date_full="03/12/2026",
        period_label="10:30h - 13:30h",
        current_window_label="10:30–13:30",
        pagador_latency=RevolutLatency(p50_seconds=0.31, p95_seconds=0.66),
        recebedor_latency=RevolutLatency(p50_seconds=0.98, p95_seconds=1.68),
        services_without_errors=[RevolutServiceError("spi-main", 22.37)],
        restarts=[RevolutPodRestart("spi-msg-xyz", 1.0)],
        http_5xx_errors=[RevolutHttpError("spi-auto-pix-messenger", 1)],
        next_analysis_label="03/12/2026 às 16:30h",
    )
    rendered_minor = format_revolut_report(minor_noise_data)
    assert "Ambiente estável ✅" in rendered_minor
    assert "• spi-auto-pix-messenger: 1 🟢" in rendered_minor

    mid_warn_data = RevolutReportData(
        date_full="03/12/2026",
        period_label="10:30h - 13:30h",
        current_window_label="10:30–13:30",
        pagador_latency=RevolutLatency(p50_seconds=0.31, p95_seconds=0.66),
        recebedor_latency=RevolutLatency(p50_seconds=0.98, p95_seconds=1.68),
        services_without_errors=[RevolutServiceError("spi-main", 22.37)],
        restarts=[RevolutPodRestart("spi-msg-xyz", 2.0)],
        http_5xx_errors=[RevolutHttpError("spi-auto-pix-messenger", 15)],
        next_analysis_label="03/12/2026 às 16:30h",
    )
    rendered_mid = format_revolut_report(mid_warn_data)
    assert "Ambiente em atenção 🟡" in rendered_mid
    assert "• spi-msg-xyz: 2 restarts 🟡" in rendered_mid
    assert "• spi-auto-pix-messenger: 15 🟡" in rendered_mid
