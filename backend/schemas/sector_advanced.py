"""SPEC-TOPDOWN-002A API 응답용 Pydantic 스키마.

고급 섹터 분석 엔드포인트 (버블, RRG, 히스토리, 트리맵)에 사용된다.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from backend.schemas.envelope import EnvelopeMixin
from backend.schemas.stage import W1DefinitionMixin


# ---------------------------------------------------------------------------
# 섹터 버블 스키마
# ---------------------------------------------------------------------------

class SectorBubbleItem(BaseModel):
    """섹터 버블 차트 단일 항목."""

    name: str
    # M3 (AC-SMU-028) — 메트릭 스키마만 nullable 확장, 값은 불변.
    # MetricValueModel 미탑재(스칼라 유지), null 섹터 미제거(DEC-3).
    excess_return: float | None    # KOSPI 대비 초과수익률 (%)
    rs_avg: float | None           # 섹터 평균 RS
    trading_value: float | None    # 거래대금 합계
    period_return: float | None    # 기간 수익률 (%)


class SectorBubbleResponse(EnvelopeMixin, W1DefinitionMixin):
    """섹터 버블 응답 — 섹터 단위 1W(anchor_7d, D2=label)의 정의·구간을 실는다."""
    """GET /api/sectors/bubble 응답."""

    date: str
    period: str
    market: str | None
    sectors: list[SectorBubbleItem]


# ---------------------------------------------------------------------------
# 종목 버블 스키마
# ---------------------------------------------------------------------------

# @MX:NOTE: [AUTO] StockBubbleItem API 계약 확장: sector_minor 필드 추가. 프론트엔드 버블 차트 색상 분류에 사용.
# @MX:SPEC: SPEC-SECTOR-MINOR-COLOR-001
# @MX:NOTE: [AUTO] StockBubbleItem.product 필드 추가. tooltip "주요제품" 라인 데이터 소스.
# @MX:SPEC: SPEC-STOCK-TOOLTIP-PRODUCT-001
class StockBubbleItem(BaseModel):
    """종목 버블 차트 단일 항목."""

    name: str
    # SPEC-DATA-FRESHNESS-001 (D1=A) — 기간 1w 때는 trading_days_5 값이고 t−5 행이
    # 없는 종목은 결측(None)이다(0 접기 금지, REQ-DFR-011).
    price_change: float | None  # 기간 가격 변화율 (%)
    rs_12m: float            # 12개월 RS
    trading_value: float     # 거래대금
    stage: int | None        # 스테이지 (1~4)
    stage_detail: str | None # 스테이지 상세
    market_cap: float        # 시가총액
    volume_ratio: float | None  # 거래량 비율(NULL/0 VolumeSMA10 결측 시 None, AC-SAG-028)
    sector_minor: Optional[str] = None  # 산업명(중) (SPEC-SECTOR-MINOR-COLOR-001)
    product: Optional[str] = None       # 주요제품 (SPEC-STOCK-TOOLTIP-PRODUCT-001)
    # M6-gap G23 — AC-SAG-041 종목 목록 필드 확장. 결측은 None(치환 금지).
    weight_in_sector: float | None = None
    chg_1w: float | None = None
    chg_3m: float | None = None
    near_52w_high: bool | None = None
    # SPEC-RS-REBALANCE-001 REQ-RSR-012 — 같은 주차 주간 RS_1M_Rating. RS 행 없으면 None.
    rs_1m: float | None = None


class StockBubbleResponse(EnvelopeMixin, W1DefinitionMixin):
    """종목 버블 응답 — 종목 단위 1W(trading_days_5, D1=A)의 정의·구간을 실는다."""
    """GET /api/sectors/{sector_name}/bubble 응답."""

    date: str
    sector_name: str
    period: str
    stocks: list[StockBubbleItem]
    # M6 신설 (AC-SAG-042) — /sectors/ranking 의 동일 섹터·동일 기간
    # sector_return 과 일치하는 섹터 기준선.
    sector_aggregate: float | None = None


# ---------------------------------------------------------------------------
# RRG 스키마
# ---------------------------------------------------------------------------

class RRGTrailPoint(BaseModel):
    """RRG 궤적의 단일 시점."""

    date: str
    rs_ratio: float
    rs_momentum: float


class RRGSectorItem(BaseModel):
    """RRG 차트 단일 섹터 항목."""

    name: str
    rs_ratio: float          # 현재 RS-Ratio (100 기준)
    rs_momentum: float       # 현재 RS-Momentum (100 기준)
    quadrant: str            # leading/weakening/lagging/improving
    trail: list[RRGTrailPoint]


class KospiPoint(BaseModel):
    """KOSPI 종가 시계열 포인트."""

    date: str
    close: float


class RRGResponse(EnvelopeMixin):
    """GET /api/sectors/rrg 응답."""

    date: str
    sectors: list[RRGSectorItem]
    kospi: list[KospiPoint] = []


# ---------------------------------------------------------------------------
# 섹터 히스토리 스키마
# ---------------------------------------------------------------------------

class SectorHistoryWeek(BaseModel):
    """단일 주의 섹터 랭킹 스냅샷."""

    date: str
    rank: int
    composite_score: float
    sector_return_1w: float
    sector_excess_return_1w: float
    rs_avg: float
    # 순위 기준 기간(요청 period)의 초과수익률(%). period 미지정(composite 순위)이면 None.
    rank_basis_excess_return: float | None = None
    # 진행 중인 주(부분 주)의 잠정 순위 점이면 True — 히스토리 끝에만, 최대 한 점(provisional_date).
    provisional: bool = False


class SectorHistoryItem(BaseModel):
    """섹터의 N주 히스토리."""

    name: str
    history: list[SectorHistoryWeek]


class SectorHistoryResponse(EnvelopeMixin, W1DefinitionMixin):
    """Bump 히스토리 응답 — 섹터 단위 1W(anchor_7d, D2=label)의 정의·구간을 실는다."""
    """GET /api/sectors/history 응답."""

    weeks: int
    sectors: list[SectorHistoryItem]
    # M6 신설 (spec.md §12.3, AC-SAG-040) — dates[] / span_days / rankings[date][sector].
    # rankings 는 그 날짜에 순위 대상이 아니었던 섹터의 키가 없다(null 유지,
    # 최하위 순위값으로 대체하지 않는다 — TG-4).
    dates: list[str] = []
    span_days: int | None = None
    rankings: dict[str, dict[str, int | None]] = {}
    # 순위 기준 echo — "1w"/"1m"/"3m"(표의 기간 탭과 같은 기준) 또는 None(composite).
    period: str | None = None
    # 잠정점 날짜 — 최신 격자 바가 부분 주일 때 그 날짜(표의 as_of_date 와 같다), 아니면 None.
    # 이 날짜는 sectors[].history 끝에만 실리고 dates[]/rankings/span_days 에는 없다(끝난 주 계약).
    provisional_date: str | None = None


# ---------------------------------------------------------------------------
# 트리맵 스키마
# ---------------------------------------------------------------------------

class TreemapStockNode(BaseModel):
    """트리맵 종목 리프 노드."""

    name: str
    market_cap: float
    # SPEC-DATA-FRESHNESS-001 (D1=A) — 기간 1w 때 trading_days_5 값. t−5 행이 없는
    # 종목은 결측(None)이다(0 접기 금지, REQ-DFR-011).
    price_change: float | None
    rs_12m: float
    stage: int | None


class TreemapSectorNode(BaseModel):
    """트리맵 섹터 중간 노드."""

    name: str
    market_cap: float
    # 종목 결측 제외 가중평균 — 전 종목 결측이면 None이다(REQ-DFR-011).
    price_change: float | None
    stocks: list[TreemapStockNode]


class TreemapResponse(W1DefinitionMixin):
    """GET /api/market/treemap 응답.

    종목 단위 1W(trading_days_5, D1=A)의 정의·구간을 루트에 실는다(REQ-DFR-009).
    """

    date: str
    period: str
    total_market_cap: float
    sectors: list[TreemapSectorNode]
