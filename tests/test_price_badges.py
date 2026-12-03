# coding: utf-8
"""SPEC-PRICE-BADGES-001 단위 테스트 (M3) — AC-PBG-003·004·005·007·008·009·010.

손 계산 픽스처·경계값·결측 이유 코드. API 배선 테스트는
``backend/tests/test_price_badges_api.py`` 소관이다.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

import pytest

from my_chart.analysis.price_badges import (
    CHG_3M_THRESHOLD_PCT,
    DEV_FROM_SMA10_THRESHOLD_PCT,
    FROM_SMA50_THRESHOLD_PCT,
    REASON_DAILY_DB_UNAVAILABLE,
    REASON_DAILY_ROW_MISSING,
    REASON_FROM_SMA50_NULL,
    REASON_INSUFFICIENT_HISTORY,
    REASON_MISSING_4BAR_VALUE,
    REASON_MISSING_REFERENCE_BAR,
    REASON_NO_EVALUABLE_COMPONENTS,
    REASON_WEEKLY_SMA30_UNAVAILABLE,
    compute_price_badges,
    deviation_pct,
    overheat_level,
    prev4_grid_date,
    sma30_position,
    sma30_slope_4w_pct,
    slope_state,
)

THRESHOLDS = (FROM_SMA50_THRESHOLD_PCT, DEV_FROM_SMA10_THRESHOLD_PCT,
              CHG_3M_THRESHOLD_PCT)


# ---------------------------------------------------------------------------
# AC-PBG-003 — 30주선 위치 3상태 (같음은 아래로 합치지 않는다)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "close, sma30, want_position, want_dist",
    [
        (105.0, 100.0, "above", 5.0),
        (100.0, 100.0, "equal", 0.0),
        (95.0, 100.0, "below", -5.0),
    ],
)
def test_sma30_position_three_states(close, sma30, want_position, want_dist) -> None:
    position, dist = sma30_position(close, sma30)
    assert position == want_position
    assert dist == pytest.approx(want_dist)


def test_sma30_position_reversal_guard_gt_to_gte() -> None:
    """대조 단언용 경계 — (100, 100) 은 above 가 아니어야 한다(>` → `>=` 되돌림 RED)."""
    position, _dist = sma30_position(100.0, 100.0)
    assert position == "equal"
    assert position != "above"


# ---------------------------------------------------------------------------
# AC-PBG-004 — 4주 기울기 3상태와 ±1% 경계 포함(D6)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "prev, now, want_state, want_pct",
    [
        (100.0, 101.0, "rising", 1.0),      # 경계 포함(≥+1%)
        (100.0, 99.0, "falling", -1.0),     # 경계 포함(≤-1%)
        (100.0, 100.99, "flat", 0.99),
        (100.0, 99.01, "flat", -0.99),
        (100.0, 100.0, "flat", 0.0),
    ],
)
def test_sma30_slope_state_boundary(prev, now, want_state, want_pct) -> None:
    pct = sma30_slope_4w_pct(now, prev)
    assert pct == pytest.approx(want_pct)
    assert slope_state(pct) == want_state


def test_slope_state_reversal_guard_inclusive_boundary() -> None:
    """대조 단언용 — 경계 +1.0 은 rising 이고 0.99 는 flat 이다(`>=`→`>` 되돌림 RED)."""
    assert slope_state(1.0) == "rising"
    assert slope_state(0.99) == "flat"
    assert slope_state(-1.0) == "falling"
    assert slope_state(-0.99) == "flat"


# ---------------------------------------------------------------------------
# AC-PBG-005 — 4칸 규칙과 부분 주/완성 주
# ---------------------------------------------------------------------------

_WEEKLY_COLS = (
    "Name TEXT, Date TEXT, Close REAL, SMA10 REAL, SMA20 REAL, SMA40 REAL, "
    "SMA40_Trend_1M REAL"
)


def _fridays(n: int) -> list[date]:
    out: list[date] = []
    d = date(2024, 1, 5)
    while len(out) < n:
        out.append(d)
        d = date.fromordinal(d.toordinal() + 7)
    return out


def _build_weekly_db(
    path: Path, bars: list[tuple[str, str, float, float]],
) -> None:
    """bars: (Name, Date, SMA40, SMA40_Trend_1M) — 한 종목 WEEKLY."""
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(f"CREATE TABLE stock_prices ({_WEEKLY_COLS})")
        conn.executemany(
            "INSERT INTO stock_prices VALUES (?, ?, 100.0, 99.0, 98.0, ?, ?)", bars)
        conn.commit()
    finally:
        conn.close()


def _sma40_series(n: int) -> list[float]:
    """손으로 정한 SMA40 수열 — 저장 열과 무관한 독립 근거."""
    return [100.0 + i * 2.0 for i in range(n)]


def test_four_bar_offset_complete_week(tmp_path: Path) -> None:
    """(나) 최신 주가 완성된 격자 — 4칸 전 막대 규칙이 저장 SMA40_Trend_1M 과 같다."""
    fridays = _fridays(8)
    sma40 = _sma40_series(8)
    bars = []
    for i, f in enumerate(fridays):
        trend = (sma40[i] / sma40[i - 4] - 1.0) if i >= 4 else None
        bars.append(("WEEKLY", f.isoformat(), sma40[i], trend))
    db = tmp_path / "weekly-complete.db"
    _build_weekly_db(db, bars)

    grid_dates = [f.isoformat() for f in fridays]
    ref = grid_dates[-1]
    prev4 = prev4_grid_date(grid_dates, ref)
    assert prev4 == grid_dates[-5]

    conn = sqlite3.connect(str(db))
    try:
        v_now = conn.execute(
            "SELECT SMA40 FROM stock_prices WHERE Date=?", (ref,)).fetchone()[0]
        v_prev = conn.execute(
            "SELECT SMA40 FROM stock_prices WHERE Date=?", (prev4,)).fetchone()[0]
        stored = conn.execute(
            "SELECT SMA40_Trend_1M FROM stock_prices WHERE Date=?", (ref,)).fetchone()[0]
    finally:
        conn.close()
    pct = sma30_slope_4w_pct(v_now, v_prev)
    assert pct is not None
    assert pct / 100.0 == pytest.approx(stored, abs=1e-12)


def test_four_bar_offset_partial_week(tmp_path: Path) -> None:
    """(가) 미완성 최신 주 — 같은 4칸 규칙이고 일수 anchor(28) 와는 다르다(B3)."""
    fridays = _fridays(8)
    monday = date.fromordinal(fridays[-1].toordinal() + 3)  # 다음 주 월요일(부분 주)
    dates = [f.isoformat() for f in fridays] + [monday.isoformat()]
    sma40 = _sma40_series(9)
    bars = []
    for i, d in enumerate(dates):
        trend = (sma40[i] / sma40[i - 4] - 1.0) if i >= 4 else None
        bars.append(("WEEKLY", d, sma40[i], trend))
    db = tmp_path / "weekly-partial.db"
    _build_weekly_db(db, bars)

    ref = monday.isoformat()
    prev4 = prev4_grid_date(dates, ref)
    # 4칸 전은 격자 위치 기준 F5(최신 월요일에서 4칸)다.
    assert prev4 == fridays[4].isoformat()
    # 일수 anchor(…,28) 는 F4 를 가리킨다 — 규칙이 서로 다름을 관측한다.
    from my_chart.analysis.weekly_grid import anchor, compute_weekly_grid

    grid = compute_weekly_grid(str(db), ref)
    anchor_bar = anchor(grid, ref, 28)
    assert anchor_bar is not None
    assert anchor_bar.date == fridays[3].isoformat()
    assert anchor_bar.date != prev4

    conn = sqlite3.connect(str(db))
    try:
        v_now = conn.execute(
            "SELECT SMA40 FROM stock_prices WHERE Date=?", (ref,)).fetchone()[0]
        v_prev = conn.execute(
            "SELECT SMA40 FROM stock_prices WHERE Date=?", (prev4,)).fetchone()[0]
        stored = conn.execute(
            "SELECT SMA40_Trend_1M FROM stock_prices WHERE Date=?", (ref,)).fetchone()[0]
    finally:
        conn.close()
    pct = sma30_slope_4w_pct(v_now, v_prev)
    assert pct is not None
    assert pct / 100.0 == pytest.approx(stored, abs=1e-12)


def test_four_bar_offset_reversal_guard_five_bar(tmp_path: Path) -> None:
    """대조 단언용 — 4칸 전은 F5 다. 5칸(=F4)을 택하면 저장 열과 어긋난다(RED 근거)."""
    fridays = _fridays(8)
    monday = date.fromordinal(fridays[-1].toordinal() + 3)
    dates = [f.isoformat() for f in fridays] + [monday.isoformat()]
    prev4 = prev4_grid_date(dates, monday.isoformat())
    assert prev4 == fridays[4].isoformat()
    assert prev4 != fridays[3].isoformat()


def test_prev4_grid_date_missing_reference_bar() -> None:
    """(다) 4칸 전 격자 막대가 없으면 None — 결측 경로(휴장 결주·이력 부족)."""
    dates = ["2024-01-05", "2024-01-12", "2024-01-19"]
    assert prev4_grid_date(dates, dates[-1]) is None
    assert prev4_grid_date(dates, "1999-01-01") is None  # 기준일이 격자에 없음


# ---------------------------------------------------------------------------
# AC-PBG-007 — 결측 3상태와 이유 코드 4종 구분 (compute_price_badges 경유)
# ---------------------------------------------------------------------------

def _badge_cols(with_sma30: bool) -> str:
    cols = "Name TEXT, Date TEXT, Close REAL, SMA10 REAL, SMA40 REAL"
    return cols + (", SMA30 REAL" if with_sma30 else "")


def _write_weekly(path: Path, with_sma30: bool, rows: list[tuple]) -> None:
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(f"CREATE TABLE stock_prices ({_badge_cols(with_sma30)})")
        conn.executemany(
            f"INSERT INTO stock_prices VALUES ({'?, ' * 4}?" +
            (", ?" if with_sma30 else "") + ")",
            [r if with_sma30 else r[:5] for r in rows])
        conn.commit()
    finally:
        conn.close()


def _row(name: str, d: str, close: float, sma10: float, sma40: float,
         sma30: float | None = 100.0) -> tuple:
    return (name, d, close, sma10, sma40, sma30)


def test_missing_cases_distinct_reasons(tmp_path: Path) -> None:
    """(가) NULL·(나) 4칸 전 NULL·(다) 격자 막대 없음·(라) 열 없음 — 이유 4종 상이."""
    d1, d2, d3, d4, d5 = (f"2024-01-0{i}" for i in (5, 6, 7, 8, 9))
    # ISO 주가 아닌 날짜라도 격자 날짜 목록은 직접 주입하므로 무방하다.
    grid = [d1, d2, d3, d4, d5]

    # (가) SMA30 NULL 신규 상장
    db_a = tmp_path / "a.db"
    _write_weekly(db_a, True, [_row("가", d5, 110.0, 100.0, 95.0, None)])
    # (나) 4칸 전 막대 SMA30 NULL
    db_b = tmp_path / "b.db"
    _write_weekly(db_b, True, [
        _row("나", d1, 100.0, 100.0, 95.0, None),
        _row("나", d5, 110.0, 100.0, 95.0, 101.0),
    ])
    # (다) 격자에 4칸 전이 없음(3바 격자)
    grid_short = [d1, d2, d3]
    db_c = tmp_path / "c.db"
    _write_weekly(db_c, True, [_row("다", d3, 110.0, 100.0, 95.0, 101.0)])
    # (라) SMA30 열이 없는 테이블 정의
    db_d = tmp_path / "d.db"
    _write_weekly(db_d, False, [_row("라", d5, 110.0, 100.0, 95.0)])

    rows = [{"Name": "가", "Close": 110.0, "SMA10": 100.0, "SMA40": 95.0,
             "SMA40_slope": 0.01}]

    res_a = compute_price_badges(rows, str(db_a), grid, d5, None)
    res_b = compute_price_badges(
        [{"Name": "나", "Close": 110.0, "SMA10": 100.0, "SMA40": 95.0,
          "SMA40_slope": 0.01}], str(db_b), grid, d5, None)
    res_c = compute_price_badges(
        [{"Name": "다", "Close": 110.0, "SMA10": 100.0, "SMA40": 95.0,
          "SMA40_slope": 0.01}], str(db_c), grid_short, d3, None)
    res_d = compute_price_badges(
        [{"Name": "라", "Close": 110.0, "SMA10": 100.0, "SMA40": 95.0,
          "SMA40_slope": 0.01}], str(db_d), grid, d5, None)

    assert res_a["가"]["weekly30"]["position"]["reason"] == REASON_INSUFFICIENT_HISTORY
    assert res_b["나"]["weekly30"]["sma30_slope_4w_pct"]["reason"] == REASON_MISSING_4BAR_VALUE
    assert res_c["다"]["weekly30"]["sma30_slope_4w_pct"]["reason"] == REASON_MISSING_REFERENCE_BAR
    assert res_d["라"]["weekly30"]["position"]["reason"] == REASON_WEEKLY_SMA30_UNAVAILABLE

    # 이유 코드 4종이 서로 다르다(집합 크기).
    reasons = {
        REASON_INSUFFICIENT_HISTORY, REASON_MISSING_4BAR_VALUE,
        REASON_MISSING_REFERENCE_BAR, REASON_WEEKLY_SMA30_UNAVAILABLE,
    }
    assert len(reasons) == 4

    # 조용한 채움 금지 — 결측인 성분은 None 이고 숫자 0·"보합"이 아니다.
    assert res_a["가"]["weekly30"]["position"]["value"] is None
    assert res_a["가"]["weekly30"]["slope_state"]["value"] is None
    assert res_a["가"]["weekly30"]["dist_from_sma30_pct"]["value"] is None
    # (다)(라)에서도 다른 성분·기존 필드는 정상 — 판정 근거는 산출된다.
    assert res_c["다"]["stage_basis"]["close"]["value"] == 110.0
    assert res_d["라"]["overheat"]["dev_from_sma10_pct"]["value"] is not None


# ---------------------------------------------------------------------------
# AC-PBG-008 — 일봉 FromSMA50 (단위 % 그대로)
# ---------------------------------------------------------------------------

def test_from_sma50_paths(tmp_path: Path) -> None:
    d5 = "2024-01-09"
    daily = tmp_path / "daily.db"
    conn = sqlite3.connect(str(daily))
    try:
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, FromSMA50 REAL)")
        conn.executemany("INSERT INTO stock_prices VALUES (?,?,?)", [
            ("A", d5, 81.78),       # 저장값 있음
            ("C", d5, None),        # 행은 있으나 NULL
            # B — 기준일 행 없음
        ])
        conn.commit()
    finally:
        conn.close()
    rows = [
        {"Name": n, "Close": 130.0, "SMA10": 100.0, "SMA40": 95.0,
         "SMA40_slope": 0.01}
        for n in ("A", "B", "C")
    ]

    res = compute_price_badges(rows, str(tmp_path / "weekly.db"),
                               ["2024-01-01", d5], d5, str(daily))
    assert res["A"]["overheat"]["from_sma50_pct"]["value"] == 81.78  # % 그대로(×100 금지)
    assert res["A"]["overheat"]["from_sma50_pct"]["reason"] is None
    assert res["B"]["overheat"]["from_sma50_pct"]["reason"] == REASON_DAILY_ROW_MISSING
    assert res["C"]["overheat"]["from_sma50_pct"]["reason"] == REASON_FROM_SMA50_NULL
    assert res["A"]["overheat"]["from_sma50_pct"]["value"] != pytest.approx(8178.0)

    # 일봉 DB 경로 없음 — 전 종목 같은 이유의 결측
    res_none = compute_price_badges(rows, str(tmp_path / "weekly.db"),
                                    ["2024-01-01", d5], d5, None)
    for name in ("A", "B", "C"):
        got = res_none[name]["overheat"]["from_sma50_pct"]
        assert got["value"] is None
        assert got["reason"] == REASON_DAILY_DB_UNAVAILABLE


# ---------------------------------------------------------------------------
# AC-PBG-009 — 이격과 3개월 등락률(기존 필드와 같은 값)
# ---------------------------------------------------------------------------

def test_deviation_and_chg3m_reuse() -> None:
    assert deviation_pct(130.0, 100.0) == pytest.approx(30.0)
    assert deviation_pct(130.0, 0.0) is None       # 0 분모 — 예외가 아니라 결측
    assert deviation_pct(130.0, None) is None

    rows = [{"Name": "A", "Close": 130.0, "SMA10": 100.0, "SMA40": 95.0,
             "SMA40_slope": 0.01}]
    res = compute_price_badges(
        rows, "unused.db", ["2024-01-01", "2024-01-09"], "2024-01-09",
        None, chg_3m_by_name={"A": 55.12})
    assert res["A"]["overheat"]["dev_from_sma10_pct"]["value"] == pytest.approx(30.0)
    # 기존 chg_3m 필드가 옮긴 같은 값(55.12)을 재계산 없이 쓴다.
    assert res["A"]["overheat"]["chg_3m_pct"]["value"] == 55.12


# ---------------------------------------------------------------------------
# AC-PBG-010 — 단계 집계와 경계
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "f50, dev, c3m, want_level, want_evaluated",
    [
        (30.0, 0.0, 0.0, "extended", 3),      # 정확히 1개 도달(경계 포함)
        (29.99, 0.0, 0.0, "none", 3),
        (30.0, 15.0, 0.0, "overheated", 3),   # 2개
        (30.0, 15.0, 50.0, "overheated", 3),  # 3개
        (None, 15.0, None, "extended", 1),    # 평가 가능 1개(1/3) — 연장
    ],
)
def test_overheat_level_matrix(f50, dev, c3m, want_level, want_evaluated) -> None:
    level, reason, evaluated = overheat_level(f50, dev, c3m)
    assert level == want_level
    assert reason is None
    assert evaluated == want_evaluated


def test_overheat_level_all_missing_is_missing_not_none() -> None:
    """평가 가능 성분이 없으면 단계 결측(이유 코드) — '없음'으로 채우지 않는다."""
    level, reason, evaluated = overheat_level(None, None, None)
    assert level is None
    assert reason == REASON_NO_EVALUABLE_COMPONENTS
    assert evaluated == 0


def test_overheat_level_reversal_guards() -> None:
    """대조 단언용 — (30.0,0,0) 은 연장(≥ 경계), 결측을 0으로 취급하지 않는다."""
    # `>=` → `>` 되돌림 시 (30.0, 0, 0) 이 none 이 되는 경계 고정.
    level, _r, _e = overheat_level(30.0, 0.0, 0.0)
    assert level == "extended"
    assert level != "none"
    # 연장을 "하나 이상"으로 되돌리면 (30, 15, 0) 이 연장이 되어야 RED — 지금은 과열.
    level2, _r2, _e2 = overheat_level(30.0, 15.0, 0.0)
    assert level2 == "overheated"
    assert level2 != "extended"


def test_missing_badges_reason_bundle() -> None:
    """예외 격리 경로(REQ-PBG-015) — 전 필드가 같은 이유의 결측이다."""
    from my_chart.analysis.price_badges import missing_badges

    bundle = missing_badges("calc_unavailable")
    for section in ("stage_basis", "weekly30", "overheat"):
        for key, metric in bundle[section].items():
            if key == "evaluated":
                assert metric is None
            elif key == "ma_weeks":
                # SPEC-STAGE-MA-001 예외 행(acceptance.md §2.3) — 기간 표시는
                # 결측 MetricValue 가 아니라 정수다(REQ-S30-009, D6).
                assert metric == 40
            else:
                assert metric["value"] is None
                assert metric["reason"] == "calc_unavailable"


# ---------------------------------------------------------------------------
# AC-PBG-011 — 임계값 단일 출처 (백엔드 상수 값 고정)
# ---------------------------------------------------------------------------

def test_thresholds_single_source_values() -> None:
    """D3 확정 수치 — 상수와 응답 메타 사전이 같은 한 곳에서 나온다."""
    from my_chart.analysis.price_badges import pbg_thresholds

    assert THRESHOLDS == (30.0, 15.0, 50.0)
    assert pbg_thresholds() == {
        "from_sma50_pct": 30.0,
        "dev_from_sma10_pct": 15.0,
        "chg_3m_pct": 50.0,
    }
