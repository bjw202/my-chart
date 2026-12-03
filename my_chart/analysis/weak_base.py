# coding: utf-8
"""SPEC-WEAK-BASE-LISTS-001 — 약세·베이스 판정 엔진 (M1).

두 목록의 판정값과 근거값을 계산한다:

* 무너진 옛 주도주(collapsed_leader): RS_12M_Rating 이 13주 전(격자 13칸 전)에
  ``>= 85`` 였다가 기준일에 ``< 60`` 으로 내려앉은 종목. 거래대금 하한은
  ``TvThresholds.leader_floor`` 를 읽는다(새 상수 없음 — REQ-WBL-003).
* 베이스 후보(base_candidate): 낙폭(D4 −20% 이하) + 30주선 평평(S2
  ``slope_state == "flat"`` 재사용) + 13주 박스 폭(D2 30% 이내) + RS 3개월
  등급 13주 전 대비 +5포인트 이상(D5) + 5일 평균 거래대금 하한
  (``BASE_TV_FLOOR`` — 무너진 옛 주도주의 ``leader_floor`` 와 별도 상수, t45).

설계 규율:

* REQ-WBL-008 — 임계값은 이 모듈의 상수 한 곳에만 있다(여섯 개 + t45 의
  ``BASE_TV_FLOOR``). 무너진 옛 주도주의 거래대금 하한은
  ``trading_value_metrics.TvThresholds.leader_floor`` 를 읽고, 메타에는 그 값을
  그대로 복사해 싣는다(상수 두 곳 발산 방지).
* REQ-WBL-002 — "13주 전"은 달력 91일이 아니라 정규 주간 격자(``compute_weekly_grid``)
  기준 13칸 전이다. 판정의 "현재 RS" 출처도 ``relative_strength`` 기준일 행이다;
  ``StageStock.rs_12m`` 은 결측을 0.0 으로 채우므로 판정 입력으로 쓰지 않는다.
* REQ-WBL-009 — 주봉 질의는 날짜 집합 단위 일괄이며 종목 수와 무관한 상수 횟수
  (relative_strength 1회·stock_prices 1회, 총 2회 이하)다. 종목별 질의는 없다.
* REQ-WBL-010 — 결측은 3상태 ``{value: None, reason: <코드>}`` 이고 0·빈 문자열·
  ``False`` 로 채우지 않는다.
"""
from __future__ import annotations

import sqlite3
import statistics
from typing import Optional

from my_chart.analysis.weekly_grid import compute_weekly_grid
from my_chart.analysis.trading_value_metrics import TvThresholds

# ---------------------------------------------------------------------------
# REQ-WBL-008 — 임계값 상수 (이 한 곳에만 있다; 무너진 옛 주도주의 거래대금 하한은
# leader_floor 재사용, 베이스 후보의 대금 하한은 BASE_TV_FLOOR 별도 상수 — t45)
# ---------------------------------------------------------------------------

RS12M_STRONG_MIN = 85.0      # 무너진: 13주 전 RS_12M_Rating >= 85 (경계 포함)
RS12M_WEAK_MAX = 60.0        # 무너진: 기준일 RS_12M_Rating < 60 (미포함)
DRAWDOWN_MAX_PCT = -20.0     # 베이스: 52주 고점 대비 낙폭 <= -20 (경계 포함)
BOX_WIDTH_MAX_PCT = 30.0     # 베이스: 13주 박스 폭 <= 30 (경계 포함)
RS3M_CHANGE_MIN = 5.0        # 베이스: RS_3M_Rating 13주 전 대비 +5 이상 (경계 포함)
BASE_TV_FLOOR = 10.0         # 베이스: 5일 평균 거래대금 >= 10억 (경계 포함; t45 — leader_floor 와 별도 상수)
SECTOR_DIR_FLAT_BAND = 1.0   # 섹터 방향: 중앙값 차의 절댓값 <= 1.0 이면 flat (경계 포함)

GRID_STEPS_BACK = 13         # "13주 전" = 정규 격자 13칸 전 (REQ-WBL-002)

# REQ-WBL-010 — 결측 이유 코드
REASON_MISSING_RS_13W = "missing_rs_13w"
REASON_MISSING_RS_NOW = "missing_rs_now"
REASON_MISSING_AVG_TV = "missing_avg_tv"
REASON_MISSING_DRAWDOWN = "missing_drawdown"
REASON_MISSING_SLOPE = "missing_slope_state"
REASON_MISSING_BOX = "missing_box_width"
REASON_MISSING_RS3M = "missing_rs_3m_change"
REASON_NO_VALID_MEMBERS = "no_valid_members"
REASON_CALC_UNAVAILABLE = "calc_unavailable"

Judgment = tuple[Optional[bool], Optional[str]]


def leader_floor_threshold() -> float:
    """거래대금 하한 — 기존 상수를 읽는다(REQ-WBL-003; 새 상수 금지)."""
    return TvThresholds().leader_floor


def weak_base_thresholds() -> dict:
    """응답 루트 ``weak_base_thresholds`` 메타 — 상수들 + leader_floor 복사(REQ-WBL-008)."""
    return {
        "rs_12m_strong_min": RS12M_STRONG_MIN,
        "rs_12m_weak_max": RS12M_WEAK_MAX,
        "drawdown_max_pct": DRAWDOWN_MAX_PCT,
        "box_width_max_pct": BOX_WIDTH_MAX_PCT,
        "rs_3m_change_min": RS3M_CHANGE_MIN,
        # t45 — 베이스 후보 대금 하한(leader_floor 와 별도 상수)
        "base_tv_floor": BASE_TV_FLOOR,
        "sector_dir_flat_band": SECTOR_DIR_FLAT_BAND,
        # TvThresholds.leader_floor 의 복사본(상수 두 곳 발산 방지 — 응답 메타는 그대로 싣는다)
        "leader_floor": leader_floor_threshold(),
    }


# ---------------------------------------------------------------------------
# 근거값 계산 (REQ-WBL-004~006)
# ---------------------------------------------------------------------------

def box_width_13w_pct(
    highs: list[Optional[float]], lows: list[Optional[float]],
) -> Optional[float]:
    """13칸 주봉 ``(max(High) − min(Low)) / min(Low) × 100`` (소수 둘째 자리).

    13칸이 다 차지 않으면 결측(REQ-WBL-004). 분모(최저가)가 없거나 0이면 결측.
    """
    vals_h = [h for h in highs if h is not None]
    vals_l = [l for l in lows if l is not None]
    if len(vals_h) < GRID_STEPS_BACK or len(vals_l) < GRID_STEPS_BACK:
        return None
    lo = min(vals_l)
    if not lo:
        return None
    return round((max(vals_h) - lo) / lo * 100, 2)


def drawdown_52w_pct(
    close: Optional[float], max52: Optional[float],
) -> Optional[float]:
    """``(Close / MAX52 − 1) × 100`` (음수, 소수 둘째 자리).

    ``MAX52`` 가 없거나 0 이면 결측(REQ-WBL-005). 정의는 주봉 기준 52주 고점
    (MAX52 는 주봉 Close 의 52주 최고) — 일중 고점 대비보다 낙폭이 작게 나온다.
    """
    if close is None or max52 is None or float(max52) <= 0:
        return None
    return round((float(close) / float(max52) - 1) * 100, 2)


def rs_change(
    current: Optional[float], previous: Optional[float],
) -> Optional[float]:
    """등급 포인트 차 ``현재 − 이전`` (REQ-WBL-006). 하나라도 결측이면 결측."""
    if current is None or previous is None:
        return None
    return round(float(current) - float(previous), 2)


# ---------------------------------------------------------------------------
# 두 판정 (REQ-WBL-003·007) — 3상태 (value, reason)
# ---------------------------------------------------------------------------

def judge_collapsed_leader(
    rs12m_13w_ago: Optional[float],
    rs12m_now: Optional[float],
    avg_tv_5d: Optional[float],
    leader_floor: Optional[float] = None,
) -> Judgment:
    """무너진 옛 주도주 — 13주 전 ``>= 85`` AND 기준일 ``< 60`` AND 대금 하한 이상.

    입력 어느 하나라도 결측이면 ``(None, 이유)`` 이며 ``False`` 로 대체하지 않는다
    (REQ-WBL-003). 결측 우선순위: 13주 전 RS → 현재 RS → 5일대금.
    """
    floor = leader_floor_threshold() if leader_floor is None else leader_floor
    if rs12m_13w_ago is None:
        return None, REASON_MISSING_RS_13W
    if rs12m_now is None:
        return None, REASON_MISSING_RS_NOW
    if avg_tv_5d is None:
        return None, REASON_MISSING_AVG_TV
    ok = (
        float(rs12m_13w_ago) >= RS12M_STRONG_MIN
        and float(rs12m_now) < RS12M_WEAK_MAX
        and float(avg_tv_5d) >= floor
    )
    return ok, None


def judge_base_candidate(
    drawdown_pct: Optional[float],
    slope_state_val: Optional[str],
    box_width_pct: Optional[float],
    rs3m_change: Optional[float],
    avg_tv_5d: Optional[float],
) -> Judgment:
    """베이스 후보 — 낙폭 ≤ −20 AND ``flat`` AND 박스 ≤ 30 AND RS3M 변화 ≥ +5
    AND 5일 평균 거래대금 ≥ ``BASE_TV_FLOOR`` (t45; 무너진 옛 주도주의
    ``leader_floor`` 와 별도 하한).

    입력 하나라도 결측이면 ``(None, 이유)`` (REQ-WBL-007). 모든 비교는
    이상/이하로 경계값을 포함한다. 결측 우선순위: 낙폭 → 기울기 → 박스 →
    RS3M 변화 → 5일대금(무너진 옛 주도주와 같은 ``REASON_MISSING_AVG_TV``).
    """
    if drawdown_pct is None:
        return None, REASON_MISSING_DRAWDOWN
    if slope_state_val is None:
        return None, REASON_MISSING_SLOPE
    if box_width_pct is None:
        return None, REASON_MISSING_BOX
    if rs3m_change is None:
        return None, REASON_MISSING_RS3M
    if avg_tv_5d is None:
        return None, REASON_MISSING_AVG_TV
    ok = (
        float(drawdown_pct) <= DRAWDOWN_MAX_PCT
        and slope_state_val == "flat"
        and float(box_width_pct) <= BOX_WIDTH_MAX_PCT
        and float(rs3m_change) >= RS3M_CHANGE_MIN
        and float(avg_tv_5d) >= BASE_TV_FLOOR
    )
    return ok, None


# ---------------------------------------------------------------------------
# 날짜 일괄 질의 (REQ-WBL-009 — 주봉 질의 2회, 종목별 질의 없음)
# ---------------------------------------------------------------------------

def grid_anchor_dates(
    weekly_db_path: str, as_of: Optional[str] = None,
) -> Optional[tuple[str, Optional[str], list[str]]]:
    """정규 격자에서 ``(기준일, 13칸 전 날짜|None, 박스 13칸 날짜 목록)``.

    "13주 전"은 달력 91일이 아니라 격자 13칸 전이다(REQ-WBL-002·AC-WBL-001).
    격자가 비면 ``None``. 13칸 전 날짜가 없으면(이력 부족) ``None``.
    """
    grid = compute_weekly_grid(weekly_db_path, as_of)
    dates = grid.dates
    if not dates:
        return None
    t = dates[-1]
    t13 = dates[-(GRID_STEPS_BACK + 1)] if len(dates) >= GRID_STEPS_BACK + 1 else None
    box_dates = dates[-GRID_STEPS_BACK:]
    return t, t13, box_dates


def collect_weak_base_inputs(
    weekly_db_path: str, as_of: Optional[str] = None,
) -> dict:
    """종목별 판정 입력을 날짜 일괄 질의 2회로 수집한다(REQ-WBL-009).

    * SELECT 1 — ``relative_strength``: 기준일·13칸 전 두 날짜의
      ``RS_12M_Rating``·``RS_3M_Rating``.
    * SELECT 2 — ``stock_prices``: 박스 13칸 날짜의 ``High/Low`` + 기준일 행의
      ``Close/MAX52``.

    기울기 입력은 기존 응답 필드 ``weekly30.slope_state`` (S2) 재사용이므로 이
    수집에 없다(REQ-WBL-007). ``date_13w`` 가 ``None`` 이면(이력 부족) 13주 전
    RS·RS3M 변화는 모두 결측이 된다.
    """
    anchor = grid_anchor_dates(weekly_db_path, as_of)
    if anchor is None:
        return {"date": None, "date_13w": None, "stocks": {}}
    t, t13, box_dates = anchor

    out_stocks: dict[str, dict] = {}

    # SELECT 1 — relative_strength (두 날짜 일괄)
    rs_dates = [d for d in (t, t13) if d is not None]
    ph = ",".join("?" * len(rs_dates))
    conn = sqlite3.connect(weekly_db_path)
    try:
        rs_rows = conn.execute(
            f"SELECT Name, Date, RS_12M_Rating, RS_3M_Rating "
            f"FROM relative_strength WHERE Date IN ({ph})", rs_dates).fetchall()

        # SELECT 2 — stock_prices (박스 13칸 일괄; Close/MAX52 는 기준일 행에서만 쓴다)
        pb = ",".join("?" * len(box_dates))
        px_rows = conn.execute(
            f"SELECT Name, Date, High, Low, Close, MAX52 "
            f"FROM stock_prices WHERE Date IN ({pb})", box_dates).fetchall()
    finally:
        conn.close()

    for name, date, r12, r3 in rs_rows:
        entry = out_stocks.setdefault(name, {})
        if date == t:
            entry["rs_12m_now"] = r12
            entry["rs_3m_now"] = r3
        else:
            entry["rs_12m_13w_ago"] = r12
            entry["rs_3m_13w_ago"] = r3

    for name, date, hi, lo, close, max52 in px_rows:
        entry = out_stocks.setdefault(name, {})
        highs: list[Optional[float]] = entry.setdefault("highs", [])
        lows: list[Optional[float]] = entry.setdefault("lows", [])
        highs.append(hi)
        lows.append(lo)
        if date == t:
            entry["close"] = close
            entry["max52"] = max52

    # 결측 입력 키를 미리 채워 소비자가 .get() 분기하지 않게 한다.
    for entry in out_stocks.values():
        entry.setdefault("rs_12m_now", None)
        entry.setdefault("rs_12m_13w_ago", None)
        entry.setdefault("rs_3m_now", None)
        entry.setdefault("rs_3m_13w_ago", None)
        entry.setdefault("highs", [])
        entry.setdefault("lows", [])
        entry.setdefault("close", None)
        entry.setdefault("max52", None)

    return {"date": t, "date_13w": t13, "stocks": out_stocks}


# ---------------------------------------------------------------------------
# 섹터 RS 1개월 방향 (REQ-WBL-011)
# ---------------------------------------------------------------------------

def collect_sector_rs_1m(
    weekly_db_path: str, as_of: Optional[str] = None,
) -> dict:
    """두 격자 날짜(``dates[-1]``, ``dates[-2]``)의 ``RS_1M_Rating`` 을 일괄 1회
    질의로 읽는다(REQ-WBL-011 — 섹터 수·종목 수와 무관한 상수 횟수).

    반환: ``{"date", "date_prev", "rs_1m_now", "rs_1m_prev"}``. 격자가 2칸
    미만이면 모두 ``None``/빈 dict. 섹터 소속(members)은 소비자
    (``sector_ranking_service``)가 ``compute_group_universe`` 로 넘긴다.
    """
    grid = compute_weekly_grid(weekly_db_path, as_of)
    dates = grid.dates
    if len(dates) < 2:
        return {"date": None, "date_prev": None, "rs_1m_now": {}, "rs_1m_prev": {}}
    t, t_prev = dates[-1], dates[-2]
    ph = ",".join("?" * 2)
    rs_now: dict[str, Optional[float]] = {}
    rs_prev: dict[str, Optional[float]] = {}
    conn = sqlite3.connect(weekly_db_path)
    try:
        rows = conn.execute(
            f"SELECT Name, Date, RS_1M_Rating "
            f"FROM relative_strength WHERE Date IN ({ph})", (t, t_prev)).fetchall()
    finally:
        conn.close()
    for name, date, r1 in rows:
        if date == t:
            rs_now[name] = r1
        else:
            rs_prev[name] = r1
    return {"date": t, "date_prev": t_prev, "rs_1m_now": rs_now, "rs_1m_prev": rs_prev}


def sector_rs_1m_fields(
    members_by_sector: dict[str, list[str]],
    rs1m_now: dict[str, Optional[float]],
    rs1m_prev: dict[str, Optional[float]],
    flat_band: float = SECTOR_DIR_FLAT_BAND,
) -> dict[str, tuple[Optional[float], Optional[float], Optional[str], Optional[str]]]:
    """``{섹터: (med_now, med_prev, dir|None, reason|None)}``.

    중앙값은 소속 종목 ``RS_1M_Rating`` 의 결측 제외 중앙값(``rs_med`` 와 같은 규칙,
    소수 둘째 자리). 방향은 두 중앙값의 차가 ``±flat_band`` 이내면 ``flat``(경계
    포함), 초과면 ``up``/``down``. 유효 종목이 없는 섹터는 세 값 모두 ``None`` +
    ``no_valid_members`` 이유.
    """
    out: dict[str, tuple[Optional[float], Optional[float], Optional[str], Optional[str]]] = {}
    for sector, names in members_by_sector.items():
        v_now = [float(rs1m_now[n]) for n in names if rs1m_now.get(n) is not None]
        v_prev = [float(rs1m_prev[n]) for n in names if rs1m_prev.get(n) is not None]
        if not v_now or not v_prev:
            out[sector] = (None, None, None, REASON_NO_VALID_MEMBERS)
            continue
        med_now = round(statistics.median(v_now), 2)
        med_prev = round(statistics.median(v_prev), 2)
        diff = med_now - med_prev
        if abs(diff) <= flat_band:
            direction = "flat"
        elif diff > 0:
            direction = "up"
        else:
            direction = "down"
        out[sector] = (med_now, med_prev, direction, None)
    return out
