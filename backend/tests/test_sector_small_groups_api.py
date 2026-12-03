# coding: utf-8
"""SPEC-SECTOR-SMALL-GROUPS-001 — API 계층 시험(작은 중분류 제외 항목 거래대금 지표).

담당 AC: AC-SSG-001~007 (acceptance.md §1).

되돌림 RED 관계(lessons #9 — 되돌림은 run M2에서 실제 관측한다):
- AC-SSG-001/014 → 라우터의 ``excluded`` 주입 블록 삭제
- AC-SSG-002 → ``ExcludedSectorModel`` 에 ``tv_multiple_5d_60d`` 를 exclude=True 없이
  (기본값 필드로) 추가
- AC-SSG-003 → 제외 항목용으로 ``compute_tv_snapshot`` 을 한 번 더 호출(AC-SMG-011)
- AC-SSG-004 → 주입 dict 에 ``rank: None`` 한 줄 추가
- AC-SSG-005 → ``tv_single_member`` 주입을 False 로 고정
- AC-SSG-006 → 주입 시 ``tv_str_metric_model`` 값 대신 ``.value`` 만 복사
- AC-SSG-007 → 서비스 수집 가드(``reason == "insufficient_members"``·스냅숏 존재) 삭제

§8.4 규약 8 — frozen fixture(aggregation-2026-08-11)의 최신 정규 바가 2026-08-11 이므로
라우터(기본 기준일)로 그대로 고정된다. registry 는 픽스처를 명시한다(모듈 캐시 회피).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

import pytest

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "frozen" / "aggregation-2026-08-11"
WEEKLY_DB = str(FIXTURE_DIR / "weekly.db")
DAILY_DB = str(FIXTURE_DIR / "daily.db")
REGISTRY = str(FIXTURE_DIR / "registry.xlsx")
GOLDEN = FIXTURE_DIR.parents[1] / "golden" / "minor-groups" / "default-keysets.json"
AS_OF = "2026-08-11"

#: REQ-SSG-001 tv 키 8개 — data[] 항목과 같은 이름·같은 값 의미.
TV_KEYS = (
    "tv_leader_name", "tv_top1_share", "tv_concentrated", "tv_single_member",
    "tv_breadth_5d", "tv_multiple_5d_60d", "group_action", "tv_share_change_1w",
)
EXCLUDED_BASE_KEYS = {"sector", "reason", "count"}


@pytest.fixture(scope="module")
def client() -> Iterator[Any]:
    """집계 프로즌 픽스처에 고정된 TestClient(test_group_by_api.py 와 같은 패치)."""
    from fastapi.testclient import TestClient

    from backend.main import app

    with (
        patch("backend.routers.sectors.WEEKLY_DB_PATH", str(WEEKLY_DB)),
        patch("backend.routers.sectors.DAILY_DB_PATH", str(DAILY_DB)),
        patch("my_chart.registry.SECTORMAP_PATH", str(REGISTRY)),
        patch("my_chart.registry._df_sector", None),
        patch("my_chart.registry._df_stock", None),
    ):
        yield TestClient(app)


@pytest.fixture(scope="module")
def golden() -> dict:
    """기본 응답 키 집합 골든(AC-SSG-002·003 기준 — 읽기 전용)."""
    return json.loads(GOLDEN.read_text())


@pytest.fixture(scope="module")
def snapshot_metrics() -> dict[str, Any]:
    """거래대금 스냅숏 group_metrics(minor 단위 — 응답과 같은 단위, REQ-SSG-001 비교 원본)."""
    from my_chart.analysis.trading_value_metrics import compute_tv_snapshot

    snap = compute_tv_snapshot(WEEKLY_DB, DAILY_DB, AS_OF, market="all", group_level="minor")
    return snap.group_metrics


@pytest.fixture(scope="module")
def group_universe() -> dict[str, list[str]]:
    """AG-5 미적용 그룹 유니버스 — ``count`` 가 구성 종목 수와 같은지의 참조(REQ-SSG-005)."""
    from my_chart.analysis.sector_metrics import compute_group_universe

    return compute_group_universe(
        WEEKLY_DB, AS_OF, daily_db_path=DAILY_DB, market="all", group_level="minor")


# ---------------------------------------------------------------------------
# AC-SSG-001 — minor excluded[] insufficient_members 항목에 tv 키 8개
# ---------------------------------------------------------------------------

def test_ac_ssg_001_minor_excluded_items_carry_tv_keys(
    client: Any, snapshot_metrics: dict[str, Any],
) -> None:
    """minor 응답 excluded[] 사유 insufficient_members 항목에 tv 키 8개가 있고
    값이 스냅숏 group_metrics[그룹] 과 같다."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    assert resp_ok(body)
    small = [e for e in body["excluded"] if e["reason"] == "insufficient_members"]
    # 공허 통과 방지 — frozen fixture 에는 작은 그룹이 57개 있다.
    assert len(small) >= 10, f"작은 그룹이 비정상적으로 적다: {len(small)}"
    for item in small:
        g = snapshot_metrics.get(item["sector"])
        assert g is not None, f"스냅숏에 그룹이 없다: {item['sector']}"
        missing = [k for k in TV_KEYS if k not in item]
        assert not missing, f"{item['sector']} tv 키 부재: {missing}"
        # 값 일치 — {value, reason} 필드는 dict 로 직렬화되어 온다.
        assert item["tv_top1_share"]["value"] == g.top1_share.value
        assert item["tv_top1_share"]["reason"] == g.top1_share.reason
        assert item["tv_breadth_5d"]["value"] == g.breadth.value
        assert item["tv_multiple_5d_60d"]["value"] == g.multiple.value
        assert item["tv_multiple_5d_60d"]["reason"] == g.multiple.reason
        assert item["tv_share_change_1w"]["value"] == g.share_change.value
        assert item["tv_leader_name"] == {
            "value": g.leader.value, "reason": g.leader.reason}
        assert item["tv_concentrated"] == g.concentrated
        assert item["tv_single_member"] == g.single_member
        assert item["group_action"] == g.action


def resp_ok(body: dict) -> bool:
    """라우터 200 판정용 — date 키가 있다면 응답이 만들어진 것이다."""
    return "date" in body and "excluded" in body


# ---------------------------------------------------------------------------
# AC-SSG-002 — 기본 응답 excluded[] 키 집합 불변(골든)
# ---------------------------------------------------------------------------

def test_ac_ssg_002_default_excluded_keyset_unchanged(
    client: Any, golden: dict,
) -> None:
    """기본(미지정·major) 응답 excluded[0] 키 집합이 골 golden excluded_item_keys 와 같다."""
    expected = set(golden["sectors_ranking"]["excluded_item_keys"])
    for url in ("/api/sectors/ranking", "/api/sectors/ranking?group_by=major"):
        body = client.get(url).json()
        assert len(body["excluded"]) > 0, f"골 golden 비교용 excluded 가 비어 있다: {url}"
        assert set(body["excluded"][0]) == expected, (
            f"기본 응답 excluded 키 집합이 골 golden 과 다르다: {url} — "
            f"실제 {sorted(body['excluded'][0])} 기대 {sorted(expected)}")


# ---------------------------------------------------------------------------
# AC-SSG-003 — minor data[]·sectors[] 키 집합·AG-5 불변
# ---------------------------------------------------------------------------

def test_ac_ssg_003_minor_data_sectors_keys_and_ag5_unchanged(
    client: Any, golden: dict,
) -> None:
    """minor data[]·sectors[] 항목 키 집합이 변경 전(골 golden + parent_major)과 같고,
    data[] 항목 member_count >= 5 다."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    assert body["data"], "minor data[] 가 비어 있다"
    assert body["sectors"], "minor sectors[] 가 비어 있다"
    golden_data = set(golden["sectors_ranking"]["data_item_keys"])
    golden_sectors = set(golden["sectors_ranking"]["sectors_item_keys"])
    assert set(body["data"][0]) == golden_data | {"parent_major"}, (
        f"minor data[] 키 집합이 변경 전과 다르다: "
        f"+{sorted(set(body['data'][0]) - golden_data)} "
        f"-{sorted(golden_data - set(body['data'][0]))}")
    assert set(body["sectors"][0]) == golden_sectors | {"parent_major"}
    low = [d for d in body["data"] if d["member_count"] < 5]
    assert not low, f"AG-5 위반 — data[] 에 5종목 미만 그룹: {[d['name'] for d in low]}"


# ---------------------------------------------------------------------------
# AC-SSG-004 — minor excluded[] 키 허용 목록
# ---------------------------------------------------------------------------

def test_ac_ssg_004_minor_excluded_key_allowlist(client: Any) -> None:
    """insufficient_members 항목은 정확히 기본 3키 ∪ tv 8키, 그 외 사유 항목은 기본 3키다."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    forbidden = {"rank", "composite_score", "returns", "excess_returns",
                 "cap_weighted_available", "rs_avg", "stage2_pct", "nh_pct"}
    seen_small = 0
    seen_other = 0
    for item in body["excluded"]:
        base = {k for k in item if k in EXCLUDED_BASE_KEYS}
        extras = {k for k in item if k not in EXCLUDED_BASE_KEYS}
        if item["reason"] == "insufficient_members":
            seen_small += 1
            assert extras == set(TV_KEYS), (
                f"{item['sector']} 허용 목록 밖·누락 키: {sorted(extras)}")
        else:
            seen_other += 1
            assert extras == set(), f"{item['sector']} 그 외 사유 항목에 추가 키: {sorted(extras)}"
        assert not (forbidden & set(item)), (
            f"{item['sector']} 금지 키 존재: {sorted(forbidden & set(item))}")
    assert seen_small >= 10, "insufficient_members 항목이 비정상적으로 적다"
    assert seen_other >= 1, "대조 사유(excess_return_missing 등) 항목이 없다"


# ---------------------------------------------------------------------------
# AC-SSG-005 — 표본 크기 count·소표본 판별 키
# ---------------------------------------------------------------------------

def test_ac_ssg_005_sample_size_count_and_small_group_flags(
    client: Any, snapshot_metrics: dict[str, Any], group_universe: dict[str, list[str]],
) -> None:
    """1종목 그룹 tv_single_member == True, 2종목 그룹 breadth 는 0/50/100, count 는
    유니버스 구성 종목 수와 같고 tv_sample_n 같은 새 표본 키가 없다."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    small = [e for e in body["excluded"] if e["reason"] == "insufficient_members"]
    twos = [e for e in small if e["count"] == 2]
    assert twos, "frozen fixture 에 2종목 그룹이 없다(비정상)"
    # tv_single_member — 스냅숏 판정("5일 평균 거래대금이 있는 종목 1개")을 응답이
    # 그대로 전달한다. count 와 다를 수 있다(SPEC §5.1 — 유니버스 1종목이라도 그
    # 종목의 avg5 가 없으면 False 가 맞다).
    flagged = [e for e in small if snapshot_metrics[e["sector"]].single_member]
    assert flagged, "frozen fixture 에 single_member 그룹이 없다(비정상)"
    for item in flagged:
        assert item["tv_single_member"] is True, (
            f"{item['sector']} 스냅숏이 single 인데 응답이 아니다")
    one_count = [e for e in small if e["count"] == 1]
    assert one_count, "frozen fixture 에 1종목 그룹이 없다(비정상)"
    for item in twos:
        val = item["tv_breadth_5d"]["value"]
        if val is not None:
            assert round(val) in (0, 50, 100), f"{item['sector']} 2종목 breadth 값 {val}"
    for item in small:
        assert item["count"] == len(group_universe[item["sector"]]), (
            f"{item['sector']} count {item['count']} != 유니버스 {len(group_universe[item['sector']])}")
        assert "tv_sample_n" not in item, "새 표본 크기 키가 생겼다"


# ---------------------------------------------------------------------------
# AC-SSG-006 — 대장 사유 상태 전달(below_liquidity_floor)
# ---------------------------------------------------------------------------

def test_ac_ssg_006_leader_reason_state_carried(client: Any) -> None:
    """대장 칸이 사유인 그룹의 tv_leader_name 이 {value: None, reason: below_liquidity_floor}
    로 전달된다(빈 값 문자열로 바뀌지 않는다)."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    floored = [e for e in body["excluded"]
               if e["reason"] == "insufficient_members"
               and e.get("tv_leader_name", {}).get("reason") == "below_liquidity_floor"]
    assert floored, "사유 상태 대장 그룹이 응답에 없다(frozen fixture 는 22개 있다)"
    for item in floored:
        assert item["tv_leader_name"]["value"] is None, (
            f"{item['sector']} 사유 대장인데 값이 있다: {item['tv_leader_name']['value']}")
        assert set(item["tv_leader_name"]) == {"value", "reason"}


# ---------------------------------------------------------------------------
# AC-SSG-007 — 사유·경로 결측에서 기존 응답 유지
# ---------------------------------------------------------------------------

def test_ac_ssg_007_no_members_item_keeps_base_keys(client: Any) -> None:
    """① no_members 항목 — tv 키 없이 기존 3키로 200 응답."""
    import backend.services.sector_ranking_service as svc
    from my_chart.analysis.aggregate_types import ExcludedSector

    original = svc.compute_sector_aggregates

    def with_no_members(*args: Any, **kwargs: Any):
        agg = original(*args, **kwargs)
        agg.excluded.append(
            ExcludedSector(sector="없는_그룹", reason="no_members", count=0))
        return agg

    with patch.object(svc, "compute_sector_aggregates", with_no_members):
        resp = client.get("/api/sectors/ranking?group_by=minor")
        assert resp.status_code == 200
        item = next(e for e in resp.json()["excluded"] if e["sector"] == "없는_그룹")
        assert set(item) == EXCLUDED_BASE_KEYS, f"no_members 항목에 추가 키: {sorted(item)}"


def test_ac_ssg_007_excess_return_missing_item_keeps_base_keys(client: Any) -> None:
    """② excess_return_missing 항목(5종목 이상, data[]에 rank null로도 존재) —
    tv 키 없이 기존 3키, data[]의 같은 그룹은 rank null."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    others = [e for e in body["excluded"] if e["reason"] == "excess_return_missing"]
    assert others, "excess_return_missing 항목이 없다"
    for item in others:
        assert set(item) == EXCLUDED_BASE_KEYS, f"{item['sector']}에 추가 키: {sorted(item)}"
        in_data = [d for d in body["data"] if d["name"] == item["sector"]]
        assert in_data, f"{item['sector']}가 data[]에 없다(5종목 이상이면 남아 있어야)"
        assert in_data[0]["rank"] is None
    assert all(d["member_count"] >= 5 for d in body["data"]
               if d["name"] in {e["sector"] for e in others})


def test_ac_ssg_007_daily_db_none_keeps_response(client: Any) -> None:
    """③ 일봉 DB 경로 None — tv 키 없이 200, 기존 excluded 필드는 그대로."""
    with patch("backend.routers.sectors.DAILY_DB_PATH", None):
        resp = client.get("/api/sectors/ranking?group_by=minor")
        assert resp.status_code == 200
        body = resp.json()
    assert body["excluded"], "excluded 가 비어 있다"
    for item in body["excluded"]:
        assert not (set(TV_KEYS) & set(item)), f"{item['sector']}에 tv 키가 남아 있다"


def test_ac_ssg_007_snapshot_exception_keeps_response(client: Any) -> None:
    """④ 스냅숏 계산 예외 — tv 키 없이 200, 기존 excluded 필드는 그대로."""
    def boom(*args: Any, **kwargs: Any):
        raise RuntimeError("스냅숏 계산 실패 (시험용)")

    with patch("my_chart.analysis.trading_value_metrics.compute_tv_snapshot", boom):
        resp = client.get("/api/sectors/ranking?group_by=minor")
        assert resp.status_code == 200
        body = resp.json()
    assert body["excluded"], "excluded 가 비어 있다"
    for item in body["excluded"]:
        base = {k: item[k] for k in EXCLUDED_BASE_KEYS}
        assert base["reason"] in ("insufficient_members", "excess_return_missing", "no_members")
        assert not (set(TV_KEYS) & set(item)), f"{item['sector']}에 tv 키가 남아 있다"
