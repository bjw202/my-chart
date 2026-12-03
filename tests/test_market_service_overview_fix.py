"""t53 — 시장 개요 서비스의 Breadth 시장 분리·지수 기울기 입력 시험.

D1: KOSPI Breadth·이력이 KOSPI 종목만 센다(일봉 DB stock_meta 기준).
D2: breadth.kosdaq 도 같은 함수로 채운다.
D3: sma200_slope 는 저장 비율 SMA40_Trend_4M 그대로, sma50_slope 는
    정규 주간 격자 4바 전 SMA10 대비 비율이다.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from backend.services.market_service import (
    _load_index_data,
    get_market_overview,
)

_DATES = [
    "2023-12-08", "2023-12-15", "2023-12-22", "2023-12-29", "2024-01-05",
]
_REF_DATE_4BARS = "2023-12-08"  # 2024-01-05 기준 격자 4바 전
_TREND_4M_LATEST = 0.05  # 최신 KOSPI SMA40_Trend_4M (이미 비율)
_SMA10_LATEST = 100.0
_SMA10_4BARS_AGO = 92.0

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

_META_DDL = "CREATE TABLE IF NOT EXISTS stock_meta (code TEXT PRIMARY KEY, name TEXT, market TEXT)"


def _row(name: str, date: str, *, sma10: float, sma40: float,
         trend_4m: float = 0.04, close: float = 100.0) -> tuple:
    return (
        name, date,
        close * 0.99, close * 1.01, close * 0.98, close,
        1_000_000.0, 800_000.0,
        0.01, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 95.0, sma40,
        0.03, 0.035, 0.04, trend_4m,
        close * 1.05, 120.0, 70.0, close - 70.0,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _build_weekly(path: str) -> None:
    conn = sqlite3.connect(path)
    conn.execute(_WEEKLY_DDL)
    for i, d in enumerate(_DATES):
        # KOSPI 지수: SMA10 92→100 (주간 +2), SMA40_Trend_4M 최신 0.05
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            _row("KOSPI", d, sma10=92.0 + 2 * i,
                 sma40=200.0 + i, trend_4m=_TREND_4M_LATEST if d == _DATES[-1] else 0.04,
                 close=2500.0),
        )
        # KOSPI 종목 2: 삼성전자 위, SK하이닉스 아래 → 50%
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            _row("삼성전자", d, sma10=90.0, sma40=80.0, close=100.0),
        )
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            _row("SK하이닉스", d, sma10=90.0, sma40=85.0, close=80.0),
        )
        # KOSDAQ 종목 2: 둘 다 위 → 100%
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            _row("카카오", d, sma10=50.0, sma40=45.0, close=60.0),
        )
        conn.execute(
            "INSERT OR REPLACE INTO stock_prices VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            _row("셀트리온", d, sma10=35.0, sma40=30.0, close=40.0),
        )
    conn.commit()
    conn.close()


def _build_daily(path: str, *, with_meta: bool = True) -> None:
    conn = sqlite3.connect(path)
    if with_meta:
        conn.execute(_META_DDL)
        conn.executemany(
            "INSERT OR REPLACE INTO stock_meta VALUES (?,?,?)",
            [
                ("005930", "삼성전자", "KOSPI"),
                ("000660", "SK하이닉스", "KOSPI"),
                ("035720", "카카오", "KOSDAQ"),
                ("207940", "셀트리온", "KOSDAQ"),
            ],
        )
    else:
        conn.execute("CREATE TABLE IF NOT EXISTS stock_prices (Name TEXT, Date TEXT)")
    conn.commit()
    conn.close()


@pytest.fixture
def weekly_db(tmp_path: Path) -> str:
    path = str(tmp_path / "weekly.db")
    _build_weekly(path)
    return path


@pytest.fixture
def daily_db(tmp_path: Path) -> str:
    path = str(tmp_path / "daily.db")
    _build_daily(path)
    return path


@pytest.fixture
def daily_db_no_meta(tmp_path: Path) -> str:
    path = str(tmp_path / "daily_no_meta.db")
    _build_daily(path, with_meta=False)
    return path


class TestOverviewBreadthByMarket:
    """D1·D2 — /api/market/overview 의 breadth 가 시장별로 채워진다."""

    def test_kosdaq_breadth_filled_and_differs(
        self, weekly_db: str, daily_db: str
    ) -> None:
        resp = get_market_overview(weekly_db, daily_db_path=daily_db)
        assert resp.breadth.kosdaq is not None
        assert resp.breadth.kospi.pct_above_sma50 == pytest.approx(50.0)
        assert resp.breadth.kosdaq.pct_above_sma50 == pytest.approx(100.0)
        assert resp.breadth.kospi.pct_above_sma50 != resp.breadth.kosdaq.pct_above_sma50

    def test_history_uses_kospi_only(
        self, weekly_db: str, daily_db: str
    ) -> None:
        """52주 이력도 KOSPI 종목 기준(D1) — 전 종목이면 75%로 왜곡된다."""
        resp = get_market_overview(weekly_db, daily_db_path=daily_db)
        assert len(resp.breadth_history) == len(_DATES)
        assert all(h.pct_above_sma50 == pytest.approx(50.0) for h in resp.breadth_history)

    def test_missing_stock_meta_falls_back_to_empty_not_all_stocks(
        self, weekly_db: str, daily_db_no_meta: str
    ) -> None:
        """일봉 DB에 stock_meta 가 없으면 전 종목 폴백 없이 빈 결과(D1 계약).

        kosdaq 은 None(결측), kospi 는 0종목 기준 빈 값이고 조용한 전 종목
        집계(50%/75% 같은 값)로 돌아가지 않는다.
        """
        resp = get_market_overview(weekly_db, daily_db_path=daily_db_no_meta)
        assert resp.breadth.kosdaq is None
        assert resp.breadth.kospi.pct_above_sma50 == 0.0
        assert resp.breadth.kospi.pct_above_sma200 == 0.0


class TestIndexSlopes:
    """D3 — 지수 기울기 입력 바로잡기."""

    def test_sma200_slope_is_stored_trend_ratio(
        self, weekly_db: str, daily_db: str
    ) -> None:
        """sma200_slope 는 저장 비율 SMA40_Trend_4M 을 그대로 쓴다(종목 Stage와 동일)."""
        resp = get_market_overview(weekly_db, daily_db_path=daily_db)
        assert resp.kospi.sma200_slope == pytest.approx(_TREND_4M_LATEST)

    def test_sma50_slope_is_sma10_vs_4_bars_ago(
        self, weekly_db: str, daily_db: str
    ) -> None:
        """sma50_slope = (SMA10_now - SMA10_4바전) / SMA10_4바전."""
        resp = get_market_overview(weekly_db, daily_db_path=daily_db)
        expected = (_SMA10_LATEST - _SMA10_4BARS_AGO) / _SMA10_4BARS_AGO
        assert resp.kospi.sma50_slope == pytest.approx(expected, abs=1e-3)

    def test_load_index_data_unit(self, weekly_db: str) -> None:
        """_load_index_data 단위: ref 날짜 유무에 따른 결측 계약."""
        idx = _load_index_data(weekly_db, "KOSPI", _DATES[-1],
                               sma10_ref_date=_REF_DATE_4BARS)
        assert idx.sma200_slope == pytest.approx(_TREND_4M_LATEST)
        assert idx.sma50_slope == pytest.approx(
            (_SMA10_LATEST - _SMA10_4BARS_AGO) / _SMA10_4BARS_AGO, abs=1e-3)

        # ref 날짜가 없으면(이력 부족) sma50_slope 는 결측(None)이고
        # sma200_slope 는 저장 비율이라 여전히 채워진다.
        idx_no_ref = _load_index_data(weekly_db, "KOSPI", _DATES[-1],
                                      sma10_ref_date=None)
        assert idx_no_ref.sma50_slope is None
        assert idx_no_ref.sma200_slope == pytest.approx(_TREND_4M_LATEST)
