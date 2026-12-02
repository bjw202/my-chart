# coding: utf-8
"""주봉 DB 잔존 행 탐지·정리 스크립트 — SPEC-DATA-FRESHNESS-001 (REQ-DFR-014/015).

잔존 행 판정 조건(spec.md §1.4, 네 조건 모두):
  ① 그 날짜가 자기 ISO 주의 대표 날짜 후보(CG-1 = 주의 MAX(Date), CG-3 배제 날짜 포함)가 아니다.
  ② 그 날짜의 종목 행 수(지수 제외 — 격자와 같은 셈)가 대표 바 행 수 중앙값의 50% 미만이다.
  ③ 그 종목이 최신 대표 날짜에 행이 없다 (①④에서 따라 나온다 — 변별력은 ②와 ④에 있다).
  ④ 그 행이 그 종목의 마지막 행이다.

하위 명령:
  detect  — 읽기 전용 탐지. 목록(종목·날짜·원장 등재 여부)을 출력하고 절대 쓰지 않는다.
  cleanup — 기본 dry-run(삭제 대상만 보고). ``--apply`` 로 명시했을 때만 같은 폴더에
            시각이 붙은 백업을 **먼저** 만들고 조건 일치 행만 지운다. 멱등(두 번 돌면 0행).

사용(사용자 절차는 plan.md §G D4):
  python scripts/weekly_sparse_rows.py detect --db <주봉 DB> --registry <원장 xlsx>
  python scripts/weekly_sparse_rows.py cleanup --db <주봉 DB>            # dry-run
  python scripts/weekly_sparse_rows.py cleanup --db <주봉 DB> --apply    # 백업 + 삭제

이 SPEC의 run 단계에서는 운영 DB에 실행하지 않는다(D4a) — 검증은 합성 DB로만 한다.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sqlite3
import statistics
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# 격자의 대표 날짜·임계값을 재사용한다(같은 판단을 두 번 구현하지 않음 — plan.md M5).
from my_chart.analysis.weekly_grid import compute_weekly_grid, GRID_VERSION


@dataclass(frozen=True)
class ResidualRow:
    """잔존 행 한 건."""

    name: str
    date: str
    in_registry: bool


def _sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registry_names(registry_path: str | None) -> set[str] | None:
    """원장(sectormap xlsx)의 종목명 집합. ``--registry`` 가 없으면 None(판정 생략)."""
    if not registry_path:
        return None
    import pandas

    df = pandas.read_excel(registry_path)
    name_col = "Name" if "Name" in df.columns else df.columns[0]
    return {str(v).strip() for v in df[name_col].dropna().tolist()}


def _index_names(conn: sqlite3.Connection) -> list[str]:
    """주봉 DB의 지수 행 이름 — 격자(CG 규칙)가 세지 않는 대상과 같게 하려고 DB에서 읽는다.

    weekly_grid 는 KOSPI/KOSDAQ 을 고정 상수로 제외한다. 스크립트는 같은 상수를 쓰되
    DB에 실제로 있는 지수만 건너뛰게 하기 위해 교집합으로 좁힌다.
    """
    from my_chart.analysis.weekly_grid import _INDEX_NAMES

    try:
        rows = conn.execute("SELECT DISTINCT Name FROM stock_prices").fetchall()
    except sqlite3.OperationalError:
        return []
    names = {str(r[0]) for r in rows}
    return [n for n in _INDEX_NAMES if n in names]


def find_residual_rows(db_path: str, registry_path: str | None = None) -> list[ResidualRow]:
    """잔존 행(§1.4 네 조건)을 읽기 전용으로 찾는다.

    열기는 ``mode=ro`` URI 로만 한다 — 이 함수는 절대 쓰지 않는다(REQ-DFR-014).
    """
    registry_names = _load_registry_names(registry_path)
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        grid = compute_weekly_grid(db_path)
        if grid.latest is None and not grid.dates:
            return []

        # ① 대표 날짜 후보(CG-1 전체) = 정규 격자 날짜 ∪ CG-3 배제 날짜.
        #    격자 날짜만 쓰면 주 전체가 희소한 주의 유일 행까지 잔존 행으로 잡힌다
        #    (evidence/o1_sparse_only_week.txt) — 그 행은 지우지 않는 쪽이다.
        rep_dates = sorted(set(grid.dates) | {e.date for e in grid.exclusions})
        rep_set = set(rep_dates)

        # ② 임계값 = 대표 바 행 수 중앙값 × 0.5 — 격자 산출물(bar.row_count)에서만 계산한다.
        counts: dict[str, int] = {bar.date: bar.row_count for bar in grid.history}
        if grid.latest is not None:
            counts[grid.latest.date] = grid.latest.row_count
        for e in grid.exclusions:
            counts[e.date] = e.row_count
        if not counts:
            return []
        threshold = statistics.median(counts.values()) * 0.5

        index_names = _index_names(conn)
        idx_clause = ""
        idx_params: list[str] = []
        if index_names:
            idx_clause = f"AND sp.Name NOT IN ({', '.join(['?'] * len(index_names))})"
            idx_params = index_names

        # ① + ④ 후보: 대표 날짜가 아니고, 그 종목의 마지막 행인 날짜.
        placeholders = ", ".join(["?"] * len(rep_dates))
        rep_clause = f"AND sp.Date NOT IN ({placeholders})" if rep_dates else ""
        candidates = conn.execute(
            f"""SELECT sp.Name, sp.Date
                FROM stock_prices sp
                WHERE 1=1 {idx_clause} {rep_clause}
                  AND sp.Date = (SELECT MAX(x.Date) FROM stock_prices x WHERE x.Name = sp.Name)""",
            [*idx_params, *rep_dates],
        ).fetchall()

        # ② 후보 날짜별 행 수(지수 제외 — 격자와 같은 셈).
        cand_dates = sorted({str(d) for _n, d in candidates})
        date_counts: dict[str, int] = {}
        if cand_dates:
            ph = ", ".join(["?"] * len(cand_dates))
            rows = conn.execute(
                f"""SELECT Date, COUNT(*) FROM stock_prices
                    WHERE Name NOT IN ({', '.join(['?'] * len(index_names)) if index_names else "''"})
                      AND Date IN ({ph})
                    GROUP BY Date""",
                [*index_names, *cand_dates],
            ).fetchall()
            date_counts = {str(d): int(c) for d, c in rows}

        out: list[ResidualRow] = []
        for name, d in candidates:
            name_s = str(name)
            date_s = str(d)
            if date_counts.get(date_s, 0) >= threshold:
                continue  # ② 탈락 — 전 종목이 함께 있는 비대표 날짜(조건 ④ 대조군)다.
            out.append(ResidualRow(
                name=name_s,
                date=date_s,
                in_registry=(registry_names is not None and name_s in registry_names),
            ))
        return sorted(out, key=lambda r: (r.date, r.name))
    finally:
        conn.close()


def make_backup(db_path: str) -> Path:
    """같은 폴더에 시각이 붙은 백업 사본을 만들고 경로를 돌려준다.

    cleanup 은 삭제 **전에** 이 함수를 부른다 — 예외가 나면 삭제가 일어나지 않는다.
    (되돌림 대조: 백업을 삭제 뒤로 옮기면 예외 주입 시 백업 없이 삭제되어 RED.)
    """
    src = Path(db_path)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = src.with_name(f"{src.stem}.backup_{stamp}{src.suffix}")
    shutil.copy2(src, dst)
    return dst


def cleanup_rows(db_path: str, apply: bool = False,
                 registry_path: str | None = None) -> dict[str, object]:
    """잔존 행을 정리한다. 기본 dry-run, ``--apply`` 일 때만 쓴다(REQ-DFR-015).

    반환: {mode, found, backup, deleted} — deleted 는 dry-run 에서 항상 0이다.
    멱등: 정리 후 같은 함수를 다시 돌리면 found=0 이다.
    """
    rows = find_residual_rows(db_path, registry_path)
    result: dict[str, object] = {
        "mode": "apply" if apply else "dry-run",
        "found": len(rows),
        "backup": None,
        "deleted": 0,
    }
    if not apply or not rows:
        return result

    # 백업을 **먼저** 만든다(삭제 전 — REQ-DFR-015). make_backup 이 예외로 끝나면
    # 이 아래의 DELETE 는 실행되지 않는다.
    backup = make_backup(db_path)
    conn = sqlite3.connect(db_path)
    try:
        for r in rows:
            cur = conn.execute(
                "DELETE FROM stock_prices WHERE Name = ? AND Date = ?", (r.name, r.date))
            result["deleted"] = result["deleted"] + cur.rowcount  # type: ignore[operator]
        conn.commit()
    finally:
        conn.close()
    result["backup"] = str(backup)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_det = sub.add_parser("detect", help="잔존 행 목록(읽기 전용)")
    p_det.add_argument("--db", required=True)
    p_det.add_argument("--registry", default=None, help="종목 원장 xlsx(등재 여부 표기)")
    p_det.add_argument("--json", action="store_true")

    p_clean = sub.add_parser("cleanup", help="잔존 행 정리(기본 dry-run)")
    p_clean.add_argument("--db", required=True)
    p_clean.add_argument("--registry", default=None)
    p_clean.add_argument("--apply", action="store_true", help="실제 삭제(백업 먼저)")
    p_clean.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    db_path: str = args.db
    if not Path(db_path).exists():
        print(f"[오류] DB 파일이 없다: {db_path}", file=sys.stderr)
        return 2

    if args.command == "detect":
        before = _sha256_of(Path(db_path))
        rows = find_residual_rows(db_path, args.registry)
        after = _sha256_of(Path(db_path))
        if before != after:
            print("[오류] 탐지 중 DB 파일이 바뀌었다(있어서는 안 되는 일)", file=sys.stderr)
            return 1
        if args.json:
            import json

            print(json.dumps(
                [{"name": r.name, "date": r.date, "in_registry": r.in_registry} for r in rows],
                ensure_ascii=False, indent=1))
        else:
            print(f"grid_version: {GRID_VERSION}")
            print(f"잔존 행 {len(rows)}건")
            for r in rows:
                reg = "원장 있음" if r.in_registry else "원장 없음"
                print(f"  {r.date}  {r.name}  ({reg})")
        return 0

    # cleanup
    before = _sha256_of(Path(db_path))
    result = cleanup_rows(db_path, apply=bool(args.apply), registry_path=args.registry)
    if args.json:
        import json

        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        print(f"모드: {result['mode']}")
        print(f"삭제 대상(또는 삭제된) 행: {result['found']}건"
              + (f" (실제 삭제 {result['deleted']}행)" if args.apply else " — dry-run, 쓰기 없음"))
        if result["backup"]:
            print(f"백업: {result['backup']}")
    if not args.apply:
        after = _sha256_of(Path(db_path))
        if before != after:
            print("[오류] dry-run 인데 DB 파일이 바뀌었다", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
