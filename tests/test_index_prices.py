"""SPEC-DAILY-INDEX-001 M1 — 지수 일봉 수집·저장 시험 (AC-DIX-001~006, 023).

모든 시험은 임시 DB(tmp_path)와 가짜 HTTP(price_naver 패치)로 돈다.
가짜 price_naver는 심볼을 구분한다(KOSPI·KOSDAQ·종목). 심볼 비구분 가짜를 쓰면
종목 행이 지수 행으로 저장되고 RS_Line 분모가 종목 종가가 되어 1.0이 된다.
기대값은 전부 손으로 계산한 리터럴이다.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

INDEX_COLUMNS = {"Name", "Date", "Open", "High", "Low", "Close", "Volume"}


def _frame(rows: list[tuple]) -> pd.DataFrame:
    """(날짜, 시, 고, 저, 종, 거래량) 행 목록 → price_naver 반환 형식의 DataFrame."""
    df = pd.DataFrame(
        {
            "Open": [r[1] for r in rows],
            "High": [r[2] for r in rows],
            "Low": [r[3] for r in rows],
            "Close": [r[4] for r in rows],
            "Volume": [r[5] for r in rows],
        },
        index=pd.to_datetime([r[0] for r in rows]),
    )
    df.index.name = "Date"
    return df


# AC-DIX-001: 열 값이 서로 다른 지수 3행씩 (KOSPI 2026-11-30 행은 문서의 리터럴)
KOSPI_OHLCV = _frame([
    ("2026-11-26", 4980.10, 5030.55, 4950.25, 5001.35, 241100.0),
    ("2026-11-27", 5001.35, 5040.00, 4990.10, 5012.87, 233250.0),
    ("2026-11-30", 5012.87, 5221.17, 5012.87, 5221.17, 255468.0),
])
KOSDAQ_OHLCV = _frame([
    ("2026-11-26", 880.10, 892.55, 875.25, 889.35, 1021100.0),
    ("2026-11-27", 889.35, 901.00, 884.10, 897.87, 1033250.0),
    ("2026-11-30", 897.87, 915.17, 897.87, 910.17, 1155468.0),
])

# AC-DIX-006/023: KOSPI 종가 5000·5100·5200, KOSDAQ 종가 900·880·940, 종목 종가 10000·10500·10400
_RS_DATES = ["2026-11-26", "2026-11-27", "2026-11-30"]
KOSPI_RS = _frame([(d, c, c, c, c, 1000.0) for d, c in zip(_RS_DATES, (5000.0, 5100.0, 5200.0))])
KOSDAQ_RS = _frame([(d, c, c, c, c, 2000.0) for d, c in zip(_RS_DATES, (900.0, 880.0, 940.0))])
STOCK_RS = _frame(
    [(d, c, c + 50.0, c - 50.0, c, 100000.0) for d, c in zip(_RS_DATES, (10000.0, 10500.0, 10400.0))]
)

REGISTRY = pd.DataFrame({
    "Code": ["005930", "000660", "247540"],
    "Name": ["삼성전자", "SK하이닉스", "에코프로비엠"],
    "Market": ["KOSPI", "KOSPI", "KOSDAQ"],  # KOSDAQ 소속 종목 1개 포함 (Q1=A 확인용)
})


class FakeNaver:
    """심볼을 구분하는 price_naver 가짜. 호출한 첫 인자를 기록한다."""

    def __init__(self, frames: dict[str, pd.DataFrame], stock: pd.DataFrame, raising: tuple[str, ...] = ()):
        self.frames = frames
        self.stock = stock
        self.raising = raising
        self.calls: list[str] = []

    def __call__(self, name, *args, **kwargs):
        self.calls.append(name)
        if name in self.raising:
            raise RuntimeError(f"simulated {name} failure")
        return self.frames.get(name, self.stock)


def _run_load(tmp_path: Path, monkeypatch, fake: FakeNaver, db_name: str = "daily") -> str:
    """일봉 적재를 임시 DB에 한 번 실행하고 DB 파일 경로를 돌려준다."""
    import my_chart.registry as reg
    from my_chart.db.daily import price_daily_db

    monkeypatch.setattr("my_chart.db.daily.price_naver", fake)
    monkeypatch.setattr("my_chart.db.daily.time.sleep", lambda _: None)
    monkeypatch.setattr("my_chart.registry._load_sectormap", lambda: REGISTRY.copy())
    reg._df_stock = None  # 같은 시험 안의 재실행에서도 패치한 등록부를 쓰도록 캐시 초기화
    db_path = str(tmp_path / db_name)
    price_daily_db(db_name=db_path, max_workers=2)
    full = db_path + ".db"
    assert full.startswith(str(tmp_path)), "가드: 운영 DB가 아닌 tmp_path를 써야 한다"
    return full


def _query(db_file: str, sql: str, params: tuple = ()) -> list[tuple]:
    conn = sqlite3.connect(db_file)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def _fake(kospi=None, kosdaq=None, stock=STOCK_RS, raising=()):
    frames = dict(KOSPI=kospi, KOSDAQ=kosdaq)
    return FakeNaver(frames, stock, raising=raising)


# ---------------------------------------------------------------------------
# AC-DIX-001 — 지수 OHLCV 저장 (REQ-DIX-001, 007)
# ---------------------------------------------------------------------------


def test_index_ohlcv_rows_match_response_literals(tmp_path, monkeypatch):
    db = _run_load(tmp_path, monkeypatch, _fake(KOSPI_OHLCV, KOSDAQ_OHLCV))

    rows = _query(db, "SELECT Name, Date, Open, High, Low, Close, Volume FROM index_prices ORDER BY Name, Date")
    assert len(rows) == 6
    # KOSDAQ가 KOSPI보다 먼저 정렬된다 (ORDER BY Name)
    assert rows[:3] == [
        ("KOSDAQ", "2026-11-26", 880.10, 892.55, 875.25, 889.35, 1021100.0),
        ("KOSDAQ", "2026-11-27", 889.35, 901.00, 884.10, 897.87, 1033250.0),
        ("KOSDAQ", "2026-11-30", 897.87, 915.17, 897.87, 910.17, 1155468.0),
    ]
    assert rows[3:] == [
        ("KOSPI", "2026-11-26", 4980.10, 5030.55, 4950.25, 5001.35, 241100.0),
        ("KOSPI", "2026-11-27", 5001.35, 5040.00, 4990.10, 5012.87, 233250.0),
        ("KOSPI", "2026-11-30", 5012.87, 5221.17, 5012.87, 5221.17, 255468.0),
    ]
    # 거래량은 원본 그대로(1000으로 나누거나 거래대금으로 바꾸지 않는다)
    assert rows[5][6] == 255468.0
    # 열 이름 집합이 정확히 7개이고 거래대금 열이 없다 (REQ-DIX-007)
    cols = {r[1] for r in _query(db, "PRAGMA table_info(index_prices)")}
    assert cols == INDEX_COLUMNS


# ---------------------------------------------------------------------------
# AC-DIX-002 — 멱등과 갱신 (REQ-DIX-002)
# ---------------------------------------------------------------------------


def test_index_load_idempotent_and_updates(tmp_path, monkeypatch):
    fake = _fake(KOSPI_OHLCV, KOSDAQ_OHLCV)
    db = _run_load(tmp_path, monkeypatch, fake)
    first = _query(db, "SELECT * FROM index_prices ORDER BY Name, Date")
    assert len(first) == 6

    _run_load(tmp_path, monkeypatch, fake)  # 같은 입력으로 한 번 더
    second = _query(db, "SELECT * FROM index_prices ORDER BY Name, Date")
    assert second == first and len(second) == 6

    changed = KOSPI_OHLCV.copy()
    changed.loc[pd.Timestamp("2026-11-30"), "Close"] = 5300.00
    _run_load(tmp_path, monkeypatch, _fake(changed, KOSDAQ_OHLCV))
    rows = _query(db, "SELECT Close FROM index_prices WHERE Name='KOSPI' AND Date='2026-11-30'")
    assert rows == [(5300.00,)]
    assert _query(db, "SELECT COUNT(*) FROM index_prices") == [(6,)]


# ---------------------------------------------------------------------------
# AC-DIX-003 — 한 지수 실패 시 계속 (REQ-DIX-003)
# ---------------------------------------------------------------------------


def test_kosdaq_failure_keeps_kospi_and_stocks(tmp_path, monkeypatch, caplog):
    fake = _fake(KOSPI_OHLCV, KOSDAQ_OHLCV, raising=("KOSDAQ",))
    with caplog.at_level(logging.WARNING, logger="my_chart.db.daily"):
        db = _run_load(tmp_path, monkeypatch, fake)  # 예외 없이 끝나야 한다

    assert _query(db, "SELECT DISTINCT Name FROM index_prices") == [("KOSPI",)]
    assert _query(db, "SELECT COUNT(*) FROM index_prices WHERE Name='KOSDAQ'") == [(0,)]
    assert _query(db, "SELECT COUNT(DISTINCT Name) FROM stock_prices") == [(3,)]
    assert any("KOSDAQ" in r.getMessage() and r.levelno >= logging.WARNING for r in caplog.records)


def test_empty_index_response_writes_nothing(tmp_path, monkeypatch, caplog):
    """엣지: 지수 응답이 비어 있으면 행을 쓰지 않고 경고를 남기며 종목 적재는 계속된다."""
    fake = _fake(KOSPI_OHLCV, pd.DataFrame())
    with caplog.at_level(logging.WARNING, logger="my_chart.db.daily"):
        db = _run_load(tmp_path, monkeypatch, fake)

    assert _query(db, "SELECT DISTINCT Name FROM index_prices") == [("KOSPI",)]
    assert _query(db, "SELECT COUNT(DISTINCT Name) FROM stock_prices") == [(3,)]
    assert any("KOSDAQ" in r.getMessage() for r in caplog.records)


def test_index_store_error_leaves_no_partial_rows(tmp_path, monkeypatch, caplog):
    """REQ-DIX-003: 저장 도중 변환 오류가 나도 그 지수의 행을 일부만 쓰지 않는다."""
    bad = KOSDAQ_OHLCV.astype(object).copy()
    bad.iloc[2, bad.columns.get_loc("Close")] = "not-a-number"  # 마지막 행만 변환 불가
    fake = _fake(KOSPI_OHLCV, bad)
    with caplog.at_level(logging.WARNING, logger="my_chart.db.daily"):
        db = _run_load(tmp_path, monkeypatch, fake)

    assert _query(db, "SELECT COUNT(*) FROM index_prices WHERE Name='KOSDAQ'") == [(0,)]
    assert _query(db, "SELECT COUNT(*) FROM index_prices WHERE Name='KOSPI'") == [(3,)]
    assert any("KOSDAQ" in r.getMessage() for r in caplog.records)


# ---------------------------------------------------------------------------
# AC-DIX-004 — 종목 테이블 오염 없음 (REQ-DIX-005)
# ---------------------------------------------------------------------------


def test_stock_prices_has_no_index_rows_pollution(tmp_path, monkeypatch):
    db = _run_load(tmp_path, monkeypatch, _fake(KOSPI_OHLCV, KOSDAQ_OHLCV))

    stock_names = {r[0] for r in _query(db, "SELECT DISTINCT Name FROM stock_prices")}
    assert "KOSPI" not in stock_names and "KOSDAQ" not in stock_names
    assert stock_names == {"삼성전자", "SK하이닉스", "에코프로비엠"}
    index_names = {r[0] for r in _query(db, "SELECT DISTINCT Name FROM index_prices")}
    assert index_names == {"KOSPI", "KOSDAQ"}


# ---------------------------------------------------------------------------
# AC-DIX-005 — 기존 DB 마이그레이션 (REQ-DIX-004)
# ---------------------------------------------------------------------------


def test_legacy_db_gets_index_table_without_touching_stock_prices(tmp_path, monkeypatch):
    from my_chart.db.daily import _DAILY_COLS, _ensure_daily_table

    legacy = tmp_path / "daily.db"
    conn = sqlite3.connect(str(legacy))
    _ensure_daily_table(conn)  # 현행 방식으로 만든 index_prices 없는 일봉 DB
    before = [r[1] for r in conn.execute("PRAGMA table_info(stock_prices)").fetchall()]
    assert conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='index_prices'"
    ).fetchall() == []
    conn.close()

    db = _run_load(tmp_path, monkeypatch, _fake(KOSPI_OHLCV, KOSDAQ_OHLCV), db_name="daily")  # 같은 파일에 적재

    assert db == str(legacy)
    assert _query(db, "SELECT name FROM sqlite_master WHERE type='table' AND name='index_prices'") == [
        ("index_prices",)
    ]
    after = [r[1] for r in _query(db, "PRAGMA table_info(stock_prices)")]
    assert after == before
    assert len(after) == 32 == len(_DAILY_COLS)
    assert "RS_Line_KOSDAQ" not in after


# ---------------------------------------------------------------------------
# AC-DIX-006 — 지수당 요청 1회와 RS_Line 불변 (REQ-DIX-006)
# ---------------------------------------------------------------------------


def test_request_count_one_per_index(tmp_path, monkeypatch):
    fake = _fake(KOSPI_RS, KOSDAQ_RS)
    _run_load(tmp_path, monkeypatch, fake)

    assert fake.calls.count("KOSPI") == 1
    assert fake.calls.count("KOSDAQ") == 1
    # 종목 3개는 각각 한 번씩만 받는다
    assert sorted(c for c in fake.calls if c not in ("KOSPI", "KOSDAQ")) == sorted(
        ["삼성전자", "SK하이닉스", "에코프로비엠"]
    )


def test_rs_line_unchanged_kospi_denominator_for_all_stocks(tmp_path, monkeypatch):
    db = _run_load(tmp_path, monkeypatch, _fake(KOSPI_RS, KOSDAQ_RS))

    expected = dict([("2026-11-26", 2.0), ("2026-11-27", 10500.0 / 5100.0), ("2026-11-30", 2.0)])
    for name in ("삼성전자", "SK하이닉스", "에코프로비엠"):  # 에코프로비엠은 Market=KOSDAQ
        rows = dict(_query(db, "SELECT Date, RS_Line FROM stock_prices WHERE Name=?", (name,)))
        assert set(rows) == set(expected)
        for date, value in expected.items():
            assert rows[date] == pytest.approx(value, rel=1e-9), f"{name} {date}"
        # KOSDAQ 종가(900, 880, 940)로 나눈 값(11.11, 11.93, 11.06)이 아니다
        assert rows["2026-11-26"] != pytest.approx(10000.0 / 900.0)

    cols = [r[1] for r in _query(db, "PRAGMA table_info(stock_prices)")]
    assert len(cols) == 32
    assert "RS_Line_KOSDAQ" not in cols


# ---------------------------------------------------------------------------
# AC-DIX-023 — KOSPI 수집 실패 (REQ-DIX-003, 006, PRESERVE)
# ---------------------------------------------------------------------------


def test_kospi_failure_keeps_stocks_with_null_rs_line(tmp_path, monkeypatch, caplog):
    fake = _fake(KOSPI_RS, KOSDAQ_RS, raising=("KOSPI",))
    with caplog.at_level(logging.WARNING, logger="my_chart.db.daily"):
        db = _run_load(tmp_path, monkeypatch, fake)  # 예외 없이 끝나야 한다

    assert _query(db, "SELECT DISTINCT Name FROM index_prices") == [("KOSDAQ",)]
    assert _query(db, "SELECT COUNT(*) FROM index_prices WHERE Name='KOSDAQ'") == [(3,)]
    assert _query(db, "SELECT COUNT(*) FROM index_prices WHERE Name='KOSPI'") == [(0,)]
    assert _query(db, "SELECT COUNT(*) FROM stock_prices") == [(9,)]  # 종목 3 × 3일
    assert _query(db, "SELECT COUNT(*) FROM stock_prices WHERE RS_Line IS NULL") == [(9,)]
    assert any("KOSPI" in r.getMessage() and r.levelno >= logging.WARNING for r in caplog.records)
    assert fake.calls.count("KOSPI") == 1 and fake.calls.count("KOSDAQ") == 1
