"""naver_theme_v2.service 단위 테스트 — AC-1, AC-2, AC-5, AC-6, AC-11, AC-12, AC-13 service-level.

V1 컬럼 세트 정의는 V1 코드 직접 inspection 결과 기준
(backend/services/naver_theme/parser.py + backend/services/naver_theme/analyzer.py).
SPEC acceptance.md v1.0.1 amendment: plan phase 추정 컬럼명(score/rank/rising_count 등)이
V1 실측(change_pct/up_count 등)과 불일치한 사실이 RUN phase에서 발견됨 → V1 실측으로 정정.
"""
from __future__ import annotations

import inspect
import json
import os
import pathlib
import sys
import unittest.mock as mock

import pandas as pd
import pytest

for _mod in ("pykrx", "pykrx.stock"):
    if _mod not in sys.modules:
        import types
        sys.modules[_mod] = types.ModuleType(_mod)

from backend.services.naver_theme_v2 import collect_and_analyze_v2, ThemeAnalysisResult

FIXTURES = pathlib.Path(__file__).parent / "fixtures" / "naver_theme_v2"

# V1 실측 컬럼 세트 (AC-5, AC-12) — V1 build_strong_themes 입력 + V1 parser.py 출력 기준
# V1 themes_df: theme_id, theme_name, change_pct, change_pct_3d, up_count, flat_count, down_count, top_stocks_preview
# V1 stocks_df: theme_id, theme_name, stock_code, stock_name, inclusion_reason, price, change, change_pct, volume, trade_value, per, roe (+ market_cap from enrich_market_cap)
V1_THEMES_COLUMNS = {
    "theme_id", "theme_name", "change_pct", "change_pct_3d",
    "up_count", "flat_count", "down_count",
}
V1_STOCKS_COLUMNS = {
    "theme_id", "theme_name", "stock_code", "stock_name",
    "inclusion_reason", "change_pct", "volume", "trade_value", "market_cap",
}

# Frontend 의존 컬럼 (research.md §3.3) — V1 실측 컬럼명 기준
# V2 parser.py는 V1 호환 alias(change_rate, code, name)도 추가 노출하지만 검증의 source-of-truth는 V1 실측
FRONTEND_THEMES_REQUIRED = {"theme_id", "theme_name", "change_pct"}
FRONTEND_STOCKS_REQUIRED = {
    "theme_id", "theme_name", "stock_code", "stock_name",
    "market_cap", "change_pct", "inclusion_reason",
}


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _mock_list_response(cursor, page_size: int) -> mock.MagicMock:
    """첫 페이지(cursor 없음)에만 데이터(hasNext=false), cursor가 오면 빈 sectors 반환."""
    resp = mock.MagicMock()
    resp.status_code = 200
    resp.headers = {"Content-Type": "application/json; charset=utf-8"}
    if cursor is None:
        resp.json.return_value = _load("list_synthetic.json")
    else:
        resp.json.return_value = {
            "isSuccess": True,
            "detailCode": "ok",
            "message": "OK",
            "result": {"sectors": [], "hasNext": False, "cursor": None},
        }
    return resp


def _mock_detail_response(theme_id: int) -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = 200
    resp.headers = {"Content-Type": "application/json; charset=utf-8"}
    resp.json.return_value = _load("detail_synthetic.json")
    return resp


def _make_service_mock():
    """crawler.fetch_theme_list, crawler.fetch_theme_detail을 fixture로 대체하는 mock context."""
    def side_effect_get(url, params=None, headers=None, timeout=None):
        params = params or {}
        if "sectors/all" in url:
            return _mock_list_response(params.get("cursor"), params.get("pageSize", 50))
        elif "sector/item/list" in url:
            theme_id = int(params.get("sectorCode", 178))
            return _mock_detail_response(theme_id)
        resp = mock.MagicMock()
        resp.status_code = 404
        resp.headers = {"Content-Type": "application/json"}
        resp.json.return_value = {"isSuccess": False, "result": None}
        return resp

    return mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=side_effect_get,
    )


# ---------------------------------------------------------------------------
# 매너 호출 sleep 무력화 (테스트 전용)
#
# 본 파일의 테스트는 HTTP 응답을 전부 목킹하지만, crawler._enforce_sleep_policy()
# 의 time.sleep(REQUEST_SLEEP_SECONDS=0.7) 와 5xx 재시도의
# time.sleep(RETRY_BACKOFF_SECONDS=1.0) 은 목킹 대상이 아니라 실제로 잔다.
# 목킹 요청 6회 × 0.7s ≈ 4.2s/테스트 × 13건 ≈ 60초가 순수 대기였다(2026-08-18 실측).
# 두 상수만 0 으로 monkeypatch 하여 대기를 없앤다 — 프로덕션 코드와 매너 호출
# 정책(REQ-NT2-NF-001)은 변경하지 않으며, monkeypatch 이므로 테스트 종료 시 복원된다.
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _no_request_sleep(monkeypatch):
    from backend.services.naver_theme_v2 import config as _nt2_config

    monkeypatch.setattr(_nt2_config, "REQUEST_SLEEP_SECONDS", 0)
    monkeypatch.setattr(_nt2_config, "RETRY_BACKOFF_SECONDS", 0)


# ---------------------------------------------------------------------------
# AC-1: 시그니처 검증
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_collect_and_analyze_v2_signature():
    """AC-1: 함수 시그니처 — top_n_themes=20, leaders_per_theme=3, skip_details=False."""
    assert callable(collect_and_analyze_v2)

    sig = inspect.signature(collect_and_analyze_v2)
    params = sig.parameters

    assert "top_n_themes" in params
    assert "leaders_per_theme" in params
    assert "skip_details" in params

    assert params["top_n_themes"].default == 20
    assert params["leaders_per_theme"].default == 3
    assert params["skip_details"].default is False


# ---------------------------------------------------------------------------
# AC-2: ThemeAnalysisResult 인스턴스 반환 + data_source
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_collect_and_analyze_v2_returns_result():
    """AC-2: fixture mock 기반. ThemeAnalysisResult 인스턴스, metadata data_source 확인."""
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)

    assert isinstance(result, ThemeAnalysisResult)
    assert isinstance(result.themes_df, pd.DataFrame)
    assert isinstance(result.stocks_df, pd.DataFrame)
    assert isinstance(result.strong_themes_df, pd.DataFrame)
    assert isinstance(result.leaders_df, pd.DataFrame)
    assert isinstance(result.multi_theme_stocks_df, pd.DataFrame)
    assert isinstance(result.metadata, dict)

    assert result.metadata.get("data_source") == "naver_mobile_v2"


# ---------------------------------------------------------------------------
# AC-5: V1 컬럼 100% 보존
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_v1_columns_preserved():
    """AC-5: V2 themes_df, stocks_df가 V1 컬럼을 superset으로 가짐."""
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)

    if not result.themes_df.empty:
        missing_themes = V1_THEMES_COLUMNS - set(result.themes_df.columns)
        assert missing_themes == set(), f"V1 themes 컬럼 누락: {missing_themes}"

    if not result.stocks_df.empty:
        missing_stocks = V1_STOCKS_COLUMNS - set(result.stocks_df.columns)
        assert missing_stocks == set(), f"V1 stocks 컬럼 누락: {missing_stocks}"

    # V2 신규 컬럼 추가 확인
    if not result.themes_df.empty:
        assert "theme_description" in result.themes_df.columns
    if not result.stocks_df.empty:
        assert "stock_description" in result.stocks_df.columns


# ---------------------------------------------------------------------------
# AC-6: errors dict 리스트 shape
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_errors_dict_shape():
    """AC-6: detail fetch를 강제 실패시켜 errors[] 구조 검증."""
    VALID_STAGES = {
        "list_fetch", "detail_fetch", "schema_validation",
        "content_type", "json_decode", "endpoint_drift",
    }

    call_count = {"n": 0}

    def side_effect_get(url, params=None, headers=None, timeout=None):
        params = params or {}
        if "sectors/all" in url:
            return _mock_list_response(params.get("cursor"), 50)
        elif "sector/item/list" in url:
            call_count["n"] += 1
            # 항상 5xx 반환 → service가 errors[]에 기록
            resp = mock.MagicMock()
            resp.status_code = 503
            resp.headers = {"Content-Type": "application/json"}
            resp.json.return_value = _load("error_5xx_response.json")
            return resp
        resp = mock.MagicMock()
        resp.status_code = 404
        resp.headers = {"Content-Type": "application/json"}
        resp.json.return_value = {"isSuccess": False, "result": None}
        return resp

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=side_effect_get,
    ):
        result = collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)

    errors = result.metadata.get("errors", [])
    assert isinstance(errors, list)

    for err in errors:
        assert isinstance(err, dict)
        assert "theme_id" in err
        assert "stage" in err
        assert "reason" in err
        assert err["stage"] in VALID_STAGES
        assert isinstance(err["reason"], str)


# ---------------------------------------------------------------------------
# AC-11: DB mtime 무변경
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_db_mtime_unchanged():
    """AC-11: collect_and_analyze_v2 호출 후 DB mtime 변경 없음 (REQ-NT2-C-004)."""
    db_path = pathlib.Path("Output/stock_data_daily.db")
    mtime_before = db_path.stat().st_mtime if db_path.exists() else 0.0

    with _make_service_mock():
        collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)

    mtime_after = db_path.stat().st_mtime if db_path.exists() else 0.0
    assert mtime_after == mtime_before, (
        f"DB가 수정됨. before={mtime_before}, after={mtime_after}"
    )


# ---------------------------------------------------------------------------
# AC-12: frontend 컬럼 호환성 + dtype
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_frontend_columns_compatibility():
    """AC-12: frontend 의존 컬럼 존재 + theme_id int, market_cap int dtype."""
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)

    assert FRONTEND_THEMES_REQUIRED.issubset(set(result.themes_df.columns))
    assert FRONTEND_STOCKS_REQUIRED.issubset(set(result.stocks_df.columns))

    if not result.themes_df.empty:
        assert pd.api.types.is_integer_dtype(result.themes_df["theme_id"])

    if not result.stocks_df.empty:
        assert pd.api.types.is_integer_dtype(result.stocks_df["market_cap"])


# ---------------------------------------------------------------------------
# AC-13 service level: 5xx 2회 실패 → errors 기록, 예외 X
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_5xx_retry_then_partial_failure():
    """AC-13 service: 2회 모두 5xx 실패 → errors[]에 detail_fetch 기록, 예외 없음."""
    def always_5xx_detail(url, params=None, headers=None, timeout=None):
        params = params or {}
        if "sectors/all" in url:
            return _mock_list_response(params.get("cursor"), 50)
        resp = mock.MagicMock()
        resp.status_code = 503
        resp.headers = {"Content-Type": "application/json"}
        resp.json.return_value = _load("error_5xx_response.json")
        return resp

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=always_5xx_detail,
    ):
        result = collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)

    errors = result.metadata.get("errors", [])
    detail_errors = [e for e in errors if e["stage"] == "detail_fetch"]
    assert len(detail_errors) >= 1, "detail_fetch 실패가 errors[]에 기록되어야 함"


# ---------------------------------------------------------------------------
# SPEC-NAVER-THEME-003 AC-6 ~ AC-10: V1 metadata alias 4 필드 검증
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_metadata_v1_alias_fields_present():
    """AC-6 (SPEC-NT3): V2 metadata에 V1 alias 4 필드 모두 존재 + 기존 4 필드 보존.

    REQ-NT3-005: collected_at, theme_count, stock_count, elapsed_sec 추가.
    REQ-NT3-C-003: 기존 data_source, generated_at, total_themes_seen, errors 보존.
    alias 정합성: collected_at == generated_at, theme_count == total_themes_seen.
    """
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=False)
    metadata = result.metadata

    # V1 alias 4 필드 존재
    assert "collected_at" in metadata
    assert "theme_count" in metadata
    assert "stock_count" in metadata
    assert "elapsed_sec" in metadata

    # 기존 V2 필드 보존 (REQ-NT3-C-003 additive only)
    assert metadata["data_source"] == "naver_mobile_v2"
    assert "generated_at" in metadata
    assert "total_themes_seen" in metadata
    assert "errors" in metadata

    # alias 정합성
    assert metadata["collected_at"] == metadata["generated_at"]
    assert metadata["theme_count"] == metadata["total_themes_seen"]


@pytest.mark.unit
def test_metadata_collected_at_iso8601():
    """AC-7 (SPEC-NT3): collected_at은 ISO-8601 parsable + timezone-aware.

    REQ-NT3-005: str 타입 + datetime.fromisoformat 파싱 가능 + tzinfo 존재.
    """
    from datetime import datetime

    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5)
    collected_at = result.metadata["collected_at"]

    assert isinstance(collected_at, str)
    # Z 접미사를 +00:00으로 교체하여 fromisoformat 호환
    parsed = datetime.fromisoformat(collected_at.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None


@pytest.mark.unit
def test_metadata_stock_count_matches_df():
    """AC-8 (SPEC-NT3): stock_count == len(result.stocks_df).

    REQ-NT3-005: stock_count는 stocks_df 행 수와 일치해야 함.
    """
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5)
    stock_count = result.metadata["stock_count"]
    actual_len = len(result.stocks_df)

    assert isinstance(stock_count, int)
    assert stock_count == actual_len, (
        f"stock_count={stock_count}, len(stocks_df)={actual_len}"
    )


@pytest.mark.unit
def test_metadata_elapsed_sec_positive():
    """AC-9 (SPEC-NT3): elapsed_sec은 float, >= 0.0, < 60.0.

    REQ-NT3-005: time.monotonic() 측정값 — fixture mock이므로 < 60초.
    """
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5)
    elapsed = result.metadata["elapsed_sec"]

    assert isinstance(elapsed, float)
    assert elapsed >= 0.0
    assert elapsed < 60.0


@pytest.mark.unit
def test_strong_themes_has_theme_description():
    """AC-21 (SPEC-NT3 v1.0.4): strong_themes_df의 theme_description이 themes_df와 동일하게 매핑.

    REQ-NT3-014: detail 호출 후 themes_df에 머지된 theme_description이 strong_themes_df에도 매핑되어야 함.
    v1.0.4 amendment 이전: strong_themes_df = build_strong_themes(themes_df, ...)이 detail 머지 전에 빌드되어
    description이 None으로 남는 버그. frontend가 strong_themes를 우선 사용하므로 사용자 화면에 description 미노출.

    fixture: detail_synthetic.json에 sectorDescription="각종 전선 및 전람(電纜)제조 관련 종목 (synthetic)" 채워짐.
    """
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=False)

    # strong_themes_df 컬럼에 theme_description 존재
    assert "theme_description" in result.strong_themes_df.columns

    # themes_df → strong_themes_df 매핑 정합성
    desc_map = result.themes_df.set_index("theme_id")["theme_description"].to_dict()
    for _, row in result.strong_themes_df.iterrows():
        theme_id = row["theme_id"]
        expected = desc_map.get(theme_id)
        actual = row["theme_description"]
        assert actual == expected, (
            f"strong_themes theme_id={theme_id} description mismatch: "
            f"strong={actual!r} vs themes={expected!r}"
        )

    # fixture가 detail에 description을 포함하므로 strong_themes에도 truthy description 1개 이상
    truthy_count = sum(
        1 for desc in result.strong_themes_df["theme_description"] if desc
    )
    assert truthy_count >= 1, (
        "strong_themes_df에 theme_description이 채워진 row가 1개 이상 있어야 함 "
        "(detail fixture sectorDescription이 머지되어야 함)"
    )


@pytest.mark.unit
def test_empty_result_has_v1_alias():
    """AC-10 (SPEC-NT3): 5xx mock으로 _empty_result 경로 강제 — V1 alias 4 필드 zero values.

    REQ-NT3-006: _empty_result()에도 collected_at, theme_count=0, stock_count=0, elapsed_sec>=0.
    errors[]에 최소 1건 기록.
    """
    import requests

    def fake_5xx(*args, **kwargs):
        resp = mock.MagicMock()
        resp.status_code = 503
        resp.headers = {"Content-Type": "application/json"}
        raise requests.HTTPError("503 Service Unavailable")

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=fake_5xx,
    ):
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=False)

    metadata = result.metadata

    # 빈 결과 반환 — 예외 X (REQ-NT2-NF-003 계승)
    assert len(result.themes_df) == 0
    assert len(result.stocks_df) == 0

    # V1 alias 4 필드 모두 존재 (zero values)
    assert metadata["collected_at"]  # truthy ISO string
    assert metadata["theme_count"] == 0
    assert metadata["stock_count"] == 0
    assert metadata["elapsed_sec"] >= 0.0

    # errors 기록됨
    assert len(metadata["errors"]) >= 1


# ---------------------------------------------------------------------------
# 2026-10 라이브 스키마 회귀 — cursor 페이지네이션 (라이브 캡처 fixture 기준)
# ---------------------------------------------------------------------------


def _json_resp(payload: dict) -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = 200
    resp.headers = {"Content-Type": "application/json; charset=utf-8"}
    resp.json.return_value = payload
    return resp


@pytest.mark.unit
def test_list_pagination_follows_cursor():
    """첫 응답의 cursor로 다음 페이지를 받고, hasNext=false에서 멈춘다 (5 + 3 = 8 테마)."""
    first = _load("list_live.json")
    last = _load("list_live_last.json")
    sent_cursors: list = []

    def side_effect_get(url, params=None, headers=None, timeout=None):
        params = params or {}
        if "sectors/all" in url:
            cursor = params.get("cursor")
            sent_cursors.append(cursor)
            if cursor is None:
                return _json_resp(first)
            if cursor == first["result"]["cursor"]:
                return _json_resp(last)
            raise AssertionError(f"unexpected cursor {cursor!r}")
        raise AssertionError("detail은 skip_details=True라 호출되면 안 됨")

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=side_effect_get,
    ):
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=True)

    assert sent_cursors == [None, "Mzc5LDQuMDM"]
    assert result.metadata["errors"] == []
    assert result.metadata["theme_count"] == 8
    assert set(result.themes_df["theme_id"]) == {18, 149, 513, 543, 92, 472, 180, 63}


@pytest.mark.unit
def test_list_pagination_hard_cap():
    """서버가 hasNext=true를 끝없이 돌려줘도 LIST_MAX_PAGES에서 멈춘다."""
    from backend.services.naver_theme_v2 import config as _nt2_config

    template = _load("list_live.json")
    calls = {"n": 0}

    def side_effect_get(url, params=None, headers=None, timeout=None):
        calls["n"] += 1
        payload = json.loads(json.dumps(template))
        # 페이지마다 고유한 테마 코드·cursor를 만들어 중복 없이 끝없는 서버를 흉내낸다
        for i, sec in enumerate(payload["result"]["sectors"]):
            sec["code"] = str(calls["n"] * 100 + i)
        payload["result"]["hasNext"] = True
        payload["result"]["cursor"] = f"c{calls['n']}"
        return _json_resp(payload)

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=side_effect_get,
    ):
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=True)

    assert calls["n"] == _nt2_config.LIST_MAX_PAGES
    assert result.metadata["theme_count"] == 5 * _nt2_config.LIST_MAX_PAGES


# ---------------------------------------------------------------------------
# 라이브 통합 테스트 (T5에서 실행, 여기서는 작성만)
# ---------------------------------------------------------------------------


@pytest.mark.live
def test_collect_and_analyze_v2_live():
    """라이브 mobile API 호출. T5에서 실행 (CI에서는 skip, 로컬에서만)."""
    result = collect_and_analyze_v2(top_n_themes=5, leaders_per_theme=3, skip_details=False)
    assert isinstance(result, ThemeAnalysisResult)
    assert len(result.themes_df) >= 1
    assert result.themes_df["theme_description"].notna().sum() >= 1
    assert result.stocks_df["stock_description"].notna().sum() >= 1


# ---------------------------------------------------------------------------
# SPEC-THEME-TABLE-FIX-001 — AC-TTF-002(상위 N 불변·3일/모멘텀 결측), AC-TTF-009(1)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_strong_themes_order_and_missing_3d_momentum():
    """AC-TTF-002 (REQ-TTF-002·003): 상위 N 순서·집합 불변, 3일·모멘텀은 결측.

    결측 판정은 DataFrame 단계에서 pd.isna로 한다 — is None 금지(숫자 열도 구현에 따라 NaN).
    """
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=True)

    st = result.strong_themes_df

    # (1) [불변] 상위 N 순서: change_pct 내림차순 그대로
    assert st["theme_name"].tolist() == ["전선", "AI 로봇", "2차전지", "보합테마", "하락테마"], (
        f"상위 N 순서가 바뀌었다: {st['theme_name'].tolist()}"
    )

    # (2) 3일 등락률 결측 — 0.0 가짜 값 금지
    assert st["change_pct_3d"].isna().all(), (
        f"change_pct_3d에 결측 아닌 값이 남았다: {st['change_pct_3d'].tolist()}"
    )

    # (3) [대조] 모멘텀점수 결측 — V1 식(analyzer 무수정)이 None 열에서 NaN을 만든다
    assert st["momentum_score"].isna().all(), (
        f"momentum_score에 숫자가 남았다: {st['momentum_score'].tolist()}"
    )


@pytest.mark.unit
def test_strong_themes_carries_top_stocks_preview():
    """AC-TTF-009(1) (REQ-TTF-009): 파서가 만든 top_stocks_preview가 strong_themes에 실린다.

    빈 topItems(402)의 결측 판정은 pd.isna — pandas 3는 문자열 열의 None을 NaN으로 바꾼다.
    """
    with _make_service_mock():
        result = collect_and_analyze_v2(top_n_themes=5, skip_details=True)

    st = result.strong_themes_df
    preview_by_id = st.set_index("theme_id")["top_stocks_preview"]

    assert preview_by_id[178] == "KBI메탈"
    assert preview_by_id[200] == "로봇테크"
    assert preview_by_id[301] == "SK하이닉스"
    assert preview_by_id[503] == "하락종목A"
    assert pd.isna(preview_by_id[402]), (
        f"402의 결측이 아니다: {preview_by_id[402]!r} — pandas가 만든 NaN도 결측으로 판정해야 한다"
    )


# ---------------------------------------------------------------------------
# SPEC-THEME-TAGS-001 AC-TTG-007 [불변] — 기존 스냅샷·quick 경로 무변경 (REQ-TTG-007)
#
# 이 파일의 autouse 고정구(_no_request_sleep)를 그대로 쓴다 — 이 시험은 간격을 판정하지 않는다.
# ---------------------------------------------------------------------------


def _make_25_theme_mock():
    """테마 25개(한 쪽) + 상세는 항상 hasNext=True·cursor 있음.

    현행 서비스는 상세를 한 쪽만 받으므로 테마당 상세 요청 1회다.
    모든 종목 item에 marketValue를 넣어 운영 일봉 DB를 열 일이 없게 한다(§A-5).
    """
    themes = [
        {
            "code": str(100 + i),
            "name": f"테마{i}",
            "changeRate": 5.0,
            "risingCount": 3,
            "unchangedCount": 2,
            "fallingCount": 1,
            "topItems": [],
        }
        for i in range(25)
    ]
    detail_calls: list[dict] = []

    def _resp(body):
        resp = mock.MagicMock()
        resp.status_code = 200
        resp.headers = {"Content-Type": "application/json; charset=utf-8"}
        resp.json.return_value = body
        return resp

    def fake_get(url, params=None, headers=None, timeout=None):
        params = params or {}
        if "sectors/all" in url:
            return _resp({
                "isSuccess": True,
                "result": {"sectors": themes, "hasNext": False, "cursor": None},
            })
        detail_calls.append(dict(params))
        # 다음 쪽이 있다는 응답(hasNext=True·cursor) — 현행 경로는 cursor를 따르지 않는다
        return _resp({
            "isSuccess": True,
            "result": {
                "sectorInfo": {"sectorName": f"테마", "sectorDescription": None},
                "items": [
                    {
                        "itemCode": params["sectorCode"] + "01",
                        "name": "종목A",
                        "marketValue": 1000,
                        "fluctuationsRatio": "1.0",
                        "accumulatedTradingVolume": 10,
                        "accumulatedTradingValue": 100,
                        "description": None,
                    },
                    {
                        "itemCode": params["sectorCode"] + "02",
                        "name": "종목B",
                        "marketValue": 2000,
                        "fluctuationsRatio": "2.0",
                        "accumulatedTradingVolume": 20,
                        "accumulatedTradingValue": 200,
                        "description": None,
                    },
                ],
                "hasNext": True,
                "cursor": "NEXT-CURSOR",
            },
        })

    return mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get",
        side_effect=fake_get,
    ), detail_calls


@pytest.mark.unit
def test_existing_snapshot_requests_and_result_unchanged(monkeypatch):
    """AC-TTG-007 [불변]: 상세 20회·파라미터 BASE와 같고, 열 집합·enrich 호출이 BASE와 같다.

    확인 방법(acceptance.md AC-TTG-007): 같은 시험을 BASE 코드에서 GREEN으로 기록하고,
    수정 뒤 다시 GREEN을 기록한다. 기존 스냅샷의 50개 잘림이 그대로 남는 것(상세 1쪽)이 정상이다.
    """
    detail_mock, detail_calls = _make_25_theme_mock()

    enrich_calls: list = []

    def fake_enrich(df, db_path):
        enrich_calls.append(db_path)
        return df

    monkeypatch.setattr(
        "backend.services.naver_theme_v2.service.enrich_market_cap", fake_enrich
    )

    with detail_mock:
        result = collect_and_analyze_v2()

    # 상세 요청은 상위 20 테마당 1회씩 정확히 20회
    assert len(detail_calls) == 20
    # 모든 상세 요청의 파라미터가 BASE 시점과 같다 — cursor 없음, page=1, pageSize=50
    for params in detail_calls:
        assert "cursor" not in params
        assert params["page"] == 1
        assert params["pageSize"] == 50
        assert params["sectorType"] == "theme"
        assert params["sectorSortType"] == "CHANGE_RATE"

    # 열 집합과 값이 BASE 시점과 같다 (V1 실측 컬럼 세트)
    assert set(result.themes_df.columns) >= V1_THEMES_COLUMNS
    assert set(result.stocks_df.columns) >= V1_STOCKS_COLUMNS
    assert len(result.themes_df) == 25
    assert len(result.stocks_df) == 40  # 20 테마 × 2종목 — 상세 1쪽(50개 잘림은 Q6대로 유지)
    assert set(result.leaders_df.columns) == {
        "theme_id", "theme_name", "rank", "stock_code", "stock_name",
        "leader_score", "change_pct", "volume", "market_cap", "trade_value",
    }
    assert set(result.multi_theme_stocks_df.columns) == {
        "stock_code", "stock_name", "theme_names", "theme_count", "avg_change_pct",
    }
    # 종목 코드가 테마마다 다르므로 multi_theme_stocks는 비어 있다 (BASE와 같은 값)
    assert len(result.multi_theme_stocks_df) == 0
    # enrich_market_cap 대역 호출 0회 — 모든 item에 marketValue가 있었다
    assert enrich_calls == []


@pytest.mark.unit
def test_existing_quick_path_makes_zero_detail_requests(monkeypatch):
    """AC-TTG-007 [불변]: quick 모드는 상세 요청 0회다(수정 뒤에도)."""
    detail_mock, detail_calls = _make_25_theme_mock()

    def fake_enrich(df, db_path):
        raise AssertionError("quick 경로는 enrich_market_cap을 부르지 않는다")

    monkeypatch.setattr(
        "backend.services.naver_theme_v2.service.enrich_market_cap", fake_enrich
    )

    with detail_mock:
        result = collect_and_analyze_v2(skip_details=True)

    assert len(detail_calls) == 0
    assert len(result.themes_df) == 25
    assert len(result.stocks_df) == 0
    assert len(result.leaders_df) == 0
