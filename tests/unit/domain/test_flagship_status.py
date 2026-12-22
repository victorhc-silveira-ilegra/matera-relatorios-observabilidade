import pytest
from app.domain.flagship.models import (
    FlagshipReportData,
    HmlMetrics,
    KafkaLag,
    LogDistribution,
    PodRestart,
    PrdMetrics,
    RdsInstanceCpu,
    RdsMetrics,
)
from app.domain.flagship.status import HealthLevel, evaluate_hml_status, evaluate_prd_status
from app.domain.time_window import WindowCount


def _healthy_report() -> FlagshipReportData:
    return FlagshipReportData(
        date_label="12/11",
        hour_label="10:30h",
        window_label="08:30–10:30",
        hml=HmlMetrics(logs=LogDistribution(total=1000, counts={"INFO": 370, "ERROR": 630})),
        prd=PrdMetrics(
            logs=LogDistribution(total=100000, counts={"INFO": 92500, "WARN": 7400, "ERROR": 100}),
            routing_errors_by_window=[WindowCount("08:30–10:30", 0)],
            api_hits_by_window=[WindowCount("08:30–10:30", 0)],
            lags=[KafkaLag("topic-a", "grp-a", 2.0)],
            saga_total=0,
            saga_above_5m=0,
            polling_processed=1200000,
            polling_total=1,
        ),
        rds=RdsMetrics(instances=[RdsInstanceCpu("transaction-1", 44.421, 50.0, 0)]),
    )


def test_healthy_environments_are_stable() -> None:
    data = _healthy_report()
    prd_st = evaluate_prd_status(data)
    hml_st = evaluate_hml_status(data)
    assert prd_st.level is HealthLevel.STABLE
    assert prd_st.label == "🟢 Estável"
    assert prd_st.level.badge == "🟢"
    assert prd_st.level.text == "Estável"
    assert HealthLevel.WARNING.badge == "🟡"
    assert HealthLevel.WARNING.text == "Atenção"
    assert HealthLevel.CRITICAL.badge == "🔴"
    assert HealthLevel.CRITICAL.text == "Instável"
    assert hml_st.level is HealthLevel.STABLE


def test_prd_producer_errors_alone_keep_environment_stable() -> None:
    data = _healthy_report()
    data.prd.routing_errors_by_window = [
        WindowCount("08:30–10:30", 2),
        WindowCount("10:30–13:30", 0),
        WindowCount("13:30–16:30", 36),
    ]
    assert evaluate_prd_status(data).level is HealthLevel.STABLE


@pytest.mark.parametrize(
    ("warn_count", "expected_level"),
    [(428, HealthLevel.STABLE), (4999, HealthLevel.STABLE), (5000, HealthLevel.WARNING)],
)
def test_prd_warn_threshold(warn_count: int, expected_level: HealthLevel) -> None:
    data = _healthy_report()
    data.prd.logs = LogDistribution(total=10000, counts={"INFO": 10000 - warn_count, "WARN": warn_count})

    assert evaluate_prd_status(data).level is expected_level


@pytest.mark.parametrize(
    ("error_count", "expected_level"),
    [
        (827, HealthLevel.STABLE),
        (999, HealthLevel.STABLE),
        (1000, HealthLevel.WARNING),
        (1999, HealthLevel.WARNING),
        (2000, HealthLevel.CRITICAL),
    ],
)
def test_prd_error_threshold(error_count: int, expected_level: HealthLevel) -> None:
    data = _healthy_report()
    data.prd.logs = LogDistribution(total=10000, counts={"INFO": 10000 - error_count, "ERROR": error_count})

    assert evaluate_prd_status(data).level is expected_level


def test_prd_warning_branches() -> None:
    d0 = _healthy_report()
    d0.prd.lags = [KafkaLag("topic-a", "grp-a", 19699.0)]
    d0.prd.incidents = 182.0
    assert evaluate_prd_status(d0).level is HealthLevel.STABLE

    d1 = _healthy_report()
    d1.chamados_prd = "SOL-00357066"
    assert evaluate_prd_status(d1).level is HealthLevel.WARNING

    d3 = _healthy_report()
    d3.rds.peaks_above_90 = [RdsInstanceCpu("transaction-1", 60.0, 92.0, points_above_90=1)]
    assert evaluate_prd_status(d3).level is HealthLevel.WARNING

    d4 = _healthy_report()
    d4.prd.restarts = [PodRestart("pod-x", 2.0)]
    assert evaluate_prd_status(d4).level is HealthLevel.WARNING

    d4_single = _healthy_report()
    d4_single.prd.restarts = [PodRestart("dtw-transaction-transaction-schedule-job-29956020-m79xc", 1.0)]
    assert evaluate_prd_status(d4_single).level is HealthLevel.STABLE

    d6 = _healthy_report()
    d6.prd.api_hits_by_window = [WindowCount("08:30–10:30", 10)]
    d6.prd.saga_total = 2500
    d6.prd.saga_above_5m = 5
    assert evaluate_prd_status(d6).level is HealthLevel.WARNING

    d7 = _healthy_report()
    d7.prd.saga_total = 1500
    assert evaluate_prd_status(d7).level is HealthLevel.STABLE

    d8 = _healthy_report()
    d8.prd.polling_processed = 9000000
    assert evaluate_prd_status(d8).level is HealthLevel.WARNING


def test_prd_critical_branches() -> None:
    d1 = _healthy_report()
    d1.prd.restarts = [PodRestart("pod-x", 4.0)]
    assert evaluate_prd_status(d1).level is HealthLevel.CRITICAL

    d2 = _healthy_report()
    d2.rds.peaks_above_90 = [RdsInstanceCpu("transaction-1", 88.0, 95.0, points_above_90=3)]
    assert evaluate_prd_status(d2).level is HealthLevel.CRITICAL

    d4 = _healthy_report()
    d4.prd.saga_above_5m = 100
    assert evaluate_prd_status(d4).level is HealthLevel.CRITICAL

    d5 = _healthy_report()
    d5.prd.logs = LogDistribution(total=100, counts={"INFO": 40, "ERROR": 60})
    d5.prd.polling_total = 80
    assert evaluate_prd_status(d5).level is HealthLevel.CRITICAL

    d6 = _healthy_report()
    d6.prd.saga_total = 10000
    assert evaluate_prd_status(d6).level is HealthLevel.CRITICAL

    d7 = _healthy_report()
    d7.prd.logs = LogDistribution(total=100, counts={"INFO": 75, "ERROR": 25})
    assert evaluate_prd_status(d7).level is HealthLevel.CRITICAL

    d8 = _healthy_report()
    d8.prd.polling_processed = 11000000
    assert evaluate_prd_status(d8).level is HealthLevel.CRITICAL


def test_hml_warning_and_critical_branches() -> None:
    d0 = _healthy_report()
    d0.hml.lags = [KafkaLag("topic-h", "grp-h", 1500.0)]
    d0.hml.incidents = 60.0
    assert evaluate_hml_status(d0).level is HealthLevel.STABLE

    d_hml_rst = _healthy_report()
    d_hml_rst.hml.restarts = [PodRestart("pod-h", 4.0)]
    assert evaluate_hml_status(d_hml_rst).level is HealthLevel.WARNING

    d_hml_rst_low = _healthy_report()
    d_hml_rst_low.hml.restarts = [PodRestart("pod-h", 1.0)]
    assert evaluate_hml_status(d_hml_rst_low).level is HealthLevel.STABLE

    d_hml_rst_warn = _healthy_report()
    d_hml_rst_warn.hml.restarts = [PodRestart("pod-h", 2.0)]
    assert evaluate_hml_status(d_hml_rst_warn).level is HealthLevel.WARNING

    d_ticket = _healthy_report()
    d_ticket.chamados_hml = "INC-1234"
    assert evaluate_hml_status(d_ticket).level is HealthLevel.WARNING
