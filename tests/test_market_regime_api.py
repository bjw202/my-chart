"""SPEC-DAILY-INDEX-001 M2 — 시장 개요 응답의 시장 판단(regime) 시험 (AC-DIX-013, 022).

주봉 DB는 tests/test_market_api.py의 api_weekly_db 픽스처를 그대로 쓰고, 일봉 DB는 이 파일이 임시
경로(tmp_path)에 만든다. 두 경로는 backend.routers.market의 상수를 패치해 주입하며, 모든 시험이
경로가 tmp_path 아래인지 가드 단언을 한다. 운영 DB는 읽지도 쓰지도 않는다.
"""

from __future__ import annotations

import datetime
import logging
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from tests.test_market_api import api_weekly_db  # noqa: F401  (픽스처 재사용)

_SIX_FIELDS = ("kospi", "kosdaq", "breadth", "cycle", "breadth_history", "sector_alerts")
_ITEM_KEYS = {
    "distribution_count", "distribution_dates", "follow_through_date", "pressure",
    "reason", "skipped_days", "correction",
}
_CORRECTION_KEYS = {"peak_date", "trough_date", "drawdown", "in_correction"}

_INDEX_DDL = (
    "CREATE TABLE IF NOT EXISTS index_prices (Name TEXT NOT NULL, Date TEXT NOT NULL,"
    " Open REAL, High REAL, Low REAL, Close REAL, Volume REAL, PRIMARY KEY (Name, Date))"
)


def _weekdays(n: int) -> list[str]:
    out: list[str] = []
    d = datetime.date(2026, 10, 19)  # D1 = 월요일, 평일 연속
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


# AC-DIX-013 프로즌 30거래일 (D27 = 2026-11-24, D28 = 2026-11-25, D30 = 2026-11-27)
_KOSPI = (
    [1000.0, 900.0] + [900.0] * 24 + [897.75, 895.5, 895.5, 900.0],
    [100.0, 80.0] + [100.0] * 24 + [110.0, 120.0, 100.0, 90.0],
)
_KOSDAQ = (
    [450.0, 500.0, 450.0] + [450.0] * 24 + [448.0, 448.0, 450.0],
    [100.0, 110.0, 80.0] + [100.0] * 24 + [110.0, 100.0, 100.0],
)


def _make_daily_db(tmp_path: Path, filename: str, series: dict | None) -> str:
    """일봉 DB를 만든다. series가 None이면 index_prices 테이블이 없는 옛 DB, 빈 dict면 빈 테이블."""
    from my_chart.db.daily import _ensure_daily_table

    path = str(tmp_path / filename)
    conn = sqlite3.connect(path)
    _ensure_daily_table(conn)  # 같은 stock_prices (옛 DB 모양)
    if series is not None:
        conn.execute(_INDEX_DDL)
        dates = _weekdays(30)
        for name, (closes, vols) in series.items():
            conn.executemany(
                "INSERT INTO index_prices VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(name, d, c, c, c, c, v) for d, c, v in zip(dates, closes, vols)],
            )
    conn.commit()
    conn.close()
    return path


def _get_overview(weekly: str, daily: str, tmp_path: Path):
    from backend.main import app

    assert weekly.startswith(str(tmp_path)) and daily.startswith(str(tmp_path)), "가드: 운영 DB가 아니다"
    with patch("backend.routers.market.WEEKLY_DB_PATH", weekly), \
         patch("backend.routers.market.DAILY_DB_PATH", daily):
        with TestClient(app) as client:
            return client.get("/api/market/overview")


def _six(data: dict) -> dict:
    return {k: data[k] for k in _SIX_FIELDS}


EXPECTED_KOSPI = {
    "distribution_count": 2,
    "distribution_dates": ["2026-11-24", "2026-11-25"],
    "pressure": False,
    "follow_through_date": None,
    "skipped_days": 0,
    "reason": None,
}
EXPECTED_KOSDAQ = {
    "distribution_count": 1,
    "distribution_dates": ["2026-11-25"],
    "pressure": False,
    "follow_through_date": None,
    "skipped_days": 0,
    "reason": None,
}


def test_regime_added_without_changing_existing_fields(api_weekly_db, tmp_path):  # noqa: F811
    daily = _make_daily_db(tmp_path, "with_index.db", {"KOSPI": _KOSPI, "KOSDAQ": _KOSDAQ})
    response = _get_overview(api_weekly_db, daily, tmp_path)

    assert response.status_code == 200
    data = response.json()
    # 종목별 RS 변화·도달 순서 필드가 없다. 응답 수준 1W 정의 필드 4개는 허용
    # (SPEC-DATA-FRESHNESS-001 REQ-DFR-009, 리더 승인 2026-12-02), 종목별 필드는 여전히 없다.
    assert set(data) == set(_SIX_FIELDS) | {"regime",
                                            "w1_definition_id", "w1_label",
                                            "w1_window_start", "w1_window_end"}
    assert set(data["regime"]) == {"kospi", "kosdaq"}

    kospi, kosdaq = data["regime"]["kospi"], data["regime"]["kosdaq"]
    assert set(kospi) == set(_ITEM_KEYS) and set(kosdaq) == set(_ITEM_KEYS)
    assert set(kospi["correction"]) == set(_CORRECTION_KEYS)

    assert {k: kospi[k] for k in EXPECTED_KOSPI} == EXPECTED_KOSPI
    assert kospi["correction"]["peak_date"] == "2026-10-19"
    assert kospi["correction"]["trough_date"] == "2026-11-25"
    assert kospi["correction"]["drawdown"] == pytest.approx(-0.1045)
    assert kospi["correction"]["in_correction"] is True

    # KOSPI와 KOSDAQ 값이 서로 다르므로 두 항목을 바꿔 채운 구현이 잡힌다
    assert {k: kosdaq[k] for k in EXPECTED_KOSDAQ} == EXPECTED_KOSDAQ
    assert kosdaq["correction"]["peak_date"] == "2026-10-20"
    assert kosdaq["correction"]["trough_date"] == "2026-11-25"
    assert kosdaq["correction"]["drawdown"] == pytest.approx(-0.104)
    assert kosdaq["correction"]["in_correction"] is True


def test_regime_is_null_without_index_table_and_existing_fields_equal(api_weekly_db, tmp_path):  # noqa: F811
    with_index = _make_daily_db(tmp_path, "with_index.db", {"KOSPI": _KOSPI, "KOSDAQ": _KOSDAQ})
    legacy = _make_daily_db(tmp_path, "legacy.db", None)

    base = _get_overview(api_weekly_db, with_index, tmp_path)
    response = _get_overview(api_weekly_db, legacy, tmp_path)

    assert response.status_code == 200
    data = response.json()
    assert "regime" in data and data["regime"] is None
    assert _six(data) == _six(base.json())


def test_regime_kosdaq_is_null_when_only_kospi_rows_exist(api_weekly_db, tmp_path):  # noqa: F811
    daily = _make_daily_db(tmp_path, "kospi_only.db", {"KOSPI": _KOSPI})
    response = _get_overview(api_weekly_db, daily, tmp_path)

    assert response.status_code == 200
    regime = response.json()["regime"]
    assert regime["kosdaq"] is None
    assert {k: regime["kospi"][k] for k in EXPECTED_KOSPI} == EXPECTED_KOSPI


def test_regime_is_null_when_daily_db_path_is_not_given(api_weekly_db, tmp_path):  # noqa: F811
    from backend.services.market_service import get_market_overview

    legacy = _make_daily_db(tmp_path, "legacy.db", None)
    reference = _get_overview(api_weekly_db, legacy, tmp_path).json()

    result = get_market_overview(api_weekly_db)  # daily_db_path 생략 = None

    dumped = result.model_dump()
    assert dumped["regime"] is None
    assert set(_SIX_FIELDS) <= set(dumped)
    # sector_alerts는 None일 때 등가중 폴백이라 값이 다를 수 있어 비교에서 뺀다
    for key in ("kospi", "kosdaq", "breadth", "cycle", "breadth_history"):
        assert dumped[key] == reference[key], key


def test_regime_assembly_error_is_isolated_logged_and_does_not_break_overview(
    api_weekly_db, tmp_path, caplog  # noqa: F811
):
    with_index = _make_daily_db(tmp_path, "with_index.db", {"KOSPI": _KOSPI, "KOSDAQ": _KOSDAQ})
    legacy = _make_daily_db(tmp_path, "legacy.db", None)
    reference = _get_overview(api_weekly_db, legacy, tmp_path).json()

    def boom(*args, **kwargs):
        raise RuntimeError("simulated index read failure")

    with caplog.at_level(logging.WARNING):
        with patch("backend.services.market_service.read_index_bars", boom):
            response = _get_overview(api_weekly_db, with_index, tmp_path)

    assert response.status_code == 200  # 503이 아니다
    data = response.json()
    assert data["regime"] is None
    assert _six(data) == _six(reference)
    assert any(r.levelno >= logging.WARNING for r in caplog.records)


# ---------------------------------------------------------------------------
# AC-DIX-022 — 빈 index_prices 테이블 (REQ-DIX-014)
# ---------------------------------------------------------------------------


def test_regime_empty_table_gives_null_regime_not_two_null_items(api_weekly_db, tmp_path):  # noqa: F811
    empty = _make_daily_db(tmp_path, "empty_table.db", {})
    legacy = _make_daily_db(tmp_path, "legacy.db", None)
    reference = _get_overview(api_weekly_db, legacy, tmp_path).json()

    response = _get_overview(api_weekly_db, empty, tmp_path)

    assert response.status_code == 200
    data = response.json()
    assert "regime" in data
    assert data["regime"] is None  # {kospi: null, kosdaq: null} 객체가 아니다
    assert _six(data) == _six(reference)
