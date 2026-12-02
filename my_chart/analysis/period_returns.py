# coding: utf-8
"""종목 단위 1W(``trading_days_5``)의 단일 계산 모듈 — SPEC-DATA-FRESHNESS-001 (D1=A).

정의(REQ-DFR-010/011, spec.md §1.4): 일봉 종가(t) / 일봉 종가(t−5 세션) − 1.
수익 구간은 5개다. 기준일은 일봉 DB **시장 거래일 달력**의 마지막 날짜고, t−5 세션은
그 달력에서 기준일보다 5세션 앞선 날이다. 달력은 일봉 DB 날짜 중 행 수가 최근 120개
날짜 행 수 중앙값의 50% 이상인 날짜로 만들고, 종목 자신의 행으로 세지 않는다.

종목에 t−5 세션 행이 없으면 1W는 **결측**이고 자기 이전 행으로 대신 계산하지 않는다.
부분 주(월요일)에도 창 길이가 항상 5세션이므로 1W가 1D로 수렴하는 일은 정의상 없다.

화면 응답의 1W 필드는 이름을 유지한 채 이 정의의 값을 싣는다(REQ-DFR-010). 지수 1W는
같은 창을 일봉 ``index_prices`` 행에 적용하며, 그 지수의 일봉 행이 없으면 결측이다.
주봉 DB(``my_chart/db/weekly.py``, 저장 ``CHG_1W``)는 이 SPEC에서 바꾸지 않는다.
"""
from __future__ import annotations

import logging
import sqlite3
import statistics
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# REQ-DFR-009 — 화면에 보이는 정의 식별자와 라벨. 종목 단위 표면(종목 표·트리맵·
# 종목 버블·지수 카드·스크린 필터)이 이 값을 쓴다. 섹터 단위는 anchor_7d로 다르다(D2).
DEFINITION_ID = "trading_days_5"
LABEL = "종목 1W(일봉 t−5 세션)"
SESSIONS_BACK = 5
# 시장 거래일 달력의 희소 날짜 임계 — 최근 N개 날짜 행 수 중앙값의 50%(spec.md §1.4).
CALENDAR_LOOKBACK = 120
CALENDAR_MEDIAN_RATIO = 0.5


@dataclass(frozen=True)
class TradingDays5Result:
    """계산 결과 — 1W 구간과 종목별 1W(일봉 ``stock_prices.Name`` 키).

    ``returns`` 는 소수(0.10 = 10%)다. t−5 세션 행이 없는 종목은 키 자체가 없다
    (0이 아니라 결측 — REQ-DFR-011).
    """

    window_start: str | None = None
    window_end: str | None = None
    returns: dict[str, float] = field(default_factory=dict)


def market_trading_calendar(conn: sqlite3.Connection) -> list[str]:
    """시장 거래일 달력(오름차순).

    최근 ``CALENDAR_LOOKBACK``개 날짜의 행 수 중앙값을 임계로 삼고, 전 날짜 중
    행 수가 임계(중앙값 × ``CALENDAR_MEDIAN_RATIO``) 이상인 날짜만 남긴다.
    희소 날짜(잔존 행 하나뿐인 날 등)는 세션으로 세지 않는다.
    """
    rows = conn.execute(
        "SELECT Date, COUNT(*) AS n FROM stock_prices "
        "GROUP BY Date ORDER BY Date DESC LIMIT ?",
        (CALENDAR_LOOKBACK,),
    ).fetchall()
    if not rows:
        return []
    median_count = statistics.median(n for _d, n in rows)
    threshold = median_count * CALENDAR_MEDIAN_RATIO
    return [str(d) for d, n in reversed(rows) if n >= threshold]


def compute_trading_days_5(daily_db_path: str) -> TradingDays5Result:
    """종목별 1W(t−5 세션)를 계산한다.

    일봉 DB가 없거나 ``stock_prices`` 테이블이 없거나 날짜가 6개 미만이면
    구간·값 모두 결측이다. 값 키는 ``stock_prices.Name`` 이다(주봉 소비자와 같은 키).
    """
    try:
        # mode=ro — 없는 파일을 새로 만들지 않는다(일봉 DB 부재 = 전 종목 결측).
        conn = sqlite3.connect(f"file:{daily_db_path}?mode=ro", uri=True, check_same_thread=False)
    except sqlite3.Error:
        return TradingDays5Result()
    try:
        calendar = market_trading_calendar(conn)
        if len(calendar) <= SESSIONS_BACK:
            return TradingDays5Result()
        end_date = calendar[-1]
        start_date = calendar[-1 - SESSIONS_BACK]
        latest = dict(conn.execute(
            "SELECT Name, Close FROM stock_prices WHERE Date = ?", (end_date,)).fetchall())
        base = dict(conn.execute(
            "SELECT Name, Close FROM stock_prices WHERE Date = ?", (start_date,)).fetchall())
    except sqlite3.Error:
        return TradingDays5Result()
    finally:
        conn.close()

    returns: dict[str, float] = {}
    for name, close in latest.items():
        base_close = base.get(name)
        if close is None or base_close is None:
            continue  # 결측 — 자기 이전 행으로 대신 계산하지 않는다(REQ-DFR-011)
        try:
            b = float(base_close)
            c = float(close)
        except (TypeError, ValueError):
            continue
        if b == 0:
            continue
        returns[str(name)] = c / b - 1
    return TradingDays5Result(window_start=start_date, window_end=end_date, returns=returns)


def compute_index_1w_t5(daily_db_path: str, index_name: str) -> float | None:
    """지수 1W — 같은 창을 일봉 ``index_prices`` 행에 적용한다(REQ-DFR-011).

    ``index_prices`` 테이블(SPEC-DAILY-INDEX-001, 운영 DB에는 아직 없음)이 없거나
    그 지수의 창 양끝 행이 없으면 결측(``None``)이다. 0으로 채우지 않는다.
    표 형태: ``index_prices(Date TEXT, Name TEXT, Close REAL)``.
    """
    try:
        conn = sqlite3.connect(f"file:{daily_db_path}?mode=ro", uri=True, check_same_thread=False)
    except sqlite3.Error:
        return None
    try:
        try:
            end_row = conn.execute(
                "SELECT Close FROM index_prices WHERE Name = ? "
                "AND Date = (SELECT MAX(Date) FROM index_prices WHERE Name = ?)",
                (index_name, index_name),
            ).fetchone()
            if end_row is None or end_row[0] is None:
                return None
            end_date = conn.execute(
                "SELECT MAX(Date) FROM index_prices WHERE Name = ?", (index_name,)).fetchone()
            if end_date is None or end_date[0] is None:
                return None
        except sqlite3.Error:
            return None  # 테이블 부재 — 결측(B5)
        # 창 시작일은 종목과 같은 시장 거래일 달력에서 센다.
        calendar = market_trading_calendar(conn)
        if len(calendar) <= SESSIONS_BACK:
            return None
        if end_date[0] != calendar[-1]:
            # 지수의 최신 행이 달력의 마지막 세션이 아니면 창 정의가 어긋난다 — 결측.
            return None
        start_date = calendar[-1 - SESSIONS_BACK]
        start_row = conn.execute(
            "SELECT Close FROM index_prices WHERE Name = ? AND Date = ?",
            (index_name, start_date),
        ).fetchone()
        if start_row is None or start_row[0] is None:
            return None
        base = float(start_row[0])
        if base == 0:
            return None
        return float(end_row[0]) / base - 1
    finally:
        conn.close()
