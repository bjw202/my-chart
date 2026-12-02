"""Pydantic schemas for the /api/chart endpoint (TradingView Lightweight Charts format)."""

from __future__ import annotations

from pydantic import BaseModel


class CandleBar(BaseModel):
    """A single OHLC candlestick data point."""

    time: str  # "YYYY-MM-DD"
    open: float
    high: float
    low: float
    close: float


class VolumeBar(BaseModel):
    """A single volume bar data point."""

    time: str  # "YYYY-MM-DD"
    value: float


class MAPoint(BaseModel):
    """A single moving average data point."""

    time: str  # "YYYY-MM-DD"
    value: float


class MAOverlays(BaseModel):
    """Moving average overlays for the chart (all series in TradingView line format).

    Daily timeframe: ema10, ema20, sma50, sma100, sma150, sma200 are populated.
    Weekly timeframe: sma10, sma20, sma30, sma40 are populated.
    """

    ema10: list[MAPoint] = []
    ema20: list[MAPoint] = []
    sma50: list[MAPoint] = []
    sma100: list[MAPoint] = []
    sma150: list[MAPoint] = []
    sma200: list[MAPoint] = []
    sma10: list[MAPoint] = []
    sma20: list[MAPoint] = []
    sma30: list[MAPoint] = []
    sma40: list[MAPoint] = []


class RsSummary(BaseModel):
    """RS 요약 숫자 묶음 (SPEC-RS-READABILITY-001, REQ-RSRD-001/008).

    등급을 가리키는 rs_1m·rs_12m 같은 이름을 쓰지 않는다. 자료가 모자라면
    0이나 false가 아니라 null이다(REQ-RSRD-006). RS 관련 숫자는 rs_line 점
    (null 행 제외) 단위, high_52w_price는 봉 단위로 센다.
    """

    rs_line_change_1m_pct: float | None = None
    rs_new_high_52w: bool | None = None
    rs_vs_52w_max: float | None = None
    high_52w_price: float | None = None


class ChartResponse(BaseModel):
    """Response payload for GET /api/chart/{code}."""

    timeframe: str = "daily"
    candles: list[CandleBar]
    volume: list[VolumeBar]
    ma: MAOverlays
    rs_line: list[MAPoint] = []
    # 구버전 DB(레거시 스키마) 응답에서도 객체는 항상 있다(REQ-RSRD-006).
    rs_summary: RsSummary | None = None
