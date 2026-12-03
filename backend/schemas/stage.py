"""Pydantic schemas for stage classification API endpoints."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.schemas.envelope import (
    EnvelopeMixin,
    MetricValueModel,
    MetricValueStrModel,
)


class W1DefinitionMixin(BaseModel):
    """SPEC-DATA-FRESHNESS-001 REQ-DFR-009 — 1W 정의 식별자·라벨·구간(추가 필드).

    1W 값을 담는 응답 **루트**에 실린다. ``None`` 은 정의 미적용(계산 불가) 응답이다.
    종목 단위는 ``trading_days_5``(일봉 t−5 세션, D1=A), 섹터 단위는 ``anchor_7d``
    (anchor(t,7), D2=label)다. 두 정의는 라벨로 구분된다.
    """

    w1_definition_id: str | None = None
    w1_label: str | None = None
    w1_window_start: str | None = None
    w1_window_end: str | None = None


class StageDistribution(BaseModel):
    """Stage distribution counts."""

    stage1: int
    stage2: int
    stage3: int
    stage4: int
    # AC-SAG-027 — SMA40/SMA10 결측으로 분류 불가한 종목 수(REQ-SAG-024).
    unclassified_count: int = 0
    total: int


class SectorStageBreakdown(BaseModel):
    """Per-sector stage breakdown."""

    sector: str
    stage1: int
    stage2: int
    stage3: int
    stage4: int
    # AC-SAG-027 — distribution 과 동일한 불변식(§8.6)이 by_sector 항목에도 성립해야
    # 한다: stage1+stage2+stage3+stage4+unclassified_count == total.
    unclassified_count: int = 0
    total: int = 0


class StageBasisModel(BaseModel):
    """판정 근거(SPEC-PRICE-BADGES-001 REQ-PBG-001) — 분류기가 읽은 같은 행의 값.

    ``sma10``/``sma40`` 은 주봉 10주·40주선이다(기존 ``sma50``/``sma200`` 필드와
    같은 값, 실제 창을 이름에 넣은 것 — plan B4). 기울기는 저장 열 × 100(%).

    SPEC-STAGE-MA-001 REQ-S30-009 (D6) — ``stage_ma=30`` 응답에서는 ``sma40`` 이
    SMA30 값, ``sma40_slope_pct`` 가 16칸 기울기(%)다. ``ma_weeks`` (30|40)가
    실제로 담긴 기간을 알린다. 필드 이름은 유지한다.
    """

    close: MetricValueModel = Field(default_factory=MetricValueModel)
    sma10: MetricValueModel = Field(default_factory=MetricValueModel)
    sma40: MetricValueModel = Field(default_factory=MetricValueModel)
    sma40_slope_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    dist_from_sma10_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    dist_from_sma40_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    ma_weeks: int = 40


class Weekly30Model(BaseModel):
    """30주 성분(REQ-PBG-003·004) — 위·같음·아래 3상태와 4주 기울기 3상태(D5·D6)."""

    sma30: MetricValueModel = Field(default_factory=MetricValueModel)
    position: MetricValueStrModel = Field(default_factory=MetricValueStrModel)
    dist_from_sma30_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    sma30_slope_4w_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    slope_state: MetricValueStrModel = Field(default_factory=MetricValueStrModel)


class WeakValueModel(BaseModel):
    """SPEC-WEAK-BASE-LISTS-001 REQ-WBL-001 — 약세·베이스 값의 3상태.

    ``value`` 는 수(근거값) 또는 불리언(판정) 또는 null(결측)이다. 결측이면
    ``value: null`` + 이유 코드 ``reason`` 이고 0·빈 문자열·``false`` 로 채우지
    않는다(REQ-WBL-010).
    """

    value: float | bool | None = None
    reason: str | None = None


class WeakBaseModel(BaseModel):
    """종목별 약세·베이스 판정과 근거값(REQ-WBL-001) — 모두 3상태.

    근거값 4개: ``rs_12m_13w_ago``(13주 전 RS_12M_Rating), ``box_width_13w_pct``
    (13주 박스 폭), ``drawdown_52w_pct``(52주 고점 대비 낙폭), ``rs_3m_change``
    (RS_3M_Rating 13주 전 대비 포인트 차). 판정 2개: ``collapsed_leader``,
    ``base_candidate``. 필드는 모두 선택이고 기본값이 있어 이 필드가 없는 응답을
    받아도 기존 클라이언트는 기존과 같게 동작한다.
    """

    rs_12m_13w_ago: WeakValueModel = Field(default_factory=WeakValueModel)
    box_width_13w_pct: WeakValueModel = Field(default_factory=WeakValueModel)
    drawdown_52w_pct: WeakValueModel = Field(default_factory=WeakValueModel)
    rs_3m_change: WeakValueModel = Field(default_factory=WeakValueModel)
    collapsed_leader: WeakValueModel = Field(default_factory=WeakValueModel)
    base_candidate: WeakValueModel = Field(default_factory=WeakValueModel)


class OverheatModel(BaseModel):
    """과열 성분 3개와 단계(REQ-PBG-008~011) — 연장(정확히 1개 도달)·과열(2개 이상)."""

    from_sma50_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    dev_from_sma10_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    chg_3m_pct: MetricValueModel = Field(default_factory=MetricValueModel)
    level: MetricValueStrModel = Field(default_factory=MetricValueStrModel)
    evaluated: int | None = None


class StageStock(BaseModel):
    """Stock with stage classification info."""

    code: str = ""
    name: str
    market: str = ""
    sector_major: str = ""
    sector_minor: str = ""
    # SPEC-NEW-LISTING-STAGE-001 REQ-NLS-004 — stage·stage_detail 을 null 허용으로.
    # 신규 상장주(40주선 없음)는 Stage만 비운다(REQ-NLS-002 — AC-SAG-026 의 완전
    # 배제를 번복). 분류된 종목은 지금과 같은 정수·문자열이다.
    stage: int | None
    stage_detail: str | None
    rs_12m: float
    # SPEC-RS-REBALANCE-001 REQ-RSR-012 — 같은 주차 주간 RS_1M_Rating. RS 행 없으면 None.
    rs_1m: float | None = None
    # REQ-NLS-004 — 값이 없으면 null 이다(거짓 0 금지). 분류된 종목의 값은 불변.
    chg_1m: float | None
    # t52 — 평균 거래량(10주선)이 없는 신규 상장주는 null 이다. 분모를 1.0 으로
    # 접어 거래량 그 자체가 배수로 나오던 결함을 고친다(sector_advanced
    # AC-SAG-028 과 같은 규칙). 정상 종목은 기존 숫자 그대로다.
    volume_ratio: float | None
    close: float
    # REQ-NLS-004 — sma50 은 10주선 값(없으면 null), sma200 은 40주선 값(없으면 null).
    sma50: float | None
    sma200: float | None
    # M6 신설 (spec.md §12.3, AC-SAG-041) — 종목 목록 3열 확장.
    chg_1w: float | None = None
    chg_3m: float | None = None
    # 섹터 내 시총 상한 재배분 가중치(INV-CAP-1) — daily DB 부재 시 None.
    weight_in_sector: float | None = None
    trading_value: float | None = None
    near_52w_high: bool | None = None
    # SPEC-VALUE-LEADERS-001 — 종목 거래대금 지표(design.md §3). 서비스가 응답
    # 생성 뒤 채운다. U(m) 밖 종목의 비중·순위는 not_in_group_universe 결측이다.
    avg_tv_5d: MetricValueModel = Field(default_factory=MetricValueModel)
    avg_tv_60d: MetricValueModel = Field(default_factory=MetricValueModel)
    tv_share_in_group: MetricValueModel = Field(default_factory=MetricValueModel)
    tv_rank_in_group: int | None = None
    is_tv_leader: bool | None = None
    ud_tv_ratio: MetricValueModel = Field(default_factory=MetricValueModel)
    # SPEC-PRICE-BADGES-001 — 가격 구조 배지(D1·D3·D8). 전부 optional이고 기본값이
    # 있어 기존 클라이언트·기존 테스트가 그대로 동작한다(REQ-PBG-016).
    stage_basis: StageBasisModel | None = None
    weekly30: Weekly30Model | None = None
    overheat: OverheatModel | None = None
    # SPEC-SECTOR-EXPLORE-001 REQ-SEX-011 — 52주 최고 종가(MAX52) 대비 낙폭(%).
    # (Close ÷ MAX52 − 1) × 100, 소수 둘째 자리 반올림. Close·MAX52 결측(52봉 미만)
    # 또는 MAX52 비양수면 None. MAX52는 주봉 종가의 52봉 이동 최댓값이라 값은 0 이하.
    dd_52w_pct: float | None = None
    # SPEC-NEW-LISTING-GAP-001 REQ-NLG-005 — RS 등급 행이 없는 종목의 결측 사유
    # 3분류(halted / insufficient_history / excluded). RS 등급이 있으면 None(기본값).
    # rs_12m 은 0.0 유지(REQ-NLG-006) — 사유는 이 선택 필드로만 전달한다.
    rs_missing_reason: Literal["halted", "insufficient_history", "excluded"] | None = None
    # SPEC-WEAK-BASE-LISTS-001 REQ-WBL-001 — 약세·베이스 판정·근거(3상태). 선택
    # 필드로, 서비스가 응답 생성 뒤 채운다. None(기본값)이면 기존 클라이언트는
    # 기존과 같게 동작한다.
    weak_base: WeakBaseModel | None = None
    # SPEC-NEW-LISTING-STAGE-001 REQ-NLS-003 — Stage 미분류 사유(주봉 이력 부족).
    # 분류 불가 종목은 "insufficient_history", 분류된 종목은 None(기본값).
    # 값 집합은 후속 확장(예: 거래정지)을 위해 Literal 로 둔다.
    stage_missing_reason: Literal["insufficient_history"] | None = None
    # t52 — volume_ratio 결측 사유(주봉 이력 부족 — 10주 평균 거래량 미산출).
    # stage_missing_reason 과 같은 단일 코드 집합이고, 값이 있으면 None(기본값).
    volume_ratio_missing_reason: Literal["insufficient_history"] | None = None


# Keep backward-compatible alias
Stage2Candidate = StageStock


class StageOverviewResponse(EnvelopeMixin, W1DefinitionMixin):
    """Response for GET /api/stage/overview."""

    distribution: StageDistribution
    by_sector: list[SectorStageBreakdown]
    stage2_candidates: list[StageStock]
    all_stocks: list[StageStock] = []
    # SPEC-STAGE-MA-001 REQ-S30-002 — 응답이 사용한 분류 기준 이동평균 기간(30|40).
    # 기본 40은 이 SPEC 이전과 같은 분류 기준이다(REQ-S30-003).
    stage_ma: int = 40
    # SPEC-VALUE-LEADERS-001 — 응답 메타(REQ-VLD-016). EnvelopeMixin 이 아니라
    # 응답 모델에 직접 둔다(기존 봉투 키 집합 검사 불변).
    tv_thresholds: dict[str, float] | None = None
    tv_windows: dict[str, Any] | None = None
    # SPEC-PRICE-BADGES-001 — 과열 임계값 메타(REQ-PBG-012). 프론트는 배지 경계를
    # 이 값으로만 안다(프론트 자체 리터럴 금지).
    pbg_thresholds: dict[str, float] | None = None
    # SPEC-WEAK-BASE-LISTS-001 REQ-WBL-008 — 약세·베이스 임계값 메타(85·60·−20·30·5·
    # 섹터 방향 경계 1.0 + leader_floor 복사). 서버 상수 한 곳에서 내려오고 프론트는
    # 이 메타로만 임계값을 안다(하드코딩 금지).
    weak_base_thresholds: dict[str, float] | None = None
