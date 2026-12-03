"""Router: GET /api/sectors — 섹터 목록, 랭킹, 버블, RRG, 히스토리 엔드포인트.

SPEC-TOPDOWN-002A: 고급 섹터 분석 엔드포인트 추가.
"""

from __future__ import annotations


from pydantic import BaseModel

from fastapi import APIRouter, HTTPException, Query

from backend.deps import DAILY_DB_PATH, WEEKLY_DB_PATH
from backend.services.sector_service import get_sectors
from backend.schemas.sector import SectorDetailResponse, SectorRankingResponse
from backend.schemas.sector_advanced import (
    SectorBubbleResponse,
    StockBubbleResponse,
    RRGResponse,
    SectorHistoryResponse,
)

router = APIRouter()


class SectorInfo(BaseModel):
    """A sector with its stock count from stock_meta."""

    sector_name: str
    count: int


@router.get("/sectors", response_model=list[SectorInfo])
async def sectors() -> list[SectorInfo]:
    """Return unique 산업명(대) values and stock counts from stock_meta.

    Returns an empty list if stock_meta has not been built yet.
    """
    raw = get_sectors(DAILY_DB_PATH)
    return [SectorInfo(sector_name=str(r["sector_name"]), count=int(r["count"])) for r in raw]


@router.get("/sectors/ranking", response_model=SectorRankingResponse)
async def sector_ranking(
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
    period: str = Query(default="1m", pattern="^(1w|1m|3m)$"),
    group_by: str = Query(default="major", pattern="^(major|minor)$"),
):
    """Return sector strength ranking ordered by composite score.

    Uses weekly DB for breadth and return data.
    Returns 503 if weekly DB is not available.

    ``market`` filters the aggregation universe (AC-SAG-039, M6). ``period``
    changes which period's excess return the canonical ``data[]`` ``rank`` is
    based on (AC-SAG-021, M6-gap G22 fix) — the legacy ``sectors[]`` surface
    is unaffected and always carries all three windows (1w/1m/3m) per
    AC-SAG-036.

    ``group_by`` — 그룹 단위(SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-001, D4=A).
    ``major``(기본)는 종전과 같은 응답이고 ``minor`` 일 때만 응답 JSON에 ``group_by``
    echo와 각 ``data[]``·``sectors[]`` 항목의 ``parent_major`` 를 얹는다. 응답 모델에
    필드를 새로 선언하지 않으므로 기본 응답 키 집합은 불변이다(design.md §2.2.1 —
    모델에 optional 필드를 더하면 기본 응답에 null 키가 생긴다).
    """
    from fastapi.encoders import jsonable_encoder
    from fastapi.responses import JSONResponse

    from backend.services.sector_ranking_service import get_group_parent_map
    from backend.services.sector_ranking_service import get_sector_ranking

    try:
        # 시총가중 집계(AG-1)의 시총 원천은 일봉 stock_meta 다 — 경로를 함께 넘긴다.
        response = get_sector_ranking(
            WEEKLY_DB_PATH, DAILY_DB_PATH, market=market, period=period, group_by=group_by)
        if group_by != "minor":
            return response
        # minor 전용 키는 기본 모델 직렬화 결과 dict 에만 얹는다(REQ-SMG-004).
        payload = jsonable_encoder(response)
        payload["group_by"] = "minor"
        parent_map = get_group_parent_map("minor")
        for item in [*payload.get("data", []), *payload.get("sectors", [])]:
            item["parent_major"] = parent_map.get(item.get("name"))
        # SPEC-SECTOR-SMALL-GROUPS-001 (REQ-SSG-001) — 서비스가 exclude=True 보조
        # 필드에 담은 거래대금 그룹 지표를 minor 응답의 excluded 항목에만 주입한다.
        # exclude=True 필드는 jsonable_encoder 직렬화에서 빠지므로 모델에서 다시 읽는다.
        # 주입 범위는 model_fields_set — 서비스(_apply_group_metrics)가 실제로 대입한
        # 필드만 있다. 사유 한정(REQ-SSG-012)·스냅숏 부재(REQ-SSG-006)·계산 예외로
        # 서비스가 대입하지 않은 항목에는 키가 주입되지 않는다(REQ-SSG-004). 기본
        # 응답 경로(위 return)는 건드리지 않는다(REQ-SSG-002).
        from backend.schemas.envelope import TV_EXCLUDED_EXTRA_KEYS

        extra_keys = set(TV_EXCLUDED_EXTRA_KEYS)
        for ex_model, item in zip(response.excluded, payload.get("excluded", [])):
            for key in ex_model.model_fields_set & extra_keys:
                item[key] = jsonable_encoder(getattr(ex_model, key))
        return JSONResponse(content=payload)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "weekly_db_not_ready", "detail": str(exc)},
        ) from exc


@router.get("/sectors/bubble", response_model=SectorBubbleResponse)
async def sector_bubble(
    period: str = Query(default="1w", pattern="^(1w|1m|3m)$"),
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
) -> SectorBubbleResponse:
    """섹터 버블 차트 데이터를 반환한다.

    각 섹터의 초과수익률, RS 평균, 거래대금을 계산한다.
    Returns 503 if weekly DB is not available.

    ``market`` 은 형제 엔드포인트(/sectors/ranking·rrg·history, /stage/overview)와
    같은 소문자 3값 계약을 쓴다. 이 엔드포인트만 대문자 전용(``^(KOSPI|KOSDAQ)$``)
    이던 시절에는 프론트엔드 표준값(소문자)이 422 로 거부돼 버블 탭에서 시장을
    고르면 차트가 렌더되지 않았다.
    """
    from backend.services.sector_advanced_service import get_sector_bubble

    try:
        return get_sector_bubble(WEEKLY_DB_PATH, period=period, market=market, daily_db_path=DAILY_DB_PATH)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "weekly_db_not_ready", "detail": str(exc)},
        ) from exc


@router.get("/sectors/rrg", response_model=RRGResponse)
async def sector_rrg(
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
) -> RRGResponse:
    """RRG(Relative Rotation Graph) 데이터를 반환한다.

    각 섹터의 RS-Ratio와 RS-Momentum을 JdK 방식으로 정규화한다.
    Returns 503 if weekly DB is not available.

    ``market`` 은 §12.3 요건(AC-SAG-039)에 따라 파라미터로 신설됐다. M6-gap G20
    수정 — 별도 시장별 지수 저장소를 신설하지 않고, 섹터 지수 시계열을 구성하는
    종목 유니버스를 시장으로 제한해 실제로 재계산한다.
    """
    from backend.services.sector_advanced_service import get_rrg_data

    try:
        return get_rrg_data(WEEKLY_DB_PATH, market=market)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "weekly_db_not_ready", "detail": str(exc)},
        ) from exc


@router.get("/sectors/history", response_model=SectorHistoryResponse)
async def sector_history(
    weeks: int = Query(default=12, ge=1, le=52),
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
    period: str | None = Query(default=None, pattern="^(1w|1m|3m)$"),
) -> SectorHistoryResponse:
    """섹터 랭킹 N주 히스토리를 반환한다.

    ``period`` 를 주면 표(/sectors/ranking)의 같은 기간 탭과 같은 기준(그 기간 초과수익률
    단독 순위)으로, 생략하면 종전대로 composite 순위로 그린다.
    Returns 503 if weekly DB is not available.
    """
    from backend.services.sector_advanced_service import get_sector_history

    try:
        return get_sector_history(WEEKLY_DB_PATH, weeks=weeks, daily_db_path=DAILY_DB_PATH,
                                   market=market, period=period)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "weekly_db_not_ready", "detail": str(exc)},
        ) from exc


# @MX:NOTE: [AUTO] 경로 파라미터 엔드포인트는 고정 경로 엔드포인트 다음에 선언해야 한다
# FastAPI가 "bubble", "rrg", "history"를 sector_name으로 잘못 라우팅하는 것을 방지
@router.get("/sectors/{sector_name}/detail", response_model=SectorDetailResponse)
async def sector_detail(
    sector_name: str,
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
    period: str = Query(default="1m", pattern="^(1w|1m|3m)$"),
    group_by: str = Query(default="major", pattern="^(major|minor)$"),
) -> SectorDetailResponse:
    """Return sub-sector breakdown and top 5 stocks by RS for a major sector.

    Uses daily DB (stock_meta) for stock data.
    Returns empty lists if sector is not found.

    ``market`` filters ``stock_meta`` rows by market (AC-SAG-039, M6).
    ``period`` is accepted for §12.3 parity but does not change ``top_stocks``
    (which always carries ``chg_1m`` only in M6 — the sub-sector 3-column
    return breakdown is out of this milestone's scope; documented Gap).

    ``group_by`` — 조회 단위(REQ-SMG-007). ``minor`` 면 ``sector_name`` 을 산업명(중)으로
    읽고 ``sub_sectors`` 는 빈 목록이다(없는 이름은 대분류 경로와 같이 빈 응답).
    """
    from backend.services.sector_detail_service import get_sector_detail
    return get_sector_detail(
        DAILY_DB_PATH, sector_name, weekly_db_path=WEEKLY_DB_PATH, market=market,
        group_by=group_by)


# @MX:NOTE: [AUTO] /sectors/{sector_name}/bubble은 /sectors/bubble 다음에 선언
# 경로 충돌 방지를 위해 고정 경로가 먼저, 파라미터 경로가 나중에 위치
@router.get("/sectors/{sector_name}/bubble", response_model=StockBubbleResponse)
async def stock_bubble(
    sector_name: str,
    period: str = Query(default="1w", pattern="^(1w|1m|3m)$"),
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
) -> StockBubbleResponse:
    """특정 섹터 내 종목 버블 차트 데이터를 반환한다.

    Returns 503 if weekly DB is not available.

    ``sector_aggregate`` 는 ``/sectors/ranking`` 의 동일 섹터·동일 기간
    ``sector_return`` 과 일치한다(AC-SAG-042). ``market`` 은 M6-gap G20 수정으로
    종목 유니버스 필터에 실배선됐다.
    """
    from backend.services.sector_advanced_service import get_stock_bubble

    try:
        return get_stock_bubble(
            WEEKLY_DB_PATH, sector_name=sector_name, period=period,
            market=market, daily_db_path=DAILY_DB_PATH)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "weekly_db_not_ready", "detail": str(exc)},
        ) from exc
