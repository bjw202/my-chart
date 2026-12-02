"""계산 엔진 단위 테스트: 거래대금 지표 (SPEC-VALUE-LEADERS-001 M4, AC-VLD-001~010).

픽스처 F1(acceptance.md §1.1) — 65거래일(D1~D65), 8종목, 4섹터. t = D65,
t5 = D60. 창: W(t,5) = D61~D65, W(t5,5) = D56~D60, W(t,60) = D6~D65,
W(t,50) = D16~D65. 순수 계산 층을 직접 부른다(design.md §6). DB 층은
임시 SQLite로 따로 본다. 운영 DB는 열지 않는다.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest

from my_chart.analysis.trading_value_metrics import (
    REASON_BELOW_LIQUIDITY_FLOOR,
    REASON_INSUFFICIENT_HISTORY,
    REASON_NO_DOWN_DAYS,
    REASON_NO_TRADES,
    REASON_NO_VALID_MEMBERS,
    REASON_NOT_IN_GROUP_UNIVERSE,
    REASON_ZERO_DENOMINATOR,
    DEFAULT_THRESHOLDS,
    TvDailyWindow,
    compute_group_metrics,
    compute_stock_metrics,
    load_daily_window,
)

_TOL = 1e-4

# ---------------------------------------------------------------------------
# 픽스처 F1 (acceptance.md §1.1)
# ---------------------------------------------------------------------------

_START = date(2023, 10, 2)


def _calendar(n: int) -> list[str]:
    """평일만 세는 거래일 달력 D1..Dn (ISO 문자열, 오름차순)."""
    out: list[str] = []
    d = _START
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


_CAL = _calendar(65)
_T = _CAL[64]      # D65
_T5 = _CAL[59]     # D60

#: 종목별 일 VolumeWon (억원). None = 그날 행 없음.
_VOLUME: dict[str, object] = {
    "A1": lambda d: 100.0,
    "A2": lambda d: 10.0 if d <= 60 else 40.0,
    "A3": lambda d: 0.0 if d in (63, 64) else 20.0,
    "A4": lambda d: 30.0 if d >= 56 else None,
    "B1": lambda d: 60.0,
    "C1": lambda d: 30.0 if d <= 60 else 90.0,
    "C2": lambda d: 10.0,
    "X1": lambda d: 0.0,
}

#: 종목별 종가 (D60 → D65 표 기준, 중간은 100 고정).
_FINAL_CLOSE = {
    "A1": 110.0, "A2": 105.0, "A3": 98.0, "A4": 106.0,
    "B1": 100.0, "C1": 108.0, "C2": 101.0, "X1": 50.0,
}
_BASE_CLOSE = {"A1": 100.0, "A2": 100.0, "A3": 100.0, "A4": 100.0,
               "B1": 100.0, "C1": 100.0, "C2": 100.0, "X1": 50.0}

SECTOR_OF = {
    "A1": "섹터A", "A2": "섹터A", "A3": "섹터A", "A4": "섹터A",
    "B1": "섹터B", "C1": "섹터C", "C2": "섹터C", "X1": "섹터D",
}
_MEMBERS = list(SECTOR_OF)


def _f1_prices(*, extras: dict[str, dict] | None = None) -> dict:
    """F1 가격 사전 {이름: {날짜: (종가, 등락률, 거래대금)}}.

    extras: {이름: {"volume": fn, "skip": [일 번호], "close": fn}} — Z(상장폐지),
    N1(신규), Y(D60 행 없음) 같은 변형을 더한다. close를 주지 않으면 100 고정.
    """
    prices: dict = {}
    names: dict = dict(_VOLUME)
    if extras:
        names.update(extras)
    for name, spec in names.items():
        if callable(spec):
            vol_fn, skip, close_fn = spec, set(), None
        else:
            vol_fn = spec["volume"]
            skip = set(spec.get("skip", []))
            close_fn = spec.get("close")
        series: dict = {}
        prev_close = None
        for idx, d in enumerate(_CAL, start=1):
            if idx in skip:
                continue
            v = vol_fn(idx)
            if v is None:
                continue
            if close_fn is not None:
                close = close_fn(idx)
            elif name in _FINAL_CLOSE:
                close = _final_close(name, idx)
            else:
                close = 100.0
            change = 0.0 if prev_close is None else round(
                (close / prev_close - 1.0) * 100.0, 4)
            series[d] = (close, change, float(v))
            prev_close = close
        prices[name] = series
    return prices


def _final_close(name: str, idx: int) -> float:
    if idx >= 65:
        return _FINAL_CLOSE[name]
    return _BASE_CLOSE[name]


def f1_window(*, extras: dict[str, dict] | None = None) -> TvDailyWindow:
    return TvDailyWindow(calendar=tuple(_CAL), prices=_f1_prices(extras=extras))


# ---------------------------------------------------------------------------
# AC-VLD-001 — 5일·60일 평균 거래대금
# ---------------------------------------------------------------------------

def _stock(window=None):
    return compute_stock_metrics(window or f1_window())


def test_avg5_avg60_match_hand_computation():
    st = _stock()
    expected_avg5 = {"A1": 100.0, "A2": 40.0, "A3": 12.0, "A4": 30.0,
                     "B1": 60.0, "C1": 90.0, "C2": 10.0, "X1": 0.0}
    expected_avg60 = {"A1": 100.0, "A2": 12.5, "A3": 1160.0 / 60.0,
                      "A4": None, "B1": 60.0, "C1": 35.0, "C2": 10.0,
                      "X1": 0.0}
    for name, exp in expected_avg5.items():
        assert st[name].avg5.value is not None, name
        assert abs(st[name].avg5.value - exp) < _TOL, name
    for name, exp in expected_avg60.items():
        got = st[name].avg60
        if exp is None:
            assert got.value is None, name
            assert got.reason == REASON_INSUFFICIENT_HISTORY, name
        else:
            assert abs(got.value - exp) < _TOL, name


def test_halted_days_count_as_zero_ac001a():
    st = _stock()
    # 정지일을 빼고 평균하면 20 — 12와 구별된다.
    assert abs(st["A3"].avg5.value - 12.0) < _TOL
    assert abs(st["A3"].avg5.value - 20.0) >= _TOL


def test_null_or_negative_volume_is_insufficient_ac001b():
    prices = _f1_prices()
    prices["A1"][_CAL[63]] = (100.0, 0.0, None)   # A1 D64 NULL
    prices["B1"][_CAL[61]] = (100.0, 0.0, -1.0)   # B1 D62 음수
    st = compute_stock_metrics(TvDailyWindow(calendar=tuple(_CAL), prices=prices))
    for name in ("A1", "B1"):
        assert st[name].avg5.value is None, name
        assert st[name].avg5.reason == REASON_INSUFFICIENT_HISTORY, name
        assert st[name].avg60.value is None, name
        assert st[name].avg60.reason == REASON_INSUFFICIENT_HISTORY, name


# ---------------------------------------------------------------------------
# AC-VLD-002 — 이력 부족
# ---------------------------------------------------------------------------

def test_new_listing_avg5_value_avg60_insufficient_ac002():
    st = _stock()
    a4 = st["A4"]
    assert abs(a4.avg5.value - 30.0) < _TOL
    assert a4.avg60.value is None
    assert a4.avg60.reason == REASON_INSUFFICIENT_HISTORY
    assert a4.avg60.value != 0.0 or a4.avg60.value is None


def test_ud_ratio_insufficient_for_short_history_ac002a():
    st = _stock()
    a4 = st["A4"]
    assert a4.ud_ratio.value is None
    assert a4.ud_ratio.reason == REASON_INSUFFICIENT_HISTORY


def test_delisted_stock_absent_ac002b():
    # Z는 D1~D64만 행이 있다(t = D65에 행 없음 → 상장폐지 취급).
    z_spec = {"Z": {"volume": lambda d: 10.0 if d <= 64 else None}}
    window = f1_window(extras=z_spec)
    st = compute_stock_metrics(window)
    assert "Z" not in st
    groups = compute_group_metrics(window, st, SECTOR_OF, _MEMBERS + ["Z"])
    # Z는 어느 그룹 구성원에도 없다(섹터D에 넣어 본다).
    sector_of_z = dict(SECTOR_OF, Z="섹터D")
    groups = compute_group_metrics(window, st, sector_of_z, _MEMBERS + ["Z"])
    d = groups["섹터D"]
    assert "Z" not in d.members


# ---------------------------------------------------------------------------
# AC-VLD-004 — 거래대금 비중과 대장
# ---------------------------------------------------------------------------

def test_share_rank_leader_sector_a_ac004():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    a = g["섹터A"]
    expected = {"A1": 54.9451, "A2": 21.9780, "A4": 16.4835, "A3": 6.5934}
    for name, exp in expected.items():
        assert abs(a.shares[name].value - exp) < _TOL, name
    ranked = sorted(
        (n for n in a.shares if a.shares[n].value is not None),
        key=lambda n: a.ranks[n])
    assert ranked == ["A1", "A2", "A4", "A3"]
    assert a.leader.value == "A1"
    assert a.leader.reason is None
    # 대장 자격은 1위이면서 avg5 ≥ L(50)인 종목에만 — A1 하나다.
    leaders = [n for n in a.members if a.is_leader.get(n) is True]
    assert leaders == ["A1"]


def test_tie_break_by_name_ac004a():
    # 가·나 모두 avg5 = 70 (매일 70). 종가 동일 → r5 = 0.
    vol = {"가": lambda d: 70.0, "나": lambda d: 70.0}
    prices = _f1_prices()
    for name, fn in vol.items():
        series = {}
        prev = None
        for idx, d in enumerate(_CAL, start=1):
            close = 100.0
            change = 0.0 if prev is None else 0.0
            series[d] = (close, change, float(fn(idx)))
            prev = close
        prices[name] = series
    window = TvDailyWindow(calendar=tuple(_CAL), prices=prices)
    st = compute_stock_metrics(window)
    sector_of = dict(SECTOR_OF, 가="합성", 나="합성")
    g = compute_group_metrics(window, st, sector_of, _MEMBERS + ["가", "나"])
    h = g["합성"]
    assert h.ranks["가"] == 1
    assert h.ranks["나"] == 2
    assert h.leader.value == "가"


def test_leader_below_floor_ac004b():
    # 합성 그룹: 1위 avg5 = 30 (< L = 50).
    prices = _f1_prices()
    series = {}
    for idx, d in enumerate(_CAL, start=1):
        v = 30.0 if idx >= 56 else 10.0
        series[d] = (100.0, 0.0, v)
    prices["하위"] = series
    window = TvDailyWindow(calendar=tuple(_CAL), prices=prices)
    st = compute_stock_metrics(window)
    assert st["하위"].avg5.value is not None
    sector_of = dict(SECTOR_OF, 하위="미달그룹")
    g = compute_group_metrics(window, st, sector_of, _MEMBERS + ["하위"])
    h = g["미달그룹"]
    assert h.leader.value is None
    assert h.leader.reason == REASON_BELOW_LIQUIDITY_FLOOR
    for name in h.members:
        assert h.is_leader.get(name) is not True
    # 비중과 순위는 그대로 계산된다.
    assert abs(h.shares["하위"].value - 100.0) < _TOL
    assert h.ranks["하위"] == 1


def test_zero_denominator_group_ac004c():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    d = g["섹터D"]
    assert d.shares["X1"].value is None
    assert d.shares["X1"].reason == REASON_ZERO_DENOMINATOR


# ---------------------------------------------------------------------------
# AC-VLD-005 — 쏠림
# ---------------------------------------------------------------------------

def test_concentration_ac005():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    a = g["섹터A"]
    assert abs(a.top1_share.value - 54.9451) < _TOL
    assert a.concentrated is False
    c = g["섹터C"]
    assert abs(c.top1_share.value - 90.0) < _TOL
    assert c.concentrated is True


def test_concentration_boundary_ac005a():
    # 80·20 두 종목 — 쏠림 80% (이상 비교), 경고 참.
    prices = _f1_prices()
    for name, v in (("큰놈", 80.0), ("작은놈", 20.0)):
        prices[name] = {d: (100.0, 0.0, v) for d in _CAL}
    window = TvDailyWindow(calendar=tuple(_CAL), prices=prices)
    st = compute_stock_metrics(window)
    sector_of = dict(SECTOR_OF, 큰놈="경계", 작은놈="경계")
    g = compute_group_metrics(window, st, sector_of, _MEMBERS + ["큰놈", "작은놈"])
    h = g["경계"]
    assert abs(h.top1_share.value - 80.0) < _TOL
    assert h.concentrated is True


def test_single_member_group_ac005b():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    b = g["섹터B"]
    assert abs(b.top1_share.value - 100.0) < _TOL
    assert b.concentrated is False
    assert b.single_member is True


def test_zero_denominator_precedence_ac005c():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    d = g["섹터D"]
    assert d.top1_share.value is None
    assert d.top1_share.reason == REASON_ZERO_DENOMINATOR
    assert d.concentrated is False
    assert d.single_member is False


# ---------------------------------------------------------------------------
# AC-VLD-006 — 동반 상승 비율
# ---------------------------------------------------------------------------

def test_breadth_sector_a_ac006():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    a = g["섹터A"]
    assert abs(a.breadth.value - 75.0) < _TOL


def test_breadth_all_halted_missing_ac006a():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    d = g["섹터D"]
    assert d.breadth.value is None
    assert d.breadth.reason == REASON_NO_VALID_MEMBERS


def test_breadth_missing_close_excluded_ac006b():
    # Y는 D60 행이 없다 → r5 결측 → 분모에서 빠진다. 섹터E의 유일한 종목이므로
    # 섹터E 동반 상승은 결측(no_valid_members)이다.
    y_spec = {"Y": {"volume": lambda d: 50.0, "skip": [60]}}
    window = f1_window(extras=y_spec)
    st = compute_stock_metrics(window)
    assert st["Y"].r5.value is None
    sector_of = dict(SECTOR_OF, Y="섹터E")
    g = compute_group_metrics(window, st, sector_of, _MEMBERS + ["Y"])
    e = g["섹터E"]
    assert e.breadth.value is None
    assert e.breadth.reason == REASON_NO_VALID_MEMBERS


# ---------------------------------------------------------------------------
# AC-VLD-007 — 그룹 거래대금 배수
# ---------------------------------------------------------------------------

def test_multiple_ac007():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    assert abs(g["섹터A"].multiple.value - 1.1530) < _TOL
    assert abs(g["섹터C"].multiple.value - 2.2222) < _TOL


def test_multiple_member_set_excludes_a4_ac007a():
    # A4(avg60 결측)를 분자에 넣은 1.3805가 나오면 구성원 집합 불일치다.
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    mult = g["섹터A"].multiple.value
    assert abs(mult - 1.3805) >= _TOL


def test_multiple_zero_denominator_ac007b():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    d = g["섹터D"]
    assert d.multiple.value is None
    assert d.multiple.reason == REASON_ZERO_DENOMINATOR


# ---------------------------------------------------------------------------
# AC-VLD-008 — 그룹 액션 판정
# ---------------------------------------------------------------------------

def test_group_action_truth_table_ac008():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    assert g["섹터C"].action is True          # 50% (경계) + 2.2222
    assert g["섹터A"].action is False         # 75% + 1.1530 (θx 미만)
    assert g["섹터D"].action is None          # 판정 불가

    # 합성 그룹: 동반 상승 θb 미만 + 배수 2.0 → false. 개수 기반 비율에서
    # 49.99%는 소규모 그룹으로 정확히 만들 수 없어 40%(2/5)로 미만 경계를 본다.
    # 배수 정확히 2.0: 상승 2종목 avg5 합 70·avg60 합 20, 보합 3종목 avg5=avg60=10
    # → (70+30)/(20+30) = 100/50.
    prices = _f1_prices()
    synthetic = {}
    plans = [
        ("합0", 400.0 / 55.0, 40.0, True),
        ("합1", 450.0 / 55.0, 30.0, True),
        ("합2", 10.0, 10.0, False),
        ("합3", 10.0, 10.0, False),
        ("합4", 10.0, 10.0, False),
    ]
    for name, v_past, v_now, rise in plans:
        series = {}
        prev = None
        for idx, d in enumerate(_CAL, start=1):
            close = 106.0 if (rise and idx >= 65) else 100.0
            v = v_now if idx >= 61 else v_past
            change = 0.0 if prev is None else round(
                (close / prev - 1.0) * 100.0, 4)
            series[d] = (close, change, v)
            prev = close
        prices[name] = series
        synthetic[name] = "합성"
    window = TvDailyWindow(calendar=tuple(_CAL), prices=prices)
    st = compute_stock_metrics(window)
    sector_of = dict(SECTOR_OF, **synthetic)
    g2 = compute_group_metrics(window, st, sector_of, _MEMBERS + list(synthetic))
    h = g2["합성"]
    assert abs(h.breadth.value - 40.0) < _TOL
    assert abs(h.multiple.value - 2.0) < _TOL
    assert h.action is False


# ---------------------------------------------------------------------------
# AC-VLD-009 — 섹터 거래대금 비중의 주간 변화
# ---------------------------------------------------------------------------

def test_share_change_windows_ac009():
    g = compute_group_metrics(f1_window(), _stock(), SECTOR_OF, _MEMBERS)
    expected = {"섹터A": -8.3221, "섹터B": -5.5331, "섹터C": 13.8552,
                "섹터D": 0.0}
    for sector, exp in expected.items():
        assert abs(g[sector].share_change.value - exp) < _TOL, sector
    # 같은 창에서 네 섹터 비중의 합은 100%다 (각 창 따로 검산).
    cur_total, prev_total = 1710.0, 1300.0
    window = f1_window()
    cur = {n: sum(window.prices[n].get(d, (None, None, 0.0))[2] or 0.0
                  for d in window.calendar[-5:]) for n in _MEMBERS}
    prev = {n: sum(window.prices[n].get(d, (None, None, 0.0))[2] or 0.0
                   for d in window.calendar[-10:-5]) for n in _MEMBERS}
    sector_cur: dict = {}
    sector_prev: dict = {}
    for n in _MEMBERS:
        s = SECTOR_OF[n]
        sector_cur[s] = sector_cur.get(s, 0.0) + cur[n]
        sector_prev[s] = sector_prev.get(s, 0.0) + prev[n]
    assert abs(sum(sector_cur.values()) / cur_total * 100 - 100.0) < 1e-9
    assert abs(sum(sector_prev.values()) / prev_total * 100 - 100.0) < 1e-9


def test_share_change_zero_denominator_ac009a():
    # 모든 구성원이 두 창 전체에서 정지 → 합계 0 → 결측.
    prices = _f1_prices()
    for i in range(2):
        prices[f"정지{i}"] = {d: (100.0, 0.0, 0.0) for d in _CAL}
    window = TvDailyWindow(calendar=tuple(_CAL), prices=prices)
    st = compute_stock_metrics(window)
    sector_of = dict(SECTOR_OF, 정지0="멈춤", 정지1="멈춤")
    g = compute_group_metrics(window, st, sector_of, _MEMBERS + ["정지0", "정지1"])
    # 섹터D(X1)도 두 창 합이 0이지만 분모는 U(m) 전체라 섹터D 변화는 0이다.
    # 여기서는 U(m)을 멈춤 그룹만으로 제한해 결측을 본다.
    g2 = compute_group_metrics(window, st, {"정지0": "멈춤", "정지1": "멈춤"},
                               ["정지0", "정지1"])
    assert g2["멈춤"].share_change.value is None
    assert g2["멈춤"].share_change.reason == REASON_ZERO_DENOMINATOR


def test_share_change_new_listing_zero_contribution_ac009b():
    # N1은 D61~D65에만 행(매일 50). 과거 창에서 0을 기여하고 두 창의 구성원은 같다.
    n1 = {"N1": {"volume": lambda d: 50.0 if d >= 61 else None}}
    window = f1_window(extras=n1)
    st = compute_stock_metrics(window)
    sector_of = dict(SECTOR_OF, N1="섹터C")
    members = _MEMBERS + ["N1"]
    g = compute_group_metrics(window, st, sector_of, members)
    expected = {"섹터A": -15.1099, "섹터B": -7.7708, "섹터C": 22.8807}
    for sector, exp in expected.items():
        assert abs(g[sector].share_change.value - exp) < _TOL, sector
    # 구성원 집합은 두 창에서 같다(N1이 둘 다에 속한다).
    assert set(g["섹터C"].members) == {"C1", "C2", "N1"}
    # N1 자신의 avg60은 결측이다(종목 단위 지표).
    assert st["N1"].avg60.value is None
    assert st["N1"].avg60.reason == REASON_INSUFFICIENT_HISTORY


# ---------------------------------------------------------------------------
# AC-VLD-010 — 상승일/하락일 거래대금 비
# ---------------------------------------------------------------------------

def _ud_stock(plan: dict) -> dict:
    """AC-VLD-010용 종목: plan = {"up": n, "down": n, "flat": n, "up_v": v,
    "down_v": v, "flat_v": v}. 창 W(t,50) = D16~D65 안에 plan이 정확히 들어가게
    D1~D15는 보합 0으로 채우고 D16부터 up→down→flat 순으로 배치한다."""
    series = {}
    idx = 1
    prev = 100.0
    lead = len(_CAL) - 50  # 창 밖 선행일 15개
    for _ in range(lead):
        series[_CAL[idx - 1]] = (prev, 0.0, 0.0)
        idx += 1
    for kind, count in (("up", plan.get("up", 0)),
                        ("down", plan.get("down", 0)),
                        ("flat", plan.get("flat", 0))):
        for _ in range(count):
            d = _CAL[idx - 1]
            idx += 1
            if kind == "up":
                close, v = prev + 1.0, plan["up_v"]
            elif kind == "down":
                close, v = prev - 1.0, plan["down_v"]
            else:
                close, v = prev, plan["flat_v"]
            change = round((close / prev - 1.0) * 100.0, 4)
            series[d] = (close, change, float(v))
            prev = close
    while idx <= len(_CAL):
        series[_CAL[idx - 1]] = (prev, 0.0, 0.0)
        idx += 1
    return series


def test_ud_ratio_ac010():
    prices = _f1_prices()
    # U1: 상승 30일 × 20, 하락 20일 × 10 → 3.0
    prices["U1"] = _ud_stock({"up": 30, "down": 20, "up_v": 20.0,
                              "down_v": 10.0})
    # U2: 하락일 없음 → no_down_days
    prices["U2"] = _ud_stock({"up": 50, "up_v": 20.0})
    # U3: 모든 날 보합·거래 0 → no_trades
    prices["U3"] = _ud_stock({"up": 0, "down": 0, "flat": 50, "flat_v": 0.0})
    # U4: 상승 30일 × 20, 하락 10일 × 10, 보합 10일 × 999 → 6.0
    prices["U4"] = _ud_stock({"up": 30, "down": 10, "flat": 10,
                              "up_v": 20.0, "down_v": 10.0, "flat_v": 999.0})
    window = TvDailyWindow(calendar=tuple(_CAL), prices=prices)
    st = compute_stock_metrics(window)
    u1 = st["U1"].ud_ratio
    assert u1.value is not None and abs(u1.value - 3.0) < _TOL
    u2 = st["U2"].ud_ratio
    assert u2.value is None and u2.reason == REASON_NO_DOWN_DAYS
    u3 = st["U3"].ud_ratio
    assert u3.value is None and u3.reason == REASON_NO_TRADES
    u4 = st["U4"].ud_ratio
    assert u4.value is not None and abs(u4.value - 6.0) < _TOL
    # 보합일 999를 분모(0.0594)나 분자에 넣으면 실패다.
    assert abs(u4.value - 0.0594) >= _TOL


# ---------------------------------------------------------------------------
# 경계·구성원 규칙 보강
# ---------------------------------------------------------------------------

def test_not_in_group_universe_reason_code_exists():
    # 이유 코드 상수가 노출된다(종목 표 배선이 쓴다).
    assert REASON_NOT_IN_GROUP_UNIVERSE == "not_in_group_universe"


def test_thresholds_defaults_match_plan_g():
    # plan.md §G D-1 확정값이 기본값이다.
    t = DEFAULT_THRESHOLDS
    assert (t.r5_pct, t.breadth_pct, t.multiple_x, t.concentration_pct,
            t.leader_floor) == (5.0, 50.0, 1.3, 80.0, 50.0)


# ---------------------------------------------------------------------------
# DB 층 — 임시 SQLite로 load_daily_window 본다
# ---------------------------------------------------------------------------

def _write_f1_sqlite(db_path: Path, extras: dict[str, dict] | None = None) -> None:
    prices = _f1_prices(extras=extras)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, "
            "Change REAL, VolumeWon REAL, PRIMARY KEY (Name, Date))")
        rows = [(n, d, c, ch, v)
                for n, series in prices.items()
                for d, (c, ch, v) in series.items()]
        conn.executemany("INSERT INTO stock_prices VALUES (?, ?, ?, ?, ?)", rows)
        conn.commit()
    finally:
        conn.close()


def test_load_daily_window_reads_calendar_and_rows(tmp_path: Path):
    db = tmp_path / "daily.db"
    _write_f1_sqlite(db)
    window = load_daily_window(str(db), _T)
    assert window.t == _T
    assert window.t5 == _T5
    assert len(window.calendar) == 60          # W(t,60) = D6~D65
    assert window.calendar[0] == _CAL[5]
    st = compute_stock_metrics(window)
    assert abs(st["A1"].avg5.value - 100.0) < _TOL
    assert abs(st["A2"].avg60.value - 12.5) < _TOL
    assert st["A4"].avg60.reason == REASON_INSUFFICIENT_HISTORY
    # 상한 생략(None) 분기 — 같은 일봉 DB에서 같은 최신일에 도달한다.
    window_all = load_daily_window(str(db))
    assert window_all.t == _T
    assert len(window_all.calendar) == 60


def test_load_daily_window_empty_db(tmp_path: Path):
    db = tmp_path / "empty.db"
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, "
            "Change REAL, VolumeWon REAL, PRIMARY KEY (Name, Date))")
        conn.commit()
    finally:
        conn.close()
    window = load_daily_window(str(db), _T)
    assert window.t is None
    assert compute_stock_metrics(window) == {}
