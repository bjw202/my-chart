"""Pydantic schemas for sector ranking API endpoints."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.schemas.envelope import (
    EnvelopeMixin,
    MetricValueModel,
    MetricValueStrModel,
)
from backend.schemas.stage import W1DefinitionMixin


class SectorReturns(BaseModel):
    """Sector returns by period."""

    w1: float
    m1: float
    m3: float


class SectorExcessReturns(BaseModel):
    """Sector excess returns vs KOSPI by period."""

    w1: float
    m1: float
    m3: float


class SectorRankItem(BaseModel):
    """Single sector ranking entry."""

    name: str
    stock_count: int
    returns: SectorReturns
    excess_returns: SectorExcessReturns
    rs_avg: float
    # SPEC-RS-REBALANCE-001 REQ-RSR-013 — RS_12M_Rating 중앙값(결측 제외). 유효 RS 없으면 None.
    rs_med: float | None = None
    rs_top_pct: float
    nh_pct: float
    stage2_pct: float
    composite_score: float
    rank: int
    rank_change: int

    # SPEC-VALUE-LEADERS-001 — 그룹 거래대금 지표(design.md §3). 봉투 data[] 의
    # SectorAggregateModel 과 같은 값이며 서비스가 응답 생성 뒤 채운다.
    tv_leader_name: MetricValueStrModel = Field(default_factory=MetricValueStrModel)
    tv_top1_share: MetricValueModel = Field(default_factory=MetricValueModel)
    tv_concentrated: bool | None = None
    tv_single_member: bool | None = None
    tv_breadth_5d: MetricValueModel = Field(default_factory=MetricValueModel)
    tv_multiple_5d_60d: MetricValueModel = Field(default_factory=MetricValueModel)
    group_action: bool | None = None
    tv_share_change_1w: MetricValueModel = Field(default_factory=MetricValueModel)

    # SPEC-WEAK-BASE-LISTS-001 REQ-WBL-011 — 섹터 RS 1개월(선택 필드). 소속 종목
    # RS_1M_Rating 중앙값(결측 제외, rs_med 와 같은 규칙)의 이번·직전 격자 날짜 값과
    # 방향(up|flat|down, ±1.0 이내면 flat). 유효 종목이 없으면 세 값은 None 이고
    # 이유는 형제 필드 rs_1m_reason 에 둔다(기존 rs_med 의 맨 타입 관례 — 래핑 없음).
    rs_1m_med: float | None = None
    rs_1m_med_prev: float | None = None
    rs_1m_dir: Literal["up", "flat", "down"] | None = None
    rs_1m_reason: str | None = None


class SectorRankingResponse(EnvelopeMixin, W1DefinitionMixin):
    """Response for GET /api/sectors/ranking.

    SPEC-DATA-FRESHNESS-001 (D2=label) — 섹터 단위 1W(anchor_7d)의 정의·구간을
    루트에 실는다. 미니 히트맵·섹터 순위·섹터 상세 패널이 이 응답을 공유한다.
    """

    date: str
    sectors: list[SectorRankItem]
    # SPEC-VALUE-LEADERS-001 — 응답 메타(REQ-VLD-016). EnvelopeMixin 이 아니라
    # 응답 모델에 직접 둔다(기존 봉투 키 집합 검사 불변).
    tv_thresholds: dict[str, float] | None = None
    tv_windows: dict[str, Any] | None = None


class SubSectorItem(BaseModel):
    """A sub-sector breakdown item within a major sector."""

    name: str
    stock_count: int
    stage1_count: int = 0
    stage2_count: int = 0
    stage3_count: int = 0
    stage4_count: int = 0
    # 소그룹 내 rs_12m 평균
    rs_avg: float = 0.0
    # Stage 2 종목 비율 (%)
    stage2_pct: float = 0.0


class TopStockItem(BaseModel):
    """A top stock entry within a sector, ordered by RS."""

    code: str
    name: str
    rs_12m: float
    stage: int | None = None
    # 1개월 가격 변동률 (%)
    chg_1m: float | None = None
    # 상세 스테이지 설명 (예: "Stage 2", "Stage 4")
    stage_detail: str | None = None


class SectorDetailResponse(EnvelopeMixin):
    """Response for GET /api/sectors/{name}/detail."""

    sector_name: str
    sub_sectors: list[SubSectorItem]
    top_stocks: list[TopStockItem]
