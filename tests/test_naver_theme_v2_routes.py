"""naver_theme_v2 routes 단위 테스트 — AC-9, AC-10, AC-14.

FastAPI TestClient + inspect.getsource 기반. 네트워크 없음.
"""
from __future__ import annotations

import inspect
import re
import sys

import pytest

for _mod in ("pykrx", "pykrx.stock"):
    if _mod not in sys.modules:
        import types
        sys.modules[_mod] = types.ModuleType(_mod)


# ---------------------------------------------------------------------------
# AC-9: V2 라우터 등록 확인
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_v2_routes_registered():
    """AC-9: /api/themes/v2/snapshot GET, /api/themes/v2/quick GET 존재 확인."""
    from backend.main import app

    routes = [(r.path, r.methods) for r in app.routes if hasattr(r, "path")]

    assert any(
        path == "/api/themes/v2/snapshot" and "GET" in (methods or set())
        for path, methods in routes
    ), f"V2 snapshot 라우트 없음. 등록된 routes={[r[0] for r in routes]}"

    assert any(
        path == "/api/themes/v2/quick" and "GET" in (methods or set())
        for path, methods in routes
    ), f"V2 quick 라우트 없음. 등록된 routes={[r[0] for r in routes]}"


# ---------------------------------------------------------------------------
# AC-10: V1 라우터 무수정
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_v1_routes_unchanged():
    """AC-10: /api/themes/snapshot, /api/themes/quick — V1 endpoint 그대로 존재."""
    from backend.main import app

    routes = [
        (r.path, list(r.methods or set()), r.endpoint.__name__)
        for r in app.routes
        if hasattr(r, "path")
    ]

    v1_snapshot = [r for r in routes if r[0] == "/api/themes/snapshot"]
    v1_quick = [r for r in routes if r[0] == "/api/themes/quick"]

    assert len(v1_snapshot) == 1, f"/api/themes/snapshot 라우트 없음. routes={[r[0] for r in routes]}"
    assert len(v1_quick) == 1, f"/api/themes/quick 라우트 없음. routes={[r[0] for r in routes]}"

    assert "GET" in v1_snapshot[0][1]
    assert "GET" in v1_quick[0][1]

    # V1 endpoint 함수명 확인 (V1 ship 시점 기준)
    assert v1_snapshot[0][2] == "themes_snapshot", (
        f"V1 endpoint 함수명이 변경됨: {v1_snapshot[0][2]}"
    )
    assert v1_quick[0][2] == "themes_quick", (
        f"V1 endpoint 함수명이 변경됨: {v1_quick[0][2]}"
    )


# ---------------------------------------------------------------------------
# AC-14: endpoint URL이 config 상수로부터 사용됨
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_endpoint_url_from_config_only():
    """AC-14: config.py에 4개 상수 정의 확인 + crawler/service에 inline URL 없음."""
    from backend.services.naver_theme_v2 import config, crawler, service

    # 4개 상수 존재 + 값 확인
    assert hasattr(config, "NAVER_MOBILE_BASE_URL")
    assert hasattr(config, "NAVER_MOBILE_FRONT_API_PREFIX")
    assert hasattr(config, "LIST_ENDPOINT_PATH")
    assert hasattr(config, "DETAIL_ENDPOINT_PATH")

    assert config.NAVER_MOBILE_BASE_URL == "https://m.stock.naver.com"
    assert config.NAVER_MOBILE_FRONT_API_PREFIX == "/front-api"
    assert config.LIST_ENDPOINT_PATH == "/stock/sectors/all"
    assert config.DETAIL_ENDPOINT_PATH == "/domestic/sector/item/list"

    # crawler.py에 inline URL hardcoded 없음
    crawler_source = inspect.getsource(crawler)
    forbidden_in_crawler = re.findall(
        r'"https?://(?:m\.stock|api\.stock|finance)\.naver\.com[^\"]*"',
        crawler_source,
    )
    assert forbidden_in_crawler == [], (
        f"crawler.py에 inline URL 발견: {forbidden_in_crawler}"
    )

    # service.py에 inline URL hardcoded 없음
    service_source = inspect.getsource(service)
    forbidden_in_service = re.findall(
        r'"https?://(?:m\.stock|api\.stock|finance)\.naver\.com[^\"]*"',
        service_source,
    )
    assert forbidden_in_service == [], (
        f"service.py에 inline URL 발견: {forbidden_in_service}"
    )


@pytest.mark.unit
def test_no_inline_url_in_crawler_service():
    """AC-14 강화: crawler, service 소스 내 naver.com URL literal 0건."""
    from backend.services.naver_theme_v2 import crawler, service

    pattern = re.compile(
        r'"https?://[a-z.]*naver\.com[^\"]*"'
    )

    crawler_matches = pattern.findall(inspect.getsource(crawler))
    service_matches = pattern.findall(inspect.getsource(service))

    assert crawler_matches == [], f"crawler.py inline URL: {crawler_matches}"
    assert service_matches == [], f"service.py inline URL: {service_matches}"


# ---------------------------------------------------------------------------
# SPEC-THEME-TABLE-FIX-001 — AC-TTF-003(결측의 직렬화), AC-TTF-009(2)(두 응답이 대표종목을 싣는다)
# ---------------------------------------------------------------------------


def _fixture_service_result():
    """AC-TTF-003 Given: list_synthetic.json을 실제 파서로 파싱해 V1 build_strong_themes를 거친 결과.

    결측은 손으로 쓴 float('nan')이 아니라 pandas·V1 분석기가 만든 그대로여야 한다
    (문자열 열 NaN은 pandas가, momentum_score NaN은 V1 분석기가 만든다 — spec.md §1.4 M2, plan-audit N1).
    """
    import json
    import pathlib

    import pandas as pd

    from backend.services.naver_theme.analyzer import build_strong_themes
    from backend.services.naver_theme.service import ThemeAnalysisResult
    from backend.services.naver_theme_v2.parser import parse_theme_list

    fixtures = pathlib.Path(__file__).parent / "fixtures" / "naver_theme_v2"
    data = json.loads((fixtures / "list_synthetic.json").read_text(encoding="utf-8"))

    themes_df = pd.DataFrame(parse_theme_list(data))
    strong = build_strong_themes(themes_df, top_n=5)
    return ThemeAnalysisResult(
        themes_df=themes_df,
        stocks_df=pd.DataFrame(),
        strong_themes_df=strong,
        leaders_df=pd.DataFrame(),
        multi_theme_stocks_df=pd.DataFrame(),
        metadata={
            "data_source": "naver_mobile_v2",
            "generated_at": "2026-12-02T00:00:00+00:00",
            "collected_at": "2026-12-02T00:00:00+00:00",
            "total_themes_seen": len(themes_df),
            "theme_count": len(themes_df),
            "stock_count": 0,
            "elapsed_sec": 0.1,
            "errors": [],
        },
    )


def _minimal_app(monkeypatch, result):
    """FastAPI()에 themes router만 올린 최소 앱 — backend.main의 lifespan을 타지 않는다."""
    from fastapi import FastAPI

    from backend.routers import themes as themes_router

    monkeypatch.setattr(themes_router, "collect_and_analyze_v2", lambda *a, **k: result)
    app = FastAPI()
    app.include_router(themes_router.router)
    return app


def _strict_json_loads(text: str):
    """NaN·Infinity 토큰이 응답 본문에 하나라도 있으면 실패하는 json.loads."""
    import json

    def _reject(token: str):
        raise AssertionError(f"응답에 NaN/Infinity 토큰이 있다: {token}")

    return json.loads(text, parse_constant=_reject)


@pytest.mark.unit
def test_v2_routes_serialize_nan_as_null(monkeypatch):
    """AC-TTF-003 (REQ-TTF-004): 결측(NaN)이 있어도 v2 라우트는 HTTP 200 + JSON null을 낸다.

    숫자 열(change_pct_3d·momentum_score)뿐 아니라 문자열 열(top_stocks_preview, 테마 402)의
    NaN도 null이어야 한다 — pandas 3는 문자열 열의 None도 NaN으로 만든다(plan-audit D2).
    """
    from fastapi.testclient import TestClient

    app = _minimal_app(monkeypatch, _fixture_service_result())
    client = TestClient(app)

    for path in ("/themes/v2/snapshot", "/themes/v2/quick"):
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: HTTP {resp.status_code}"

        payload = _strict_json_loads(resp.text)
        strong = {row["theme_id"]: row for row in payload["strong_themes"]}

        row = strong[178]
        assert row["change_pct_3d"] is None, f"{path}: change_pct_3d={row['change_pct_3d']!r}"
        assert row["momentum_score"] is None, f"{path}: momentum_score={row['momentum_score']!r}"
        assert strong[402]["top_stocks_preview"] is None, (
            f"{path}: top_stocks_preview(402)={strong[402]['top_stocks_preview']!r}"
        )


@pytest.mark.unit
def test_v2_routes_nan_free_input_unchanged(monkeypatch):
    """AC-TTF-003(4) [불변]: NaN 없는 입력의 응답은 변경 전과 같다 — 정수는 정수, 문자열은 문자열."""
    import pandas as pd
    from fastapi.testclient import TestClient

    from backend.services.naver_theme.analyzer import build_strong_themes
    from backend.services.naver_theme.config import MOMENTUM_WEIGHT_1D, MOMENTUM_WEIGHT_3D
    from backend.services.naver_theme.service import ThemeAnalysisResult

    rows = [
        {"theme_id": 1, "theme_name": "테마A", "change_pct": 5.0, "change_rate": 5.0,
         "change_pct_3d": 2.0, "up_count": 10, "flat_count": 2, "down_count": 1,
         "theme_description": "설명", "top_stocks_preview": "종목A, 종목B"},
        {"theme_id": 2, "theme_name": "테마B", "change_pct": -3.0, "change_rate": -3.0,
         "change_pct_3d": -1.0, "up_count": 1, "flat_count": 1, "down_count": 8,
         "theme_description": "설명2", "top_stocks_preview": "종목C"},
    ]
    themes_df = pd.DataFrame(rows)
    result = ThemeAnalysisResult(
        themes_df=themes_df,
        stocks_df=pd.DataFrame(),
        strong_themes_df=build_strong_themes(themes_df, top_n=5),
        leaders_df=pd.DataFrame(),
        multi_theme_stocks_df=pd.DataFrame(),
        metadata={
            "data_source": "naver_mobile_v2",
            "generated_at": "x",
            "collected_at": "x",
            "total_themes_seen": 2,
            "theme_count": 2,
            "stock_count": 0,
            "elapsed_sec": 0.1,
            "errors": [],
        },
    )
    app = _minimal_app(monkeypatch, result)
    client = TestClient(app)

    resp = client.get("/themes/v2/snapshot")
    assert resp.status_code == 200

    strong = {row["theme_id"]: row for row in resp.json()["strong_themes"]}
    a = strong[1]
    assert isinstance(a["theme_id"], int), f"theme_id 타입이 바뀌었다: {type(a['theme_id'])}"
    assert isinstance(a["up_count"], int), f"up_count 타입이 바뀌었다: {type(a['up_count'])}"
    assert isinstance(a["change_pct"], float)
    assert a["change_pct_3d"] == 2.0
    assert a["theme_description"] == "설명"
    assert a["top_stocks_preview"] == "종목A, 종목B"
    expected_momentum = 5.0 * MOMENTUM_WEIGHT_1D + 2.0 * MOMENTUM_WEIGHT_3D
    assert a["momentum_score"] == pytest.approx(expected_momentum)


@pytest.mark.unit
def test_v2_responses_carry_top_stocks_preview(monkeypatch):
    """AC-TTF-009(2)(3) (REQ-TTF-009): snapshot·quick 두 응답 모두 대표종목을 싣는다."""
    from fastapi.testclient import TestClient

    expected = {178: "KBI메탈", 200: "로봇테크", 301: "SK하이닉스", 503: "하락종목A", 402: None}
    app = _minimal_app(monkeypatch, _fixture_service_result())
    client = TestClient(app)

    for path in ("/themes/v2/snapshot", "/themes/v2/quick"):
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: HTTP {resp.status_code}"

        payload = _strict_json_loads(resp.text)
        strong = {row["theme_id"]: row for row in payload["strong_themes"]}
        assert set(strong) == set(expected), f"{path}: strong_themes 집합 불일치"

        for theme_id, want in expected.items():
            assert "top_stocks_preview" in strong[theme_id], (
                f"{path}: theme {theme_id}에 top_stocks_preview 키가 없다"
            )
            got = strong[theme_id]["top_stocks_preview"]
            if want is None:
                assert got is None, f"{path}: theme {theme_id}의 결측이 null이 아니다: {got!r}"
            else:
                assert got == want, f"{path}: theme {theme_id}: {got!r} != {want!r}"


# ---------------------------------------------------------------------------
# SPEC-THEME-TAGS-001 AC-TTG-009 [대조] — 태그·수집 엔드포인트 (REQ-TTG-011·015)
#
# §A-5: 라우터만 붙인 FastAPI() 앱 + with 없는 TestClient(lifespan 미기동),
# 수집 함수는 호출 기록 대역으로 바꿔 시험 중 진짜 수집 스레드가 돌지 않게 한다.
# ---------------------------------------------------------------------------


def _tags_status(state: str = "done") -> dict:
    return {
        "state": state,
        "started_at": "2026-12-02T15:00:00+09:00" if state != "idle" else None,
        "finished_at": "2026-12-02T15:30:00+09:00" if state in ("done", "failed") else None,
        "themes_read": 265 if state == "done" else 0,
        "link_count": 6559 if state == "done" else 0,
        "error_count": 2 if state == "done" else 0,
        "failure_reason": None,
    }


def _stored_result() -> dict:
    return {
        "completed_at": "2026-12-02T15:30:00+09:00",
        "themes_read": 2,
        "link_count": 4,
        "errors": [],
        "links": [
            {"stock_code": "311690", "theme_id": 178, "theme_name": "가테마", "members": 30},
            {"stock_code": "311690", "theme_id": 200, "theme_name": "나테마", "members": 12},
            {"stock_code": "311690", "theme_id": 301, "theme_name": "다테마", "members": 90},
            {"stock_code": "005930", "theme_id": 178, "theme_name": "가테마", "members": 30},
        ],
    }


def _tags_app(monkeypatch, *, stored, status):
    from fastapi import FastAPI

    from backend.routers import themes as themes_router
    from backend.services.naver_theme_v2 import stock_tags

    monkeypatch.setattr(stock_tags, "read_tags", lambda: stored)
    monkeypatch.setattr(stock_tags, "get_status", lambda: dict(status))
    app = FastAPI()
    app.include_router(themes_router.router)
    return app


@pytest.mark.unit
def test_stock_tags_endpoint_returns_grouped_tags_with_status(monkeypatch):
    """AC-TTG-009 (가): 저장된 결과를 종목 코드별로 묶고 상태를 함께 돌려준다."""
    from fastapi.testclient import TestClient

    app = _tags_app(monkeypatch, stored=_stored_result(), status=_tags_status("done"))
    client = TestClient(app)

    resp = client.get("/themes/v2/stock-tags")
    assert resp.status_code == 200
    payload = _strict_json_loads(resp.text)  # NaN 토큰 없음

    tags = payload["tags"]
    assert set(tags) == {"311690", "005930"}
    assert len(tags["311690"]) == 3
    entry = tags["311690"][0]
    assert set(entry) == {"theme_id", "theme_name", "members"}
    assert entry["members"] == 30
    assert payload["completed_at"] == "2026-12-02T15:30:00+09:00"
    status = payload["status"]
    assert status["state"] == "done"
    assert status["finished_at"] == "2026-12-02T15:30:00+09:00"
    assert status["error_count"] == 2


@pytest.mark.unit
def test_stock_tags_endpoint_empty_when_nothing_stored(monkeypatch):
    """AC-TTG-009 (나): 저장이 없으면 오류 응답이 아니라 200 빈 결과다."""
    from fastapi.testclient import TestClient

    app = _tags_app(monkeypatch, stored=None, status=_tags_status("idle"))
    client = TestClient(app)

    resp = client.get("/themes/v2/stock-tags")
    assert resp.status_code == 200
    payload = _strict_json_loads(resp.text)
    assert payload["tags"] == {}
    assert payload["completed_at"] is None
    assert payload["status"]["state"] == "idle"


def _collect_app(monkeypatch, *, status):
    from fastapi import FastAPI

    from backend.routers import themes as themes_router
    from backend.services.naver_theme_v2 import stock_tags

    calls: list[int] = []

    def fake_run_collection():
        calls.append(1)

    monkeypatch.setattr(stock_tags, "run_collection", fake_run_collection)
    monkeypatch.setattr(stock_tags, "get_status", lambda: dict(status))
    monkeypatch.setattr(stock_tags, "read_tags", lambda: None)
    app = FastAPI()
    app.include_router(themes_router.router)
    return app, calls


@pytest.mark.unit
def test_collect_start_returns_202_and_runs_once(monkeypatch):
    """AC-TTG-009 (다): idle에서 시작 요청은 202·본문 상태 running·수집 1회다."""
    from fastapi.testclient import TestClient

    app, calls = _collect_app(monkeypatch, status=_tags_status("idle"))
    client = TestClient(app)

    resp = client.post("/themes/v2/stock-tags/collect")
    assert resp.status_code == 202  # 409가 아니다
    payload = _strict_json_loads(resp.text)
    assert payload["status"]["state"] == "running"
    assert len(calls) == 1

    status_resp = client.get("/themes/v2/stock-tags/status")
    assert status_resp.status_code == 200
    status_payload = _strict_json_loads(status_resp.text)
    assert "links" not in status_payload  # 상태 엔드포인트는 연결 목록 없이 필드만
    for key in ("state", "started_at", "finished_at", "themes_read", "link_count", "error_count", "failure_reason"):
        assert key in status_payload["status"]


@pytest.mark.unit
def test_collect_start_while_running_does_not_start_second(monkeypatch):
    """AC-TTG-009 (라): 이미 수집 중이면 새 수집을 만들지 않고 202·running을 돌려준다."""
    from fastapi.testclient import TestClient

    app, calls = _collect_app(monkeypatch, status=_tags_status("running"))
    client = TestClient(app)

    resp = client.post("/themes/v2/stock-tags/collect")
    assert resp.status_code == 202  # 409가 아니다
    payload = _strict_json_loads(resp.text)
    assert payload["status"]["state"] == "running"
    assert len(calls) == 0  # 수집 함수 호출 기록이 늘지 않는다


@pytest.mark.unit
def test_stock_tags_routes_registered_in_main_app():
    """새 엔드포인트 3개가 main 앱에 /api 접두로 등록된다."""
    from backend.main import app

    routes = [(r.path, getattr(r, "methods", None)) for r in app.routes if hasattr(r, "path")]
    for path, method in (
        ("/api/themes/v2/stock-tags", "GET"),
        ("/api/themes/v2/stock-tags/collect", "POST"),
        ("/api/themes/v2/stock-tags/status", "GET"),
    ):
        assert any(
            p == path and method in (m or set()) for p, m in routes
        ), f"{method} {path} 라우트 없음"
