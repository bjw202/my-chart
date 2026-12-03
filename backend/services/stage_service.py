"""Stage classification service: compute stage distribution and screening."""

from __future__ import annotations

import logging
import sqlite3
from typing import Literal

from my_chart.analysis import price_badges as pb
from my_chart.analysis.aggregate_types import WEIGHT_CAP
from my_chart.analysis.period_returns import (
    DEFINITION_ID as W1_DEFINITION_ID,
    LABEL as W1_LABEL,
    TradingDays5Result,
    compute_trading_days_5,
)
from my_chart.analysis.sector_metrics import compute_trading_value_by_period
from my_chart.analysis.stage_classifier import (
    _load_stocks_for_classification,
    classify_stage_or_none,
    screen_stage2_entry,
)
from my_chart.analysis.universe import ETC_SECTOR
from my_chart.analysis.weekly_grid import _get_latest_valid_date, anchor, compute_weekly_grid
from my_chart.analysis.weighting import capped_weights_detail
from my_chart.registry import get_sector_registry
from backend.schemas.stage import (
    OverheatModel,
    SectorStageBreakdown,
    StageBasisModel,
    StageStock,
    StageDistribution,
    StageOverviewResponse,
    Weekly30Model,
)

logger = logging.getLogger(__name__)

# AC-SAG-041 근접 신고가 판정 — sector_metrics._NH_THRESHOLD 와 동일 관용(2% 이내).
_NEAR_52W_THRESHOLD = 0.02


def _get_latest_date(db_path: str) -> str | None:
    """정규 주간 격자 기반 최신 기준일 (SPEC-SECTOR-GRID-001 REQ-SGR-005 공유 헬퍼 경유)."""
    return _get_latest_valid_date(db_path)


def _market_matches(market: str | None, market_key: str) -> bool:
    if market_key in ("", "all"):
        return True
    return str(market or "").strip().upper() == market_key.upper()


def _pct(decimal_value: float | None) -> float | None:
    """decimal → % 변환(chg_1m 과 동일 관용). None 은 결측으로 보존."""
    return round(decimal_value * 100, 2) if decimal_value is not None else None


def _round_or_none(value: float | None) -> float | None:
    """RS 등급 반올림(rs_12m 과 같은 소수 2자리). None 은 결측으로 보존(REQ-RSR-012)."""
    return round(float(value), 2) if value is not None else None


def _fill_stock_tv(
    stock, snapshot, tvm,
) -> None:
    """종목 1건에 거래대금 지표를 채운다(SPEC-VALUE-LEADERS-001 M5).

    U(m) 구성원이면 per_stock 지도의 비중·순위·대장 표지를, 아니면
    ``not_in_group_universe`` 결측을 쓴다(AC-VLD-004d·E15). 기준일 일봉 행이
    없는 종목의 종목 단위 지표는 ``insufficient_history`` 결측이다.
    """
    sm = snapshot.stock_metrics.get(stock.name)
    if sm is not None:
        stock.avg_tv_5d = tvm.tv_metric_model(sm.avg5)
        stock.avg_tv_60d = tvm.tv_metric_model(sm.avg60)
        stock.ud_tv_ratio = tvm.tv_metric_model(sm.ud_ratio)
    else:
        missing = tvm.TvMetric(reason=tvm.REASON_INSUFFICIENT_HISTORY)
        stock.avg_tv_5d = tvm.tv_metric_model(missing)
        stock.avg_tv_60d = tvm.tv_metric_model(missing)
        stock.ud_tv_ratio = tvm.tv_metric_model(missing)
    entry = snapshot.per_stock.get(stock.name)
    if entry is None:
        stock.tv_share_in_group = tvm.tv_metric_model(
            tvm.TvMetric(reason=tvm.REASON_NOT_IN_GROUP_UNIVERSE))
        stock.tv_rank_in_group = None
        stock.is_tv_leader = None
    else:
        share, rank, leader = entry
        stock.tv_share_in_group = tvm.tv_metric_model(share)
        stock.tv_rank_in_group = rank
        stock.is_tv_leader = leader


def _apply_tv_fields(response, *, weekly_db_path: str, daily_db_path: str | None,
                     date: str, market: str, group_level: str = "major") -> None:
    """종목 표 전체에 거래대금 지표를 배선한다. 섹터 표와 같은 U(m) 스냅숏을
    쓰므로 대장 표지가 섹터 표와 일치한다(design.md §2 방안 1, AC-VLD-004d).
    계산 예외는 잡아 기존 필드를 지킨다.

    ``group_level`` — U(m) 그룹 키 단위(REQ-SMG-006). 라우터의 ``group_by`` 를
    그대로 받는다(랭킹과 같은 단위 스냅숏 — AC-SMG-007). ``by_sector``·
    ``sector_major``·``weight_in_sector`` 는 이 인자와 무관하게 대분류로 남는다.
    """
    if not daily_db_path:
        return
    try:
        from my_chart.analysis import trading_value_metrics as tvm

        snapshot = tvm.compute_tv_snapshot(
            weekly_db_path, daily_db_path, date, market=market or "all",
            group_level=group_level)
        for stock in [*response.stage2_candidates, *response.all_stocks]:
            _fill_stock_tv(stock, snapshot, tvm)
        response.tv_thresholds, response.tv_windows = tvm.tv_response_meta(snapshot)
    except Exception as exc:
        logger.warning(
            "종목 표 거래대금 지표 계산을 건너뛴다 — %s: %s", type(exc).__name__, exc)


def _apply_price_badge_fields(
    response, stock_rows: list[dict], *, weekly_db_path: str,
    daily_db_path: str | None, date: str, ma_weeks: int = 40,
) -> None:
    """종목 표 전체에 가격 구조 배지를 배선한다(SPEC-PRICE-BADGES-001 M4).

    ``_apply_tv_fields`` 와 같은 패턴 — 계산 예외는 잡아 기존 필드를 지키고 새
    필드는 이유 코드 결측으로 채운다(REQ-PBG-015). 조회는 price_badges 엔진의
    날짜 단위 일괄(주봉 ≤2·일봉 ≤1)이며 종목별 조회는 없다. ``stock_rows`` 는
    분류 입력에 쓴 같은 raw 행(시장 필터 전)으로, 후보·전체 목록 두 표면을 한 번에
    커버한다. SPEC-STAGE-MA-001 REQ-S30-009 (D6) — 30주 응답의 ``stage_basis`` 는
    SMA30 기준이며 결측 배지도 같은 ``ma_weeks`` 를 알린다.
    """
    response.pbg_thresholds = pb.pbg_thresholds()
    try:
        # chg_3m 은 응답이 이미 계산한 같은 값을 재사용한다(REQ-PBG-010).
        chg_3m_by_name = {
            s.name: s.chg_3m for s in [*response.stage2_candidates, *response.all_stocks]
        }
        grid_dates = list(compute_weekly_grid(weekly_db_path, date).dates)
        badges = pb.compute_price_badges(
            stock_rows, weekly_db_path, grid_dates, date, daily_db_path,
            chg_3m_by_name=chg_3m_by_name, ma_weeks=ma_weeks,
        )
        for stock in [*response.stage2_candidates, *response.all_stocks]:
            bundle = badges.get(stock.name) or pb.missing_badges(
                pb.REASON_CALC_UNAVAILABLE, ma_weeks=ma_weeks)
            stock.stage_basis = StageBasisModel(**bundle["stage_basis"])
            stock.weekly30 = Weekly30Model(**bundle["weekly30"])
            stock.overheat = OverheatModel(**bundle["overheat"])
    except Exception as exc:
        logger.warning(
            "가격 구조 배지 계산을 건너뛴다 — %s: %s", type(exc).__name__, exc)
        for stock in [*response.stage2_candidates, *response.all_stocks]:
            bundle = pb.missing_badges(pb.REASON_CALC_UNAVAILABLE, ma_weeks=ma_weeks)
            stock.stage_basis = StageBasisModel(**bundle["stage_basis"])
            stock.weekly30 = Weekly30Model(**bundle["weekly30"])
            stock.overheat = OverheatModel(**bundle["overheat"])


def _load_extended_weekly_fields(
    weekly_db_path: str, date: str, daily_db_path: str | None = None,
) -> dict[str, dict]:
    """CHG_1W / CHG_3M / MAX52 / trading_value 보조 필드 — AC-SAG-041 3열 확장.

    `_load_stocks_for_classification`(stage_classifier.py) 는 이 SPEC 범위 밖의
    다른 호출자와 공유하므로 건드리지 않고, 이 서비스에서 필요한 보조 컬럼만
    별도 쿼리로 읽는다(scope discipline).

    M6-gap G21 — ``trading_value`` 는 M5 가 확정한 정규 원천(daily
    ``VolumeWon``, ``compute_trading_value_by_period``, 1W 창)으로 계산한다.
    ``daily_db_path`` 가 없으면(호출자가 넘기지 않음) 결측(``None``)으로
    보존한다 — weekly ``Close×Volume`` 근사로 조용히 대체하지 않는다.
    """
    conn = sqlite3.connect(weekly_db_path, check_same_thread=False)
    try:
        # SPEC-NEW-LISTING-GAP-001 REQ-NLG-004 — 사유 판정에 쓸 Volume·RS_12M
        # 원시값을 더해 읽는다. 최소 열 픽스처(기존 시험)는 두 열이 없으므로
        # meta_service 의 sma5_select 선례처럼 열 존재를 확인해 조건부로 읽는다.
        price_cols = {r[1] for r in conn.execute("PRAGMA table_info(stock_prices)").fetchall()}
        volume_select = ", Volume" if "Volume" in price_cols else ""
        rs12m_select = ", RS_12M" if "RS_12M" in price_cols else ""
        rows = conn.execute(
            f"""SELECT Name, CHG_1W, CHG_3M, Close, MAX52{volume_select}{rs12m_select}
               FROM stock_prices WHERE Date = ?""",
            (date,),
        ).fetchall()
    finally:
        conn.close()

    tv_by_name: dict[str, float] = {}
    if daily_db_path:
        grid = compute_weekly_grid(weekly_db_path, date)
        anchor_bar = anchor(grid, date, 7)
        anchor_date = anchor_bar.date if anchor_bar is not None else None
        tv_by_period = compute_trading_value_by_period(
            daily_db_path, {"1w": anchor_date}, date)
        tv_by_name = tv_by_period.get("1w", {})

    # REQ-NLG-004 — 열이 있는 픽스처에서만 확장 키를 둔다(키 부재 = 열 부재 신호).
    has_volume_col = "Volume" in price_cols
    has_rs12m_col = "RS_12M" in price_cols
    out: dict[str, dict] = {}
    for row in rows:
        name, chg_1w, chg_3m, close, max52 = row[0], row[1], row[2], row[3], row[4]
        volume = row[5] if has_volume_col else None
        rs_12m_raw = row[5 + (1 if has_volume_col else 0)] if has_rs12m_col else None
        near_52w_high = None
        if close is not None and max52 is not None and float(max52) > 0:
            near_52w_high = float(close) >= float(max52) * (1 - _NEAR_52W_THRESHOLD)
        # SPEC-SECTOR-EXPLORE-001 REQ-SEX-011 — 52주 최고 종가(MAX52) 대비 낙폭(%).
        # 분류가 읽는 같은 주봉 행에서 계산한다. Close·MAX52 결측 또는 MAX52 비양수면 None.
        dd_52w_pct = None
        if close is not None and max52 is not None and float(max52) > 0:
            dd_52w_pct = round((float(close) / float(max52) - 1) * 100, 2)
        entry = {
            "chg_1w": chg_1w, "chg_3m": chg_3m,
            "trading_value": tv_by_name.get(name),
            "near_52w_high": near_52w_high,
            "dd_52w_pct": dd_52w_pct,
        }
        if has_volume_col:
            entry["volume"] = volume
        if has_rs12m_col:
            entry["rs_12m_raw"] = rs_12m_raw
        out[name] = entry
    return out


def _weight_in_sector_map(
    daily_db_path: str, sector_map: dict[str, str], names: set[str],
) -> dict[str, float]:
    """섹터별 시총 상한 재배분 가중치(AC-SAG-041, INV-CAP-1) — 종목별 flat map.

    `weighting.capped_weights_detail` 을 섹터별로 호출해 재사용한다(같은 산식을
    두 번 구현하지 않는다 — INV-CAP-1 재발 방지).
    """
    conn = sqlite3.connect(daily_db_path, check_same_thread=False)
    try:
        rows = conn.execute(
            "SELECT name, market_cap FROM stock_meta WHERE market_cap IS NOT NULL"
        ).fetchall()
    finally:
        conn.close()
    caps_by_sector: dict[str, dict[str, float]] = {}
    for name, cap in rows:
        if name not in names or cap is None or float(cap) <= 0:
            continue
        sector = sector_map.get(name)
        if sector is None:
            continue
        caps_by_sector.setdefault(sector, {})[name] = float(cap)

    out: dict[str, float] = {}
    for _sector, caps in caps_by_sector.items():
        weights = capped_weights_detail(caps, cap=WEIGHT_CAP).weights
        out.update(weights)
    return out


def get_stage_overview(
    weekly_db_path: str, daily_db_path: str | None = None, market: str = "all",
    group_by: str = "major", stage_ma: int = 40,
) -> StageOverviewResponse:
    """Compute stage distribution and entry candidates.

    Args:
        weekly_db_path: Full path to weekly SQLite database file.
        daily_db_path: 일봉 DB 경로(``stock_meta.market_cap``) — M6 신설.
            ``weight_in_sector``(AC-SAG-041) 산출에 쓰인다. ``None`` 이면 그
            필드는 전 종목 ``None``으로 채워진다.
        market: ``all`` / ``kospi`` / ``kosdaq`` — M6 신설(AC-SAG-039).
        group_by: 그룹 단위(``"major"``|``"minor"``, 기본 ``"major"`` —
            SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-006). 종목별 ``tv_share_in_group``·
            ``tv_rank_in_group``·``is_tv_leader`` 만 이 단위를 따르고 ``by_sector``·
            ``sector_major``·``sector_minor``·``weight_in_sector`` 는 종전대로다.
            단위 echo를 응답에 얹는 것은 라우터 소관(design.md §2.2.1).
        stage_ma: 분류 기준 이동평균 기간(30|40, 기본 40 — SPEC-STAGE-MA-001
            REQ-S30-001). 30이면 SMA30·격자 16칸 기울기로 분류하고 ``distribution``·
            ``by_sector``·``all_stocks``·``stage2_candidates`` 가 모두 같은 기준을
            쓴다(REQ-S30-007). ``stage_basis``·``sma200`` 은 선택한 이동평균의
            값을 담고 ``stage_basis.ma_weeks`` 로 알린다(REQ-S30-009).

    Returns:
        StageOverviewResponse with distribution, by_sector, and candidates.
    """
    market_key = (market or "all").lower()
    date = _get_latest_date(weekly_db_path)
    if not date:
        logger.warning("No date found in weekly DB: %s", weekly_db_path)
        return StageOverviewResponse(
            distribution=StageDistribution(
                stage1=0, stage2=0, stage3=0, stage4=0, unclassified_count=0, total=0),
            by_sector=[],
            stage2_candidates=[],
            market_filter=market_key or "all",
            as_of_date=date,
        )

    # Build sector map from registry
    df_sector = get_sector_registry()
    sector_map: dict[str, str] = {}
    registry_market_of: dict[str, str] = {}
    for _, row in df_sector.iterrows():
        name = str(row["Name"])
        sector_map[name] = str(row.get("산업명(대)") or ETC_SECTOR)
        registry_market_of[name] = str(row.get("Market") or "")

    # AC-SAG-025/026/027 — REQ-SAG-023: SMA40/SMA10 결측 종목은 stage=None(분류 불가)
    # 으로 분류 카운트 분모에서 제외하고, distribution/by_sector 는 그 개수를
    # unclassified_count 로 별도 노출한다(0/Stage1 흡수 금지, §8.6 불변식).
    conn = sqlite3.connect(weekly_db_path, check_same_thread=False)
    try:
        if stage_ma == 30:
            # SPEC-STAGE-MA-001 — 30주 로더는 격자가 필요하다(16칸 기준 날짜).
            grid_dates = list(compute_weekly_grid(weekly_db_path, date).dates)
            raw_stocks = _load_stocks_for_classification(
                conn, date, ma_weeks=30, grid_dates=grid_dates)
        else:
            raw_stocks = _load_stocks_for_classification(conn, date)
    finally:
        conn.close()

    # M6 — market 파라미터(AC-SAG-039). 집계 시점 필터이므로 distribution 자체가
    # 달라진다.
    if market_key not in ("", "all"):
        raw_stocks = [
            s for s in raw_stocks
            if _market_matches(registry_market_of.get(s["Name"]), market_key)
        ]

    extended = _load_extended_weekly_fields(weekly_db_path, date, daily_db_path)
    # REQ-DFR-010 (D1=A) — 종목 표 1W는 trading_days_5 정의로 싣는다. 필드 이름은
    # 유지하고 값만 바뀐다. 주봉 저장 CHG_1W 는 남지만 어느 화면·필터도 읽지 않는다
    # (REQ-DFR-013, D3b=(i)). 일봉 DB가 없으면 결측이고 0으로 채우지 않는다.
    t5 = compute_trading_days_5(daily_db_path) if daily_db_path else TradingDays5Result()
    for _ext_name, _ext in extended.items():
        _ext["chg_1w"] = t5.returns.get(_ext_name)
    weight_map: dict[str, float] = {}
    if daily_db_path:
        names = {s["Name"] for s in raw_stocks}
        weight_map = _weight_in_sector_map(daily_db_path, sector_map, names)

    counts = {1: 0, 2: 0, 3: 0, 4: 0}
    unclassified = 0
    sector_stages: dict[str, dict[int, int]] = {}
    sector_unclassified: dict[str, int] = {}

    for stock in raw_stocks:
        sector = sector_map.get(stock["Name"], ETC_SECTOR)
        stage, _detail = classify_stage_or_none(stock)
        if stage is None:
            unclassified += 1
            sector_unclassified[sector] = sector_unclassified.get(sector, 0) + 1
            continue
        counts[stage] = counts.get(stage, 0) + 1
        if sector not in sector_stages:
            sector_stages[sector] = {1: 0, 2: 0, 3: 0, 4: 0}
        sector_stages[sector][stage] = sector_stages[sector].get(stage, 0) + 1

    total = sum(counts.values()) + unclassified
    distribution = StageDistribution(
        stage1=counts[1],
        stage2=counts[2],
        stage3=counts[3],
        stage4=counts[4],
        unclassified_count=unclassified,
        total=total,
    )

    # By sector breakdown
    all_sectors = sorted(set(sector_stages) | set(sector_unclassified))
    by_sector = []
    for sector in all_sectors:
        stages = sector_stages.get(sector, {})
        s_unclassified = sector_unclassified.get(sector, 0)
        s_total = sum(stages.values()) + s_unclassified
        by_sector.append(SectorStageBreakdown(
            sector=sector,
            stage1=stages.get(1, 0),
            stage2=stages.get(2, 0),
            stage3=stages.get(3, 0),
            stage4=stages.get(4, 0),
            unclassified_count=s_unclassified,
            total=s_total,
        ))

    # Stage 2 entry candidates — stage_ma=30 이면 골든크로스가 SMA10>SMA30 이 된다
    # (REQ-S30-008). distribution·by_sector·all_stocks 와 같은 기준(REQ-S30-007).
    candidates_raw = screen_stage2_entry(weekly_db_path, date, ma_weeks=stage_ma)
    if market_key not in ("", "all"):
        candidates_raw = [
            c for c in candidates_raw
            if _market_matches(registry_market_of.get(c["name"]), market_key)
        ]

    # Load additional info (code, market, etc.) from sector registry
    code_map: dict[str, str] = {}
    market_map: dict[str, str] = {}
    sector_minor_map: dict[str, str] = {}
    for _, row in df_sector.iterrows():
        name = str(row["Name"])
        code_map[name] = str(row.get("Code", "")).zfill(6)
        market_map[name] = str(row.get("Market", ""))
        sector_minor_map[name] = str(row.get("산업명(중)", "") or "")

    candidates = [
        StageStock(
            code=code_map.get(c["name"], ""),
            name=c["name"],
            market=market_map.get(c["name"], ""),
            sector_major=sector_map.get(c["name"], ""),
            sector_minor=sector_minor_map.get(c["name"], ""),
            stage=c["stage"],
            stage_detail=c.get("stage_detail", "Stage 2"),
            rs_12m=round(c["rs_12m"], 2),
            rs_1m=_round_or_none(c.get("rs_1m")),
            chg_1m=round(c["chg_1m"] * 100, 2),  # decimal → %
            chg_1w=_pct(extended.get(c["name"], {}).get("chg_1w")),
            chg_3m=_pct(extended.get(c["name"], {}).get("chg_3m")),
            volume_ratio=round(c["volume_ratio"], 2),
            close=round(c["close"], 2),
            sma50=round(c["sma50"], 2),
            sma200=round(c["sma200"], 2),
            weight_in_sector=weight_map.get(c["name"]),
            trading_value=extended.get(c["name"], {}).get("trading_value"),
            near_52w_high=extended.get(c["name"], {}).get("near_52w_high"),
            dd_52w_pct=extended.get(c["name"], {}).get("dd_52w_pct"),
            # SPEC-NEW-LISTING-GAP-001 REQ-NLG-007 — 후보는 RS 임계(RS>=70)를 넘어야
            # 하므로 같은 규칙으로 판정하면 항상 None 이다(AC-NLG-001 단언 대상).
            rs_missing_reason=None,
            # t52 — 후보는 거래량 급증 조건(volume_ratio ≥ 1.5)을 통과한 종목이므로
            # volume_ratio 결측이 없다. 사유는 항상 None 이다.
            volume_ratio_missing_reason=None,
        )
        for c in candidates_raw
    ]

    # Build all_stocks enriched with RS/price data. `raw_stocks` was already
    # loaded above for the distribution/by_sector pass — re-use it (avoids a
    # second identical query). SPEC-NEW-LISTING-STAGE-001 REQ-NLS-001 — 분류 불가
    # (SMA10·SMA40 NULL) 종목도 목록에 넣는다(REQ-NLS-002: Stage만 비운다 —
    # AC-SAG-026 의 완전 배제를 번복). stage2_candidates 는 분류를 전제하므로
    # 그대로다.
    all_stocks_list: list[StageStock] = []
    for stock in raw_stocks:
        stage_val, detail_val = classify_stage_or_none(stock)
        sname = stock["Name"]
        close = float(stock.get("Close", 0.0) or 0.0)
        # REQ-NLS-004 — 값이 없으면 None 이다(거짓 0 금지). sma50 은 10주선 값,
        # sma200 은 40주선 값. 이 매핑은 분류 여부와 무관하게 모든 행에 적용되며,
        # 2026-12-02 측정에서 분류된 종목 중 CHG_1M NULL 은 0건이라 분류된 종목의
        # 응답은 바뀌지 않는다.
        sma10_raw = stock.get("SMA10")
        sma50_val = float(sma10_raw) if sma10_raw is not None else None
        sma40_raw = stock.get("SMA40")
        sma200_val = float(sma40_raw) if sma40_raw is not None else None
        rs = float(stock.get("RS_12M_Rating", 0.0) or 0.0)
        chg_1m_raw = stock.get("CHG_1M")
        chg_1m_val = float(chg_1m_raw) if chg_1m_raw is not None else None
        vol = float(stock.get("Volume", 0.0) or 0.0)
        # t52 — 평균 거래량(10주선)이 없는 종목(NULL·0 이하)은 배수를 내보내지
        # 않는다. 분모 1.0 안전 분모 때문에 거래량 그 자체가 배수로 나오던 결함
        # (동원파츠·래블업 12-02)이고 sector_advanced AC-SAG-028 과 같은 규칙이다.
        # t59 — 거래정지(평균 0 이하 + 거래량 ≤ 0, NULL 포함)는 병합 전 표시인
        # 0.0·사유 없음으로 돌아간다. 재개 직후(거래량 > 0)는 t52 규칙대로 결측
        # 사유를 유지한다. 0.0 은 진입 후보 조건(≥1.5)을 자연히 미충족한다.
        raw_vol_sma = stock.get("VolumeSMA10")
        if raw_vol_sma is None:
            # 평균 자체가 없는 신규 상장은 거래량과 무관하게 결측 사유다
            # (2026-12-04 결정 — 리더 검토 46fa565 정정: NULL 은 항상 null 이다).
            vol_ratio: float | None = None
            vol_ratio_reason: Literal["insufficient_history"] | None = "insufficient_history"
        elif float(raw_vol_sma) <= 0:
            # 거래정지(평균 0 이하 + 거래량 ≤ 0, NULL 포함)는 병합 전 표시인
            # 0.0·사유 없음으로 돌아간다. 재개 직후(거래량 > 0)는 결측 사유를
            # 유지한다. 0.0 은 진입 후보 조건(≥1.5)을 자연히 미충족한다.
            halted = vol <= 0
            vol_ratio: float | None = 0.0 if halted else None
            vol_ratio_reason: Literal["insufficient_history"] | None = (
                None if halted else "insufficient_history"
            )
        else:
            vol_ratio = vol / float(raw_vol_sma)
            vol_ratio_reason = None
        ext = extended.get(sname, {})

        all_stocks_list.append(StageStock(
            code=code_map.get(sname, ""),
            name=sname,
            market=market_map.get(sname, ""),
            sector_major=sector_map.get(sname, ""),
            sector_minor=sector_minor_map.get(sname, ""),
            stage=stage_val,
            stage_detail=detail_val,
            rs_12m=round(rs, 2),
            rs_1m=_round_or_none(stock.get("RS_1M_Rating")),
            chg_1m=round(chg_1m_val * 100, 2) if chg_1m_val is not None else None,
            chg_1w=_pct(ext.get("chg_1w")),
            chg_3m=_pct(ext.get("chg_3m")),
            volume_ratio=round(vol_ratio, 2) if vol_ratio is not None else None,
            close=round(close, 2),
            sma50=round(sma50_val, 2) if sma50_val is not None else None,
            sma200=round(sma200_val, 2) if sma200_val is not None else None,
            weight_in_sector=weight_map.get(sname),
            trading_value=ext.get("trading_value"),
            near_52w_high=ext.get("near_52w_high"),
            dd_52w_pct=ext.get("dd_52w_pct"),
            # SPEC-NEW-LISTING-GAP-001 REQ-NLG-002·003 — RS 등급 행이 없는 종목의
            # 결측 사유. 등급이 있으면(0.0 이어도) None 이다.
            rs_missing_reason=_missing_reason(
                stock.get("RS_12M_Rating"),
                ext.get("volume"), "volume" in ext,
                ext.get("rs_12m_raw"), "rs_12m_raw" in ext,
            ),
            # SPEC-NEW-LISTING-STAGE-001 REQ-NLS-003 — Stage 미분류 사유(주봉 이력
            # 부족). 분류된 종목은 None 이다.
            stage_missing_reason=None if stage_val is not None else "insufficient_history",
            # t52 — volume_ratio 결측 사유(평균 거래량 10주선 미산출). 값이 있으면 None.
            volume_ratio_missing_reason=vol_ratio_reason,
        ))

    response = StageOverviewResponse(
        distribution=distribution,
        by_sector=by_sector,
        stage2_candidates=candidates,
        all_stocks=all_stocks_list,
        market_filter=market_key or "all",
        as_of_date=date,
        # REQ-DFR-009 — 응답 루트의 1W 정의·구간(추가 필드). 구간은 시장 거래일
        # 달력 기준 실제 종료일로, 주봉 as_of_date 와 다를 수 있다(REQ-DFR-011).
        w1_definition_id=W1_DEFINITION_ID,
        w1_label=W1_LABEL,
        w1_window_start=t5.window_start,
        w1_window_end=t5.window_end,
        # SPEC-STAGE-MA-001 REQ-S30-002 — 응답이 사용한 분류 기준(30|40).
        stage_ma=stage_ma,
    )
    _apply_tv_fields(
        response, weekly_db_path=weekly_db_path, daily_db_path=daily_db_path,
        date=date, market=market_key, group_level=group_by or "major")
    _apply_price_badge_fields(
        response, raw_stocks, weekly_db_path=weekly_db_path,
        daily_db_path=daily_db_path, date=date, ma_weeks=stage_ma)
    _apply_weak_base_fields(response, weekly_db_path=weekly_db_path)
    return response


def _missing_reason(
    rs_rating: float | None,
    volume: float | None,
    has_volume_col: bool,
    rs_12m_raw: float | None,
    has_rs_12m_col: bool,
) -> str | None:
    """RS 등급 행이 없는 종목의 결측 사유 3분류(SPEC-NEW-LISTING-GAP-001 REQ-NLG-003).

    판정 순서(한 종목에 정확히 하나): (1) ``Volume == 0`` → ``halted`` (거래정지),
    (2) ``RS_12M`` 원시값 NULL → ``insufficient_history`` (이력 부족), (3) 그 밖의
    RS 행 없는 종목 → ``excluded`` (순위 분모 제외 — 우선주·스팩·``1+RS<=0`` 행·
    원시 열 NULL 등 ``weekly.py`` ``_filter_rs_universe`` 가 빼는 나머지 전부).

    REQ-NLG-002 — RS 등급이 있으면(값이 0.0 이어도) ``None`` 이다. NULL(행 없음)과
    0.0(행 있음)을 구별한다.

    REQ-NLG-004 — 최소 열 픽스처를 위한 열 부재 분기: ``Volume`` 열이 없으면
    ``halted`` 를, ``RS_12M`` 열이 없으면 ``insufficient_history`` 를 내지 않고,
    남는 결측은 ``excluded`` 로 떨어진다.
    """
    if rs_rating is not None:
        return None
    if has_volume_col and volume is not None and float(volume) == 0:
        return "halted"
    if has_rs_12m_col and rs_12m_raw is None:
        return "insufficient_history"
    return "excluded"


def _apply_weak_base_fields(response, weekly_db_path: str) -> None:
    """SPEC-WEAK-BASE-LISTS-001 — 종목별 ``weak_base`` 판정·근거를 배선한다(M2).

    REQ-WBL-002 — 판정의 "현재 RS" 출처는 ``relative_strength`` 기준일 행이다
    (``StageStock.rs_12m`` 은 결측을 0.0 으로 채우므로 판정 입력으로 쓰지 않는다).
    30주선 기울기는 기존 응답 필드 ``weekly30.slope_state``(S2)를 재사용하고,
    5일대금 하한은 ``TvThresholds.leader_floor`` 를 읽는다(REQ-WBL-003).
    REQ-WBL-010 — 계산 예외는 잡아 기존 필드를 지키고 새 필드는
    ``calc_unavailable`` 결측으로 채운다(REQ-PBG-015·REQ-VLD 관용).
    """
    from my_chart.analysis.weak_base import (
        REASON_CALC_UNAVAILABLE,
        REASON_MISSING_AVG_TV,
        REASON_MISSING_BOX,
        REASON_MISSING_DRAWDOWN,
        REASON_MISSING_RS3M,
        REASON_MISSING_RS_13W,
        REASON_MISSING_RS_NOW,
        REASON_MISSING_SLOPE,
        box_width_13w_pct,
        collect_weak_base_inputs,
        drawdown_52w_pct,
        judge_base_candidate,
        judge_collapsed_leader,
        leader_floor_threshold,
        rs_change,
        weak_base_thresholds,
    )
    from backend.schemas.stage import WeakBaseModel, WeakValueModel

    # 메타는 계산 성공·실패와 무관하게 실린다(D3=A — 서버 상수 고정 + 응답 메타 노출).
    response.weak_base_thresholds = weak_base_thresholds()

    def _weak_base_calc_unavailable(stock) -> None:
        stock.weak_base = WeakBaseModel(
            rs_12m_13w_ago=WeakValueModel(value=None, reason=REASON_CALC_UNAVAILABLE),
            box_width_13w_pct=WeakValueModel(value=None, reason=REASON_CALC_UNAVAILABLE),
            drawdown_52w_pct=WeakValueModel(value=None, reason=REASON_CALC_UNAVAILABLE),
            rs_3m_change=WeakValueModel(value=None, reason=REASON_CALC_UNAVAILABLE),
            collapsed_leader=WeakValueModel(value=None, reason=REASON_CALC_UNAVAILABLE),
            base_candidate=WeakValueModel(value=None, reason=REASON_CALC_UNAVAILABLE),
        )

    try:
        inputs = collect_weak_base_inputs(weekly_db_path)
        in_stocks: dict = inputs.get("stocks", {})
        floor = leader_floor_threshold()
        for stock in [*response.stage2_candidates, *response.all_stocks]:
            entry = in_stocks.get(stock.name)
            rs13 = entry.get("rs_12m_13w_ago") if entry else None
            rs_now = entry.get("rs_12m_now") if entry else None
            box = (
                box_width_13w_pct(entry.get("highs") or [], entry.get("lows") or [])
                if entry else None)
            dd = drawdown_52w_pct(entry.get("close"), entry.get("max52")) if entry else None
            rs3m = (
                rs_change(entry.get("rs_3m_now"), entry.get("rs_3m_13w_ago"))
                if entry else None)
            # _apply_tv_fields 가 이미 채운 5일대금(결측이면 MetricValueModel 기본 None).
            avg_tv = stock.avg_tv_5d.value
            slope = stock.weekly30.slope_state.value if stock.weekly30 is not None else None
            coll_v, coll_r = judge_collapsed_leader(rs13, rs_now, avg_tv, floor)
            # t45 — 베이스 판정에도 같은 출처의 5일 평균 대금을 넘긴다(무너진 판정과 같은 값).
            base_v, base_r = judge_base_candidate(dd, slope, box, rs3m, avg_tv)
            stock.weak_base = WeakBaseModel(
                rs_12m_13w_ago=WeakValueModel(
                    value=rs13, reason=None if rs13 is not None else REASON_MISSING_RS_13W),
                box_width_13w_pct=WeakValueModel(
                    value=box, reason=None if box is not None else REASON_MISSING_BOX),
                drawdown_52w_pct=WeakValueModel(
                    value=dd, reason=None if dd is not None else REASON_MISSING_DRAWDOWN),
                rs_3m_change=WeakValueModel(
                    value=rs3m, reason=None if rs3m is not None else REASON_MISSING_RS3M),
                collapsed_leader=WeakValueModel(value=coll_v, reason=coll_r),
                base_candidate=WeakValueModel(value=base_v, reason=base_r),
            )
    except Exception as exc:
        logger.warning(
            "약세·베이스 판정 계산을 건너뛴다 — %s: %s", type(exc).__name__, exc)
        for stock in [*response.stage2_candidates, *response.all_stocks]:
            _weak_base_calc_unavailable(stock)
