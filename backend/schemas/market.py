"""Pydantic schemas for market overview API endpoints."""

from __future__ import annotations

from pydantic import BaseModel

from backend.schemas.stage import W1DefinitionMixin


class IndexData(BaseModel):
    """KOSPI or KOSDAQ index data."""

    close: float | None = None
    chg_1w: float | None = None
    sma50: float | None = None
    sma200: float | None = None
    sma50_slope: float | None = None
    sma200_slope: float | None = None


class BreadthData(BaseModel):
    """Market breadth indicators for a single market."""

    pct_above_sma50: float
    pct_above_sma200: float
    nh_nl_ratio: float
    nh_nl_diff: int
    ad_ratio: float
    breadth_score: float


class MarketBreadth(BaseModel):
    """Breadth data split by market."""

    kospi: BreadthData
    kosdaq: BreadthData | None = None


class CriterionItem(BaseModel):
    """Single market cycle criterion evaluation."""

    name: str
    value: float
    direction: str  # "bull", "sideways", "bear"


class CycleData(BaseModel):
    """Market cycle phase determination result."""

    phase: str          # "bull", "sideways", "bear"
    choppy: bool
    criteria: list[CriterionItem]
    confidence: int


class BreadthHistoryItem(BaseModel):
    """Single week breadth snapshot for history chart."""

    date: str
    pct_above_sma50: float
    pct_above_sma200: float
    nh_nl_ratio: float
    nh_nl_diff: int
    ad_ratio: float
    breadth_score: float


class SectorAlertItem(BaseModel):
    """섹터 전환 알림 항목."""

    name: str
    signals: list[str]


class SectorAlertsData(BaseModel):
    """섹터 전환 알림 데이터."""

    emerging_leaders: list[SectorAlertItem]
    weakening_sectors: list[SectorAlertItem]


class RegimeCorrection(BaseModel):
    """조정 구간 지표 (SPEC-DAILY-INDEX-001 REQ-DIX-016)."""

    peak_date: str | None = None
    trough_date: str | None = None
    drawdown: float | None = None
    in_correction: bool = False


class RegimeIndexData(BaseModel):
    """지수 하나의 시장 판단 (SPEC-DAILY-INDEX-001 REQ-DIX-009~016).

    이력이 부족하면 판단 값은 null이고 ``reason``이 채워진다.
    """

    distribution_count: int | None = None
    distribution_dates: list[str] | None = None
    follow_through_date: str | None = None
    pressure: bool | None = None
    reason: str | None = None
    skipped_days: int | None = None
    correction: RegimeCorrection


class RegimeData(BaseModel):
    """시장 판단 (SPEC-DAILY-INDEX-001 REQ-DIX-014). 지수별 항목은 객체 또는 null."""

    kospi: RegimeIndexData | None = None
    kosdaq: RegimeIndexData | None = None


class MarketOverviewResponse(W1DefinitionMixin):
    """Response for GET /api/market/overview.

    SPEC-DATA-FRESHNESS-001 — 지수 등락률(chg_1w)은 trading_days_5 정의(D1=A)이고
    ``index_prices`` 일봉 행이 없으면 결측(REQ-DFR-011)이다.
    """

    kospi: IndexData
    kosdaq: IndexData | None = None
    breadth: MarketBreadth
    cycle: CycleData
    breadth_history: list[BreadthHistoryItem]
    sector_alerts: SectorAlertsData | None = None
    regime: RegimeData | None = None
