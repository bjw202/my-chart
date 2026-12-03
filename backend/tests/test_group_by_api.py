# coding: utf-8
"""SPEC-SECTOR-MINOR-GROUPS-001 M1 — API 계층 시험(group_by·sector_minors).

담당 AC: AC-SMG-001·002·003·004·005·007·008·009·010·012·024 (acceptance.md §1).

되돌림 RED 관계(lessons #9 — 작성만 인정하지 않는다):
- AC-SMG-001/008/024 → 응답 모델에 parent_major 선언 또는 라우터가 항상 group_by 얹기
- AC-SMG-002/006/023 → build_shared_inputs 호출에서 group_level 전달 삭제
- AC-SMG-004 → MIN_SECTOR_MEMBERS = 4
- AC-SMG-005 → 라우터 Query pattern 삭제
- AC-SMG-007 → stage _apply_tv_fields 의 compute_tv_snapshot group_level 인자 삭제
- AC-SMG-009 → sector_detail 서비스의 sector_column 을 sector_major 로 되돌림
- AC-SMG-010 → screen 서비스의 sector_minor IN 조건 추가 블록 삭제
- AC-SMG-012 → screen bucket = major
(각 되돌림의 RED 관측 출력은 progress.md §E.2 M1 에 기록)

§8.4 규약 8 — as_of 를 픽스처 최신 정규 바(2026-08-11)로 고정해 쓴다.
"""
from __future__ import annotations

import json
import sqlite3
from collections import Counter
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


@pytest.fixture(scope="module")
def client() -> Iterator[Any]:
    """집계 프로즌 픽스처에 고정된 TestClient(test_response_contract.py 와 같은 패치)."""
    from fastapi.testclient import TestClient

    from backend.main import app

    with (
        patch("backend.routers.sectors.WEEKLY_DB_PATH", str(WEEKLY_DB)),
        patch("backend.routers.sectors.DAILY_DB_PATH", str(DAILY_DB)),
        patch("backend.routers.stage.WEEKLY_DB_PATH", str(WEEKLY_DB)),
        patch("backend.routers.stage.DAILY_DB_PATH", str(DAILY_DB)),
        patch("backend.routers.screen.DAILY_DB_PATH", str(DAILY_DB)),
        patch("my_chart.registry.SECTORMAP_PATH", str(REGISTRY)),
        patch("my_chart.registry._df_sector", None),
        patch("my_chart.registry._df_stock", None),
    ):
        yield TestClient(app)


@pytest.fixture(scope="module")
def golden() -> dict:
    """M0 이 변경 전 코드로 캡처한 기본 응답 키 집합(AC-SMG-008·024 기준)."""
    return json.loads(GOLDEN.read_text())


@pytest.fixture(scope="module")
def registry_minor_map() -> dict[str, list[str]]:
    """픽스처 registry 의 {중분류: [종목]} — 참조 구현용(독립 원천 read)."""
    import pandas as pd

    reg = pd.read_excel(REGISTRY, header=8).rename(
        columns={"종목\n코드": "Code", "종목명": "Name", "시장": "Market"})
    reg["Code"] = reg["Code"].astype(str).str.zfill(6)
    reg = reg[~reg["Code"].duplicated(keep="first")]
    out: dict[str, list[str]] = {}
    for minor, g in reg.groupby("산업명(중)"):
        out[str(minor)] = sorted(g["Name"].tolist())
    return out


@pytest.fixture(scope="module")
def parent_map() -> dict[str, str]:
    """{중분류: 대분류} — 참조 구현용(서비스의 get_group_parent_map 과 독립 계산)."""
    import pandas as pd

    reg = pd.read_excel(REGISTRY, header=8).rename(
        columns={"종목\n코드": "Code", "종목명": "Name", "시장": "Market"})
    out: dict[str, str] = {}
    for minor, g in reg.groupby("산업명(중)"):
        majors = sorted(set(g["산업명(대)"].tolist()))
        assert len(majors) == 1, f"중분류 {minor} 이 여러 대분류에 걸친다: {majors}"
        out[str(minor)] = majors[0]
    return out


def _effective_minors(minor_map: dict[str, list[str]], market: str | None = None) -> dict[str, list[str]]:
    """registry 중분류 ∩ 주봉 스냅숏(2026-08-11) ∩ stock_meta — U(m) 상한(시장 필터 전)."""
    conn = sqlite3.connect(WEEKLY_DB)
    try:
        snap = {str(r[0]) for r in conn.execute(
            "SELECT DISTINCT Name FROM stock_prices WHERE Date = ?", (AS_OF,))}
    finally:
        conn.close()
    conn = sqlite3.connect(DAILY_DB)
    try:
        meta = {str(r[0]) for r in conn.execute("SELECT name FROM stock_meta")}
    finally:
        conn.close()
    out: dict[str, list[str]] = {}
    for minor, names in minor_map.items():
        members = [n for n in names if n in snap and n in meta]
        if members:
            out[minor] = members
    return out


# ---------------------------------------------------------------------------
# AC-SMG-001 / AC-SMG-024 — 기본(대분류) 응답 불변
# ---------------------------------------------------------------------------

def _collect_object_keysets(node: Any, out: list[frozenset[str]]) -> None:
    if isinstance(node, dict):
        out.append(frozenset(node.keys()))
        for v in node.values():
            _collect_object_keysets(v, out)
    elif isinstance(node, list):
        for v in node:
            _collect_object_keysets(v, out)


def test_ac_smg_001_default_ranking_keys_equal_golden(client: Any, golden: dict) -> None:
    """AC-SMG-001 — group_by 없는 랭킹 응답의 키 집합이 M0 캡처 골든과 같다.

    골든은 **키 집합**이다(plan.md §D M0 — 객체별 키 집합 저장). 응답 값 불변은
    기존 키 집합 단언 시험 4종(PBG/TV_STRIP_KEYS 등)과 불변 증거 시험이 보증한다.
    그룹 개수(counts)는 단언하지 않는다 — 전체 실행의 기존 모듈 캐시 오염 웹이
    픽스처 universe를 런마다 바꿀 수 있어(AC 본문과 무관한 값) 키 집합은 구조라
    오염에 무감각하다.
    """
    resp = client.get("/api/sectors/ranking")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    g = golden["sectors_ranking"]
    assert sorted(body.keys()) == g["root_keys"]
    assert body["data"], "data[] 가 비어 있다(단언 공허)"
    assert sorted(body["data"][0].keys()) == g["data_item_keys"]
    assert sorted(body["sectors"][0].keys()) == g["sectors_item_keys"]
    if body["excluded"]:
        assert sorted(body["excluded"][0].keys()) == g["excluded_item_keys"]
    assert "group_by" not in body
    for item in body["data"]:
        assert "parent_major" not in item


def test_ac_smg_001_default_url_path_untouched(client: Any) -> None:
    """AC-SMG-001 보조 — group_by 를 싣지 않은 요청은 기존 키 집합 시험과 같은 경로다."""
    # tests/test_response_contract.py·test_sector_ranking_sectors_unify.py 가 같은
    # 픽스처에서 단언 변경 없이 통과하는 것이 본 AC의 나머지 절이다(전체 회귀로 확인).
    resp = client.get("/api/sectors/ranking")
    assert resp.status_code == 200
    assert "group_by" not in resp.json()


def test_ac_smg_008_default_stage_overview_keys_equal_golden(client: Any, golden: dict) -> None:
    """AC-SMG-008 — group_by 없는 종목 표 응답 키 집합이 M0 골든과 같다."""
    resp = client.get("/api/stage/overview")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    g = golden["stage_overview"]
    assert sorted(body.keys()) == g["root_keys"]
    assert sorted(body["distribution"].keys()) == g["distribution_keys"]
    if body["by_sector"]:
        assert sorted(body["by_sector"][0].keys()) == g["by_sector_item_keys"]
    if body["stage2_candidates"]:
        assert sorted(body["stage2_candidates"][0].keys()) == g["stage2_candidates_item_keys"]
    if body["all_stocks"]:
        assert sorted(body["all_stocks"][0].keys()) == g["all_stocks_item_keys"]
    assert "group_by" not in body
    # by_sector·sector_major·weight_in_sector 는 minor 에서도 대분류 값 그대로다
    # (AC-SMG-007 시험이 minor 모드에서 같은 불변을 재단언한다).


def test_ac_smg_024_no_new_key_anywhere_in_default_raw_json(client: Any) -> None:
    """AC-SMG-024 — 기본 원 JSON 전체 객체를 훑어 group_by·parent_major 키가 한 곳도 없다."""
    for path in ("/api/sectors/ranking", "/api/stage/overview"):
        resp = client.get(path)
        assert resp.status_code == 200
        keysets: list[frozenset[str]] = []
        _collect_object_keysets(resp.json(), keysets)
        assert keysets, f"{path}: 객체가 없다(단언 공허)"
        offenders = [ks for ks in keysets if "group_by" in ks or "parent_major" in ks]
        assert not offenders, f"{path}: 기본 응답에 minor 전용 키가 있다"


def test_ac_smg_024_minor_carries_echo_and_parent_major(client: Any, parent_map: dict) -> None:
    """AC-SMG-024 후반 — minor 요청은 group_by echo·data[]/sectors[] parent_major 를 갖는다."""
    body = client.get("/api/sectors/ranking?group_by=minor").json()
    assert body["group_by"] == "minor"
    assert body["data"]
    for item in body["data"]:
        assert item["parent_major"] == parent_map[item["name"]]
    for item in body["sectors"]:
        assert item["parent_major"] == parent_map[item["name"]]


# ---------------------------------------------------------------------------
# AC-SMG-002 — 중분류 랭킹은 중분류 키로 계산 (라우트 기본 기간 = 공유 입력 경로)
# ---------------------------------------------------------------------------

def _ref_capped_weights(caps: list[float], cap: float = 0.10) -> list[float]:
    """상한 재배분 시총가중 — 프로덕션 미import 독립 구현(test_sector_aggregation 참조)."""
    n = len(caps)
    total = sum(caps)
    if n == 0 or total <= 0:
        return []
    raw = [c / total for c in caps]
    cap_eff = max(cap, 1.0 / n)
    w = list(raw)
    frozen: set[int] = set()
    for _ in range(min(n, 20)):
        over = [i for i in range(n) if i not in frozen and w[i] > cap_eff + 1e-15]
        if not over:
            break
        for i in over:
            w[i] = cap_eff
            frozen.add(i)
        free = [i for i in range(n) if i not in frozen]
        s = sum(raw[i] for i in free)
        if not free or s <= 0:
            break
        rem = 1.0 - cap_eff * len(frozen)
        for i in free:
            w[i] = raw[i] * rem / s
    return w


def _ref_minor_return_1m(minor: str, members: list[str]) -> float | None:
    """중분류 1M 시총가중 수익률 독립 참조 — AG-4/AG-7 을 프로덕션과 같이 재현한다.

    구성원 판정(U(m))은 SPEC 정의상 compute_group_universe 와 같은 규칙이므로
    effective members(스냅숏∩stock_meta)를 그대로 쓰고, **수익률·가중 산술만**
    원시 DB에서 독립 재계산한다(lessons #9 — 단언 양변 분리).
    """
    conn = sqlite3.connect(WEEKLY_DB)
    try:
        latest = dict(conn.execute(
            "SELECT Name, Close FROM stock_prices WHERE Date = ?", (AS_OF,)).fetchall())
        base = dict(conn.execute(
            "SELECT Name, Close FROM stock_prices WHERE Date = '2026-07-10'").fetchall())
    finally:
        conn.close()
    conn = sqlite3.connect(DAILY_DB)
    try:
        caps = dict(conn.execute("SELECT name, market_cap FROM stock_meta").fetchall())
    finally:
        conn.close()
    rets = {}
    for n in members:
        c_now, c_base = latest.get(n), base.get(n)
        rets[n] = (float(c_now) / float(c_base) - 1.0) if c_now and c_base and float(c_base) else None
    avail = [n for n in members if rets[n] is not None]
    cap_members = [n for n in avail if caps.get(n) is not None and float(caps[n]) > 0]
    if len(members) < 5 or len(cap_members) < 5:      # AG-5 / AG-4
        return None
    cov = len(avail) / len(members)
    if cov < 0.50:                                     # AG-7
        return None
    w = _ref_capped_weights([float(caps[n]) for n in cap_members])
    return sum(wi * rets[n] for wi, n in zip(w, cap_members))


def test_ac_smg_002_minor_ranking_computed_on_minor_keys(
    client: Any, registry_minor_map: dict[str, list[str]], parent_map: dict,
) -> None:
    """AC-SMG-002 — 기본 기간(공유 입력 경로)의 minor 랭킹이 중분류 키로 나온다."""
    resp = client.get("/api/sectors/ranking?group_by=minor")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    assert body["group_by"] == "minor"
    minors = set(registry_minor_map)
    data_names = [d["name"] for d in body["data"]]
    assert data_names, "minor data[] 가 비어 있다"
    # 대분류 전용 이름(중분류 아닌 것)이 하나도 없어야 한다 — 7개 동명 중분류는
    # 중분류 집합에 속하므로 허용된다.
    non_minor = [n for n in data_names if n not in minors]
    assert not non_minor, f"중분류가 아닌 이름이 data[] 에 있다: {non_minor}"
    for item in body["data"]:
        assert item["parent_major"] == parent_map[item["name"]]
    # 손계산 — 소수 둘째 자리까지(AC 본문). AG-5 통과 중분류 중 하나.
    eff = _effective_minors(registry_minor_map)
    checked = 0
    for item in body["data"]:
        members = eff.get(item["name"])
        if not members or len(members) < 5:
            continue
        ref = _ref_minor_return_1m(item["name"], members)
        if ref is None:
            continue
        got = item["returns"]["1m"]["value"]
        assert abs(got - round(ref * 100, 2)) <= 0.011, (
            f"{item['name']}: 응답 {got} vs 손계산 {round(ref * 100, 2)}")
        bench = body["benchmark"]["returns"]["1m"]["value"]
        assert abs(item["excess_returns"]["1m"]["value"] - (got - bench)) <= 0.011, (
            f"{item['name']}: excess = ret - benchmark 위반")
        checked += 1
        if checked >= 3:
            break
    assert checked >= 1, "손계산 가능한 중분류가 없다(단언 공허)"
    # rs_1m_med·대장·쏠림도 중분류 구성원 기준 — 대장 이름이 그 중분류 구성원이다.
    leader_checked = 0
    for item in body["sectors"]:
        leader = (item.get("tv_leader_name") or {}).get("value")
        if not leader:
            continue
        assert leader in eff.get(item["name"], []), (
            f"{item['name']} 대장 {leader} 가 중분류 구성원이 아니다")
        leader_checked += 1
        if leader_checked >= 3:
            break
    assert leader_checked >= 1, "tv_leader 단언이 공허하다"


# ---------------------------------------------------------------------------
# AC-SMG-003 — 벤치마크는 단위와 무관
# ---------------------------------------------------------------------------

def test_ac_smg_003_benchmark_identical_across_units(client: Any) -> None:
    """AC-SMG-003 — group_by=major·minor 의 벤치마크 수익률이 같다.

    같은 유니버스의 합이라 부동소수 합산 순서 차(≈1e-15)만 허용한다 — 구조적으로
    다른 값이면 RED다(되돌림: 벤치마크를 순위 그룹 구성원 합으로 바꾸면 두 단위의
    순위 그룹 수가 18/24로 달라져 값이 어긋난다).
    """
    major = client.get("/api/sectors/ranking").json()["benchmark"]
    minor = client.get("/api/sectors/ranking?group_by=minor").json()["benchmark"]
    for period in ("1w", "1m", "3m"):
        m, n = major["returns"][period]["value"], minor["returns"][period]["value"]
        assert m is not None and n is not None
        assert abs(m - n) <= 1e-9, (
            f"벤치마크가 단위에 의존한다: {period} major {m} vs minor {n}")


# ---------------------------------------------------------------------------
# AC-SMG-004 — 5개 미만 중분류는 제외 표시
# ---------------------------------------------------------------------------

def test_ac_smg_004_under_five_minors_excluded_with_reason(
    client: Any, registry_minor_map: dict[str, list[str]],
) -> None:
    """AC-SMG-004 — 4명 중분류는 excluded[]에, 5명 중분류는 data[]에 있다."""
    resp = client.get("/api/sectors/ranking?group_by=minor")
    assert resp.status_code == 200
    body = resp.json()
    eff = _effective_minors(registry_minor_map)
    data_names = {d["name"] for d in body["data"]}
    excluded = {e["sector"]: e for e in body["excluded"]}
    four = [n for n, m in eff.items() if len(m) == 4]
    five = [n for n, m in eff.items() if len(m) == 5]
    assert four and five, f"4명/5명 중분류가 픽스처에 없다: 4명 {four[:2]} 5명 {five[:2]}"
    for name in four:
        assert name not in data_names, f"{name}(4명)이 data[] 에 있다"
        assert name in excluded, f"{name}(4명)이 excluded[] 에 없다"
        assert excluded[name]["reason"] == "insufficient_members"
        assert excluded[name]["count"] == 4
    for name in five:
        assert name in data_names, f"{name}(5명)이 data[] 에 없다"
    # 전역 불변식 — data[] 의 모든 그룹은 5 이상, <5 는 전부 insufficient_members.
    for d in body["data"]:
        assert d["member_count"] >= 5
    for e in body["excluded"]:
        if e["reason"] == "insufficient_members":
            assert 1 <= e["count"] <= 4
    # 대분류 요청의 excluded[] 는 불변 — reason 조성은 종전(AG-5·excess_return_missing) 그대로.
    default = client.get("/api/sectors/ranking").json()
    default_reasons = Counter(e["reason"] for e in default["excluded"])
    assert set(default_reasons) <= {"insufficient_members", "no_members", "excess_return_missing"}


# ---------------------------------------------------------------------------
# AC-SMG-005 — 잘못된 group_by 는 422
# ---------------------------------------------------------------------------

def test_ac_smg_005_invalid_group_by_rejected(client: Any) -> None:
    """AC-SMG-005 — foo·MINOR 는 422, major·minor 는 200."""
    assert client.get("/api/sectors/ranking?group_by=foo").status_code == 422
    assert client.get("/api/sectors/ranking?group_by=MINOR").status_code == 422
    assert client.get("/api/sectors/ranking?group_by=major").status_code == 200
    assert client.get("/api/sectors/ranking?group_by=minor").status_code == 200
    assert client.get("/api/stage/overview?group_by=foo").status_code == 422
    assert client.get("/api/stage/overview?group_by=MINOR").status_code == 422
    assert client.get("/api/stage/overview?group_by=minor").status_code == 200


# ---------------------------------------------------------------------------
# AC-SMG-006 — 시장·기간 필터가 중분류에도 적용
# ---------------------------------------------------------------------------

def test_ac_smg_006_market_and_period_filters_apply_to_minors(
    client: Any, registry_minor_map: dict[str, list[str]],
) -> None:
    """AC-SMG-006 — kospi·1w minor 요청의 구성원·excluded 가 KOSPI 종목만 기준이다."""
    import pandas as pd

    reg = pd.read_excel(REGISTRY, header=8).rename(
        columns={"종목\n코드": "Code", "종목명": "Name", "시장": "Market"})
    market_of: dict[str, set[str]] = {}
    for minor, g in reg.groupby("산업명(중)"):
        market_of[str(minor)] = set(g["Market"].astype(str))
    eff = _effective_minors(registry_minor_map)
    kosdaq_only = [n for n, ms in market_of.items()
                   if ms == {"KOSDAQ"} and eff.get(n)]

    resp = client.get("/api/sectors/ranking?group_by=minor&market=kospi&period=1w")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    data_names = {d["name"] for d in body["data"]}
    excluded = {e["sector"]: e for e in body["excluded"]}
    assert kosdaq_only, "KOSDAQ 전용 중분류가 픽스처에 없다(단언 공허)"
    for name in kosdaq_only:
        assert name not in data_names, f"{name}(KOSDAQ 전용)이 kospi 응답 data[] 에 있다"
        assert name in excluded, f"{name}(KOSDAQ 전용)이 kospi 응답 excluded[] 에 없다"
        assert excluded[name]["reason"] in ("no_members", "insufficient_members")
    # 기준일 재집계(같은 규칙) — rank·rank_change 가 응답에 있고 baseline_date 가 식힌다.
    assert body.get("baseline_date")
    ranks = sorted(d["rank"] for d in body["data"] if d["rank"] is not None)
    assert ranks == list(range(1, len(ranks) + 1)), "period=1w rank 가 밀집 정수열이 아니다"
    for d in body["data"]:
        assert d["rank_change"] is None or isinstance(d["rank_change"], int)
    # 시장 필터가 member_count 자체를 바꾼다 — kospi 응답의 구성원 합이 all 보다 작다.
    all_resp = client.get("/api/sectors/ranking?group_by=minor").json()
    sum_all = sum(d["member_count"] for d in all_resp["data"])
    sum_kospi = sum(d["member_count"] for d in body["data"])
    assert sum_kospi < sum_all


def test_ac_smg_006_rank_change_follows_same_unit_baseline(
    client: Any, registry_minor_map: dict[str, list[str]],
) -> None:
    """AC-SMG-006 후반 — rank_change 의 기준일 재집계도 중분류 단위다.

    baseline_date 필드의 날짜에서 같은 period(1w) 참조 순위를 독립 재계산해
    rank_change = 기준일 순위 − 현재 순위 를 검산한다(되돌림: build_shared_inputs
    의 group_level 전달 삭제 → 이 요청 자체가 503 으로 RED).
    """
    resp = client.get("/api/sectors/ranking?group_by=minor&period=1w")
    assert resp.status_code == 200
    body = resp.json()
    baseline_date = body.get("baseline_date")
    assert baseline_date, "baseline_date 가 없다"
    conn = sqlite3.connect(WEEKLY_DB)
    try:
        close_at = dict(conn.execute(
            "SELECT Date || '|' || Name, Close FROM stock_prices").fetchall())
        dates = sorted({r[0] for r in conn.execute("SELECT DISTINCT Date FROM stock_prices")})
    finally:
        conn.close()
    from datetime import date as _d, timedelta as _td

    def _anchor(t: str, days: int) -> str | None:
        target = _d.fromisoformat(t) - _td(days=days)
        prev = [x for x in dates if _d.fromisoformat(x) <= target]
        return prev[-1] if prev else None

    eff = _effective_minors(registry_minor_map)
    caps_conn = sqlite3.connect(DAILY_DB)
    try:
        caps = dict(caps_conn.execute("SELECT name, market_cap FROM stock_meta").fetchall())
    finally:
        caps_conn.close()

    def _unit_ret_1w(minor: str, members: list[str], at: str) -> float | None:
        a = _anchor(at, 7)
        if a is None:
            return None
        rets = {}
        for n in members:
            c_now, c_base = close_at.get(f"{at}|{n}"), close_at.get(f"{a}|{n}")
            rets[n] = (float(c_now) / float(c_base) - 1.0) if c_now and c_base and float(c_base) else None
        avail = [n for n in members if rets[n] is not None]
        cap_members = [n for n in avail if caps.get(n) is not None and float(caps[n]) > 0]
        if len(members) < 5 or len(cap_members) < 5:
            return None
        if len(avail) / len(members) < 0.50:
            return None
        w = _ref_capped_weights([float(caps[n]) for n in cap_members])
        return sum(wi * rets[n] for wi, n in zip(w, cap_members))

    cur_vals = {n: _unit_ret_1w(n, eff[n], AS_OF) for n in eff}
    base_vals = {n: _unit_ret_1w(n, eff[n], baseline_date) for n in eff}
    # 순위 방향 — 수익률이 높을수록 rank 1(엔진과 같은 규칙).
    cur_rank: dict[str, int] = {}
    ordered = sorted((v, n) for n, v in cur_vals.items() if v is not None)
    for i, (_v, n) in enumerate(reversed(ordered)):
        cur_rank[n] = i + 1
    base_rank: dict[str, int] = {}
    ordered_b = sorted((v, n) for n, v in base_vals.items() if v is not None)
    for i, (_v, n) in enumerate(reversed(ordered_b)):
        base_rank[n] = i + 1
    got = {d["name"]: d["rank_change"] for d in body["data"]}
    checked = 0
    for name, change in got.items():
        if name not in cur_rank or name not in base_rank:
            continue
        expect = base_rank[name] - cur_rank[name]
        assert change == expect, (
            f"{name}: rank_change {change} != 참조 {expect} (기준일 재집계가 중분류 단위가 아닌 것)")
        checked += 1
        if checked >= 3:
            break
    assert checked >= 1, "rank_change 검산이 공허하다"


# ---------------------------------------------------------------------------
# AC-SMG-007 — 종목 표 대장·순위가 같은 단위 스냅숏을 따름
# ---------------------------------------------------------------------------

def test_ac_smg_007_stage_tv_fields_follow_minor_snapshot(client: Any) -> None:
    """AC-SMG-007 — overview minor 의 tv 필드가 같은 단위 랭킹 대장과 일치한다(AC-VLD-004d)."""
    ranking = client.get("/api/sectors/ranking?group_by=minor").json()
    overview = client.get("/api/stage/overview?group_by=minor").json()
    assert overview["group_by"] == "minor"
    leaders = {s["name"]: (s.get("tv_leader_name") or {}).get("value")
               for s in ranking["sectors"]}
    by_minor: dict[str, list[dict]] = {}
    for st in overview["all_stocks"]:
        by_minor.setdefault(st["sector_minor"] or "기타", []).append(st)
    checked = 0
    for minor, leader in leaders.items():
        if not leader or minor not in by_minor:
            continue
        rows_minor = by_minor[minor]
        present = {s["name"] for s in rows_minor}
        if leader not in present:
            # 리더 종목이 분류 불가(AC-SAG-026)로 overview all_stocks 에 없으면 이
            # 중분류에서는 대장 일치를 관측할 수 없다 — 건너뛴다(공허 허용 아님, 다른
            # 중분류에서 관측한다).
            continue
        flagged = [s["name"] for s in rows_minor if s["is_tv_leader"]]
        assert flagged == [leader], (
            f"{minor}: overview 대장 {flagged} != 랭킹 대장 {leader}")
        ranks = [s["tv_rank_in_group"] for s in rows_minor if s["tv_rank_in_group"]]
        assert len(set(ranks)) == len(ranks), f"{minor}: tv_rank_in_group 중복"
        assert all(1 <= r <= len(present) for r in ranks), f"{minor}: tv_rank 범위 이탈"
        checked += 1
        if checked >= 3:
            break
    assert checked >= 1, "대장 일치 단언이 공허하다"
    # 단위가 실제로 바뀌었음을 보이는 대조 — 최소 한 중분류의 tv 순위가 대분류 모드와 다르다.
    default = client.get("/api/stage/overview").json()
    default_rank = {s["name"]: s["tv_rank_in_group"] for s in default["all_stocks"]}
    minor_rank = {s["name"]: s["tv_rank_in_group"] for s in overview["all_stocks"]}
    diffs = [n for n in minor_rank
             if n in default_rank and minor_rank[n] != default_rank[n]]
    assert diffs, "tv_rank_in_group 가 단위 전환에 전혀 반응하지 않는다"


def test_ac_smg_007_major_fields_stay_major_in_minor_mode(client: Any) -> None:
    """AC-SMG-007 후반 — by_sector·sector_major·weight_in_sector 는 대분류 값 그대로다."""
    default = client.get("/api/stage/overview").json()
    minor = client.get("/api/stage/overview?group_by=minor").json()
    assert sorted(default["by_sector"], key=lambda s: s["sector"]) == \
        sorted(minor["by_sector"], key=lambda s: s["sector"])
    d_map = {s["name"]: s for s in default["all_stocks"]}
    for s in minor["all_stocks"]:
        d = d_map[s["name"]]
        assert s["sector_major"] == d["sector_major"]
        assert s["weight_in_sector"] == d["weight_in_sector"]


# ---------------------------------------------------------------------------
# AC-SMG-009 — 중분류 상세
# ---------------------------------------------------------------------------

def test_ac_smg_009_minor_detail_and_unknown_name(
    client: Any, registry_minor_map: dict[str, list[str]],
) -> None:
    """AC-SMG-009 — group_by=minor 상세는 그 중분류의 상위 종목을 주고 sub_sectors 는 빈 목록."""
    eff = _effective_minors(registry_minor_map)
    name = max(eff, key=lambda n: len(eff[n]))
    resp = client.get(f"/api/sectors/{name}/detail?group_by=minor")
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    assert body["sector_name"] == name
    assert body["sub_sectors"] == []
    assert body["top_stocks"], "top_stocks 가 비어 있다"
    assert len(body["top_stocks"]) <= 5
    conn = sqlite3.connect(DAILY_DB)
    try:
        rows = conn.execute(
            "SELECT name FROM stock_meta WHERE sector_minor = ? ORDER BY rs_12m DESC NULLS LAST",
            (name,)).fetchall()
    finally:
        conn.close()
    expect_top = [r[0] for r in rows[:5]]
    assert [s["name"] for s in body["top_stocks"]] == expect_top
    assert body.get("as_of_date")
    # 없는 이름은 오류가 아니라 빈 응답(대분류 경로와 같다).
    miss = client.get("/api/sectors/존재하지않는중분류/detail?group_by=minor")
    assert miss.status_code == 200
    assert miss.json()["top_stocks"] == []
    assert miss.json()["sub_sectors"] == []
    # 대분류 상세(기본)는 불변 — test_sector_detail_service.py·tests/test_sector_detail.py.
    major_resp = client.get("/api/sectors/Auto/detail")
    assert major_resp.status_code == 200


# ---------------------------------------------------------------------------
# AC-SMG-010 — /api/screen 의 sector_minors
# ---------------------------------------------------------------------------

def test_ac_smg_010_screen_sector_minors_filter(client: Any) -> None:
    """AC-SMG-010 — sector_minors 는 sector_minor IN 조건이고 sectors 와 AND 결합이다."""
    conn = sqlite3.connect(DAILY_DB)
    try:
        rows = conn.execute(
            "SELECT name, sector_major, sector_minor FROM stock_meta").fetchall()
    finally:
        conn.close()
    # 독립 기준 — 전 행을 읽어 파이썬으로 거른다(_build_where 를 거치지 않는다).
    target_minor = max((r[2] for r in rows if r[2]), key=lambda m: sum(1 for r in rows if r[2] == m))
    expect = {r[0] for r in rows if r[2] == target_minor}

    resp = client.post("/api/screen", json={"sector_minors": [target_minor]})
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    got = {s["name"] for grp in body["sectors"] for s in grp["stocks"]}
    assert body["total"] == len(expect)
    assert got == expect, f"sector_minors 필터가 어긋난다: {sorted(got ^ expect)[:5]}"

    target_major = next(r[1] for r in rows if r[2] == target_minor)
    both = client.post("/api/screen", json={
        "sectors": [target_major], "sector_minors": [target_minor]}).json()
    assert both["total"] == len(expect), "sectors AND sector_minors 가 아니다"

    empty = client.post("/api/screen", json={"sector_minors": []}).json()
    default = client.post("/api/screen", json={}).json()
    assert empty["total"] == default["total"], "빈 sector_minors 가 조건을 더했다"


# ---------------------------------------------------------------------------
# AC-SMG-012 — /api/screen 결과의 중분류 구간 연속성
# ---------------------------------------------------------------------------

def _write_stock_meta(path: Path, rows: list[dict]) -> str:
    conn = sqlite3.connect(str(path))
    conn.execute(
        """CREATE TABLE stock_meta (
            code TEXT PRIMARY KEY, name TEXT, market TEXT, market_cap INTEGER,
            sector_major TEXT, sector_minor TEXT, product TEXT, close REAL,
            change_1d REAL, ema10 REAL, ema20 REAL, sma50 REAL, sma100 REAL,
            sma200 REAL, rs_12m REAL, last_updated TEXT)""")
    for r in rows:
        conn.execute(
            "INSERT INTO stock_meta VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (r["code"], r["name"], r.get("market", "KOSPI"), r.get("market_cap", 1000),
             r["sector_major"], r.get("sector_minor"), None, r.get("close", 10000.0),
             1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 50.0, None))
    conn.commit()
    conn.close()
    return str(path)


def test_ac_smg_012_screen_buckets_and_minor_contiguity(client: Any, tmp_path: Any) -> None:
    """AC-SMG-012 — 버킷은 '대 > 중'이고 같은 중분류는 flat 목록에서 한 덩어리다."""
    from backend.services.screen_service import screen_stocks
    from backend.schemas.screen import ScreenRequest

    # 같은 중분류의 종목이 시총순으로 다른 중분류 행 사이에 섞이게 market_cap 을 배열한다.
    rows = [
        {"code": "1", "name": "X1", "sector_major": "가공업", "sector_minor": "X", "market_cap": 900},
        {"code": "2", "name": "Y1", "sector_major": "나공업", "sector_minor": "Y", "market_cap": 800},
        {"code": "3", "name": "X2", "sector_major": "가공업", "sector_minor": "X", "market_cap": 700},
        {"code": "4", "name": "Y2", "sector_major": "나공업", "sector_minor": "Y", "market_cap": 600},
        {"code": "5", "name": "X3", "sector_major": "가공업", "sector_minor": "X", "market_cap": 500},
        # 중분류가 빈 종목 — 버킷은 대분류만.
        {"code": "6", "name": "Z1", "sector_major": "다공업", "sector_minor": "", "market_cap": 400},
    ]
    db = _write_stock_meta(tmp_path / "meta.db", rows)
    body = screen_stocks(ScreenRequest(), db)
    names = [g.sector_name for g in body.sectors]
    assert names == ["가공업 > X", "나공업 > Y", "다공업"], f"버킷 키가 '대 > 중'이 아니다: {names}"
    flat = [s.name for g in body.sectors for s in g.stocks]
    assert flat == ["X1", "X2", "X3", "Y1", "Y2", "Z1"], f"flatMap 순서가 어긋난다: {flat}"
    # 같은 중분류는 한 덩어리(연속)다.
    seen: dict[str, list[int]] = {}
    for i, n in enumerate(flat):
        seen.setdefault(n[0], []).append(i)
    for minor, idxs in seen.items():
        assert idxs == list(range(min(idxs), max(idxs) + 1)), f"중분류 {minor} 가 갈라졌다: {idxs}"
    # 각 버킷의 종목은 한 (대분류, 중분류) 쌍뿐이다.
    for g in body.sectors:
        pairs = {(s.sector_major, s.sector_minor or "") for s in g.stocks}
        assert len(pairs) == 1, f"{g.sector_name} 버킷에 여러 쌍: {pairs}"
