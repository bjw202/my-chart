# coding: utf-8
"""SPEC-DATA-FRESHNESS-001 AC-DFR-016 — 변경 전 응답 기준선 캡처 전용 스크립트.

동결 픽스처(``tests/fixtures/frozen/aggregation-2026-08-11/``)에 경로를 고정한 채
1W 값을 내보내는 API 응답 전부를 ``--out`` 디렉터리에 저장한다. 비교 테스트
(``backend/tests/test_data_freshness_api.py::existing_fields_unchanged``)는 이
모듈을 파일 경로로 불러와 경로 고정 목록·요청 목록·운영 경로 차단 단언을
**같은 정의**로 재사용한다.

사용:
    .venv/bin/python scripts/spec_checks/capture_data_freshness_baseline.py \
        --out .moai/state/verify/<session>/data-freshness-baseline

규칙(acceptance.md AC-DFR-016·plan.md M0):
- 저장소 루트는 이 파일 위치에서 구해 ``sys.path`` 맨 앞에 넣는다.
- ``--out`` 이 이미 있고 비어 있지 않으면 아무것도 쓰지 않고 실패한다.
- 모든 응답이 200 이고, 운영 DB·운영 섹터맵을 한 번도 열지 않았을 때만 쓴다.
- 섹터 상세·종목 버블의 섹터 이름은 ranking(all,1w) 첫 행에서 동적으로 정한다.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "frozen" / "aggregation-2026-08-11"
WEEKLY_DB = FIXTURE_DIR / "weekly.db"
DAILY_DB = FIXTURE_DIR / "daily.db"
REGISTRY = FIXTURE_DIR / "registry.xlsx"
INPUT_FILES = {"registry.xlsx": REGISTRY, "daily.db": DAILY_DB, "weekly.db": WEEKLY_DB}

MARKETS = ("all", "kospi", "kosdaq")


def patch_targets(weekly: Path, daily: Path, registry: Path) -> dict[str, Any]:
    """경로 고정 목록. 캡처와 비교 테스트가 같은 정의를 쓴다.

    capture_value_leaders_baseline.py 의 목록에 시장 개요·트리맵 라우터
    (``backend.routers.market``)를 더했다. 두 라우터는 ``backend.deps`` 의
    경로를 모듈 수준에서 가져오므로, 고정하지 않으면 운영 DB를 열어 버린다.
    """
    return {
        "backend.routers.sectors.WEEKLY_DB_PATH": str(weekly),
        "backend.routers.sectors.DAILY_DB_PATH": str(daily),
        "backend.routers.stage.WEEKLY_DB_PATH": str(weekly),
        "backend.routers.stage.DAILY_DB_PATH": str(daily),
        "backend.routers.screen.DAILY_DB_PATH": str(daily),
        "backend.routers.market.WEEKLY_DB_PATH": str(weekly),
        "backend.routers.market.DAILY_DB_PATH": str(daily),
        # 운영 일봉 물러남 경로(sector_advanced._get_stock_meta) — 확장자 없는 기본 경로
        "my_chart.analysis.sector_advanced.DEFAULT_DB_DAILY": str(daily)[: -len(".db")],
        "my_chart.registry.SECTORMAP_PATH": str(registry),
        "my_chart.analysis.sector_metrics.SECTORMAP_PATH": str(registry),
        "my_chart.registry._df_sector": None,
        "my_chart.registry._df_stock": None,
    }


def _ensure_real_registry_module() -> None:
    """결합 실행 오염 방어(A-2, 2026-12-03).

    ``test_ai_report_service.service_module`` fixture 가 ``sys.modules`` 에 남기는
    ``my_chart.registry`` 스텁(SimpleNamespace — SECTORMAP_PATH 속성 없음)이 있으면
    patch 대상 지정이 AttributeError로 깨진다. 스텁은 원복 없이 유출되는 **선존
    결함**(후속 카드 대상 — 리더 결정 B-3)이므로, 이 모듈의 캡처·비교가 실제 모듈
    속성을 patch 하도록 스텁을 내리고 실제 모듈을 다시 임포트하게 한다. 스텁을
    기대하는 시험은 없다(그 fixture가 매 setup 때 다시 깐다).
    """
    import sys

    mod = sys.modules.get("my_chart.registry")
    if mod is not None and not hasattr(mod, "SECTORMAP_PATH"):
        del sys.modules["my_chart.registry"]


@contextlib.contextmanager
def fixed_paths(weekly: Path = WEEKLY_DB, daily: Path = DAILY_DB,
                registry: Path = REGISTRY) -> Iterator[None]:
    """경로 고정 목록 전체를 적용한다."""
    _ensure_real_registry_module()
    with contextlib.ExitStack() as stack:
        for target, value in patch_targets(weekly, daily, registry).items():
            stack.enter_context(patch(target, value))
        yield


@contextlib.contextmanager
def recording() -> Iterator[dict[str, list[str]]]:
    """``sqlite3.connect`` · ``pandas.read_excel`` 를 감싸 열린 경로를 기록한다."""
    import sqlite3

    import pandas

    log: dict[str, list[str]] = {"sqlite": [], "excel": []}
    real_connect = sqlite3.connect
    real_read_excel = pandas.read_excel

    def _connect(database: Any, *args: Any, **kwargs: Any) -> Any:
        log["sqlite"].append(str(database))
        return real_connect(database, *args, **kwargs)

    def _read_excel(io: Any, *args: Any, **kwargs: Any) -> Any:
        log["excel"].append(str(io))
        return real_read_excel(io, *args, **kwargs)

    with patch("sqlite3.connect", _connect), patch("pandas.read_excel", _read_excel):
        yield log


def isolation_errors(log: dict[str, list[str]], registry: Path = REGISTRY) -> list[str]:
    """운영 경로 차단·레지스트리 고정 단언. 어긋난 항목 설명 목록(빈 목록 = 통과)."""
    from my_chart import config

    errors: list[str] = []
    output_dir = str(config.OUTPUT_DIR)
    prod = [p for p in log["sqlite"] if output_dir in p or "stock_data_" in p]
    if prod:
        errors.append(f"운영 DB 경로가 열렸다: {sorted(set(prod))}")
    if not log["sqlite"]:
        errors.append("sqlite3.connect 기록 0건 — 감싸기가 걸리지 않았다")
    prod_map = [p for p in log["excel"] if p == str(config.SECTORMAP_PATH)]
    if prod_map:
        errors.append(f"운영 섹터맵을 읽었다: {prod_map}")
    if not any(p == str(registry) for p in log["excel"]):
        errors.append(f"픽스처 레지스트리 읽기 0건: {log['excel']}")
    return errors


def make_client() -> Any:
    from fastapi.testclient import TestClient

    from backend.main import app

    return TestClient(app)  # with 없이 — lifespan 미실행


def discover_sector(client: Any) -> str:
    """ranking(all,1w) 첫 섹터 이름. 상세·종목 버블의 동적 대상이다."""
    with fixed_paths():
        resp = client.get("/api/sectors/ranking?market=all&period=1w")
    payload = resp.json()
    sectors = payload.get("sectors") or []
    if not sectors:
        raise RuntimeError(f"ranking(all,1w) 응답에 섹터가 없다: status={resp.status_code}")
    return str(sectors[0]["name"])


def requests_list(sector: str) -> list[tuple[str, str, str, dict[str, Any] | None]]:
    """(파일 이름, HTTP 메서드, 경로+쿼리, 본문). 1W 내보내는 응답 전부(plan.md M0)."""
    out: list[tuple[str, str, str, dict[str, Any] | None]] = []
    for m in MARKETS:
        out.append((f"stage-overview-{m}.json", "GET", f"/api/stage/overview?market={m}", None))
    for m in MARKETS:
        out.append((f"sectors-ranking-{m}-1w.json", "GET",
                    f"/api/sectors/ranking?market={m}&period=1w", None))
    out.append(("screen-default.json", "POST", "/api/screen", {}))
    out.append(("market-overview.json", "GET", "/api/market/overview", None))
    out.append(("market-treemap-1w.json", "GET", "/api/market/treemap?period=1w", None))
    safe = sector.replace("/", "_")
    out.append((f"sector-detail-{safe}.json", "GET",
                f"/api/sectors/{sector}/detail?market=all&period=1w", None))
    out.append(("sectors-bubble-1w-all.json", "GET",
                "/api/sectors/bubble?period=1w&market=all", None))
    out.append((f"stock-bubble-{safe}-1w.json", "GET",
                f"/api/sectors/{sector}/bubble?period=1w&market=all", None))
    out.append(("sectors-history-1w-all.json", "GET",
                "/api/sectors/history?period=1w&market=all", None))
    return out


def run_requests(weekly: Path = WEEKLY_DB, daily: Path = DAILY_DB,
                 registry: Path = REGISTRY) -> tuple[dict[str, tuple[int, Any]], list[str]]:
    """1W 응답 전부 → ({파일 이름: (상태 코드, JSON)}, 격리 오류 목록)."""
    client = make_client()
    sector = discover_sector(client)
    results: dict[str, tuple[int, Any]] = {}
    with fixed_paths(weekly, daily, registry), recording() as log:
        for fname, method, url, body in requests_list(sector):
            resp = client.get(url) if method == "GET" else client.post(url, json=body)
            try:
                payload = resp.json()
            except ValueError:
                payload = resp.text
            results[fname] = (resp.status_code, payload)
    return results, isolation_errors(log, registry)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    out: Path = args.out

    if out.exists() and any(out.iterdir()):
        print(f"[거부] --out 디렉터리가 비어 있지 않다(덮어쓰기 금지): {out}", file=sys.stderr)
        return 2

    import backend

    print(f"backend 패키지 경로: {Path(backend.__file__).resolve().parent}")

    results, errors = run_requests()
    bad = {f: s for f, (s, _) in results.items() if s != 200}
    if bad:
        errors.append(f"200 이 아닌 응답: {bad}")
    if errors:
        for e in errors:
            print(f"[실패] {e}", file=sys.stderr)
        return 1

    base_sha = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()

    out.mkdir(parents=True, exist_ok=True)
    for fname, (_status, payload) in results.items():
        (out / fname).write_text(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=1), encoding="utf-8")
    manifest = {
        "base_sha": base_sha,
        "status_codes": {f: s for f, (s, _) in results.items()},
        "files": sorted(results),
        "inputs": {name: {"path": str(p), "sha256": sha256_of(p)}
                   for name, p in INPUT_FILES.items()},
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=1), encoding="utf-8")

    print(f"base_sha: {base_sha}")
    for fname in sorted(results):
        print(f"  {results[fname][0]}  {fname}")
    print("  MANIFEST.json")
    for name, info in manifest["inputs"].items():
        print(f"  sha256 {name}: {info['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
