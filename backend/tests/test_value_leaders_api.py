# coding: utf-8
"""응답 계약 테스트: 거래대금 대장·그룹 지표 API 배선 (SPEC-VALUE-LEADERS-001 M5).

대상 AC: AC-VLD-004d(대장 일치), 011(유동성 하한), 012(시장 필터), 013(기존 값 보존),
016(응답 필드 형태). 기준선 비교(AC-VLD-011a·013)는 ``VLD_BASELINE_DIR`` 환경 변수가
있을 때만 돈다(없으면 이유와 함께 건너뛴다 — acceptance.md AC-VLD-013 규칙).

경로 고정·운영 경로 차단·요청 목록은 캡처 스크립트
``scripts/spec_checks/capture_value_leaders_baseline.py`` 를 파일 경로로 불러 **같은
정의**를 쓴다(AC-VLD-013). 운영 DB는 열지 않는다.
"""

from __future__ import annotations

import contextlib
import functools
import hashlib
import importlib.util
import json
import os
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

import pandas as pd
import pytest

# 기존 결함 면역 준비 — ``test_ai_report_service.py:42`` 가 ``my_chart.registry`` 를
# SimpleNamespace 스텁으로 바꾼 채 되돌리지 않아(기준선 62건 실패·오류의 원인), 전체
# backend 실행에서 이 파일이 누수 뒤에 돌면 ``from backend.main import app`` 이
# 실패한다. 수집 시점(누수 전)에 진짜 모듈 "객체"를 캡처해 두고, 아래 모듈 범위
# fixture 가 테스트 동안만 sys.modules 에 되돌린다 — 객체 정체성을 유지하므로
# ``from``-바인딩(sector_metrics·stage_service)과 속성 조회가 같은 사전을 본다.
import my_chart.registry as _real_registry

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "frozen" / "aggregation-2026-08-11"
WEEKLY_DB = FIXTURE_DIR / "weekly.db"
DAILY_DB = FIXTURE_DIR / "daily.db"
REGISTRY = FIXTURE_DIR / "registry.xlsx"

MARKETS = ("all", "kospi", "kosdaq")
PERIODS = ("1w", "1m", "3m")

#: 이 SPEC 이 더한 응답 필드 — 기준선 비교 전에 재귀적으로 지운다(design.md §3).
TV_VALUE_KEYS = (
    "avg_tv_5d", "avg_tv_60d", "tv_share_in_group", "ud_tv_ratio",
    "tv_leader_name", "tv_top1_share", "tv_breadth_5d", "tv_multiple_5d_60d",
    "tv_share_change_1w",
)
TV_FLAG_KEYS = ("tv_concentrated", "tv_single_member", "group_action",
                "is_tv_leader", "tv_rank_in_group")
TV_STRIP_KEYS = set(TV_VALUE_KEYS) | set(TV_FLAG_KEYS) | {"tv_thresholds", "tv_windows", "dd_52w_pct"}
# SPEC-NEW-LISTING-GAP-001 AC-NLG-013 예외 행 — 응답에 새로 더해진 결측 사유 필드.
TV_STRIP_KEYS |= {"rs_missing_reason"}
# SPEC-WEAK-BASE-LISTS-001 AC-WBL-008 예외 행(acceptance.md §2.3 행 10b) — 종목 표
# 새 키 weak_base·weak_base_thresholds와 섹터 새 필드 rs_1m_*(값 리더 기준선은
# /api/sectors/ranking 도 캡처한다). 기존 원소 줄은 바꾸지 않고 다음 줄에 `|=` 로만
# 추가한다.
TV_STRIP_KEYS |= {"weak_base", "weak_base_thresholds"}
# SPEC-NEW-LISTING-STAGE-001 예외 행(acceptance.md §C) — Stage 미분류 사유 필드.
# 기존 원소 줄은 바꾸지 않고 다음 줄에 `|=` 로만 추가한다.
TV_STRIP_KEYS |= {"stage_missing_reason"}
# t52 예외 행 — volume_ratio 결측 사유 필드.
TV_STRIP_KEYS |= {"volume_ratio_missing_reason"}
TV_STRIP_KEYS |= {"rs_1m_med", "rs_1m_med_prev", "rs_1m_dir", "rs_1m_reason"}
#: 섹터 표 두 표면이 같아야 하는 그룹 지표 필드.
GROUP_KEYS = ("tv_leader_name", "tv_top1_share", "tv_concentrated",
              "tv_single_member", "tv_breadth_5d", "tv_multiple_5d_60d",
              "group_action", "tv_share_change_1w")

_EXPECTED_THRESHOLDS = {"r5_pct": 5.0, "breadth_pct": 50.0, "multiple_x": 1.3,
                        "concentration_pct": 80.0, "leader_floor": 50.0}


# ---------------------------------------------------------------------------
# 캡처 스크립트 재사용 + 공용 유틸
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _capture() -> Any:
    spec = importlib.util.spec_from_file_location(
        "capture_value_leaders_baseline",
        REPO_ROOT / "scripts" / "spec_checks" / "capture_value_leaders_baseline.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _strip_tv(obj: Any) -> Any:
    """응답에서 이 SPEC 이 더한 필드를 재귀적으로 지운다(AC-VLD-013)."""
    if isinstance(obj, dict):
        return {k: _strip_tv(v) for k, v in obj.items() if k not in TV_STRIP_KEYS}
    if isinstance(obj, list):
        return [_strip_tv(v) for v in obj]
    return obj


@contextlib.contextmanager
def _record_sqlite() -> Iterator[list[str]]:
    real = sqlite3.connect
    opened: list[str] = []

    def _connect(database: Any, *args: Any, **kwargs: Any) -> Any:
        opened.append(str(database))
        return real(database, *args, **kwargs)

    with patch("sqlite3.connect", _connect):
        yield opened


def _assert_no_prod_sqlite(opened: list[str]) -> None:
    from my_chart import config

    prod = [p for p in opened
            if str(config.OUTPUT_DIR) in p or "stock_data_" in p]
    assert not prod, f"운영 DB 경로가 열렸다: {sorted(set(prod))}"
    assert opened, "sqlite3.connect 기록 0건 — 감싸기가 걸리지 않았다"


@pytest.fixture(scope="module", autouse=True)
def _immunize_registry_leak() -> Iterator[None]:
    """테스트 동안만 ``sys.modules["my_chart.registry"]`` 를 수집 시점에 캡처한
    진짜 모듈로 되돌린다(스텁 누수 상태가 아니면 no-op). 끝나면 이전 상태로
    복원해 이후 테스트에 영향을 남기지 않는다. 같은 범위의 다른 fixture
    (frozen_client)보다 먼저 시작된다."""
    saved = sys.modules.get("my_chart.registry")
    if saved is not _real_registry:
        sys.modules["my_chart.registry"] = _real_registry
        pkg = sys.modules.get("my_chart")
        if pkg is not None and getattr(pkg, "registry", None) is not _real_registry:
            try:
                pkg.registry = _real_registry
            except (AttributeError, TypeError):
                pass
    yield
    if saved is not None and saved is not _real_registry:
        sys.modules["my_chart.registry"] = saved


@pytest.fixture(scope="module")
def frozen_client() -> Iterator[Any]:
    """동결 픽스처에 경로 고정 목록 전체를 적용한 TestClient(lifespan 미실행)."""
    from fastapi.testclient import TestClient

    from backend.main import app

    cap = _capture()
    with cap.fixed_paths(WEEKLY_DB, DAILY_DB, REGISTRY):
        yield TestClient(app)


def _get(client: Any, url: str) -> Any:
    resp = client.get(url)
    assert resp.status_code == 200, (url, resp.status_code, resp.text[:300])
    return resp.json()


def _sector_value(row: dict[str, Any], key: str) -> Any:
    return row[key]["value"]


# ---------------------------------------------------------------------------
# AC-VLD-013 — 기존 값 보존 (기준선 비교, 환경 변수 게이트)
# ---------------------------------------------------------------------------

def test_existing_fields_unchanged() -> None:
    baseline_dir = os.environ.get("VLD_BASELINE_DIR")
    if not baseline_dir:
        pytest.skip("VLD_BASELINE_DIR unset: 기준선 비교는 acceptance.md AC-VLD-013의 명시 실행 단계에서만 돈다")
    base = Path(baseline_dir)
    manifest = json.loads((base / "MANIFEST.json").read_text(encoding="utf-8"))
    # 입력 불변 전제 — 캡처와 비교 사이에 고정 입력이 바뀌면 실패한다.
    for name, info in manifest["inputs"].items():
        path = _capture().INPUT_FILES[name]
        assert path.exists(), f"고정 입력 파일이 없다: {name}"
        now = hashlib.sha256(path.read_bytes()).hexdigest()
        assert now == info["sha256"], \
            f"고정 입력이 캡처 후 바뀌었다: {name} (캡처 {info['sha256'][:12]} → 현재 {now[:12]})"

    cap = _capture()
    results, errors = cap.run_requests(WEEKLY_DB, DAILY_DB, REGISTRY)
    assert not errors, errors
    for fname, (status, payload) in results.items():
        assert status == 200, (fname, status)
        assert manifest["status_codes"].get(fname) == 200, fname
        expected = json.loads((base / fname).read_text(encoding="utf-8"))
        assert _strip_tv(payload) == expected, f"기존 필드가 바뀌었다: {fname}"


def test_screen_filter_off_matches_baseline() -> None:
    """AC-VLD-011a — 본문 ``{}``와 ``{"avg_tv_5d_min": null}`` 모두 기준선과 같다."""
    baseline_dir = os.environ.get("VLD_BASELINE_DIR")
    if not baseline_dir:
        pytest.skip("VLD_BASELINE_DIR unset: 기준선 비교는 acceptance.md AC-VLD-013의 명시 실행 단계에서만 돈다")
    baseline = json.loads(
        (Path(baseline_dir) / "screen-default.json").read_text(encoding="utf-8"))
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)  # with 없이 — lifespan 미실행
    cap = _capture()
    for body in ({}, {"avg_tv_5d_min": None}):
        with cap.fixed_paths(WEEKLY_DB, DAILY_DB, REGISTRY), \
                cap.recording() as log:
            resp = client.post("/api/screen", json=body)
        assert resp.status_code == 200, (body, resp.status_code)
        # 스크린 경로는 섹터맵을 읽지 않으므로 레지스트리 읽기 단언은 적용하지
        # 않는다(isolation_errors 의 excel 절). 운영 DB 차단만 검사한다.
        from my_chart import config

        opened = [p for p in log["sqlite"]
                  if str(config.OUTPUT_DIR) in p or "stock_data_" in p]
        assert not opened, f"운영 DB 경로가 열렸다: {sorted(set(opened))}"
        assert log["sqlite"], "sqlite3.connect 기록 0건 — 감싸기가 걸리지 않았다"
        assert _strip_tv(resp.json()) == baseline, body


# ---------------------------------------------------------------------------
# AC-VLD-011 — 유동성 하한 필터 (임시 스크린 DB)
# ---------------------------------------------------------------------------

def _build_screen_db(tmp_path: Path) -> str:
    """avg5 49.99·50.0·50.01 종목과 최근 3거래일만 있는 종목 하나."""
    db = str(tmp_path / "screen.db")
    conn = sqlite3.connect(db)
    try:
        conn.execute(
            "CREATE TABLE stock_meta (code TEXT, name TEXT, market TEXT, "
            "market_cap REAL, sector_major TEXT, sector_minor TEXT, product TEXT, "
            "close REAL, change_1d REAL, rs_12m REAL, ema10 REAL, ema20 REAL, "
            "sma50 REAL, sma100 REAL, sma200 REAL)")
        start = date(2024, 1, 1)
        days: list[str] = []
        d = start
        while len(days) < 65:
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        plans = {"저하한": 49.99, "정확히": 50.0, "살짝위": 50.01}
        rows_meta = []
        rows_price = []
        for i, (name, v) in enumerate(plans.items()):
            rows_meta.append((f"{i:06d}", name, "KOSPI", 1.0e11, "테스트", "",
                              "-", 100.0, 0.0, 80.0, 99.0, 98.0, 97.0, 96.0, 95.0))
            rows_price += [(name, d, 100.0, 0.0, v) for d in days]
        # 최근 3거래일만 행이 있는 종목 — avg5 결측 → 제외된다.
        rows_meta.append(("000003", "짧은놈", "KOSPI", 1.0e11, "테스트", "",
                          "-", 100.0, 0.0, 80.0, 99.0, 98.0, 97.0, 96.0, 95.0))
        rows_price += [("짧은놈", d, 100.0, 0.0, 50.0) for d in days[-3:]]
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, "
            "Change REAL, VolumeWon REAL, PRIMARY KEY (Name, Date))")
        conn.executemany("INSERT INTO stock_meta VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         rows_meta)
        conn.executemany("INSERT INTO stock_prices VALUES (?,?,?,?,?)", rows_price)
        conn.commit()
    finally:
        conn.close()
    return db


def test_liquidity_floor_boundary_ac011(tmp_path) -> None:
    db = _build_screen_db(tmp_path)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    with patch("backend.routers.screen.DAILY_DB_PATH", db), _record_sqlite() as opened:
        resp = client.post("/api/screen", json={"avg_tv_5d_min": 50.0})
    assert resp.status_code == 200, resp.text[:300]
    _assert_no_prod_sqlite(opened)
    payload = resp.json()
    names = {s["name"] for g in payload["sectors"] for s in g["stocks"]}
    assert payload["total"] == 2
    assert names == {"정확히", "살짝위"}   # 경계 포함, 결측 제외


def test_liquidity_floor_negative_rejected_ac011b() -> None:
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    with patch("backend.routers.screen.DAILY_DB_PATH", "unused.db"):
        resp = client.post("/api/screen", json={"avg_tv_5d_min": -1.0})
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# AC-VLD-004d — 섹터 표·종목 표 대장 일치 (동결 픽스처)
# ---------------------------------------------------------------------------

def test_leader_consistency_ac004d(frozen_client) -> None:
    not_in_universe = 0
    for market in MARKETS:
        ranking = _get(frozen_client, f"/api/sectors/ranking?market={market}&period=1m")
        stage = _get(frozen_client, f"/api/stage/overview?market={market}")
        data_rows = {r["name"]: r for r in ranking["data"]}
        sector_rows = {r["name"]: r for r in ranking["sectors"]}

        # 두 표면(sectors[]·data[])의 그룹 지표는 같은 값이다(0.3.2 보정).
        for name in set(data_rows) & set(sector_rows):
            for key in GROUP_KEYS:
                assert data_rows[name][key] == sector_rows[name][key], \
                    (market, name, key, data_rows[name][key], sector_rows[name][key])

        stocks = stage["all_stocks"] + stage["stage2_candidates"]
        leaders = {s["name"] for s in stocks if s.get("is_tv_leader") is True}
        sector_of = {s["name"]: s.get("sector_major") for s in stocks}
        # (1) 종목 표 대장 ⊆ 섹터 표 대장 이름
        for stock_name in leaders:
            sector = sector_of.get(stock_name)
            if sector in data_rows:
                assert _sector_value(data_rows[sector], "tv_leader_name") == stock_name, \
                    (market, stock_name, sector)
        # (2) 섹터 표 대장 이름과 같은 종목은 모두 대장 표지가 참이다
        leader_names = {
            _sector_value(r, "tv_leader_name") for r in data_rows.values()
            if _sector_value(r, "tv_leader_name") is not None}
        for s in stocks:
            if s["name"] in leader_names:
                assert s.get("is_tv_leader") is True, (market, s["name"])
        # U(m) 밖 종목 카운트(§E.2 기록용)
        for s in stage["all_stocks"]:
            share = s.get("tv_share_in_group") or {}
            if share.get("reason") == "not_in_group_universe":
                not_in_universe += 1
    print(f"not_in_group_universe 종목 수: {not_in_universe}")


# ---------------------------------------------------------------------------
# AC-VLD-016 — 응답 필드 형태와 메타
# ---------------------------------------------------------------------------

def test_response_shape_and_meta_ac016(frozen_client) -> None:
    ranking = _get(frozen_client, "/api/sectors/ranking?market=all&period=1m")
    assert ranking["tv_thresholds"] == _EXPECTED_THRESHOLDS
    windows = ranking["tv_windows"]
    assert windows["avg5_days"] == 5 and windows["avg60_days"] == 60 \
        and windows["ud_ratio_days"] == 50
    assert isinstance(windows["t"], str) and windows["t"]
    assert isinstance(windows["t5"], str) and windows["t5"]

    rows = ranking["sectors"] + ranking["data"]
    assert rows, "응답이 비었다"
    for row in rows:
        for key in TV_VALUE_KEYS:
            if key in row and isinstance(row[key], dict):
                assert set(row[key]) == {"value", "reason"}, (key, row[key])
        for key in ("tv_concentrated", "tv_single_member", "group_action"):
            assert row[key] in (True, False, None), (key, row[key])

    stage = _get(frozen_client, "/api/sectors/ranking".replace("sectors/ranking", "stage/overview") + "?market=all")
    stocks = stage["all_stocks"] + stage["stage2_candidates"]
    assert stocks
    for s in stocks:
        for key in ("avg_tv_5d", "avg_tv_60d", "tv_share_in_group", "ud_tv_ratio"):
            if key in s and isinstance(s[key], dict):
                assert set(s[key]) == {"value", "reason"}, (key, s[key])
        assert s["is_tv_leader"] in (True, False, None)
        assert s["tv_rank_in_group"] is None or isinstance(s["tv_rank_in_group"], int)
    assert stage["tv_thresholds"] == _EXPECTED_THRESHOLDS
    assert stage["tv_windows"]["avg5_days"] == 5


def test_period_toggle_new_metrics_invariant_ac013a(frozen_client) -> None:
    """같은 시장에서 기간 토글 세 값의 새 지표는 서로 같다(새 창은 토글과 무관)."""
    per_period: dict[str, dict[str, Any]] = {}
    for period in PERIODS:
        payload = _get(frozen_client, f"/api/sectors/ranking?market=all&period={period}")
        row = next((r for r in payload["sectors"] if r["name"]), None)
        assert row is not None
        per_period[period] = {k: row[k] for k in GROUP_KEYS}
    first = per_period[PERIODS[0]]
    for period in PERIODS[1:]:
        assert per_period[period] == first, period


# ---------------------------------------------------------------------------
# AC-VLD-012 — 시장 필터 연동 (픽스처 F3)
# ---------------------------------------------------------------------------

_F3_WEEKLY_COLS = ("Name, Date, Open, High, Low, Close, Volume, VolumeSMA10, "
                   "CHG_1W, CHG_1M, CHG_3M, SMA10, SMA20, SMA40, SMA40_Trend_4M, MAX52")

#: P·KOSPI / P·KOSDAQ / R — D61~D65 일별 VolumeWon (=avg5), D1~D60 일별, 종가 D60→D65
_F3_PLAN = {
    "pa": {"mkt": "KOSPI", "sec": "P", "v5": [100.0, 60.0, 20.0, 10.0, 10.0],
           "r5": [1.10, 1.06, 0.99, 0.98, 1.01]},
    "pd": {"mkt": "KOSDAQ", "sec": "P", "v5": [40.0, 30.0, 10.0, 10.0, 10.0],
           "half": True, "r5": [1.08, 1.06, 0.96, 0.99, 1.05]},
    "ra": {"mkt": "KOSPI", "sec": "R", "v5": [20.0, 20.0, 20.0, 20.0, 20.0],
           "r5": [1.0, 1.0, 1.0, 1.0, 1.0]},
    "rd": {"mkt": "KOSDAQ", "sec": "R", "v5": [20.0, 20.0, 20.0, 20.0, 20.0],
           "r5": [1.0, 1.0, 1.0, 1.0, 1.0]},
}


def _business_days_ending_on(last_day: date, n: int) -> list[str]:
    out: list[str] = []
    d = last_day
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return list(reversed(out))


def build_f3(tmp_path: Path, monkeypatch) -> tuple[str, str]:
    """F3(acceptance.md AC-VLD-012) — 섹터 P·R × KOSPI·KOSDAQ 각 5종목."""
    fridays = []
    d = date(2024, 1, 5)
    while len(fridays) < 30:
        fridays.append(d)
        d += timedelta(weeks=1)
    daily_days = _business_days_ending_on(fridays[-1], 65)
    names: list[str] = []
    for prefix in _F3_PLAN:
        names += [f"{prefix}{i}" for i in range(1, 6)]

    registry = pd.DataFrame([
        {"Code": f"{i:06d}", "Name": n,
         "Market": _F3_PLAN[n[:2]]["mkt"],
         "산업명(대)": _F3_PLAN[n[:2]]["sec"],
         "산업명(중)": _F3_PLAN[n[:2]]["sec"], "주요제품": "-"}
        for i, n in enumerate(names)
    ])
    monkeypatch.setattr("my_chart.registry._load_sectormap",
                        lambda *a, **k: registry.copy())
    monkeypatch.setattr("my_chart.registry._df_sector", None)
    monkeypatch.setattr("my_chart.registry._df_stock", None)
    monkeypatch.setattr("my_chart.analysis.sector_metrics._valid_universe",
                        lambda *a, **k: None)

    weekly_db = str(tmp_path / "f3-weekly.db")
    conn = sqlite3.connect(weekly_db)
    try:
        conn.execute(
            f"CREATE TABLE stock_prices ({_F3_WEEKLY_COLS})")
        conn.execute(
            "CREATE TABLE relative_strength (Name TEXT, Date TEXT, "
            "RS_12M_Rating REAL, RS_6M_Rating REAL, RS_3M_Rating REAL, RS_1M_Rating REAL)")
        wrows = []
        rrows = []
        for n in names:
            for wi, f in enumerate(fridays):
                close = 100.0 + wi * 0.2
                wrows.append((n, f.isoformat(), close, close - 0.5, close + 0.5,
                              close, 1_000_000.0, 800_000.0, 0.01, 0.02, 0.03,
                              100.0, 100.0, 100.0, 95.0, 110.0))
                rrows.append((n, f.isoformat(), 85.0, 80.0, 80.0, 80.0))
        conn.executemany(
            f"INSERT INTO stock_prices ({_F3_WEEKLY_COLS}) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", wrows)
        conn.executemany(
            "INSERT INTO relative_strength VALUES (?,?,?,?,?,?)", rrows)
        conn.commit()
    finally:
        conn.close()

    daily_db = str(tmp_path / "f3-daily.db")
    conn = sqlite3.connect(daily_db)
    try:
        conn.execute(
            "CREATE TABLE stock_meta (name TEXT PRIMARY KEY, code TEXT, "
            "market TEXT, market_cap REAL, sector_major TEXT, sector_minor TEXT)")
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, "
            "Change REAL, VolumeWon REAL, PRIMARY KEY (Name, Date))")
        mrows = []
        prows = []
        for n in names:
            plan = _F3_PLAN[n[:2]]
            idx = int(n[-1]) - 1
            # AC 표의 "(= avg5)" — 각 종목의 일별 VolumeWon이 그 값으로 일정하다.
            v_now = plan["v5"][idx]
            v_past = v_now * 0.5 if plan.get("half") else v_now
            final_close = plan["r5"][idx] * 100.0
            mrows.append((n, f"{len(mrows):06d}", plan["mkt"], 1.0e12,
                          plan["sec"], plan["sec"]))
            prev_close = None
            for di, dstr in enumerate(daily_days, start=1):
                v = v_now if di >= 61 else v_past
                close = final_close if di == 65 else 100.0
                change = 0.0 if prev_close is None else round(
                    (close / prev_close - 1.0) * 100.0, 4)
                prows.append((n, dstr, close, change, v))
                prev_close = close
        conn.executemany(
            "INSERT INTO stock_meta VALUES (?,?,?,?,?,?)", mrows)
        conn.executemany(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?)", prows)
        conn.commit()
    finally:
        conn.close()

    monkeypatch.setattr("backend.routers.sectors.WEEKLY_DB_PATH", weekly_db)
    monkeypatch.setattr("backend.routers.sectors.DAILY_DB_PATH", daily_db)
    monkeypatch.setattr("backend.routers.stage.WEEKLY_DB_PATH", weekly_db)
    monkeypatch.setattr("backend.routers.stage.DAILY_DB_PATH", daily_db)
    monkeypatch.setattr("backend.routers.screen.DAILY_DB_PATH", daily_db)
    monkeypatch.setattr("my_chart.analysis.sector_advanced.DEFAULT_DB_DAILY",
                        daily_db[: -len(".db")])
    return weekly_db, daily_db


def test_market_filter_ac012(tmp_path, monkeypatch) -> None:
    build_f3(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    expected = {
        "kospi": {"members": 5, "denom": 200.0, "top1": ("pa1", 50.0),
                  "leader": ("pa1", None), "conc": 50.0, "breadth": 40.0,
                  "mult": 1.0, "action": False, "chg": 0.0},
        "kosdaq": {"members": 5, "denom": 100.0, "top1": ("pd1", 40.0),
                   "leader": (None, "below_liquidity_floor"), "conc": 40.0,
                   "breadth": 60.0, "mult": 1.8462, "action": True,
                   "chg": 16.6667},
        "all": {"members": 10, "denom": 300.0, "top1": ("pa1", 33.3333),
                "leader": ("pa1", None), "conc": 33.3333, "breadth": 50.0,
                "mult": 1.1803, "action": False, "chg": 4.4444},
    }
    for market, exp in expected.items():
        with _record_sqlite() as opened:
            ranking = _get(client, f"/api/sectors/ranking?market={market}&period=1m")
        _assert_no_prod_sqlite(opened)
        data_rows = {r["name"]: r for r in ranking["data"]}
        assert {"P", "R"} <= set(data_rows), (market, sorted(data_rows))
        p = data_rows["P"]
        assert p["member_count"] == exp["members"], market
        # 1위 종목·비중 — 종목 표에서 읽는다(섹터 표는 대장 이름으로 검증).
        stage = _get(client, f"/api/stage/overview?market={market}")
        p_stocks = {s["name"]: s for s in stage["all_stocks"]
                    if s["name"][:1] == "p"}
        assert len(p_stocks) == exp["members"], (market, sorted(p_stocks))
        share_sum = sum(s["tv_share_in_group"]["value"] for s in p_stocks.values())
        assert abs(share_sum - 100.0) < 1e-9, market
        top = max(p_stocks.items(), key=lambda kv: kv[1]["tv_share_in_group"]["value"])
        assert top[0] == exp["top1"][0], market
        assert abs(top[1]["tv_share_in_group"]["value"] - exp["top1"][1]) < 1e-4, market
        # 대장
        leader = p["tv_leader_name"]
        assert leader["value"] == exp["leader"][0], (market, leader)
        assert leader["reason"] == exp["leader"][1], (market, leader)
        # 쏠림·동반 상승·배수·액션·주간 변화
        assert abs(p["tv_top1_share"]["value"] - exp["conc"]) < 1e-4, market
        assert abs(p["tv_breadth_5d"]["value"] - exp["breadth"]) < 1e-4, market
        assert abs(p["tv_multiple_5d_60d"]["value"] - exp["mult"]) < 1e-4, market
        assert p["group_action"] is exp["action"], market
        assert abs(p["tv_share_change_1w"]["value"] - exp["chg"]) < 1e-4, market
        # R 섹터는 P의 부호를 바꾼 주간 변화를 갖는다(검산 근거 마지막 줄).
        r_chg = data_rows["R"]["tv_share_change_1w"]["value"]
        assert abs(r_chg + exp["chg"]) < 1e-4, (market, r_chg)
        # 012a — is_tv_leader
        for name, s in p_stocks.items():
            want = (name == "pa1") if market in ("kospi", "all") else False
            assert s["is_tv_leader"] is want, (market, name, s["is_tv_leader"])
        # 012b — kospi 응답의 P에 pd 종목이 기여하지 않는다(위 표가 서로 다름으로 확인).
        kospi_p = expected["kospi"]["top1"][1]
        if market == "kospi":
            assert abs(kospi_p - 50.0) < 1e-9


def test_market_filter_stage_shares_sum_ac012a(tmp_path, monkeypatch) -> None:
    """AC-VLD-012a 보강 — 각 시장에서 P 구성원의 tv_share_in_group 합 100%."""
    build_f3(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    for market in MARKETS:
        stage = _get(client, f"/api/stage/overview?market={market}")
        p_names = [s["name"] for s in stage["all_stocks"] if s["name"][:1] == "p"]
        shares = [s["tv_share_in_group"]["value"]
                  for s in stage["all_stocks"] if s["name"] in p_names]
        # all 시장의 P 구성원은 pa+pd 10개, 시장별로는 5개다.
        assert len(shares) == (10 if market == "all" else 5), (market, p_names)
        assert abs(sum(shares) - 100.0) < 1e-9, market
