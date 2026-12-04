# coding: utf-8
"""t58 — 40주 기울기(SMA40_Trend_4M)가 빈 종목은 기울기 0이 아니라 분류 불가다.

배경: 저장 열 SMA40_Trend_4M은 40주선이 생긴 지 16주가 안 된 신규 상장주에서
NULL이다. 종목 40주 로더(stage_classifier._load_stocks_for_classification)와 섹터
로더(sector_metrics._load_weekly_snapshot)는 이 NULL을 0.0으로 접어 왔다 — 접힌
기울기 0으로 하락 종목은 Stage 4 Late, 상승 종목은 Stage 2 Early로 판정되고, 섹터
Stage 2 % 분모에도 들어간다. 30주 로더는 NULL을 접지 않고 classify_stage_or_none이
(None, None)을 돌려준다(분류 불가).

결정(2026-12-04 사용자): D1 기울기가 비면 분류 불가(30주와 같은 규칙). D2 섹터
쪽도 함께 — sector_metrics는 SMA10·SMA40 결측과 똑같이 stage2=None(Stage 2 %
분모 제외, t54 맞춤 유지). 대조군: 기울기가 실제로 0인 종목(거래정지)은 NULL이
아니므로 판정이 그대로다.
"""
from __future__ import annotations

import sqlite3

import pytest

from my_chart.analysis.sector_metrics import _aggregate_members, _build_member
from my_chart.analysis.stage_classifier import (
    _load_stocks_for_classification,
    classify_stage_or_none,
    screen_stage2_entry,
)

_DATE = "2026-11-27"


def _make_db(db_path: str) -> None:
    """SMA10·SMA40은 있고 SMA40_Trend_4M만 NULL인 종목 2 + 대조군 2."""
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE stock_prices (
            Name TEXT, Date TEXT, Close REAL, Volume REAL, SMA10 REAL,
            SMA40 REAL, SMA40_Trend_4M REAL, CHG_1W REAL, CHG_1M REAL,
            CHG_3M REAL, VolumeSMA10 REAL, MAX52 REAL
        );
        CREATE TABLE relative_strength (
            Name TEXT, Date TEXT, RS_12M_Rating REAL, RS_1M_Rating REAL
        );
        """
    )
    # (Name, Close, SMA10, SMA40, SMA40_Trend_4M, RS, Volume, VolumeSMA10)
    stocks = [
        # 기울기 NULL + 종가 < 40주선 → 고친 뒤 분류 불가 (고치기 전: Stage 4 Late)
        ("아래종목", 90.0, 100.0, 110.0, None, 50.0, 1_000_000.0, 900_000.0),
        # 기울기 NULL + 종가 > 40주선 → 고친 뒤 분류 불가 (고치기 전: Stage 2 Early,
        # 진입 후보 6조건까지 통과하던 종목)
        ("위종목", 120.0, 115.0, 100.0, None, 80.0, 2_000_000.0, 900_000.0),
        # 기울기 있음 — 판정 불변 가드 (Stage 2 Strong: 0.02 > 0.5%)
        ("정상상승", 120.0, 115.0, 100.0, 0.02, 80.0, 2_000_000.0, 900_000.0),
        # 기울기 정확히 0(거래정지) — NULL이 아니므로 판정 불변 가드 (Stage 2 Strong)
        ("거래정지", 120.0, 115.0, 100.0, 0.0, 80.0, 0.0, 900_000.0),
    ]
    for name, close, sma10, sma40, trend, rs, vol, vol_sma in stocks:
        conn.execute(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (name, _DATE, close, vol, sma10, sma40, trend,
             0.01, 0.04, 0.10, vol_sma, close * 1.10),
        )
        conn.execute(
            "INSERT INTO relative_strength VALUES (?,?,?,?)", (name, _DATE, rs, None))
    conn.commit()
    conn.close()


@pytest.fixture()
def db(tmp_path) -> str:
    db_path = str(tmp_path / "weekly_t58.db")
    _make_db(db_path)
    return db_path


def _loader_rows(db_path: str) -> dict[str, dict]:
    import sqlite3 as _sqlite3

    conn = _sqlite3.connect(db_path)
    try:
        rows = _load_stocks_for_classification(conn, _DATE)
    finally:
        conn.close()
    return {r["Name"]: r for r in rows}


def test_loader_keeps_null_slope(db) -> None:
    """로더는 기울기 NULL을 0.0으로 접지 않는다 — 그대로 None이다."""
    rows = _loader_rows(db)
    for name in ("아래종목", "위종목"):
        assert rows[name]["SMA40_slope"] is None, (
            f"{name}: 로더가 기울기 NULL을 {rows[name]['SMA40_slope']!r} 로 접었다"
            " — 분류 불가(None)를 유지해야 한다")
    assert rows["정상상승"]["SMA40_slope"] == pytest.approx(0.02)
    assert rows["거래정지"]["SMA40_slope"] == pytest.approx(0.0)


def test_null_slope_is_unclassified(db) -> None:
    """기울기 NULL 종목은 (None, None) 분류 불가다(30주와 같은 규칙)."""
    rows = _loader_rows(db)
    for name in ("아래종목", "위종목"):
        assert classify_stage_or_none(rows[name]) == (None, None), (
            f"{name}: 분류 불가가 아니라 {classify_stage_or_none(rows[name])} 로 "
            "판정됐다 — NULL 기울기를 0으로 접은 기존 동작이다")


def test_real_zero_slope_stock_judgment_unchanged(db) -> None:
    """기울기가 정확히 0인 종목(거래정지)은 NULL이 아니므로 판정이 그대로다.

    실제 0 기울기는 Stage 2 Strong(slope > 0.5%)이 아니라 P5 기본 판정인
    Stage 2 Early로 유지된다 — NULL이면 분류 불가로 갈라지는 것이 이 카드의
    구분점이다(RED·GREEN 모두 (2, 'Stage 2 Early')).
    """
    rows = _loader_rows(db)
    assert classify_stage_or_none(rows["거래정지"]) == (2, "Stage 2 Early")
    assert classify_stage_or_none(rows["정상상승"]) == (2, "Stage 2 Strong")


def test_entry_candidates_exclude_null_slope(db) -> None:
    """진입 후보 6조건을 모두 통과하던 기울기 NULL 종목은 후보에서 빠진다."""
    cands = {c["name"]: c for c in screen_stage2_entry(db, _DATE)}
    for name in ("아래종목", "위종목"):
        assert name not in cands, (
            f"{name}: 기울기 NULL 종목이 진입 후보에 들어 있다(고치기 전 동작)")
    assert "정상상승" in cands  # 기울기 있는 대조군 — 후보 유지
    assert "거래정지" not in cands  # 거래량 0 — 조건 4 미충족(불변)


def test_sector_member_stage2_none_for_null_slope(db) -> None:
    """섹터 집계 멤버의 stage2는 기울기 NULL 종목에서 None이다(분모 제외)."""
    import sqlite3 as _sqlite3

    from my_chart.analysis.sector_metrics import _load_weekly_snapshot

    conn = _sqlite3.connect(db)
    try:
        snapshot = _load_weekly_snapshot(conn, _DATE)
    finally:
        conn.close()
    for name in ("아래종목", "위종목"):
        member = _build_member(name, snapshot[name], caps={}, high52_map={})
        assert member.stage2 is None, (
            f"{name}: 섹터 멤버 stage2가 None이 아니라 {member.stage2!r} 다 — "
            "기울기 NULL을 0으로 접어 분모에 넣은 기존 동작이다")


def test_sector_stage2_pct_denominator_excludes_null_slope(db) -> None:
    """Stage 2 % 분모에서 기울기 NULL 종목이 빠진다.

    아래종목(기울기 NULL, Stage 2 아님) + 정상상승(Stage 2) 2종목 중 Stage 2 %는
    고친 뒤 100%다(NULL 종목이 분모에서 빠진다) — 고치기 전에는 50%였다
    (NULL 종목이 stage2=False로 분모에 있었음). coverage.stage도 1.0 → 0.5로
    갈라진다(Stage 판정 가능 종목 비율).
    """
    import sqlite3 as _sqlite3

    from my_chart.analysis.sector_metrics import _load_weekly_snapshot

    conn = _sqlite3.connect(db)
    try:
        snapshot = _load_weekly_snapshot(conn, _DATE)
    finally:
        conn.close()
    members = [
        _build_member("아래종목", snapshot["아래종목"], caps={}, high52_map={}),
        _build_member("정상상승", snapshot["정상상승"], caps={}, high52_map={}),
    ]
    aggregate, _fallback = _aggregate_members("테스트섹터", members, cap=1.0)
    assert aggregate.stage2_pct.value == pytest.approx(100.0), (
        f"stage2_pct={aggregate.stage2_pct.value} — 기울기 NULL 종목이 Stage 2 % "
        "분모에 남아 있다")
    assert aggregate.coverage.stage == pytest.approx(0.5), (
        f"coverage.stage={aggregate.coverage.stage} — 기울기 NULL이 "
        "coverage 분모에 남아 있다")
