"""Router: GET /api/stage/overview — stage classification distribution and candidates."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.deps import DAILY_DB_PATH, WEEKLY_DB_PATH
from backend.schemas.stage import StageOverviewResponse
from backend.services.stage_service import get_stage_overview

router = APIRouter()


@router.get("/stage/overview", response_model=StageOverviewResponse)
async def stage_overview(
    market: str = Query(default="all", pattern="^(all|kospi|kosdaq)$"),
    group_by: str = Query(default="major", pattern="^(major|minor)$"),
):
    """Return stage distribution, per-sector breakdown, and Stage 2 entry candidates.

    Returns 503 if weekly DB is not available.

    ``market`` filters the underlying stock universe (AC-SAG-039, M6).

    ``group_by`` — 종목별 거래대금 그룹 지표(``tv_share_in_group``·``tv_rank_in_group``·
    ``is_tv_leader``)의 단위(SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-006, D2=A).
    ``minor`` 일 때만 응답 JSON에 ``group_by`` echo를 얹는다. ``by_sector``·
    ``sector_major``·``weight_in_sector`` 는 단위와 무관하게 대분류로 남는다.
    응답 모델에 필드를 새로 선언하지 않으므로 기본 응답 키 집합은 불변이다
    (design.md §2.2.1).
    """
    from fastapi.encoders import jsonable_encoder
    from fastapi.responses import JSONResponse

    try:
        response = get_stage_overview(
            WEEKLY_DB_PATH, daily_db_path=DAILY_DB_PATH, market=market, group_by=group_by)
        if group_by != "minor":
            return response
        payload = jsonable_encoder(response)
        payload["group_by"] = "minor"
        return JSONResponse(content=payload)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "weekly_db_not_ready", "detail": str(exc)},
        ) from exc
