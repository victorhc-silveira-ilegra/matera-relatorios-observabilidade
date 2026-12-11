from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.time_window import WindowCount


@dataclass
class LogDistribution:
    """Representa as contagens por nível e o total do conjunto de logs."""

    total: int = 0
    counts: dict[str, int] = field(default_factory=dict)

    def pct(self, level: str) -> float:
        """Calcula a participação do nível no total de logs da janela."""
        if self.total <= 0:
            return 0.0
        return (self.counts.get(level, 0) / self.total) * 100.0

    def count(self, level: str) -> int:
        """Retorna a contagem registrada para o nível de log informado."""
        return self.counts.get(level, 0)


@dataclass(frozen=True)
class PodRestart:
    """Identifica o pod e o total de reinícios na janela."""

    pod: str
    restarts: float


@dataclass(frozen=True)
class KafkaLag:
    """Representa o atraso observado para um consumidor Kafka."""

    topic: str
    group_id: str
    lag: float


@dataclass
class HmlMetrics:
    """Agrupa as métricas usadas para avaliar o Flagship em homologação."""

    logs: LogDistribution = field(default_factory=LogDistribution)
    incidents: float | None = None
    lags: list[KafkaLag] = field(default_factory=list)
    restarts: list[PodRestart] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class PrdMetrics:
    """Agrupa as métricas usadas para avaliar o Flagship em produção."""

    logs: LogDistribution = field(default_factory=LogDistribution)
    routing_errors_by_window: list[WindowCount] = field(default_factory=list)
    incidents: float | None = None
    lags: list[KafkaLag] = field(default_factory=list)
    restarts: list[PodRestart] = field(default_factory=list)
    saga_total: int | None = None
    saga_above_5m: int | None = None
    polling_processed: int | None = None
    polling_total: int | None = None
    polling_partitions: list[int] = field(default_factory=list)
    api_hits_by_window: list[WindowCount] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RdsInstanceCpu:
    """Representa a utilização de CPU atribuída a uma instância RDS."""

    name: str
    current_pct: float | None
    peak_pct: float | None = None
    points_above_90: int = 0


@dataclass
class RdsMetrics:
    """Agrupa as medições de CPU de RDS usadas no relatório."""

    peaks_above_90: list[RdsInstanceCpu] = field(default_factory=list)
    instances: list[RdsInstanceCpu] = field(default_factory=list)
    error: str | None = None


@dataclass
class FlagshipReportData:
    """Transporta os resultados de Flagship usados na renderização final."""

    date_label: str
    hour_label: str
    window_label: str
    hml: HmlMetrics = field(default_factory=HmlMetrics)
    prd: PrdMetrics = field(default_factory=PrdMetrics)
    rds: RdsMetrics = field(default_factory=RdsMetrics)
    chamados_hml: str = "Sem ocorrências."
    chamados_prd: str = "Sem ocorrências."
    collection_warnings: list[str] = field(default_factory=list)
