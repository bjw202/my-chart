"""naver_theme_v2.crawler 단위 테스트 — AC-7, AC-8, AC-13.

requests.Session.get을 mock하여 네트워크 없이 동작 검증.
"""
from __future__ import annotations

import json
import pathlib
import sys
import threading
import time
import unittest.mock as mock

import pytest

for _mod in ("pykrx", "pykrx.stock"):
    if _mod not in sys.modules:
        import types
        sys.modules[_mod] = types.ModuleType(_mod)

from backend.services.naver_theme_v2 import crawler
from backend.services.naver_theme_v2 import config

FIXTURES = pathlib.Path(__file__).parent / "fixtures" / "naver_theme_v2"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _ok_list_response() -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = 200
    resp.headers = {"Content-Type": "application/json; charset=utf-8"}
    resp.json.return_value = _load("list_synthetic.json")
    return resp


def _ok_detail_response() -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = 200
    resp.headers = {"Content-Type": "application/json; charset=utf-8"}
    resp.json.return_value = _load("detail_synthetic.json")
    return resp


def _err_5xx_response(status: int = 503) -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = status
    resp.headers = {"Content-Type": "application/json; charset=utf-8"}
    resp.json.return_value = _load("error_5xx_response.json")
    return resp


# ---------------------------------------------------------------------------
# AC-7: 모바일 UA + Referer + Accept 헤더 검증
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_crawler_headers_anonymous():
    """AC-7: Cookie/Authorization 없음. User-Agent에 iPhone+Mobile 포함. Referer, Accept 검증."""
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        return_value=_ok_list_response(),
    ) as mocked_get:
        crawler.fetch_theme_list(page_size=50)

    call_args = mocked_get.call_args
    sent_headers = call_args.kwargs.get("headers", {})

    assert "User-Agent" in sent_headers
    assert "iPhone" in sent_headers["User-Agent"]
    assert "Mobile" in sent_headers["User-Agent"]

    assert "Referer" in sent_headers
    assert sent_headers["Referer"] == "https://m.stock.naver.com/domestic/home/theme/daily"

    assert "Accept" in sent_headers
    assert "application/json" in sent_headers["Accept"]

    # Cookie/Authorization 절대 없음 (REQ-NT2-C-001)
    assert "Cookie" not in sent_headers
    assert "Authorization" not in sent_headers


# ---------------------------------------------------------------------------
# AC-8: sleep ≥ 0.7s between consecutive requests
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_crawler_sleep_policy():
    """AC-8: 연속 호출 사이 sleep ≥ 0.7s 검증."""
    call_times: list[float] = []

    def fake_get(*args, **kwargs):
        call_times.append(time.monotonic())
        resp = mock.MagicMock()
        resp.status_code = 200
        resp.headers = {"Content-Type": "application/json"}
        resp.json.return_value = _load("list_synthetic.json")
        return resp

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=fake_get,
    ):
        crawler.fetch_theme_list(page_size=50)
        crawler.fetch_theme_list(cursor="Mzc5LDQuMDM", page_size=50)

    assert len(call_times) == 2
    gap = call_times[1] - call_times[0]
    assert gap >= config.REQUEST_SLEEP_SECONDS, (
        f"Sleep between requests must be >= {config.REQUEST_SLEEP_SECONDS}s, got {gap:.3f}s"
    )


# ---------------------------------------------------------------------------
# AC-13: 5xx retry 동작
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_crawler_5xx_retry_then_success():
    """AC-13 Case A: 첫 호출 503 → 두 번째 호출 200 → call_count==2, 결과 반환."""
    call_count = {"n": 0}

    def fake_get(*args, **kwargs):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return _err_5xx_response(503)
        return _ok_detail_response()

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=fake_get,
    ):
        result = crawler.fetch_theme_detail(theme_id=178)

    assert call_count["n"] == 2
    assert result is not None
    assert result.get("isSuccess") is True


@pytest.mark.unit
def test_crawler_5xx_persistent_raise():
    """AC-13 Case B: 2회 모두 503 → exception raise (service.py가 catch)."""
    def always_5xx(*args, **kwargs):
        return _err_5xx_response(503)

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=always_5xx,
    ):
        with pytest.raises(Exception):
            crawler.fetch_theme_detail(theme_id=178)


# ---------------------------------------------------------------------------
# Content-Type 검증
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_crawler_content_type_validation():
    """Content-Type이 application/json이 아니면 ValueError 발생."""
    def html_response(*args, **kwargs):
        resp = mock.MagicMock()
        resp.status_code = 200
        resp.headers = {"Content-Type": "text/html; charset=utf-8"}
        resp.json.return_value = {}
        return resp

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=html_response,
    ):
        with pytest.raises(ValueError):
            crawler.fetch_theme_list(page_size=50)


# ---------------------------------------------------------------------------
# 2026-10 라이브 스키마 회귀 — list 페이지네이션이 page 번호 → cursor로 바뀜
# (라이브 실측: page=2는 page=1과 50/50 동일 항목 반환, cursor는 다음 50건 반환)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_fetch_theme_list_first_page_has_no_cursor():
    """첫 페이지 호출은 cursor·page 파라미터 없이 보낸다."""
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        return_value=_ok_list_response(),
    ) as mocked_get:
        crawler.fetch_theme_list()

    sent = mocked_get.call_args.kwargs["params"]
    assert "cursor" not in sent
    assert "page" not in sent
    assert sent["pageSize"] == config.LIST_PAGE_SIZE


@pytest.mark.unit
def test_fetch_theme_list_sends_cursor():
    """다음 페이지 호출은 직전 응답의 cursor를 query param으로 되돌려 보낸다."""
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        return_value=_ok_list_response(),
    ) as mocked_get:
        crawler.fetch_theme_list(cursor="Mzc5LDQuMDM")

    sent = mocked_get.call_args.kwargs["params"]
    assert sent["cursor"] == "Mzc5LDQuMDM"
    assert "page" not in sent


# ---------------------------------------------------------------------------
# SPEC-THEME-TAGS-001 — 상세 호출의 cursor 인자 (REQ-TTG-001·007)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_fetch_theme_detail_without_cursor_sends_base_params():
    """cursor를 주지 않으면 BASE 시점과 같은 파라미터다(REQ-TTG-007 무변경)."""
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        return_value=_ok_detail_response(),
    ) as mocked_get:
        crawler.fetch_theme_detail(theme_id=178)

    sent = mocked_get.call_args.kwargs["params"]
    assert "cursor" not in sent
    assert sent["page"] == 1
    assert sent["pageSize"] == config.DETAIL_PAGE_SIZE
    assert sent["sectorType"] == "theme"
    assert sent["sectorCode"] == "178"


@pytest.mark.unit
def test_fetch_theme_detail_sends_cursor_keeps_page():
    """다음 쪽 요청은 cursor를 되돌려 보내고, page 값은 바꾸지 않는다."""
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        return_value=_ok_detail_response(),
    ) as mocked_get:
        crawler.fetch_theme_detail(theme_id=178, cursor="MTIzNzAw")

    sent = mocked_get.call_args.kwargs["params"]
    assert sent["cursor"] == "MTIzNzAw"
    assert sent["page"] == 1


@pytest.mark.unit
def test_detail_requests_keep_process_wide_interval_under_two_threads():
    """AC-TTG-006 (가): 두 스레드가 동시에 요청해도 연속 두 요청 간격이 설정 값 이상이다.

    판정 전에 설정 값 > 0을 단언하고 기준값은 그 시점 설정에서 읽는다(§A AC-TTG-006).
    """
    monkey_sleep = 0.05
    import backend.services.naver_theme_v2.config as nt2_config

    old_sleep, old_backoff = nt2_config.REQUEST_SLEEP_SECONDS, nt2_config.RETRY_BACKOFF_SECONDS
    nt2_config.REQUEST_SLEEP_SECONDS = monkey_sleep
    nt2_config.RETRY_BACKOFF_SECONDS = 0
    try:
        assert nt2_config.REQUEST_SLEEP_SECONDS > 0
        threshold = nt2_config.REQUEST_SLEEP_SECONDS

        call_times: list[float] = []
        times_lock = threading.Lock()

        def fake_get(*args, **kwargs):
            with times_lock:
                call_times.append(time.monotonic())
            resp = mock.MagicMock()
            resp.status_code = 200
            resp.headers = {"Content-Type": "application/json"}
            resp.json.return_value = _load("detail_synthetic.json")
            return resp

        def worker() -> None:
            for i in range(5):
                crawler.fetch_theme_detail(theme_id=100 + i)

        with mock.patch(
            "backend.services.naver_theme_v2.crawler.requests.Session.get",
            side_effect=fake_get,
        ):
            threads = [threading.Thread(target=worker) for _ in range(2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

        assert len(call_times) == 10
        ordered = sorted(call_times)
        gaps = [b - a for a, b in zip(ordered, ordered[1:])]
        shortest = min(gaps)
        assert shortest >= threshold, f"최단 간격 {shortest:.4f}s < {threshold}s"
    finally:
        nt2_config.REQUEST_SLEEP_SECONDS = old_sleep
        nt2_config.RETRY_BACKOFF_SECONDS = old_backoff
