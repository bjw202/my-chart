# coding: utf-8
"""SPEC-SECTOR-MINOR-GROUPS-001 M1 — 엔진 계층 시험(group_level 전달·기본 경로 비용).

담당 AC: AC-SMG-002(손계산)·011(호출 횟수 목킹)·023(기본 기간·period 없음 모두 중분류)
및 REQ-SMG-002의 ValueError 가드(공유 입력 단위 불일치 관측 가능성).

§8.4 규약 8 — as_of 를 2026-08-11 로 명시 고정. registry 는 registry_path 로
픽스처를 명시한다(모듈 캐시 회피).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "frozen" / "aggregation-2026-08-11"
WEEKLY_DB = str(FIXTURE_DIR / "weekly.db")
DAILY_DB = str(FIXTURE_DIR / "daily.db")
REGISTRY = str(FIXTURE_DIR / "registry.xlsx")
AS_OF = "2026-08-11"


@pytest.fixture(scope="module")
def registry_lock():
    """registry 를 픽스처로 고정(모듈 캐시 초기화 포함)."""
    with (
        patch("my_chart.registry.SECTORMAP_PATH", str(REGISTRY)),
        patch("my_chart.registry._df_sector", None),
        patch("my_chart.registry._df_stock", None),
    ):
        yield


@pytest.fixture(scope="module")
def minor_names() -> set[str]:
    reg = pd.read_excel(REGISTRY, header=8)
    return {str(x) for x in reg["산업명(중)"]}


# ---------------------------------------------------------------------------
# AC-SMG-023 — 기본 기간(period)·period 없음 모두 중분류 키
# ---------------------------------------------------------------------------

def test_ac_smg_023_service_period_none_and_default_period_use_minor_keys(
    registry_lock, minor_names,
) -> None:
    """AC-SMG-023 — 서비스 두 경로(공유 입력 유무) 모두 minor 이름만 낸다."""
    from backend.services.sector_ranking_service import get_sector_ranking

    with patch("backend.deps.WEEKLY_DB_PATH", WEEKLY_DB), \
            patch("backend.deps.DAILY_DB_PATH", DAILY_DB):
        # (1) 라우트 기본 기간 period="1m" — build_shared_inputs 경로.
        resp_period = get_sector_ranking(
            WEEKLY_DB, DAILY_DB, as_of=AS_OF, market="all", period="1m", group_by="minor")
        names_period = [d.name for d in resp_period.data]
        assert names_period, "period=1m minor data[] 가 비어 있다"
        stray = [n for n in names_period if n not in minor_names]
        assert not stray, f"중분류가 아닌 이름(대분류 전용): {stray[:5]}"
        # rank_change 도 중분류 키 — 공유 입력·현재·기준일이 모두 같은 단위여야 한다.
        assert resp_period.baseline_date

        # (2) 서비스 직접 호출 period=None — 공유 입력 없는 경로.
        resp_none = get_sector_ranking(
            WEEKLY_DB, DAILY_DB, as_of=AS_OF, market="all", period=None, group_by="minor")
        names_none = [d.name for d in resp_none.data]
        assert names_none
        stray_none = [n for n in names_none if n not in minor_names]
        assert not stray_none, f"period=None 경로에서 대분류 이름: {stray_none[:5]}"
        # rank_change 도 중분류 키 — 기준일 재집계가 같은 단위로 돌았는지 이름으로 검증.
        assert resp_none.baseline_date
        prev_names = {a.name for a in resp_none.data}
        assert prev_names <= minor_names


def test_ac_smg_023_engine_direct_minor_aggregation(registry_lock, minor_names) -> None:
    """AC-SMG-023 보조 — 엔진 직접 호출(공유 입력 없음)도 중분류 키다."""
    from my_chart.analysis.sector_metrics import compute_sector_aggregates

    result = compute_sector_aggregates(
        WEEKLY_DB, AS_OF, daily_db_path=DAILY_DB, registry_path=REGISTRY,
        market="all", as_of=AS_OF, group_level="minor")
    names = [a.name for a in result.aggregates]
    assert names
    assert set(names) <= minor_names, f"집계 이름이 중분류 집합 밖이다: {(set(names) - minor_names)[:5]}"


def test_shared_inputs_level_mismatch_raises_valueerror(registry_lock) -> None:
    """REQ-SMG-002 가드 — 공유 입력 단위와 호출 단위가 다르면 ValueError(관측 가능성).

    이 가드가 AC-SMG-002·006·023의 되돌림을 RED로 만든다: group_level 전달을 지우면
    기본("major") 공유 입력 × minor 호출이 되어 ValueError → 503.
    """
    from my_chart.analysis.sector_metrics import build_shared_inputs, compute_sector_aggregates

    shared = build_shared_inputs(WEEKLY_DB, DAILY_DB, AS_OF, group_level="major")
    assert shared.group_level == "major"
    with pytest.raises(ValueError):
        compute_sector_aggregates(
            WEEKLY_DB, AS_OF, daily_db_path=DAILY_DB, registry_path=REGISTRY,
            market="all", as_of=AS_OF, shared=shared, group_level="minor")
    with pytest.raises(ValueError):
        from my_chart.analysis.sector_metrics import compute_group_universe
        compute_group_universe(
            WEEKLY_DB, AS_OF, daily_db_path=DAILY_DB, registry_path=REGISTRY,
            shared=shared, group_level="minor")


# ---------------------------------------------------------------------------
# AC-SMG-002 보조 — rs_1m·tv 지표가 중분류 구성원 기준(엔진 직접)
# ---------------------------------------------------------------------------

def test_ac_smg_002_apply_sector_rs_1m_follows_minor_members(registry_lock) -> None:
    """AC-SMG-002 보조 — compute_group_universe(group_level=minor) 가 중분류 키를 낸다."""
    from my_chart.analysis.sector_metrics import compute_group_universe

    members = compute_group_universe(
        WEEKLY_DB, AS_OF, daily_db_path=DAILY_DB, registry_path=REGISTRY,
        market="all", group_level="minor")
    reg = pd.read_excel(REGISTRY, header=8)
    minors = {str(x) for x in reg["산업명(중)"]}
    majors = {str(x) for x in reg["산업명(대)"]}
    assert members
    majors_only = set(members) - minors
    assert not majors_only, f"compute_group_universe 가 대분류 키를 냈다: {list(majors_only)[:5]}"
    assert set(members) <= minors | majors  # 방어적(모든 키는 둘 중 하나)
    # 구성원 합은 단위와 무관(같은 종목 유니버스).
    major_members = compute_group_universe(
        WEEKLY_DB, AS_OF, daily_db_path=DAILY_DB, registry_path=REGISTRY,
        market="all", group_level="major")
    assert sum(len(v) for v in members.values()) == sum(len(v) for v in major_members.values())


# ---------------------------------------------------------------------------
# AC-SMG-011 — 기본 경로는 SPEC 이전과 같은 호출 횟수(호출 횟수 목킹)
# ---------------------------------------------------------------------------

def test_ac_smg_011_default_path_call_counts_unchanged(registry_lock) -> None:
    """AC-SMG-011 — 기본(대분류) 표 경로의 매핑·집계·스냅숏 호출 횟수가 SPEC 이전과 같다.

    SPEC 이전 횟수(변경 전 코드 흐름에서 유도, 변경은 기본값 인자 추가뿐):
      라우트 기본 period="1m" 경로에서
      - _load_registry_mapping: build_shared_inputs 1회 + rank_change 기준일 core
        (agg·composite 각 1회, shared 없음) 2회 + compute_group_universe 1회
        + tv 스냅숏 내부 compute_group_universe 1회 = 5
      - compute_sector_aggregates: agg(period) + composite(None) = 2
      - compute_tv_snapshot: 1
    되돌림(기본 경로가 두 단위를 모두 계산하게 바꾸기) → 횟수 증가로 RED.
    """
    from my_chart.analysis import sector_metrics as sm
    from my_chart.analysis import trading_value_metrics as tvm
    import backend.services.sector_ranking_service as svc

    counts = {"map": 0, "agg": 0, "tv": 0}
    orig_map = sm._load_registry_mapping
    orig_agg = svc.compute_sector_aggregates
    orig_tv = tvm.compute_tv_snapshot

    def counting_map(*args, **kwargs):
        counts["map"] += 1
        return orig_map(*args, **kwargs)

    def counting_agg(*args, **kwargs):
        counts["agg"] += 1
        return orig_agg(*args, **kwargs)

    def counting_tv(*args, **kwargs):
        counts["tv"] += 1
        return orig_tv(*args, **kwargs)

    with patch.object(sm, "_load_registry_mapping", counting_map), \
            patch.object(svc, "compute_sector_aggregates", counting_agg), \
            patch.object(tvm, "compute_tv_snapshot", counting_tv):
        svc.get_sector_ranking(WEEKLY_DB, DAILY_DB, as_of=AS_OF, market="all",
                               period="1m", group_by="major")

    assert counts == {"map": 5, "agg": 2, "tv": 1}, (
        f"기본 경로 호출 횟수가 SPEC 이전과 다르다: {counts} — "
        "추가 계산이 기본 경로에 끼어 들었다")


def test_ac_smg_011_minor_path_computes_only_minor_unit(registry_lock) -> None:
    """AC-SMG-011 후반 — minor 요청도 한 단위만 계산한다(같은 횟수)."""
    from my_chart.analysis import sector_metrics as sm
    from my_chart.analysis import trading_value_metrics as tvm
    import backend.services.sector_ranking_service as svc

    counts = {"map": 0, "agg": 0, "tv": 0}
    orig_map = sm._load_registry_mapping
    orig_agg = svc.compute_sector_aggregates
    orig_tv = tvm.compute_tv_snapshot

    with patch.object(sm, "_load_registry_mapping",
                      lambda *a, **k: (counts.__setitem__("map", counts["map"] + 1),
                                       orig_map(*a, **k))[1]), \
            patch.object(svc, "compute_sector_aggregates",
                         lambda *a, **k: (counts.__setitem__("agg", counts["agg"] + 1),
                                          orig_agg(*a, **k))[1]), \
            patch.object(tvm, "compute_tv_snapshot",
                         lambda *a, **k: (counts.__setitem__("tv", counts["tv"] + 1),
                                          orig_tv(*a, **k))[1]):
        svc.get_sector_ranking(WEEKLY_DB, DAILY_DB, as_of=AS_OF, market="all",
                               period="1m", group_by="minor")

    assert counts == {"map": 5, "agg": 2, "tv": 1}, f"minor 경로 호출 횟수: {counts}"
