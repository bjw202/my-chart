# coding: utf-8
"""SPEC-DATA-FRESHNESS-001 — 업데이트 종결 상태·캐시 비움·1W 정의 필드·기준선 비교.

AC-DFR-001/002(백엔드 쪽): /api/db/status 스트림의 마지막 프레임이 성공·실패 종결
상태를 담고 기존 5필드를 유지한다. AC-DFR-005: 성공 종결 직전에 분석 캐시가 비워진다.
AC-DFR-010/012: 1W 응답이 정의 식별자·구간을 추가 필드로 실는다. AC-DFR-016:
기준선(DFR_BASELINE_DIR)과 기존 키 값을 비교한다 — 종목 단위 1W 값만 예외(D1=A).

모든 검증은 동결 픽스처만 쓴다. 운영 DB는 열지 않는다(capture 모듈의 격리 단언 재사용).
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CAPTURE_PATH = REPO_ROOT / "scripts" / "spec_checks" / "capture_data_freshness_baseline.py"

# 밀폐 방어(A-2, 2026-12-03) — 결합 실행에서 test_ai_report_service.service_module
# fixture가 sys.modules["my_chart.registry"]에 스텁을 남기는 선존 오염(후속 카드
# 대상)이 있으면, run_requests 안의 지연 `from backend.main import app`이 스텁을
# 다시 임포트해 ImportError로 깨진다. 수집 시점(오염 전)에 한 번 로드해
# sys.modules 캐시에 올려 두면 이후의 from-import가 캐시를 타고 지나간다.
import backend.main  # noqa: F401,E402


def _load_capture_module() -> Any:
    spec = importlib.util.spec_from_file_location("capture_data_freshness_baseline", CAPTURE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# AC-DFR-001 — 성공 종결 프레임
# ---------------------------------------------------------------------------

def _drive_stream(first_only: bool) -> list[dict[str, Any]]:
    """라우터의 SSE 제너레이터를 직접 구동해 프레임을 푼다.

    TestClient 는 비종결 스트림을 끝까지 읽으려 해 매달리므로(전송이 ASGI 앱을
    완주해야 반환한다), body_iterator 를 한 프레임씩 anext 로 구동한다 — yield
    뒤에서 제너레이터가 멈추므로 진행 중 프레임도 안전하게 읽는다.
    """
    import asyncio

    from backend.routers.db import db_status

    async def _run() -> list[dict[str, Any]]:
        resp = await db_status()
        frames: list[dict[str, Any]] = []
        try:
            while True:
                event = await resp.body_iterator.__anext__()
                payload = event["data"] if isinstance(event, dict) else str(event)
                frames.append(json.loads(payload))
                if first_only:
                    break
        except StopAsyncIteration:
            pass
        return frames

    return asyncio.run(_run())


def test_terminal_success_frame_carries_status_and_keeps_fields() -> None:
    """AC-DFR-001(백엔드) — 가짜 성공 업데이트 뒤 마지막 프레임이 성공 종결을 담는다."""
    from backend.services.progress_store import reset_progress, update_progress

    reset_progress()
    update_progress(phase="weekly", progress=10.0, total=2537)
    # 진행 중 프레임 — 첫 프레임만 구동(yield 뒤에서 멈춘다).
    first = _drive_stream(first_only=True)[0]
    assert first["phase"] == "weekly" and first["progress"] == 10.0
    assert first["status"] is None and first["error_message"] is None
    for key in ("phase", "progress", "current_stock", "total", "eta_seconds"):
        assert key in first

    reset_progress()
    update_progress(phase="complete", progress=100.0, done=True)
    frames = _drive_stream(first_only=False)  # 종결 상태라 제너레이터가 스스로 끊긴다
    assert frames[-1]["status"] == "success"
    assert frames[-1]["error_message"] is None


def test_terminal_failure_frame_carries_backend_message() -> None:
    """AC-DFR-002(백엔드) — 실패 종결 프레임이 백엔드 오류 문구를 담는다."""
    from backend.services.progress_store import reset_progress, update_progress

    reset_progress()
    update_progress(phase="error", progress=0.0, done=True, error="weekly fetch failed")
    frames = _drive_stream(first_only=False)
    assert frames[-1]["status"] == "failure"
    assert frames[-1]["error_message"] == "weekly fetch failed"
    for key in ("phase", "progress", "current_stock", "total", "eta_seconds"):
        assert key in frames[-1]  # 기존 필드 5개는 그대로 있다


# ---------------------------------------------------------------------------
# AC-DFR-005 — 분석 캐시 비움
# ---------------------------------------------------------------------------

def test_analysis_cache_clear_returns_fresh_result(monkeypatch) -> None:
    """AC-DFR-005 — clear_cache 뒤 같은 코드 조회가 바뀐 값을 반영한다(캐시 무시)."""
    from backend.services import analysis_service
    from fnguide.dashboard import DashboardResult

    calls: list[str] = []

    def _fake_dashboard(code: str) -> DashboardResult:
        calls.append(code)
        # company_name 으로 "원천이 바뀜"을 관측한다(DashboardResult의 스칼라 필드).
        return DashboardResult(code=code, company_name=f"seq{len(calls)}")

    monkeypatch.setattr(analysis_service, "analyze_dashboard", _fake_dashboard)
    analysis_service._cache.clear()
    first = analysis_service.get_dashboard("005930")
    second = analysis_service.get_dashboard("005930")  # 캐시 적중 — 같은 객체
    assert second.company_name == first.company_name
    assert len(calls) == 1

    analysis_service.clear_cache()  # REQ-DFR-005 비움 수단
    third = analysis_service.get_dashboard("005930")
    assert third.company_name != first.company_name  # 바뀐 원천을 반영한다
    assert len(calls) == 2


def test_db_update_clears_analysis_cache_before_success(monkeypatch) -> None:
    """REQ-DFR-005 배선 — 성공 종결 기록(done=True) **전에** 캐시 비움이 일어난다.

    _run_update 의 적재 단계는 무거우므로 전부 무동작으로 대체하고, update_progress
    호출 순서를 기록해 검증한다."""
    import backend.services.db_service as db_service
    from backend.services import analysis_service, progress_store

    order: list[str] = []
    # db_service 는 import 시 이름을 묶어 두므로(from ... import clear_cache as ...)
    # db_service 모듈 쪽 이름을 patch해야 호출이 기록된다.
    monkeypatch.setattr(db_service, "clear_analysis_cache", lambda: order.append("clear"))
    real_update = progress_store.update_progress
    monkeypatch.setattr(
        db_service, "update_progress",
        lambda **kw: (order.append("done" if kw.get("done") else "progress"),
                      real_update(**kw)))
    monkeypatch.setattr(db_service, "generate_price_db", lambda **kw: None)
    monkeypatch.setattr(db_service, "generate_rs_db", lambda **kw: None)
    monkeypatch.setattr(db_service, "price_daily_db", lambda **kw: None)
    monkeypatch.setattr(db_service, "rebuild_stock_meta", lambda *a, **kw: None)
    progress_store.reset_progress()

    # _run_update는 finally에서 _update_lock을 푼다 — 직접 호출 시 테스트가 먼저 잠근다.
    assert db_service._update_lock.acquire(blocking=False)
    db_service._run_update("/tmp/unused-daily.db", "/tmp/unused-weekly.db")

    assert "clear" in order
    assert order.index("clear") < order.index("done")  # 종결 기록 전에 비움


# ---------------------------------------------------------------------------
# AC-DFR-010/012 — 1W 정의·구간 필드(추가 필드)
# ---------------------------------------------------------------------------

def test_w1_definition_fields_on_stock_level_responses() -> None:
    """AC-DFR-010 — 종목 단위 표면 응답이 trading_days_5와 실제 구간을 실는다."""
    cap = _load_capture_module()
    results, errors = cap.run_requests()
    assert errors == []
    assert {f: s for f, (s, _) in results.items() if s != 200} == {}

    for fname in ("stage-overview-all.json", "market-treemap-1w.json",
                  "stock-bubble-화장품-1w.json"):
        payload = results[fname][1]
        assert payload["w1_definition_id"] == "trading_days_5", fname
        assert payload["w1_window_start"] == "2026-08-04", fname
        assert payload["w1_window_end"] == "2026-08-11", fname
        assert payload["w1_label"], fname


def test_w1_definition_fields_on_sector_level_responses() -> None:
    """AC-DFR-012 — 섹터 표면 응답이 anchor_7d·섹터 라벨·앵커 구간을 실는다."""
    cap = _load_capture_module()
    results, errors = cap.run_requests()
    assert errors == []

    for fname in ("sectors-ranking-all-1w.json", "sectors-bubble-1w-all.json",
                  "sectors-history-1w-all.json"):
        payload = results[fname][1]
        assert payload["w1_definition_id"] == "anchor_7d", fname
        assert payload["w1_label"] == "섹터 1W(7일 기준)", fname
        assert payload["w1_window_start"] == "2026-07-31", fname  # anchor(t,7)
        assert payload["w1_window_end"] == "2026-08-11", fname


# ---------------------------------------------------------------------------
# AC-DFR-016 — 기준선 비교(기존 키 동일, 종목 단위 1W 값만 예외)
# ---------------------------------------------------------------------------

# D1=A 로 값이 바뀌는 것을 화면이 읽는 종목 단위 1W 키 — §E.2 예외 키 목록과 같다.
# (stage: all_stocks[].chg_1w · treemap: price_change · stock bubble: price_change·chg_1w
#  · market: kospi.chg_1w. 섹터 1W 값은 예외가 아니다 — D2=label.)
STOCK_W1_VALUE_KEYS = {"chg_1w", "price_change"}


@pytest.mark.skipif(not os.environ.get("DFR_BASELINE_DIR"),
                    reason="DFR_BASELINE_DIR 미설정 — 기준선 디렉터리를 지정해 실행한다")
def test_existing_fields_unchanged_against_baseline() -> None:
    """AC-DFR-016 — 기준선과 응답을 비교한다. 기존 키 값은 바이트 동일이고,
    신규 키(w1_*·status 등 추가 필드)는 비교에서 제외되며, 종목 단위 1W 값만 예외다."""
    baseline_dir = Path(os.environ["DFR_BASELINE_DIR"])
    assert baseline_dir.exists(), f"기준선 디렉터리 부재: {baseline_dir}"
    cap = _load_capture_module()
    fresh, errors = cap.run_requests()
    assert errors == []

    manifest = json.loads((baseline_dir / "MANIFEST.json").read_text())
    assert manifest["base_sha"] == "3964dee05c8e08a4bec66b6b39c8e12291cb0925"

    diffs: list[str] = []
    for fname in manifest["files"]:
        baseline_payload = json.loads((baseline_dir / fname).read_text())
        fresh_payload = fresh[fname][1]
        _compare(baseline_payload, fresh_payload, fname, "", diffs)
    assert not diffs, "기존 키 값 변화:\n" + "\n".join(diffs)


def _compare(baseline: Any, fresh: Any, fname: str, path: str, diffs: list[str]) -> None:
    if isinstance(baseline, dict) and isinstance(fresh, dict):
        for key, b_val in baseline.items():
            if key not in fresh:
                diffs.append(f"{fname}{path}: 키 소실 {key}")
                continue
            f_val = fresh[key]
            if key in STOCK_W1_VALUE_KEYS:
                continue  # D1=A 예외 — 값은 바뀐다(필드명 유지)
            if key.startswith("w1_"):
                continue  # REQ-DFR-009 추가 필드 — 기준선에는 없다
            _compare(b_val, f_val, fname, f"{path}.{key}", diffs)
    elif isinstance(baseline, list) and isinstance(fresh, list):
        if len(baseline) != len(fresh):
            diffs.append(f"{fname}{path}: 목록 길이 {len(baseline)} → {len(fresh)}")
            return
        for i, (b_item, f_item) in enumerate(zip(baseline, fresh)):
            _compare(b_item, f_item, fname, f"{path}[{i}]", diffs)
    else:
        if baseline != fresh:
            diffs.append(f"{fname}{path}: {baseline!r} → {fresh!r}")


# 스트림 검증은 body_iterator 직접 구동으로 한다(TestClient 비종결 스트림 한계) —
# 공용 client fixture 는 필요 없다.
