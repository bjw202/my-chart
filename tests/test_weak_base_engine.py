# coding: utf-8
"""SPEC-WEAK-BASE-LISTS-001 엔진 단위 테스트 (M1) — AC-WBL-001~007.

손 계산 픽스처·경계값·결측 이유 코드(tests/test_price_badges.py 스타일).
합성 주봉 DB는 격자 규칙(CG-1 ISO 주당 1바·CG-3 행 수 배제)을 만족해야 하므로
모든 격자 날짜에 같은 종목 수의 행을 쓴다. API 배선 테스트는
``backend/tests/test_weak_base_api.py`` 소관이다.
"""
from __future__ import annotations

import sqlite3
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest

from my_chart.analysis import trading_value_metrics as tvm
from my_chart.analysis import weak_base
from my_chart.analysis.weak_base import (
    BASE_TV_FLOOR,
    BOX_WIDTH_MAX_PCT,
    DRAWDOWN_MAX_PCT,
    RS12M_STRONG_MIN,
    RS12M_WEAK_MAX,
    RS3M_CHANGE_MIN,
    SECTOR_DIR_FLAT_BAND,
    box_width_13w_pct,
    collect_sector_rs_1m,
    collect_weak_base_inputs,
    drawdown_52w_pct,
    grid_anchor_dates,
    judge_base_candidate,
    judge_collapsed_leader,
    leader_floor_threshold,
    rs_change,
    sector_rs_1m_fields,
    weak_base_thresholds,
)

# ---------------------------------------------------------------------------
# 합성 주봉 DB — 16칸 격자(금요일 15개 + 부분 주 화요일 1개, 운영 격자와 같은 모양)
# ---------------------------------------------------------------------------

_FRIDAYS_15: list[str] = []
_d = date(2026, 8, 21)  # 금요일
while len(_FRIDAYS_15) < 15:
    _FRIDAYS_15.append(_d.isoformat())
    _d = date.fromordinal(_d.toordinal() + 7)
# 격자: [2026-08-21, …, 2026-11-20, 2026-11-27] + 부분 주 유일 날짜 2026-12-01(화) = 16칸
_GRID_16 = _FRIDAYS_15 + ["2026-12-01"]
# 참고: 2026-12-01 − 91일 = 2026-09-01, 격자 13칸 전(_GRID_16[-14])은 2026-09-04다.

_PRICE_COLS = (
    "Name TEXT, Date TEXT, Open REAL, High REAL, Low REAL, Close REAL, "
    "Volume REAL, SMA10 REAL, SMA20 REAL, SMA30 REAL, SMA40 REAL, "
    "MAX10 REAL, MAX52 REAL, min52 REAL, Close_52min REAL"
)

_STOCKS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]


def _build_engine_db(path: Path, *, n_extra: int = 0, tag: str = "E") -> None:
    """합성 주봉 DB. 각 격자 날짜에 (8 + n_extra)종목 행 — CG-3 배제 회피.

    RS_12M_Rating 은 격자 인덱스별로 서로 다른 값(100 + i)으로 쓴다 — AC-WBL-001
    판별(−91일이 아니라 −14 인덱스)에 필요. 종목별 값은 인덱스 기반 파생.
    """
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(f"CREATE TABLE stock_prices ({_PRICE_COLS})")
        conn.execute(
            "CREATE TABLE relative_strength ("
            "Name TEXT NOT NULL, Date TEXT NOT NULL, "
            "RS_12M_Rating REAL, RS_6M_Rating REAL, RS_3M_Rating REAL, "
            "RS_1M_Rating REAL, PRIMARY KEY (Name, Date))")
        names = _STOCKS + [f"{tag}X{i}" for i in range(n_extra)]
        for i, d in enumerate(_GRID_16):
            base = 100.0 + i  # 격자 인덱스별로 다른 RS_12M 값
            for j, name in enumerate(names):
                hi = 110.0 + j
                lo = 100.0 + j
                conn.execute(
                    "INSERT INTO stock_prices VALUES (?, ?, 105.0, ?, ?, 105.0,"
                    " 1000.0, 99.0, 98.0, 97.0, 96.0, 110.0, 120.0, 90.0, 91.0)",
                    (name, d, hi, lo))
                conn.execute(
                    "INSERT INTO relative_strength VALUES (?, ?, ?, 50.0, 50.0, 50.0)",
                    (name, d, base + j))
        conn.commit()
    finally:
        conn.close()


def _set_rs(path: Path, name: str, dt: str, r12: float | None) -> None:
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(
            "UPDATE relative_strength SET RS_12M_Rating = ? WHERE Name = ? AND Date = ?",
            (r12, name, dt))
        conn.commit()
    finally:
        conn.close()


def _drop_rs_row(path: Path, name: str, dt: str) -> None:
    conn = sqlite3.connect(str(path))
    try:
        conn.execute("DELETE FROM relative_strength WHERE Name = ? AND Date = ?", (name, dt))
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# AC-WBL-001 — 13주 전은 격자 13칸 전 (달력 −91일이 아니다)
# ---------------------------------------------------------------------------

def test_ac_wbl_001_grid_steps_not_calendar_days(tmp_path: Path) -> None:
    db = tmp_path / "engine-001.db"
    _build_engine_db(db)
    anchor = grid_anchor_dates(str(db))
    assert anchor is not None
    t, t13, box_dates = anchor
    assert t == "2026-12-01"
    assert t13 == _GRID_16[-14] == "2026-09-04"
    # 달력 −91일(2026-09-01)은 격자 13칸 전과 다른 날짜다 — 구현이 91일을 쓰면
    # 09-01 질의가 나가고 그 날짜 행은 없으므로 아래 단언이 RED 가 된다.
    assert t13 != "2026-09-01"
    assert len(box_dates) == 13 and box_dates[-1] == t

    inputs = collect_weak_base_inputs(str(db))
    assert inputs["date"] == t and inputs["date_13w"] == t13
    got = inputs["stocks"]["S1"]
    # S1 의 기준일 RS_12M = 인덱스 기반 파생(100+15+0 = 115.0), 13칸 전 = 100+2+0 = 102.0
    assert got["rs_12m_now"] == pytest.approx(115.0)
    assert got["rs_12m_13w_ago"] == pytest.approx(102.0)


def test_ac_wbl_001_missing_13w_row_is_null_not_zero(tmp_path: Path) -> None:
    """13칸 전 날짜 행이 없으면 결측(0 대체 금지)."""
    db = tmp_path / "engine-001b.db"
    _build_engine_db(db)
    _drop_rs_row(db, "S1", _GRID_16[-14])
    inputs = collect_weak_base_inputs(str(db))
    assert inputs["stocks"]["S1"]["rs_12m_13w_ago"] is None


# ---------------------------------------------------------------------------
# AC-WBL-002 — 무너진 옛 주도주 경계 4면 + 결측 3상태 + 실제 0.0 사용
# ---------------------------------------------------------------------------

def test_ac_wbl_002_collapsed_leader_boundary_four_faces(tmp_path: Path) -> None:
    floor = leader_floor_threshold()  # TvThresholds.leader_floor 재사용(AC-WBL-003)
    cases = [
        # (name, rs13w, rs_now, avg_tv, want_value, want_reason)
        ("S1", 85.0, 59.9, 50.0, True, None),        # 85·50.0 경계 포함
        ("S2", 84.9, 59.9, 50.0, False, None),       # 13주 전 미달
        ("S3", 85.0, 60.0, 50.0, False, None),       # 현재 60.0 — 미포함(미만만)
        ("S4", 85.0, 59.9, 49.9, False, None),       # 대금 미달
        ("S5", 85.0, None, 50.0, None, weak_base.REASON_MISSING_RS_NOW),
        ("S6", None, 59.9, 50.0, None, weak_base.REASON_MISSING_RS_13W),
        ("S7", 85.0, 59.9, None, None, weak_base.REASON_MISSING_AVG_TV),
        # 실제 값 0.0 은 결측이 아니다 — 판정에 정상 사용(0.0 < 60 → true)
        ("S8", 85.0, 0.0, 50.0, True, None),
    ]
    for name, r13, now, tv, want_value, want_reason in cases:
        value, reason = judge_collapsed_leader(r13, now, tv, floor)
        assert value == want_value, name
        assert reason == want_reason, name


def test_ac_wbl_002_missing_rs_now_row_yields_null_not_filled_zero(tmp_path: Path) -> None:
    """relative_strength 기준일 행이 없는 종목 — 0.0 으로 읽지 않는다(수집 단계)."""
    db = tmp_path / "engine-002b.db"
    _build_engine_db(db)
    _drop_rs_row(db, "S1", "2026-12-01")
    inputs = collect_weak_base_inputs(str(db))
    got = inputs["stocks"]["S1"]
    assert got["rs_12m_now"] is None
    value, reason = judge_collapsed_leader(
        got["rs_12m_13w_ago"], got["rs_12m_now"], 50.0)
    assert value is None and reason == weak_base.REASON_MISSING_RS_NOW


def test_ac_wbl_002_reversal_guard_boundaries() -> None:
    """대조 단언 — `>= 85` 를 `> 85` 로, `< 60` 을 `<= 60` 으로 바꾸면 RED 가 된다."""
    assert RS12M_STRONG_MIN == 85.0
    assert RS12M_WEAK_MAX == 60.0
    value, _ = judge_collapsed_leader(85.0, 60.0, 50.0, 50.0)
    assert value is False  # 85 포함 진입이고 60 미포함 배제가 동시에 성립


# ---------------------------------------------------------------------------
# AC-WBL-003 — 거래대금 하한은 기존 상수를 읽고 메타로 복사된다
# ---------------------------------------------------------------------------

def test_ac_wbl_003_leader_floor_is_reused_constant() -> None:
    assert leader_floor_threshold() == tvm.TvThresholds().leader_floor
    meta = weak_base_thresholds()
    assert meta["leader_floor"] == tvm.TvThresholds().leader_floor


def test_ac_wbl_003_no_leader_floor_literal_in_source() -> None:
    """시험이 소스를 읽어 거래대금 리터럴이 없음을 단언한다(AC 원문 grep)."""
    import re
    src = Path(weak_base.__file__).read_text(encoding="utf-8")
    hits = re.findall(r"50\.0|= 50\b", src)
    assert hits == []
    # 임계값 상수는 여섯 개뿐이다(REQ-WBL-008).
    assert weak_base_thresholds() == {
        "rs_12m_strong_min": RS12M_STRONG_MIN,
        "rs_12m_weak_max": RS12M_WEAK_MAX,
        "drawdown_max_pct": DRAWDOWN_MAX_PCT,
        "box_width_max_pct": BOX_WIDTH_MAX_PCT,
        "rs_3m_change_min": RS3M_CHANGE_MIN,
        "sector_dir_flat_band": SECTOR_DIR_FLAT_BAND,
        "leader_floor": tvm.TvThresholds().leader_floor,
        # t45 — 베이스 후보 대금 하한 추가(키만 더한다; 기존 키는 그대로).
        "base_tv_floor": BASE_TV_FLOOR,
    }


def test_ac_wbl_003_reversal_guard_new_constant_detected(tmp_path: Path) -> None:
    """되돌림 RED 대조 — 소스에 `LEADER_FLOOR = 50.0` 을 쓰면 위 grep 단언이 RED 가 된다."""
    src = "LEADER_FLOOR = 50.0"
    import re
    assert re.findall(r"50\.0|= 50\b", src) != []  # 단언의 검출력 증명


# ---------------------------------------------------------------------------
# AC-WBL-004 — 박스 폭·낙폭·RS3M 변화 계산
# ---------------------------------------------------------------------------

def test_ac_wbl_004_box_drawdown_rs3m_formulas() -> None:
    highs = [110.0, 108.0, 109.0, 107.0, 111.0, 109.5, 108.5, 110.5,
             109.0, 108.0, 110.0, 109.0, 112.0]
    lows = [100.0, 101.0, 100.5, 102.0, 99.5, 100.0, 101.5, 100.0,
            102.0, 101.0, 100.0, 102.0, 100.0]
    # (max(High)=112 − min(Low)=99.5) / 99.5 × 100 = 12.5628… → 12.56
    assert box_width_13w_pct(highs, lows) == pytest.approx(12.56)
    assert drawdown_52w_pct(105.0, 120.0) == pytest.approx(-12.5)
    assert rs_change(60.0, 55.0) == pytest.approx(5.0)


def test_ac_wbl_004_missing_paths() -> None:
    # 12칸뿐이면 박스 폭 결측
    assert box_width_13w_pct([1.0] * 12, [1.0] * 12) is None
    # MAX52 0 이면 낙폭 결측
    assert drawdown_52w_pct(105.0, 0.0) is None
    assert drawdown_52w_pct(105.0, None) is None
    assert drawdown_52w_pct(None, 120.0) is None
    # RS3M 한쪽 결측이면 결측
    assert rs_change(None, 55.0) is None
    assert rs_change(60.0, None) is None


def test_ac_wbl_004_reversal_guard_box_denominator() -> None:
    """대조 단언 — 분모를 max(High) 로 바꾸면 값이 달라진다(RED 근거)."""
    highs = [110.0, 108.0, 109.0, 107.0, 111.0, 109.5, 108.5, 110.5,
             109.0, 108.0, 110.0, 109.0, 112.0]
    lows = [100.0, 101.0, 100.5, 102.0, 99.5, 100.0, 101.5, 100.0,
            102.0, 101.0, 100.0, 102.0, 100.0]
    got = box_width_13w_pct(highs, lows)
    wrong = (max(highs) - min(highs)) / min(highs) * 100
    assert got is not None and got != pytest.approx(wrong)


def test_ac_wbl_004_box_from_collected_inputs(tmp_path: Path) -> None:
    """수집 경유 — 박스는 13칸 High/Low, 낙폭은 기준일 Close/MAX52 에서 나온다."""
    db = tmp_path / "engine-004b.db"
    _build_engine_db(db)
    inputs = collect_weak_base_inputs(str(db))
    got = inputs["stocks"]["S1"]
    box = box_width_13w_pct(got["highs"], got["lows"])
    assert box == pytest.approx(10.0)  # S1: hi=110.0+j(j=0), lo=100.0 → (110−100)/100×100
    dd = drawdown_52w_pct(got["close"], got["max52"])
    assert dd == pytest.approx((105.0 / 120.0 - 1) * 100)


# ---------------------------------------------------------------------------
# AC-WBL-005 — 베이스 후보 경계와 결측 전파
# ---------------------------------------------------------------------------

def test_ac_wbl_005_base_candidate_boundaries() -> None:
    # 모든 조건 충족(경계 포함) → true. 대금은 하한 위 값(20억)을 쓴다(t45 5번째 인자).
    value, reason = judge_base_candidate(-20.0, "flat", 30.0, 5.0, 20.0)
    assert value is True and reason is None
    # 하나라도 미달이면 false
    assert judge_base_candidate(-19.9, "flat", 30.0, 5.0, 20.0)[0] is False
    assert judge_base_candidate(-20.0, "rising", 30.0, 5.0, 20.0)[0] is False
    assert judge_base_candidate(-20.0, "flat", 30.1, 5.0, 20.0)[0] is False
    assert judge_base_candidate(-20.0, "flat", 30.0, 4.9, 20.0)[0] is False
    # 결측 전파 — 우선순위 순서대로 이유 코드
    assert judge_base_candidate(None, "flat", 30.0, 5.0, 20.0) == (
        None, weak_base.REASON_MISSING_DRAWDOWN)
    assert judge_base_candidate(-20.0, None, 30.0, 5.0, 20.0) == (
        None, weak_base.REASON_MISSING_SLOPE)
    assert judge_base_candidate(-20.0, "flat", None, 5.0, 20.0) == (
        None, weak_base.REASON_MISSING_BOX)
    assert judge_base_candidate(-20.0, "flat", 30.0, None, 20.0) == (
        None, weak_base.REASON_MISSING_RS3M)


def test_t45_base_tv_floor_boundary_and_missing() -> None:
    """t45 — 베이스 후보 5일 평균 거래대금 하한(10억, 경계 포함)·결측 3상태.

    `>=` 경계 포함은 무너진 옛 주도주의 leader_floor 관례와 같다. 대금 결측은
    무너진 옛 주도주와 같은 REASON_MISSING_AVG_TV 로 null+사유를 돌려준다.
    """
    assert BASE_TV_FLOOR == 10.0
    # 9.9억 → 미달 False, 10억 → 경계 포함 True
    assert judge_base_candidate(-20.0, "flat", 30.0, 5.0, 9.9)[0] is False
    value, reason = judge_base_candidate(-20.0, "flat", 30.0, 5.0, 10.0)
    assert value is True and reason is None
    # 대금 결측 → (None, missing_avg_tv)
    assert judge_base_candidate(-20.0, "flat", 30.0, 5.0, None) == (
        None, weak_base.REASON_MISSING_AVG_TV)
    # 결측 우선순위 — 대금이 결측이어도 앞 조건 결측이 먼저다
    assert judge_base_candidate(None, "flat", 30.0, 5.0, None) == (
        None, weak_base.REASON_MISSING_DRAWDOWN)
    assert judge_base_candidate(-20.0, "flat", 30.0, None, None) == (
        None, weak_base.REASON_MISSING_RS3M)


def test_t45_base_tv_floor_reversal_guard() -> None:
    """t45 대조 단언 — 대금 조건을 빼면 9.9억 케이스가 true 로 바뀐다(RED 근거)."""
    assert judge_base_candidate(-20.0, "flat", 30.0, 5.0, 9.9)[0] is False
    # 조건이 없어지면 같은 입력이 true — 이 시험은 되돌림 RED 관측의 대조군이다.


def test_ac_wbl_005_reversal_guard_slope_check_removed() -> None:
    """대조 단언 — slope 검사를 제거하면 rising 케이스가 true 로 바뀐다(RED 근거)."""
    value, _ = judge_base_candidate(-20.0, "rising", 30.0, 5.0, 20.0)
    assert value is False
    # slope_state 가 None(결측)인데 제거하면 다른 조건만으로 판정되어 RED 가 된다.
    v_none, reason_none = judge_base_candidate(-20.0, None, 30.0, 5.0, 20.0)
    assert v_none is None and reason_none == weak_base.REASON_MISSING_SLOPE


# ---------------------------------------------------------------------------
# AC-WBL-006 — 질의는 날짜 단위 일괄, 종목 수 무관
# ---------------------------------------------------------------------------

class _CountingConn:
    """sqlite3.connect 를 감싸 호출 모듈을 기록한다(test_price_badges_api.py 방식 복사)."""

    def __init__(self, conn, path, log):
        self._conn = conn
        self._path = path
        self._log = log

    def execute(self, sql, *args, **kwargs):
        mod = sys._getframe(1).f_globals.get("__name__", "")
        self._log.append((mod, self._path))
        return self._conn.execute(sql, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._conn, name)


def _count_weak_base_queries(db: Path) -> int:
    log: list[tuple[str, str]] = []
    real = sqlite3.connect

    def _connect(database, *args, **kwargs):
        return _CountingConn(real(database, *args, **kwargs), str(database), log)

    with patch("sqlite3.connect", _connect):
        collect_weak_base_inputs(str(db))
    return sum(1 for mod, _ in log if mod == "my_chart.analysis.weak_base")


@pytest.mark.parametrize("size", [5, 50])
def test_ac_wbl_006_query_count_constant(tmp_path: Path, size: int) -> None:
    db = tmp_path / f"engine-006-{size}.db"
    _build_engine_db(db, n_extra=size - len(_STOCKS))
    count = _count_weak_base_queries(db)
    assert count <= 3
    assert count == 2  # relative_strength 1회 + stock_prices 1회


def test_ac_wbl_006_query_count_equal_across_sizes(tmp_path: Path) -> None:
    counts = []
    for size in (5, 50):
        db = tmp_path / f"engine-006eq-{size}.db"
        _build_engine_db(db, n_extra=size - len(_STOCKS))
        counts.append(_count_weak_base_queries(db))
    assert counts[0] == counts[1], counts  # 종목 수와 무관한 상수


# ---------------------------------------------------------------------------
# AC-WBL-007 — 섹터 RS 1개월 집계와 방향
# ---------------------------------------------------------------------------

def test_ac_wbl_007_sector_direction_boundary_and_missing() -> None:
    members = {
        "up-sector": ["U1", "U2", "U3"],
        "flat-sector": ["F1", "F2", "F3"],
        "down-sector": ["D1", "D2", "D3"],
        "empty-sector": ["E1", "E2", "E3"],
    }
    # up: 중앙값 차 = +2.0 (> 1.0), flat: +1.0 (경계 포함), down: −3.0
    rs_now = {"U1": 90.0, "U2": 91.0, "U3": 92.0,   # med 91
              "F1": 60.0, "F2": 61.0, "F3": 62.0,   # med 61
              "D1": 40.0, "D2": 39.0, "D3": 38.0}   # med 39
    rs_prev = {"U1": 88.0, "U2": 89.0, "U3": 90.0,  # med 89
               "F1": 61.0, "F2": 60.0, "F3": 59.0,  # med 60
               "D1": 43.0, "D2": 42.0, "D3": 41.0}  # med 42
    got = sector_rs_1m_fields(members, rs_now, rs_prev, flat_band=SECTOR_DIR_FLAT_BAND)
    assert got["up-sector"][:3] == (pytest.approx(91.0), pytest.approx(89.0), "up")
    assert got["flat-sector"][:3] == (pytest.approx(61.0), pytest.approx(60.0), "flat")
    assert got["down-sector"][:3] == (pytest.approx(39.0), pytest.approx(42.0), "down")
    assert got["empty-sector"] == (None, None, None, weak_base.REASON_NO_VALID_MEMBERS)


def test_ac_wbl_007_missing_members_excluded_median() -> None:
    """결측 제외 중앙값 — rs_med 와 같은 규칙."""
    members = {"s": ["A", "B", "C", "D"]}
    rs_now = {"A": 50.0, "B": 60.0, "C": 70.0, "D": None}
    rs_prev = {"A": 48.0, "B": None, "C": 68.0, "D": 58.0}
    got = sector_rs_1m_fields(members, rs_now, rs_prev)
    med_now, med_prev, direction, reason = got["s"]
    assert med_now == pytest.approx(60.0)   # [50, 60, 70] 중앙값
    assert med_prev == pytest.approx(58.0)  # [48, 68, 58] 중앙값
    assert direction == "up"    # 차 = +2.0 (> +1.0 경계)
    assert reason is None


def test_ac_wbl_007_reversal_guard_flat_band_zero() -> None:
    """대조 단언 — 경계를 0 으로 바꾸면 차가 0 이 아닌 flat 케이스가 RED 가 된다."""
    rs_now = {"A": 60.0}
    rs_prev = {"A": 59.5}
    got_band = sector_rs_1m_fields({"s": ["A"]}, rs_now, rs_prev, flat_band=1.0)
    assert got_band["s"][2] == "flat"  # 차 = 0.5, ±1.0 이내
    got_zero = sector_rs_1m_fields({"s": ["A"]}, rs_now, rs_prev, flat_band=0.0)
    assert got_zero["s"][2] == "up"    # 경계 0 이면 같은 입력이 up — 되돌림 RED 근거


def test_ac_wbl_007_sector_query_batch_constant(tmp_path: Path) -> None:
    """섹터 RS 1M 수집 질의 — 두 날짜 일괄 1회(섹터 수·종목 수와 무관)."""
    db = tmp_path / "engine-007.db"
    _build_engine_db(db)
    log: list[tuple[str, str]] = []
    real = sqlite3.connect

    def _connect(database, *args, **kwargs):
        return _CountingConn(real(database, *args, **kwargs), str(database), log)

    with patch("sqlite3.connect", _connect):
        got = collect_sector_rs_1m(str(db))
    n = sum(1 for mod, _ in log if mod == "my_chart.analysis.weak_base")
    assert n == 1
    assert got["date"] == "2026-12-01" and got["date_prev"] == "2026-11-27"
    assert got["rs_1m_now"]["S1"] == pytest.approx(50.0)
    assert got["rs_1m_prev"]["S1"] == pytest.approx(50.0)
