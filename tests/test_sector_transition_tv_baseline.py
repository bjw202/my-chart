"""재현 테스트: 섹터 전환 알림의 거래대금 조건(조건 4)이 항상 거짓이다 (SPEC-VALUE-LEADERS-001 AC-VLD-014·015).

결함: ``detect_sector_transitions`` 가 기준값을 현재값과 같게 두어(``prev_tv_by_name =
current_tv_by_name``) 비율이 늘 1.0 이다. 그래서 "거래대금 4주 평균 대비 1.5배 이상"·
"0.5배 이하" 신호가 절대 나오지 않는다.

기대 동작(design.md §4, D-13 확정안): 주 창 k = (G[−k−1], G[−k]] 의 일봉 ``VolumeWon``
일평균 합 V_k 를 섹터 표 소속(U(all), 현재 기준일)으로 구하고, R = V_1 ÷ mean(V_2..V_5)
이 1.5 이상이면 강세, 0.5 이하이면 약세 신호를 낸다.

픽스처 F2(acceptance.md §1.2): 격자 6주, 섹터 S(s1·s2)·W(w1·w2)·T(t1).
    기준 4주 일평균 합: S 100 · W 100 · T 100
    현재 주 일평균 합: S 200 · W 40 · T 100  → 비율 2.0 / 0.4 / 1.0
순위·RS·Stage 2 신호는 ``_transition_rankings`` 를 고정해 S·W 에 각 3개를 준다. RRG 신호는 없다.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

import my_chart.analysis.sector_advanced as sa
from tests.rsr_fixtures import make_weekly_db, price_row

_STRONG = "거래대금 4주 평균 대비 1.5배 이상"
_WEAK = "거래대금 4주 평균 대비 0.5배 이하"

#: 섹터 소속 — (주봉 stock_meta.sector_major, 레지스트리 대분류)
_SECTOR_OF = {
    "s1": ("S", "S"), "s2": ("S", "S"),
    "w1": ("W", "W"), "w2": ("W", "W"),
    "t1": ("T", "T"),
}
#: 종목별 기준 4주 일 VolumeWon (억원)
_BASELINE = {"s1": 60.0, "s2": 40.0, "w1": 50.0, "w2": 50.0, "t1": 100.0}
#: 종목별 현재 주 일 VolumeWon (억원)
_CURRENT = {"s1": 120.0, "s2": 80.0, "w1": 20.0, "w2": 20.0, "t1": 100.0}

_FIRST_FRIDAY = date(2024, 1, 5)
_N_GRID = 6


def _fridays(n: int) -> list[date]:
    return [_FIRST_FRIDAY + timedelta(weeks=i) for i in range(n)]


def _window_days(friday: date, n_days: int) -> list[str]:
    """금요일로 끝나는 주의 마지막 ``n_days`` 평일."""
    return [(friday - timedelta(days=i)).isoformat() for i in reversed(range(n_days))]


def build_f2(
    tmp_path: Path,
    monkeypatch,
    *,
    n_grid: int = _N_GRID,
    current: dict[str, float] | None = None,
    baseline: dict[str, float] | None = None,
    days_in_week: dict[int, int] | None = None,
    sector_of: dict[str, tuple[str, str]] | None = None,
) -> tuple[str, str]:
    """F2 변형 (weekly_db, daily_db) 를 만든다.

    Args:
        n_grid: 격자 날짜 수(기본 6).
        current/baseline: 종목별 현재 주·기준 주 일 ``VolumeWon``(덮어쓰기).
        days_in_week: 격자 인덱스(0=G1) → 그 날짜로 끝나는 주의 거래일 수(기본 5, 0=행 없음).
        sector_of: 종목 → (주봉 섹터, 레지스트리 섹터).
    """
    current = {**_CURRENT, **(current or {})}
    baseline = {**_BASELINE, **(baseline or {})}
    sector_of = sector_of or _SECTOR_OF
    days_in_week = days_in_week or {}
    fridays = _fridays(n_grid)
    names = list(sector_of)

    # --- 주봉 DB: 격자 날짜마다 모든 종목 행(종가·거래량 > 0) + stock_meta ---------
    rows = [price_row(n, f.isoformat(), Close=100.0, Volume=1000.0)
            for n in names for f in fridays]
    weekly_db = make_weekly_db(tmp_path, rows) + ".db"
    conn = sqlite3.connect(weekly_db)
    try:
        conn.execute(
            "CREATE TABLE stock_meta (name TEXT PRIMARY KEY, code TEXT, sector_major TEXT, "
            "sector_minor TEXT, market TEXT, market_cap REAL, product TEXT)")
        conn.executemany(
            "INSERT INTO stock_meta VALUES (?, ?, ?, NULL, 'KOSPI', 1.0e12, NULL)",
            [(n, f"{i:06d}", sector_of[n][0]) for i, n in enumerate(names)])
        conn.commit()
    finally:
        conn.close()

    # --- 일봉 DB: 주 창마다 거래일(기본 5) × 종목 -------------------------------------
    daily_db = str(tmp_path / "daily.db")
    daily_rows: list[tuple] = []
    for idx in range(1, n_grid):  # G1 은 창의 시작 경계일 뿐
        is_current = idx == n_grid - 1
        for d in _window_days(fridays[idx], days_in_week.get(idx, 5)):
            for n in names:
                v = current[n] if is_current else baseline[n]
                daily_rows.append((n, d, 100.0, 0.0, v))
    conn = sqlite3.connect(daily_db)
    try:
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, Change REAL, "
            "VolumeWon REAL, PRIMARY KEY (Name, Date))")
        conn.executemany("INSERT INTO stock_prices VALUES (?, ?, ?, ?, ?)", daily_rows)
        conn.commit()
    finally:
        conn.close()

    # --- 레지스트리·유효 유니버스·운영 경로 고정 -----------------------------------
    registry = pd.DataFrame([
        {"Code": f"{i:06d}", "Name": n, "Market": "KOSPI", "산업명(대)": sector_of[n][1],
         "산업명(중)": sector_of[n][1], "주요제품": "-"}
        for i, n in enumerate(names)
    ])
    monkeypatch.setattr("my_chart.registry._load_sectormap", lambda *a, **k: registry.copy())
    monkeypatch.setattr("my_chart.registry._df_sector", None)
    monkeypatch.setattr(
        "my_chart.analysis.sector_metrics._valid_universe", lambda *a, **k: None)
    monkeypatch.setattr(sa, "DEFAULT_DB_DAILY", daily_db[: -len(".db")])

    # --- 다른 신호 고정: S 강세 3개, W 약세 3개, T 없음 / RRG 신호 없음 --------------
    tm = sa._TransitionMetrics
    cur = {"S": tm(2, 90.0, 65.0, 60.0), "W": tm(8, 10.0, 35.0, 20.0), "T": tm(5, 50.0, 50.0, 40.0)}
    prev = {"S": tm(8, 10.0, 50.0, 40.0), "W": tm(2, 90.0, 50.0, 40.0), "T": tm(5, 50.0, 50.0, 40.0)}
    monkeypatch.setattr(sa, "_transition_rankings", lambda *a, **k: (cur, prev))
    monkeypatch.setattr(sa, "compute_rrg_data", lambda *a, **k: [])
    return weekly_db, daily_db


#: F2 기본 경우에서 거래대금 이외 조건이 만드는 신호(순서 포함).
_S_OTHER = ["순위 6단계 상승 (8위 → 2위)", "RS 평균 15.0pt 상승", "Stage 2 비율 20.0%p 상승"]
_W_OTHER = ["순위 6단계 하락 (2위 → 8위)", "RS 평균 15.0pt 하락", "Stage 2 비율 20.0%p 하락"]


def _signals(alerts: sa.SectorAlerts) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    return ({a.name: a.signals for a in alerts.emerging_leaders},
            {a.name: a.signals for a in alerts.weakening_sectors})


def _tv_signals(alerts: sa.SectorAlerts) -> list[tuple[str, str]]:
    strong, weak = _signals(alerts)
    return [(name, s) for group in (strong, weak) for name, sigs in group.items()
            for s in sigs if s.startswith("거래대금")]


def _non_tv(sigs: list[str]) -> list[str]:
    return [s for s in sigs if not s.startswith("거래대금")]


def _tv_warnings(caplog) -> list[logging.LogRecord]:
    return [r for r in caplog.records
            if r.name == "my_chart.analysis.sector_advanced" and r.levelno >= logging.WARNING]


# ---------------------------------------------------------------------------
# AC-VLD-014 — 안내 테스트 + 재현 테스트
# ---------------------------------------------------------------------------

def test_fixture_reaches_tv_block(tmp_path, monkeypatch) -> None:
    """변경 전 거래대금 블록이 예외 없이 S 값을 얻는다 — RED 가 예외 삼킴이 아님을 보인다."""
    import my_chart.analysis.sector_metrics as sm
    from my_chart.analysis.weekly_grid import compute_weekly_grid

    weekly_db, daily_db = build_f2(tmp_path, monkeypatch)

    # 블록이 부르는 함수를 직접 부른다(정의 줄이 아닌 호출 — 변경 후에도 함수는 남아 있다).
    bubbles = sa.compute_sector_bubble(weekly_db, period="1w")
    by_name = {b.name: b.trading_value for b in bubbles}
    assert by_name.get("S", 0) > 0, by_name

    # U(all) 고정 확인: 레지스트리 ∩ 기준일 주봉 스냅숏 ∩ 유효 유니버스(None=제한 없음)
    # (모듈 속성으로 불러야 build_f2 의 고정이 보인다)
    sector_to_stocks, _market_of = sm._load_registry_mapping(None)
    assert sm._valid_universe(weekly_db, daily_db, None, None) is None
    g6 = compute_weekly_grid(weekly_db).dates[-1]
    conn = sqlite3.connect(weekly_db)
    try:
        snapshot = {r[0] for r in conn.execute(
            "SELECT Name FROM stock_prices WHERE Date = ?", (g6,))}
    finally:
        conn.close()
    assert {"s1", "s2"} <= set(sector_to_stocks["S"]) & snapshot


def test_tv_spike_raises_strength_signal(tmp_path, monkeypatch, caplog) -> None:
    """현재 주 일평균 합이 기준 4주 평균의 2.0배인 S 에 강세 거래대금 신호가 붙는다."""
    weekly_db, daily_db = build_f2(tmp_path, monkeypatch)
    with caplog.at_level(logging.WARNING, logger="my_chart.analysis.sector_advanced"):
        alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db)
    strong, _weak = _signals(alerts)

    assert "S" in strong, f"(1) S 가 emerging_leaders 에 없다: {strong}"
    assert _STRONG in strong["S"], f"(2) S 신호에 거래대금 강세가 없다: {strong['S']}"
    assert _tv_warnings(caplog) == []


def test_tv_drop_raises_weakness_signal(tmp_path, monkeypatch, caplog) -> None:
    """AC-VLD-014a — W(비율 0.4)는 약세 거래대금 신호, T(1.0)는 거래대금 신호 없음."""
    weekly_db, daily_db = build_f2(tmp_path, monkeypatch)
    with caplog.at_level(logging.WARNING, logger="my_chart.analysis.sector_advanced"):
        alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db)
    _strong, weak = _signals(alerts)

    assert "W" in weak, weak
    assert _WEAK in weak["W"], weak["W"]
    assert not [s for name, s in _tv_signals(alerts) if name == "T"]
    assert _tv_warnings(caplog) == []


@pytest.mark.parametrize(
    ("current", "sector", "expected"),
    [
        ({"s1": 90.0, "s2": 60.0}, "S", _STRONG),     # 150 / 100 = 1.5 → 포함
        ({"s1": 89.0, "s2": 60.0}, "S", None),        # 149 / 100 = 1.49 → 없음
        ({"w1": 25.0, "w2": 25.0}, "W", _WEAK),       # 50 / 100 = 0.5 → 포함
    ],
    ids=["ratio_1_50", "ratio_1_49", "ratio_0_50"],
)
def test_tv_ratio_boundaries(tmp_path, monkeypatch, current, sector, expected) -> None:
    """AC-VLD-014b — 기준값 경계는 "이상/이하" 쪽에 포함된다."""
    weekly_db, daily_db = build_f2(tmp_path, monkeypatch, current=current)
    alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db)
    got = [s for name, s in _tv_signals(alerts) if name == sector]
    assert got == ([expected] if expected else []), got


def test_short_week_makes_no_fake_signal(tmp_path, monkeypatch) -> None:
    """AC-VLD-014c — G4 로 끝나는 주가 3거래일이어도 일평균 비교라 가짜 신호가 없다."""
    weekly_db, daily_db = build_f2(
        tmp_path, monkeypatch, days_in_week={3: 3},
        current={"s1": 60.0, "s2": 40.0})
    alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db)
    assert not [s for name, s in _tv_signals(alerts) if name == "S"]


def test_membership_follows_registry_not_weekly_meta(tmp_path, monkeypatch) -> None:
    """AC-VLD-014d — 주봉 소속 S·레지스트리 소속 T 인 종목 x 는 S 의 비율에 들어가지 않는다."""
    sector_of = {**_SECTOR_OF, "x": ("S", "T")}
    weekly_db, daily_db = build_f2(
        tmp_path, monkeypatch, sector_of=sector_of,
        current={"s1": 60.0, "s2": 40.0, "x": 300.0}, baseline={"x": 0.0})
    alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db)
    strong, _weak = _signals(alerts)
    assert _STRONG not in strong.get("S", []), strong


# ---------------------------------------------------------------------------
# AC-VLD-015 — 기준 이력 부족과 예외
# ---------------------------------------------------------------------------

def _assert_no_tv_but_other_signals_kept(alerts: sa.SectorAlerts) -> None:
    strong, weak = _signals(alerts)
    assert _tv_signals(alerts) == []
    assert _non_tv(strong["S"]) == _S_OTHER
    assert _non_tv(weak["W"]) == _W_OTHER


def test_insufficient_grid_dates(tmp_path, monkeypatch) -> None:
    """AC-VLD-015a — 격자 날짜 5개면 거래대금 조건을 건너뛴다."""
    weekly_db, daily_db = build_f2(tmp_path, monkeypatch, n_grid=5)
    _assert_no_tv_but_other_signals_kept(
        sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db))


def test_insufficient_no_daily_db(tmp_path, monkeypatch) -> None:
    """AC-VLD-015b — ``daily_db_path=None`` 이면 거래대금 조건을 건너뛴다."""
    weekly_db, _daily_db = build_f2(tmp_path, monkeypatch)
    _assert_no_tv_but_other_signals_kept(
        sa.detect_sector_transitions(weekly_db, daily_db_path=None))


def test_insufficient_empty_baseline_week(tmp_path, monkeypatch) -> None:
    """AC-VLD-015c — G3 로 끝나는 기준 주에 거래일이 없으면 거래대금 조건을 건너뛴다."""
    weekly_db, daily_db = build_f2(tmp_path, monkeypatch, days_in_week={2: 0})
    _assert_no_tv_but_other_signals_kept(
        sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db))


def test_insufficient_zero_baseline(tmp_path, monkeypatch) -> None:
    """AC-VLD-015d — S 의 기준 4주 일평균 합이 모두 0 이면 S 의 거래대금 조건을 건너뛴다."""
    weekly_db, daily_db = build_f2(tmp_path, monkeypatch, baseline={"s1": 0.0, "s2": 0.0})
    alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=daily_db)
    strong, weak = _signals(alerts)
    assert not [s for name, s in _tv_signals(alerts) if name == "S"]
    assert _non_tv(strong["S"]) == _S_OTHER
    assert _non_tv(weak["W"]) == _W_OTHER


def test_exception_is_logged_and_other_signals_kept(tmp_path, monkeypatch, caplog) -> None:
    """AC-VLD-015e — ``stock_prices`` 없는 빈 SQLite 면 경고를 남기고 거래대금 조건만 건너뛴다."""
    weekly_db, _daily_db = build_f2(tmp_path, monkeypatch)
    empty_db = str(tmp_path / "empty.db")
    sqlite3.connect(empty_db).close()

    with caplog.at_level(logging.WARNING, logger="my_chart.analysis.sector_advanced"):
        alerts = sa.detect_sector_transitions(weekly_db, daily_db_path=empty_db)

    _assert_no_tv_but_other_signals_kept(alerts)
    warnings = _tv_warnings(caplog)
    assert warnings, "sector_advanced 로거의 WARNING 기록이 없다"
    assert any("OperationalError" in r.getMessage() for r in warnings), [
        r.getMessage() for r in warnings]
