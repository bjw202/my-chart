"""JSON dict → 정규화된 list/dict. 필드명 access only (§13-1 교훈)."""

from typing import Optional


def _top_stocks_preview(top_items) -> Optional[str]:
    """topItems의 name을 원본 순서대로 ', '로 잇는다 (REQ-TTF-007).

    topItems가 없거나(None·키 없음) 비었으면 None — 빈 문자열은 프런트의
    `?? MISSING_TEXT`가 결측으로 보지 않으므로 금지다 (REQ-TTF-008).
    """
    if not top_items:
        return None
    return ", ".join(item["name"] for item in top_items)


def parse_theme_list(response_json: dict) -> list[dict]:
    """list endpoint 응답을 V1 형식의 dict 리스트로 변환.

    필드명 access only — positional indexing 금지 (§13-1).
    """
    if not response_json.get("isSuccess"):
        return []

    sectors = response_json.get("result", {}).get("sectors", [])
    parsed = []
    for sec in sectors:
        # 2026-10 스키마 변경: sectorCode/sectorName/unChangedCount → code/name/unchangedCount
        # code는 string-of-int — int 정규화 (V1 theme_id: int 호환)
        theme_id = int(sec["code"])
        parsed.append(
            {
                "theme_id": theme_id,
                "theme_name": sec["name"],
                # V1 analyzer는 change_pct 컬럼 사용 — 모바일 changeRate와 매핑
                "change_pct": float(sec["changeRate"]),
                # V1 analyzer breadth_ratio: up_count / (up + flat + down)
                "up_count": int(sec["risingCount"]),
                "flat_count": int(sec["unchangedCount"]),
                "down_count": int(sec["fallingCount"]),
                # NOTE: list 응답에는 테마 설명이 없음 — detail 응답에서 머지 (research.md §2.1)
                "theme_description": None,
                # V1 호환 alias — change_rate도 노출 (REQ-NT2-008)
                "change_rate": float(sec["changeRate"]),
                # 모바일 API는 3일 등락률을 제공하지 않는다 — 값 없음은 None(결측)으로 보낸다.
                # 0.0을 채우면 화면의 20행이 전부 '변동 없음'처럼 보이는 가짜 값이 된다 (REQ-TTF-001)
                "change_pct_3d": None,
                # 대표종목 미리보기: 이미 받는 목록 응답의 topItems(종목 3개)를 그대로 쓴다 — 추가 호출 없음 (REQ-TTF-007)
                "top_stocks_preview": _top_stocks_preview(sec.get("topItems")),
            }
        )
    return parsed


def parse_list_next_cursor(response_json: dict) -> Optional[str]:
    """list 응답의 다음 페이지 cursor. 마지막 페이지(hasNext=false, cursor=null)·실패 응답이면 None.

    2026-10 스키마 변경: page 번호 페이지네이션 → hasNext + cursor (page 파라미터는 무시됨).
    """
    if not response_json.get("isSuccess"):
        return None
    result = response_json.get("result") or {}
    if not result.get("hasNext"):
        return None
    return result.get("cursor") or None


def parse_detail_next_cursor(response_json: dict) -> Optional[str]:
    """상세 응답의 다음 페이지 cursor. 목록과 같은 규칙(isSuccess·hasNext·cursor).

    SPEC-THEME-TAGS-001 REQ-TTG-001·003. hasNext=True인데 cursor가 없거나
    빈 문자열이면 None을 돌려주고, 수집기가 그것을 끊긴 cursor로 판정한다.
    """
    if not response_json.get("isSuccess"):
        return None
    result = response_json.get("result") or {}
    if not result.get("hasNext"):
        return None
    return result.get("cursor") or None


def parse_theme_detail(response_json: dict, theme_id: int) -> Optional[dict]:
    """Detail endpoint 응답을 V1 stocks_df row dict 리스트로 변환."""
    if not response_json.get("isSuccess"):
        return None

    result = response_json.get("result", {})
    # 2026-10 스키마 변경: 테마 이름·설명이 result 직속 → result.sectorInfo 하위로 이동
    sector_info = result.get("sectorInfo") or {}
    # nullable — research.md §2.2
    theme_description: Optional[str] = sector_info.get("sectorDescription")
    theme_name: str = sector_info.get("sectorName", "")

    items_parsed = []
    for item in result.get("items", []):
        # fluctuationsRatio는 string-of-float (research.md §2.2)
        raw_ratio = item.get("fluctuationsRatio")
        change_pct = float(raw_ratio) if raw_ratio is not None else 0.0

        # marketValue는 원 단위 (research.md §2.3) — nullable
        raw_mv = item.get("marketValue")
        market_cap: Optional[int] = int(raw_mv) if raw_mv is not None else None

        items_parsed.append(
            {
                "theme_id": theme_id,
                "theme_name": theme_name,
                # V1 analyzer 컬럼명: stock_code, stock_name (build_leaders, build_multi_theme_stocks 참조)
                "stock_code": item["itemCode"],
                "stock_name": item["name"],
                # V1 analyzer 컬럼명: change_pct
                "change_pct": change_pct,
                # V1 호환 alias
                "change_rate": change_pct,
                "code": item["itemCode"],
                "name": item["name"],
                "market_cap": market_cap,
                # V1 컬럼 호환 (build_leaders volume, trade_value)
                "volume": int(item["accumulatedTradingVolume"]) if item.get("accumulatedTradingVolume") is not None else 0,
                "trade_value": int(item["accumulatedTradingValue"]) if item.get("accumulatedTradingValue") is not None else 0,
                # V1 inclusion_reason 자리에 V2 description 매핑 (REQ-NT2-005)
                "inclusion_reason": item.get("description"),
                # V2 신규 컬럼 (REQ-NT2-005)
                "stock_description": item.get("description"),
            }
        )

    return {
        "theme_id": theme_id,
        "theme_description": theme_description,
        "items": items_parsed,
    }
