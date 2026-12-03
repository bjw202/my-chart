"""테마 3일 등락률 — 소속 종목 3거래일 수익률 중앙값 (t46, 카드 지시 + 리더 결정 기반).

사용자 결정(2026-12-03): 테마 3일 등락률 = 테마 소속 종목의 3거래일 수익률 중앙값.
리더 결정(2026-12-03, ask 답변): 3거래일 창은 표준 시장 거래일 달력
(market_trading_calendar, 희소 날짜 제외)의 마지막 4개(기준일 + 3거래일 전)로 잡는다.
  - 기준일(소비일)은 대표 종목(REFERENCE_STOCK)의 마지막 날짜 — meta_service와 같은 논리.
  - 거래일은 DB에 실제로 있는 날짜로 센다(달력일 아님). 종목 한두 개짜리 잔존 날짜는
    거래일에서 뺀다(주봉 잔여 행과 같은 종류의 위험).
  - 3거래일 종가가 없는 종목(거래정지·신규 상장)은 제외, 유효 0이면 결측(None) 유지.
  - 일봉 DB는 읽기 전용으로 연다.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys
import unittest.mock as mock

import pandas as pd
import pytest

for _mod in ("pykrx", "pykrx.stock"):
    if _mod not in sys.modules:
        import types
        sys.modules[_mod] = types.ModuleType(_mod)

from backend.services.naver_theme.config import MOMENTUM_WEIGHT_1D, MOMENTUM_WEIGHT_3D
from backend.services.naver_theme_v2.theme_returns import compute_theme_3d_returns


@pytest.fixture(autouse=True)
def _no_request_sleep(monkeypatch):
    """crawler의 매너 호출 sleep을 무력화한다 — 기존 서비스 시험과 동일한 방식."""
    from backend.services.naver_theme_v2 import config as _nt2_config

    monkeypatch.setattr(_nt2_config, "REQUEST_SLEEP_SECONDS", 0)
    monkeypatch.setattr(_nt2_config, "RETRY_BACKOFF_SECONDS", 0)


def _make_db(tmp_path: pathlib.Path, prices: list[tuple], meta: list[tuple] = ()) -> str:
    """최소 스키마의 임시 일봉 DB를 만든다 (stock_prices + stock_meta)."""
    db = tmp_path / "daily.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE stock_prices ("
        " Name TEXT NOT NULL, Date TEXT NOT NULL, Close REAL,"
        " PRIMARY KEY (Name, Date))"
    )
    conn.execute(
        "CREATE TABLE stock_meta (code TEXT NOT NULL, name TEXT NOT NULL, PRIMARY KEY (code))"
    )
    conn.executemany("INSERT INTO stock_prices (Name, Date, Close) VALUES (?,?,?)", prices)
    conn.executemany("INSERT INTO stock_meta (code, name) VALUES (?,?)", meta)
    conn.commit()
    conn.close()
    return str(db)


def _stocks_df(rows: list[tuple[str, str, str]]) -> pd.DataFrame:
    """(theme_id, stock_code, stock_name) 튜플 리스트 → stocks_df."""
    return pd.DataFrame(
        [
            {"theme_id": int(tid), "stock_code": code, "stock_name": name}
            for tid, code, name in rows
        ]
    )


def _returns_of(theme_id: int, medians: dict) -> float:
    return medians[int(theme_id)]


# ---------------------------------------------------------------------------
# 중앙값 — 홀수·짝수 개수
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_median_odd_count(tmp_path):
    """소속 3종목 수익률 [1, 2, 6]% → 중앙값 2.0.

    창은 표준 시장 거래일 달력의 마지막 4개: 12-02·12-01·11-30·11-27.
    """
    db = _make_db(
        tmp_path,
        prices=[
            ("甲", "2026-12-02", 1.01), ("甲", "2026-12-01", 1.0), ("甲", "2026-11-30", 1.0), ("甲", "2026-11-27", 1.0),
            ("乙", "2026-12-02", 1.02), ("乙", "2026-12-01", 1.0), ("乙", "2026-11-30", 1.0), ("乙", "2026-11-27", 1.0),
            ("丙", "2026-12-02", 1.06), ("丙", "2026-12-01", 1.0), ("丙", "2026-11-30", 1.0), ("丙", "2026-11-27", 1.0),
        ],
        meta=[("A1", "甲"), ("A2", "乙"), ("A3", "丙")],
    )
    stocks = _stocks_df([("1", "A1", "甲"), ("1", "A2", "乙"), ("1", "A3", "丙")])
    medians, base_date, stats = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert base_date == "2026-12-02"
    assert stats["themes_filled"] == 1
    assert stats["members_valid"] == 3
    assert _returns_of(1, medians) == pytest.approx(2.0)


@pytest.mark.unit
def test_median_even_count_differs_from_mean(tmp_path):
    """소속 4종목 수익률 [1, 2, 3, 10]% → 중앙값 2.5 (평균 4.0과 다름 — 되돌림 RED 감지점)."""
    db = _make_db(
        tmp_path,
        prices=[
            ("甲", "2026-12-02", 1.01), ("甲", "2026-12-01", 1.0), ("甲", "2026-11-30", 1.0), ("甲", "2026-11-27", 1.0),
            ("乙", "2026-12-02", 1.02), ("乙", "2026-12-01", 1.0), ("乙", "2026-11-30", 1.0), ("乙", "2026-11-27", 1.0),
            ("丙", "2026-12-02", 1.03), ("丙", "2026-12-01", 1.0), ("丙", "2026-11-30", 1.0), ("丙", "2026-11-27", 1.0),
            ("丁", "2026-12-02", 1.10), ("丁", "2026-12-01", 1.0), ("丁", "2026-11-30", 1.0), ("丁", "2026-11-27", 1.0),
        ],
        meta=[("A1", "甲"), ("A2", "乙"), ("A3", "丙"), ("A4", "丁")],
    )
    stocks = _stocks_df(
        [("1", "A1", "甲"), ("1", "A2", "乙"), ("1", "A3", "丙"), ("1", "A4", "丁")]
    )
    medians, _, _ = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert _returns_of(1, medians) == pytest.approx(2.5)
    assert _returns_of(1, medians) != pytest.approx(4.0)


# ---------------------------------------------------------------------------
# 결측 제외 — 신규 상장·거래정지 (3거래일 전 값 없음)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_excludes_members_without_3d_bar(tmp_path):
    """3거래일 전 종가가 없는 신규 상장 종목은 빼고, 남은 2종목의 중앙값을 낸다."""
    db = _make_db(
        tmp_path,
        prices=[
            ("甲", "2026-12-02", 1.01), ("甲", "2026-12-01", 1.0), ("甲", "2026-11-30", 1.0), ("甲", "2026-11-27", 1.0),
            ("乙", "2026-12-02", 1.03), ("乙", "2026-12-01", 1.0), ("乙", "2026-11-30", 1.0), ("乙", "2026-11-27", 1.0),
            # 신규 상장 '丙': 최근 2거래일만 존재
            ("丙", "2026-12-02", 9.99), ("丙", "2026-12-01", 9.0),
        ],
        meta=[("A1", "甲"), ("A2", "乙"), ("A3", "丙")],
    )
    stocks = _stocks_df([("1", "A1", "甲"), ("1", "A2", "乙"), ("1", "A3", "丙")])
    medians, _, stats = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert _returns_of(1, medians) == pytest.approx(2.0)
    assert stats["members_excluded"] == 1


@pytest.mark.unit
def test_all_missing_keeps_no_median(tmp_path):
    """유효 종목이 0개면 medians에 그 테마가 없다 — 서비스가 None을 유지한다 (REQ-TTF-001).

    이 DB는 최근 2거래일만 있어 3거래일 창 자체가 안 잡힌다 — window_too_short로 기록된다.
    """
    db = _make_db(
        tmp_path,
        prices=[
            # 모든 종목이 최근 2거래일만 있음
            ("甲", "2026-12-02", 1.01), ("甲", "2026-12-01", 1.0),
            ("乙", "2026-12-02", 1.02), ("乙", "2026-12-01", 1.0),
        ],
        meta=[("A1", "甲"), ("A2", "乙")],
    )
    stocks = _stocks_df([("1", "A1", "甲"), ("1", "A2", "乙")])
    medians, _, stats = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert medians == {}
    assert 1 not in medians
    assert stats["window_too_short"] == 1


# ---------------------------------------------------------------------------
# 거래일 창은 시장 거래일 달력으로 잡는다 — 달력일도, 희소 날짜도 아님
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_window_is_last_four_calendar_dates(tmp_path):
    """주말(11-28 토·11-29 일)이 사이에 있어도 창은 달력의 마지막 4개: 12-02·12-01·11-30·11-27.

    3거래일 전은 11-27 — 수익률 (5.0/2.0 − 1) × 100 = 150%. 달력일 3일(11-29)로 계산하면
    11-29 봉이 없어 결측이 되고, 두 거래일 전(11-30)을 세 번째로 잘못 세면 66.67%가 나온다 —
    둘 다 이 시험은 실패한다. 운영 DB의 실제 구성(12-02·12-01·11-30·11-27)과 같은 모양이다.
    """
    db = _make_db(
        tmp_path,
        prices=[
            ("甲", "2026-12-02", 5.0),
            ("甲", "2026-12-01", 4.0),
            ("甲", "2026-11-30", 3.0),
            ("甲", "2026-11-27", 2.0),
        ],
        meta=[("A1", "甲")],
    )
    stocks = _stocks_df([("1", "A1", "甲")])
    medians, base_date, _ = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert base_date == "2026-12-02"
    assert _returns_of(1, medians) == pytest.approx((5.0 / 2.0 - 1) * 100)


@pytest.mark.unit
def test_sparse_dates_excluded_from_window(tmp_path):
    """종목 1개짜리 희소 날짜(잔존 행 하나)는 거래일로 세지 않는다 (리더 결정 2026-12-03).

    11-29에 丁 한 종목의 행만 있다. 희소 날짜를 거래일로 세면 창의 3거래일 전이 11-29가
    되고 甲은 그 날짜 봉이 없어 결측이 된다 — 표준 달력을 쓰면 11-27이 3거래일 전이라
    甲 수익률은 (2.0/1.0 − 1) × 100 = 100%.
    되돌림 RED: 달력 대신 DISTINCT 날짜 조회로 되돌리면 이 시험은 실패한다.
    """
    db = _make_db(
        tmp_path,
        prices=[
            ("甲", "2026-12-02", 2.0), ("甲", "2026-12-01", 1.5), ("甲", "2026-11-30", 1.2), ("甲", "2026-11-27", 1.0),
            ("乙", "2026-12-02", 1.1), ("乙", "2026-12-01", 1.0), ("乙", "2026-11-30", 1.0), ("乙", "2026-11-27", 1.0),
            ("丙", "2026-12-02", 1.1), ("丙", "2026-12-01", 1.0), ("丙", "2026-11-30", 1.0), ("丙", "2026-11-27", 1.0),
            # 희소 날짜: 11-29(일요일)에 잔존 행 하나뿐인 날
            ("丁", "2026-11-29", 9.99),
        ],
        meta=[("A1", "甲"), ("A2", "乙"), ("A3", "丙"), ("A4", "丁")],
    )
    stocks = _stocks_df([("1", "A1", "甲"), ("1", "A4", "丁")])
    medians, base_date, stats = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert base_date == "2026-12-02"
    assert _returns_of(1, medians) == pytest.approx(100.0)
    # 丁(희소 날짜에만 존재)은 3거래일 종가가 없어 제외된다
    assert stats["members_excluded"] == 1
    assert stats["members_valid"] == 1


# ---------------------------------------------------------------------------
# 종목 식별 — stock_meta code→name 매칭, 실패 시 stock_name 폴백
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_name_fallback_when_code_missing_in_meta(tmp_path):
    """stock_meta에 없는 코드는 stock_name으로 일봉 DB를 찾는다."""
    db = _make_db(
        tmp_path,
        prices=[
            ("네이버이름", "2026-12-02", 1.04), ("네이버이름", "2026-12-01", 1.0), ("네이버이름", "2026-11-30", 1.0), ("네이버이름", "2026-11-27", 1.0),
            ("다른종목", "2026-12-02", 1.04), ("다른종목", "2026-12-01", 1.0), ("다른종목", "2026-11-30", 1.0), ("다른종목", "2026-11-27", 1.0),
        ],
        meta=[("A2", "다른종목")],  # A1은 meta에 없음 — stock_name 폴백
    )
    stocks = _stocks_df([("1", "A1", "네이버이름"), ("1", "A2", "다른종목")])
    medians, _, stats = compute_theme_3d_returns(stocks, db, reference_stock="네이버이름")
    assert _returns_of(1, medians) == pytest.approx(4.0)
    assert stats["codes_missing_meta"] == 1


# ---------------------------------------------------------------------------
# 읽기 전용 보장
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_db_file_untouched(tmp_path):
    """계산 후 일봉 DB mtime 불변 — 읽기 전용으로 열었음을 관측한다."""
    db = _make_db(
        tmp_path,
        prices=[
            ("甲", "2026-12-02", 1.01), ("甲", "2026-12-01", 1.0), ("甲", "2026-11-30", 1.0), ("甲", "2026-11-27", 1.0),
        ],
        meta=[("A1", "甲")],
    )
    stocks = _stocks_df([("1", "A1", "甲")])
    db_file = pathlib.Path(db)
    mtime_before = db_file.stat().st_mtime
    compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert db_file.stat().st_mtime == mtime_before


# ---------------------------------------------------------------------------
# 빈 DB·빈 입력
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_empty_db_returns_none_base_date(tmp_path):
    """빈 일봉 DB면 base_date None, medians 빈 — 서비스는 None을 유지한다."""
    db = _make_db(tmp_path, prices=[])
    stocks = _stocks_df([("1", "A1", "甲")])
    medians, base_date, _ = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert base_date is None
    assert medians == {}


@pytest.mark.unit
def test_empty_stocks_df_is_noop(tmp_path):
    """빈 stocks_df면 DB를 열지 않고 빈 결과를 돌려준다."""
    db = _make_db(tmp_path, prices=[("甲", "2026-12-02", 1.0)])
    medians, base_date, stats = compute_theme_3d_returns(pd.DataFrame(), db)
    assert medians == {}
    assert base_date is None
    assert stats == {
        "themes_filled": 0,
        "codes_missing_meta": 0,
        "members_excluded": 0,
        "members_valid": 0,
        "base_date_not_in_calendar": 0,
        "window_too_short": 0,
    }


@pytest.mark.unit
def test_base_date_not_in_calendar_is_missing(tmp_path):
    """대표 종목의 마지막 날짜가 시장 거래일 달력에 없으면 결측 + 이유를 기록한다."""
    db = _make_db(
        tmp_path,
        prices=[
            # 대표 종목 甲의 마지막 날짜 12-03은 희소 날짜(정상 날짜들보다 행 수가 한참 적다)
            ("甲", "2026-12-03", 9.99),
            ("乙", "2026-12-02", 1.1), ("乙", "2026-12-01", 1.0), ("乙", "2026-11-30", 1.0), ("乙", "2026-11-27", 1.0),
            ("丙", "2026-12-02", 1.1), ("丙", "2026-12-01", 1.0), ("丙", "2026-11-30", 1.0), ("丙", "2026-11-27", 1.0),
            ("丁", "2026-12-02", 1.1), ("丁", "2026-12-01", 1.0), ("丁", "2026-11-30", 1.0), ("丁", "2026-11-27", 1.0),
        ],
        meta=[("A1", "甲"), ("A2", "乙")],
    )
    stocks = _stocks_df([("1", "A1", "甲"), ("1", "A2", "乙")])
    medians, base_date, stats = compute_theme_3d_returns(stocks, db, reference_stock="甲")
    assert base_date == "2026-12-03"
    assert medians == {}
    assert stats["base_date_not_in_calendar"] == 1


# ---------------------------------------------------------------------------
# 서비스 수준 — 파서 결과 + 픽스처 DB → themes·strong에 3일 값·모멘텀 점수 채움
# 네이버 네트워크는 부르지 않는다(기존 서비스 시험의 응답 목킹 방식).
# ---------------------------------------------------------------------------


def _mock_crawler_with_fixtures():
    fixtures = pathlib.Path(__file__).parent / "fixtures" / "naver_theme_v2"
    list_payload = json.loads((fixtures / "list_synthetic.json").read_text(encoding="utf-8"))
    detail_payload = json.loads((fixtures / "detail_synthetic.json").read_text(encoding="utf-8"))

    def side_effect_get(url, params=None, headers=None, timeout=None):
        resp = mock.MagicMock()
        resp.status_code = 200
        resp.headers = {"Content-Type": "application/json; charset=utf-8"}
        if "sectors/all" in url:
            resp.json.return_value = list_payload
        elif "sector/item/list" in url:
            resp.json.return_value = detail_payload
        else:
            resp.json.return_value = {"isSuccess": False, "result": None}
        return resp

    return mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=side_effect_get,
    )


@pytest.mark.unit
def test_service_snapshot_fills_3d_and_momentum(tmp_path, monkeypatch):
    """스냅샷 모드: 파서 결과 + 픽스처 일봉 DB → themes·strong_themes의 change_pct_3d와 momentum_score가 채워진다.

    detail 픽스처의 소속 3종목 중 '테스트종목B'(999999)는 3거래일 봉이 부족해 제외되고,
    KBI메탈(024840) 10%·전선종목C(111111) -5%의 중앙값 2.5%가 채워진다.
    서비스는 기본 REFERENCE_STOCK(삼성전자)으로 소비일을 잡는다 — fixture DB에 넣어 둔다.
    """
    db = _make_db(
        tmp_path,
        prices=[
            # 시장 거래일 달력(4거래일): 12-02, 12-01, 11-30, 11-27 (주말이 끊긴 실제 구성)
            ("삼성전자", "2026-12-02", 70000.0), ("삼성전자", "2026-12-01", 70000.0), ("삼성전자", "2026-11-30", 70000.0), ("삼성전자", "2026-11-27", 70000.0),
            ("KBI메탈", "2026-12-02", 110.0), ("KBI메탈", "2026-12-01", 100.0), ("KBI메탈", "2026-11-30", 100.0), ("KBI메탈", "2026-11-27", 100.0),
            ("전선종목C", "2026-12-02", 95.0), ("전선종목C", "2026-12-01", 90.0), ("전선종목C", "2026-11-30", 100.0), ("전선종목C", "2026-11-27", 100.0),
            # 테스트종목B: 최근 2거래일만 — 제외 대상
            ("테스트종목B", "2026-12-02", 102.0), ("테스트종목B", "2026-12-01", 100.0),
        ],
        meta=[("024840", "KBI메탈"), ("111111", "전선종목C")],
    )
    monkeypatch.setattr(
        "backend.services.naver_theme_v2.service.DAILY_DB_PATH", db
    )

    from backend.services.naver_theme_v2 import collect_and_analyze_v2

    with _mock_crawler_with_fixtures():
        result = collect_and_analyze_v2(
            top_n_themes=5, leaders_per_theme=3, skip_details=False
        )

    # (1) themes_df의 5테마 전부 중앙값 2.5로 채워진다
    themes = result.themes_df
    assert len(themes) == 5
    for _, row in themes.iterrows():
        assert row["change_pct_3d"] == pytest.approx(2.5), (
            f"테마 {row['theme_name']}: change_pct_3d={row['change_pct_3d']!r}"
        )

    # (2) strong_themes의 momentum_score가 수식대로 계산된다
    st = result.strong_themes_df
    assert st["theme_name"].tolist() == ["전선", "AI 로봇", "2차전지", "보합테마", "하락테마"], (
        f"상위 N 순서가 바뀌었다: {st['theme_name'].tolist()}"
    )
    for _, row in st.iterrows():
        expected = row["change_pct"] * MOMENTUM_WEIGHT_1D + 2.5 * MOMENTUM_WEIGHT_3D
        assert row["momentum_score"] == pytest.approx(expected), (
            f"테마 {row['theme_name']}: momentum_score={row['momentum_score']!r}"
        )

    # (3) metadata에 계산 기준일이 남는다
    assert result.metadata["change_pct_3d_base_date"] == "2026-12-02"

    # (4) 통계에 제외 건수가 남는다
    assert result.metadata["change_pct_3d_match"]["members_excluded"] == 1


@pytest.mark.unit
def test_service_quick_mode_keeps_3d_missing(tmp_path, monkeypatch):
    """quick 모드(소속 종목 없음)는 결측을 유지한다 — 가짜 값 없음 (REQ-TTF-001)."""
    db = _make_db(
        tmp_path,
        prices=[("삼성전자", "2026-12-02", 70000.0), ("삼성전자", "2026-12-01", 70000.0), ("삼성전자", "2026-11-30", 70000.0), ("삼성전자", "2026-11-27", 70000.0)],
        meta=[],
    )
    monkeypatch.setattr(
        "backend.services.naver_theme_v2.service.DAILY_DB_PATH", db
    )

    from backend.services.naver_theme_v2 import collect_and_analyze_v2

    with _mock_crawler_with_fixtures():
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=True)

    assert result.themes_df["change_pct_3d"].isna().all()
    assert result.metadata["change_pct_3d_base_date"] is None
