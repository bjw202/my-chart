"""시장 판단 — 분산일·팔로스루 데이·조정 구간 계산 (SPEC-DAILY-INDEX-001, I05·I03).

지수 일봉(`index_prices`)에서 읽는 시점에 계산하는 순수 함수 모음이다. 계산 함수는 DB를 모르고,
DB 접근은 `read_index_bars` 한 곳뿐이다. 종목 단위 계산(`compute_rs_changes`,
`compute_arrival_order`)은 함수 계약으로만 제공하며 시장 개요 응답에는 나가지 않는다.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

# 비율 비교 허용 오차 — 고정 구현 상수다(기준값 7개에 속하지 않으며 사용자 조정 대상이 아니다).
# 경계값(예: 810 / 800 - 1 = 0.012499999999999956)이 부동소수점 오차로 어긋나지 않게 흡수한다.
_TOL = 1e-9

INSUFFICIENT_HISTORY = "insufficient_history"


# @MX:NOTE: [AUTO] 시장 판단 기준값 7개는 이 데이터클래스 한 곳에서만 정의한다 (REQ-DIX-019).
#           다른 파일이나 함수 본문에 같은 값을 다시 쓰지 않고, 시험은 매개변수로 덮어써서 확인한다.
#           값은 사용자가 확정했으며 외부 자료로 검증한 값이 아니다 (spec.md 2.3).
@dataclass(frozen=True)
class RegimeThresholds:
    distribution_drop: float = 0.002  # 분산일: 종가가 직전 거래일보다 이만큼 이상 하락
    window: int = 25                  # 분산일 집계 창(거래일)
    pressure_count: int = 5           # 압박 표시: 분산일 개수가 이 값 이상
    ftd_gain: float = 0.0125          # 팔로스루: 종가가 직전 거래일보다 이만큼 이상 상승
    ftd_day_min: int = 4              # 팔로스루: 저점 뒤 상승 N일째 범위의 시작
    ftd_day_max: int = 7              # 팔로스루: 저점 뒤 상승 N일째 범위의 끝
    peak_lookback: int = 252          # 조정 구간 고점 탐색(거래일)
    min_drawdown: float = 0.05        # 조정 중 판정 최소 낙폭


DEFAULT_THRESHOLDS = RegimeThresholds()


# @MX:NOTE: [AUTO] 거래량 단위는 확인하지 못했다 (research.md 4). 이 모듈은 인접 거래일의 거래량끼리만
#           비교하므로 단위가 일정하다는 가정만 쓴다. 거래대금으로 환산하지 않는다.
class IndexBar(NamedTuple):
    """지수 한 거래일. 거래량이 결측이면 None."""

    date: str
    close: float
    volume: float | None


@dataclass(frozen=True)
class Correction:
    """조정 구간 지표. 고점일이 기준일이면 저점일·낙폭은 None, 조정 중은 False."""

    peak_date: str | None
    trough_date: str | None
    drawdown: float | None
    in_correction: bool


@dataclass(frozen=True)
class IndexRegime:
    """지수 하나의 시장 판단. 이력이 부족하면 판단 값은 None이고 reason이 채워진다."""

    distribution_count: int | None
    distribution_dates: list[str] | None
    follow_through_date: str | None
    pressure: bool | None
    reason: str | None
    skipped_days: int | None
    correction: Correction


class StockSeries(NamedTuple):
    """종목의 소속 시장(등록부 Market 값)과 날짜별 종가."""

    market: str | None
    closes: Mapping[str, float]


class Arrival(NamedTuple):
    name: str
    date: str


@dataclass(frozen=True)
class ArrivalOrder:
    """도달한 종목(도달일 오름차순, 같은 날은 이름순)과 값 없음 종목."""

    order: list[Arrival]
    missing: list[str]


def _valid_volume(volume: float | None) -> bool:
    """거래량이 결측(None·NaN)이거나 0이면 무효다."""
    return volume is not None and volume == volume and volume > 0


def _skipped(volumes: Sequence[float | None], i: int) -> bool:
    """i번째 거래일이 거래량 비교 불가(자기 또는 직전 거래일의 거래량이 무효)인지."""
    return not (_valid_volume(volumes[i]) and _valid_volume(volumes[i - 1]))


def compute_correction(
    bars: Sequence[IndexBar], thresholds: RegimeThresholds = DEFAULT_THRESHOLDS
) -> Correction:
    """최근 peak_lookback 거래일 종가의 고점(같으면 가장 최근)과 그 뒤 저점(같으면 가장 이른)을 구한다."""
    n = len(bars)
    if n == 0:
        return Correction(None, None, None, False)
    start = max(0, n - thresholds.peak_lookback)
    peak = start
    for i in range(start + 1, n):
        if bars[i].close >= bars[peak].close:
            peak = i
    if peak == n - 1 or bars[peak].close <= 0:
        return Correction(bars[peak].date, None, None, False)
    trough = peak + 1
    for i in range(peak + 2, n):
        if bars[i].close < bars[trough].close:
            trough = i
    drawdown = bars[trough].close / bars[peak].close - 1
    return Correction(
        bars[peak].date,
        bars[trough].date,
        drawdown,
        drawdown <= -thresholds.min_drawdown + _TOL,
    )


def _follow_through_date(
    bars: Sequence[IndexBar], first: int, thresholds: RegimeThresholds
) -> str | None:
    """창(first부터 끝까지)의 종가 최저일(같으면 가장 이른 날) 뒤 상승 N일째에서 팔로스루 데이를 찾는다."""
    n = len(bars)
    closes = [b.close for b in bars]
    volumes = [b.volume for b in bars]
    low = first
    for i in range(first + 1, n):
        if closes[i] < closes[low]:
            low = i
    rise_day_1 = next((i for i in range(low + 1, n) if closes[i] > closes[low]), None)
    if rise_day_1 is None:
        return None
    for day_no in range(thresholds.ftd_day_min, thresholds.ftd_day_max + 1):
        i = rise_day_1 + day_no - 1  # 건너뛴 거래일도 상승 일수에는 센다
        if i >= n:
            break
        if _skipped(volumes, i):
            continue  # 후보에서만 뺀다
        gain_ok = closes[i - 1] > 0 and closes[i] / closes[i - 1] - 1 >= thresholds.ftd_gain - _TOL
        if gain_ok and volumes[i] > volumes[i - 1]:
            return bars[i].date
    return None


def analyze_index(
    bars: Sequence[IndexBar], thresholds: RegimeThresholds = DEFAULT_THRESHOLDS
) -> IndexRegime:
    """지수 하나의 분산일·압박·팔로스루 데이·건너뛴 거래일 수와 조정 구간을 계산한다. 기준일은 마지막 거래일."""
    correction = compute_correction(bars, thresholds)
    n = len(bars)
    if n < thresholds.window + 1:  # 창 + 직전 1일이 모자라면 0이 아니라 값 없음
        return IndexRegime(None, None, None, None, INSUFFICIENT_HISTORY, None, correction)

    first = n - thresholds.window
    volumes = [b.volume for b in bars]
    dates: list[str] = []
    skipped = 0
    for i in range(first, n):
        if _skipped(volumes, i):
            skipped += 1
            continue
        prev = bars[i - 1].close
        dropped = prev > 0 and bars[i].close / prev - 1 <= -thresholds.distribution_drop + _TOL
        if dropped and volumes[i] > volumes[i - 1]:
            dates.append(bars[i].date)
    return IndexRegime(
        distribution_count=len(dates),
        distribution_dates=dates,
        follow_through_date=_follow_through_date(bars, first, thresholds),
        pressure=len(dates) >= thresholds.pressure_count,
        reason=None,
        skipped_days=skipped,
        correction=correction,
    )


def compute_rs_changes(
    stocks: Mapping[str, StockSeries],
    index_bars: Mapping[str, Sequence[IndexBar]],
    thresholds: RegimeThresholds = DEFAULT_THRESHOLDS,
) -> dict[str, float | None]:
    """종목의 조정 구간 RS 변화 = (1 + 종목 수익률) / (1 + 지수 수익률) - 1 (REQ-DIX-017).

    두 수익률은 종목의 소속 시장 지수의 고점일 종가에서 저점일 종가까지로 구한다.
    소속 시장 지수나 조정 구간이 없거나 종목 가격이 두 날짜에 없으면 0이 아니라 None이다.
    """
    corrections = {market: compute_correction(bars, thresholds) for market, bars in index_bars.items()}
    closes_by_market = {market: {b.date: b.close for b in bars} for market, bars in index_bars.items()}
    result: dict[str, float | None] = {}
    for name, stock in stocks.items():
        result[name] = None
        correction = corrections.get(stock.market)
        if correction is None or correction.trough_date is None:
            continue
        index_close = closes_by_market[stock.market]
        stock_peak = stock.closes.get(correction.peak_date)
        stock_trough = stock.closes.get(correction.trough_date)
        if stock_peak is None or stock_trough is None or stock_peak <= 0:
            continue
        index_ratio = index_close[correction.trough_date] / index_close[correction.peak_date]
        result[name] = (stock_trough / stock_peak) / index_ratio - 1
    return result


def _arrival_date(
    stock: StockSeries,
    bars: Sequence[IndexBar] | None,
    correction: Correction | None,
    thresholds: RegimeThresholds,
) -> str | None:
    if not bars or correction is None or correction.trough_date is None:
        return None
    dates = [b.date for b in bars]
    peak_i = dates.index(correction.peak_date)
    trough_i = dates.index(correction.trough_date)
    base_range = dates[max(0, peak_i - thresholds.peak_lookback + 1) : peak_i + 1]
    base_closes = [stock.closes[d] for d in base_range if d in stock.closes]
    if not base_closes:
        return None
    base_level = max(base_closes)
    return next((d for d in dates[trough_i + 1 :] if d in stock.closes and stock.closes[d] > base_level), None)


def compute_arrival_order(
    stocks: Mapping[str, StockSeries],
    index_bars: Mapping[str, Sequence[IndexBar]],
    thresholds: RegimeThresholds = DEFAULT_THRESHOLDS,
) -> ArrivalOrder:
    """종목의 신고가 도달 순서 (REQ-DIX-018). 지수는 개체가 아니다.

    기준 수준: 소속 시장 지수의 고점일을 마지막 날로 하는 최대 peak_lookback 지수 거래일 구간 안
    종목 종가의 최고(종가가 없는 날은 건너뜀). 도달일: 소속 시장 지수의 저점일 뒤 종가가
    기준 수준을 엄격히 넘은 첫 지수 거래일. 기준 수준이 없거나 지수에 조정 구간이 없거나
    소속 시장 지수가 없거나 도달하지 못하면 순서에 넣지 않고 값 없음으로 낸다.
    """
    corrections = {market: compute_correction(bars, thresholds) for market, bars in index_bars.items()}
    arrivals: list[Arrival] = []
    missing: list[str] = []
    for name, stock in stocks.items():
        date = _arrival_date(stock, index_bars.get(stock.market), corrections.get(stock.market), thresholds)
        if date is None:
            missing.append(name)
        else:
            arrivals.append(Arrival(name, date))
    arrivals.sort(key=lambda a: (a.date, a.name))
    return ArrivalOrder(order=arrivals, missing=sorted(missing))


# @MX:ANCHOR: [AUTO] 지수 시계열 읽기의 유일한 진입점 — 시장 판단·조정 구간이 모두 이 함수가 읽은 시계열을 쓴다.
# @MX:REASON: fan_in 3 이상 예상(시장 개요 조립의 KOSPI·KOSDAQ 읽기, 시험의 patch 지점). 반환 형식(IndexBar 목록,
#             날짜 오름차순, 결측 거래량은 None)을 바꾸면 모든 계산 함수가 영향을 받는다.
def read_index_bars(db_path: str, name: str) -> list[IndexBar]:
    """index_prices에서 한 지수의 일봉을 날짜 오름차순으로 읽는다. 파일이나 테이블이 없으면 빈 목록."""
    if not Path(db_path).exists():
        return []
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT Date, Close, Volume FROM index_prices WHERE Name = ? ORDER BY Date", (name,)
        ).fetchall()
    except sqlite3.OperationalError as e:
        if "no such table" in str(e):
            return []
        raise
    finally:
        conn.close()
    return [
        IndexBar(date, float(close), None if volume is None else float(volume))
        for date, close, volume in rows
        if close is not None
    ]
