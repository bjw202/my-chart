"""Market overview service: aggregates breadth, cycle, and index data."""

from __future__ import annotations

import sqlite3
import logging
from dataclasses import asdict

from my_chart.analysis.market_breadth import (
    BreadthResult,
    compute_breadth,
    compute_breadth_composite,
    compute_breadth_history,
    detect_choppy,
    determine_cycle,
)
from my_chart.analysis.market_regime import analyze_index, read_index_bars
from my_chart.analysis.weekly_grid import _get_latest_valid_date
from backend.schemas.market import (
    BreadthData,
    BreadthHistoryItem,
    CriterionItem,
    CycleData,
    IndexData,
    MarketBreadth,
    MarketOverviewResponse,
    RegimeData,
    RegimeIndexData,
)

logger = logging.getLogger(__name__)

# Index names tracked by name
_INDEX_NAMES = frozenset({"KOSPI", "KOSDAQ"})


def _get_latest_date(db_path: str) -> str | None:
    """정규 주간 격자 기반 최신 기준일 (SPEC-SECTOR-GRID-001 REQ-SGR-005 공유 헬퍼 경유)."""
    return _get_latest_valid_date(db_path)


def _load_index_data(db_path: str, index_name: str, date: str) -> IndexData:
    """Load index (KOSPI/KOSDAQ) price and MA data from weekly DB."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        row = conn.execute(
            """SELECT Close, SMA10, SMA40, SMA40_Trend_4M, CHG_1W
               FROM stock_prices
               WHERE Name = ? AND Date = ?""",
            (index_name, date),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return IndexData()

    close = float(row[0] or 0.0)
    sma50 = float(row[1] or 0.0)   # SMA10 ≈ 50-day proxy
    sma200 = float(row[2] or 0.0)  # SMA40 ≈ 200-day proxy
    sma40_prev = float(row[3] or 0.0)
    chg_1w = float(row[4] or 0.0)

    # Slope: (current - 4w_ago) / 4w_ago
    sma50_slope = (sma50 - sma40_prev) / sma40_prev if sma40_prev > 0 else 0.0
    sma200_slope = (sma200 - sma40_prev) / sma40_prev if sma40_prev > 0 else 0.0

    return IndexData(
        close=close,
        chg_1w=chg_1w * 100,  # decimal → %
        sma50=sma50,
        sma200=sma200,
        sma50_slope=round(sma50_slope, 4),
        sma200_slope=round(sma200_slope, 4),
    )


def _breadth_to_schema(breadth: BreadthResult) -> BreadthData:
    """Convert BreadthResult to Pydantic schema."""
    return BreadthData(
        pct_above_sma50=round(breadth.pct_above_sma50, 2),
        pct_above_sma200=round(breadth.pct_above_sma200, 2),
        nh_nl_ratio=round(breadth.nh_nl_ratio, 4),
        nh_nl_diff=breadth.nh_nl_diff,
        ad_ratio=round(breadth.ad_ratio, 4),
        breadth_score=round(breadth.breadth_score, 2),
    )


def _build_regime(daily_db_path: str | None) -> RegimeData | None:
    """일봉 DB에서 지수별 시장 판단을 조립한다 (SPEC-DAILY-INDEX-001 REQ-DIX-014).

    경로가 None이면 None, 두 지수의 행이 모두 없으면(빈 테이블 포함) None,
    한 지수만 없으면 그 항목만 None. 조립 중 예외는 경고 로그를 남기고 None으로
    흡수한다 — 시장 개요 응답 전체는 정상이어야 한다.
    """
    if daily_db_path is None:
        return None
    try:
        kospi_bars = read_index_bars(daily_db_path, "KOSPI")
        kosdaq_bars = read_index_bars(daily_db_path, "KOSDAQ")
        if not kospi_bars and not kosdaq_bars:
            return None
        items: dict[str, RegimeIndexData | None] = {}
        for name, bars in (("kospi", kospi_bars), ("kosdaq", kosdaq_bars)):
            if not bars:
                items[name] = None
            else:
                items[name] = RegimeIndexData(**asdict(analyze_index(bars)))
        return RegimeData(kospi=items["kospi"], kosdaq=items["kosdaq"])
    except Exception:
        logger.warning("시장 판단(regime) 조립 실패", exc_info=True)
        return None


def _breadth_to_history_item(breadth: BreadthResult) -> BreadthHistoryItem:
    """Convert BreadthResult to history schema item."""
    return BreadthHistoryItem(
        date=breadth.date,
        pct_above_sma50=round(breadth.pct_above_sma50, 2),
        pct_above_sma200=round(breadth.pct_above_sma200, 2),
        nh_nl_ratio=round(breadth.nh_nl_ratio, 4),
        nh_nl_diff=breadth.nh_nl_diff,
        ad_ratio=round(breadth.ad_ratio, 4),
        breadth_score=round(breadth.breadth_score, 2),
    )


def get_market_overview(
    weekly_db_path: str, daily_db_path: str | None = None,
) -> MarketOverviewResponse:
    """Compute and return full market overview response.

    Args:
        weekly_db_path: Full path to weekly SQLite database file.
        daily_db_path: 일봉 DB 경로 — 섹터 전환 알림의 시총가중 원천(섹터 표와 같은 집계).
            ``None`` 이면 등가중 폴백.

    Returns:
        MarketOverviewResponse with all breadth, cycle, and index data.
    """
    date = _get_latest_date(weekly_db_path)
    if not date:
        logger.warning("No date found in weekly DB: %s", weekly_db_path)
        date = "2024-01-01"

    # Load index data
    kospi_index = _load_index_data(weekly_db_path, "KOSPI", date)

    # Compute breadth for KOSPI
    kospi_breadth = compute_breadth(weekly_db_path, "KOSPI", date)
    kospi_breadth.breadth_score = compute_breadth_composite(kospi_breadth)

    # Build KOSPI data dict for cycle determination
    kospi_data = {
        "close": kospi_index.close or 0.0,
        "sma50": kospi_index.sma50 or 0.0,
        "sma200": kospi_index.sma200 or 0.0,
        "sma50_slope": kospi_index.sma50_slope or 0.0,
    }

    # Determine cycle
    cycle_result = determine_cycle(kospi_breadth, kospi_data)

    # Compute breadth history (52 weeks = 1 year)
    history = compute_breadth_history(weekly_db_path, "KOSPI", weeks=52)
    for h in history:
        h.breadth_score = compute_breadth_composite(h)

    # Detect choppy using history
    kospi_history_data = {
        "sma20": kospi_index.sma50 or 0.0,  # approximate sma20 with sma50
        "sma50": kospi_index.sma50 or 0.0,
        "sma200": kospi_index.sma200 or 0.0,
        "weekly_returns": [h.ad_ratio - 1.0 for h in history[-8:]],  # proxy for weekly returns
    }
    choppy = detect_choppy(history, kospi_history_data) if len(history) >= 4 else False
    cycle_result.choppy = choppy

    # Build criteria list for response
    criteria_items = [
        CriterionItem(
            name=c.name,
            value=round(c.value, 4),
            direction=c.direction,
        )
        for c in cycle_result.criteria
    ]

    # 섹터 전환 감지 (non-critical — 실패 시 None 반환)
    try:
        from my_chart.analysis.sector_advanced import detect_sector_transitions
        from backend.schemas.market import SectorAlertItem, SectorAlertsData

        alerts = detect_sector_transitions(weekly_db_path, daily_db_path=daily_db_path)
        sector_alerts: SectorAlertsData | None = SectorAlertsData(
            emerging_leaders=[
                SectorAlertItem(name=a.name, signals=a.signals)
                for a in alerts.emerging_leaders
            ],
            weakening_sectors=[
                SectorAlertItem(name=a.name, signals=a.signals)
                for a in alerts.weakening_sectors
            ],
        )
    except Exception:
        logger.warning("섹터 전환 감지 실패", exc_info=True)
        sector_alerts = None

    return MarketOverviewResponse(
        kospi=kospi_index,
        breadth=MarketBreadth(
            kospi=_breadth_to_schema(kospi_breadth),
        ),
        cycle=CycleData(
            phase=cycle_result.phase,
            choppy=cycle_result.choppy,
            criteria=criteria_items,
            confidence=cycle_result.confidence,
        ),
        breadth_history=[_breadth_to_history_item(h) for h in history],
        sector_alerts=sector_alerts,
        regime=_build_regime(daily_db_path),
    )
