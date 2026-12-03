# coding: utf-8
"""SPEC-PRICE-BADGES-001 — 가격 구조 배지 계산 엔진 (M3).

40주 분류(D1 — 유지)의 판정 근거와 30주 성분(D1·D2·D5·D6), 과열 성분·단계
(D3·D7·D8)을 요청 시 계산한다. 분류기(``stage_classifier``)와 주봉·일봉 DB
기록 경로는 건드리지 않고, 저장 열을 읽어 덧붙인다(REQ-PBG-002, PRESERVE).

조회 규율(REQ-PBG-015): 배지 계산이 일으키는 질의는 주봉 ≤2회(기준일 SMA30,
4칸 전 SMA30), 일봉 ≤1회(기준일 FromSMA50) — 종목 수와 무관한 상수. 날짜 단위
일괄 조회이며 종목별 조회는 없다.

결측 규율(REQ-PBG-007): 값이 없으면 ``{value: None, reason: 코드}`` — 0·빈
문자열·보합·같음으로 채우지 않는다.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# D3 — 과열 임계값 상수 한 곳 (REQ-PBG-012). 응답 메타 pbg_thresholds 로 그대로 나간다.
# ---------------------------------------------------------------------------
FROM_SMA50_THRESHOLD_PCT = 30.0
DEV_FROM_SMA10_THRESHOLD_PCT = 15.0
CHG_3M_THRESHOLD_PCT = 50.0


def pbg_thresholds() -> dict[str, float]:
    """응답 메타용 임계값 사전 — 프론트는 배지 경계를 이 값으로만 안다."""
    return {
        "from_sma50_pct": FROM_SMA50_THRESHOLD_PCT,
        "dev_from_sma10_pct": DEV_FROM_SMA10_THRESHOLD_PCT,
        "chg_3m_pct": CHG_3M_THRESHOLD_PCT,
    }


# D5·D6 — 4주 기울기 3상태 경계(±1% 포함: ≥+1% 상승, ≤-1% 하락).
SLOPE_FLAT_BAND_PCT = 1.0

# ---------------------------------------------------------------------------
# 결측 이유 코드 (REQ-PBG-007 — 서로 구분)
# ---------------------------------------------------------------------------
REASON_INSUFFICIENT_HISTORY = "insufficient_history"          # 주봉 값(NULL)·CHG_3M 없음
REASON_MISSING_REFERENCE_BAR = "missing_reference_bar"        # 4칸 전 격자 막대 없음
REASON_MISSING_4BAR_VALUE = "missing_4bar_value"              # 4칸 전 막대 SMA30 NULL
REASON_WEEKLY_SMA30_UNAVAILABLE = "weekly_sma30_unavailable"  # DB에 SMA30 열 없음
REASON_DAILY_DB_UNAVAILABLE = "daily_db_unavailable"          # 일봉 DB 경로 없음
REASON_DAILY_ROW_MISSING = "daily_row_missing"                # 기준일 일봉 행 없음
REASON_FROM_SMA50_NULL = "from_sma50_null"                    # 행은 있으나 FromSMA50 NULL
REASON_NO_EVALUABLE_COMPONENTS = "no_evaluable_components"    # 평가 가능 성분 0개
REASON_CALC_UNAVAILABLE = "calc_unavailable"                  # 계산 예외 격리(REQ-PBG-015)

POSITION_ABOVE, POSITION_EQUAL, POSITION_BELOW = "above", "equal", "below"
SLOPE_RISING, SLOPE_FLAT, SLOPE_FALLING = "rising", "flat", "falling"
LEVEL_NONE, LEVEL_EXTENDED, LEVEL_OVERHEATED = "none", "extended", "overheated"


def _mv(value: float | None, reason: str | None = None) -> dict[str, Any]:
    """숫자 결측 3상태. 반올림은 조립 단계에서 1회만 한다(응답 규칙 RK-2 관용)."""
    if value is None:
        return {"value": None, "reason": reason or REASON_INSUFFICIENT_HISTORY}
    return {"value": round(value, 2), "reason": None}


def _sv(value: str | None, reason: str | None = None) -> dict[str, Any]:
    """문자열 결측 3상태(위치·기울기 상태·단계)."""
    if value is None:
        return {"value": None, "reason": reason or REASON_INSUFFICIENT_HISTORY}
    return {"value": value, "reason": None}


# ---------------------------------------------------------------------------
# 순수 계산 (요구 REQ-PBG-003·004·009·011)
# ---------------------------------------------------------------------------

def sma30_position(
    close: float | None, sma30: float | None,
) -> tuple[str | None, float | None]:
    """종가의 30주선 위치 3상태와 거리(%). (B5) 같음은 실재 — 아래로 합치지 않는다."""
    if close is None or sma30 is None or sma30 == 0:
        return None, None
    dist = (close - sma30) / sma30 * 100
    if close > sma30:
        return POSITION_ABOVE, dist
    if close < sma30:
        return POSITION_BELOW, dist
    return POSITION_EQUAL, 0.0


def sma30_slope_4w_pct(
    sma30_now: float | None, sma30_prev: float | None,
) -> float | None:
    """4칸 규칙 기울기(%): ``SMA30[T]/SMA30[T-4] - 1`` 의 백분율."""
    if sma30_now is None or sma30_prev is None or sma30_prev == 0:
        return None
    return (sma30_now - sma30_prev) / sma30_prev * 100


def slope_state(slope_pct: float | None) -> str | None:
    """기울기 3상태 — ±1% 경계 포함(D6): ≥+1% 상승, ≤-1% 하락, 그 외 보합."""
    if slope_pct is None:
        return None
    if slope_pct >= SLOPE_FLAT_BAND_PCT:
        return SLOPE_RISING
    if slope_pct <= -SLOPE_FLAT_BAND_PCT:
        return SLOPE_FALLING
    return SLOPE_FLAT


def deviation_pct(close: float | None, sma10: float | None) -> float | None:
    """주봉 10주선 이격(%): ``(close - SMA10) / SMA10 * 100``. 0·NULL 분모는 결측."""
    if close is None or sma10 is None or sma10 == 0:
        return None
    return (close - sma10) / sma10 * 100


def overheat_level(
    from_sma50_pct: float | None,
    dev_from_sma10_pct: float | None,
    chg_3m_pct: float | None,
) -> tuple[str | None, str | None, int]:
    """과열 단계 집계(D8 — 연장=정확히 1개 도달, 과열=2개 이상, 경계 ≥ 포함).

    Returns:
        ``(단계, 결측 이유, 평가 가능 성분 수)``. 결측 성분은 도달로도 미도달로도
        세지 않고 ``evaluated`` 수로만 나타난다(REQ-PBG-011).
    """
    evaluated = 0
    hits = 0
    for value, threshold in (
        (from_sma50_pct, FROM_SMA50_THRESHOLD_PCT),
        (dev_from_sma10_pct, DEV_FROM_SMA10_THRESHOLD_PCT),
        (chg_3m_pct, CHG_3M_THRESHOLD_PCT),
    ):
        if value is None:
            continue
        evaluated += 1
        if value >= threshold:
            hits += 1
    if evaluated == 0:
        return None, REASON_NO_EVALUABLE_COMPONENTS, 0
    if hits == 0:
        return LEVEL_NONE, None, evaluated
    if hits == 1:
        return LEVEL_EXTENDED, None, evaluated
    return LEVEL_OVERHEATED, None, evaluated


def prev4_grid_date(grid_dates: list[str], ref_date: str) -> str | None:
    """정규 격자 **위치** 기준 4칸 전 날짜 (REQ-PBG-005).

    일수 기준 ``anchor(…, 28)`` 과 달라 미완성 최신 주에서도 규칙이 같다(B3 —
    research.md §3, 저장 ``SMA40_Trend_1M`` 을 오차 0으로 재현하는 규칙).
    """
    try:
        idx = grid_dates.index(ref_date)
    except ValueError:
        return None
    if idx < 4:
        return None
    return grid_dates[idx - 4]


# ---------------------------------------------------------------------------
# 조회 층 — 날짜 단위 일괄 (REQ-PBG-015: 주봉 ≤2, 일봉 ≤1)
# ---------------------------------------------------------------------------

def fetch_sma30_by_name(
    conn: sqlite3.Connection, date: str,
) -> dict[str, float | None]:
    """기준일 주봉 SMA30 지도. 열이 없으면 ``sqlite3.OperationalError`` 가 올라간다."""
    rows = conn.execute(
        "SELECT Name, SMA30 FROM stock_prices WHERE Date = ?", (date,)).fetchall()
    return {r[0]: (None if r[1] is None else float(r[1])) for r in rows}


def fetch_from_sma50_by_name(
    db_path: str | None, date: str,
) -> dict[str, float | None] | None:
    """기준일 일봉 FromSMA50 지도(단위 % — 저장값 그대로, ×100 금지).

    Returns:
        ``None`` 은 일봉 DB 경로가 없다는 뜻(전 종목 ``daily_db_unavailable``).
    """
    if not db_path:
        return None
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        rows = conn.execute(
            "SELECT Name, FromSMA50 FROM stock_prices WHERE Date = ?", (date,)).fetchall()
    finally:
        conn.close()
    return {r[0]: (None if r[1] is None else float(r[1])) for r in rows}


# ---------------------------------------------------------------------------
# 배지 묶음 조립
# ---------------------------------------------------------------------------

def _stage_basis(
    row: dict[str, Any], ma_weeks: int = 40,
) -> dict[str, Any]:
    """판정 근거(REQ-PBG-001) — 분류기가 읽은 같은 행의 값. 기울기는 저장 열 × 100.

    SPEC-STAGE-MA-001 REQ-S30-009 (D6) — 30주 분류 입력에서는 ``SMA40``·
    ``SMA40_slope`` 자리에 SMA30 값·16칸 기울기가 들어 있으므로 이 함수는
    자리 값을 그대로 읽고, ``ma_weeks`` 로 사용한 기간을 알린다(기본 40 = 현재).
    """
    close = row.get("Close")
    sma10 = row.get("SMA10")
    sma40 = row.get("SMA40")
    slope_decimal = row.get("SMA40_slope")  # 저장 열 SMA40_Trend_4M (비율)
    if close is None or sma10 is None or sma40 is None:
        # 응답에 들어가는 종목은 SMA10·SMA40 이 있는 것이므로 실제로는 오지 않는 가지.
        mv_close = _mv(float(close)) if close is not None else _mv(None)
        mv_s10 = _mv(float(sma10)) if sma10 is not None else _mv(None)
        mv_s40 = _mv(float(sma40)) if sma40 is not None else _mv(None)
        return {
            "close": mv_close, "sma10": mv_s10, "sma40": mv_s40,
            "sma40_slope_pct": (_mv(float(slope_decimal) * 100)
                                if slope_decimal is not None else _mv(None)),
            "dist_from_sma10_pct": _mv(None),
            "dist_from_sma40_pct": _mv(None),
            "ma_weeks": ma_weeks,
        }
    return {
        "close": _mv(float(close)),
        "sma10": _mv(float(sma10)),
        "sma40": _mv(float(sma40)),
        "sma40_slope_pct": (_mv(float(slope_decimal) * 100)
                            if slope_decimal is not None else _mv(None)),
        "dist_from_sma10_pct": _mv(deviation_pct(float(close), float(sma10))),
        "dist_from_sma40_pct": _mv(deviation_pct(float(close), float(sma40))),
        "ma_weeks": ma_weeks,
    }


def _weekly30(
    close: float | None,
    sma30_now: float | None,
    sma30_prev: float | None,
    prev4_date: str | None,
    sma30_column_ok: bool,
) -> dict[str, Any]:
    """30주 성분(REQ-PBG-003·004·005·007). 결측 이유를 경로별로 구분한다."""
    if not sma30_column_ok:
        # (라) — 테이블 정의에 SMA30 열이 없다(동결 픽스처 포함 11개 파일 모양).
        r = REASON_WEEKLY_SMA30_UNAVAILABLE
        return {
            "sma30": _mv(None, r), "position": _sv(None, r),
            "dist_from_sma30_pct": _mv(None, r),
            "sma30_slope_4w_pct": _mv(None, r), "slope_state": _sv(None, r),
        }
    if sma30_now is None:
        # (가) — 기준 주봉 행이 없거나 그 행의 SMA30 이 NULL(신규 상장 등).
        r = REASON_INSUFFICIENT_HISTORY
        return {
            "sma30": _mv(None, r), "position": _sv(None, r),
            "dist_from_sma30_pct": _mv(None, r),
            "sma30_slope_4w_pct": _mv(None, r), "slope_state": _sv(None, r),
        }
    position, dist = sma30_position(close, sma30_now)
    if prev4_date is None:
        # (다) — 4칸 전 격자 막대가 없다(휴장 결주·이력 부족).
        r = REASON_MISSING_REFERENCE_BAR
        return {
            "sma30": _mv(sma30_now), "position": _sv(position),
            "dist_from_sma30_pct": _mv(dist),
            "sma30_slope_4w_pct": _mv(None, r), "slope_state": _sv(None, r),
        }
    if sma30_prev is None:
        # (나) — 4칸 전 막대는 있으나 그 SMA30 이 NULL.
        r = REASON_MISSING_4BAR_VALUE
        return {
            "sma30": _mv(sma30_now), "position": _sv(position),
            "dist_from_sma30_pct": _mv(dist),
            "sma30_slope_4w_pct": _mv(None, r), "slope_state": _sv(None, r),
        }
    slope = sma30_slope_4w_pct(sma30_now, sma30_prev)
    return {
        "sma30": _mv(sma30_now), "position": _sv(position),
        "dist_from_sma30_pct": _mv(dist),
        "sma30_slope_4w_pct": _mv(slope), "slope_state": _sv(slope_state(slope)),
    }


def _overheat(
    from_sma50_pct: float | None, from_sma50_reason: str | None,
    dev_pct: float | None, chg_3m_pct: float | None,
) -> dict[str, Any]:
    """과열 성분 3개와 단계(REQ-PBG-008~011)."""
    level, level_reason, evaluated = overheat_level(
        from_sma50_pct, dev_pct, chg_3m_pct)
    return {
        "from_sma50_pct": _mv(from_sma50_pct, from_sma50_reason),
        "dev_from_sma10_pct": _mv(dev_pct),
        "chg_3m_pct": _mv(chg_3m_pct),
        "level": _sv(level, level_reason),
        "evaluated": evaluated,
    }


def missing_badges(reason: str, ma_weeks: int = 40) -> dict[str, Any]:
    """전체 배지를 한 이유의 결측으로 만든다(REQ-PBG-015 예외 격리 경로).

    SPEC-STAGE-MA-001 — 결측 배지도 응답이 선택한 기간을 알려야 한다
    (REQ-S30-009, D6 — 결측 배지가 40주선 근거로 잘못 표시되는 오류 방지).
    """
    return {
        "stage_basis": {
            "close": _mv(None, reason), "sma10": _mv(None, reason),
            "sma40": _mv(None, reason), "sma40_slope_pct": _mv(None, reason),
            "dist_from_sma10_pct": _mv(None, reason),
            "dist_from_sma40_pct": _mv(None, reason),
            "ma_weeks": ma_weeks,
        },
        "weekly30": {
            "sma30": _mv(None, reason), "position": _sv(None, reason),
            "dist_from_sma30_pct": _mv(None, reason),
            "sma30_slope_4w_pct": _mv(None, reason), "slope_state": _sv(None, reason),
        },
        "overheat": {
            "from_sma50_pct": _mv(None, reason),
            "dev_from_sma10_pct": _mv(None, reason),
            "chg_3m_pct": _mv(None, reason),
            "level": _sv(None, reason), "evaluated": None,
        },
    }


# @MX:NOTE: [AUTO] SPEC-PRICE-BADGES-001 REQ-PBG-015 — 이 입구가 일으키는 질의는
#   주봉 ≤2(기준일·4칸 전 SMA30), 일봉 ≤1(FromSMA50)로 상수다(backend/tests/
#   test_price_badges_api.py::test_query_count_ac014 가 고정). 종목별 조회를
#   여기에 추가하면 조회 상한 계약(AC-PBG-014)이 깨진다.
def compute_price_badges(
    stock_rows: list[dict[str, Any]],
    weekly_db_path: str,
    grid_dates: list[str],
    ref_date: str,
    daily_db_path: str | None,
    chg_3m_by_name: dict[str, float | None] | None = None,
    ma_weeks: int = 40,
) -> dict[str, dict[str, Any]]:
    """분류 입력 행들에 배지 묶음을 붙인다 — 종목 이름 지도로 반환.

    Args:
        stock_rows: ``_load_stocks_for_classification`` 의 같은 행 꼴
            (``Name``·``Close``·``SMA10``·``SMA40``·``SMA40_slope``). 30주
            분류 입력이면 ``SMA40`` 자리에 SMA30 값이 들어 있다 — 이 함수는
            자리 값을 그대로 읽는다(SPEC-STAGE-MA-001 REQ-S30-009).
        weekly_db_path: 주봉 DB 경로 — SMA30 기준일·4칸 전 두 조회가 이 DB로 연다.
        grid_dates: 정규 주간 격자 날짜 목록(미완성 최신 바 포함, 오름차순).
        ref_date: 기준일(격자 최신 바).
        daily_db_path: 일봉 DB 경로(``None`` 이면 FromSMA50 은 전 종목 결측).
        chg_3m_by_name: 응답이 이미 계산한 ``chg_3m``(% — REQ-PBG-010, 같은 값 재사용).
        ma_weeks: 분류 기준 이동평균 기간(30|40, 기본 40 — stage_basis 의
            ``ma_weeks`` 필드 값).
    """
    chg_map = chg_3m_by_name or {}
    prev4_date = prev4_grid_date(grid_dates, ref_date)

    sma30_column_ok = True
    sma30_now_map: dict[str, float | None] = {}
    sma30_prev_map: dict[str, float | None] = {}
    conn = sqlite3.connect(weekly_db_path, check_same_thread=False)
    try:
        sma30_now_map = fetch_sma30_by_name(conn, ref_date)
    except sqlite3.OperationalError as exc:
        # (라) — SMA30 열이 없는 DB(동결 픽스처 포함). 두 번째 주봉 조회는 생략한다.
        sma30_column_ok = False
        logger.warning("주봉 SMA30 조회 실패 — 30주 성분은 결측 처리: %s", exc)
    else:
        if prev4_date is not None:
            sma30_prev_map = fetch_sma30_by_name(conn, prev4_date)
    finally:
        conn.close()

    from_sma50_map = fetch_from_sma50_by_name(daily_db_path, ref_date)

    out: dict[str, dict[str, Any]] = {}
    for row in stock_rows:
        name = str(row.get("Name", ""))
        sma30_now = sma30_now_map.get(name) if sma30_column_ok else None
        sma30_prev = sma30_prev_map.get(name) if sma30_column_ok else None

        from_sma50_pct: float | None = None
        from_sma50_reason: str | None
        if from_sma50_map is None:
            from_sma50_reason = REASON_DAILY_DB_UNAVAILABLE
        elif name not in from_sma50_map:
            from_sma50_reason = REASON_DAILY_ROW_MISSING
        else:
            value = from_sma50_map.get(name)
            if value is None:
                from_sma50_reason = REASON_FROM_SMA50_NULL
            else:
                from_sma50_pct = value  # % 단위 저장값 그대로(D7·AC-PBG-008)
                from_sma50_reason = None

        close = row.get("Close")
        sma10 = row.get("SMA10")
        dev_pct = deviation_pct(
            float(close), float(sma10)) if close is not None and sma10 else None
        chg_3m_pct = chg_map.get(name)

        out[name] = {
            "stage_basis": _stage_basis(row, ma_weeks),
            "weekly30": _weekly30(
                close, sma30_now, sma30_prev, prev4_date, sma30_column_ok),
            "overheat": _overheat(from_sma50_pct, from_sma50_reason, dev_pct, chg_3m_pct),
        }
    return out
