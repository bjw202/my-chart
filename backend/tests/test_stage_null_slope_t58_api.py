# coding: utf-8
"""t58 — Stage overview·버블·트리맵 응답에서 기울기 NULL 종목은 분류 불가다.

서비스 계층 검증: 40주 로더(stage_classifier)가 NULL 기울기를 그대로 넘기면
- get_stage_overview는 stage=None + stage_missing_reason="insufficient_history",
  distribution.unclassified_count에 포함하고(기존 classify_stage_or_none 경로),
- screen_stage2_entry 후보에서 빠지며(기존 _screen_from_stocks None 가드),
- compute_stock_bubble·compute_treemap_data는 stage=None으로 내려간다
  (classify_stage_or_none 위임 — StockBubble.stage·TreemapNode.stage는 int | None).

대조군: 기울기가 실제로 있는 종목과 정확히 0인 종목(거래정지)은 판정 불변.
"""
from __future__ import annotations

import sqlite3

import pytest

from backend.services.stage_service import get_stage_overview

_DATE = "2026-11-27"

_WEEKLY_DDL = """
CREATE TABLE IF NOT EXISTS stock_prices (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    Open REAL, High REAL, Low REAL, Close REAL,
    Volume REAL, VolumeSMA10 REAL,
    CHG_1W REAL, CHG_1M REAL, CHG_2M REAL, CHG_3M REAL,
    CHG_6M REAL, CHG_9M REAL, CHG_12M REAL,
    SMA10 REAL, SMA20 REAL, SMA40 REAL,
    SMA40_Trend_1M REAL, SMA40_Trend_2M REAL,
    SMA40_Trend_3M REAL, SMA40_Trend_4M REAL,
    MAX10 REAL, MAX52 REAL, min52 REAL, Close_52min REAL,
    RS_1M REAL, RS_2M REAL, RS_3M REAL,
    RS_6M REAL, RS_9M REAL, RS_12M REAL, RS_Line REAL,
    PRIMARY KEY (Name, Date)
)
"""

_RS_DDL = """
CREATE TABLE IF NOT EXISTS relative_strength (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    RS_12M_Rating REAL,
    RS_1M_Rating REAL,
    PRIMARY KEY (Name, Date)
)
"""

_STOCK_META_DDL = """
CREATE TABLE IF NOT EXISTS stock_meta (
    name TEXT, code TEXT, sector_major TEXT,
    sector_minor TEXT, market TEXT, market_cap REAL, product TEXT
)
"""


def _row(name: str, close: float, sma10: float, sma40: float,
         sma40_trend_4m: float | None, volume: float,
         vol_sma: float = 900_000.0) -> tuple:
    return (
        name, _DATE,
        close * 0.99, close * 1.01, close * 0.98, close,
        volume, vol_sma,
        0.02, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma40,
        sma40_trend_4m, None, None, sma40_trend_4m,
        close * 1.05, close * 1.2, close * 0.7, close - close * 0.7,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _make_db(tmp_path, with_meta: bool = False) -> str:
    db_path = str(tmp_path / "weekly_t58_api.db")
    conn = sqlite3.connect(db_path)
    conn.execute(_WEEKLY_DDL)
    conn.execute(_RS_DDL)
    if with_meta:
        conn.execute(_STOCK_META_DDL)
    # (Name, Close, SMA10, SMA40, Trend_4M, RS, Volume)
    stocks = [
        # 기울기 NULL + 종가 < 40주선 → 고친 뒤 분류 불가 (고치기 전: Stage 4 Late)
        ("아래종목", 90.0, 100.0, 110.0, None, 50.0, 1_000_000.0),
        # 기울기 NULL + 종가 > 40주선 → 고친 뒤 분류 불가 (고치기 전: Stage 2 Early)
        ("위종목", 120.0, 115.0, 100.0, None, 80.0, 2_000_000.0),
        # 기울기 있음 — 판정 불변 가드 (Stage 2 Strong)
        ("정상상승", 120.0, 115.0, 100.0, 0.02, 80.0, 2_000_000.0),
        # 기울기 정확히 0(거래정지) — NULL 아니므로 판정 불변 가드 (Stage 2 Strong)
        ("거래정지", 120.0, 115.0, 100.0, 0.0, 80.0, 0.0),
    ]
    conn.executemany(
        "INSERT INTO stock_prices VALUES (" + ",".join("?" * 33) + ")",
        [_row(n, c, s10, s40, t, v) for n, c, s10, s40, t, r, v in stocks])
    for n, c, s10, s40, t, r, v in stocks:
        conn.execute(
            "INSERT INTO relative_strength (Name, Date, RS_12M_Rating) "
            "VALUES (?, ?, ?)", (n, _DATE, r))
    if with_meta:
        for n, c, s10, s40, t, r, v in stocks:
            conn.execute(
                "INSERT INTO stock_meta VALUES (?,?,?,?,?,?,?)",
                (n, "000000", "테스트섹터", "테스트중분류", "KOSPI",
                 1_000_000_000.0, None))
    conn.commit()
    conn.close()
    return db_path


@pytest.fixture()
def db(tmp_path) -> str:
    return _make_db(tmp_path)


@pytest.fixture()
def db_meta(tmp_path) -> str:
    return _make_db(tmp_path, with_meta=True)


def test_overview_null_slope_stocks_unclassified(db) -> None:
    """기울기 NULL 2종목은 stage=None + insufficient_history + unclassified_count."""
    resp = get_stage_overview(db)
    by_name = {s.name: s for s in resp.all_stocks}
    for name in ("아래종목", "위종목"):
        s = by_name[name]
        assert s.stage is None, (
            f"{name}: stage가 None이 아니라 {s.stage!r} 다 — NULL 기울기를 0으로 "
            "접은 기존 판정이다")
        assert s.stage_detail is None
        assert s.stage_missing_reason == "insufficient_history"
    d = resp.distribution
    assert d.unclassified_count == 2, (
        f"unclassified_count={d.unclassified_count} — 기울기 NULL 2종목이 "
        "분류 불가 집계에 들어오지 않았다")
    # 고치기 전: 아래종목 Stage 4 로 접혔다 — stage4는 0이어야 하고, stage2는
    # 대조군 2개(정상상승 Stage 2 Strong·거래정지 Stage 2 Early)만으로 2다
    assert d.stage4 == 0 and d.stage2 == 2, (
        f"stage2={d.stage2} stage4={d.stage4} — NULL 접기 판정이 집계에 남아 있다")


def test_candidates_exclude_null_slope(db) -> None:
    """기울기 NULL 종목은 6조건을 통과해도 진입 후보가 아니다."""
    cand_names = {c.name for c in resp_candidates(db)}
    for name in ("아래종목", "위종목"):
        assert name not in cand_names, (
            f"{name}: 기울기 NULL 종목이 진입 후보에 들어 있다(고치기 전 동작)")
    assert "정상상승" in cand_names  # 기울기 있는 대조군 유지


def resp_candidates(db: str):
    resp = get_stage_overview(db)
    return resp.stage2_candidates


def test_real_slope_stocks_unchanged(db) -> None:
    """기울기 있는 종목·정확히 0인 종목(거래정지)은 판정이 그대로다.

    실제 0 기울기(거래정지)는 기존 판정대로 Stage 2 Early다 — NULL만 분류
    불가로 갈라진다.
    """
    resp = get_stage_overview(db)
    by_name = {s.name: s for s in resp.all_stocks}
    assert by_name["정상상승"].stage == 2
    assert by_name["정상상승"].stage_detail == "Stage 2 Strong"
    assert by_name["정상상승"].stage_missing_reason is None
    assert by_name["거래정지"].stage == 2, (
        f"거래정지: stage={by_name['거래정지'].stage!r} — 대조군 판정이 바뀌었다")
    assert by_name["거래정지"].stage_detail == "Stage 2 Early"
    assert by_name["거래정지"].stage_missing_reason is None


def test_stock_bubble_null_slope_stage_none(db_meta) -> None:
    """종목 버블: 기울기 NULL 종목은 stage=None이다(고치기 전: Stage 4·Stage 2)."""
    from my_chart.analysis.sector_advanced import compute_stock_bubble

    bubbles = {b.name: b for b in compute_stock_bubble(
        db_meta, sector_name="테스트섹터", period="1m")}
    for name in ("아래종목", "위종목"):
        b = bubbles[name]
        assert b.stage is None, (
            f"{name}: 버블 stage가 None이 아니라 {b.stage!r} 다 — NULL 접기 판정이다")
        assert b.stage_detail is None
    assert bubbles["정상상승"].stage == 2  # 대조군 불변
    assert bubbles["거래정지"].stage == 2  # 대조군 불변(실제 0 — Stage 2 Early)


def test_treemap_null_slope_stage_none(db_meta) -> None:
    """트리맵: 기울기 NULL 종목은 stage=None이다."""
    from my_chart.analysis.sector_advanced import compute_treemap_data

    root = compute_treemap_data(db_meta, period="1m")
    leaf = {}
    for sector in root.children:
        for s in sector.children:
            leaf[s.name] = s
    for name in ("아래종목", "위종목"):
        assert leaf[name].stage is None, (
            f"{name}: 트리맵 stage가 None이 아니라 {leaf[name].stage!r} 다")
    assert leaf["정상상승"].stage == 2  # 대조군 불변
    assert leaf["거래정지"].stage == 2  # 대조군 불변
