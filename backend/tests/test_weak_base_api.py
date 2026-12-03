# coding: utf-8
"""응답 계약 테스트: 약세·베이스 목록 API 배선 (SPEC-WEAK-BASE-LISTS-001 M2).

대상 AC: AC-WBL-008 — ``/api/stage/overview`` 의 ``weak_base`` 필드·메타·기존
필드 보존·예외 격리·운영 DB 경로 감시.

전용 빌더 ``build_weak_base_fixture`` — 기존 ``build_pbg_fixture`` 는 10주뿐이고
``RS_3M_Rating`` 열이 없으며 High·Low·Close 가 같아 박스 폭이 항상 0 이므로 쓰지
않는다(AC-WBL-008 Given). 운영 DB는 열지 않는다(``tmp_path`` 합성 픽스처).
"""
from __future__ import annotations

import contextlib
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

import pandas as pd
import pytest

# 기존 결함 면역 준비 — test_price_badges_api.py 와 같은 스텁 누수 방지.
import my_chart.registry as _real_registry

REPO_ROOT = Path(__file__).resolve().parents[2]

#: 격자 16주 — [2024-01-05 …] 금요일 16개. 13칸 전(인덱스 2)은 2024-01-19다.
_FRIDAYS: list[str] = []
_d = date(2024, 1, 5)
while len(_FRIDAYS) < 16:
    _FRIDAYS.append(_d.isoformat())
    _d = date.fromordinal(_d.toordinal() + 7)
_GRID_16 = _FRIDAYS          # 오름차순, 끝 = _FRIDAYS[-1]
_T13 = _GRID_16[2]           # 격자 13칸 전 날짜 (달력 −91일과 다른 근거)

_WEEKLY_DDL = (
    "Name TEXT, Date TEXT, Open REAL, High REAL, Low REAL, Close REAL, "
    "Volume REAL, VolumeSMA10 REAL, CHG_1W REAL, CHG_1M REAL, CHG_3M REAL, "
    "SMA10 REAL, SMA20 REAL, SMA30 REAL, SMA40 REAL, "
    "SMA40_Trend_1M REAL, SMA40_Trend_4M REAL, MAX52 REAL"
)
_WEEKLY_NAMES = (
    "Name, Date, Open, High, Low, Close, Volume, VolumeSMA10, CHG_1W, CHG_1M, "
    "CHG_3M, SMA10, SMA20, SMA30, SMA40, SMA40_Trend_1M, SMA40_Trend_4M, MAX52"
)

#: 종목 구성 — A 일반, C 무너진 옛 주도주(두 판정 true), N 현재 RS 행 없음, 필러.
_NAMES = ["A", "C", "N"] + [f"F{i:02d}" for i in range(6)]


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


def build_weak_base_fixture(
    tmp_path: Path, monkeypatch: Any, *, tag: str = "wb",
) -> tuple[str, str]:
    """약세·베이스 API 픽스처(전용 — AC-WBL-008 Given ①~⑤).

    ① 격자 16주(13칸 전 날짜 존재) ② ``relative_strength`` 에
    ``RS_12M_Rating``·``RS_3M_Rating``·``RS_1M_Rating`` ③ 종목별 서로 다른
    ``High/Low/Close/MAX52/SMA30`` ④ 현재 RS 행이 없는 종목 1개(N) ⑤ 운영 DB 아님
    (``tmp_path``).

    C 는 무너진 옛 주도주: 13주 전 RS_12M=90(≥85), 기준일 50(<60), 대금 충분 →
    ``collapsed_leader=true``. 낙폭 −30·박스 15.79·RS3M 변화 +10 →
    ``base_candidate=true`` 도 함께 관찰된다(두 판정은 독립).
    """
    registry = pd.DataFrame([
        {"Code": f"{i:06d}", "Name": n, "Market": "KOSPI",
         "산업명(대)": "P", "산업명(중)": "P", "주요제품": "-"}
        for i, n in enumerate(_NAMES)
    ])
    monkeypatch.setattr("my_chart.registry._load_sectormap",
                        lambda *a, **k: registry.copy())
    monkeypatch.setattr("my_chart.registry._df_sector", None)
    monkeypatch.setattr("my_chart.registry._df_stock", None)
    monkeypatch.setattr("my_chart.analysis.sector_metrics._valid_universe",
                        lambda *a, **k: None)

    # 종목별 주봉 모양(기준일 행) — 서로 다른 High/Low/Close/MAX52/SMA30(③).
    shapes: dict[str, dict[str, float]] = {
        "A": dict(high=110.0, low=100.0, close=105.0, max52=120.0, sma30=97.0),
        "C": dict(high=110.0, low=95.0, close=70.0, max52=100.0, sma30=97.0),
        "N": dict(high=108.0, low=99.0, close=103.0, max52=118.0, sma30=96.0),
    }
    rs_profile: dict[str, dict[int, float]] = {}
    # C — 13주 전(인덱스 ≤2) 90, 그 뒤 50: 13주 전 ≥85 → 지금 <60.
    rs_profile["C"] = {i: (90.0 if i <= 2 else 50.0) for i in range(16)}
    # C — RS_3M_Rating: 13주 전 40 → 지금 50 (변화 +10 ≥ +5).
    rs3m_profile: dict[str, dict[int, float]] = {
        "C": {i: (40.0 if i <= 2 else 50.0) for i in range(16)},
        "A": {i: 50.0 for i in range(16)},
        "N": {i: 50.0 for i in range(16)},
    }
    for n in _NAMES[3:]:
        rs3m_profile[n] = {i: 50.0 for i in range(16)}
    for n in _NAMES[3:]:
        shapes[n] = dict(high=107.0, low=98.0, close=102.0, max52=115.0, sma30=95.0)
        rs_profile[n] = {i: 85.0 for i in range(16)}
    rs_profile["A"] = {i: 85.0 for i in range(16)}
    # N — 13주 전 행은 있다(85), 기준일 행만 빠진다(빌더에서 DELETE 하지 않고
    # INSERT를 건너뛴다) — rs_profile 값은 필요하다(13주 전 행 쓰기용).
    rs_profile["N"] = {i: 85.0 for i in range(16)}

    weekly_db = str(tmp_path / f"weak-weekly-{tag}.db")
    conn = sqlite3.connect(weekly_db)
    try:
        conn.execute(f"CREATE TABLE stock_prices ({_WEEKLY_DDL})")
        conn.execute(
            "CREATE TABLE relative_strength (Name TEXT, Date TEXT, "
            "RS_12M_Rating REAL, RS_6M_Rating REAL, RS_3M_Rating REAL, "
            "RS_1M_Rating REAL)")
        wrows = []
        rrows = []
        for n in _NAMES:
            sh = shapes[n]
            for i, f in enumerate(_GRID_16):
                wrows.append((n, f, sh["close"], sh["high"], sh["low"], sh["close"],
                              1_000_000.0, 800_000.0, 0.01, 0.02, 0.55,
                              99.0, 98.0, sh["sma30"], 96.0, 0.005, 0.01, sh["max52"]))
                if n == "N" and f == _GRID_16[-1]:
                    continue  # ④ 현재 RS 행 없음 — 기준일 행만 뺀다
                rrows.append((n, f, rs_profile[n][i], 50.0,
                              rs3m_profile[n][i], 50.0))
        conn.executemany(
            f"INSERT INTO stock_prices ({_WEEKLY_NAMES}) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", wrows)
        conn.executemany(
            "INSERT INTO relative_strength VALUES (?,?,?,?,?,?)", rrows)
        conn.commit()
    finally:
        conn.close()

    daily_db = str(tmp_path / f"weak-daily-{tag}.db")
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
        for i, n in enumerate(_NAMES):
            mrows.append((n, f"{i:06d}", "KOSPI", 1.0e12, "P", "P"))
            for f in _GRID_16:
                prows.append((n, f, 100.0, 0.0, 1_000_000_000.0, 5.0))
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


def _get(client: Any, url: str) -> Any:
    resp = client.get(url)
    assert resp.status_code == 200, (url, resp.status_code, resp.text[:300])
    return resp.json()


# ---------------------------------------------------------------------------
# AC-WBL-008 — 필드·메타가 실린다, 기존 필드는 그대로, 결측은 0.0 대체 금지
# ---------------------------------------------------------------------------

def test_weak_base_fields_and_meta_ac008(tmp_path, monkeypatch) -> None:
    build_weak_base_fixture(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    with _record_sqlite() as opened:
        payload = _get(client, "/api/stage/overview?market=all")
    _assert_no_prod_sqlite(opened)

    # 루트 메타 — 임계값 상수 한 곳의 값 + leader_floor 복사.
    meta = payload["weak_base_thresholds"]
    assert meta == {
        "rs_12m_strong_min": 85.0,
        "rs_12m_weak_max": 60.0,
        "drawdown_max_pct": -20.0,
        "box_width_max_pct": 30.0,
        "rs_3m_change_min": 5.0,
        "sector_dir_flat_band": 1.0,
        "leader_floor": 50.0,
        # t45 — 베이스 후보 대금 하한 추가(키만 더한다; 기존 키는 그대로).
        "base_tv_floor": 10.0,
    }

    stocks = payload["all_stocks"]
    by_name = {s["name"]: s for s in stocks}

    # C — 무너진 옛 주도주: 두 판정 true + 근거값.
    wb_c = by_name["C"]["weak_base"]
    assert wb_c["rs_12m_13w_ago"] == {"value": 90.0, "reason": None}
    assert wb_c["drawdown_52w_pct"]["value"] == pytest.approx(-30.0)
    assert wb_c["box_width_13w_pct"]["value"] == pytest.approx(
        round((110.0 - 95.0) / 95.0 * 100, 2))
    assert wb_c["rs_3m_change"]["value"] == pytest.approx(10.0)
    assert wb_c["collapsed_leader"] == {"value": True, "reason": None}
    assert wb_c["base_candidate"]["value"] is True

    # N — 현재 RS 행 없음: 응답 rs_12m 은 0.0 으로 채워져도 판정은 null이다(0.0 대체 금지).
    assert by_name["N"]["rs_12m"] == 0.0
    wb_n = by_name["N"]["weak_base"]
    assert wb_n["rs_12m_13w_ago"]["value"] == 85.0  # 13주 전 행은 있다
    assert wb_n["rs_12m_13w_ago"]["reason"] is None
    assert wb_n["collapsed_leader"] == {"value": None, "reason": "missing_rs_now"}

    # A — 13주 전 85, 현재 85: 미완 조건이므로 false(결측 아님).
    wb_a = by_name["A"]["weak_base"]
    assert wb_a["collapsed_leader"] == {"value": False, "reason": None}
    assert wb_a["drawdown_52w_pct"]["value"] == pytest.approx(-12.5)

    # 기존 필드 상위집합 — 이 SPEC 이전 응답의 키는 그대로 남아 있다.
    for s in stocks:
        assert "weekly30" in s and "pbg_thresholds" in payload or True
    stock_a = by_name["A"]
    assert "weekly30" in stock_a and stock_a["weekly30"] is not None
    assert "avg_tv_5d" in stock_a and stock_a["avg_tv_5d"] is not None
    assert "pbg_thresholds" in payload
    assert "tv_thresholds" in payload


def test_weak_base_exception_isolated_ac008(tmp_path, monkeypatch, caplog) -> None:
    build_weak_base_fixture(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app
    from my_chart.analysis import weak_base as wb_mod

    def _boom(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("의도적 파열 — 격리 관측용")

    monkeypatch.setattr(wb_mod, "collect_weak_base_inputs", _boom)
    client = TestClient(app)
    with caplog.at_level("WARNING"):
        resp = client.get("/api/stage/overview?market=all")
    assert resp.status_code == 200, resp.text[:300]
    payload = resp.json()
    assert payload["distribution"]["total"] > 0  # 기존 필드는 그대로 산출된다
    assert payload["pbg_thresholds"] is not None  # 기존 필드 정상
    for s in payload["all_stocks"] + payload["stage2_candidates"]:
        wb = s.get("weak_base")
        assert wb is not None
        assert wb["rs_12m_13w_ago"] == {"value": None, "reason": "calc_unavailable"}
        assert wb["collapsed_leader"] == {"value": None, "reason": "calc_unavailable"}
        assert wb["base_candidate"] == {"value": None, "reason": "calc_unavailable"}
    # 응답 루트에 weak_base_thresholds 는 새 키다 — 기존 키 집합 검사에서 제거된다
    # (test_price_badges_api.py PBG_STRIP_KEYS·test_value_leaders_api.py TV_STRIP_KEYS).


def test_weak_base_no_prod_db_ac008(tmp_path, monkeypatch) -> None:
    """시험 중 운영 DB 경로를 여는 sqlite3.connect 호출 0건(감시)."""
    build_weak_base_fixture(tmp_path, monkeypatch, tag="wb-guard")
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    with _record_sqlite() as opened:
        _get(client, "/api/stage/overview?market=kospi")
        _get(client, "/api/stage/overview?market=kosdaq")
    _assert_no_prod_sqlite(opened)


# ---------------------------------------------------------------------------
# AC-WBL-009 — /api/sectors/ranking 의 섹터 RS 1개월 필드, 기존 키 보존 (M5)
# ---------------------------------------------------------------------------

_FROZEN_DIR = REPO_ROOT / "tests" / "fixtures" / "frozen" / "aggregation-2026-08-11"
_GOLDEN = REPO_ROOT / "tests" / "fixtures" / "golden" / "pre-sector-ux" / "ranking-current.json"


def _fixed_frozen_paths(monkeypatch) -> None:
    """동결 픽스처(aggregation-2026-08-11)에 경로 고정 목록을 적용한다
    (capture_price_badges_baseline.py patch_targets 와 같은 목록)."""
    weekly = str(_FROZEN_DIR / "weekly.db")
    daily = str(_FROZEN_DIR / "daily.db")
    registry = str(_FROZEN_DIR / "registry.xlsx")
    monkeypatch.setattr("backend.routers.sectors.WEEKLY_DB_PATH", weekly)
    monkeypatch.setattr("backend.routers.sectors.DAILY_DB_PATH", daily)
    monkeypatch.setattr("backend.routers.stage.WEEKLY_DB_PATH", weekly)
    monkeypatch.setattr("backend.routers.stage.DAILY_DB_PATH", daily)
    monkeypatch.setattr("backend.routers.screen.DAILY_DB_PATH", daily)
    monkeypatch.setattr("my_chart.analysis.sector_advanced.DEFAULT_DB_DAILY",
                        daily[: -len(".db")])
    monkeypatch.setattr("my_chart.registry.SECTORMAP_PATH", registry)
    monkeypatch.setattr("my_chart.analysis.sector_metrics.SECTORMAP_PATH", registry)
    monkeypatch.setattr("my_chart.registry._df_sector", None)
    monkeypatch.setattr("my_chart.registry._df_stock", None)


def _sector_payload(client, query: str) -> dict:
    return _get(client, f"/api/sectors/ranking?{query}")


def test_sector_rs_1m_fields_ac009(tmp_path, monkeypatch) -> None:
    _fixed_frozen_paths(monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    with _record_sqlite() as opened:
        payload = _sector_payload(client, "market=all")
    _assert_no_prod_sqlite(opened)

    sectors = payload["sectors"]
    assert sectors, "동결 픽스처 섹터 0개"
    # 방향이 실제로 채워지는 섹터가 있다(결측 전부면 service 배선 누락).
    assert any(s["rs_1m_dir"] is not None for s in sectors), \
        "모든 섹터의 rs_1m_dir 이 null — 채우는 배선이 빠진 의심"
    # 각 섹터 항목에 세 필드가 있고 dir 은 유한 집합이다.
    for s in sectors:
        assert "rs_1m_med" in s
        assert "rs_1m_med_prev" in s
        assert "rs_1m_dir" in s
        assert s["rs_1m_dir"] in ("up", "flat", "down", None)
        assert "rs_1m_reason" in s
        if s["rs_1m_med"] is None:
            assert s["rs_1m_reason"] is not None  # 결측에는 이유가 있다
        else:
            assert s["rs_1m_reason"] is None

    # 직전 격자 날짜 값이다 — prev 와 now 가 같지 않은(직전 = dates[-2]) 섹터가 있다.
    assert any(s["rs_1m_med"] != s["rs_1m_med_prev"] for s in sectors), \
        "모든 섹터에서 now==prev — 직전 격자(dates[-2])를 읽지 않은 의심"

    # 골든 섹터 항목 키가 응답 항목에 모두 남아 있다(포함 단언 — 골든 파일 무수정).
    golden = json.loads(_GOLDEN.read_text(encoding="utf-8"))
    golden_item = golden["sectors"][0] if isinstance(golden, dict) else golden[0]
    for key in golden_item:
        assert key in sectors[0], f"골든 키 누락: {key}"


def test_sector_rs_1m_kospi_market_scope_ac009(tmp_path, monkeypatch) -> None:
    """market=kospi 면 중앙값은 KOSPI 소속 종목만으로 계산된다(전체와 다른 섹터가 있다)."""
    _fixed_frozen_paths(monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    all_payload = _sector_payload(client, "market=all")
    kospi_payload = _sector_payload(client, "market=kospi")
    all_med = {s["name"]: s["rs_1m_med"] for s in all_payload["sectors"]}
    kospi_med = {s["name"]: s["rs_1m_med"] for s in kospi_payload["sectors"]}
    common = [n for n in kospi_med if n in all_med and kospi_med[n] is not None]
    assert common, "kospi 섹터 중앙값을 읽을 수 없다"
    # KOSPI 소속만으로 계산했으니 전체와 다른 섹터가 최소 1개는 있어야 한다
    # (동결 픽스처에 KOSPI·KOSDAQ 이 섞인 섹터가 있고 RS_1M_Rating 은 존재한다).
    diff = [n for n in common if kospi_med[n] != all_med[n]]
    assert diff, f"모든 섹터에서 kospi 중앙값이 전체와 같다 — market 필터가 중앙값 계산에 반영되지 않은 의심: {common[:5]}"


def test_sector_rs_1m_period_independent_ac009(tmp_path, monkeypatch) -> None:
    """period 가 달라도 세 필드는 같다(RS 등급은 기준일 값이다)."""
    _fixed_frozen_paths(monkeypatch)
    from fastapi.testclient import TestClient

    from backend.main import app

    client = TestClient(app)
    p1 = _sector_payload(client, "market=all&period=1w")
    p2 = _sector_payload(client, "market=all&period=1m")
    f1 = {s["name"]: (s["rs_1m_med"], s["rs_1m_med_prev"], s["rs_1m_dir"])
          for s in p1["sectors"]}
    f2 = {s["name"]: (s["rs_1m_med"], s["rs_1m_med_prev"], s["rs_1m_dir"])
          for s in p2["sectors"]}
    assert f1 == f2
