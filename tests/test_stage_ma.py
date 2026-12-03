"""SPEC-STAGE-MA-001 — 30주선 Stage 분류 입력 모듈 시험.

AC-S30-001(격자 위치 16칸 기울기)·AC-S30-002(30주 분류 입력)·
AC-S30-005(결측 경로 분류 불가, NULL 기울기 접기 금지)·
AC-S30-008(날짜 단위 일괄 질의)을 대상으로 한다. 합성 주봉 DB 사용.
"""

from __future__ import annotations

import inspect
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from my_chart.analysis import stage_ma
from my_chart.analysis.stage_classifier import (
    _load_stocks_for_classification,
    classify_all,
    classify_stage,
    classify_stage_or_none,
    screen_stage2_entry,
)


# ---------------------------------------------------------------------------
# 합성 주봉 DB — 33열 저장 DDL + SMA30 열(운영 스키마)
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


# 20칸 격자: 연속 19주 + 2주 점프 1바. 기준일(idx19) − 112일이 idx4(2025-02-03)에
# 떨어지고, 위치 16칸 전(idx3)은 2025-01-27 — 위치 기준과 일수 기준이 갈린다.
def _grid_dates_20() -> list[str]:
    base = date(2025, 1, 6)  # 월요일
    dates = [(base + timedelta(days=7 * k)).isoformat() for k in range(19)]
    dates.append((base + timedelta(days=7 * 19 + 7)).isoformat())  # 2025-05-26
    return dates


def _grid_dates_10() -> list[str]:
    base = date(2025, 1, 6)
    return [(base + timedelta(days=7 * k)).isoformat() for k in range(10)]


def _row(
    name: str, date_str: str, *, close: float = 100.0, sma10: float | None = 95.0,
    sma30: float | None = 90.0, sma40: float = 88.0, trend4m: float | None = 0.01,
    chg_1m: float = 0.05, volume: float = 1_000_000.0, vol_sma10: float = 500_000.0,
) -> tuple:
    """34열 주봉 행 튜플(기존 시험의 32열 빌더와 같은 모양 + SMA30)."""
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


# 종목 정의 — 기준일(idx19) 행 값. ``prev_sma30`` 은 16칸 전(idx3) 행의 SMA30.
# 필러 날짜의 SMA30은 기준일 값을 그대로 쓴다(로더는 idx19·idx3 두 날짜만 읽는다).
STOCKS_20: dict[str, dict[str, Any]] = {
    # AC-S30-002 (A): 40주 → Stage 4, 30주 → Stage 2. 16칸 전 SMA30=76(idx3),
    # idx4=77 — 일수 기준이면 80/77−1 이 나와 RED 가 갈린다.
    "A": dict(close=90.0, sma10=100.0, sma40=110.0, trend4m=-0.02,
              sma30=80.0, prev_sma30=76.0, idx4_sma30=77.0),
    # (B): 양쪽 같은 Stage 2 Strong.
    "B": dict(close=120.0, sma10=110.0, sma40=105.0, trend4m=0.03,
              sma30=105.0, prev_sma30=102.0),
    # (C): 40주 → Stage 4 Late(Default), 30주 → Stage 3.
    "C": dict(close=100.0, sma10=95.0, sma40=120.0, trend4m=0.00,
              sma30=102.0, prev_sma30=101.0),
    # AC-S30-005 (가): 기준일 SMA30 NULL.
    "D": dict(close=100.0, sma10=95.0, sma40=88.0, trend4m=0.01, sma30=None),
    # (다): 16칸 전(idx3) 행 자체가 없다.
    "F": dict(close=100.0, sma10=95.0, sma40=88.0, trend4m=0.01, sma30=90.0,
              no_ref_row=True),
    # (라): 16칸 전 SMA30 NULL + SMA40_Trend_4M NULL. 40주에서는 기울기가 0.0 으로
    # 접혀 Stage 1, 30주에서는 분류 불가(비대칭 고정 — AC-S30-005). SMA10(115)>
    # SMA40(110) 으로 Stage 3(SMA50_declining)을 피해 Stage 1 로 떨어지게 한다.
    "G": dict(close=108.0, sma10=115.0, sma40=110.0, trend4m=None,
              sma30=102.0, prev_sma30=None),
    # (마): SMA10 NULL.
    "H": dict(close=100.0, sma10=None, sma40=88.0, trend4m=0.01, sma30=90.0),
    # AC-S30-002 골든크로스: SMA10>SMA30 이지만 SMA10<=SMA40 — 30주 후보만 등재.
    "I": dict(close=120.0, sma10=110.0, sma40=115.0, trend4m=0.03,
              sma30=100.0, prev_sma30=97.0),
}


def _make_db(
    tmp_path: Path, dates: list[str],
    stocks: dict[str, dict[str, Any]],
) -> str:
    db_path = str(tmp_path / "weekly.db")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(_WEEKLY_DDL_SMA30)
        conn.execute(_RS_DDL)
        ref_date = dates[-1]
        prev_date = dates[-17] if len(dates) >= 17 else None
        idx4_date = dates[-16] if len(dates) >= 16 else None
        for name, spec in stocks.items():
            for d in dates:
                if spec.get("no_ref_row") and d == prev_date:
                    continue  # (다) — 16칸 전 행 없음
                if d == ref_date:
                    sma30 = spec.get("sma30")
                elif d == prev_date:
                    sma30 = spec.get("prev_sma30", spec.get("sma30"))
                elif d == idx4_date:
                    sma30 = spec.get("idx4_sma30", spec.get("sma30"))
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


def _load(conn: sqlite3.Connection, db_path: str, date_str: str,
          ma_weeks: int) -> list[dict[str, Any]]:
    """로더 직접 호출 헬퍼 — grid_dates 를 격자 모듈로 계산해 넘긴다."""
    from my_chart.analysis.weekly_grid import compute_weekly_grid

    grid_dates = list(compute_weekly_grid(db_path, date_str).dates)
    return _load_stocks_for_classification(
        conn, date_str, ma_weeks=ma_weeks, grid_dates=grid_dates)


# ---------------------------------------------------------------------------
# AC-S30-001 — 기울기는 격자 위치 16칸 전
# ---------------------------------------------------------------------------

class TestSlopePrev16Grid:
    def test_slope_is_position_16_bars_not_112_days(
        self, tmp_path: Path,
    ) -> None:
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, {"A": STOCKS_20["A"]})
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks = _load(conn, db_path, ref, ma_weeks=30)
        finally:
            conn.close()
        by_name = {s["Name"]: s for s in stocks}
        slope = by_name["A"]["SMA40_slope"]
        # 위치 기준 16칸 전(idx3, SMA30=76): 80/76 − 1
        assert slope == pytest.approx(80.0 / 76.0 - 1.0)
        # 일수 기준(−112일 = idx4, SMA30=77)이 아니다.
        assert slope != pytest.approx(80.0 / 77.0 - 1.0)

    def test_prev_n_grid_date_returns_position_nth(
        self, tmp_path: Path,
    ) -> None:
        dates = _grid_dates_20()
        assert stage_ma.prev_n_grid_date(dates, dates[-1], 16) == dates[3]
        assert stage_ma.prev_n_grid_date(dates, dates[-1], 4) == dates[-5]
        # 인덱스가 음수가 되면 None
        assert stage_ma.prev_n_grid_date(dates, dates[2], 16) is None
        # 기준일이 격자에 없으면 None
        assert stage_ma.prev_n_grid_date(dates, "1999-01-01", 16) is None


# ---------------------------------------------------------------------------
# AC-S30-002 — 30주 분류는 SMA30·16칸 기울기를 읽는다
# ---------------------------------------------------------------------------

class TestMaWeeks30Classification:
    def test_ma40_keeps_original_stage(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, STOCKS_20)
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks = _load(conn, db_path, ref, ma_weeks=40)
        finally:
            conn.close()
        by_name = {s["Name"]: s for s in stocks}
        assert classify_stage(by_name["A"]).stage == 4

    def test_ma30_reads_sma30_and_16bar_slope(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, STOCKS_20)
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks = _load(conn, db_path, ref, ma_weeks=30)
        finally:
            conn.close()
        by_name = {s["Name"]: s for s in stocks}
        # (A): SMA30 자리 80, 기울기 +5.26% → Stage 2
        assert classify_stage(by_name["A"]).stage == 2
        # (C): SMA30 자리 102, 기울기 +0.99% → Stage 3 (40주는 Stage 4 Late)
        assert classify_stage(by_name["C"]).stage == 3

    def test_same_input_same_stage(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, STOCKS_20)
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks40 = _load(conn, db_path, ref, ma_weeks=40)
            stocks30 = _load(conn, db_path, ref, ma_weeks=30)
        finally:
            conn.close()
        b40 = classify_stage(next(s for s in stocks40 if s["Name"] == "B"))
        b30 = classify_stage(next(s for s in stocks30 if s["Name"] == "B"))
        assert b40.stage == b30.stage == 2
        assert b40.detail == b30.detail == "Stage 2 Strong"

    def test_classify_stage_signature_unchanged(self) -> None:
        params = list(inspect.signature(classify_stage).parameters)
        assert params == ["stock_row"]
        params_or_none = list(inspect.signature(classify_stage_or_none).parameters)
        assert params_or_none == ["stock_row"]

    def test_stage2_entry_golden_cross_uses_sma30(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, STOCKS_20)
        # 30주: SMA10(110) > SMA30(100) — 골든크로스 통과, 후보 등재.
        out30 = screen_stage2_entry(db_path, ref, ma_weeks=30)
        assert "I" in {r["name"] for r in out30}
        # 40주: SMA10(110) <= SMA40(115) — 골든크로스 실패, 후보 탈락.
        out40 = screen_stage2_entry(db_path, ref, ma_weeks=40)
        assert "I" not in {r["name"] for r in out40}

    def test_classifier_helpers_accept_ma_weeks_kwarg(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, {"B": STOCKS_20["B"]})
        names30 = [r.name for r in classify_all(db_path, ref, ma_weeks=30)]
        names40 = [r.name for r in classify_all(db_path, ref, ma_weeks=40)]
        assert names30 == names40 == ["B"]


# ---------------------------------------------------------------------------
# AC-S30-005 — 결측 경로는 분류 불가, NULL 기울기를 0으로 접지 않는다
# ---------------------------------------------------------------------------

class TestUnclassifiedPaths:
    def _classify_30(self, db_path: str, ref: str) -> dict[str, Any]:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks = _load(conn, db_path, ref, ma_weeks=30)
        finally:
            conn.close()
        return {s["Name"]: classify_stage_or_none(s) for s in stocks}

    def test_missing_sma30_is_unclassified(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        db_path = _make_db(tmp_path, dates, {"D": STOCKS_20["D"]})
        stage, detail = self._classify_30(db_path, dates[-1])["D"]
        assert stage is None and detail is None

    def test_missing_reference_row_is_unclassified(self, tmp_path: Path) -> None:
        # F 단독 DB 는 idx3 행 수 0 으로 격자 자체에서 배제되므로(CG-3), 모든
        # 날짜에 행이 있는 필러 종목을 두어 (다) 경로만 검사한다.
        dates = _grid_dates_20()
        stocks = {"F": STOCKS_20["F"],
                  "P": dict(close=100.0, sma10=95.0, sma40=88.0, trend4m=0.01,
                            sma30=90.0, prev_sma30=88.0)}
        db_path = _make_db(tmp_path, dates, stocks)
        stage, _ = self._classify_30(db_path, dates[-1])["F"]
        assert stage is None

    def test_reference_sma30_null_is_unclassified(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        db_path = _make_db(tmp_path, dates, {"G": STOCKS_20["G"]})
        stage, _ = self._classify_30(db_path, dates[-1])["G"]
        assert stage is None

    def test_missing_sma10_is_unclassified(self, tmp_path: Path) -> None:
        dates = _grid_dates_20()
        db_path = _make_db(tmp_path, dates, {"H": STOCKS_20["H"]})
        stage, _ = self._classify_30(db_path, dates[-1])["H"]
        assert stage is None

    def test_short_grid_no_reference_bar(self, tmp_path: Path) -> None:
        # (나) — 기준일 격자 인덱스 < 16: 16칸 전 날짜 자체가 없다.
        dates = _grid_dates_10()
        db_path = _make_db(tmp_path, dates, {"A": STOCKS_20["A"]})
        assert self._classify_30(db_path, dates[-1])["A"][0] is None

    def test_null_slope_is_not_collapsed_to_zero(self, tmp_path: Path) -> None:
        # (라) 비대칭 고정 — 같은 종목 G: 40주는 기울기 NULL을 0.0으로 접어
        # Stage 1, 30주는 분류 불가다(0이나 Stage 1로 접히지 않는다).
        dates = _grid_dates_20()
        ref = dates[-1]
        db_path = _make_db(tmp_path, dates, {"G": STOCKS_20["G"]})
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            stocks40 = _load(conn, db_path, ref, ma_weeks=40)
            stocks30 = _load(conn, db_path, ref, ma_weeks=30)
        finally:
            conn.close()
        assert classify_stage(next(s for s in stocks40 if s["Name"] == "G")).stage == 1
        stage30, _ = classify_stage_or_none(
            next(s for s in stocks30 if s["Name"] == "G"))
        assert stage30 is None

    def test_reason_codes_distinguish_paths(self, tmp_path: Path) -> None:
        # t49 응답 사유는 1값("insufficient_history")이므로 경로 구분은
        # 엔진 사유 코드(stage_ma.load_sma30_classification_inputs)로 단언한다.
        dates = _grid_dates_20()
        db_path = _make_db(tmp_path, dates, STOCKS_20)
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            _stocks, reasons = stage_ma.load_sma30_classification_inputs(
                conn, dates[-1], _grid_dates_20())
        finally:
            conn.close()
        assert reasons["D"] == "missing_sma30"
        assert reasons["F"] == "missing_reference_bar"
        assert reasons["G"] == "reference_sma30_null"
        assert reasons["H"] == "missing_sma10"
        # 분류 가능 종목은 사유가 없다.
        assert "A" not in reasons and "B" not in reasons and "C" not in reasons

    def test_reason_code_no_reference_bar(self, tmp_path: Path) -> None:
        dates = _grid_dates_10()
        db_path = _make_db(tmp_path, dates, {"A": STOCKS_20["A"]})
        conn = sqlite3.connect(db_path, check_same_thread=False)
        try:
            _stocks, reasons = stage_ma.load_sma30_classification_inputs(
                conn, dates[-1], dates)
        finally:
            conn.close()
        assert reasons["A"] == "no_reference_bar"


# ---------------------------------------------------------------------------
# AC-S30-008 — 질의는 날짜 단위 일괄, 종목 수 무관
# ---------------------------------------------------------------------------

class _CountingConn:
    """``execute`` 를 호출자 모듈 이름과 함께 기록하는 얇은 프록시.

    (backend/tests/test_price_badges_api.py 의 _CountingConn 방식 복사 —
    다른 시험 파일의 비공개 헬퍼를 import 하지 않는다.)
    """

    def __init__(self, conn: Any, path: str, log: list[tuple[str, str]]) -> None:
        self._conn = conn
        self._path = path
        self._log = log

    def execute(self, sql: Any, *args: Any, **kwargs: Any) -> Any:
        mod = sys._getframe(1).f_globals.get("__name__", "")
        self._log.append((mod, self._path))
        return self._conn.execute(sql, *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._conn, name)


class TestQueryCountBatched:
    def test_query_count_independent_of_stock_count(self, tmp_path: Path) -> None:
        from my_chart.analysis.weekly_grid import compute_weekly_grid

        dates = _grid_dates_20()
        ref = dates[-1]

        def count_for(n_stocks: int) -> int:
            stocks = {
                f"S{i}": dict(close=100.0, sma10=95.0, sma40=88.0,
                              trend4m=0.01, sma30=90.0, prev_sma30=88.0)
                for i in range(n_stocks)
            }
            sub = tmp_path / f"n{n_stocks}"
            sub.mkdir(parents=True, exist_ok=True)
            db_path = _make_db(sub, dates, stocks)
            grid_dates = list(compute_weekly_grid(db_path, ref).dates)
            log: list[tuple[str, str]] = []
            real_conn = sqlite3.connect(db_path, check_same_thread=False)
            counting = _CountingConn(real_conn, db_path, log)
            try:
                _load_stocks_for_classification(
                    counting, ref, ma_weeks=30, grid_dates=grid_dates)
            finally:
                real_conn.close()
            return len(log)

        small = count_for(5)
        large = count_for(50)
        assert small == large  # 종목 수와 무관
        assert small <= 3
