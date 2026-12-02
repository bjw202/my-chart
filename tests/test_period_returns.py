# coding: utf-8
"""SPEC-DATA-FRESHNESS-001 — 종목 단위 1W(trading_days_5)와 섹터 라벨 검증.

AC-DFR-011: 합성 일봉 픽스처(11-20~11-30, X·Y·Z)로 t−5 세션 정의·월요일·결측을
판정한다. AC-DFR-012: 섹터 1W는 anchor(t,7) 값 그대로(기준선과 바이트 동일)이고
라벨·구간만 다르다. AC-DFR-013: 이전 정의(weekly_bar) 값은 어느 응답에도 없다.

모든 DB는 tmp_path 합성 픽스처만 쓴다(운영 Output/ DB 무접촉).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from my_chart.analysis.period_returns import (
    DEFINITION_ID,
    compute_trading_days_5,
    market_trading_calendar,
)

# AC-DFR-011 합성 일봉: 시장 거래일 달력 7일(모두 임계 통과 — 각 3행, 중앙값 3의 50% 이상)
DATES = ["2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25",
         "2026-11-26", "2026-11-27", "2026-11-30"]
CLOSES = {
    # X: t−5(11-23)=100 → 11-30=110 → 1W 10.0%
    "X": {"2026-11-20": 95, "2026-11-23": 100, "2026-11-24": 100, "2026-11-25": 100,
          "2026-11-26": 100, "2026-11-27": 100, "2026-11-30": 110},
    # Y: t−5=100 → 120 → 1W 20.0% (1D는 0.0% — 1W≠1D)
    "Y": {"2026-11-20": 100, "2026-11-23": 100, "2026-11-24": 120, "2026-11-25": 120,
          "2026-11-26": 120, "2026-11-27": 120, "2026-11-30": 120},
    # Z: 11-23 행 없음 → 결측(11-20·11-24로 대체 계산 금지)
    "Z": {"2026-11-20": 100, "2026-11-24": 100, "2026-11-25": 100,
          "2026-11-26": 100, "2026-11-27": 100, "2026-11-30": 100},
}


def _make_daily(tmp_path: Path) -> str:
    db = tmp_path / "daily.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL)")
    for name, series in CLOSES.items():
        for d in DATES:
            if d in series:
                conn.execute(
                    "INSERT INTO stock_prices VALUES (?,?,?)", (name, d, series[d]))
    # stage 서비스의 weight_in_sector(AC-SAG-041) 경로가 읽는 최소 stock_meta.
    conn.execute(
        "CREATE TABLE stock_meta (code TEXT PRIMARY KEY, name TEXT, market TEXT,"
        " market_cap INTEGER, sector_major TEXT, sector_minor TEXT)")
    for i, name in enumerate(CLOSES, start=1):
        conn.execute(
            "INSERT INTO stock_meta VALUES (?,?,?,?,?,?)",
            (f"00000{i}", name, "KOSPI", 1_000_000_000, "테스트", "테스트중"))
    conn.commit()
    conn.close()
    return str(db)


def test_market_trading_calendar_includes_all_seven_dates(tmp_path: Path) -> None:
    conn = sqlite3.connect(_make_daily(tmp_path))
    calendar = market_trading_calendar(conn)
    conn.close()
    assert calendar == DATES  # 7개 모두 세션(각 3행 ≥ 중앙값 3의 50%)


def test_t5_window_is_1123_to_1130_and_values(tmp_path: Path) -> None:
    result = compute_trading_days_5(_make_daily(tmp_path))
    assert (result.window_start, result.window_end) == ("2026-11-23", "2026-11-30")
    assert result.returns["X"] == pytest.approx(0.10)
    assert result.returns["Y"] == pytest.approx(0.20)  # 1D(0.0)와 다르다 — 월요일 문제 없음
    assert "Z" not in result.returns  # t−5 행 부재 = 결측(0 아님, 대체 계산 없음)
    assert DEFINITION_ID == "trading_days_5"


def test_missing_daily_db_yields_all_missing(tmp_path: Path) -> None:
    result = compute_trading_days_5(str(tmp_path / "없는.db"))
    assert result.window_start is None and result.window_end is None
    assert result.returns == {}


def test_short_calendar_yields_missing(tmp_path: Path) -> None:
    db = tmp_path / "short.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL)")
    for d in DATES[:4]:  # 세션 4개 — t−5 불가
        conn.execute("INSERT INTO stock_prices VALUES (?,?,?)", ("X", d, 100))
    conn.commit()
    conn.close()
    result = compute_trading_days_5(str(db))
    assert result.returns == {}


def test_stage_response_carries_t5_and_missing_not_zero(tmp_path: Path, monkeypatch) -> None:
    """AC-DFR-011 화면 부분 — stage 응답의 1W가 t5 정의를 따르고 결측은 None이다."""
    from backend.services.stage_service import get_stage_overview

    daily = _make_daily(tmp_path)
    weekly = tmp_path / "weekly.db"
    conn = sqlite3.connect(weekly)
    conn.execute(
        "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, CHG_1W REAL,"
        " CHG_1M REAL, CHG_3M REAL, SMA10 REAL, SMA20 REAL, SMA40 REAL, Volume REAL,"
        " VolumeSMA10 REAL, SMA50 REAL, SMA100 REAL, SMA200 REAL, RS_12M_Rating REAL,"
        " High52W REAL, MAX52 REAL, SMA40_Trend_4M REAL)")
    conn.execute("CREATE TABLE relative_strength (Name TEXT, Date TEXT, RS_12M_Rating REAL, RS_1M_Rating REAL)")
    # 주봉 최신 바 11-30(부분 주, 월요일), 그 전 바 11-27 — 저장 CHG_1W는 X 0.10·Y 0.00
    for name, val in (("X", 0.10), ("Y", 0.00), ("Z", 0.00)):
        for d, close in (("2026-11-27", 100), ("2026-11-30", CLOSES[name]["2026-11-30"])):
            conn.execute(
                "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (name, d, close, val, 0.0, 0.0, 100, 100, 100, 1000, 1000, 100, 100, 100,
                 50, 110, 110, 0.0))
            conn.execute(
                "INSERT INTO relative_strength VALUES (?,?,?,?)", (name, d, 50, 50))
    conn.commit()
    conn.close()

    # 레지스트리 — stage 서비스는 get_sector_registry()로 섹터를 읽는다
    import pandas

    from my_chart import registry

    df = pandas.DataFrame([
        {"Name": "X", "Code": "000001", "Market": "KOSPI", "산업명(대)": "테스트", "산업명(중)": "테스트중"},
        {"Name": "Y", "Code": "000002", "Market": "KOSPI", "산업명(대)": "테스트", "산업명(중)": "테스트중"},
        {"Name": "Z", "Code": "000003", "Market": "KOSPI", "산업명(대)": "테스트", "산업명(중)": "테스트중"},
    ])
    monkeypatch.setattr(registry, "get_sector_registry", lambda: df)

    resp = get_stage_overview(str(weekly), daily_db_path=daily, market="all")
    dump = resp.model_dump()
    assert dump["w1_definition_id"] == "trading_days_5"
    assert dump["w1_window_start"] == "2026-11-23"
    assert dump["w1_window_end"] == "2026-11-30"
    by_name = {s["name"]: s for s in dump["all_stocks"]}
    assert by_name["Y"]["chg_1w"] == pytest.approx(20.0)  # 저장 CHG_1W(0.0%)가 아니다
    assert by_name["X"]["chg_1w"] == pytest.approx(10.0)
    assert by_name["Z"]["chg_1w"] is None  # 결측은 0이 아니다


# ---------------------------------------------------------------------------
# AC-DFR-012 — 섹터 1W(anchor_7d): 값은 기준선과 동일, 라벨·구간만 추가
# ---------------------------------------------------------------------------

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "frozen" / "aggregation-2026-08-11"


def _patched_paths() -> dict[str, object]:
    weekly = str(FIXTURE_DIR / "weekly.db")
    daily = str(FIXTURE_DIR / "daily.db")
    registry_xlsx = str(FIXTURE_DIR / "registry.xlsx")
    return {
        "backend.routers.sectors.WEEKLY_DB_PATH": weekly,
        "backend.routers.sectors.DAILY_DB_PATH": daily,
        "backend.routers.market.WEEKLY_DB_PATH": weekly,
        "backend.routers.market.DAILY_DB_PATH": daily,
        "my_chart.registry.SECTORMAP_PATH": registry_xlsx,
        "my_chart.analysis.sector_metrics.SECTORMAP_PATH": registry_xlsx,
        "my_chart.registry._df_sector": None,
        "my_chart.registry._df_stock": None,
    }


def test_sector_ranking_keeps_values_and_carries_label(monkeypatch) -> None:
    """AC-DFR-012 — ranking 응답: 섹터 1W 구간 시작일 = anchor(t,7) 앵커(독립 재계산 비교)."""
    from unittest.mock import patch

    from my_chart.analysis.sector_metrics import compute_sector_aggregates
    from my_chart.analysis.weekly_grid import anchor, compute_weekly_grid
    from backend.services.sector_ranking_service import (
        SECTOR_W1_DEFINITION_ID,
        SECTOR_W1_LABEL,
        get_sector_ranking,
    )

    weekly = str(FIXTURE_DIR / "weekly.db")
    daily = str(FIXTURE_DIR / "daily.db")
    resp = None
    targets = _patched_paths()
    with patch.multiple("backend.routers.sectors", WEEKLY_DB_PATH=targets["backend.routers.sectors.WEEKLY_DB_PATH"],
                        DAILY_DB_PATH=targets["backend.routers.sectors.DAILY_DB_PATH"]), \
         patch.multiple("my_chart.registry", SECTORMAP_PATH=targets["my_chart.registry.SECTORMAP_PATH"],
                        _df_sector=None, _df_stock=None), \
         patch.multiple("my_chart.analysis.sector_metrics", SECTORMAP_PATH=targets["my_chart.analysis.sector_metrics.SECTORMAP_PATH"]):
        resp = get_sector_ranking(weekly, daily_db_path=daily, market="all", period="1w")

    dump = resp.model_dump()
    assert dump["w1_definition_id"] == SECTOR_W1_DEFINITION_ID == "anchor_7d"
    assert dump["w1_label"] == SECTOR_W1_LABEL == "섹터 1W(7일 기준)"
    assert dump["w1_window_end"] == dump["as_of_date"]

    # 앵커 날짜 독립 재계산 — 같은 격자·같은 규칙 anchor(t,7)로 비교한다(AC-DFR-012).
    date = dump["as_of_date"]
    grid = compute_weekly_grid(weekly, date)
    anchor_bar = anchor(grid, date, 7)
    assert dump["w1_window_start"] == (anchor_bar.date if anchor_bar is not None else None)

    # 섹터 1W 값 자체는 compute_sector_aggregates 원천과 동일하다(D2=label — 값 무변경).
    agg = compute_sector_aggregates(weekly, date, daily_db_path=daily, market="all",
                                    compute_rank_change=False)
    agg_w1 = {a.name: (a.returns["1w"].value if a.returns.get("1w") else None)
              for a in agg.aggregates}
    for item in dump["sectors"]:
        # 응답은 4자리 반올림으로 직렬화된다 — 같은 자리로 바꿔 비교한다.
        raw = agg_w1[item["name"]]
        assert item["returns"]["w1"] == (round(raw, 4) if raw is not None else None)


# ---------------------------------------------------------------------------
# A-1 재현(리더 재검증 2026-12-03) — 트리맵 종목 노드의 t−5 결측(None) 처리
# ---------------------------------------------------------------------------

def test_treemap_stock_without_t5_session_has_none_price_change(monkeypatch, tmp_path) -> None:
    """t−5 세션 행이 없는 종목은 트리맵 종목 노드의 price_change가 None이어야 한다.

    REQ-DFR-011 — 결측은 0으로 접지 않는다. 노드 생성에서 None을 round하면
    TypeError로 트리맵 전체가 503이 된다(상장 직후 종목 하나만 있어도 재현).
    일봉: 7세션 달력에서 종목 B만 t−5 세션(2026-11-23) 행이 없다.
    """
    import sqlite3 as _sq

    from my_chart.analysis import sector_advanced as sa

    dates = DATES  # 2026-11-20 ~ 2026-11-30, t−5 = 2026-11-23
    daily = tmp_path / "daily.db"
    conn = _sq.connect(daily)
    conn.execute(
        "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL)")
    conn.execute(
        "CREATE TABLE stock_meta (name TEXT, code TEXT, sector_major TEXT,"
        " sector_minor TEXT, market TEXT, market_cap REAL, product TEXT)")
    for i, name in enumerate(("A종목", "B종목"), start=1):
        for d in dates:
            if name == "B종목" and d == "2026-11-23":
                continue  # t−5 세션 행 없음
            conn.execute("INSERT INTO stock_prices VALUES (?,?,?)",
                         (name, d, 100.0))
        conn.execute("INSERT INTO stock_meta VALUES (?,?,?,?,?,?,?)",
                     (name, f"00000{i}", "테스트", "테스트중", "KOSPI",
                      1_000_000_000, None))
    conn.commit()
    conn.close()

    weekly = tmp_path / "weekly.db"
    conn = _sq.connect(weekly)
    conn.execute(
        "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, Volume REAL,"
        " SMA10 REAL, SMA40 REAL, SMA40_Trend_4M REAL, CHG_1W REAL, CHG_1M REAL,"
        " CHG_3M REAL, MAX52 REAL, VolumeSMA10 REAL)")
    conn.execute(
        "CREATE TABLE relative_strength (Name TEXT, Date TEXT, RS_12M_Rating REAL, RS_1M_Rating REAL)")
    for name in ("A종목", "B종목"):
        conn.execute(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (name, "2026-11-30", 100.0, 1000.0, 95.0, 90.0, 89.0, 0.01, 0.02,
             0.03, 110.0, 1000.0))
        conn.execute("INSERT INTO relative_strength VALUES (?,?,?,?)",
                     (name, "2026-11-30", 50.0, 50.0))
    conn.commit()
    conn.close()

    monkeypatch.setattr(sa, "DEFAULT_DB_DAILY", str(daily)[:-len(".db")])
    result = sa.compute_treemap_data(str(weekly), period="1w")

    by_name: dict[str, float | None] = {}
    for sector in result.children:
        for stock in sector.children:
            by_name[stock.name] = stock.price_change
    assert by_name == {"A종목": by_name.get("A종목"), "B종목": None}, by_name
    # 존재하는 종목의 값은 None이 아니다(결측이 전염되지 않는다).
    assert by_name["A종목"] is not None
