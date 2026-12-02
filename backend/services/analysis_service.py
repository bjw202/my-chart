"""Analysis service: call analyze_dashboard with TTL caching.

Bridges backend API to fnguide.dashboard.analyze_dashboard.
Cache: TTLCache(maxsize=100, ttl=300) — 5 minute TTL per stock code.
"""

from __future__ import annotations

import logging

from cachetools import TTLCache, cached

from fnguide.dashboard import DashboardResult, analyze_dashboard

logger = logging.getLogger(__name__)

# @MX:NOTE: [AUTO] TTL cache: 100 stock codes, 5 minute expiry
_cache: TTLCache[str, DashboardResult] = TTLCache(maxsize=100, ttl=300)


def clear_cache() -> None:
    """SPEC-DATA-FRESHNESS-001 REQ-DFR-005 — DB 업데이트 성공 종결 직전에 비운다.

    db_service._run_update 가 성공 종결 상태를 진행 저장소에 기록하기 **전에** 호출한다.
    그래야 종결 프레임을 받은 클라이언트의 재조회가 바뀐 DB를 읽는다.
    """
    _cache.clear()


@cached(cache=_cache)
def get_dashboard(code: str) -> DashboardResult:
    """Fetch and cache dashboard result for the given stock code.

    Args:
        code: 6-digit KRX stock code.

    Returns:
        DashboardResult from analyze_dashboard.

    Raises:
        ValueError: if code format is invalid.
        ConnectionError: if FnGuide crawling fails.
        Exception: propagated from analyze_dashboard on unexpected errors.
    """
    logger.info("Computing dashboard for %s (cache miss)", code)
    return analyze_dashboard(code)
