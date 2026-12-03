"""Pydantic schemas for the /api/screen endpoint."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# Whitelist of allowed indicator column names.
# CRITICAL: This Literal type is the ONLY input accepted for SQL column references.
# It prevents SQL injection in PatternCondition-based WHERE clauses.
IndicatorName = Literal["Close", "Open", "High", "Low", "EMA10", "EMA20", "SMA5", "SMA50", "SMA100", "SMA200"]

MarketName = Literal["KOSPI", "KOSDAQ"]


class PatternCondition(BaseModel):
    """A single technical pattern condition: indicator_a [op] indicator_b * multiplier."""

    indicator_a: IndicatorName
    operator: Literal["gt", "gte", "lt", "lte"]
    indicator_b: IndicatorName
    multiplier: float = Field(default=1.0, gt=0.0, le=100.0)


class ScreenRequest(BaseModel):
    """Filter criteria for POST /api/screen."""

    market_cap_min: int | None = Field(default=None, ge=0, description="Minimum market cap in 억원")
    chg_1d_min: float | None = Field(default=None, description="Minimum 1-day return %")
    chg_1w_min: float | None = Field(default=None, description="Minimum 1-week return %")
    chg_1m_min: float | None = Field(default=None, description="Minimum 1-month return %")
    chg_3m_min: float | None = Field(default=None, description="Minimum 3-month return %")
    patterns: list[PatternCondition] = Field(default_factory=list, max_length=5)
    pattern_logic: Literal["AND", "OR"] = Field(default="AND")
    rs_min: float | None = Field(default=None, ge=0.0, le=100.0, description="Minimum RS_12M_Rating")
    markets: list[MarketName] = Field(default_factory=list, description="KOSPI and/or KOSDAQ")
    sectors: list[str] = Field(default_factory=list, description="산업명(대) values to include")
    # SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-008) — 산업명(중) 포함 필터. ``sectors`` 와
    # AND 결합이며 빈 목록·미지정은 조건을 더하지 않는다(기본 요청 본문 불변).
    sector_minors: list[str] = Field(default_factory=list, description="산업명(중) values to include")
    codes: list[str] = Field(default_factory=list, description="Stock codes to filter by (from cross-tab navigation)")
    minervini_trend_template: bool | None = Field(
        default=None,
        description="Minervini Trend Template 8조건 전체를 AND 결합으로 적용",
    )
    # SPEC-VALUE-LEADERS-001 (REQ-VLD-013) — 5일 평균 거래대금 하한(억원).
    # None 이면 필터 없이 기존 SQL 그대로고, 음수는 거부된다(D-9 기본 꺼짐).
    avg_tv_5d_min: float | None = Field(
        default=None, ge=0,
        description="5일 평균 거래대금 하한(억원). None 이면 필터 없음")


class StockItem(BaseModel):
    """A single stock result row from stock_meta."""

    code: str
    name: str
    market: str
    market_cap: int | None = None
    sector_major: str | None = None
    sector_minor: str | None = None
    product: str | None = None
    close: float | None = None
    change_1d: float | None = None
    rs_12m: float | None = None
    ema10: float | None = None
    ema20: float | None = None
    sma50: float | None = None
    sma100: float | None = None
    sma200: float | None = None
    trend_template_score: int | None = Field(
        default=None,
        ge=0,
        le=8,
        description=(
            "엄격 모드에서 반환되는 모든 행의 Trend Template 통과 조건 개수. "
            "strict gate 특성상 반환되는 행은 항상 정확히 8. "
            "플래그가 꺼져 있거나 요청에 없으면 None."
        ),
    )


class SectorGroup(BaseModel):
    """A group of stocks under the same 산업명(대) sector."""

    sector_name: str
    stock_count: int
    stocks: list[StockItem]


class ScreenResponse(BaseModel):
    """Response payload for POST /api/screen."""

    total: int
    sectors: list[SectorGroup]
