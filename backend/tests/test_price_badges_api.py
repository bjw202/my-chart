# coding: utf-8
"""응답 계약 테스트: 가격 구조 배지 API 배선 (SPEC-PRICE-BADGES-001 M4·M5).

대상 AC: AC-PBG-001(판정 근거), 002(기존 값 보존 — 골든 비교), 007(라)(열 없음
결측), 011(임계값 메타), 014(예외 격리·조회 횟수 상한), 016(호환성).
기준선 비교(AC-PBG-002)는 ``PBG_BASELINE_DIR`` 환경 변수가 있을 때만 돈다(없으면
이유와 함께 건너뛴다 — acceptance.md 규칙).

경로 고정·운영 경로 차단·요청 목록은 캡처 스크립트
``scripts/spec_checks/capture_price_badges_baseline.py`` 를 파일 경로로 불러 **같은
정의**를 쓴다. 운영 DB는 열지 않는다.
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

# 기존 결함 면역 준비 — ``test_ai_report_service.py`` 가 ``my_chart.registry`` 를
# SimpleNamespace 스텁으로 바꾼 채 되돌리지 않는 누수가 있다(t34 전례). 수집 시점에
# 진짜 모듈 "객체"를 캡처해 두고, 모듈 범위 fixture 가 테스트 동안만 되돌린다.
import my_chart.registry as _real_registry

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "frozen" / "aggregation-2026-08-11"
WEEKLY_DB = FIXTURE_DIR / "weekly.db"
DAILY_DB = FIXTURE_DIR / "daily.db"
REGISTRY = FIXTURE_DIR / "registry.xlsx"

MARKETS = ("all", "kospi", "kosdaq")

#: 이 SPEC 이 더한 응답 필드 — 기준선 비교 전에 재귀적으로 지운다(AC-PBG-002).
PBG_STRIP_KEYS = {"stage_basis", "weekly30", "overheat", "pbg_thresholds", "dd_52w_pct"}
# SPEC-NEW-LISTING-GAP-001 AC-NLG-013 예외 행 — 응답에 새로 더해진 결측 사유 필드.
PBG_STRIP_KEYS |= {"rs_missing_reason"}
# SPEC-WEAK-BASE-LISTS-001 AC-WBL-008 예외 행(acceptance.md §2.3 행 10) — 새 응답
# 최상위·종목 키. 기존 원소 줄은 바꾸지 않고 다음 줄에 `|=` 로만 추가한다.
PBG_STRIP_KEYS |= {"weak_base", "weak_base_thresholds"}
# SPEC-NEW-LISTING-STAGE-001 예외 행(acceptance.md §C) — Stage 미분류 사유 필드.
# 기존 원소 줄은 바꾸지 않고 다음 줄에 `|=` 로만 추가한다.
PBG_STRIP_KEYS |= {"stage_missing_reason"}
# t52 예외 행 — volume_ratio 결측 사유 필드.
PBG_STRIP_KEYS |= {"volume_ratio_missing_reason"}


# ---------------------------------------------------------------------------
# 캡처 스크립트 재사용 + 공용 유틸
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _capture() -> Any:
    spec = importlib.util.spec_from_file_location(
        "capture_price_badges_baseline",
        REPO_ROOT / "scripts" / "spec_checks" / "capture_price_badges_baseline.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _strip_pbg(obj: Any) -> Any:
    """응답에서 이 SPEC 이 더한 필드를 재귀적으로 지운다(AC-PBG-002)."""
    if isinstance(obj, dict):
        return {k: _strip_pbg(v) for k, v in obj.items() if k not in PBG_STRIP_KEYS}
    if isinstance(obj, list):
        return [_strip_pbg(v) for v in obj]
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
    복원해 이후 테스트에 영향을 남기지 않는다."""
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


# ---------------------------------------------------------------------------
# AC-PBG-002 — 기존 값 불변: 골든 비교 (환경 변수 게이트)
# ---------------------------------------------------------------------------

def test_existing_fields_unchanged() -> None:
    baseline_dir = os.environ.get("PBG_BASELINE_DIR")
    if not baseline_dir:
        pytest.skip("PBG_BASELINE_DIR unset: 기준선 비교는 acceptance.md AC-PBG-002의 명시 실행 단계에서만 돈다")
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
        assert _strip_pbg(payload) == expected, f"기존 필드가 바뀌었다: {fname}"


# ---------------------------------------------------------------------------
# 합성 픽스처 — AC-PBG-001·011·014
# ---------------------------------------------------------------------------

_PBG_WEEKLY_DDL = (
    "Name TEXT, Date TEXT, Open REAL, High REAL, Low REAL, Close REAL, "
    "Volume REAL, VolumeSMA10 REAL, CHG_1W REAL, CHG_1M REAL, CHG_3M REAL, "
    "SMA10 REAL, SMA20 REAL, SMA30 REAL, SMA40 REAL, "
    "SMA40_Trend_1M REAL, SMA40_Trend_4M REAL, MAX52 REAL"
)
_PBG_WEEKLY_NAMES = (
    "Name, Date, Open, High, Low, Close, Volume, VolumeSMA10, CHG_1W, CHG_1M, "
    "CHG_3M, SMA10, SMA20, SMA30, SMA40, SMA40_Trend_1M, SMA40_Trend_4M, MAX52"
)


def _fridays(n: int) -> list[date]:
    out: list[date] = []
    d = date(2024, 1, 5)
    while len(out) < n:
        out.append(d)
        d = date.fromordinal(d.toordinal() + 7)
    return out


def build_pbg_fixture(
    tmp_path: Path, monkeypatch: Any, *, n_extra: int = 0,
    slope_column: float = 0.25, tag: str = "a",
) -> tuple[str, str]:
    """배지 API 픽스처 — 종목 A + 필러 종목 n_extra 개.

    A의 기준(마지막) 주봉 행: Close=120, SMA10=110, SMA40=100,
    SMA40_Trend_4M=slope_column(저장 열 — AC-PBG-001 근거), SMA30=105.
    16주 전 SMA40=60 을 두어 기울기를 막대에서 다시 계산하는 되돌림과 갈라놓는다.
    일봉: A의 FromSMA50=81.78, CHG_3M=0.55. ``tag`` 는 한 테스트에서 여러 번
    만들 때 파일이 겹치지 않게 한다.
    """
    fridays = _fridays(10)
    names = ["A"] + [f"F{i:02d}" for i in range(n_extra)]
    registry = pd.DataFrame([
        {"Code": f"{i:06d}", "Name": n, "Market": "KOSPI",
         "산업명(대)": "P", "산업명(중)": "P", "주요제품": "-"}
        for i, n in enumerate(names)
    ])
    monkeypatch.setattr("my_chart.registry._load_sectormap",
                        lambda *a, **k: registry.copy())
    monkeypatch.setattr("my_chart.registry._df_sector", None)
    monkeypatch.setattr("my_chart.registry._df_stock", None)
    monkeypatch.setattr("my_chart.analysis.sector_metrics._valid_universe",
                        lambda *a, **k: None)

    weekly_db = str(tmp_path / f"pbg-weekly-{tag}.db")
    conn = sqlite3.connect(weekly_db)
    try:
        conn.execute(f"CREATE TABLE stock_prices ({_PBG_WEEKLY_DDL})")
        conn.execute(
            "CREATE TABLE relative_strength (Name TEXT, Date TEXT, "
            "RS_12M_Rating REAL, RS_1M_Rating REAL)")
        wrows = []
        rrows = []
        for n in names:
            for wi, f in enumerate(fridays):
                last = wi == len(fridays) - 1
                if n == "A" and last:
                    close, sma10, sma40, sma30 = 120.0, 110.0, 100.0, 105.0
                    slope4 = slope_column
                else:
                    close, sma10, sma40, sma30 = 100.0 + wi, 99.0, 98.0, 97.0
                    slope4 = 0.01
                if n == "A" and wi == 0:
                    sma40 = 60.0  # 16주 전 값 — 재계산 근거가 저장 열과 다르게
                wrows.append((n, f.isoformat(), close, close, close, close,
                              1_000_000.0, 800_000.0, 0.01, 0.02, 0.55,
                              sma10, 98.0, sma30, sma40, 0.005, slope4, 130.0))
                rrows.append((n, f.isoformat(), 85.0, 80.0))
        conn.executemany(
            f"INSERT INTO stock_prices ({_PBG_WEEKLY_NAMES}) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", wrows)
        conn.executemany(
            "INSERT INTO relative_strength VALUES (?,?,?,?)", rrows)
        conn.commit()
    finally:
        conn.close()

    daily_db = str(tmp_path / f"pbg-daily-{tag}.db")
    conn = sqlite3.connect(daily_db)
    try:
        conn.execute(
            "CREATE TABLE stock_meta (name TEXT PRIMARY KEY, code TEXT, "
            "market TEXT, market_cap REAL, sector_major TEXT, sector_minor TEXT)")
        conn.execute(
            "CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, "
            "Change REAL, VolumeWon REAL, FromSMA50 REAL, PRIMARY KEY (Name, Date))")
        mrows = []
        prows = []
        for i, n in enumerate(names):
            mrows.append((n, f"{i:06d}", "KOSPI", 1.0e12, "P", "P"))
            for f in fridays:
                last = f == fridays[-1]
                f50 = 81.78 if (n == "A" and last) else 5.0
                prows.append((n, f.isoformat(), 100.0, 0.0, 1_000_000_000.0, f50))
        conn.executemany("INSERT INTO stock_meta VALUES (?,?,?,?,?,?)", mrows)
        conn.executemany(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?,?)", prows)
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


# ---------------------------------------------------------------------------
# AC-PBG-001 — 판정 근거 노출 (저장 열 × 100, 막대 재계산 아님)
# ---------------------------------------------------------------------------

def test_stage_basis_ac001(tmp_path, monkeypatch) -> None:
    build_pbg_fixture(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app
    from my_chart.analysis.stage_classifier import classify_stage

    client = TestClient(app)
    payload = _get(client, "/api/stage/overview?market=all")
    stock = next(s for s in payload["all_stocks"] if s["name"] == "A")
    basis = stock["stage_basis"]
    assert basis["close"]["value"] == 120.0
    assert basis["sma10"]["value"] == 110.0
    assert basis["sma40"]["value"] == 100.0
    # 저장 열 SMA40_Trend_4M=0.25 × 100 = 25.0 — 막대(첫 주 SMA40=60) 재계산 아님.
    assert basis["sma40_slope_pct"]["value"] == 25.0
    assert basis["dist_from_sma10_pct"]["value"] == pytest.approx(9.09)
    assert basis["dist_from_sma40_pct"]["value"] == pytest.approx(20.0)
    # stage 동일성 — 분류기 단독 호출 결과와 같다.
    row = {"Name": "A", "Close": 120.0, "SMA10": 110.0, "SMA40": 100.0,
           "SMA40_slope": 0.25, "RS_12M_Rating": 85.0, "CHG_1M": 0.02,
           "Volume": 1_000_000.0, "VolumeSMA10": 800_000.0}
    assert stock["stage"] == classify_stage(row).stage

    # 대조 단언 — 저장 열만 0.10 으로 바꾸면 근거 기울기가 10.0 으로 따라 간다.
    build_pbg_fixture(tmp_path, monkeypatch, slope_column=0.10, tag="b")
    payload2 = _get(client, "/api/stage/overview?market=all")
    stock2 = next(s for s in payload2["all_stocks"] if s["name"] == "A")
    assert stock2["stage_basis"]["sma40_slope_pct"]["value"] == 10.0


# ---------------------------------------------------------------------------
# AC-PBG-007(라) — SMA30 열이 없는 픽스처(동결)도 응답은 200 + 결측 이유
# ---------------------------------------------------------------------------

def test_weekly_sma30_unavailable_frozen_ac007(frozen_client) -> None:
    for market in MARKETS:
        payload = _get(frozen_client, f"/api/stage/overview?market={market}")
        stocks = payload["all_stocks"] + payload["stage2_candidates"]
        assert stocks, market
        for s in stocks:
            weekly30 = s.get("weekly30")
            assert weekly30 is not None, (market, s["name"])
            assert weekly30["position"]["value"] is None
            assert weekly30["position"]["reason"] == "weekly_sma30_unavailable"
            assert weekly30["sma30_slope_4w_pct"]["value"] is None
            # 결측을 다른 성분으로 채우지 않는다 — 과열·근거는 정상이다.
            assert s.get("overheat") is not None
            assert s["stage_basis"]["close"]["value"] is not None


# ---------------------------------------------------------------------------
# AC-PBG-011 — 임계값 단일 출처와 응답 메타
# ---------------------------------------------------------------------------

def test_threshold_meta_ac011(tmp_path, monkeypatch, caplog) -> None:
    build_pbg_fixture(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app
    from my_chart.analysis import price_badges as pb

    client = TestClient(app)
    payload = _get(client, "/api/stage/overview?market=all")
    assert payload["pbg_thresholds"] == {
        "from_sma50_pct": 30.0, "dev_from_sma10_pct": 15.0, "chg_3m_pct": 50.0}

    # 상수를 바꾸면 메타가 따라 간다(프론트는 메타만 안다).
    monkeypatch.setattr(pb, "FROM_SMA50_THRESHOLD_PCT", 0.0)
    monkeypatch.setattr(pb, "DEV_FROM_SMA10_THRESHOLD_PCT", 0.0)
    monkeypatch.setattr(pb, "CHG_3M_THRESHOLD_PCT", 0.0)
    payload2 = _get(client, "/api/stage/overview?market=all")
    assert payload2["pbg_thresholds"] == {
        "from_sma50_pct": 0.0, "dev_from_sma10_pct": 0.0, "chg_3m_pct": 0.0}
    stock = next(s for s in payload2["all_stocks"] if s["name"] == "A")
    assert stock["overheat"]["level"]["value"] == "overheated"


# ---------------------------------------------------------------------------
# AC-PBG-014(가) — 계산 예외 격리
# ---------------------------------------------------------------------------

def test_exception_isolated_ac014(tmp_path, monkeypatch, caplog) -> None:
    build_pbg_fixture(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app
    from my_chart.analysis import price_badges as pb

    def _boom(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("의도적 파열 — 격리 관측용")

    monkeypatch.setattr(pb, "compute_price_badges", _boom)
    client = TestClient(app)
    with caplog.at_level("WARNING"):
        resp = client.get("/api/stage/overview?market=all")
    assert resp.status_code == 200, resp.text[:300]
    payload = resp.json()
    assert payload["distribution"]["total"] > 0  # 기존 필드는 그대로 산출된다
    assert any("가격 구조 배지" in r.message for r in caplog.records)
    for s in payload["all_stocks"]:
        assert s["stage_basis"]["close"]["value"] is None
        assert s["stage_basis"]["close"]["reason"] == "calc_unavailable"
        assert s["weekly30"]["position"]["reason"] == "calc_unavailable"
        assert s["overheat"]["level"]["reason"] == "calc_unavailable"


# ---------------------------------------------------------------------------
# AC-PBG-014(나) — 조회 횟수 상한(주봉 ≤2, 일봉 ≤1, 종목 수와 무관)
# ---------------------------------------------------------------------------

class _CountingConn:
    """``execute`` 를 호출자 모듈 이름과 함께 기록하는 얇은 프록시."""

    def __init__(self, conn: Any, path: str, log: list[tuple[str, str]]) -> None:
        self._conn = conn
        self._path = path
        self._log = log

    def execute(self, sql: Any, *args: Any, **kwargs: Any) -> Any:
        mod = sys._getframe(1).f_globals.get("__name__", "")
        self._log.append((mod, self._path))
        return self._conn.execute(sql, *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._conn, name)


def _count_badge_queries(client: Any, url: str, weekly: str, daily: str) -> tuple[int, int]:
    log: list[tuple[str, str]] = []
    real = sqlite3.connect

    def _connect(database: Any, *args: Any, **kwargs: Any) -> Any:
        return _CountingConn(real(database, *args, **kwargs), str(database), log)

    with patch("sqlite3.connect", _connect):
        resp = client.get(url)
    assert resp.status_code == 200, resp.text[:300]
    weekly_n = sum(1 for mod, path in log
                   if mod == "my_chart.analysis.price_badges" and path == weekly)
    daily_n = sum(1 for mod, path in log
                  if mod == "my_chart.analysis.price_badges" and path == daily)
    return weekly_n, daily_n


def test_query_count_ac014(tmp_path, monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    counts = []
    for size in (5, 50):
        weekly, daily = build_pbg_fixture(
            tmp_path, monkeypatch, n_extra=size - 1, tag=f"q{size}")
        counts.append(_count_badge_queries(
            client, "/api/stage/overview?market=all", weekly, daily))
    (w5, d5), (w50, d50) = counts
    assert w5 <= 2 and d5 <= 1, counts
    assert (w5, d5) == (w50, d50), counts  # 종목 수와 무관한 상수


# ---------------------------------------------------------------------------
# AC-PBG-016 — 호환성(새 필드 전부 기본값)
# ---------------------------------------------------------------------------

def test_stage_stock_defaults_without_new_fields_ac016() -> None:
    """새 필드 없이 StageStock 을 만드는 기존 코드 경로가 그대로 동작한다."""
    from backend.schemas.stage import StageStock

    s = StageStock(name="테스트", stage=2, stage_detail="Stage 2", rs_12m=1.0,
                   chg_1m=1.0, volume_ratio=1.0, close=1.0, sma50=1.0, sma200=1.0)
    assert s.stage_basis is None and s.weekly30 is None and s.overheat is None
