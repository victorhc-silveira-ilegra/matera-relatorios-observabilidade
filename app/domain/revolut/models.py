from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.time_window import WindowCount


@dataclass(frozen=True)
class RevolutLatency:
    """Transporta as medições de latência do Revolut."""

    p50_seconds: float | None = None
    p95_seconds: float | None = None


@dataclass(frozen=True)
class RevolutServiceError:
    """Identifica erros atribuídos a um serviço Revolut na janela."""

    service: str
    value: float


@dataclass(frozen=True)
class RevolutPodRestart:
    """Identifica reinícios atribuídos a um pod Revolut na janela."""

    pod: str
    restarts: float


@dataclass(frozen=True)
class RevolutHttpError:
    """Representa uma ocorrência HTTP por classe ou código de resposta."""

    service: str
    count: int


@dataclass(frozen=True)
class RevolutWindowStatus:
    """Agrupa o estado observado na janela de monitoramento Revolut."""

    period_label: str
    badge: str
    critical_events: int
    critical_event_details: tuple[str, ...] = ()


@dataclass
class RevolutReportData:
    """Reúne os dados coletados necessários para montar o relatório Revolut."""

    date_full: str
    period_label: str
    current_window_label: str
    responsavel: str = "Victor Silveira"
    pagador_latency: RevolutLatency = field(default_factory=RevolutLatency)
    recebedor_latency: RevolutLatency = field(default_factory=RevolutLatency)
    recebedor_pix_by_window: list[WindowCount] = field(default_factory=list)
    pagador_pix_by_window: list[WindowCount] = field(default_factory=list)
    services_with_errors: list[RevolutServiceError] = field(default_factory=list)
    services_without_errors: list[RevolutServiceError] = field(default_factory=list)
    restarts: list[RevolutPodRestart] = field(default_factory=list)
    http_5xx_errors: list[RevolutHttpError] = field(default_factory=list)
    window_statuses: list[RevolutWindowStatus] = field(default_factory=list)
    chamados: str = "Sem ocorrências."
    next_analysis_label: str = ""
    collection_warnings: list[str] = field(default_factory=list)
