# coding: utf-8
"""SPEC-DATA-FRESHNESS-001 — 잔존 행 탐지·정리 스크립트 검증.

AC-DFR-014: 합성 주봉 DB에서 잔존 행 R1·R2만 나열하고(원장 등재 여부 표기), 대조군
C4(조건 ④)·C2(조건 ②)는 제외한다. detect는 읽기 전용(mode=ro)이고 실행 전후
DB sha256이 같다. AC-DFR-015: cleanup은 기본 dry-run(쓰기 0), --apply는 백업을
**먼저** 만들고 정확히 잔존 행만 지우며 멱등이다.

모든 DB는 tmp_path 합성 픽스처만 쓴다 — 운영 DB 실행은 이 SPEC에 없다(D4a).
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pandas
import pytest

from scripts.weekly_sparse_rows import (
    cleanup_rows,
    find_residual_rows,
    make_backup,
)

REPS = ["2026-11-06", "2026-11-13", "2026-11-20", "2026-11-27"]  # 금요일 대표 날짜 4개
NORMAL_STOCKS = [f"N{i:02d}" for i in range(20)]  # 전 종목 20개 — 4개 대표 날짜에 행


def _sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_db(tmp_path: Path) -> str:
    """AC-DFR-014 구성 — 대표 4주 + 잔존 R1·R2 + 대조 C4·C2."""
    db = tmp_path / "weekly.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL, CHG_1W REAL)")
    for name in NORMAL_STOCKS:
        for d in REPS:
            conn.execute("INSERT INTO stock_prices VALUES (?,?,?,?)", (name, d, 100, 0.01))
    # 잔존 R1(원장에 없음): 11-06·11-13·11-17. 11-17이 마지막 행(비대표·희소 날짜).
    for d in ("2026-11-06", "2026-11-13", "2026-11-17"):
        conn.execute("INSERT INTO stock_prices VALUES (?,?,?,?)", ("R1", d, 100, 0.01))
    # 잔존 R2(원장에 있음): 같은 모양, 마지막 행 11-18.
    for d in ("2026-11-06", "2026-11-13", "2026-11-18"):
        conn.execute("INSERT INTO stock_prices VALUES (?,?,?,?)", ("R2", d, 100, 0.01))
    # 대조 C4(조건 ④ 대조): 11-10은 비대표·희소지만 C4의 마지막 행이 아니다.
    for d in ("2026-11-06", "2026-11-10", "2026-11-13"):
        conn.execute("INSERT INTO stock_prices VALUES (?,?,?,?)", ("C4", d, 100, 0.01))
    # 대조 C2(조건 ② 대조): 11-25는 비대표지만 20종목 전체가 같은 날 행을 가져 임계 이상.
    for name in NORMAL_STOCKS:
        conn.execute("INSERT INTO stock_prices VALUES (?,?,?,?)", (name, "2026-11-25", 100, 0.01))
    conn.commit()
    conn.close()
    return str(db)


def _make_registry(tmp_path: Path) -> str:
    """원장 픽스처 — R2만 포함(R1·C4·C2는 없음)."""
    path = tmp_path / "registry.xlsx"
    pandas.DataFrame({"Name": [*NORMAL_STOCKS, "R2"]}).to_excel(path, index=False)
    return str(path)


def test_detect_lists_only_residual_rows_with_registry_flag(tmp_path: Path) -> None:
    db = _make_db(tmp_path)
    registry = _make_registry(tmp_path)
    before = _sha256_of(Path(db))

    rows = find_residual_rows(db, registry)

    after = _sha256_of(Path(db))
    assert before == after, "detect는 DB 파일을 바꾸지 않는다"
    got = {(r.name, r.date) for r in rows}
    assert got == {("R1", "2026-11-17"), ("R2", "2026-11-18")}, got
    by_key = {(r.name, r.date): r.in_registry for r in rows}
    assert by_key[("R1", "2026-11-17")] is False  # 원장 없음
    assert by_key[("R2", "2026-11-18")] is True   # 원장 있음
    # 대조군 제외 — 조건 ④·②의 변별력.
    assert ("C4", "2026-11-10") not in got  # ④: 마지막 행이 아니다
    assert ("N00", "2026-11-25") not in got  # ②: 행 수가 임계 이상이다


def test_detect_opens_read_only(tmp_path: Path) -> None:
    """프로브 — 스크립트가 DB를 읽기 전용 URI로 연다."""
    import inspect

    from scripts import weekly_sparse_rows

    src = inspect.getsource(weekly_sparse_rows)
    assert "mode=ro" in src


def test_cleanup_dry_run_reports_and_writes_nothing(tmp_path: Path) -> None:
    db = _make_db(tmp_path)
    before = _sha256_of(Path(db))

    result = cleanup_rows(db, apply=False)

    assert result["found"] == 2
    assert result["deleted"] == 0
    assert result["backup"] is None
    assert _sha256_of(Path(db)) == before, "dry-run은 쓰기가 없다"


def test_cleanup_apply_backs_up_first_then_deletes_exactly_residuals(tmp_path: Path) -> None:
    db_path = Path(_make_db(tmp_path))
    pre_apply_sha = _sha256_of(db_path)

    result = cleanup_rows(str(db_path), apply=True)

    assert result["deleted"] == 2
    backup = result["backup"]
    assert backup is not None and Path(backup).exists()
    # 백업은 삭제 **전** 상태다 — 내용 해시가 적용 전 DB와 같다.
    assert _sha256_of(Path(backup)) == pre_apply_sha
    # 정확히 잔존 행만 지워졌다 — C4·C2·대표 행은 남는다.
    conn = sqlite3.connect(db_path)
    remaining_r = {r[0] for r in conn.execute(
        "SELECT DISTINCT Name FROM stock_prices WHERE Name LIKE 'R%'")}
    c4_dates = [r[0] for r in conn.execute(
        "SELECT Date FROM stock_prices WHERE Name = 'C4' ORDER BY Date")]
    n25 = conn.execute(
        "SELECT COUNT(*) FROM stock_prices WHERE Date = '2026-11-25'").fetchone()[0]
    conn.close()
    assert remaining_r == {"R1", "R2"}  # 각 R의 마지막 행만 지워졌다(이름은 남는다)
    assert c4_dates == ["2026-11-06", "2026-11-10", "2026-11-13"]
    assert n25 == 20


def test_cleanup_apply_is_idempotent(tmp_path: Path) -> None:
    db_path = Path(_make_db(tmp_path))
    cleanup_rows(str(db_path), apply=True)
    sha_after_first = _sha256_of(db_path)

    result = cleanup_rows(str(db_path), apply=True)

    assert result["found"] == 0
    assert result["deleted"] == 0
    # 두 번째 --apply는 지울 것이 없다 — 백업이 없거나 내용이 같다.
    if result["backup"] is not None:
        assert _sha256_of(Path(result["backup"])) == sha_after_first


def test_backup_failure_prevents_deletion(tmp_path: Path, monkeypatch) -> None:
    """대조 단언(AC-DFR-015) — 백업 단계를 삭제 뒤로 옮기는 되돌림의 RED 조건:
    백업(make_backup)이 예외로 끝나면 삭제가 일어나지 않는다."""
    db_path = Path(_make_db(tmp_path))
    before = _sha256_of(db_path)

    def _boom(_src: str) -> Path:
        raise RuntimeError("backup failed")

    monkeypatch.setattr("scripts.weekly_sparse_rows.make_backup", _boom)
    with pytest.raises(RuntimeError):
        cleanup_rows(str(db_path), apply=True)

    assert _sha256_of(db_path) == before, "백업 실패 시 삭제가 없어야 한다"


def test_make_backup_creates_sibling_copy(tmp_path: Path) -> None:
    db_path = Path(_make_db(tmp_path))
    backup = make_backup(str(db_path))
    assert backup.parent == db_path.parent
    assert backup != db_path and backup.exists()
    assert _sha256_of(backup) == _sha256_of(db_path)
