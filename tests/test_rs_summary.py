"""SPEC-RS-READABILITY-001: /api/chart 응답의 rs_summary 필드 시험 (AC-RSRD-001~007).

RS 숫자는 rs_line 점(null 행 제외) 단위, 52주 고점은 봉 단위로 센다(acceptance §A.2).
기대값은 손계산 리터럴이다(교훈 #9 — 시험 안에서 구현과 같은 식으로 기대값을 만들지 않는다).
임시 인메모리 DB만 쓴다(운영 DB 접촉 없음).
"""

from __future__ import annotations

import datetime as _dt
import sqlite3
from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.services.chart_service import get_chart_data, get_weekly_chart_data

CODE = "005930"
NAME = "삼성전자"


# ---------------------------------------------------------------------------
# DB 빌더
# ---------------------------------------------------------------------------


def _daily_conn(rows: list[tuple[float, float | None]], *, include_rs_line: bool = True,
                path: str = ":memory:") -> sqlite3.Connection:
    """일봉 DB. rows는 (High, RS_Line) 순서쌍이다. include_rs_line=False면 RS 열이 없는
    구버전 스키마(세 번째 폴백 경로)다."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("CREATE TABLE stock_meta (code TEXT PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO stock_meta (code, name) VALUES (?, ?)", (CODE, NAME))
    rs_col = ", RS_Line REAL" if include_rs_line else ""
    conn.execute(
        f"""CREATE TABLE stock_prices (
            Name TEXT NOT NULL, Date TEXT NOT NULL,
            Open REAL, High REAL, Low REAL, Close REAL,
            Volume REAL, VolumeWon REAL,
            EMA10 REAL, EMA20 REAL, SMA50 REAL, SMA100 REAL, SMA150 REAL, SMA200 REAL{rs_col},
            PRIMARY KEY (Name, Date))"""
    )
    for i, (high, rs) in enumerate(rows):
        date = (_dt.date(2024, 1, 1) + _dt.timedelta(days=i)).isoformat()
        values: list = [NAME, date, 1000.0, high, 990.0, 1000.0, 1000.0, 1000.0,
                        None, None, None, None, None, None]
        if include_rs_line:
            values.append(rs)
            conn.execute(
                """INSERT INTO stock_prices
                   (Name, Date, Open, High, Low, Close, Volume, VolumeWon,
                    EMA10, EMA20, SMA50, SMA100, SMA150, SMA200, RS_Line)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )
        else:
            conn.execute(
                """INSERT INTO stock_prices
                   (Name, Date, Open, High, Low, Close, Volume, VolumeWon,
                    EMA10, EMA20, SMA50, SMA100, SMA150, SMA200)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )
    conn.commit()
    return conn


def _weekly_conn(rows: list[tuple[float, float | None]], *, include_rs_line: bool = True,
                 path: str = ":memory:") -> sqlite3.Connection:
    """주봉 DB. rows는 (High, RS_Line) 순서쌍이다."""
    conn = sqlite3.connect(path, check_same_thread=False)
    rs_col = ", RS_Line REAL" if include_rs_line else ""
    conn.execute(
        f"""CREATE TABLE stock_prices (
            Name TEXT NOT NULL, Date TEXT NOT NULL,
            Open REAL, High REAL, Low REAL, Close REAL,
            Volume REAL, VolumeSMA10 REAL,
            SMA10 REAL, SMA20 REAL, SMA30 REAL, SMA40 REAL{rs_col},
            PRIMARY KEY (Name, Date))"""
    )
    for i, (high, rs) in enumerate(rows):
        date = (_dt.date(2024, 1, 1) + _dt.timedelta(weeks=i)).isoformat()
        values: list = [NAME, date, 1000.0, high, 990.0, 1000.0, 1000.0, 100.0,
                        None, None, None, None]
        if include_rs_line:
            values.append(rs)
            conn.execute(
                """INSERT INTO stock_prices
                   (Name, Date, Open, High, Low, Close, Volume, VolumeSMA10,
                    SMA10, SMA20, SMA30, SMA40, RS_Line)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )
        else:
            conn.execute(
                """INSERT INTO stock_prices
                   (Name, Date, Open, High, Low, Close, Volume, VolumeSMA10,
                    SMA10, SMA20, SMA30, SMA40)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )
    conn.commit()
    return conn


def _rs_seq(n: int, start: float = 100.0, step: float = 1.0,
            null_rows: set[int] | None = None) -> list[tuple[float, float | None]]:
    """(High=100.0, RS=start+step*i) 나열. null_rows의 행은 RS가 None이다."""
    nulls = null_rows or set()
    return [(100.0, None if i in nulls else start + step * i) for i in range(n)]


def _patch_daily(monkeypatch: pytest.MonkeyPatch, conn: sqlite3.Connection) -> None:
    import backend.services.chart_service as svc

    monkeypatch.setattr(svc, "get_db_conn", lambda _path: conn)


def _patch_weekly(monkeypatch: pytest.MonkeyPatch, daily: sqlite3.Connection,
                  weekly: sqlite3.Connection) -> None:
    import backend.services.chart_service as svc

    monkeypatch.setattr(svc, "get_db_conn", lambda path: daily if path == "daily" else weekly)


def _daily_summary(rows, monkeypatch, **kw):
    conn = _daily_conn(rows, **kw)
    _patch_daily(monkeypatch, conn)
    try:
        return get_chart_data(CODE, ":memory:").rs_summary
    finally:
        conn.close()


def _weekly_summary(rows, monkeypatch, **kw):
    daily = _daily_conn(_rs_seq(5))
    weekly = _weekly_conn(rows, **kw)
    _patch_weekly(monkeypatch, daily, weekly)
    try:
        return get_weekly_chart_data(CODE, "daily", "weekly").rs_summary
    finally:
        daily.close()
        weekly.close()


# ---------------------------------------------------------------------------
# AC-RSRD-001 — rs_line_change_1m_pct (일봉 21점 앞, 점 단위)
# ---------------------------------------------------------------------------


def test_change_1m_daily(monkeypatch):
    """(a) 300행 RS=100+i → 마지막 399, 21점 앞 378: 399÷378−1 = 5.555…% → 5.6."""
    summary = _daily_summary(_rs_seq(300), monkeypatch)
    assert summary is not None
    assert summary.rs_line_change_1m_pct == 5.6


def test_change_1m_counts_points_not_bars(monkeypatch):
    """(b) 290~295행 NULL(RS 점 294개) → 점 기준 21점 앞은 272행의 372:
    399÷372−1 = 7.258…% → 7.3. 봉 21개 앞(278행, 378)으로 세면 5.6이 나오므로 구분된다."""
    summary = _daily_summary(_rs_seq(300, null_rows=set(range(290, 296))), monkeypatch)
    assert summary is not None
    assert summary.rs_line_change_1m_pct == 7.3


def test_change_1m_null_boundaries(monkeypatch):
    """(c) 점 21개면 None, 22개면 21.0(121÷100−1). (d) 기준점 값 0.0이면 None(0 나눗셈 없음)."""
    summary21 = _daily_summary(_rs_seq(21), monkeypatch)
    assert summary21 is not None
    assert summary21.rs_line_change_1m_pct is None

    summary22 = _daily_summary(_rs_seq(22), monkeypatch)
    assert summary22 is not None
    assert summary22.rs_line_change_1m_pct == 21.0

    rows = _rs_seq(22)
    rows[0] = (100.0, 0.0)  # 0.0도 점이다 — 기준점이 0.0이 되어 None이어야 한다
    summary0 = _daily_summary(rows, monkeypatch)
    assert summary0 is not None
    assert summary0.rs_line_change_1m_pct is None


# ---------------------------------------------------------------------------
# AC-RSRD-002 — rs_new_high_52w 동률은 true
# ---------------------------------------------------------------------------


def test_new_high_tie_counts(monkeypatch):
    """300행: 100번 행과 마지막 행이 같은 최댓값 80.0 → 같은 값 포함이므로 true."""
    rows = [(100.0, 80.0 if i in (100, 299) else 50.0) for i in range(300)]
    summary = _daily_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.rs_new_high_52w is True


# ---------------------------------------------------------------------------
# AC-RSRD-003 — rs_new_high_52w·rs_vs_52w_max 경계
# ---------------------------------------------------------------------------


def test_new_high_false_and_null_when_short(monkeypatch):
    """(a) 마지막 90.0, 창 안 최댓값 100.0(50번 행) → False·0.9. (b) 점 249개면 둘 다 None."""
    rows = [(100.0, 100.0 if i == 50 else (90.0 if i == 299 else 60.0)) for i in range(300)]
    summary = _daily_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.rs_new_high_52w is False
    assert summary.rs_vs_52w_max == 0.9

    short = _daily_summary(_rs_seq(249), monkeypatch)
    assert short is not None
    assert short.rs_new_high_52w is None
    assert short.rs_vs_52w_max is None


def test_vs_max_ratio(monkeypatch):
    """(a)의 비율만 따로 고정: 90.0÷100.0 = 0.9(뒤집으면 1.111이 되어야 RED)."""
    rows = [(100.0, 100.0 if i == 50 else (90.0 if i == 299 else 60.0)) for i in range(300)]
    summary = _daily_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.rs_vs_52w_max == 0.9


def test_vs_max_window_edge_250(monkeypatch):
    """(c) 점 250개: 0번 행 400.0, 1~248번 100+i(348.0), 249번 300.0.
    점 250개 전부가 창 안 → 최댓값 0번 행의 400.0, 300.0÷400.0 = 0.75.
    0번 행이 창 안 첫 칸이라는 경계를 이 값이 고정한다."""
    rows = [(100.0, 400.0)]
    rows += [(100.0, 100.0 + i) for i in range(1, 249)]
    rows.append((100.0, 300.0))
    assert len(rows) == 250
    summary = _daily_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.rs_new_high_52w is False
    assert summary.rs_vs_52w_max == 0.75


def test_vs_max_null_when_max_not_positive(monkeypatch):
    """(d) 점 250개가 모두 0.0 → 창 최댓값 0.0이라 비율은 None(0 나눗셈 없음)."""
    rows = [(100.0, 0.0) for _ in range(250)]
    summary = _daily_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.rs_vs_52w_max is None


# ---------------------------------------------------------------------------
# AC-RSRD-004 — high_52w_price (봉 단위, 창 밖 제외)
# ---------------------------------------------------------------------------


def test_high_52w_excludes_outside_window(monkeypatch):
    """(a) 300행: 49번 High=999.0(창 밖), 50번 High=500.0(창 안 첫 행), 나머지 100.0 → 500.0."""
    rows = [(999.0 if i == 49 else (500.0 if i == 50 else 100.0), 100.0 + i) for i in range(300)]
    summary = _daily_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.high_52w_price == 500.0


def test_high_52w_null_below_250_bars(monkeypatch):
    """(b) 봉 249개면 None, 250개면(0번 High=500.0, 나머지 100.0) 500.0."""
    summary249 = _daily_summary([(100.0, 100.0 + i) for i in range(249)], monkeypatch)
    assert summary249 is not None
    assert summary249.high_52w_price is None

    rows250 = [(500.0 if i == 0 else 100.0, 100.0 + i) for i in range(250)]
    summary250 = _daily_summary(rows250, monkeypatch)
    assert summary250 is not None
    assert summary250.high_52w_price == 500.0


# ---------------------------------------------------------------------------
# AC-RSRD-005 — 주봉 창(4점·52점·52봉)
# ---------------------------------------------------------------------------


def test_weekly_windows(monkeypatch):
    """(a) 60행 RS=1.00+0.01i: 1.59÷1.55−1 = 2.58…% → 2.6. 7번 High=9999.0은 52봉 창 밖이라
    high_52w_price는 8번 행의 160.0. 창 안 최댓값 RS=1.59(마지막)라 new_high는 true."""
    rows = [(9999.0 if i == 7 else (160.0 if i == 8 else 100.0), 1.00 + 0.01 * i)
            for i in range(60)]
    summary = _weekly_summary(rows, monkeypatch)
    assert summary is not None
    assert summary.rs_line_change_1m_pct == 2.6
    assert summary.rs_new_high_52w is True
    assert summary.high_52w_price == 160.0


def test_weekly_boundaries(monkeypatch):
    """(b) 점 4개면 None, 5개면 4.0(1.04÷1.00−1). 51행은 셋 다 None.
    52행(0번 RS=2.00, High=100+i)은 False·0.755·151.0 — 손계산: 마지막 RS 1.51,
    창 안 최대 RS 0번 행 2.00, 1.51÷2.00 = 0.755, 창 안 최대 High 51번 행 151.0."""
    summary4 = _weekly_summary([(100.0, 1.00 + 0.01 * i) for i in range(4)], monkeypatch)
    assert summary4 is not None
    assert summary4.rs_line_change_1m_pct is None

    summary5 = _weekly_summary([(100.0, 1.00 + 0.01 * i) for i in range(5)], monkeypatch)
    assert summary5 is not None
    assert summary5.rs_line_change_1m_pct == 4.0

    shape = [(100.0 + i, 2.0 if i == 0 else 1.00 + 0.01 * i) for i in range(51)]
    summary51 = _weekly_summary(shape, monkeypatch)
    assert summary51 is not None
    assert summary51.rs_new_high_52w is None
    assert summary51.rs_vs_52w_max is None
    assert summary51.high_52w_price is None

    shape52 = [(100.0 + i, 2.0 if i == 0 else 1.00 + 0.01 * i) for i in range(52)]
    summary52 = _weekly_summary(shape52, monkeypatch)
    assert summary52 is not None
    assert summary52.rs_new_high_52w is False
    assert summary52.rs_vs_52w_max == 0.755
    assert summary52.high_52w_price == 151.0


# ---------------------------------------------------------------------------
# AC-RSRD-006 — 구버전 DB(RS 열 없음): 객체는 있고 RS 세 필드는 null
# ---------------------------------------------------------------------------


def test_legacy_db_rs_summary_null(monkeypatch):
    """RS_Line 열이 없는 일봉·주봉 DB. rs_line == [] 유지, rs_summary는 객체이며
    RS 세 필드는 None. high_52w_price는 봉 수만으로 정해진다."""
    # (a) 짧은 DB — 일봉 30행, 주봉 10행
    daily_conn = _daily_conn([(100.0, None)] * 30, include_rs_line=False)
    _patch_daily(monkeypatch, daily_conn)
    try:
        resp = get_chart_data(CODE, ":memory:")
    finally:
        daily_conn.close()
    assert resp.rs_line == []
    assert resp.rs_summary is not None
    assert resp.rs_summary.rs_line_change_1m_pct is None
    assert resp.rs_summary.rs_new_high_52w is None
    assert resp.rs_summary.rs_vs_52w_max is None
    assert resp.rs_summary.high_52w_price is None
    assert len(resp.candles) == 30

    # (b) 충분한 DB — 일봉 300행(최대 High 700.0 — 마지막 250봉 창 안), 주봉 60행(창 안 최대 High 160.0)
    rows = [(700.0 if i == 100 else 100.0, None) for i in range(300)]
    summary = _daily_summary(rows, monkeypatch, include_rs_line=False)
    assert summary is not None
    assert summary.high_52w_price == 700.0
    assert summary.rs_line_change_1m_pct is None
    assert summary.rs_new_high_52w is None
    assert summary.rs_vs_52w_max is None

    weekly_rows = [(9999.0 if i == 7 else (160.0 if i == 8 else 100.0), None)
                   for i in range(60)]
    summary_w = _weekly_summary(weekly_rows, monkeypatch, include_rs_line=False)
    assert summary_w is not None
    assert summary_w.high_52w_price == 160.0
    assert summary_w.rs_line_change_1m_pct is None
    assert summary_w.rs_new_high_52w is None
    assert summary_w.rs_vs_52w_max is None


# ---------------------------------------------------------------------------
# AC-RSRD-007 — 라우터 JSON 키 집합 (test_api.py의 client 픽스처 모양 복제)
# ---------------------------------------------------------------------------


def _make_test_app() -> FastAPI:
    @asynccontextmanager
    async def _noop_lifespan(app: FastAPI):
        yield

    test_app = FastAPI(lifespan=_noop_lifespan)
    from backend.routers.chart import router as chart_router

    test_app.include_router(chart_router, prefix="/api")
    return test_app


@pytest.fixture(scope="module")
def client():
    app = _make_test_app()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def route_dbs(tmp_path, monkeypatch):
    daily_path = str(tmp_path / "daily.db")
    weekly_path = str(tmp_path / "weekly.db")
    daily = _daily_conn(_rs_seq(300), path=daily_path)
    weekly = _weekly_conn([(100.0 + i, 1.00 + 0.01 * i) for i in range(60)], path=weekly_path)
    daily.close()
    weekly.close()
    monkeypatch.setattr("backend.routers.chart.DAILY_DB_PATH", daily_path)
    monkeypatch.setattr("backend.routers.chart.WEEKLY_DB_PATH", weekly_path)
    return daily_path, weekly_path


RS_SUMMARY_KEYS = {"rs_line_change_1m_pct", "rs_new_high_52w", "rs_vs_52w_max", "high_52w_price"}


def test_route_includes_rs_summary_keys(client, route_dbs):
    """일봉·주봉 모두 rs_summary 키 집합이 정확히 네 필드이고(rs_1m·rs_12m 없음),
    기존 키 timeframe·candles·volume·ma·rs_line이 그대로 있다."""
    resp = client.get(f"/api/chart/{CODE}?timeframe=daily")
    assert resp.status_code == 200
    data = resp.json()
    assert set(data["rs_summary"].keys()) == RS_SUMMARY_KEYS
    assert "rs_1m" not in data["rs_summary"]
    assert "rs_12m" not in data["rs_summary"]
    for key in ("timeframe", "candles", "volume", "ma", "rs_line"):
        assert key in data

    resp_w = client.get(f"/api/chart/{CODE}?timeframe=weekly")
    assert resp_w.status_code == 200
    assert set(resp_w.json()["rs_summary"].keys()) == RS_SUMMARY_KEYS
