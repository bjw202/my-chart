import requests
from fastapi import APIRouter, HTTPException

from backend.services.naver_theme import collect_and_analyze
from backend.services.naver_theme_v2 import collect_and_analyze_v2, stock_tags

router = APIRouter()


def _records(df) -> list:
    # pandas 3는 숫자 열뿐 아니라 문자열 열의 None도 NaN으로 만든다 — 모든 열을 NaN→None으로
    # 정규화해야 응답 직렬화(ValueError: Out of range float values are not JSON compliant)를 막는다 (REQ-TTF-004)
    if df.empty:
        return []
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@router.get("/themes/snapshot")
async def themes_snapshot(top_n: int = 20, leaders_per_theme: int = 3) -> dict:
    # REQ-NT-R-001: 5종 DataFrame + metadata를 records list 형식으로 반환
    try:
        r = collect_and_analyze(
            top_n_themes=top_n,
            leaders_per_theme=leaders_per_theme,
            skip_details=False,
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))
    return {
        "themes": _records(r.themes_df),
        "stocks": _records(r.stocks_df),
        "strong_themes": _records(r.strong_themes_df),
        "leaders": _records(r.leaders_df),
        "multi_theme_stocks": _records(r.multi_theme_stocks_df),
        "metadata": r.metadata,
    }


@router.get("/themes/quick")
async def themes_quick(top_n: int = 20) -> dict:
    # REQ-NT-R-002: skip_details=True로 10초 이내 응답 (themes + strong_themes + metadata만)
    try:
        r = collect_and_analyze(top_n_themes=top_n, skip_details=True)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))
    return {
        "themes": _records(r.themes_df),
        "strong_themes": _records(r.strong_themes_df),
        "metadata": r.metadata,
    }


@router.get("/themes/v2/snapshot")
async def themes_v2_snapshot(top_n: int = 20, leaders_per_theme: int = 3) -> dict:
    """V2: 모바일 stock.naver.com 기반 테마 분석. theme_description, stock_description 포함."""
    try:
        r = collect_and_analyze_v2(
            top_n_themes=top_n,
            leaders_per_theme=leaders_per_theme,
            skip_details=False,
        )
    except (requests.RequestException, ValueError) as e:
        raise HTTPException(status_code=503, detail=str(e))
    return {
        "themes": _records(r.themes_df),
        "stocks": _records(r.stocks_df),
        "strong_themes": _records(r.strong_themes_df),
        "leaders": _records(r.leaders_df),
        "multi_theme_stocks": _records(r.multi_theme_stocks_df),
        "metadata": r.metadata,
    }


@router.get("/themes/v2/quick")
async def themes_v2_quick(top_n: int = 20) -> dict:
    """V2 quick 모드: list endpoint만 호출, 10초 이내."""
    try:
        r = collect_and_analyze_v2(top_n_themes=top_n, skip_details=True)
    except (requests.RequestException, ValueError) as e:
        raise HTTPException(status_code=503, detail=str(e))
    return {
        "themes": _records(r.themes_df),
        "strong_themes": _records(r.strong_themes_df),
        "metadata": r.metadata,
    }


# ---------------------------------------------------------------------------
# 종목→테마 태그 (SPEC-THEME-TAGS-001 REQ-TTG-011·015)
# 별도 엔드포인트다 — /api/stage/overview 응답에는 태그를 합치지 않는다(사용자 결정 Q5).
# ---------------------------------------------------------------------------


@router.get("/themes/v2/stock-tags")
async def themes_v2_stock_tags() -> dict:
    """종목 코드별 테마 태그 + 수집 상태. 저장된 것이 없으면 오류가 아니라 200 빈 결과다."""
    status = stock_tags.get_status()
    stored = stock_tags.read_tags()
    if stored is None:
        return {"status": status, "completed_at": None, "tags": {}}
    tags: dict[str, list[dict]] = {}
    for link in stored.get("links", []):
        tags.setdefault(link["stock_code"], []).append(
            {
                "theme_id": link["theme_id"],
                "theme_name": link["theme_name"],
                "members": link["members"],
            }
        )
    return {"status": status, "completed_at": stored.get("completed_at"), "tags": tags}


@router.post("/themes/v2/stock-tags/collect", status_code=202)
async def themes_v2_stock_tags_collect() -> dict:
    """태그 수집 시작 — 202로 바로 돌아오고 수집은 요청 밖에서 돈다(REQ-TTG-015).

    이미 수집 중이어도 409가 아니라 202와 본문의 state: "running"으로 알린다 —
    client.ts의 409 변환이 "DB update already in progress"를 띄우기 때문이다(위험 R7).
    """
    return {"status": stock_tags.start_collection()}


@router.get("/themes/v2/stock-tags/status")
async def themes_v2_stock_tags_status() -> dict:
    """수집 상태만 — 수집 중 되풀이 조회 때 연결 수천 개를 매번 받지 않게 분리한다."""
    return {"status": stock_tags.get_status()}
