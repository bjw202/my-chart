"""SPEC-STAGE-EARLY-SLOPE-001 — 경로 시험 (AC-ESL-006·007·012).

30주·40주가 같은 문턱을 지나는지(AC-006), 진입 후보에서 Rebound 가 빠지는지(AC-007),
40주 NULL 기울기 접힘 비대칭이 이 SPEC 의 변경으로 흔들리지 않는지(AC-012)를
합성 주봉 DB 로 검증한다. DB 빌더는 ``tests/test_stage_ma.py`` 방식(34열 + SMA30 열,
20칸 격자)을 따른다.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from my_chart.analysis.stage_classifier import (
    _load_stocks_for_classification,
    classify_all,
    classify_stage_or_none,
    screen_stage2_entry,
)


# ---------------------------------------------------------------------------
# 합성 주봉 DB — tests/test_stage_ma.py 방식 (34열 + SMA30)
# ---------------------------------------------------------------------------

_WEEKLY_DDL_SMA30 = """
CREATE TABLE IF NOT EXISTS stock_prices (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    Open REAL, High REAL, Low REAL, Close REAL,
    Volume REAL, VolumeSMA10 REAL,
    CHG_1W REAL, CHG_1M REAL, CHG_2M REAL, CHG_3M REAL,
    CHG_6M REAL, CHG_9M REAL, CHG_12M REAL,
    SMA10 REAL, SMA20 REAL, SMA30 REAL, SMA40 REAL,
    SMA40_Trend_1M REAL, SMA40_Trend_2M REAL,
    SMA40_Trend_3M REAL, SMA40_Trend_4M REAL,
    MAX10 REAL, MAX52 REAL, min52 REAL, Close_52min REAL,
    RS_1M REAL, RS_2M REAL, RS_3M REAL,
    RS_6M REAL, RS_9M REAL, RS_12M REAL, RS_Line REAL,
    PRIMARY KEY (Name, Date)
)
"""

_RS_DDL = """
CREATE TABLE IF NOT EXISTS relative_strength (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    RS_12M_Rating REAL,
    RS_1M_Rating REAL,
    PRIMARY KEY (Name, Date)
)
"""


def _grid_dates_20() -> list[str]:
    base = date(2025, 1, 6)  # 월요일
    dates = [(base + timedelta(days=7 * k)).isoformat() for k in range(19)]
    dates.append((base + timedelta(days=7 * 19 + 7)).isoformat())
    return dates


def _row(
    name: str, date_str: str, *, close: float = 100.0, sma10: float | None = 95.0,
    sma30: float | None = 90.0, sma40: float = 88.0, trend4m: float | None = 0.01,
    chg_1m: float = 0.05, volume: float = 1_000_000.0, vol_sma10: float = 500_000.0,
) -> tuple:
    """34열 주봉 행 튜플(tests/test_stage_ma.py 의 빌더와 같은 모양)."""
    return (
        name, date_str,
        close * 0.99, close * 1.01, close * 0.98, close,
        volume, vol_sma10,
        0.02, chg_1m, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma30, sma40,
        trend4m, sma40 * 0.98, sma40 * 0.97, trend4m,  # SMA40_Trend 1M..4M
        close * 1.05, close * 1.2, close * 0.7, close - close * 0.7,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _make_db(
    tmp_path: Path, dates: list[str],
    stocks: dict[str, dict[str, Any]],
) -> str:
    db_path = str(tmp_path / "weekly_early_slope.db")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(_WEEKLY_DDL_SMA30)
        conn.execute(_RS_DDL)
        ref_date = dates[-1]
        prev_date = dates[-17] if len(dates) >= 17 else None
        for name, spec in stocks.items():
            for d in dates:
                if spec.get("no_ref_row") and d == prev_date:
                    continue
                if d == ref_date:
                    sma30 = spec.get("sma30")
                elif d == prev_date:
                    sma30 = spec.get("prev_sma30", spec.get("sma30"))
                else:
                    sma30 = spec.get("sma30")
                ph = ",".join(["?"] * 34)
                conn.execute(
                    f"INSERT OR REPLACE INTO stock_prices VALUES ({ph})",
                    _row(
                        name, d, close=spec.get("close", 100.0),
                        sma10=spec.get("sma10", 95.0), sma30=sma30,
                        sma40=spec.get("sma40", 88.0),
                        trend4m=spec.get("trend4m", 0.01),
                        chg_1m=spec.get("chg_1m", 0.05),
                        volume=spec.get("volume", 1_000_000.0),
                        vol_sma10=spec.get("vol_sma10", 500_000.0),
                    ),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO relative_strength VALUES (?,?,?,?)",
                    (name, d, 75.0, 70.0),
                )
        conn.commit()
    finally:
        conn.close()
    return db_path


# ---------------------------------------------------------------------------
# AC-ESL-006 — 30주·40주가 같은 문턱을 지난다
# ---------------------------------------------------------------------------


class TestSameThresholdBothMaWeeks:
    def test_rebound_on_both_40w_and_30w_paths(self, tmp_path: Path) -> None:
        """AC-ESL-006: 같은 종목이 40주(SMA40_Trend_4M=-0.21)와 30주(16칸 전 SMA30
        대비 -0.21) 양쪽에서 close > 장기선·Close < SMA10 이면 양쪽 모두
        Stage 4 Rebound 다 — 두 경로가 같은 classify_stage 를 지난다.
        """
        dates = _grid_dates_20()
        ref = dates[-1]
        # close=100 < sma10=110 → 우선순위 2 미충족(양쪽 공통).
        # 40주: SMA40=80 위(close>80), 기울기 -0.21 → Rebound.
        # 30주: SMA30=79 위(close>79), 16칸 전 100 → (79-100)/100 = -0.21 → Rebound.
        spec = dict(close=100.0, sma10=110.0, sma40=80.0, trend4m=-0.21,
                    sma30=79.0, prev_sma30=100.0)
        db_path = _make_db(tmp_path, dates, {"R": spec})

        res40 = classify_all(db_path, ref)
        res30 = classify_all(db_path, ref, ma_weeks=30)
        r40 = next(r for r in res40 if r.name == "R")
        r30 = next(r for r in res30 if r.name == "R")
        assert (r40.stage, r40.detail) == (4, "Stage 4 Rebound")
        assert (r30.stage, r30.detail) == (4, "Stage 4 Rebound")


# ---------------------------------------------------------------------------
# AC-ESL-007 — 진입 후보에서 Rebound 제외
# ---------------------------------------------------------------------------


class TestEntryScreenExcludesRebound:
    def test_rebound_stock_not_in_entry_candidates(self, tmp_path: Path) -> None:
        """AC-ESL-007: 기울기 -0.21 종목(X)은 Rebound 로 분류되어 후보에서 빠지고,
        -0.07 종목(Y)은 Early 로 남아 후보에 있다. 둘 다 6조건(거래량·RS·CHG_1M)은
        충족한다 — 조건 1(stage==2)에서만 갈린다.
        """
        dates = _grid_dates_20()
        ref = dates[-1]
        # 둘 다 Close > SMA10 > SMA40, volume 2배, RS 75, CHG_1M > 0.
        # 기울기 |·| > 2% → 우선순위 3·1 스킵, ≤ 0.5% 아님 → 우선순위 2 스킵 → 기본 분기.
        specs = {
            "X가파름": dict(close=100.0, sma10=90.0, sma40=80.0, trend4m=-0.21),
            "Y완만": dict(close=100.0, sma10=90.0, sma40=80.0, trend4m=-0.07),
        }
        db_path = _make_db(tmp_path, dates, specs)

        cands = screen_stage2_entry(db_path, ref)
        names = {c["name"] for c in cands}
        assert "Y완만" in names
        assert "X가파름" not in names


# ---------------------------------------------------------------------------
# AC-ESL-012 — 기울기 0·NULL 접힘 불변 (결정 D5)
# ---------------------------------------------------------------------------


class TestNullSlopeFoldAsymmetryUnchanged:
    def test_40w_loader_folds_null_slope_and_30w_keeps_none(
        self, tmp_path: Path,
    ) -> None:
        """AC-ESL-012(t58 수정): 40주·30주 로더 모두 NULL 기울기를 그대로 유지해
        classify_stage_or_none 이 (None, None) 이다. t58 이전에는 40주만 0.0 으로
        접는 비대칭이 있었다 — 사용자 결정(2026-12-04 D1)으로 30주와 같은 규칙으로
        통일됐고, 두 로더가 같은 None 을 넘긴다.
        """
        dates = _grid_dates_20()
        ref = dates[-1]
        # SMA40_Trend_4M NULL + 16칸 전 SMA30 NULL → 40주·30주 모두 None 유지.
        spec = dict(close=108.0, sma10=115.0, sma40=110.0, trend4m=None,
                    sma30=102.0, prev_sma30=None)
        db_path = _make_db(tmp_path, dates, {"G": spec})

        grid = dates
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks40 = _load_stocks_for_classification(conn, ref)
            stocks30 = _load_stocks_for_classification(
                conn, ref, ma_weeks=30, grid_dates=grid)
        finally:
            conn.close()

        row40 = next(s for s in stocks40 if s["Name"] == "G")
        assert row40["SMA40_slope"] is None  # 40주 NULL 유지(t58 — 0 접기 폐기)

        row30 = next(s for s in stocks30 if s["Name"] == "G")
        assert row30["SMA40_slope"] is None  # 30주 접지 않음(불변)
        assert classify_stage_or_none(row30) == (None, None)
        # t58 — 40주도 같은 규칙: NULL 기울기는 분류 불가다.
        assert classify_stage_or_none(row40) == (None, None)
