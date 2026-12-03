"""테마 3일 등락률 — 소속 종목 3거래일 수익률 중앙값 (t46, 사용자 결정 2026-12-03).

네이버 모바일 API는 테마 3일 등락률을 주지 않아 파서가 None으로 둔다(REQ-TTF-001).
이 모듈은 스냅샷 생성 시점(서비스 단계)에 소속 종목의 3거래일 수익률을 일봉 DB에서
계산해 그 중앙값을 돌려준다.

규칙:
- 기준일(소비일)은 대표 종목(REFERENCE_STOCK)의 마지막 날짜다 — meta_service와 같은 표준 논리.
  3거래일 창(기준일 + 3거래일 전)은 표준 시장 거래일 달력(market_trading_calendar, 희소 날짜 제외)의
  마지막 4개로 잡는다 — 종목 한두 개짜리 잔존 날짜를 거래일로 세지 않는다.
- 소속 종목은 stock_code로 stock_meta의 종목명에 매칭하고, 매칭에 실패하면
  네이버가 준 stock_name으로 일봉 DB를 찾는다.
- 3거래일 종가가 없는 종목(거래정지·신규 상장 등)은 빼고 계산한다. 유효 종목이
  0개면 중앙값을 만들지 않는다 — 호출부가 None을 유지한다(가짜 0.0 금지 REQ-TTF-001).
- 일봉 DB는 읽기 전용(mode=ro)으로만 연다.
"""

import sqlite3
import statistics
from collections import defaultdict
from typing import Optional

import pandas as pd

from my_chart.analysis.period_returns import market_trading_calendar
from my_chart.config import REFERENCE_STOCK

# 3거래일 수익률 = 기준일 종가 / 3거래일 전 종가 − 1. 창은 달력의 마지막 4개
# (기준일 + 3거래일 전) — t−N 세션 창 논리(compute_trading_days_5)와 같다.
_RETURN_WINDOW_DAYS = 3
# SQLite IN 절의 매개변수를 나누는 크기 (종목 수는 테마 20 × 상위 50 ≈ 1,000 수준)
_SQL_CHUNK = 500


def compute_theme_3d_returns(
    stocks_df: pd.DataFrame,
    db_path: str,
    reference_stock: str = REFERENCE_STOCK,
) -> tuple[dict[int, float], Optional[str], dict[str, int]]:
    """테마 소속 종목의 3거래일 수익률 중앙값을 일봉 DB(읽기 전용)에서 계산한다.

    Args:
        stocks_df: theme_id·stock_code·stock_name 컬럼을 가진 테마 소속 종목 표.
        db_path: 일봉 DB 경로. mode=ro URI로만 연다.
        reference_stock: 소비일(기준일)을 잡을 대표 종목명.

    Returns:
        (medians, base_date, stats)
        medians: theme_id → 중앙값(%). 유효 종목이 없는 테마는 포함되지 않는다
                 (호출부가 None을 유지한다 — REQ-TTF-001).
        base_date: 기준일(대표 종목의 마지막 날짜). DB가 비면 None.
        stats: 계산 통계 — themes_filled(중앙값을 낸 테마 수),
               codes_missing_meta(stock_meta 매칭 실패 코드 수),
               members_excluded(3거래일 종가 부족·0 종가로 제외한 소속 수),
               members_valid(유효 수익률을 낸 소속 수),
               base_date_not_in_calendar(기준일이 달력에 없는 결측 — 1회),
               window_too_short(거래일 달력이 3거래일 전을 담지 못함 — 1회).
    """
    medians: dict[int, float] = {}
    base_date: Optional[str] = None
    stats = {
        "themes_filled": 0,
        "codes_missing_meta": 0,
        "members_excluded": 0,
        "members_valid": 0,
        "base_date_not_in_calendar": 0,
        "window_too_short": 0,
    }

    if stocks_df is None or stocks_df.empty:
        return medians, base_date, stats

    theme_members: dict[int, set[str]] = defaultdict(set)
    code_to_tids: dict[str, set[int]] = defaultdict(set)
    stock_names: dict[str, str] = {}
    for _, row in stocks_df.iterrows():
        tid = int(row["theme_id"])
        code = str(row["stock_code"])
        theme_members[tid].add(code)
        code_to_tids[code].add(tid)
        raw_name = row.get("stock_name")
        if code not in stock_names and raw_name is not None:
            stock_names[code] = str(raw_name)

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        # 소비일(기준일)은 표준 방식을 따른다: 대표 종목의 마지막 날짜 — meta_service가
        # stock_meta를 재구성할 때 쓰는 같은 논리다. 전체 테이블에 최댓값 조회를 하면
        # 주봉 잔여 행 등 오염 날짜를 고를 수 있어 통제 지점이다(AC-SGR-005).
        row = conn.execute(
            "SELECT Date FROM stock_prices WHERE Name = ? ORDER BY Date DESC LIMIT 1",
            (reference_stock,),
        ).fetchone()
        base_date = row[0] if row else None
        if base_date is None:
            return medians, None, stats

        # 3거래일 창은 표준 시장 거래일 달력에서 잡는다(리더 결정 2026-12-03). 달력은
        # 날짜별 행 수 중앙값의 50% 미만인 희소 날짜(잔존 행 하나뿐인 날 등)를 거래일에서
        # 뺀다 — 종목 한두 개짜리 날짜로 창을 잡으면 수익률이 어긋난다.
        calendar = [d for d in market_trading_calendar(conn) if d <= base_date]
        if not calendar or calendar[-1] != base_date:
            # 대표 종목의 마지막 날짜가 시장 거래일 달력에 없다 — 창을 잡을 수 없다.
            stats["base_date_not_in_calendar"] = 1
            return medians, base_date, stats
        if len(calendar) <= _RETURN_WINDOW_DAYS:
            # 3거래일 전 날짜가 달력에 없다.
            stats["window_too_short"] = 1
            return medians, base_date, stats
        window = calendar[-(_RETURN_WINDOW_DAYS + 1) :]
        newest_day, oldest_day = window[-1], window[0]

        all_codes = sorted({c for codes in theme_members.values() for c in codes})

        code_to_name: dict[str, str] = {}
        for i in range(0, len(all_codes), _SQL_CHUNK):
            chunk = all_codes[i : i + _SQL_CHUNK]
            placeholders = ",".join("?" * len(chunk))
            for code, name in conn.execute(
                f"SELECT code, name FROM stock_meta WHERE code IN ({placeholders})", chunk
            ):
                code_to_name[code] = name

        stats["codes_missing_meta"] = sum(1 for c in all_codes if c not in code_to_name)

        # code → 종목명 매칭 실패 시 네이버가 준 stock_name으로 폴백한다.
        name_candidates: dict[str, set[str]] = defaultdict(set)
        for code in all_codes:
            name = code_to_name.get(code) or stock_names.get(code) or ""
            if name:
                name_candidates[name].add(code)

        all_names = sorted(name_candidates)
        closes: dict[str, dict[str, float]] = defaultdict(dict)
        for i in range(0, len(all_names), _SQL_CHUNK):
            chunk = all_names[i : i + _SQL_CHUNK]
            ph_days = ",".join("?" * len(window))
            ph_names = ",".join("?" * len(chunk))
            for name, date, close in conn.execute(
                f"SELECT Name, Date, Close FROM stock_prices"
                f" WHERE Date IN ({ph_days}) AND Name IN ({ph_names})",
                window + chunk,
            ):
                if close is not None:
                    closes[name][date] = float(close)

        theme_returns: dict[int, list[float]] = defaultdict(list)
        for name, codes in name_candidates.items():
            c0 = closes.get(name, {}).get(newest_day)
            c2 = closes.get(name, {}).get(oldest_day)
            if c0 is None or c2 is None or c0 == 0 or c2 == 0:
                stats["members_excluded"] += 1
                continue
            ret = (c0 / c2 - 1.0) * 100.0
            for code in codes:
                for tid in code_to_tids[code]:
                    theme_returns[tid].append(ret)

        for tid in sorted(theme_members):
            rets = theme_returns.get(tid)
            if rets:
                medians[tid] = float(statistics.median(rets))
                stats["members_valid"] += len(rets)
        stats["themes_filled"] = len(medians)
        return medians, base_date, stats
    finally:
        conn.close()
