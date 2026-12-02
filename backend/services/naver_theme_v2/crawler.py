"""HTTP 호출 — JSON 응답, 단일 thread, specific exception (REQ-NT2-C-005)."""

import json
import threading
import time
from typing import Optional

import requests

from . import config

# @MX:NOTE: 매너 호출 정책 — 비공식 endpoint이므로 sleep 0.7s + 단일 thread 정책 (REQ-NT2-NF-001)
_SESSION: Optional[requests.Session] = None
_LAST_REQUEST_TIME: float = 0.0
# @MX:WARN: 모듈 전역 잠금 + 매너 간격 — 네이버 요청 하나 단위로만 잡는다
# @MX:REASON: 간격은 프로세스 전체에서 지켜져야 하고(REQ-TTG-006), 수집 중의 테마 스냅샷이
#   수집 끝까지 기다리지 않게 하려면 잠금 수명은 요청 하나여야 한다(위험 R11)
_REQUEST_LOCK = threading.Lock()


def _get_session() -> requests.Session:
    global _SESSION
    if _SESSION is None:
        _SESSION = requests.Session()
    return _SESSION


def _enforce_sleep_policy() -> None:
    # @MX:NOTE: 매너 호출 정책 — 비공식 endpoint이므로 sleep 0.7s + 단일 thread 정책 (REQ-NT2-NF-001)
    global _LAST_REQUEST_TIME
    elapsed = time.monotonic() - _LAST_REQUEST_TIME
    if elapsed < config.REQUEST_SLEEP_SECONDS:
        time.sleep(config.REQUEST_SLEEP_SECONDS - elapsed)


def _build_headers() -> dict:
    # REQ-NT2-NF-001, REQ-NT2-C-001 — anonymous, mobile UA, Cookie/Authorization 절대 없음
    return {
        "User-Agent": config.MOBILE_USER_AGENT,
        "Referer": config.DEFAULT_REFERER,
        "Accept": config.ACCEPT_HEADER,
    }


def _verify_content_type(response: requests.Response) -> None:
    # REQ-NT2-NF-002: Content-Type 검증
    ct = response.headers.get("Content-Type", "")
    if "application/json" not in ct:
        raise ValueError(f"Unexpected Content-Type: {ct!r}")


def fetch_theme_list(cursor: Optional[str] = None, page_size: int = config.LIST_PAGE_SIZE) -> dict:
    """List endpoint 호출. 5xx/timeout → 1회 retry. 영속 실패 시 raise.

    2026-10 스키마 변경: page 번호는 서버가 무시함(page=2도 첫 페이지 반환) —
    다음 페이지는 직전 응답의 result.cursor를 cursor query param으로 되돌려 보내 받는다.
    첫 페이지는 cursor 없이 호출.
    """
    # @MX:WARN: 비공식 endpoint 재시도 — endpoint URL 변경 시 schema_validation 필요
    # @MX:REASON: research.md §5 R-1, R-3 위험 mitigation
    url = (
        f"{config.NAVER_MOBILE_BASE_URL}"
        f"{config.NAVER_MOBILE_FRONT_API_PREFIX}"
        f"{config.LIST_ENDPOINT_PATH}"
    )
    params = {
        "sectorType": "theme",
        "businessDayCategory": "daily",
        "sectorSortType": "CHANGE_RATE",
        "nationType": "domestic",
        "pageSize": page_size,
    }
    if cursor:
        params["cursor"] = cursor

    session = _get_session()

    last_exc: Optional[Exception] = None
    global _LAST_REQUEST_TIME
    for attempt in (0, 1):
        try:
            # 간격 잠금은 요청 하나의 수명이다 — 재시도 사이의 백오프 대기는 잠금 밖에서 한다
            with _REQUEST_LOCK:
                _enforce_sleep_policy()
                response = session.get(
                    url,
                    params=params,
                    headers=_build_headers(),
                    timeout=config.REQUEST_TIMEOUT_SECONDS,
                )
                _LAST_REQUEST_TIME = time.monotonic()

            if response.status_code >= 500:
                last_exc = requests.HTTPError(f"5xx: {response.status_code}")
                if attempt == 0:
                    time.sleep(config.RETRY_BACKOFF_SECONDS)
                    continue
                raise last_exc

            _verify_content_type(response)
            return response.json()
        except (requests.RequestException, json.JSONDecodeError, ValueError) as e:
            last_exc = e
            if attempt == 0:
                time.sleep(config.RETRY_BACKOFF_SECONDS)
                continue
            raise

    if last_exc:
        raise last_exc
    raise RuntimeError("unreachable")


def fetch_theme_detail(
    theme_id: int,
    page_size: int = config.DETAIL_PAGE_SIZE,
    cursor: Optional[str] = None,
) -> dict:
    """Detail endpoint 호출. 동일한 retry 정책.

    cursor를 주면 다음 쪽을 요구한다(SPEC-THEME-TAGS-001 REQ-TTG-001).
    """
    # @MX:WARN: 비공식 endpoint 재시도 — endpoint URL 변경 시 schema_validation 필요
    # @MX:REASON: research.md §5 R-1, R-3 위험 mitigation
    # @MX:NOTE: page 파라미터는 서버가 무시하고 다음 쪽은 cursor로만 온다(research.md §1.2) —
    #   cursor를 주면 그대로 되돌려 보내고 page는 1로 유지한다(REQ-TTG-001·007)
    url = (
        f"{config.NAVER_MOBILE_BASE_URL}"
        f"{config.NAVER_MOBILE_FRONT_API_PREFIX}"
        f"{config.DETAIL_ENDPOINT_PATH}"
    )
    params = {
        "sectorType": "theme",
        "sectorCode": str(theme_id),
        "sectorSortType": "CHANGE_RATE",
        "page": 1,
        "pageSize": page_size,
    }
    if cursor:
        params["cursor"] = cursor

    session = _get_session()

    last_exc: Optional[Exception] = None
    global _LAST_REQUEST_TIME
    for attempt in (0, 1):
        try:
            # 간격 잠금은 요청 하나의 수명이다 — 재시도 사이의 백오프 대기는 잠금 밖에서 한다
            with _REQUEST_LOCK:
                _enforce_sleep_policy()
                response = session.get(
                    url,
                    params=params,
                    headers=_build_headers(),
                    timeout=config.REQUEST_TIMEOUT_SECONDS,
                )
                _LAST_REQUEST_TIME = time.monotonic()

            if response.status_code >= 500:
                last_exc = requests.HTTPError(f"5xx: {response.status_code}")
                if attempt == 0:
                    time.sleep(config.RETRY_BACKOFF_SECONDS)
                    continue
                raise last_exc

            _verify_content_type(response)
            return response.json()
        except (requests.RequestException, json.JSONDecodeError, ValueError) as e:
            last_exc = e
            if attempt == 0:
                time.sleep(config.RETRY_BACKOFF_SECONDS)
                continue
            raise

    if last_exc:
        raise last_exc
    raise RuntimeError("unreachable")
