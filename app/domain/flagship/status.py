from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from app.domain.flagship.models import FlagshipReportData

LAG_IGNORE_THRESHOLD = 10.0
LAG_WARNING_THRESHOLD = 500.0
LAG_CRITICAL_THRESHOLD = 1000.0
INCIDENT_WARNING_THRESHOLD = 50.0
RESTART_WARNING_THRESHOLD = 2.0
RESTART_CRITICAL_THRESHOLD = 3.0
POLLING_CRITICAL_THRESHOLD = 80
POLLING_PROCESSED_WARNING_THRESHOLD = 8_500_000
POLLING_PROCESSED_CRITICAL_THRESHOLD = 10_500_000
RDS_CPU_CRITICAL_PCT = 90.0
RDS_SUSTAINED_POINTS = 3
PRD_ERROR_WARNING_PCT = 10.0
PRD_ERROR_CRITICAL_PCT = 20.0
PRD_WARN_WARNING_PCT = 50.0
API_HITS_WARNING_THRESHOLD = 10
SAGA_WARNING_THRESHOLD = 2000
SAGA_CRITICAL_THRESHOLD = 10000
SAGA_ABOVE_5M_WARNING_THRESHOLD = 1
SAGA_ABOVE_5M_CRITICAL_THRESHOLD = 100


class HealthLevel(StrEnum):
    """Enumera os estados de saúde usados para classificar o ambiente."""

    STABLE = "STABLE"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

    @property
    def badge(self) -> str:
        """Seleciona o indicador visual para o nível de saúde."""
        if self is HealthLevel.CRITICAL:
            return "🔴"
        if self is HealthLevel.WARNING:
            return "🟡"
        return "🟢"

    @property
    def text(self) -> str:
        """Retorna o texto de apresentação correspondente ao nível."""
        if self is HealthLevel.CRITICAL:
            return "Instável"
        if self is HealthLevel.WARNING:
            return "Atenção"
        return "Estável"

    @property
    def label(self) -> str:
        """Retorna o rótulo de apresentação usado pelo relatório."""
        return f"{self.badge} {self.text}"


@dataclass(frozen=True)
class EnvironmentStatus:
    """Agrupa o nível e o contexto usados para explicar o estado do ambiente."""

    level: HealthLevel
    reasons: list[str]

    @property
    def label(self) -> str:
        """Retorna o rótulo de apresentação usado pelo relatório."""
        return self.level.label


def has_active_ticket(chamados_text: str) -> bool:
    """Identifica se o relato de chamados representa uma ocorrência ativa."""
    normalized = chamados_text.strip().lower().rstrip(".")
    return bool(normalized) and normalized not in {"sem ocorrências", "sem ocorrencias", "nenhum"}


def evaluate_prd_status(data: FlagshipReportData) -> EnvironmentStatus:
    """Aplica as regras de saúde de produção às métricas coletadas."""
    critical_reasons: list[str] = []
    warning_reasons: list[str] = []

    prd = data.prd
    err_pct = prd.logs.pct("ERROR")
    warn_pct = prd.logs.pct("WARN")

    if err_pct >= PRD_ERROR_CRITICAL_PCT:
        critical_reasons.append(f"ERROR predominante ({err_pct:.2f}%)")
    elif err_pct >= PRD_ERROR_WARNING_PCT:
        warning_reasons.append(f"ERROR elevado ({err_pct:.2f}%)")

    if warn_pct >= PRD_WARN_WARNING_PCT:
        warning_reasons.append(f"WARN elevado ({warn_pct:.2f}%)")

    if prd.api_hits_by_window and prd.api_hits_by_window[-1].count >= API_HITS_WARNING_THRESHOLD:
        warning_reasons.append("API Hits recorrentes de erro em dtw-transaction-api")

    max_restarts = max((r.restarts for r in prd.restarts), default=0.0)
    if max_restarts >= RESTART_CRITICAL_THRESHOLD:
        critical_reasons.append(f"Crash loop em pod (restarts={max_restarts:.2f})")
    elif max_restarts >= RESTART_WARNING_THRESHOLD:
        warning_reasons.append(f"Restarts pontuais de pods ({max_restarts:.2f})")

    if prd.saga_above_5m and prd.saga_above_5m >= SAGA_ABOVE_5M_CRITICAL_THRESHOLD:
        critical_reasons.append(f"SAGA > 5 min ({prd.saga_above_5m})")
    elif prd.saga_above_5m and prd.saga_above_5m >= SAGA_ABOVE_5M_WARNING_THRESHOLD:
        warning_reasons.append(f"SAGA > 5 min ({prd.saga_above_5m})")
    if prd.saga_total and prd.saga_total >= SAGA_CRITICAL_THRESHOLD:
        critical_reasons.append(f"Fila SAGA crítica ({prd.saga_total})")
    elif prd.saga_total and prd.saga_total >= SAGA_WARNING_THRESHOLD:
        warning_reasons.append(f"Integrações SAGA pendentes ({prd.saga_total})")

    if prd.polling_processed is not None:
        if prd.polling_processed >= POLLING_PROCESSED_CRITICAL_THRESHOLD:
            critical_reasons.append(f"Volume crítico DTW_TR_POLLING_ENTRY ({prd.polling_processed})")
        elif prd.polling_processed >= POLLING_PROCESSED_WARNING_THRESHOLD:
            warning_reasons.append(f"Volume elevado DTW_TR_POLLING_ENTRY ({prd.polling_processed})")

    if prd.polling_total is not None and prd.polling_total >= POLLING_CRITICAL_THRESHOLD:
        critical_reasons.append(f"Polling acumulado crítico ({prd.polling_total})")

    for inst in data.rds.peaks_above_90:
        if inst.points_above_90 >= RDS_SUSTAINED_POINTS or (
            inst.current_pct is not None and inst.current_pct >= RDS_CPU_CRITICAL_PCT
        ):
            critical_reasons.append(f"RDS CPU sustentado >= 90% ({inst.name})")
        else:
            warning_reasons.append(f"RDS CPU pico pontual >= 90% ({inst.name})")

    if has_active_ticket(data.chamados_prd):
        warning_reasons.append("Chamado ativo em PRD")

    if critical_reasons:
        return EnvironmentStatus(HealthLevel.CRITICAL, critical_reasons)
    if warning_reasons:
        return EnvironmentStatus(HealthLevel.WARNING, warning_reasons)
    return EnvironmentStatus(HealthLevel.STABLE, [])


def evaluate_hml_status(data: FlagshipReportData) -> EnvironmentStatus:
    """Aplica as regras de saúde de homologação às métricas coletadas."""
    warning_reasons: list[str] = []

    hml = data.hml

    max_restarts = max((r.restarts for r in hml.restarts), default=0.0)
    if max_restarts >= RESTART_CRITICAL_THRESHOLD:
        warning_reasons.append(f"Crash loop em pod ({max_restarts:.2f})")
    elif max_restarts >= RESTART_WARNING_THRESHOLD:
        warning_reasons.append(f"Restarts pontuais de pods ({max_restarts:.2f})")

    if has_active_ticket(data.chamados_hml):
        warning_reasons.append("Chamado ativo em HML")

    if warning_reasons:
        return EnvironmentStatus(HealthLevel.WARNING, warning_reasons)
    return EnvironmentStatus(HealthLevel.STABLE, [])
