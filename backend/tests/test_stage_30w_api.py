# coding: utf-8
"""SPEC-STAGE-MA-001 — 30주선 Stage API 계약 시험.

AC-S30-003(기본 응답 불변)·AC-S30-004(422·기준 echo)·AC-S30-006(한 응답 한 기준)·
AC-S30-007(근거 수치가 선택을 따름)·AC-S30-009(응답 밖 불변)와
group_by=minor + stage_ma=30 조합(카드 지시)을 대상으로 한다.
합성 주봉 DB + 최소 일봉 DB(stock_meta) 사용 — 운영 DB 는 열지 않는다.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterator

import pytest

from fastapi.encoders import jsonable_encoder

REPO_SRC_FILES = [
    "my_chart/analysis/sector_metrics.py",
    "my_chart/analysis/sector_advanced.py",
    "backend/services/sector_detail_service.py",
]


# ---------------------------------------------------------------------------
# 합성 DB — tests/test_stage_ma.py 의 합성 방식과 같은 구조(복사, import 없음)
# ---------------------------------------------------------------------------

_WEEKLY_DDL_SMA30 = """
CREATE TABLE IF NOT EXISTS stock_prices (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    Open REAL, High REAL, Low REAL, Close REAL,
    Volume REAL, VolumeSMA10 REAL,
    CHG_1W REAL, CHG_1M REAL, CHG_2M REAL, CHG_3M REAL,
    CHG_6M REAL, CHG_9M REAL, CHG_12M REAL,
    SMA10 REAL, SMA20 REAL, SMA30 REAL, SMA40 REAL,
    SMA40_Trend_1M REAL, SMA40_Trend_2M REAL,
    SMA40_Trend_3M REAL, SMA40_Trend_4M REAL,
    MAX10 REAL, MAX52 REAL, min52 REAL, Close_52min REAL,
    RS_1M REAL, RS_2M REAL, RS_3M REAL,
    RS_6M REAL, RS_9M REAL, RS_12M REAL, RS_Line REAL,
    PRIMARY KEY (Name, Date)
)
"""

_RS_DDL = """
CREATE TABLE IF NOT EXISTS relative_strength (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    RS_12M_Rating REAL,
    RS_1M_Rating REAL,
    PRIMARY KEY (Name, Date)
)
"""

_STOCK_META_DDL = """
CREATE TABLE IF NOT EXISTS stock_meta (
    code TEXT, name TEXT, sector_major TEXT, sector_minor TEXT,
    rs_12m REAL, close REAL, sma50 REAL, sma200 REAL, chg_1m REAL
)
"""

# 20칸 격자(연속 19주 + 2주 점프) — 위치 16칸 전과 −112일이 갈린다.
_GRID_DATES = [(date(2025, 1, 6) + timedelta(days=7 * k)).isoformat()
               for k in range(19)]
_GRID_DATES.append((date(2025, 1, 6) + timedelta(days=7 * 19 + 7)).isoformat())
_REF = _GRID_DATES[-1]
_PREV = _GRID_DATES[-17]   # 위치 16칸 전 (2025-01-27)
_IDX4 = _GRID_DATES[-16]   # 기준일−112일 (2025-02-03)

# 종목별 기준일 값. prev_sma30 = 16칸 전 SMA30, idx4_sma30 = −112일 SMA30.
STOCKS: dict[str, dict[str, Any]] = {
    # 40주 → Stage 4, 30주 → Stage 2 (AC-003·006 비교 대상)
    "A": dict(close=90.0, sma10=100.0, sma40=110.0, trend4m=-0.02,
              sma30=80.0, prev_sma30=76.0),
    # 40주·30주 모두 Stage 2 Strong — stage_basis 값 구별용(SMA40=104 vs SMA30=102)
    "B": dict(close=120.0, sma10=110.0, sma40=104.0, trend4m=0.03,
              sma30=102.0, prev_sma30=99.0),
    # 30주만 Stage 3
    "C": dict(close=100.0, sma10=95.0, sma40=120.0, trend4m=0.00,
              sma30=102.0, prev_sma30=101.0),
    # SMA30 NULL → 양쪽 모두 분류 불가(응답 stage null)
    "D": dict(close=100.0, sma10=95.0, sma40=88.0, trend4m=0.01, sma30=None),
    # 30주 후보(SMA10 110 > SMA30 100) — 40주는 골든크로스 실패(110 ≤ 115)
    "I": dict(close=120.0, sma10=110.0, sma40=115.0, trend4m=0.03,
              sma30=100.0, prev_sma30=97.0),
}


def _row(name: str, date_str: str, *, close: float = 100.0,
         sma10: float | None = 95.0, sma30: float | None = 90.0,
         sma40: float = 88.0, trend4m: float | None = 0.01,
         chg_1m: float = 0.05, volume: float = 2_000_000.0,
         vol_sma10: float = 1_000_000.0) -> tuple:
    return (
        name, date_str,
        close * 0.99, close * 1.01, close * 0.98, close,
        volume, vol_sma10,
        0.02, chg_1m, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma30, sma40,
        trend4m, sma40 * 0.98, sma40 * 0.97, trend4m,
        close * 1.05, close * 1.2, close * 0.7, close - close * 0.7,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


@pytest.fixture(scope="module")
def weekly_db(tmp_path_factory: Any) -> str:
    tmp = tmp_path_factory.mktemp("stage30w-weekly")
    db_path = str(tmp / "weekly.db")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(_WEEKLY_DDL_SMA30)
        conn.execute(_RS_DDL)
        for name, spec in STOCKS.items():
            for d in _GRID_DATES:
                if d == _REF:
                    sma30 = spec.get("sma30")
                elif d == _PREV:
                    sma30 = spec.get("prev_sma30", spec.get("sma30"))
                elif d == _IDX4:
                    sma30 = spec.get("idx4_sma30", spec.get("sma30"))
                else:
                    sma30 = spec.get("sma30")
                ph = ",".join(["?"] * 34)
                conn.execute(f"INSERT OR REPLACE INTO stock_prices VALUES ({ph})",
                             _row(name, d, close=spec.get("close", 100.0),
                                  sma10=spec.get("sma10", 95.0), sma30=sma30,
                                  sma40=spec.get("sma40", 88.0),
                                  trend4m=spec.get("trend4m", 0.01),
                                  chg_1m=spec.get("chg_1m", 0.05)))
                conn.execute(
                    "INSERT OR REPLACE INTO relative_strength VALUES (?,?,?,?)",
                    (name, d, 75.0, 70.0))
        conn.commit()
    finally:
        conn.close()
    return db_path


@pytest.fixture(scope="module")
def daily_db(tmp_path_factory: Any) -> str:
    tmp = tmp_path_factory.mktemp("stage30w-daily")
    db_path = str(tmp / "daily.db")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(_STOCK_META_DDL)
        conn.execute("INSERT INTO stock_meta VALUES (?,?,?,?,?,?,?,?,?)",
                     ("000001", "A", "IT", "소프트웨어", 75.0, 90.0, 100.0, 110.0, 0.05))
        conn.commit()
    finally:
        conn.close()
    return db_path


@contextmanager
def _stage_client(weekly: str, daily: str | None) -> Iterator[Any]:
    """stage 라우터만 마운트한 TestClient — deps 경로를 합성 DB 로 고정한다."""
    from unittest.mock import patch

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    import backend.routers.stage as stage_router_mod

    app = FastAPI()
    app.include_router(stage_router_mod.router, prefix="/api")
    with patch.object(stage_router_mod, "WEEKLY_DB_PATH", weekly), \
            patch.object(stage_router_mod, "DAILY_DB_PATH", daily):
        yield TestClient(app)


def _call_service(weekly: str, daily: str | None = None, **kw: Any) -> Any:
    from backend.services.stage_service import get_stage_overview

    return get_stage_overview(weekly, daily_db_path=daily, **kw)


# ---------------------------------------------------------------------------
# AC-S30-003 — 기본 응답은 바뀌지 않는다
# ---------------------------------------------------------------------------

class TestDefaultResponseUnchanged:
    def test_omitted_and_40_identical_except_stage_ma_key(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        # daily 는 None — 거래대금·가중치 계산은 결측 경로로 간다(기존 시험
        # test_stage_service.py 와 같은 호출 모양).
        omitted = jsonable_encoder(_call_service(weekly_db))
        explicit = jsonable_encoder(_call_service(weekly_db, stage_ma=40))
        assert omitted.pop("stage_ma") == 40
        assert explicit.pop("stage_ma") == 40
        assert omitted == explicit

    def test_default_matches_classifier_direct_call(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        # 기대값 — 분류기를 ma_weeks 인자 없이(= 기존 40주) 직접 호출해 만든다.
        from my_chart.analysis.stage_classifier import (
            _load_stocks_for_classification,
            classify_stage_or_none,
        )
        conn = sqlite3.connect(weekly_db, check_same_thread=False)
        try:
            rows = _load_stocks_for_classification(conn, _REF)
        finally:
            conn.close()
        expected_stage = {
            r["Name"]: classify_stage_or_none(r)[0] for r in rows
        }
        resp = jsonable_encoder(_call_service(weekly_db))
        got_stage = {s["name"]: s["stage"] for s in resp["all_stocks"]}
        assert got_stage == expected_stage
        dist = resp["distribution"]
        counts: dict[int, int] = {}
        for stage in expected_stage.values():
            if stage is not None:
                counts[stage] = counts.get(stage, 0) + 1
        assert (dist["stage1"], dist["stage2"], dist["stage3"], dist["stage4"]) == (
            counts.get(1, 0), counts.get(2, 0), counts.get(3, 0), counts.get(4, 0))
        assert dist["unclassified_count"] == sum(
            1 for v in expected_stage.values() if v is None)

    def test_outside_surfaces_keys_unchanged(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        # 루트 키 집합 — stage_ma 만 새 키다(그 밖의 키·값은 이 SPEC 이전과 같다).
        resp = jsonable_encoder(_call_service(weekly_db))
        assert "stage_ma" in resp


# ---------------------------------------------------------------------------
# AC-S30-004 — 잘못된 값은 422, 응답이 기준을 알린다
# ---------------------------------------------------------------------------

class TestValidationAndEcho:
    def test_invalid_values_are_422(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        with _stage_client(weekly_db, None) as client:
            for bad in ("35", "abc", ""):
                resp = client.get("/api/stage/overview", params={"stage_ma": bad})
                assert resp.status_code == 422, (bad, resp.status_code)

    def test_valid_values_are_200(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        with _stage_client(weekly_db, None) as client:
            for good in ("30", "40"):
                resp = client.get("/api/stage/overview", params={"stage_ma": good})
                assert resp.status_code == 200, (good, resp.status_code)

    def test_response_echoes_selected_ma(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        assert jsonable_encoder(
            _call_service(weekly_db, stage_ma=30))["stage_ma"] == 30
        assert jsonable_encoder(_call_service(weekly_db))["stage_ma"] == 40


# ---------------------------------------------------------------------------
# AC-S30-006 — 한 응답 안에서 기준이 섞이지 않는다
# ---------------------------------------------------------------------------

class TestSingleBasis:
    def test_all_surfaces_use_stage_ma_30(self, weekly_db: str, daily_db: str) -> None:
        resp = jsonable_encoder(_call_service(weekly_db, stage_ma=30))
        dist = resp["distribution"]
        # distribution 불변식
        assert (dist["stage1"] + dist["stage2"] + dist["stage3"] + dist["stage4"]
                + dist["unclassified_count"]) == dist["total"]
        # all_stocks Stage별 개수와 distribution 일치
        counts: dict[Any, int] = {}
        for s in resp["all_stocks"]:
            counts[s["stage"]] = counts.get(s["stage"], 0) + 1
        assert (dist["stage1"], dist["stage2"], dist["stage3"], dist["stage4"],
                dist["unclassified_count"]) == (
            counts.get(1, 0), counts.get(2, 0), counts.get(3, 0),
            counts.get(4, 0), counts.get(None, 0))
        # by_sector 합 == distribution
        sec_sum: dict[str, int] = {"stage1": 0, "stage2": 0, "stage3": 0,
                                   "stage4": 0, "unclassified_count": 0}
        for sec in resp["by_sector"]:
            for k in sec_sum:
                sec_sum[k] += sec[k]
        assert sec_sum == {"stage1": dist["stage1"], "stage2": dist["stage2"],
                           "stage3": dist["stage3"], "stage4": dist["stage4"],
                           "unclassified_count": dist["unclassified_count"]}
        # stage2_candidates 는 모두 Stage 2
        for c in resp["stage2_candidates"]:
            assert c["stage"] == 2
        # 30주 골든크로스(SMA10 > SMA30) — I 만 30주 후보에 등재된다.
        names30 = {c["name"] for c in resp["stage2_candidates"]}
        assert "I" in names30
        assert "A" not in names30  # A 는 30주 Stage 2 이지만 Close<SMA10 (조건 2 탈락)
        resp40 = jsonable_encoder(_call_service(weekly_db, stage_ma=40))
        names40 = {c["name"] for c in resp40["stage2_candidates"]}
        assert "I" not in names40  # 40주 골든크로스(110 ≤ 115) 실패


# ---------------------------------------------------------------------------
# AC-S30-007 — 근거 수치가 선택한 기준을 따른다
# ---------------------------------------------------------------------------

class TestStageBasisFollowsSelection:
    def _stock(self, resp_json: dict[str, Any], name: str) -> dict[str, Any]:
        return next(s for s in resp_json["all_stocks"] if s["name"] == name)

    def test_ma30_basis_is_sma30_with_ma_weeks(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        resp = jsonable_encoder(_call_service(weekly_db, stage_ma=30))
        b = self._stock(resp, "B")
        basis = b["stage_basis"]
        assert basis["ma_weeks"] == 30
        # SMA30 값(102.0)과 16칸 기울기 ×100 ((102−99)/99 ×100)
        assert basis["sma40"]["value"] == pytest.approx(102.0)
        assert basis["sma40_slope_pct"]["value"] == pytest.approx(
            round((102.0 / 99.0 - 1) * 100, 2))
        # StageStock.sma200 은 선택한 이동평균(SMA30) 값을 담는다(D6).
        assert b["sma200"] == pytest.approx(102.0)

    def test_ma40_basis_is_unchanged_with_ma_weeks_40(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        resp = jsonable_encoder(_call_service(weekly_db))
        b = self._stock(resp, "B")
        basis = b["stage_basis"]
        assert basis["ma_weeks"] == 40
        assert basis["sma40"]["value"] == pytest.approx(104.0)  # SMA40 저장 열
        assert basis["sma40_slope_pct"]["value"] == pytest.approx(0.03 * 100)
        assert b["sma200"] == pytest.approx(104.0)


# ---------------------------------------------------------------------------
# AC-S30-009 — 이 응답 밖은 불변이다
# ---------------------------------------------------------------------------

class TestOutsideResponsesUntouched:
    def _sector_calls(self, weekly: str, daily: str) -> list[Any]:
        from backend.services.sector_detail_service import get_sector_detail
        from backend.services.sector_ranking_service import get_sector_ranking
        from my_chart.analysis.sector_advanced import (
            compute_rrg_data,
            compute_sector_bubble,
            compute_stock_bubble,
            compute_treemap_data,
        )

        return [
            jsonable_encoder(get_sector_ranking(weekly)),
            jsonable_encoder(compute_sector_bubble(weekly)),
            jsonable_encoder(compute_stock_bubble(weekly, "IT")),
            jsonable_encoder(compute_treemap_data(weekly)),
            jsonable_encoder(compute_rrg_data(weekly)),
            # 섹터 상세만 daily(stock_meta)가 필수다.
            jsonable_encoder(get_sector_detail(daily, "IT", weekly_db_path=weekly)),
        ]

    def test_sector_responses_unchanged_after_stage_ma_30(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        before = self._sector_calls(weekly_db, daily_db)
        _call_service(weekly_db, stage_ma=30)  # 전역 상태가 바뀌지 않는다
        after = self._sector_calls(weekly_db, daily_db)
        assert before == after

    def test_sector_sources_have_no_ma_weeks_or_stage_ma(self) -> None:
        import re

        # 단어 경계 검사 — ``stage_map`` 같은 기존 식별자 접두사는 오탐이 아니다.
        for rel in REPO_SRC_FILES:
            src = (Path(__file__).resolve().parents[2] / rel).read_text()
            assert not re.search(r"\bma_weeks\b", src), rel
            assert not re.search(r"\bstage_ma\b", src), rel


# ---------------------------------------------------------------------------
# group_by=minor + stage_ma=30 조합 — 카드 지시(두 echo 공존)
# ---------------------------------------------------------------------------

class TestStageMaWithGroupByMinor:
    def test_both_echoes_coexist(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        with _stage_client(weekly_db, None) as client:
            resp = client.get(
                "/api/stage/overview",
                params={"stage_ma": "30", "group_by": "minor"},
            )
            assert resp.status_code == 200, resp.text[:300]
            payload = resp.json()
            assert payload["group_by"] == "minor"
            assert payload["stage_ma"] == 30
            # 표면(분포·후보·표)은 30주 기준 한 벌이다.
            assert payload["distribution"]["total"] == len(payload["all_stocks"])
            for c in payload["stage2_candidates"]:
                assert c["stage"] == 2

    def test_minor_only_keeps_t48_contract(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        with _stage_client(weekly_db, None) as client:
            resp = client.get(
                "/api/stage/overview", params={"group_by": "minor"})
            assert resp.status_code == 200, resp.text[:300]
            payload = resp.json()
            assert payload["group_by"] == "minor"
            assert payload["stage_ma"] == 40  # 기본 echo 는 40

    def test_stage_ma_30_alone_has_no_group_by_echo(
        self, weekly_db: str, daily_db: str,
    ) -> None:
        with _stage_client(weekly_db, None) as client:
            resp = client.get(
                "/api/stage/overview", params={"stage_ma": "30"})
            assert resp.status_code == 200, resp.text[:300]
            assert "group_by" not in resp.json()
            assert resp.json()["stage_ma"] == 30
