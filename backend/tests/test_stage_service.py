"""stage_service 테스트 — SPEC-SECTOR-AGGREGATION-001 M5.

담당 AC
-------
* **AC-SAG-026** [함수 절] SMA40/SMA10 결측 종목은 stage=None(분류 불가) + 분모 제외.
* **AC-SAG-027** [불변식 §8.6] `stage1+stage2+stage3+stage4+unclassified_count == total`
  이 `distribution` 및 `by_sector` **모든** 엔트리에서 성립. `unclassified_count`·
  `by_sector[i].total` 신설(REQ-SAG-024).
"""

from __future__ import annotations

import sqlite3
import tempfile

import pytest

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


def _row(name: str, close: float, sma10: float | None, sma40: float | None,
         sma40_trend_4m: float | None = None) -> tuple:
    return (
        name, _DATE,
        close * 0.99, close * 1.01, close * 0.98, close,
        1_000_000.0, 800_000.0,
        0.02, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma40,
        sma40_trend_4m, None, None, sma40_trend_4m,
        close * 1.05, close * 1.2, close * 0.7, close - close * 0.7,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _make_db(rows: list[tuple], rs: dict[str, float] | None = None) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(_WEEKLY_DDL)
    conn.execute(_RS_DDL)
    conn.executemany(
        "INSERT INTO stock_prices VALUES (" + ",".join("?" * 33) + ")", rows)
    for name, rating in (rs or {}).items():
        conn.execute(
            "INSERT INTO relative_strength (Name, Date, RS_12M_Rating) VALUES (?, ?, ?)", (name, _DATE, rating))
    conn.commit()
    conn.close()
    return tmp.name


def test_ac_sag_026_new_listing_included_with_stage_none() -> None:
    """AC-SAG-026 번복(SPEC-NEW-LISTING-STAGE-001 REQ-NLS-001·002) — SMA40/SMA10 결측
    종목도 all_stocks 에 들어오고 Stage만 None(미분류)으로 내려간다. 사유 필드는
    stage_missing_reason = "insufficient_history" 다(REQ-NLS-003).
    """
    db_path = _make_db([
        _row("정상", close=120.0, sma10=100.0, sma40=80.0, sma40_trend_4m=78.0),
        _row("결측1", close=50.0, sma10=None, sma40=90.0),
        _row("결측2", close=50.0, sma10=80.0, sma40=None),
    ], rs={"정상": 80.0, "결측1": 60.0, "결측2": 60.0})

    resp = get_stage_overview(db_path)

    names = {s.name for s in resp.all_stocks}
    assert "정상" in names
    assert "결측1" in names
    assert "결측2" in names
    by_name = {s.name: s for s in resp.all_stocks}
    for missing in ("결측1", "결측2"):
        assert by_name[missing].stage is None
        assert by_name[missing].stage_detail is None
        assert by_name[missing].stage_missing_reason == "insufficient_history"
    assert by_name["정상"].stage_missing_reason is None


# ---------------------------------------------------------------------------
# SPEC-NEW-LISTING-STAGE-001 — 신규 상장주 포함 (AC-NLS-001·002·003)
# ---------------------------------------------------------------------------

def test_ac_nls_001_unclassified_stocks_included_stage_null() -> None:
    """AC-NLS-001 — 네 종목이 모두 all_stocks 에 있고 나머지 셋은 Stage만 null 이다.

    REQ-NLS-001·002·003. SMA10 만 NULL 이고 SMA40 은 있는 종목도 분류 불가다
    (classify_stage_or_none 이 None 을 돌려주는 경우 — 기존 "결측1" 형태).
    stage2_candidates 는 분류 불가 종목을 넣지 않는다.
    """
    db_path = _make_db([
        _row("정상", close=120.0, sma10=100.0, sma40=80.0, sma40_trend_4m=78.0),
        _row("SMA40만결측", close=50.0, sma10=80.0, sma40=None),
        _row("둘다결측", close=50.0, sma10=None, sma40=None),
        _row("SMA10만결측", close=50.0, sma10=None, sma40=90.0),
    ], rs={"정상": 80.0, "SMA40만결측": 60.0, "둘다결측": 60.0, "SMA10만결측": 60.0})

    resp = get_stage_overview(db_path)

    names = {s.name for s in resp.all_stocks}
    assert names == {"정상", "SMA40만결측", "둘다결측", "SMA10만결측"}
    by_name = {s.name: s for s in resp.all_stocks}
    # 정상: 정수 Stage + 사유 없음
    assert by_name["정상"].stage in (1, 2, 3, 4)
    assert by_name["정상"].stage_missing_reason is None
    # 분류 불가 셋: stage·stage_detail 모두 None + 사유 insufficient_history
    for missing in ("SMA40만결측", "둘다결측", "SMA10만결측"):
        assert by_name[missing].stage is None
        assert by_name[missing].stage_detail is None
        assert by_name[missing].stage_missing_reason == "insufficient_history"
    # stage2_candidates 에는 분류 불가 종목이 없다
    candidate_names = {c.name for c in resp.stage2_candidates}
    assert candidate_names.isdisjoint({"SMA40만결측", "둘다결측", "SMA10만결측"})


def test_ac_nls_002_no_false_zero_for_missing_fields() -> None:
    """AC-NLS-002 — 분류 불가 종목의 sma50·sma200·chg_1m 은 거짓 0 이 아닌 None 이다.

    REQ-NLS-004. sma50 = SMA10 값(없으면 None), sma200 = None(SMA40 NULL),
    chg_1m = CHG_1M 이 NULL 이면 None. 정상 종목의 세 필드는 입력 행에서 독립 계산.
    """
    db_path = _make_db([
        _row("정상", close=120.0, sma10=100.0, sma40=80.0, sma40_trend_4m=78.0),
        _row("SMA10없음", close=50.0, sma10=None, sma40=None),
    ], rs={"정상": 80.0})
    # SMA10 이 있고 CHG_1M 이 NULL 인 분류 불가 종목을 더한다(base[9] = CHG_1M).
    row = list(_row("CHG없음", close=60.0, sma10=55.0, sma40=None))
    row[9] = None
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO stock_prices VALUES (" + ",".join("?" * 33) + ")", tuple(row))
    conn.commit()
    conn.close()

    resp = get_stage_overview(db_path)
    by_name = {s.name: s for s in resp.all_stocks}

    # 분류 불가 종목
    assert by_name["SMA10없음"].stage is None
    assert by_name["SMA10없음"].sma200 is None       # SMA40 NULL
    assert by_name["SMA10없음"].sma50 is None        # SMA10 없음
    assert by_name["CHG없음"].stage is None
    assert by_name["CHG없음"].sma200 is None
    assert by_name["CHG없음"].sma50 == 55.0          # SMA10 값은 살린다
    assert by_name["CHG없음"].chg_1m is None         # CHG_1M NULL
    # 정상 종목 — 입력 행에서 독립 계산한 기대값
    assert by_name["정상"].sma50 == 100.0
    assert by_name["정상"].sma200 == 80.0
    assert by_name["정상"].chg_1m == round(0.05 * 100, 2)  # 5.0


def test_ac_nls_003_aggregation_denominators_unchanged() -> None:
    """AC-NLS-003 — all_stocks 의 null-stage 수 == unclassified_count 항등식(시장 필터 포함).

    REQ-NLS-006·007. distribution·by_sector 는 raw_stocks 에서 계산되므로 all_stocks
    포함 변화와 무관하다. AC-SAG-027 시험(위)이 기존 단언을 그대로 지킨다 — 여기서는
    all_stocks 모집단과 분포의 동치만 더 단언한다.
    """
    db_path = _make_db([
        _row("정상1", close=120.0, sma10=100.0, sma40=80.0, sma40_trend_4m=78.0),
        _row("정상2", close=90.0, sma10=70.0, sma40=60.0, sma40_trend_4m=58.0),
        _row("둘다결측", close=50.0, sma10=None, sma40=None),
        _row("SMA10만결측", close=50.0, sma10=None, sma40=90.0),
    ], rs={"정상1": 80.0, "정상2": 60.0, "둘다결측": 60.0, "SMA10만결측": 60.0})

    resp = get_stage_overview(db_path)

    null_count = sum(1 for s in resp.all_stocks if s.stage is None)
    assert null_count == resp.distribution.unclassified_count
    assert len(resp.all_stocks) == resp.distribution.total
    assert (resp.distribution.stage1 + resp.distribution.stage2 + resp.distribution.stage3
            + resp.distribution.stage4 + resp.distribution.unclassified_count
            == resp.distribution.total)


def test_ac_sag_027_stage_sum_identity_distribution_and_by_sector() -> None:
    """AC-SAG-027 — distribution 및 by_sector 모든 엔트리에서 합계 항등식이 성립."""
    db_path = _make_db([
        _row("알파", close=120.0, sma10=100.0, sma40=80.0, sma40_trend_4m=78.0),
        _row("베타", close=50.0, sma10=80.0, sma40=90.0, sma40_trend_4m=95.0),
        _row("감마", close=200.0, sma10=None, sma40=None),  # 분류 불가
    ], rs={"알파": 80.0, "베타": 60.0, "감마": 60.0})

    resp = get_stage_overview(db_path)
    d = resp.distribution
    assert d.stage1 + d.stage2 + d.stage3 + d.stage4 + d.unclassified_count == d.total
    assert d.unclassified_count >= 1, "분류 불가 종목이 distribution 에 반영되지 않았다"

    assert resp.by_sector, "by_sector 항목이 비어있다"
    for b in resp.by_sector:
        assert b.stage1 + b.stage2 + b.stage3 + b.stage4 + b.unclassified_count == b.total, (
            f"{b.sector}: 합계 항등식 위반 — {b}")


def test_ac_sag_027_unclassified_not_absorbed_into_stage1() -> None:
    """분류 불가 종목이 Stage 1 카운트에 흡수되지 않는다."""
    db_path = _make_db([
        _row("결측", close=100.0, sma10=None, sma40=None),
    ], rs={"결측": 50.0})

    resp = get_stage_overview(db_path)
    assert resp.distribution.stage1 == 0
    assert resp.distribution.unclassified_count == 1


# ---------------------------------------------------------------------------
# SPEC-NEW-LISTING-GAP-001 — rs_missing_reason 사유 판정 (AC-NLG-001·003·011)
# ---------------------------------------------------------------------------

def _nlr_row(name: str, close: float, sma10: float | None, sma40: float | None, *,
             volume: float | None = 1_000_000.0,
             rs_12m: float | None = 75.0) -> tuple:
    """사유 판정 시험용 행 — ``Volume`` 과 ``RS_12M`` 원시값을 자유롭게 둔다.

    ``_row`` 튜플의 6번째 칸이 ``Volume``, 31번째 칸이 ``RS_12M`` 원시값이다
    (DDL 열 순서 기준). RS 등급 행은 ``rs=`` 로 별도 넣는다.
    """
    base = list(_row(name, close=close, sma10=sma10, sma40=sma40))
    base[6] = volume
    base[31] = rs_12m
    return tuple(base)


def test_nlg_001_missing_reason_groups_and_candidate_null() -> None:
    """AC-NLG-001 — 네 종목군을 정확히 가른다(정상·거래정지·이력 부족·집계 제외).

    REQ-NLG-002·003·007. 등급 0.0 종목도 사유 없음(None)이다. Stage 2 진입
    후보는 RS 임계(RS>=70)를 넘어야 하므로 후보의 사유는 항상 None 이다.
    rs_12m 불변(REQ-NLG-006): 결측 종목도 0.0 으로 나간다.
    """
    db_path = _make_db([
        _nlr_row("정상", close=120.0, sma10=100.0, sma40=80.0),
        _nlr_row("정상0", close=120.0, sma10=100.0, sma40=80.0),
        _nlr_row("거래정지", close=100.0, sma10=95.0, sma40=90.0, volume=0.0),
        _nlr_row("이력부족", close=100.0, sma10=95.0, sma40=90.0, rs_12m=None),
        _nlr_row("집계제외", close=100.0, sma10=95.0, sma40=90.0, rs_12m=1.2),
    ], rs={"정상": 80.0, "정상0": 0.0})

    resp = get_stage_overview(db_path)
    by_name = {s.name: s for s in resp.all_stocks}
    assert by_name["정상"].rs_missing_reason is None
    assert by_name["정상0"].rs_missing_reason is None  # 등급 0.0 도 RS 행이 있으므로 사유 없음
    assert by_name["거래정지"].rs_missing_reason == "halted"
    assert by_name["이력부족"].rs_missing_reason == "insufficient_history"
    assert by_name["집계제외"].rs_missing_reason == "excluded"
    # REQ-NLG-003 — 사유는 한 종목에 정확히 하나(열거형 값 하나)다.
    assert all(
        s.rs_missing_reason in (None, "halted", "insufficient_history", "excluded")
        for s in resp.all_stocks
    )
    # AC-NLG-001 — Stage 2 진입 후보 응답도 같은 규칙: 후보는 항상 null 이다.
    assert all(c.rs_missing_reason is None for c in resp.stage2_candidates)
    # AC-NLG-003 — rs_12m 값 불변: 결측은 0.0, 보유는 등급 반올림값.
    assert by_name["거래정지"].rs_12m == 0.0
    assert by_name["정상"].rs_12m == 80.0


_NLR_NO_RS12M_COLS = (
    "Name TEXT, Date TEXT, Close REAL, SMA10 REAL, SMA40 REAL, SMA40_Trend_4M REAL, "
    "CHG_1W REAL, CHG_1M REAL, CHG_3M REAL, Volume REAL, VolumeSMA10 REAL, MAX52 REAL"
)


def _make_no_rs12m_db(rows: list[tuple]) -> str:
    """``RS_12M`` 열이 없는 주봉 픽스처(test_universe.py:373 열 목록과 같은 형태)."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(f"CREATE TABLE stock_prices ({_NLR_NO_RS12M_COLS})")
    conn.execute(
        "CREATE TABLE relative_strength (Name TEXT, Date TEXT, RS_12M_Rating REAL, RS_1M_Rating REAL)")
    conn.executemany("INSERT INTO stock_prices VALUES (" + ",".join("?" * 12) + ")", rows)
    conn.commit()
    conn.close()
    return tmp.name


def _nlr_no_rs12m_row(name: str, date: str, *, volume: float) -> tuple:
    return (name, date, 100.0, 95.0, 90.0, 89.0, 0.02, 0.05, 0.10, volume, 800_000.0, 110.0)


def test_nlg_011_missing_columns_query_does_not_break() -> None:
    """AC-NLG-011 — ``RS_12M``·``Volume`` 열이 없는 픽스처에서 쿼리가 깨지지 않는다.

    REQ-NLG-004: 열이 없으면 해당 분류를 내지 않는다 — ``RS_12M`` 열이 없으면
    ``insufficient_history`` 를, ``Volume`` 열이 없으면 ``halted`` 를 내지 않고,
    남는 결측은 ``excluded`` 로 떨어진다.
    """
    from backend.services.stage_service import _load_extended_weekly_fields

    date = "2026-08-07"
    # (1) Volume 은 있고 RS_12M 은 없는 픽스처(test_universe.py:373 열 목록 형태) —
    #     확장 쿼리가 RS_12M 을 무조건 읽으면 no such column 으로 깨진다.
    db_path = _make_no_rs12m_db([
        _nlr_no_rs12m_row("정지후보", date, volume=0.0),
        _nlr_no_rs12m_row("일반후보", date, volume=500.0),
    ])
    ext = _load_extended_weekly_fields(db_path, date)
    assert ext["정지후보"]["volume"] == 0.0      # Volume 열은 읽힌다
    assert "rs_12m_raw" not in ext["정지후보"]   # RS_12M 열 부재 — 키 자체가 없다

    # (2) 같은 픽스처로 종목 응답까지 — RS 등급 행이 없는 종목의 사유에
    #     insufficient_history 는 나오지 않는다(RS_12M 열 부재).
    resp = get_stage_overview(db_path)
    by_name = {s.name: s for s in resp.all_stocks}
    assert "정지후보" in by_name and "일반후보" in by_name  # 예외 없이 응답
    assert by_name["정지후보"].rs_missing_reason == "halted"    # Volume 열은 있으므로 가능
    assert by_name["일반후보"].rs_missing_reason == "excluded"  # RS_12M 열 부재 → insufficient 아님
    assert all(s.rs_missing_reason != "insufficient_history" for s in resp.all_stocks)

    # (3) Volume·RS_12M 둘 다 없는 임시 테이블(test_period_returns.py:107에서 두 열을
    #     뺀 형태; RS_12M_Rating 열은 있어도 정확한 열 이름 RS_12M 이 아니면 무시한다) —
    #     halted 도 나오지 않는다.
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(
        "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, CHG_1W REAL,"
        " CHG_1M REAL, CHG_3M REAL, SMA10 REAL, SMA20 REAL, SMA40 REAL,"
        " VolumeSMA10 REAL, SMA50 REAL, SMA100 REAL, SMA200 REAL, RS_12M_Rating REAL,"
        " High52W REAL, MAX52 REAL, SMA40_Trend_4M REAL)")
    conn.execute(
        "CREATE TABLE relative_strength (Name TEXT, Date TEXT, RS_12M_Rating REAL, RS_1M_Rating REAL)")
    conn.execute(
        "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("무열종목", date, 100.0, 0.01, 0.02, 0.03, 95.0, 95.0, 90.0, 800.0, 100.0,
         100.0, 100.0, 50.0, 110.0, 110.0, 0.0))
    conn.commit()
    conn.close()
    ext2 = _load_extended_weekly_fields(tmp.name, date)
    assert "volume" not in ext2["무열종목"]
    assert "rs_12m_raw" not in ext2["무열종목"]
    # Volume 열이 아예 없는 픽스처는 분류기의 sp.Volume 참조(기존 코드, REQ-NLG-001
    # 불변) 때문에 응답 경로를 못 타므로, 서비스가 넘기는 것과 같은 인자로 사유
    # 판정을 직접 확인한다: 열 부재 플래그(False)로 halted·insufficient 둘 다 안 나온다.
    from backend.services.stage_service import _missing_reason

    assert _missing_reason(None, None, False, None, False) == "excluded"

