"""Stage classification engine for Weinstein stage analysis.

Classifies individual stocks into Stage 1 (Base), Stage 2 (Advance),
Stage 3 (Top), Stage 4 (Decline) based on weekly price data.

Per SPEC-TOPDOWN-001A R5-R6.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

# Index names excluded from classification
_INDEX_NAMES = frozenset({"KOSPI", "KOSDAQ"})

# Stage 2 entry criteria thresholds per SPEC R6
_STAGE2_ENTRY_RS_MIN = 70.0       # RS_12M_Rating >= 70
_STAGE2_ENTRY_VOLUME_RATIO = 1.5  # Volume > VolumeSMA10 * 1.5

# Stage classification thresholds per SPEC R5
_STAGE4_SLOPE_THRESHOLD = -0.01   # SMA200_slope < -1%
_STAGE2_SLOPE_THRESHOLD = 0.005   # SMA200_slope > 0.5%
_STAGE2_RS_STRONG = 60.0          # RS > 60 → Stage 2 Strong
_STAGE3_PROXIMITY = 0.07          # Close within SMA200 ±7%
_STAGE3_SLOPE_MAX = 0.02          # SMA200 slope 둔화 기준 (±2%)
_STAGE1_SLOPE_FLAT = 0.005        # abs(SMA200_slope) < 0.5%
_STAGE1_PROXIMITY = 0.05          # Close within SMA200 ±5%

# @MX:NOTE: [AUTO] SPEC-STAGE-EARLY-SLOPE-001 — 기본 분기 기울기 문턱. 종가가 장기선
#   위여도 16주 기울기가 이 값보다 가파르게 내려가면(하락 추세 속 반등) Stage 2 Early
#   대신 Stage 4 Rebound 로 내보낸다. 단위는 비율(-0.10 = -10%). 근거: 과거 성과에서
#   -10%~-5% 구간은 정식 Stage 2 와 성과가 같고 -10% 미만부터 뚜렷이 갈린다(research §3).
#   경계(= -0.10)는 Early 다. 30주·40주 공통(결정 D1~D4).
_EARLY_REBOUND_SLOPE = -0.10


@dataclass
class StageResult:
    """Stage classification result for a single stock."""

    name: str
    stage: int               # 1, 2, 3, or 4
    detail: str              # e.g., "Stage 2 Strong", "Stage 4"
    sma50_proxy: float = 0.0  # weekly SMA10
    sma200_proxy: float = 0.0  # weekly SMA40
    sma200_slope: float = 0.0
    rs_12m: float = 0.0
    chg_1m: float = 0.0
    # t52 — 평균 거래량(10주선)이 없는 종목(NULL·0 이하)은 None 이다. 거짓 배수
    # (거래량 그 자체)를 내보내지 않는다(sector_advanced AC-SAG-028 규칙과 같은 규칙).
    volume_ratio: float | None = None
    close: float = 0.0


def _compute_slope(current: float, prev: float) -> float:
    """Compute 4-week slope: (current - prev) / prev."""
    if prev == 0:
        return 0.0
    return (current - prev) / prev


def classify_stage(stock_row: dict[str, Any]) -> StageResult:
    """Classify a single stock into Weinstein Stage 1-4 per SPEC R5.

    Priority order (highest priority first):
    1. Stage 4 (Decline): Close < SMA50_proxy AND Close < SMA200_proxy AND slope < -1%
    2. Stage 2 (Advance): Close > SMA50_proxy AND Close > SMA200_proxy AND SMA50 > SMA200 AND slope > 0.5%
       - Stage 2 Strong: RS_12M_Rating > 60
       - Stage 2 Weak: RS_12M_Rating <= 60
    3. Stage 3 (Top): Close near SMA200 (±3%) AND SMA200 flattening AND SMA50 declining
    4. Stage 1 (Base): abs(SMA200_slope) < 0.5% AND Close within SMA200 ±5%
    5. Default: Close > SMA200 → Stage 2 Early (단, 16주 기울기가 -10%보다 가파르게
       내려가면 하락 추세 속 반등으로 Stage 4 Rebound); else → Stage 4 Late

    Args:
        stock_row: Dict with keys: Name, Close, SMA10, SMA40, SMA40_slope,
                   RS_12M_Rating, CHG_1M, Volume, VolumeSMA10.

    Returns:
        StageResult with stage number and detail description.
    """
    name = str(stock_row.get("Name", ""))
    close = float(stock_row.get("Close", 0.0) or 0.0)
    sma50_proxy = float(stock_row.get("SMA10", 0.0) or 0.0)   # weekly SMA10 ≈ 50-day
    sma200_proxy = float(stock_row.get("SMA40", 0.0) or 0.0)  # weekly SMA40 ≈ 200-day
    sma40_slope = float(stock_row.get("SMA40_slope", 0.0) or 0.0)
    rs_12m = float(stock_row.get("RS_12M_Rating", 0.0) or 0.0)
    chg_1m = float(stock_row.get("CHG_1M", 0.0) or 0.0)
    volume = float(stock_row.get("Volume", 0.0) or 0.0)
    # t52 — 평균 거래량이 없는 종목(NULL·0 이하)은 배수를 내보내지 않는다. 분모를
    # 1.0 으로 접으면 배수가 거래량 그 자체가 되었다(동원파츠·래블업 12-02 실측).
    # t59 — 다만 평균이 0 이하인 종목은 신규 상장(평균 NULL)과 거래정지(평균 0,
    # 최근 거래량 0)가 섞여 있었다. 거래정지는 병합 전 표시인 0.0 으로 돌아가고,
    # 재개 직후(거래량 > 0)는 결측(None)을 유지한다. 0.0 은 진입 후보 조건
    # (≥1.5)을 자연히 미충족한다.
    raw_volume_sma10 = stock_row.get("VolumeSMA10")
    if raw_volume_sma10 is None:
        # 평균 자체가 없는 신규 상장은 거래량과 무관하게 결측이다(2026-12-04
        # 결정 — 리더 검토 46fa565 정정: NULL 은 항상 null 이다).
        volume_ratio: float | None = None
    elif float(raw_volume_sma10) <= 0:
        # 거래정지(평균 0 이하 + 거래량 ≤ 0)는 병합 전 표시인 0.0 으로 돌아가고,
        # 재개 직후(거래량 > 0)는 결측을 유지한다. 0.0 은 진입 후보 조건
        # (≥1.5)을 자연히 미충족한다.
        volume_ratio: float | None = 0.0 if volume <= 0 else None
    else:
        volume_ratio = volume / float(raw_volume_sma10)

    # --- Priority 1: Stage 4 (Decline) ---
    # Close < SMA50_proxy AND Close < SMA200_proxy AND SMA200_slope < -1%
    if (sma50_proxy > 0 and close < sma50_proxy
            and sma200_proxy > 0 and close < sma200_proxy
            and sma40_slope < _STAGE4_SLOPE_THRESHOLD):
        return StageResult(
            name=name, stage=4, detail="Stage 4",
            sma50_proxy=sma50_proxy, sma200_proxy=sma200_proxy,
            sma200_slope=sma40_slope, rs_12m=rs_12m,
            chg_1m=chg_1m, volume_ratio=volume_ratio, close=close,
        )

    # --- Priority 2: Stage 2 (Advance) ---
    # Close > SMA50_proxy AND Close > SMA200_proxy
    # AND SMA50 > SMA200 (Golden Cross) AND SMA200_slope > 0.5%
    if (sma50_proxy > 0 and close > sma50_proxy
            and sma200_proxy > 0 and close > sma200_proxy
            and sma50_proxy > sma200_proxy
            and sma40_slope > _STAGE2_SLOPE_THRESHOLD):
        if rs_12m > _STAGE2_RS_STRONG:
            detail = "Stage 2 Strong"
        else:
            detail = "Stage 2 Weak"
        return StageResult(
            name=name, stage=2, detail=detail,
            sma50_proxy=sma50_proxy, sma200_proxy=sma200_proxy,
            sma200_slope=sma40_slope, rs_12m=rs_12m,
            chg_1m=chg_1m, volume_ratio=volume_ratio, close=close,
        )

    # --- Priority 3: Stage 3 (Top) ---
    # Weinstein Stage 3: 상승 추세가 둔화되며 천장을 형성하는 구간
    # 조건: Close가 SMA200 근처 (±7%) AND SMA200 slope가 둔화 (±2%) AND
    #        SMA50 < SMA200 (골든크로스 해제, 하락 전환 시작)
    if sma200_proxy > 0:
        proximity_to_sma200 = abs(close - sma200_proxy) / sma200_proxy
        sma50_declining = sma50_proxy < sma200_proxy

        if (proximity_to_sma200 <= _STAGE3_PROXIMITY
                and abs(sma40_slope) <= _STAGE3_SLOPE_MAX
                and sma50_declining):
            return StageResult(
                name=name, stage=3, detail="Stage 3",
                sma50_proxy=sma50_proxy, sma200_proxy=sma200_proxy,
                sma200_slope=sma40_slope, rs_12m=rs_12m,
                chg_1m=chg_1m, volume_ratio=volume_ratio, close=close,
            )

    # --- Priority 4: Stage 1 (Base) ---
    # abs(SMA200_slope) < 0.5% AND Close within SMA200 ±5%
    if sma200_proxy > 0:
        proximity_to_sma200 = abs(close - sma200_proxy) / sma200_proxy
        if (abs(sma40_slope) < _STAGE1_SLOPE_FLAT
                and proximity_to_sma200 <= _STAGE1_PROXIMITY):
            return StageResult(
                name=name, stage=1, detail="Stage 1",
                sma50_proxy=sma50_proxy, sma200_proxy=sma200_proxy,
                sma200_slope=sma40_slope, rs_12m=rs_12m,
                chg_1m=chg_1m, volume_ratio=volume_ratio, close=close,
            )

    # --- Priority 5: Default ---
    if sma200_proxy > 0 and close > sma200_proxy:
        # SPEC-STAGE-EARLY-SLOPE-001 — 선 위 종목이라도 16주 기울기가 -10%보다 가파르게
        # 내려가면 하락 추세 속 반등이다(레인보우로보틱스 12-03: 30주선 -21.2%인데
        # Stage 2 Early). 경계(= -0.10)는 Early 다(결정 D3).
        if sma40_slope < _EARLY_REBOUND_SLOPE:
            stage, detail = 4, "Stage 4 Rebound"
        else:
            stage, detail = 2, "Stage 2 Early"
    else:
        stage, detail = 4, "Stage 4 Late"

    return StageResult(
        name=name, stage=stage, detail=detail,
        sma50_proxy=sma50_proxy, sma200_proxy=sma200_proxy,
        sma200_slope=sma40_slope, rs_12m=rs_12m,
        chg_1m=chg_1m, volume_ratio=volume_ratio, close=close,
    )


# @MX:NOTE: [AUTO] SPEC-SECTOR-AGGREGATION-001 REQ-SAG-023/AC-SAG-026 — SMA40/SMA10
#   결측 종목은 "분류 불가"로 분모에서 제외해야 한다. classify_stage() 자체는
#   SPEC-TOPDOWN-001A 소관이라 그 시그니처(항상 int stage 반환)를 바꾸지 않고,
#   결측 판정을 이 얇은 래퍼로 추가한다.
def classify_stage_or_none(stock_row: dict[str, Any]) -> tuple[int | None, str | None]:
    """``SMA10``/``SMA40`` 가 NULL 이면 ``(None, None)``, 아니면 :func:`classify_stage` 위임.

    Returns:
        ``(stage, detail)``. 분류 불가(결측)면 ``(None, None)`` — 호출부가
        ``reason:"insufficient"`` 를 부여하고 분모에서 제외한다.
    """
    if stock_row.get("SMA10") is None or stock_row.get("SMA40") is None:
        return None, None
    # SPEC-STAGE-MA-001 REQ-S30-006 (D7) — 30주 입력에서 기울기가 None(16칸 전
    # 격자·행·SMA30 결측)이면 분류 불가다. NULL 기울기를 0으로 접지 않는다.
    # 40주 로더는 NULL 기울기를 0.0 으로 접어 이 검사에 걸리지 않는다(기존 비대칭).
    if stock_row.get("SMA40_slope") is None:
        return None, None
    result = classify_stage(stock_row)
    return result.stage, result.detail


# @MX:ANCHOR: [AUTO] 주간 Stage 분류 입력의 단일 원천 — classify_all·screen_stage2_entry·
#   stage_service·sector_detail_service·scripts/rs_eval/stage2_ratio_eval.py가 호출한다.
# @MX:REASON: 반환 dict 키(RS_12M_Rating·RS_1M_Rating 등)가 호출부 계약이다. RS_1M_Rating은
#   운영 스키마(REQ-RSR-009)의 컬럼이므로 부재 허용 분기를 두지 않는다(SPEC-RS-REBALANCE-001 REQ-RSR-012).
def _load_stocks_for_classification(
    conn: sqlite3.Connection,
    date: str,
    ma_weeks: int = 40,
    grid_dates: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Load weekly stock data with RS ratings for stage classification.

    ``RS_1M_Rating``(REQ-RSR-012)은 같은 주차 값이며 RS 행이 없으면 ``None`` 이다.

    SPEC-STAGE-MA-001 — ``ma_weeks=30`` 이면 :mod:`my_chart.analysis.stage_ma` 의
    SMA30 로더(격자 위치 16칸 기울기, NULL 기울기 접지 않음)로 입력을 만든다.
    ``grid_dates`` 는 정규 주간 격자 날짜(오름차순)로 30주일 때 필수다. 40주(기본)
    는 저장 열 SMA40·SMA40_Trend_4M 을 읽는 기존 동작 그대로다.
    """
    if ma_weeks == 30:
        from my_chart.analysis.stage_ma import load_sma30_classification_inputs

        if grid_dates is None:
            raise ValueError(
                "ma_weeks=30 은 grid_dates(정규 주간 격자 날짜)가 필요하다")
        stocks, _reasons = load_sma30_classification_inputs(conn, date, grid_dates)
        return stocks
    # Get base stock data
    rows = conn.execute(
        """SELECT sp.Name, sp.Close, sp.SMA10, sp.SMA40,
                  sp.SMA40_Trend_4M, sp.CHG_1M, sp.Volume, sp.VolumeSMA10,
                  rs.RS_12M_Rating, rs.RS_1M_Rating
           FROM stock_prices sp
           LEFT JOIN relative_strength rs
             ON sp.Name = rs.Name AND sp.Date = rs.Date
           WHERE sp.Date = ?
           ORDER BY sp.Name""",
        (date,),
    ).fetchall()

    result = []
    for r in rows:
        name = r[0]
        if name in _INDEX_NAMES:
            continue
        # SMA40_Trend_4M은 SMA40의 4개월 추세 slope 값 (이미 비율로 계산됨).
        # t58 — NULL(40주선 생긴 지 16주 미만 신규 상장)은 0.0 으로 접지 않고 그대로
        # None 을 넘긴다. classify_stage_or_none 이 (None, None) 분류 불가로 판정하고
        # screen_stage2_entry 후보에서도 빠진다(30주 로더와 같은 규칙, 사용자 결정
        # 2026-12-04 D1). classify_all 의 classify_stage 직접 경로(scripts/rs_eval)
        # 는 classify_stage 내부 기본 접기(None → 0.0)를 그대로 쓴다 — 판정 규칙 불변.
        slope = r[4]

        result.append({
            "Name": name,
            "Close": r[1],
            "SMA10": r[2],
            "SMA40": r[3],
            "SMA40_slope": slope,
            "CHG_1M": r[5],
            "Volume": r[6],
            "VolumeSMA10": r[7],
            "RS_12M_Rating": r[8],
            "RS_1M_Rating": r[9],
        })
    return result


def _load_inputs(
    conn: sqlite3.Connection, db_path: str, date: str, ma_weeks: int,
) -> list[dict[str, Any]]:
    """ma_weeks 에 따라 분류 입력 행을 만든다(연결 수명·격자 계산 공유).

    30주는 정규 주간 격자를 이 함수에서 계산해 로더에 넘긴다(호출자가 conn 을
    닫기 전이므로 같은 연결로 격자 질의를 마친다).
    """
    if ma_weeks == 30:
        from my_chart.analysis.weekly_grid import compute_weekly_grid

        grid_dates = list(compute_weekly_grid(db_path, date).dates)
        return _load_stocks_for_classification(
            conn, date, ma_weeks=30, grid_dates=grid_dates)
    return _load_stocks_for_classification(conn, date)


def classify_all(db_path: str, date: str, ma_weeks: int = 40) -> list[StageResult]:
    """Classify all stocks in the weekly DB for a given date.

    Args:
        db_path: Path to weekly SQLite database file.
        date: Date string in YYYY-MM-DD format.
        ma_weeks: 분류 기준 이동평균 기간(30|40, 기본 40 — SPEC-STAGE-MA-001
            REQ-S30-001). 30주면 SMA30·격자 16칸 기울기로 분류한다.

    Returns:
        List of StageResult, one per individual stock (indices excluded).
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        stocks = _load_inputs(conn, db_path, date, ma_weeks)
    finally:
        conn.close()

    return [classify_stage(s) for s in stocks]


def screen_stage2_entry(
    db_path: str, date: str, ma_weeks: int = 40,
) -> list[dict[str, Any]]:
    """Screen for Stage 2 entry candidates meeting all 6 conditions per SPEC R6.

    Conditions:
    1. Classified as Stage 2 (any sub-type)
    2. Close > SMA50_proxy (Close > SMA10)
    3. SMA50_proxy > SMA200_proxy (Golden Cross: SMA10 > SMA40)
    4. Volume > VolumeSMA10 * 1.5 (volume surge)
    5. RS_12M_Rating >= 70 (top 30%)
    6. CHG_1M > 0 (positive 1-month return)

    Args:
        db_path: Path to weekly SQLite database file.
        date: Date string in YYYY-MM-DD format.
        ma_weeks: 분류 기준 이동평균 기간(30|40, 기본 40 — SPEC-STAGE-MA-001).
            30주면 조건 3의 골든크로스가 ``SMA10 > SMA30`` 이 된다(REQ-S30-008 —
            나머지 5조건은 불변).

    Returns:
        List of dicts with stock info for Stage 2 entry candidates.
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        stocks = _load_inputs(conn, db_path, date, ma_weeks)
    finally:
        conn.close()

    return _screen_from_stocks(stocks)


def _screen_from_stocks(stocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """분류 입력 행에 6조건을 적용해 후보 목록을 만든다(40주·30주 공유).

    ``SMA40`` 자리 값이 분류 기준 이동평균이므로 40주는 SMA10 > SMA40, 30주는
    SMA10 > SMA30 이 조건 3이 된다. 분류 불가 행(30주에서 기울기 ``None``)은
    조건 1 직전에 걸러낸다(REQ-S30-006).
    """
    results = []
    for stock in stocks:
        # SPEC-STAGE-MA-001 REQ-S30-006 — 분류 불가(기울기 결측)는 후보에서 제외.
        # 40주 로더는 기울기를 0.0 으로 접으므로 이 검사에 걸리지 않는다.
        if stock.get("SMA40") is None or stock.get("SMA40_slope") is None:
            continue
        stage_result = classify_stage(stock)

        # Condition 1: Must be Stage 2
        if stage_result.stage != 2:
            continue

        close = float(stock.get("Close", 0.0) or 0.0)
        sma50_proxy = float(stock.get("SMA10", 0.0) or 0.0)
        sma200_proxy = float(stock.get("SMA40", 0.0) or 0.0)
        rs = float(stock.get("RS_12M_Rating", 0.0) or 0.0)
        chg_1m = float(stock.get("CHG_1M", 0.0) or 0.0)
        volume = float(stock.get("Volume", 0.0) or 0.0)
        # t52 — 평균 거래량이 없는 종목(NULL·0 이하)은 volume_ratio 가 결측이다.
        # t59 — 거래정지(평균 0 이하 + 거래량 ≤ 0)는 0.0 으로 돌아가고, 재개 직후
        # (거래량 > 0)는 결측을 유지한다. 0.0 은 진입 조건(≥1.5)을 미충족한다.
        raw_volume_sma10 = stock.get("VolumeSMA10")
        if raw_volume_sma10 is None:
            # 평균 자체가 없는 신규 상장은 거래량과 무관하게 결측이다(2026-12-04
            # 결정 — 리더 검토 46fa565 정정).
            volume_ratio: float | None = None
        elif float(raw_volume_sma10) <= 0:
            # 거래정지(평균 0 이하 + 거래량 ≤ 0)는 0.0 으로 돌아가고, 재개 직후
            # (거래량 > 0)는 결측을 유지한다. 0.0 은 진입 조건(≥1.5)을 미충족한다.
            volume_ratio: float | None = 0.0 if volume <= 0 else None
        else:
            volume_ratio = volume / float(raw_volume_sma10)

        # Condition 2: Close > SMA50_proxy
        if sma50_proxy > 0 and close <= sma50_proxy:
            continue

        # Condition 3: Golden Cross (SMA50_proxy > SMA200_proxy)
        if sma200_proxy > 0 and sma50_proxy <= sma200_proxy:
            continue

        # Condition 4: Volume surge — 결측(None)은 미충족이다. 분모 1.0 안전 분모로
        # 신규 상장주의 거래량이 그대로 배수가 되어 조건을 거꾸로 통과하던 결함(t52).
        if volume_ratio is None or volume_ratio < _STAGE2_ENTRY_VOLUME_RATIO:
            continue

        # Condition 5: RS >= 70
        if rs < _STAGE2_ENTRY_RS_MIN:
            continue

        # Condition 6: Positive 1-month return
        if chg_1m <= 0:
            continue

        results.append({
            "name": stock["Name"],
            "stage": stage_result.stage,
            "stage_detail": stage_result.detail,
            "rs_12m": rs,
            # REQ-RSR-012: 결측은 None 그대로(0 치환 금지)
            "rs_1m": stock.get("RS_1M_Rating"),
            "chg_1m": chg_1m,
            "volume_ratio": volume_ratio,
            "close": close,
            "sma50": sma50_proxy,
            "sma200": sma200_proxy,
        })

    return results
