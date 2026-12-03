"""30주선(SMA30) Stage 분류 입력 — SPEC-STAGE-MA-001.

분류기(:mod:`my_chart.analysis.stage_classifier`)가 SMA40 대신 SMA30(과 격자
위치 기준 16칸 기울기)을 읽게 하는 선택 경로의 엔진 조각. 주봉 DB 스키마·적재
파이프라인은 바꾸지 않는다(D1 권장안 — 응답 단계 계산, 운영 DB 재생성 불필요).

계약:
  * ``classify_stage``·``classify_stage_or_none`` 시그니처 불변(REQ-S30-005).
    30주 입력은 저장 열 ``SMA40``·``SMA40_slope`` **자리**에 SMA30 값·16칸 기울기를
    넣는 방식으로 매개변수화한다(plan §C 2행).
  * 30주 기울기는 정규 주간 격자의 **위치 기준 16칸 전** 날짜 값으로 계산한다
    (REQ-S30-004 — 저장 ``SMA40_Trend_4M`` 을 재현하는 규칙, 일수 112일이 아님).
  * NULL 기울기를 0으로 접지 않는다(REQ-S30-006, D7 권장안) — 결측은 사유 코드와
    함께 분류 불가다. 40주 로더의 "NULL 기울기 → 0.0" 비대칭은 30주가 이어받지
    않는다.
  * 30주 입력 조회는 날짜 단위 일괄(기준일 + 16칸 전, 2회)이며 종목 수에 따라
    질의 수가 늘지 않는다(REQ-S30-010).
"""

from __future__ import annotations

import sqlite3
from typing import Any

# 분류 기준 이동평균 기간(주) — REQ-S30-001. 40주는 기존 동작(저장 열)이다.
MA_WEEKS_CHOICES = (30, 40)

# REQ-S30-004 — 30주 기울기의 격자 위치 간격(16주 변화율).
SLOPE_PREV_GRID_STEPS = 16

# 분류 불가 사유 코드(엔진 반환 — 응답 사유는 t49 형식 "insufficient_history" 1값을
# 쓰므로 이 코드는 경로 구분·진단용이다. AC-S30-005 단언 대상).
REASON_MISSING_SMA30 = "missing_sma30"            # (가) 기준일 SMA30 NULL
REASON_NO_REFERENCE_BAR = "no_reference_bar"      # (나) 격자 16칸 전 날짜 없음
REASON_MISSING_REFERENCE_BAR = "missing_reference_bar"  # (다) 16칸 전 행 없음
REASON_REFERENCE_SMA30_NULL = "reference_sma30_null"    # (라) 16칸 전 SMA30 NULL
REASON_MISSING_SMA10 = "missing_sma10"            # (마) SMA10 NULL

# 지수 행 — stage_classifier._INDEX_NAMES 과 같은 집합(독립 정의로 순환 import 회피).
_INDEX_NAMES = frozenset({"KOSPI", "KOSDAQ"})


def prev_n_grid_date(
    grid_dates: list[str], ref_date: str, n: int = SLOPE_PREV_GRID_STEPS,
) -> str | None:
    """정규 주간 격자의 **위치 기준 N칸 전** 날짜(REQ-S30-004).

    Args:
        grid_dates: 정규 격자 날짜 목록(오름차순 — ``compute_weekly_grid().dates``).
        ref_date: 기준일(격자 안의 날짜여야 한다).
        n: 뒤로 간 바 수. 저장 ``SMA40_Trend_4M``(40주선 16주 변화율)을 재현하는
            값은 16이다.

    Returns:
        N칸 전 날짜. 기준일이 격자에 없거나 인덱스가 N 미만이면 ``None``.
    """
    try:
        idx = grid_dates.index(ref_date)
    except ValueError:
        return None
    if idx < n:
        return None
    return grid_dates[idx - n]


def load_sma30_classification_inputs(
    conn: sqlite3.Connection, date: str, grid_dates: list[str],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """30주 분류 입력 행과 결측 사유 지도(날짜 단위 일괄 질의, 2회).

    반환 행은 :func:`~my_chart.analysis.stage_classifier._load_stocks_for_classification`
    의 dict 꼴이다 — ``SMA40`` 자리에 SMA30 값, ``SMA40_slope`` 자리에
    ``SMA30[T]/SMA30[T−16] − 1`` 기울기. 결측 경로는 ``SMA40``·``SMA40_slope``
    에 ``None`` 을 두고 ``reasons[name]`` 에 사유 코드를 남긴다(0으로 접지 않음).
    분류 가능 종목은 ``reasons`` 에 없다.
    """
    prev_date = prev_n_grid_date(grid_dates, date)

    # 질의 1회 — 기준일 행(SMA30 포함).
    rows = conn.execute(
        """SELECT sp.Name, sp.Close, sp.SMA10, sp.SMA30,
                  sp.SMA40_Trend_4M, sp.CHG_1M, sp.Volume, sp.VolumeSMA10,
                  rs.RS_12M_Rating, rs.RS_1M_Rating
           FROM stock_prices sp
           LEFT JOIN relative_strength rs
             ON sp.Name = rs.Name AND sp.Date = rs.Date
           WHERE sp.Date = ?
           ORDER BY sp.Name""",
        (date,),
    ).fetchall()

    # 질의 2회 — 16칸 전 날짜의 SMA30(종목 수 무관 일괄).
    prev_sma_map: dict[str, float | None] = {}
    reason_no_ref = REASON_NO_REFERENCE_BAR if prev_date is None else None
    if prev_date is not None:
        prev_rows = conn.execute(
            "SELECT Name, SMA30 FROM stock_prices WHERE Date = ?", (prev_date,)
        ).fetchall()
        prev_sma_map = {r[0]: r[1] for r in prev_rows}

    stocks: list[dict[str, Any]] = []
    reasons: dict[str, str] = {}
    for r in rows:
        name = r[0]
        if name in _INDEX_NAMES:
            continue
        sma30 = r[3]
        prev = prev_sma_map.get(name)

        if r[2] is None:  # SMA10 NULL — (마)
            reason = REASON_MISSING_SMA10
        elif sma30 is None:  # (가)
            reason = REASON_MISSING_SMA30
        elif reason_no_ref is not None:  # (나)
            reason = REASON_NO_REFERENCE_BAR
        elif name not in prev_sma_map:  # (다)
            reason = REASON_MISSING_REFERENCE_BAR
        elif prev is None:  # (라)
            reason = REASON_REFERENCE_SMA30_NULL
        else:
            reason = None

        if reason is not None:
            reasons[name] = reason

        slope: float | None
        if reason is not None:
            slope = None  # REQ-S30-006 — NULL 기울기를 0으로 접지 않는다(D7)
        else:
            slope = (float(sma30) - float(prev)) / float(prev)

        stocks.append({
            "Name": name,
            "Close": r[1],
            "SMA10": r[2],
            "SMA40": sma30,          # 분류기의 SMA40 자리에 SMA30 값을 넣는다
            "SMA40_slope": slope,    # 기울기 자리에 16칸 기울기
            "CHG_1M": r[5],
            "Volume": r[6],
            "VolumeSMA10": r[7],
            "RS_12M_Rating": r[8],
            "RS_1M_Rating": r[9],
        })
    return stocks, reasons
