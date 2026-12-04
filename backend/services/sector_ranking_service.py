# coding: utf-8
"""Sector ranking service: wraps sector_metrics for API response."""

from __future__ import annotations

import logging

from my_chart.analysis.aggregate_types import WEIGHT_CAP, MetricValue, SectorAggregate
from my_chart.analysis.sector_metrics import (
    build_shared_inputs,
    compute_group_universe,
    compute_sector_aggregates,
)
from my_chart.analysis.weekly_grid import (
    _get_latest_valid_date,
    anchor,
    compute_weekly_grid,
)
from backend.schemas.envelope import envelope_fields
from backend.schemas.sector import (
    SectorExcessReturns,
    SectorRankItem,
    SectorRankingResponse,
    SectorReturns,
)

logger = logging.getLogger(__name__)

# SPEC-DATA-FRESHNESS-001 (D2=label) — 섹터 단위 1W의 식별자·라벨. 종목 단위
# (trading_days_5)와 다른 라벨로 구분한다(REQ-DFR-012). 값·규칙(anchor(t,7))은
# sector_metrics 의 기존 것을 그대로 쓴다.
SECTOR_W1_DEFINITION_ID = "anchor_7d"
SECTOR_W1_LABEL = "섹터 1W(7일 기준)"


def _get_latest_date(db_path: str, as_of: str | None = None) -> str | None:
    """정규 주간 격자 기반 최신 기준일 (SPEC-SECTOR-GRID-001 REQ-SGR-005 공유 헬퍼 경유)."""
    return _get_latest_valid_date(db_path, as_of)


def _pct_or_zero(m: MetricValue) -> float:
    """비율형 지표 — 스키마가 non-null(float)이라 결측이면 레거시와 같이 0.0 으로 둔다."""
    return round(m.value, 2) if m.value is not None else 0.0


def _apply_group_metrics(item, g) -> None:
    """그룹 지표 1건을 섹터 표 두 표면(SectorRankItem·SectorAggregateModel)에 나른다.
    값은 같게 — AC-VLD-004d 가 두 표면 일치를 검사한다. 원시 값(무반올림)을 넣는다 —
    AC-VLD-012a 의 비중 합 100%(허용 오차 1e-9)이 반올림으로 깨지지 않게 한다."""
    from backend.schemas.envelope import tv_metric_model, tv_str_metric_model

    item.tv_leader_name = tv_str_metric_model(g.leader)
    item.tv_top1_share = tv_metric_model(g.top1_share)
    item.tv_concentrated = g.concentrated
    item.tv_single_member = g.single_member
    item.tv_breadth_5d = tv_metric_model(g.breadth)
    item.tv_multiple_5d_60d = tv_metric_model(g.multiple)
    item.group_action = g.action
    item.tv_share_change_1w = tv_metric_model(g.share_change)


def _apply_tv_fields(response, *, weekly_db_path: str, daily_db_path: str | None,
                     date: str, market: str, group_level: str = "major") -> None:
    """거래대금 지표를 응답 두 표면에 배선한다(SPEC-VALUE-LEADERS-001 M5).

    계산 예외는 잡아 기존 필드를 지킨다 — Close/Change 열이 없는 구형 픽스처의
    기존 회귀가 깨지지 않게 한다(인계 메모 §E.2 M5 참고). ``daily_db_path`` 가
    없으면 아예 계산하지 않는다(전부 기본 결측).

    ``group_level`` — 그룹 지표의 단위(REQ-SMG-006). ranking 응답의 ``group_by`` 를
    그대로 받아 종목 표와 같은 단위 스냅숏을 쓴다(AC-VLD-004d 일치).
    """
    if not daily_db_path:
        return
    try:
        from my_chart.analysis import trading_value_metrics as tvm

        snapshot = tvm.compute_tv_snapshot(
            weekly_db_path, daily_db_path, date, market=market, group_level=group_level)
        for item in response.sectors:
            g = snapshot.group_metrics.get(item.name)
            if g is not None:
                _apply_group_metrics(item, g)
        for model in response.data:
            g = snapshot.group_metrics.get(model.name)
            if g is not None:
                _apply_group_metrics(model, g)
        # SPEC-SECTOR-SMALL-GROUPS-001 (REQ-SSG-001) — AG-5(insufficient_members)로
        # 빠진 작은 그룹에도 같은 스냅숏의 그룹 지표를 싣는다. 값 규칙은 data[] 항목과
        # 같은 _apply_group_metrics 이고 스냅숏을 다시 계산하지 않는다(AC-SSG-003).
        # 응답 모델의 exclude=True 보조 필드에만 담아 두고, JSON 주입은 라우터(minor
        # 응답 전용) 소관이다 — 기본 응답 키 집합은 불변(REQ-SSG-002).
        for ex_item in response.excluded:
            if ex_item.reason != "insufficient_members":
                continue  # REQ-SSG-012 — 새 키의 의미는 "AG-5 작은 그룹"에 한정한다
            g = snapshot.group_metrics.get(ex_item.sector)
            if g is None:
                continue  # REQ-SSG-006 — 스냅숏에 없는 그룹(no_members 등)은 그대로 둔다
            _apply_group_metrics(ex_item, g)
        response.tv_thresholds, response.tv_windows = tvm.tv_response_meta(snapshot)
    except Exception as exc:
        logger.warning(
            "섹터 표 거래대금 지표 계산을 건너뛴다 — %s: %s", type(exc).__name__, exc)


def _rank_item(a: SectorAggregate) -> SectorRankItem:
    """순위가 매겨진 집계 1건 → 하위 호환 ``SectorRankItem``(반올림은 직렬화 시점 1회).

    ``rank`` 가 있는 섹터는 ``_rank_sectors`` 가 3기간 초과수익률 전부 non-null 일 때만
    순위를 주므로 ``returns``/``excess_returns`` 값이 반드시 있다(초과 = 섹터 − 벤치마크).
    """
    def _r(d: dict[str, MetricValue], p: str) -> float:
        return round(d[p].value, 4)

    return SectorRankItem(
        name=a.name,
        stock_count=a.member_count,
        returns=SectorReturns(
            w1=_r(a.returns, "1w"), m1=_r(a.returns, "1m"), m3=_r(a.returns, "3m")),
        excess_returns=SectorExcessReturns(
            w1=_r(a.excess_returns, "1w"), m1=_r(a.excess_returns, "1m"),
            m3=_r(a.excess_returns, "3m")),
        rs_avg=_pct_or_zero(a.rs_avg),
        rs_med=round(a.rs_med.value, 2) if a.rs_med.value is not None else None,
        rs_top_pct=_pct_or_zero(a.rs_top_pct),
        # SPEC-WEAK-BASE-LISTS-001 REQ-WBL-011 — 섹터 RS 1개월(중앙값 2·방향·이유).
        # 기존 rs_med 의 관례(맨 float | None, 래핑 없음)를 따른다.
        rs_1m_med=round(a.rs_1m_med.value, 2) if a.rs_1m_med.value is not None else None,
        rs_1m_med_prev=(
            round(a.rs_1m_med_prev.value, 2)
            if a.rs_1m_med_prev.value is not None else None),
        rs_1m_dir=a.rs_1m_dir,
        rs_1m_reason=a.rs_1m_reason,
        nh_pct=_pct_or_zero(a.nh_pct),
        stage2_pct=_pct_or_zero(a.stage2_pct),
        composite_score=round(a.composite_score.value, 2),
        rank=a.rank,
        # 스키마 int — 기준일에 순위가 없던 섹터(None)는 레거시와 같이 0 으로 둔다.
        # 신규 진입 구분이 필요한 소비자는 data[].rank_change(null 허용)를 읽는다.
        rank_change=a.rank_change if a.rank_change is not None else 0,
    )


def get_sector_ranking(
    weekly_db_path: str,
    daily_db_path: str | None = None,
    as_of: str | None = None,
    market: str = "all",
    period: str | None = None,
    group_by: str = "major",
) -> SectorRankingResponse:
    """Compute sector rankings and return API response.

    Args:
        weekly_db_path: Full path to weekly SQLite database file.
        daily_db_path: 일봉 DB 경로(``stock_meta.market_cap`` — 시총가중 집계 입력).
            M2 부터 소비한다. ``None`` 이면 시총이 결측으로 취급된다.
        as_of: 기준일(ISO ``YYYY-MM-DD``). ``None`` 이면 구현 기본값. 게이팅 테스트는
            §8.4 규약 8 에 따라 **명시 인자**로 고정한다.
        market: ``all`` / ``kospi`` / ``kosdaq`` — M6 신설(AC-SAG-039). 집계 시점
            필터이므로 ``member_count`` 자체가 달라진다.
        period: ``1w``/``1m``/``3m`` — M6-gap G22(AC-SAG-021). ``data[]`` 의 ``rank``
            가 이 기간의 초과수익률 단독 기준으로 재배정된다. ``None`` 이면 종전과
            동일하게 composite 기준이다. 하위 호환 표면 ``sectors[]`` 는 이 인자의
            영향을 받지 않는다(항상 composite 순위) — AC-SAG-036 이 그 표면은 3기간
            전부를 항상 반환하도록 요구한다.
        group_by: 그룹 단위(``"major"``|``"minor"``, 기본 ``"major"`` —
            SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-001). 모든 그룹 단위 값(수익률·순위·
            RS 1M·거래대금 대장·쏠림)이 이 단위의 그룹 키로 계산된다. 기본값은 종전과
            같은 대분류 응답(키·값 불변). 응답에 단위 echo·``parent_major`` 를 얹는
            것은 라우터 소관(design.md §2.2.1 — 기본 응답 모델은 필드를 새로 선언하지
            않는다).

    Returns:
        SectorRankingResponse with sectors ordered by rank.
    """
    group_level = group_by or "major"
    date = _get_latest_date(weekly_db_path, as_of)
    if not date:
        logger.warning("No date found in weekly DB: %s", weekly_db_path)
        return SectorRankingResponse(
            date="", sectors=[], **envelope_fields(market_filter=market))

    # @MX:NOTE: [AUTO] sectors[] 원천 = data[] 와 같은 `compute_sector_aggregates(period=None)`
    #   (ALL_CAPPED 벤치마크 초과수익률 + 순위 백분위 composite, AG-8). 종전에는 레거시 순위
    #   함수(min-max 정규화 · KOSPI 지수 행 초과수익률, 제거됨)를 타서, 프론트 섹터 표 한 행에
    #   data[] 순위와 레거시 초과수익률이 섞였다(라이브 1M 방송미디어 +23.84 vs +15.53).
    #   순위 제외 섹터(rank None — AG-5 · 초과수익률 결측)는 sectors[] 에서도 빠진다(Bump·알림과 동일).
    #   period 지정 시 data[] 는 기간 순위, sectors[] 는 composite 순위 — 같은 기준일을 두 번
    #   집계하므로 날짜 무관 입력(유효 유니버스 등)은 한 번만 만들어 공유한다.
    #   group_level 은 공유 입력·집계 세 호출·U(m)·거래대금 스냅숏에 같은 값으로 전달된다
    #   (REQ-SMG-002 — 공유 입력도 단위를 받는다).
    if period is None:
        agg = compute_sector_aggregates(
            weekly_db_path, date, daily_db_path=daily_db_path, market=market, as_of=as_of,
            group_level=group_level)
        composite = agg
    else:
        shared = build_shared_inputs(
            weekly_db_path, daily_db_path, as_of or date, group_level=group_level)
        agg = compute_sector_aggregates(
            weekly_db_path, date, daily_db_path=daily_db_path, market=market, as_of=as_of,
            period=period, shared=shared, group_level=group_level)
        composite = compute_sector_aggregates(
            weekly_db_path, date, daily_db_path=daily_db_path, market=market, as_of=as_of,
            period=None, shared=shared, group_level=group_level)

    # SPEC-WEAK-BASE-LISTS-001 REQ-WBL-011 — 섹터 RS 1개월 중앙값·방향(선택 필드).
    # 기준일 값이라 period 지정 여부와 같은 값을 둔다(AC-WBL-009). 새 주봉 질의는
    # collect_sector_rs_1m 의 두 날짜 일괄 1회뿐이다(섹터 수·종목 수와 무관).
    # 소속 종목 집합은 기존 순위와 같은 규칙(compute_group_universe, market 필터).
    try:
        from my_chart.analysis.sector_metrics import apply_sector_rs_1m
        from my_chart.analysis.weak_base import collect_sector_rs_1m

        rs1m = collect_sector_rs_1m(weekly_db_path, date)
        members_by_sector = compute_group_universe(
            weekly_db_path, date, daily_db_path=daily_db_path, market=market,
            group_level=group_level)
        for target in (agg.aggregates, composite.aggregates):
            apply_sector_rs_1m(
                target, members_by_sector, rs1m["rs_1m_now"], rs1m["rs_1m_prev"])
    except Exception as exc:
        logger.warning(
            "섹터 RS 1개월 방향 계산을 건너뛴다 — %s: %s", type(exc).__name__, exc)

    # 기존 응답 키(하위 호환, plan.md §1 D4) — 프론트엔드가 읽던 형태 그대로 유지한다.
    ranked = sorted((a for a in composite.aggregates if a.rank is not None),
                    key=lambda a: a.rank)
    sector_items = [_rank_item(a) for a in ranked]

    grid = compute_weekly_grid(weekly_db_path, as_of)
    partial = grid.latest.is_partial_week if grid.latest is not None else None

    # REQ-DFR-012 (D2=label) — 섹터 1W 구간. 시작일은 sector_metrics 와 같은
    # anchor(t,7) 규칙의 앵커 날짜(공개 anchor() 로 같은 격자에서 재계산 — 테스트도
    # 같은 방식으로 독립 비교한다), 종료일은 기준일이다. 값 자체는 바꾸지 않는다.
    _w1_anchor = anchor(grid, date, 7)

    response = SectorRankingResponse(
        date=date,
        sectors=sector_items,
        **envelope_fields(
            as_of_date=date,
            as_of_is_partial_week=partial,
            return_window_days=agg.return_window_days,
            market_filter=market,
            weight_cap=WEIGHT_CAP,
            benchmark=agg.benchmark,
            data=agg.aggregates,
            excluded=agg.excluded,
            warnings=agg.warnings,
            baseline_date=agg.baseline_date,
        ),
        w1_definition_id=SECTOR_W1_DEFINITION_ID,
        w1_label=SECTOR_W1_LABEL,
        w1_window_start=_w1_anchor.date if _w1_anchor is not None else None,
        w1_window_end=date,
    )
    _apply_tv_fields(
        response, weekly_db_path=weekly_db_path, daily_db_path=daily_db_path,
        date=date, market=market, group_level=group_level)
    return response


# @MX:NOTE: [AUTO] minor 응답 전용 parent_major 공급 — SPEC-SECTOR-MINOR-GROUPS-001
#   REQ-SMG-004(design.md §2.2.1). get_sector_ranking 의 반환형은 바꾸지 않는다(기존
#   시험 7개 파일이 호출) — 라우터가 group_by=minor 일 때만 이 지도로 dict에 얹는다.
# @MX:REASON: 중분류↔대분류는 N:1(research §1 "여러 대분류에 걸친 중분류 0개")이므로
#   1:1 지도가 안전하다. 산업명(중) 빈 값 행은 유사 그룹 "기타"의 원천이라 대분류가
#   유일하지 않다 — 지도에서 뺀다(라우터가 parent_major=None 으로 채운다).
def get_group_parent_map(level: str = "minor") -> dict[str, str]:
    """레지스트리에서 ``{중분류: 대분류}`` 지도를 만들어 돌려준다(읽기 전용).

    ``level="minor"`` 전용(대분류 모드는 이 지도를 쓰지 않는다). 모듈 캐시 레지스트리
    (``registry_path=None``)을 읽고, 산업명(중)이 빈 종목(= "기타" 유사 그룹 원천)은
    지도에서 제외한다 — 그 그룹에는 유일한 대분류가 없다.
    """
    from my_chart.registry import get_sector_registry

    parent: dict[str, str] = {}
    for _, row in get_sector_registry().iterrows():
        minor = str(row.get("산업명(중)") or "")
        if not minor:
            continue
        major = str(row.get("산업명(대)") or "")
        known = parent.get(minor)
        if known is not None and known != major:
            logger.warning(
                "중분류 %r 이 여러 대분류(%s, %s)에 걸친다 — 첫 값을 유지한다",
                minor, known, major)
            continue
        parent[minor] = major
    return parent
