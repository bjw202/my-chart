"""종목→테마 태그 전수 수집·저장·제공 (SPEC-THEME-TAGS-001).

테마 목록·상세를 cursor로 끝까지 따라가 "종목 → 테마들" 연결을 만들고
(REQ-TTG-001·002), 백엔드 별도 파일(config.STOCK_TAGS_PATH)에 한 단위로
갈아 끼워 저장한다(REQ-TTG-008). 수집은 그것을 시작한 요청 밖의 스레드에서
돌고, 같은 수집은 하나만 도는 것을 보장한다(REQ-TTG-006·015). 목록을 다
못 읽었거나 연결이 0개면 이전 결과를 지우지 않고 실패로 기록한다(REQ-TTG-005).
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from typing import Optional

import requests

from . import config, crawler

# @MX:ANCHOR: 수집 단일 진입점 — 라우트(start_collection)·동기 시험(run_collection)이 부른다
# @MX:REASON: 상태·스레드·저장을 한 곳에서 소유해야 단일 실행 보장(REQ-TTG-006)과
#   실패 시 이전 결과 보존(REQ-TTG-005)을 한 곳에서 검증할 수 있다

_status_lock = threading.Lock()
_status: dict = {}
_collector_thread: Optional[threading.Thread] = None


class _CollectionFailed(Exception):
    """목록을 다 못 읽었거나 연결이 0개 — 이전 결과를 지키고 수집 실패로 기록한다."""


def _now() -> str:
    return datetime.now().astimezone().isoformat()


def _initial_status() -> dict:
    # spec.md §3.0 수집 상태 — 화면과 시험이 읽는 필드 그대로
    return {
        "state": "idle",
        "started_at": None,
        "finished_at": None,
        "themes_read": 0,
        "link_count": 0,
        "error_count": 0,
        "failure_reason": None,
    }


# 모듈을 다시 불러왔을 때(서버 재시작 흉내)에도 idle에서 시작하게 초기화한다
_status = _initial_status()


def reset_for_tests() -> None:
    """시험용 — 상태와 스레드 핸들을 초기화한다."""
    global _status, _collector_thread
    with _status_lock:
        _status = _initial_status()
        _collector_thread = None


def get_status() -> dict:
    with _status_lock:
        return dict(_status)


def _set_status(**updates) -> None:
    global _status
    with _status_lock:
        _status = {**_status, **updates}


def current_thread() -> Optional[threading.Thread]:
    """실행 중(또는 마지막) 수집 스레드 — 시험이 합류하는 데 쓴다."""
    with _status_lock:
        return _collector_thread


def start_collection() -> dict:
    """수집을 뒤의 스레드에서 시작하고 즉시 running 상태를 돌려준다(REQ-TTG-015).

    이미 수집 중이면 새 수집을 만들지 않고 같은 running 상태를 돌려준다(REQ-TTG-006).
    """
    # @MX:WARN: 스레드·단일 실행 잠금 — 테마 스냅샷과 매너 간격(crawler 잠금)을 공유한다
    # @MX:REASON: 수집은 시작 요청 밖에서 돌아야 하고(REQ-TTG-006), 이중 시작은
    #   매너 호출 정책 위의 302회 호출을 만들어 네이버 차단 위험을 키운다(위험 R2)
    global _status, _collector_thread
    with _status_lock:
        if _status["state"] == "running":
            # 이미 도는 중 — 새 수집을 만들지 않고 같은 상태를 돌려준다(REQ-TTG-006)
            return dict(_status)
        _status = {
            "state": "running",
            "started_at": _now(),
            "finished_at": None,
            "themes_read": 0,
            "link_count": 0,
            "error_count": 0,
            "failure_reason": None,
        }
        thread = threading.Thread(
            target=run_collection, daemon=True, name="stock-theme-tags-collector"
        )
        _collector_thread = thread
    thread.start()
    return dict(_status)


def run_collection() -> dict:
    """수집→저장→상태 갱신까지. 스레드 본문이며 동기 시험도 이 함수를 부른다."""
    errors: list[dict] = []
    themes_read = 0
    try:
        links, errors, themes_read = _collect()
        result = {
            "completed_at": _now(),
            "themes_read": themes_read,
            "link_count": len(links),
            "errors": errors,
            "links": links,
        }
        _save(result)
        _set_status(
            state="done",
            finished_at=result["completed_at"],
            themes_read=themes_read,
            link_count=len(links),
            error_count=len(errors),
            failure_reason=None,
        )
        return result
    except _CollectionFailed as e:
        # 실패한 수집은 이전 결과를 지우지 않는다(REQ-TTG-005)
        _set_status(
            state="failed",
            failure_reason=str(e),
            finished_at=None,
            themes_read=themes_read,
            error_count=len(errors),
            link_count=0,
        )
        return {}
    except Exception as e:  # 방어 — 상태는 반드시 running에서 벗어난다
        _set_status(
            state="failed",
            failure_reason=f"{type(e).__name__}: {e}",
            finished_at=None,
            themes_read=themes_read,
            error_count=len(errors),
            link_count=0,
        )
        return {}


def _collect() -> tuple[list[dict], list[dict], int]:
    """전수 수집 본문. (연결, 오류 항목, 읽은 테마 수)를 돌려준다."""
    # Phase A — 목록을 cursor로 끝까지 읽는다(REQ-TTG-001)
    # 같은 테마가 목록 두 쪽에 겹쳐 오면 한 번만 센다(id 기준)
    themes: dict[int, dict] = {}
    cursor: Optional[str] = None
    for page in range(1, config.LIST_MAX_PAGES + 1):
        try:
            list_resp = crawler.fetch_theme_list(cursor=cursor, page_size=config.LIST_PAGE_SIZE)
        except (requests.RequestException, json.JSONDecodeError, KeyError, ValueError) as e:
            raise _CollectionFailed(f"목록 {page}쪽 읽기 실패 — {type(e).__name__}: {e}")
        if not list_resp.get("isSuccess"):
            raise _CollectionFailed(f"목록 {page}쪽이 실패 응답이다(isSuccess=false)")
        result = list_resp.get("result") or {}
        for sec in result.get("sectors", []):
            tid = int(sec["code"])
            themes[tid] = {
                "theme_id": tid,
                "theme_name": sec["name"],
                # 소속 종목 수는 목록의 세 수의 합이다(REQ-TTG-002)
                "members": int(sec["risingCount"]) + int(sec["unchangedCount"]) + int(sec["fallingCount"]),
            }
        if not result.get("hasNext"):
            break
        if page == config.LIST_MAX_PAGES:
            # 뒤쪽 테마를 통째로 못 읽은 것이다 — 실패로 기록하고 이전 결과를 지킨다(REQ-TTG-005)
            raise _CollectionFailed(
                f"목록이 쪽 수 상한(LIST_MAX_PAGES={config.LIST_MAX_PAGES})에 닿았는데 다음 쪽이 더 있다"
            )
        cursor = result.get("cursor") or None
        if not cursor:
            raise _CollectionFailed(f"목록 {page}쪽이 다음 쪽이 있다고 하는데 cursor가 없다")

    if not themes:
        raise _CollectionFailed("목록에서 테마를 하나도 읽지 못했다")

    # Phase B — 테마별 상세를 cursor로 끝까지 따라간다(REQ-TTG-001·003)
    links: list[dict] = []
    errors: list[dict] = []
    for theme in themes.values():
        theme_id = theme["theme_id"]
        seen_cursors: set[str] = set()
        page_cursor: Optional[str] = None
        pages_seen = 0
        theme_codes: set[str] = set()
        while True:
            try:
                detail_resp = crawler.fetch_theme_detail(
                    theme_id, cursor=page_cursor, page_size=config.DETAIL_PAGE_SIZE
                )
            except (requests.RequestException, json.JSONDecodeError, KeyError, ValueError) as e:
                errors.append(
                    {"theme_id": theme_id, "stage": "detail_fetch", "reason": f"{type(e).__name__}: {e}"}
                )
                break
            if not detail_resp.get("isSuccess"):
                errors.append({"theme_id": theme_id, "stage": "detail_fetch", "reason": "isSuccess=false"})
                break
            dresult = detail_resp.get("result") or {}
            # 종목이 없는 쪽은 연결을 더하지 않을 뿐 멈춤 조건이 아니다(plan-audit N1)
            for item in dresult.get("items", []):
                code = item.get("itemCode")
                if not code or code in theme_codes:
                    continue  # 같은 쌍이 두 쪽에 겹쳐 오면 한 번만 기록한다(REQ-TTG-002)
                theme_codes.add(code)
                links.append(
                    {
                        # 6자리 문자열 그대로 둔다 — 0으로 시작하는 코드 보존(research.md C12)
                        "stock_code": str(code),
                        "theme_id": theme_id,
                        "theme_name": theme["theme_name"],
                        "members": theme["members"],
                    }
                )
            pages_seen += 1
            if not dresult.get("hasNext"):
                break
            next_cursor = dresult.get("cursor") or None
            if not next_cursor:
                # 다음 쪽이 있다는데 cursor가 없다 — 끊긴 cursor로 멈춘다(REQ-TTG-003)
                errors.append(
                    {
                        "theme_id": theme_id,
                        "stage": "detail_cursor",
                        "reason": "hasNext=True인데 cursor가 없거나 비었다",
                    }
                )
                break
            if next_cursor in seen_cursors:
                # 같은 cursor가 되풀이된다 — 사슬이 끝나지 않으므로 멈춘다(REQ-TTG-003)
                errors.append(
                    {
                        "theme_id": theme_id,
                        "stage": "detail_cursor_loop",
                        "reason": f"같은 cursor가 다시 왔다: {next_cursor}",
                    }
                )
                break
            seen_cursors.add(next_cursor)
            if pages_seen >= config.THEME_DETAIL_MAX_PAGES:
                # 그 밖의 끝없는 사슬은 쪽 수 상한이 끝낸다(REQ-TTG-003)
                errors.append(
                    {
                        "theme_id": theme_id,
                        "stage": "detail_page_limit",
                        "reason": f"테마당 쪽 수 상한({config.THEME_DETAIL_MAX_PAGES})에 닿았는데 다음 쪽이 더 있다",
                    }
                )
                break
            page_cursor = next_cursor

    if not links:
        raise _CollectionFailed("어떤 테마에서도 연결을 만들지 못했다")
    return links, errors, len(themes)


def _save(result: dict) -> None:
    # @MX:NOTE: 임시 이름으로 다 쓴 뒤 이름을 바꿔 끼운다 — 읽는 쪽은 반쯤 쓴 결과를
    #   보지 않고, 실패하면 이전 파일이 그대로 남는다(REQ-TTG-008·005)
    path = config.STOCK_TAGS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise


def read_tags() -> Optional[dict]:
    """저장된 결과를 읽는다. 없거나 깨졌으면 None — 호출하는 쪽이 빈 결과로 처리한다."""
    try:
        with open(config.STOCK_TAGS_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("links"), list):
        return None
    return data
