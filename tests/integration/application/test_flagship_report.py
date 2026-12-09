from app.domain.flagship.formatter import format_flagship_report
from app.domain.flagship.models import FlagshipReportData, HmlMetrics, KafkaLag, LogDistribution, PrdMetrics, RdsMetrics
from app.domain.time_window import WindowCount


def test_flagship_report_keeps_producer_errors_visible_with_stable_production() -> None:
    data = FlagshipReportData(
        date_label="09/12",
        hour_label="16:30h",
        window_label="13:30–16:30",
        hml=HmlMetrics(logs=LogDistribution(total=10000, counts={"ERROR": 4098})),
        prd=PrdMetrics(
            logs=LogDistribution(total=8241667, counts={"INFO": 7747167, "WARN": 481313, "ERROR": 4945}),
            routing_errors_by_window=[
                WindowCount("08:30–10:30", 2),
                WindowCount("10:30–13:30", 0),
                WindowCount("13:30–16:30", 36),
            ],
            incidents=14.2,
            lags=[KafkaLag("retry", "retry-consumer", 18), KafkaLag("command", "command-consumer", 16)],
            saga_total=1,
            saga_above_5m=0,
            polling_processed=4161017,
            polling_total=2,
            api_hits_by_window=[WindowCount("13:30–16:30", 0)],
        ),
        rds=RdsMetrics(),
        chamados_hml="Sem ocorrências.",
        chamados_prd="Sem ocorrências.",
    )

    rendered = format_flagship_report(data)

    assert "**Serviço: cc-integration-event-routing-entry-producer**" in rendered
    assert "**13:30–16:30 →** 36" in rendered
    assert "🟢 **Produção (PRD):** Estável" in rendered
