"""SPEC-SECTOR-EXPLORE-001 — /api/stage/overview 낙폭 필드 검증(AC-SEX-011).

REQ-SEX-011(확정 결정 Q6=A) — ``all_stocks``·``stage2_candidates``의 각 종목이
``dd_52w_pct`` 를 운반한다: (Close ÷ MAX52 − 1) × 100, 소수 둘째 자리 반올림.
Close·MAX52 결측(52봉 미만) 또는 MAX52 비양수면 None. 새 응답 키는
``dd_52w_pct`` 하나뿐이고, 분류가 읽는 같은 주봉 행에서 계산된다.

MAX52 는 주봉 종가의 52봉 이동 최댓값이다(my_chart/price.py:149) — 현재 봉을
포함하므로 값은 0 이하, 종가가 52주 최고 종가에 있으면 0 이다.
"""

from __future__ import annotations

import sqlite3
import tempfile

from backend.services.stage_service import get_stage_overview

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

_DATE = "2026-08-07"

# StageStock 이 이 SPEC 이전부터 운반하던 키 집합 — dd_52w_pct 가 유일한 새 키임을
# 집합 비교로 단정한다(AC-SEX-011 "새 키는 하나뿐").
BASE_KEYS = {
    "code", "name", "market", "sector_major", "sector_minor",
    "stage", "stage_detail", "rs_12m", "rs_1m", "chg_1m",
    "volume_ratio", "close", "sma50", "sma200",
    "chg_1w", "chg_3m", "weight_in_sector", "trading_value",
    "near_52w_high", "avg_tv_5d", "avg_tv_60d", "tv_share_in_group",
    "tv_rank_in_group", "is_tv_leader", "ud_tv_ratio",
    "stage_basis", "weekly30", "overheat",
}


def _row(
    name: str,
    close: float | None,
    max52: float | None,
    *,
    sma10: float = 100.0,
    sma40: float = 80.0,
    rs12m: float = 80.0,
    volume: float = 2_000_000.0,
) -> tuple:
    """stock_prices 33열 행. SMA 열은 항상 채워 분류 가능하게 둔다(AC-SEX-011 Given)."""
    def _v(x: float | None, factor: float) -> float | None:
        return None if x is None else x * factor

    return (
        name, _DATE,
        _v(close, 0.99), _v(close, 1.01), _v(close, 0.98), close,
        volume, 800_000.0,
        0.02, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma40,
        sma40 - 2.0, None, None, sma40 - 2.0,
        _v(close, 1.05), max52, _v(close, 0.7), _v(close, 0.3),
        60.0, 61.0, 62.0, 63.0, 64.0, rs12m, None,
    )


def _make_db(rows: list[tuple]) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(_WEEKLY_DDL)
    conn.execute(_RS_DDL)
    conn.executemany(
        "INSERT INTO stock_prices VALUES (" + ",".join("?" * 33) + ")", rows)
    for r in rows:
        conn.execute(
            "INSERT INTO relative_strength (Name, Date, RS_12M_Rating, RS_1M_Rating) "
            "VALUES (?, ?, ?, ?)",
            (r[0], _DATE, r[31], 55.0))
    conn.commit()
    conn.close()
    return tmp.name


def test_ac_sex_011_drawdown_field_values() -> None:
    """(a) Close=90/MAX52=100 → −10.0, (b) 100/100 → 0.0, (c)(d)(e) → None."""
    db_path = _make_db([
        # (a) — SMA10(80) > SMA40(70), Close > SMA10, RS≥70, CHG_1M>0, 거래량 급증:
        #       stage2_entry 6조건을 모두 통과해 stage2_candidates 에도 실린다.
        _row("후보A", 90.0, 100.0, sma10=80.0, sma40=70.0),
        _row("고점B", 100.0, 100.0),
        _row("결측C", None, 100.0),
        _row("결측D", 90.0, None),
        _row("결측E", 90.0, 0.0),
    ])

    resp = get_stage_overview(db_path)

    by_name = {s.name: s.dd_52w_pct for s in resp.all_stocks}
    assert by_name["후보A"] == -10.0
    assert by_name["고점B"] == 0.0
    assert by_name["결측C"] is None
    assert by_name["결측D"] is None
    assert by_name["결측E"] is None

    # stage2_candidates 도 같은 값을 운반한다(후보A는 6조건 통과 종목).
    cand = {c.name: c.dd_52w_pct for c in resp.stage2_candidates}
    assert "후보A" in cand, f"후보A가 stage2_candidates에 없다: {list(cand)}"
    assert cand["후보A"] == -10.0


def test_ac_sex_011_drawdown_only_new_key_and_rounding() -> None:
    """새 키는 dd_52w_pct 하나뿐이고 값은 소수 둘째 자리에서 반올림된다."""
    db_path = _make_db([
        _row("후보A", 90.0, 100.0, sma10=80.0, sma40=70.0),
        _row("반올림", 95.555, 97.777),
    ])

    resp = get_stage_overview(db_path)

    for stock in resp.all_stocks:
        dump = stock.model_dump()
        # SPEC-WEAK-BASE-LISTS-001 (t42) — StageStock.weak_base 가 새로 더해졌다
        # (acceptance.md §2.3 허용 최소 수정: 제외 집합에 키만 더한다).
        # SPEC-NEW-LISTING-STAGE-001 (t49) — stage_missing_reason 도 같은 방식으로
        # 더한다(REQ-NLS-003, acceptance.md §C 예외 행).
        # t52 — volume_ratio_missing_reason 도 같은 방식으로 더한다(volume_ratio
        # 결측 사유 — 결측 종목은 None 이 아니라 사유 코드를 운반한다).
        assert set(dump) - {"dd_52w_pct", "rs_missing_reason", "weak_base", "stage_missing_reason", "volume_ratio_missing_reason"} == BASE_KEYS, (
            f"{stock.name}: 예상 밖 키 변화 — {set(dump) ^ (BASE_KEYS | {'dd_52w_pct', 'rs_missing_reason', 'weak_base', 'stage_missing_reason', 'volume_ratio_missing_reason'})}"
        )

    by_name = {s.name: s.dd_52w_pct for s in resp.all_stocks}
    # 95.555 / 97.777 − 1 = −0.022718… → −2.2718… → 소수 둘째 자리 반올림 −2.27
    assert by_name["반올림"] == -2.27

    # 기존 키의 값이 같은 입력에 대해 유지된다(near_52w_high 는 기존 산식 그대로).
    a = next(s for s in resp.all_stocks if s.name == "후보A")
    assert isinstance(a.near_52w_high, bool)
    assert a.close == 90.0
