"""t53 — Breadth 시장별 종목 필터 재현·회귀 시험.

결함: compute_breadth 가 ``market`` 을 받지만 실제로는 그날의 전 종목을 센다
(KOSPI Breadth가 약 2,537종목 기준이던 문제). 시장 구분은 일봉 DB ``stock_meta``
(읽기 전용)에서 종목명 집합을 읽어 적용한다.

계약:
  * ``market_names`` 를 넘기면 그 집합에 속한 종목만 센다(D1·D2).
  * ``market_names=None`` 은 필터 없음(픽스처 단위 시험·레거시 호환용 계약).
  * 일봉 DB·stock_meta 를 읽지 못하면 전 종목 폴백 없이 빈 집합 + 경고 로그.
  * 빈 집합을 넘기면 0종목 기준 빈 BreadthResult.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pytest

from my_chart.analysis.market_breadth import (
    compute_breadth,
    compute_breadth_history,
    load_market_names,
)

_DATE = "2024-01-05"
_HISTORY_DATES = ["2023-12-15", "2023-12-22", "2023-12-29", "2024-01-05"]

_KOSPI_STOCKS = ("KP1", "KP2", "KP3", "KP4")
_KOSDAQ_STOCKS = ("KD1", "KD2", "KD3", "KD4", "KD5", "KD6")

_WEEKLY_DDL = """
CREATE TABLE IF NOT EXISTS stock_prices (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    Open REAL, High REAL, Low REAL, Close REAL,
    Volume REAL, VolumeSMA10 REAL,
    CHG_1W REAL, CHG_1M REAL, CHG_2M REAL, CHG_3M REAL,
    CHG_6M REAL, CHG_9M REAL, CHG_12M REAL,
    SMA10 REAL, SMA20 REAL, SMA40 REAL,
    SMA40_Trend_1M REAL, SMA40_Trend_2M REAL,
    SMA40_Trend_3M REAL, SMA40_Trend_4M REAL,
    MAX10 REAL, MAX52 REAL, min52 REAL, Close_52min REAL,
    RS_1M REAL, RS_2M REAL, RS_3M REAL,
    RS_6M REAL, RS_9M REAL, RS_12M REAL, RS_Line REAL,
    PRIMARY KEY (Name, Date)
)
"""


def _row(name: str, date: str, above_sma10: bool, above_sma40: bool) -> tuple:
    close = 100.0
    sma10 = 90.0 if above_sma10 else 110.0
    sma40 = 80.0 if above_sma40 else 120.0
    chg_1w = 0.02 if above_sma10 else -0.02
    return (
        name, date,
        close * 0.99, close * 1.01, close * 0.98, close,
        1_000_000.0, 800_000.0,
        chg_1w, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma40,
        0.5, 0.3, 0.2, 0.1,
        close * 1.05, 120.0, 70.0, close - 70.0,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _build_weekly(db_path: str, dates: list[str]) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute(_WEEKLY_DDL)
    # KOSPI 4종목: 3 above SMA10, 1 below / 전부 SMA40 위
    for name in _KOSPI_STOCKS:
        above10 = name != "KP4"
        for d in dates:
            conn.execute(
                "INSERT OR REPLACE INTO stock_prices VALUES "
                "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                _row(name, d, above_sma10=above10, above_sma40=True),
            )
    # KOSDAQ 6종목: 2 above SMA10, 4 below / 전부 SMA40 아래
    for name in _KOSDAQ_STOCKS:
        above10 = name in ("KD1", "KD2")
        for d in dates:
            conn.execute(
                "INSERT OR REPLACE INTO stock_prices VALUES "
                "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                _row(name, d, above_sma10=above10, above_sma40=False),
            )
    # 지수 행(집계에서 제외돼야 한다)
    for idx_name in ("KOSPI", "KOSDAQ"):
        for d in dates:
            conn.execute(
                "INSERT OR REPLACE INTO stock_prices VALUES "
                "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                _row(idx_name, d, above_sma10=True, above_sma40=True),
            )
    conn.commit()
    conn.close()


_META_DDL = "CREATE TABLE IF NOT EXISTS stock_meta (code TEXT PRIMARY KEY, name TEXT, market TEXT)"


def _build_daily(db_path: str, with_meta: bool = True) -> None:
    conn = sqlite3.connect(db_path)
    if with_meta:
        conn.execute(_META_DDL)
        rows = [(f"K{i:04d}", n, "KOSPI") for i, n in enumerate(_KOSPI_STOCKS)]
        rows += [(f"D{i:04d}", n, "KOSDAQ") for i, n in enumerate(_KOSDAQ_STOCKS)]
        conn.executemany("INSERT OR REPLACE INTO stock_meta VALUES (?,?,?)", rows)
    else:
        # stock_meta 테이블이 아예 없는 DB(읽기 실패 경로)
        conn.execute("CREATE TABLE IF NOT EXISTS other_table (x TEXT)")
    conn.commit()
    conn.close()


@pytest.fixture
def weekly_db(tmp_path: Path) -> str:
    path = str(tmp_path / "weekly_mixed.db")
    _build_weekly(path, [_DATE])
    return path


@pytest.fixture
def weekly_db_4weeks(tmp_path: Path) -> str:
    path = str(tmp_path / "weekly_mixed_4w.db")
    _build_weekly(path, _HISTORY_DATES)
    return path


@pytest.fixture
def daily_db(tmp_path: Path) -> str:
    path = str(tmp_path / "daily.db")
    _build_daily(path)
    return path


class TestLoadMarketNames:
    """일봉 DB stock_meta → 시장별 종목명 집합 로더."""

    def test_reads_kospi_names(self, daily_db: str) -> None:
        names = load_market_names(daily_db, "KOSPI")
        assert names == frozenset(_KOSPI_STOCKS)

    def test_reads_kosdaq_names(self, daily_db: str) -> None:
        names = load_market_names(daily_db, "KOSDAQ")
        assert names == frozenset(_KOSDAQ_STOCKS)

    def test_missing_db_returns_empty_with_warning(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """존재하지 않는 일봉 DB → 전 종목 폴백 없이 빈 집합 + 경고."""
        with caplog.at_level(logging.WARNING, logger="my_chart.analysis.market_breadth"):
            names = load_market_names(str(tmp_path / "nope.db"), "KOSPI")
        assert names == frozenset()
        assert any(r.levelno >= logging.WARNING for r in caplog.records)

    def test_missing_stock_meta_table_returns_empty_with_warning(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """stock_meta 테이블이 없는 DB → 빈 집합 + 경고."""
        path = str(tmp_path / "daily_no_meta.db")
        _build_daily(path, with_meta=False)
        with caplog.at_level(logging.WARNING, logger="my_chart.analysis.market_breadth"):
            names = load_market_names(path, "KOSPI")
        assert names == frozenset()
        assert any(r.levelno >= logging.WARNING for r in caplog.records)

    def test_none_path_returns_empty(self) -> None:
        """일봉 DB 경로가 None → 빈 집합(경고)."""
        assert load_market_names(None, "KOSPI") == frozenset()


class TestComputeBreadthMarketFilter:
    """compute_breadth 가 market_names 로 시장별 종목만 센다(D1·D2)."""

    def test_kospi_counts_only_kospi_stocks(self, weekly_db: str, daily_db: str) -> None:
        """재현 시험: KOSPI·KOSDAQ 섞인 DB에서 KOSPI 종목(4개)만 센다.

        고치기 전: market_names 인자가 없어 TypeError 로 실패(RED).
        고친 후: total_stocks == 4, pct_above_sma50 == 75%.
        """
        names = load_market_names(daily_db, "KOSPI")
        result = compute_breadth(weekly_db, "KOSPI", _DATE, market_names=names)
        assert result.total_stocks == 4
        assert result.pct_above_sma50 == pytest.approx(75.0)
        assert result.pct_above_sma200 == pytest.approx(100.0)

    def test_kosdaq_differs_from_kospi(self, weekly_db: str, daily_db: str) -> None:
        """같은 함수로 KOSDAQ Breadth(D2) — KOSPI와 다른 값."""
        kospi = compute_breadth(
            weekly_db, "KOSPI", _DATE,
            market_names=load_market_names(daily_db, "KOSPI"),
        )
        kosdaq = compute_breadth(
            weekly_db, "KOSDAQ", _DATE,
            market_names=load_market_names(daily_db, "KOSDAQ"),
        )
        assert kosdaq.total_stocks == 6
        assert kosdaq.pct_above_sma50 == pytest.approx(2 / 6 * 100)
        assert kosdaq.pct_above_sma200 == pytest.approx(0.0)
        assert kosdaq.pct_above_sma50 != kospi.pct_above_sma50

    def test_none_names_counts_all_stocks(self, weekly_db: str) -> None:
        """market_names=None 은 필터 없음(레거시 계약) — 전 종목 10개."""
        result = compute_breadth(weekly_db, "KOSPI", _DATE)
        assert result.total_stocks == 10

    def test_empty_names_yields_empty_result(self, weekly_db: str) -> None:
        """빈 집합 → 0종목 빈 결과(전 종목 폴백 금지)."""
        result = compute_breadth(weekly_db, "KOSPI", _DATE, market_names=frozenset())
        assert result.total_stocks == 0
        assert result.pct_above_sma50 == 0.0
        assert result.pct_above_sma200 == 0.0


class TestComputeBreadthHistoryMarketFilter:
    """compute_breadth_history 도 market_names 를 적용한다."""

    def test_history_filtered_per_week(
        self, weekly_db_4weeks: str, daily_db: str
    ) -> None:
        kosdaq_names = load_market_names(daily_db, "KOSDAQ")
        results = compute_breadth_history(
            weekly_db_4weeks, "KOSDAQ", weeks=4, market_names=kosdaq_names
        )
        assert len(results) == 4
        assert all(r.total_stocks == 6 for r in results)
        assert all(r.pct_above_sma50 == pytest.approx(2 / 6 * 100) for r in results)

    def test_history_without_names_keeps_legacy_behavior(
        self, weekly_db_4weeks: str
    ) -> None:
        """market_names=None (기본) → 기존 계약 유지(전 종목)."""
        results = compute_breadth_history(weekly_db_4weeks, "KOSPI", weeks=4)
        assert all(r.total_stocks == 10 for r in results)
