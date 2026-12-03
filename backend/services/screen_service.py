"""Screen service: parameterized SQL filter against the stock_meta table."""

from __future__ import annotations

import logging
import sqlite3
from collections import defaultdict

from backend.deps import get_db_conn
from backend.schemas.screen import (
    ScreenRequest,
    ScreenResponse,
    SectorGroup,
    StockItem,
)
from backend.services.meta_service import _MINERVINI_META_COLS
from my_chart.analysis import stage_classifier
from my_chart.analysis.trading_value_metrics import (
    compute_stock_metrics,
    load_daily_window,
)

logger = logging.getLogger(__name__)

# Maps Pydantic Literal indicator names to actual stock_meta column names.
# Column names are hardcoded here (not from user input) to prevent SQL injection.
# Open/High/Low map to the actual open/high/low columns that meta_service copies
# from the latest daily bar at rebuild time (t55, 2026-12-03).
# @MX:ANCHOR: [AUTO] 스크리닝 화이트리스트 불변 계약 — IndicatorName Literal과 1:1 매핑.
#             모든 SQL 컬럼 식별자는 오직 이 딕셔너리에서만 나온다(사용자 입력 차단).
# @MX:REASON: fan_in 高 — _build_where 패턴 평가가 의존한다. Literal에 지표를 추가하면서
#             이 매핑을 누락하면 test_indicator_column_map_covers_all_whitelist_values가
#             즉시 차단하지만, 운영 중 KeyError로도 이어진다. 두 곳은 항상 동기화한다.
_INDICATOR_COLUMN: dict[str, str] = {
    "Close": "close",
    "Open": "open",
    "High": "high",
    "Low": "low",
    "EMA10": "ema10",
    "EMA20": "ema20",
    "SMA5": "sma5",
    "SMA50": "sma50",
    "SMA100": "sma100",
    "SMA200": "sma200",
}

_OPERATOR_SQL: dict[str, str] = {
    "gt": ">",
    "gte": ">=",
    "lt": "<",
    "lte": "<=",
}


# @MX:NOTE: 순수 상수 SQL이므로 파라미터 바인딩/이스케이프 불필요 — SQL injection 표면 없음.
#   T8의 보간 값도 모듈 float 상수(stage_classifier._STAGE2_ENTRY_RS_MIN)뿐이며 요청 입력이 아니다.
def _build_minervini_where() -> str:
    """research.md §2.1 Minervini 8조건 strict-gate WHERE 식을 반환."""
    return (
        "("
        "close > sma150 AND close > sma200"              # T1
        " AND sma150 > sma200"                           # T2
        " AND sma200 > sma200_20d_ago"                   # T3
        " AND sma50 > sma150 AND sma50 > sma200"         # T4
        " AND close > sma50"                             # T5
        " AND close >= low52w * 1.25"                    # T6
        " AND close >= high52w * 0.75 AND close <= high52w"  # T7
        # T8: Stage 2 진입 RS 하한을 공유 상수에서 읽는다 (SPEC-RS-REBALANCE-001 REQ-RSR-019, D13)
        f" AND rs_12m >= {stage_classifier._STAGE2_ENTRY_RS_MIN}"  # T8
        ")"
    )


def _minervini_columns_available(conn: sqlite3.Connection) -> bool:
    """Minervini 필수 컬럼이 stock_meta에 모두 존재하는지 PRAGMA로 선검사 (REQ-MIN-007)."""
    existing = {row[1] for row in conn.execute("PRAGMA table_info(stock_meta)").fetchall()}
    return set(_MINERVINI_META_COLS).issubset(existing)


def _build_where(req: ScreenRequest) -> tuple[str, list[object]]:
    """Build a parameterized SQL WHERE clause from ScreenRequest.

    Returns (where_sql, params) where params are bound positionally.
    Column names are ONLY sourced from _INDICATOR_COLUMN (server-side whitelist),
    never from user input directly.
    """
    conditions: list[str] = []
    params: list[object] = []

    if req.market_cap_min is not None:
        # 프론트엔드는 억원 단위로 전송, DB는 원 단위로 저장
        conditions.append("market_cap >= ?")
        params.append(int(req.market_cap_min) * 100_000_000)

    if req.chg_1d_min is not None:
        conditions.append("change_1d >= ?")
        params.append(req.chg_1d_min)

    # chg_1w/1m/3m are stored as decimals (0.30 = 30%) from pct_change(),
    # while the UI sends percentage values (30 = 30%), so divide by 100.
    # SPEC-DATA-FRESHNESS-001 (D3b=(i)) — 스크린 필터 chg_1w_min 은 새 열
    # chg_1w_t5(trading_days_5 정의, D1=A)로 거른다. 기존 chg_1w 는 주봉 정규
    # 대표 바 값으로 남지만 어떤 화면·필터도 읽지 않는다(REQ-DFR-013).
    if req.chg_1w_min is not None:
        conditions.append("chg_1w_t5 >= ?")
        params.append(req.chg_1w_min / 100)

    if req.chg_1m_min is not None:
        conditions.append("chg_1m >= ?")
        params.append(req.chg_1m_min / 100)

    if req.chg_3m_min is not None:
        conditions.append("chg_3m >= ?")
        params.append(req.chg_3m_min / 100)

    if req.rs_min is not None:
        conditions.append("rs_12m >= ?")
        params.append(req.rs_min)

    if req.markets:
        placeholders = ",".join("?" * len(req.markets))
        conditions.append(f"market IN ({placeholders})")
        params.extend(req.markets)

    if req.sectors:
        placeholders = ",".join("?" * len(req.sectors))
        conditions.append(f"sector_major IN ({placeholders})")
        params.extend(req.sectors)

    # SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-008) — 산업명(중) 포함 필터. ``sectors`` 와
    # AND 결합이고 빈 목록은 조건이 없다(기본 요청 SQL 불변 — AC-SMG-010).
    if req.sector_minors:
        placeholders = ",".join("?" * len(req.sector_minors))
        conditions.append(f"sector_minor IN ({placeholders})")
        params.extend(req.sector_minors)

    if req.codes:
        placeholders = ",".join("?" * len(req.codes))
        conditions.append(f"code IN ({placeholders})")
        params.extend(req.codes)

    # Pattern conditions: column names sourced exclusively from _INDICATOR_COLUMN
    pattern_clauses: list[str] = []
    for pat in req.patterns:
        col_a = _INDICATOR_COLUMN[pat.indicator_a]  # validated by Literal + dict lookup
        col_b = _INDICATOR_COLUMN[pat.indicator_b]
        op = _OPERATOR_SQL[pat.operator]             # validated by Literal + dict lookup
        pattern_clauses.append(f"{col_a} {op} {col_b} * ?")
        params.append(pat.multiplier)

    if pattern_clauses:
        joiner = " AND " if req.pattern_logic == "AND" else " OR "
        conditions.append(f"({joiner.join(pattern_clauses)})")

    where_sql = " AND ".join(conditions) if conditions else "1=1"
    return where_sql, params


# @MX:ANCHOR: 사용자-facing 스크리닝 엔트리포인트 (fan_in >= 3)
# @MX:REASON: strict-gate invariant — minervini_trend_template=True로 반환된 모든 행은 반드시
#             8조건을 모두 통과하고 trend_template_score=8을 갖는다. 이 계약이 깨지면 FE 필터 시맨틱이 깨짐.
def screen_stocks(req: ScreenRequest, daily_db_path: str) -> ScreenResponse:
    """Execute the screen filter against stock_meta and return sector-grouped results.

    Returns ScreenResponse with total=0 and empty sectors when nothing matches.
    Raises sqlite3.OperationalError (-> caught by router as 503) if stock_meta is missing.

    REQ-MIN-005/006: minervini_trend_template=True 시 8조건 strict gate 적용 + score=8 반환.
    REQ-MIN-007: 신규 컬럼 누락 시 HTTP 200 + empty + WARN log.
    """
    use_minervini = req.minervini_trend_template is True

    where_sql, params = _build_where(req)

    conn = get_db_conn(daily_db_path)
    try:
        # REQ-MIN-007: Minervini 플래그 ON이면 컬럼 존재 여부를 선검사
        if use_minervini:
            if not _minervini_columns_available(conn):
                logger.warning(
                    "[minervini] required columns missing; "
                    "delete DB files and re-run db-update pipeline"
                )
                return ScreenResponse(total=0, sectors=[])
            # 8조건 WHERE 추가
            minervini_clause = _build_minervini_where()
            if where_sql == "1=1":
                where_sql = minervini_clause
            else:
                where_sql = f"{where_sql} AND {minervini_clause}"

        # trend_template_score: strict gate이므로 통과 행은 항상 8, 아니면 NULL
        score_expr = "8" if use_minervini else "NULL"

        query = f"""
            SELECT code, name, market, market_cap, sector_major, sector_minor, product,
                   close, change_1d, rs_12m, ema10, ema20, sma50, sma100, sma200,
                   {score_expr} AS trend_template_score
            FROM stock_meta
            WHERE {where_sql}
            ORDER BY sector_major, sector_minor, market_cap DESC
        """

        try:
            rows = conn.execute(query, params).fetchall()
        except sqlite3.OperationalError as exc:
            # 백업 방어: PRAGMA 가드 통과 후 race condition 등으로 OperationalError 발생 시
            # minervini 경로는 빈 응답으로 격리하여 500을 막는다. 메시지는 실제 예외 원인을 담는다.
            if use_minervini:
                logger.warning("[minervini] unexpected OperationalError after PRAGMA guard: %s", exc)
                return ScreenResponse(total=0, sectors=[])
            raise
    finally:
        conn.close()

    # SPEC-VALUE-LEADERS-001 (REQ-VLD-013) — 5일 평균 거래대금 하한. 하한이 있을
    # 때만 적용하고, 없으면 이 블록을 한 줄도 타지 않아 기존 결과가 그대로다
    # (AC-VLD-011a 기준선 동치). avg5 는 일봉 stock_prices.VolumeWon(억원)의
    # W(t,5) 평균이며 결측(이력 부족) 종목은 제외한다.
    if req.avg_tv_5d_min is not None:
        floor = req.avg_tv_5d_min
        stock_tv = compute_stock_metrics(load_daily_window(daily_db_path))
        rows = [
            r for r in rows
            if (m := stock_tv.get(r[1])) is not None
            and m.avg5.value is not None
            and m.avg5.value >= floor
        ]

    # Group by "sector_major > sector_minor"
    sector_map: dict[str, list[StockItem]] = defaultdict(list)
    for row in rows:
        (code, name, market, market_cap, sector_major, sector_minor, product,
         close, chg1d, rs12m, e10, e20, s50, s100, s200, score) = row
        item = StockItem(
            code=code,
            name=name,
            market=market or "",
            market_cap=market_cap,
            sector_major=sector_major,
            sector_minor=sector_minor,
            product=product,
            close=close,
            change_1d=chg1d,
            rs_12m=rs12m,
            ema10=e10,
            ema20=e20,
            sma50=s50,
            sma100=s100,
            sma200=s200,
            trend_template_score=score,
        )
        major = sector_major or "기타"
        minor = sector_minor or ""
        bucket = f"{major} > {minor}" if minor else major
        sector_map[bucket].append(item)

    sectors: list[SectorGroup] = [
        SectorGroup(sector_name=sector, stock_count=len(stocks), stocks=stocks)
        for sector, stocks in sorted(sector_map.items())
    ]

    return ScreenResponse(total=len(rows), sectors=sectors)
