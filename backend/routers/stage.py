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
    stage_ma: str = Query(default="40", pattern="^(30|40)$"),
):
    """Return stage distribution, per-sector breakdown, and Stage 2 entry candidates.

    Returns 503 if weekly DB is not available.

    ``market`` filters the underlying stock universe (AC-SAG-039, M6).

    ``group_by`` — 종목별 거래대금 그룹 지표(``tv_share_in_group``·``tv_rank_in_group``·
    ``is_tv_leader``)의 단위(SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-006, D2=A).
    ``minor`` 일 때만 응답 JSON에 ``group_by`` echo를 얹는다. ``by_sector``·
    ``sector_major``·``weight_in_sector`` 는 단위와 무관하게 대분류로 남는다.
    ``group_by`` echo는 JSONResponse 경로로만 얹히고 ``stage_ma`` echo는 응답
    모델 필드다 — 두 echo는 독립 공존한다(SPEC-STAGE-MA-001, 카드 지시).

    ``stage_ma`` — 분류 기준 이동평균 기간(30|40, 기본 40 — SPEC-STAGE-MA-001
    REQ-S30-001). ``Literal[30,40]`` 은 FastAPI 0.133.1·pydantic 2.12.5 에서
    ``?stage_ma=30`` 도 422 로 거절해 쓰지 않는다(plan §C 4행 감사 프로브).
    ``30``·``40`` 외 값은 422 다.
    """
    from fastapi.encoders import jsonable_encoder
    from fastapi.responses import JSONResponse

    stage_ma_weeks = int(stage_ma)
    try:
        response = get_stage_overview(
            WEEKLY_DB_PATH, daily_db_path=DAILY_DB_PATH, market=market,
            group_by=group_by, stage_ma=stage_ma_weeks)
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
