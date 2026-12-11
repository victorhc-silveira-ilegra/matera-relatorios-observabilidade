import os
import time
from datetime import UTC, date, datetime
from unittest.mock import patch

import pytest
from app.domain.time_window import (
    BRT,
    build_time_window,
    detect_current_window,
    parse_hhmm,
    windows_up_to,
)


def test_build_time_window_brt_to_utc() -> None:
    w = build_time_window(date(2026, 11, 11), "08:30-10:30")
    assert w.start_brt == datetime(2026, 11, 11, 8, 30, tzinfo=BRT)
    assert w.end_brt == datetime(2026, 11, 11, 10, 30, tzinfo=BRT)
    assert w.label == "08:30–10:30"
    assert w.date_label == "11/11"
    assert w.end_hour_label == "10:30h"
    assert w.duration_minutes == 120
    assert w.duration_promql == "120m"
    assert w.start_utc_iso == "2026-11-11T11:30:00.000Z"
    assert w.end_utc_iso == "2026-11-11T13:30:00.999Z"
    assert w.end_ms - w.start_ms == 2 * 3600 * 1000


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("08:30-10:30", ["08:30-10:30"]),
        ("10:30-13:30", ["08:30-10:30", "10:30-13:30"]),
        ("13:30-16:30", ["08:30-10:30", "10:30-13:30", "13:30-16:30"]),
    ],
)
def test_windows_up_to(key: str, expected: list[str]) -> None:
    ws = windows_up_to(date(2026, 11, 11), key)
    assert [w.key for w in ws] == expected


def test_invalid_window_and_time_raise() -> None:
    with pytest.raises(
        ValueError, match="Janela invalida: '09:00-10:00'. Opcoes validas: 08:30-10:30, 10:30-13:30, 13:30-16:30"
    ):
        build_time_window(date(2026, 11, 11), "09:00-10:00")
    with pytest.raises(ValueError, match="Janela invalida: '09:00-10:00'"):
        windows_up_to(date(2026, 11, 11), "09:00-10:00")
    with pytest.raises(ValueError, match="Horario invalido: '0900'. Esperado HH:MM."):
        parse_hhmm("0900")


def test_detect_current_window() -> None:
    assert detect_current_window(datetime(2026, 11, 12, 11, 0, tzinfo=BRT)) == "08:30-10:30"
    assert detect_current_window(datetime(2026, 11, 12, 14, 0, tzinfo=BRT)) == "10:30-13:30"
    assert detect_current_window(datetime(2026, 11, 12, 17, 0, tzinfo=BRT)) == "13:30-16:30"


def test_detect_current_window_rollover_is_inclusive() -> None:
    assert detect_current_window(datetime(2026, 11, 12, 13, 30, tzinfo=BRT)) == "10:30-13:30"
    assert detect_current_window(datetime(2026, 11, 12, 16, 30, tzinfo=BRT)) == "13:30-16:30"


def test_detect_current_window_uses_brt_for_utc_instant() -> None:
    try:
        with patch.dict(os.environ, {"TZ": "UTC"}):
            time.tzset()
            assert detect_current_window(datetime(2026, 11, 12, 16, 29, tzinfo=UTC)) == "08:30-10:30"
    finally:
        time.tzset()


def test_detect_current_window_reads_clock_in_brt() -> None:
    with patch("app.domain.time_window.datetime") as clock:
        clock.now.return_value = datetime(2026, 11, 12, 13, 30, tzinfo=BRT)
        assert detect_current_window() == "10:30-13:30"
        clock.now.assert_called_once_with(BRT)
