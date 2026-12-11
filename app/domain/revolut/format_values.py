from __future__ import annotations


def fmt_duration(seconds: float | None) -> str:
    """Converte a duração para a unidade apresentada no relatório."""
    if seconds is None:
        return "No Data"
    if seconds < 1.0:
        return f"{seconds * 1000:.2f}ms".replace(".00ms", "ms")
    return f"{seconds:.3f}s"


def fmt_int_br(value: int) -> str:
    """Formata contagens conforme as convenções numéricas brasileiras."""
    return f"{value:,}".replace(",", ".")


def fmt_log_val(val: float) -> str:
    """Formata a contagem de logs para a saída do relatório Revolut."""
    if abs(val) < 0.005:
        return "0"
    if val >= 100:
        return f"{val:.1f}"
    return f"{val:.2f}".rstrip("0").rstrip(".")
