"""SPEC-DAILY-INDEX-001 M2·M3 — 시장 판단·조정 구간 순수 계산 시험 (AC-DIX-007~012, 015~018).

입력은 전부 손으로 만든 합성 시계열이고, 기대값은 acceptance.md에 손계산으로 적힌 리터럴이다.
D1 = 2026-10-19(월요일)이고 평일이 이어진다(D15 = 2026-11-06, D30 = 2026-11-27).
"""

from __future__ import annotations

import ast
import datetime
import sqlite3
from pathlib import Path

import pytest

from my_chart.analysis import market_regime as mr
from my_chart.analysis.market_regime import (
    DEFAULT_THRESHOLDS,
    IndexBar,
    RegimeThresholds,
    StockSeries,
    analyze_index,
    compute_arrival_order,
    compute_correction,
    compute_rs_changes,
    read_index_bars,
)

_UNSET = object()


def _weekdays(n: int) -> list[str]:
    out: list[str] = []
    d = datetime.date(2026, 10, 19)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


_DATES = _weekdays(320)


def day(k: int) -> str:
    """Dk(1부터 센다)의 날짜 문자열."""
    return _DATES[k - 1]


def _fill(n: int, spans: list[tuple]) -> list:
    """(시작일, 끝일, 값) 구간 목록으로 길이 n의 값 목록을 만든다. 빠진 날이 있으면 시험이 틀린 것이다."""
    values: list = [_UNSET] * n
    for a, b, v in spans:
        for k in range(a, b + 1):
            values[k - 1] = v
    unset = [i + 1 for i, v in enumerate(values) if v is _UNSET]
    assert not unset, f"값을 적지 않은 날: {unset}"
    return values


def bars(n: int, closes: list[tuple], vols: list[tuple]) -> list[IndexBar]:
    c = _fill(n, closes)
    v = _fill(n, vols)
    return [IndexBar(day(i + 1), c[i], v[i]) for i in range(n)]


def bars_from(closes: list, vols: list) -> list[IndexBar]:
    return [IndexBar(day(i + 1), c, v) for i, (c, v) in enumerate(zip(closes, vols))]


def _flat(n: int) -> list[IndexBar]:
    return bars(n, [(1, n, 1000.0)], [(1, n, 100.0)])


# AC-DIX-013의 프로즌 30거래일 시계열 (AC-DIX-018 덮어쓰기 시험도 쓴다)
def frozen_kospi() -> list[IndexBar]:
    closes = [1000.0, 900.0] + [900.0] * 24 + [897.75, 895.5, 895.5, 900.0]
    vols = [100.0, 80.0] + [100.0] * 24 + [110.0, 120.0, 100.0, 90.0]
    return bars_from(closes, vols)


def frozen_kosdaq() -> list[IndexBar]:
    closes = [450.0, 500.0, 450.0] + [450.0] * 24 + [448.0, 448.0, 450.0]
    vols = [100.0, 110.0, 80.0] + [100.0] * 24 + [110.0, 100.0, 100.0]
    return bars_from(closes, vols)


# ---------------------------------------------------------------------------
# AC-DIX-007 — 분산일 정의 (REQ-DIX-008, 009)
# ---------------------------------------------------------------------------


def test_distribution_definition_counts_three_with_dates():
    closes = [
        (1, 21, 1000.0), (22, 22, 997.0), (23, 23, 1000.0), (24, 24, 997.5), (25, 25, 1000.0),
        (26, 26, 998.5), (27, 27, 1000.0), (28, 28, 995.0), (29, 29, 1000.0), (30, 30, 997.0),
    ]
    vols = [
        (1, 21, 100.0), (22, 22, 110.0), (23, 23, 60.0), (24, 24, 80.0), (25, 25, 100.0),
        (26, 26, 110.0), (27, 27, 100.0), (28, 28, 90.0), (29, 29, 100.0), (30, 30, 110.0),
    ]
    r = analyze_index(bars(30, closes, vols))

    assert r.distribution_count == 3
    assert r.distribution_dates == ["2026-11-17", "2026-11-19", "2026-11-27"]
    assert r.skipped_days == 0
    assert r.reason is None


def test_distribution_boundary_exactly_minus_point_two_percent_included():
    # R1: 998.0 / 1000 - 1 = -0.002 (부동소수점으로는 -0.0020000000000000018) → 경계 포함
    r1 = analyze_index(bars(30, [(1, 29, 1000.0), (30, 30, 998.0)], [(1, 29, 100.0), (30, 30, 101.0)]))
    assert r1.distribution_count == 1
    assert r1.distribution_dates == ["2026-11-27"]
    assert r1.skipped_days == 0


def test_distribution_boundary_minus_point_one_nine_percent_excluded():
    # R2: 998.1 / 1000 - 1 = -0.0019 → 기준보다 얕다
    r2 = analyze_index(bars(30, [(1, 29, 1000.0), (30, 30, 998.1)], [(1, 29, 100.0), (30, 30, 101.0)]))
    assert r2.distribution_count == 0
    assert r2.distribution_dates == []
    assert r2.skipped_days == 0


# ---------------------------------------------------------------------------
# AC-DIX-008 — 창 경계 (REQ-DIX-009)
# ---------------------------------------------------------------------------


def test_distribution_window_edge_25th_day_in_26th_day_out():
    # 기준일 D30 기준 25번째 거래일은 D6(창 안 맨 앞), 26번째는 D5(창 밖)
    closes = [(1, 4, 1000.0), (5, 5, 997.0), (6, 6, 994.0), (7, 30, 1000.0)]
    vols = [(1, 4, 100.0), (5, 5, 110.0), (6, 6, 120.0), (7, 30, 100.0)]
    r = analyze_index(bars(30, closes, vols))

    assert r.distribution_count == 1
    assert day(6) in r.distribution_dates
    assert day(5) not in r.distribution_dates


# ---------------------------------------------------------------------------
# AC-DIX-009 — 팔로스루 데이 (REQ-DIX-010, 012)
# ---------------------------------------------------------------------------

_BASE_VOL = (1, 30, 100.0)


def _ftd_star(vol_overrides=()) -> list[IndexBar]:
    closes = [(1, 9, 1000.0), (10, 10, 900.0), (11, 14, 1000.0), (15, 30, 1014.0)]
    return bars(30, closes, [_BASE_VOL, (15, 15, 110.0)] + list(vol_overrides))


def test_follow_through_day_star_is_fifth_rise_day():
    r = analyze_index(_ftd_star())
    assert r.follow_through_date == "2026-11-06"
    assert r.skipped_days == 0


def test_follow_through_day_before_range_is_not_counted():
    # V1: +2.00% 는 3일째(범위 4~7일째 앞)이고 4~7일째는 종가 변화가 없다
    closes = [(1, 9, 1000.0), (10, 10, 900.0), (11, 12, 1000.0), (13, 30, 1020.0)]
    r = analyze_index(bars(30, closes, [_BASE_VOL, (13, 13, 110.0)]))
    assert r.follow_through_date is None
    assert r.skipped_days == 0


def test_follow_through_day_after_range_is_not_counted():
    # V2: +1.40% 는 8일째(범위 뒤)
    closes = [(1, 9, 1000.0), (10, 10, 900.0), (11, 17, 1000.0), (18, 30, 1014.0)]
    r = analyze_index(bars(30, closes, [_BASE_VOL, (18, 18, 110.0)]))
    assert r.follow_through_date is None


def test_follow_through_day_gain_below_threshold_is_not_counted():
    # V3: 1010 / 1000 - 1 = 0.010 < 0.0125
    closes = [(1, 9, 1000.0), (10, 10, 900.0), (11, 14, 1000.0), (15, 30, 1010.0)]
    r = analyze_index(bars(30, closes, [_BASE_VOL, (15, 15, 110.0)]))
    assert r.follow_through_date is None


def test_follow_through_day_requires_volume_increase():
    # V4: +1.50% 이지만 거래량 100 → 90으로 줄었다
    closes = [(1, 9, 1000.0), (10, 10, 900.0), (11, 14, 1000.0), (15, 30, 1015.0)]
    r = analyze_index(bars(30, closes, [_BASE_VOL, (15, 15, 90.0)]))
    assert r.follow_through_date is None


def test_follow_through_day_skipped_days_still_count_as_rise_days():
    # V7: V★ 와 같되 D12 거래량 0 → D12(자기 무효)·D13(직전 무효) 2일이 건너뛴 거래일, 상승 일수에는 센다
    r = analyze_index(_ftd_star([(12, 12, 0.0)]))
    assert r.follow_through_date == "2026-11-06"
    assert r.skipped_days == 2


def _ftd_boundary(d15_close: float) -> list[IndexBar]:
    closes = [
        (1, 9, 1000.0), (10, 10, 700.0), (11, 11, 720.0), (12, 12, 760.0),
        (13, 13, 790.0), (14, 14, 800.0), (15, 30, d15_close),
    ]
    vols = [(1, 13, 100.0), (14, 14, 90.0), (15, 15, 101.0), (16, 30, 100.0)]
    return bars(30, closes, vols)


def test_follow_through_day_boundary_exactly_one_point_two_five_percent_included():
    # V5: 810 / 800 - 1 = 0.012499999999999956 (부동소수점) → 허용 오차 없이 비교하면 놓친다
    r = analyze_index(_ftd_boundary(810.0))
    assert r.follow_through_date == "2026-11-06"


def test_follow_through_day_boundary_below_threshold_excluded():
    # V6: 809.9 / 800 - 1 = 0.012375 < 0.0125 - 1e-9
    r = analyze_index(_ftd_boundary(809.9))
    assert r.follow_through_date is None


# ---------------------------------------------------------------------------
# AC-DIX-010 — 이력 부족은 0이 아니다 (REQ-DIX-011)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("n", [20, 25])
def test_insufficient_history_gives_no_value_not_zero(n):
    r = analyze_index(_flat(n))
    assert r.distribution_count is None
    assert r.distribution_dates is None
    assert r.pressure is None
    assert r.follow_through_date is None
    assert r.skipped_days is None
    assert r.reason == "insufficient_history"


def test_insufficient_history_boundary_26_days_is_computed():
    r = analyze_index(_flat(26))
    assert r.distribution_count == 0
    assert r.distribution_dates == []
    assert r.pressure is False
    assert r.follow_through_date is None
    assert r.skipped_days == 0
    assert r.reason is None


def test_insufficient_history_empty_series_has_no_correction_dates():
    r = analyze_index([])
    assert r.reason == "insufficient_history"
    assert r.correction.peak_date is None
    assert r.correction.in_correction is False


# ---------------------------------------------------------------------------
# AC-DIX-011 — 거래량 무효 거래일과 건너뛴 거래일 수 (REQ-DIX-012)
# ---------------------------------------------------------------------------


def test_missing_volume_a_last_day_counts_once():
    # D30(기준일) 거래량 0: 다음 거래일이 없어 합계 1. -1.00% 이지만 거래량 비교 불가라 분산일이 아니다
    r = analyze_index(bars(30, [(1, 29, 1000.0), (30, 30, 990.0)], [(1, 29, 100.0), (30, 30, 0.0)]))
    assert r.skipped_days == 1
    assert r.distribution_count == 0
    assert r.follow_through_date is None
    assert r.reason is None


@pytest.mark.parametrize("bad_volume", [0.0, None])
def test_missing_volume_b_counts_own_day_and_next_day(bad_volume):
    # D20 거래량 무효(0 또는 결측): D20(자기), D21(직전 무효) 합계 2. B′(결측)도 같은 값
    closes = [(1, 19, 1000.0), (20, 30, 990.0)]
    r = analyze_index(bars(30, closes, [(1, 30, 100.0), (20, 20, bad_volume)]))
    assert r.skipped_days == 2
    assert r.distribution_count == 0


def test_missing_volume_c_first_trading_day_is_not_counted():
    # 26거래일: D1(시계열 첫 거래일, 창 직전) 거래량 0. 창 D2~D26 중 D2만 직전 무효로 1
    closes = [(1, 1, 1000.0), (2, 26, 990.0)]
    vols = [(1, 1, 0.0), (2, 2, 150.0), (3, 26, 100.0)]
    r = analyze_index(bars(26, closes, vols))
    assert r.skipped_days == 1
    assert r.distribution_count == 0
    assert r.reason is None


def test_missing_volume_nan_is_treated_like_zero():
    nan = float("nan")
    r = analyze_index(bars(30, [(1, 19, 1000.0), (20, 30, 990.0)], [(1, 30, 100.0), (20, 20, nan)]))
    assert r.skipped_days == 2


# ---------------------------------------------------------------------------
# AC-DIX-012 — 압박 표시 (REQ-DIX-013)
# ---------------------------------------------------------------------------


def _distribution_days(days: list[int]) -> list[IndexBar]:
    closes = [997.0 if k in days else 1000.0 for k in range(1, 31)]
    vols = [110.0 if k in days else 100.0 for k in range(1, 31)]
    return bars_from(closes, vols)


def test_pressure_false_with_four_distribution_days():
    r = analyze_index(_distribution_days([24, 26, 28, 30]))
    assert r.distribution_count == 4
    assert r.pressure is False


def test_pressure_true_with_five_distribution_days():
    r = analyze_index(_distribution_days([22, 24, 26, 28, 30]))
    assert r.distribution_count == 5
    assert r.pressure is True


# ---------------------------------------------------------------------------
# AC-DIX-015 — 낙폭과 조정 중 판정 (REQ-DIX-016)
# ---------------------------------------------------------------------------


def _close_bars(closes: list) -> list[IndexBar]:
    return bars_from(closes, [100.0] * len(closes))


def test_drawdown_a_peak_trough_and_in_correction():
    # 고점 1000(D5), 저점 800(D15), 기준일 D20 종가 900
    closes = [900.0] * 4 + [1000.0] + [950.0] * 9 + [800.0] + [850.0] * 4 + [900.0]
    c = compute_correction(_close_bars(closes))
    assert c.peak_date == day(5)
    assert c.trough_date == day(15)
    assert c.drawdown == pytest.approx(-0.2)
    assert c.in_correction is True


def test_drawdown_b_reference_day_is_peak_means_no_correction():
    c = compute_correction(_close_bars([900.0, 950.0, 970.0, 990.0, 1000.0]))
    assert c.peak_date == day(5)
    assert c.trough_date is None
    assert c.drawdown is None
    assert c.in_correction is False


def test_drawdown_c_shallower_than_five_percent_is_not_correction():
    closes = [900.0] * 4 + [1000.0] + [990.0] * 9 + [960.0] + [965.0] * 4 + [970.0]
    c = compute_correction(_close_bars(closes))
    assert c.peak_date == day(5)
    assert c.trough_date == day(15)
    assert c.drawdown == pytest.approx(-0.04)
    assert c.in_correction is False


def test_drawdown_d_minimum_drawdown_is_a_parameter_and_boundary_inclusive():
    closes = [900.0] * 4 + [1000.0] + [900.0] * 9 + [750.0] + [800.0] * 5
    c = compute_correction(_close_bars(closes), RegimeThresholds(min_drawdown=0.25))
    assert c.drawdown == pytest.approx(-0.25)
    assert c.in_correction is True  # 750 / 1000 - 1 = -0.25 정확히 경계, 포함

    shallow = [900.0] * 4 + [1000.0] + [900.0] * 9 + [760.0] + [800.0] * 5
    c2 = compute_correction(_close_bars(shallow), RegimeThresholds(min_drawdown=0.25))
    assert c2.in_correction is False  # 760 / 1000 - 1 = -0.24


def test_drawdown_e_ties_peak_latest_trough_earliest():
    closes = [900.0] * 4 + [1000.0] + [950.0] * 3 + [1000.0] + [900.0] * 2 + [800.0, 850.0, 800.0, 850.0]
    c = compute_correction(_close_bars(closes))
    assert c.peak_date == day(9)
    assert c.trough_date == day(12)


def test_drawdown_f_peak_search_is_limited_to_252_trading_days():
    # 260거래일. D8(기준일로부터 253번째 거래일) 종가 2000은 창 밖, 창 안 최고는 D100의 1000
    closes = [500.0] * 260
    closes[7] = 2000.0
    closes[99] = 1000.0
    c = compute_correction(_close_bars(closes))
    assert c.peak_date == day(100)
    assert c.trough_date is not None
    assert c.drawdown == pytest.approx(-0.5)
    assert c.in_correction is True


# ---------------------------------------------------------------------------
# AC-DIX-016 — 종목 RS 변화 (REQ-DIX-017)
# ---------------------------------------------------------------------------


def _rs_index_bars() -> dict:
    kospi = [900.0] * 4 + [1000.0] + [900.0] * 4 + [800.0, 850.0, 850.0]
    kosdaq = [480.0] * 4 + [500.0] + [480.0] * 4 + [450.0, 470.0, 470.0]
    return {"KOSPI": _close_bars(kospi), "KOSDAQ": _close_bars(kosdaq)}


def _stock(market, d5, d10) -> StockSeries:
    closes = {}
    if d5 is not None:
        closes[day(5)] = d5
    if d10 is not None:
        closes[day(10)] = d10
    return StockSeries(market=market, closes=closes)


def test_rs_change_uses_each_stocks_own_market_index_range():
    stocks = {
        "A": _stock("KOSPI", 100.0, 90.0),
        "B": _stock("KOSPI", 100.0, 70.0),
        "C": _stock("KOSDAQ", 100.0, 90.0),
        "D": _stock("KOSPI", None, 90.0),
        "E": _stock("ETF", 100.0, 90.0),
    }
    result = compute_rs_changes(stocks, _rs_index_bars())

    assert result["A"] == pytest.approx(0.125)   # 0.9 / 0.8 - 1
    assert result["B"] == pytest.approx(-0.125)  # 0.7 / 0.8 - 1
    assert result["C"] == pytest.approx(0.0)     # KOSDAQ 구간: 0.9 / 0.9 - 1
    assert result["D"] is None                   # 고점일에 가격이 없다
    assert result["E"] is None                   # 소속 시장 지수가 없다


def test_rs_change_is_none_when_index_has_no_correction():
    rising = _close_bars([900.0 + k for k in range(10)])
    result = compute_rs_changes({"A": _stock("KOSPI", 100.0, 90.0)}, {"KOSPI": rising})
    assert result["A"] is None


# ---------------------------------------------------------------------------
# AC-DIX-017 — 신고가 도달 순서 (REQ-DIX-018)
# ---------------------------------------------------------------------------


def _series(market, n, default, overrides) -> StockSeries:
    closes = {day(k): float(overrides.get(k, default)) for k in range(1, n + 1)}
    return StockSeries(market=market, closes=closes)


def _arrival_kospi() -> list[IndexBar]:
    closes = [950.0, 960.0, 1000.0] + [980.0, 960.0, 940.0, 920.0, 900.0, 880.0, 860.0, 840.0] + [800.0] + [850.0] * 28
    return _close_bars(closes)


def _arrival_kosdaq() -> list[IndexBar]:
    closes = [450.0, 460.0, 470.0, 480.0, 490.0, 500.0] + [480.0] * 11 + [400.0] + [450.0] * 22
    return _close_bars(closes)


def _arrival_stocks() -> dict:
    k_overrides = {1: 90, 2: 90, 3: 90, 5: 98, 6: 100, 15: 101, 32: 102}
    return {
        "A": _series("KOSPI", 40, 95, {3: 100, 8: 101, 25: 101}),
        "B": _series("KOSPI", 40, 95, {3: 100, 35: 101}),
        "C": _series("KOSPI", 40, 95, {3: 100}),
        "E": _series("KOSPI", 40, 95, {3: 100, 30: 101}),
        "F": _series("KOSPI", 40, 95, {3: 100, 30: 101}),
        "K": _series("KOSDAQ", 40, 95, k_overrides),
        "G": _series("ETF", 40, 95, {3: 100, 30: 101}),
    }


def test_arrival_order_a_uses_each_stocks_own_market_index_range():
    result = compute_arrival_order(_arrival_stocks(), {"KOSPI": _arrival_kospi(), "KOSDAQ": _arrival_kosdaq()})

    # A의 D8(저점 D12 이전)은 도달이 아니다. K는 KOSDAQ 구간(기준 100, 저점 D18)이라 D32
    assert result.order == [("A", day(25)), ("E", day(30)), ("F", day(30)), ("K", day(32)), ("B", day(35))]
    assert result.missing == ["C", "G"]
    names = {name for name, _ in result.order} | set(result.missing)
    assert "KOSPI" not in names and "KOSDAQ" not in names


def test_arrival_order_b_index_without_correction_makes_its_stocks_missing():
    rising = _close_bars([901.0 + k for k in range(40)])
    stocks = {"A": _arrival_stocks()["A"], "K": _arrival_stocks()["K"]}
    result = compute_arrival_order(stocks, {"KOSPI": rising, "KOSDAQ": _arrival_kosdaq()})

    assert result.order == [("K", day(32))]
    assert result.missing == ["A"]


def test_arrival_order_c_base_range_is_252_index_days_ending_at_peak():
    kospi = _close_bars([900.0] * 279 + [1000.0] + [950.0] * 9 + [800.0] + [850.0] * 10)
    s = _series("KOSPI", 300, 100, {10: 130, 40: 120, 290: 90, 291: 110, 295: 125})
    t_closes = {day(k): (110.0 if k == 291 else 125.0 if k == 295 else 100.0) for k in range(285, 301)}
    t = StockSeries(market="KOSPI", closes=t_closes)

    result = compute_arrival_order({"S": s, "T": t}, {"KOSPI": kospi})

    # S: 기준 구간 D29~D280의 최고는 D40의 120(D10의 130은 구간 밖) → 저점 D290 뒤 처음 넘는 D295
    assert result.order == [("S", day(295))]
    # T: 기준 구간에 종가가 하나도 없어 기준 수준이 없다
    assert result.missing == ["T"]


# ---------------------------------------------------------------------------
# AC-DIX-018 — 기준값은 한 곳에서 정의되고 매개변수로 덮어쓸 수 있다 (REQ-DIX-019)
# ---------------------------------------------------------------------------


def test_constants_default_values_are_the_confirmed_ones():
    t = DEFAULT_THRESHOLDS
    assert t.distribution_drop == 0.002
    assert t.window == 25
    assert t.pressure_count == 5
    assert t.ftd_gain == 0.0125
    assert (t.ftd_day_min, t.ftd_day_max) == (4, 7)
    assert t.peak_lookback == 252
    assert t.min_drawdown == 0.05


def test_constants_explicit_defaults_equal_omitted_arguments():
    explicit = RegimeThresholds(
        distribution_drop=0.002, window=25, pressure_count=5, ftd_gain=0.0125,
        ftd_day_min=4, ftd_day_max=7, peak_lookback=252, min_drawdown=0.05,
    )
    for series in (frozen_kospi(), frozen_kosdaq()):
        assert analyze_index(series, explicit) == analyze_index(series)


def test_constants_decimal_thresholds_are_defined_in_one_contiguous_block():
    """소수 기준값 리터럴(0.002, 0.0125, 0.05)은 코드에서 RegimeThresholds 정의 한 곳에만 있다.
    주석과 독스트링은 AST에 숫자 리터럴로 나타나지 않으므로 코드 줄만 검사된다."""
    tree = ast.parse(Path(mr.__file__).read_text(encoding="utf-8"))
    targets = {0.002, 0.0125, 0.05}
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "RegimeThresholds")
    hits = [
        n.lineno for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, float) and n.value in targets
    ]
    assert len(hits) == 3
    assert all(cls.lineno <= ln <= cls.end_lineno for ln in hits)


def _kospi_kosdaq():
    return frozen_kospi(), frozen_kosdaq()


def test_override_distribution_drop_changes_the_count():
    kospi, kosdaq = _kospi_kosdaq()
    base_k, base_q = analyze_index(kospi), analyze_index(kosdaq)
    assert (base_k.distribution_count, base_q.distribution_count) == (2, 1)
    assert base_k.distribution_dates == ["2026-11-24", "2026-11-25"]

    r26 = RegimeThresholds(distribution_drop=0.0026)
    assert analyze_index(kospi, r26).distribution_count == 0
    assert analyze_index(kospi, r26).distribution_dates == []
    assert analyze_index(kosdaq, r26).distribution_dates == ["2026-11-25"]

    r50 = RegimeThresholds(distribution_drop=0.005)
    assert analyze_index(kospi, r50).distribution_count == 0
    assert analyze_index(kosdaq, r50).distribution_count == 0


def test_override_pressure_count_changes_the_flag():
    kospi, kosdaq = _kospi_kosdaq()
    t = RegimeThresholds(pressure_count=2)
    assert analyze_index(kospi).pressure is False and analyze_index(kosdaq).pressure is False
    assert analyze_index(kospi, t).pressure is True
    assert analyze_index(kosdaq, t).pressure is False


def test_override_window_changes_which_days_are_counted():
    kospi, kosdaq = _kospi_kosdaq()
    t = RegimeThresholds(window=3)  # 창 D28~D30
    assert analyze_index(kospi, t).distribution_dates == ["2026-11-25"]
    assert analyze_index(kosdaq, t).distribution_dates == ["2026-11-25"]


def test_override_min_drawdown_changes_in_correction_but_not_drawdown():
    kospi, kosdaq = _kospi_kosdaq()
    base = compute_correction(kospi), compute_correction(kosdaq)
    assert base[0].in_correction is True and base[1].in_correction is True
    t = RegimeThresholds(min_drawdown=0.12)
    k, q = compute_correction(kospi, t), compute_correction(kosdaq, t)
    assert k.in_correction is False and q.in_correction is False
    assert k.drawdown == base[0].drawdown and q.drawdown == base[1].drawdown


def test_override_peak_lookback_changes_peak_and_removes_correction():
    kospi, kosdaq = _kospi_kosdaq()
    assert compute_correction(kospi).peak_date == "2026-10-19"
    assert compute_correction(kosdaq).peak_date == "2026-10-20"
    t = RegimeThresholds(peak_lookback=20)  # 창 D11~D30: 최고가 동률이면 가장 최근 날 D30
    for series in (kospi, kosdaq):
        c = compute_correction(series, t)
        assert c.peak_date == "2026-11-27"
        assert c.trough_date is None and c.drawdown is None
        assert c.in_correction is False


def test_override_ftd_gain_changes_the_follow_through_day():
    assert analyze_index(_ftd_boundary(809.9)).follow_through_date is None
    t = RegimeThresholds(ftd_gain=0.01)  # 809.9 / 800 - 1 = 0.012375 이상, D14는 거래량이 줄어 후보가 아니다
    assert analyze_index(_ftd_boundary(809.9), t).follow_through_date == "2026-11-06"


def test_override_ftd_day_range_changes_the_follow_through_day():
    assert analyze_index(_ftd_boundary(810.0)).follow_through_date == "2026-11-06"
    t = RegimeThresholds(ftd_day_min=6, ftd_day_max=7)  # D15는 5일째라 범위 밖
    assert analyze_index(_ftd_boundary(810.0), t).follow_through_date is None


# ---------------------------------------------------------------------------
# 읽기 함수 (design.md §2: index_prices에서 한 지수의 시계열을 읽는다)
# ---------------------------------------------------------------------------


def test_read_index_bars_returns_sorted_bars_with_null_volume_as_none(tmp_path):
    db = str(tmp_path / "daily.db")
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE index_prices (Name TEXT NOT NULL, Date TEXT NOT NULL, Open REAL, High REAL,"
        " Low REAL, Close REAL, Volume REAL, PRIMARY KEY (Name, Date))"
    )
    conn.executemany(
        "INSERT INTO index_prices VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            ("KOSPI", "2026-11-27", 1.0, 1.0, 1.0, 5200.0, 300.0),
            ("KOSPI", "2026-11-26", 1.0, 1.0, 1.0, 5100.0, None),
            ("KOSDAQ", "2026-11-26", 1.0, 1.0, 1.0, 900.0, 50.0),
        ],
    )
    conn.commit()
    conn.close()
    assert str(tmp_path) in db  # 가드: 운영 DB가 아니다

    assert read_index_bars(db, "KOSPI") == [
        IndexBar("2026-11-26", 5100.0, None),
        IndexBar("2026-11-27", 5200.0, 300.0),
    ]
    assert read_index_bars(db, "NASDAQ") == []


def test_read_index_bars_missing_table_returns_empty(tmp_path):
    db = str(tmp_path / "legacy.db")
    sqlite3.connect(db).close()
    assert read_index_bars(db, "KOSPI") == []
