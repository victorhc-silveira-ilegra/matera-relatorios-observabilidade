from __future__ import annotations

from typing import Protocol

from app.domain.flagship.models import HmlMetrics, PrdMetrics, RdsMetrics
from app.domain.revolut.models import RevolutReportData
from app.domain.time_window import TimeWindow


class FlagshipMetricsReader(Protocol):
    """Define a coleta de métricas de homologação e produção do Flagship."""

    def read_hml(self, window: TimeWindow) -> HmlMetrics:
        """Coleta as métricas de homologação dentro da janela informada."""
        ...

    def read_prd(self, current_window: TimeWindow, day_windows: list[TimeWindow]) -> PrdMetrics:
        """Coleta as métricas de produção dentro da janela informada."""
        ...


class RdsMetricsReader(Protocol):
    """Define a consulta de CPU das instâncias RDS por janela."""

    def read_rds_cpu(self, window: TimeWindow) -> RdsMetrics:
        """Retorna as séries de CPU de RDS para a janela do relatório."""
        ...


class RevolutMetricsReader(Protocol):
    """Define a coleta de métricas agregadas do Revolut."""

    def read_revolut(
        self,
        current_window: TimeWindow,
        day_windows: list[TimeWindow],
        responsavel: str,
        chamados: str,
    ) -> RevolutReportData:
        """Reúne as métricas do Revolut necessárias ao relatório da janela."""
        ...


class ReportOutputPort(Protocol):
    """Define como o relatório já formatado é entregue ao operador."""

    def write(self, content: str) -> None:
        """Encaminha o conteúdo ao destino configurado."""
        ...
