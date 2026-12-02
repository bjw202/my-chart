# coding: utf-8
"""SPEC-DATA-FRESHNESS-001 AC-DFR-016 — 운영 DB 실데이터 읽기 전용 확인 스크립트.

운영 DB(``Output/stock_data_{daily,weekly}.db``)를 ``mode=ro`` 로만 열어 다음을
출력하고 종료 코드 0 으로 끝난다(쓰기 0 — 실행 전후 sha256 같음):
  1. 주봉 정규 격자의 최신 대표 날짜와 일봉 최신 날짜.
  2. 잔존 행 탐지 수(2026-12-02 관측 19 — 다음 DB 업데이트 뒤 바뀔 수 있다).
  3. 월요일 기준일 ``2026-11-30`` 의 trading_days_5 확인: t−5 세션(2026-11-23),
     그 정의의 1W≥10% 종목 수, 1D≥10% 종목 수, 두 집합이 같지 **않다**는 불변식
     (월요일=1D 문제가 정의에서 사라졌음을 실데이터로 고정 — REQ-DFR-011).

사용:
    .venv/bin/python scripts/spec_checks/check_data_freshness_live.py
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from my_chart.analysis.period_returns import (
    SESSIONS_BACK,
    market_trading_calendar,
)  # noqa: E402
from my_chart.analysis.weekly_grid import compute_weekly_grid  # noqa: E402


def _primary_output_dir() -> Path:
    """운영 Output 디렉터리 — 이 워크트리에는 없으므로 주 체크아웃에서 찾는다(plan §F3).

    git common dir(``<주 체크아웃>/.git``)의 부모가 주 체크아웃이다. ``DFR_LIVE_DB_DIR``
    환경 변수가 있으면 그것이 이긴다(명시 지정 우선). my_chart.config 는 패키지 위치
    기준이라 워크트리에서는 워크트리 자신의 Output 을 가리키므로 여기서 쓰지 않는다.
    """
    env = os.environ.get("DFR_LIVE_DB_DIR")
    if env:
        return Path(env)
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True, text=True, check=True).stdout.strip()
    return Path(common).parent / "Output"


DAILY_DB = str(_primary_output_dir() / "stock_data_daily.db")
WEEKLY_DB = str(_primary_output_dir() / "stock_data_weekly.db")

MONDAY_REFERENCE = "2026-11-30"
MONDAY_T5 = "2026-11-23"


def _sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    daily_path = Path(DAILY_DB)
    weekly_path = Path(WEEKLY_DB)
    if not daily_path.exists() or not weekly_path.exists():
        print(f"[오류] 운영 DB 부재: {daily_path} / {weekly_path}", file=sys.stderr)
        return 2

    before = {p: _sha256_of(p) for p in (daily_path, weekly_path)}

    # 1. 최신 대표 날짜(정규 격자)와 일봉 최신 날짜 — 읽기 전용 연결.
    grid = compute_weekly_grid(str(weekly_path))
    latest_rep = grid.latest.date if grid.latest is not None else None
    conn_d = sqlite3.connect(f"file:{DAILY_DB}?mode=ro", uri=True)
    try:
        daily_latest = conn_d.execute(
            "SELECT MAX(Date) FROM stock_prices").fetchone()[0]
        calendar = market_trading_calendar(conn_d)
        t5_date = calendar[-1 - SESSIONS_BACK] if len(calendar) > SESSIONS_BACK else None
        end_date = calendar[-1] if calendar else None

        # trading_days_5 1W와 1D 집합(≥10%) — AC-DFR-016 은 월요일 기준일
        # ``2026-11-30`` 이 달력에 남아 있는 한 **그 날짜를 기준으로** 계산하라는
        # 것이다(뒤 날짜가 더 쌓여도 창은 11-30 에 고정).
        t5_set: set[str] = set()
        d1_set: set[str] = set()
        ref_in_calendar = MONDAY_REFERENCE in calendar
        ref_idx = calendar.index(MONDAY_REFERENCE) if ref_in_calendar else -1
        if ref_in_calendar and ref_idx >= SESSIONS_BACK:
            t5_date = calendar[ref_idx - SESSIONS_BACK]
            end_date = MONDAY_REFERENCE
            prev_date = calendar[ref_idx - 1]
            closes: dict[str, dict[str, float]] = {}
            for d in (t5_date, end_date, prev_date):
                rows = conn_d.execute(
                    "SELECT Name, Close FROM stock_prices WHERE Date = ?", (d,)).fetchall()
                closes[d] = {str(n): float(c) for n, c in rows if c is not None}
            base = closes.get(t5_date, {})
            last = closes.get(end_date, {})
            for name, c in last.items():
                b = base.get(name)
                if b and b > 0 and c / b - 1 >= 0.10:
                    t5_set.add(name)
            prev = closes.get(prev_date, {})
            for name, c in last.items():
                p = prev.get(name)
                if p and p > 0 and c / p - 1 >= 0.10:
                    d1_set.add(name)
        else:
            end_date = calendar[-1] if calendar else None
    finally:
        conn_d.close()

    # 2. 잔존 행 탐지(weekly_sparse_rows 재사용 — 같은 판정, 스크립트 읽기 전용).
    from scripts.weekly_sparse_rows import find_residual_rows

    residual = find_residual_rows(str(weekly_path))

    print(f"주봉 최신 대표 날짜: {latest_rep}")
    print(f"일봉 최신 날짜: {daily_latest}")
    print(f"잔존 행 탐지 수: {len(residual)}")

    print(f"기준일 {MONDAY_REFERENCE} 확인(그 행이 시장 거래일 달력에 남아 있는 동안 계산):")
    if end_date == MONDAY_REFERENCE:
        print(f"  t−{SESSIONS_BACK} 세션: {t5_date} (기대 {MONDAY_T5})")
        print(f"  trading_days_5 1W≥10%: {len(t5_set)}종")
        print(f"  1D≥10%: {len(d1_set)}종")
        if t5_set == d1_set:
            print("  [실패] 두 집합이 같다 — 월요일 1W가 1D로 수렴했다(REQ-DFR-011 위반)")
            return 1
        print(f"  불변식 통과: 두 집합이 다르다 (차집합 {len(t5_set - d1_set)}종)")
    else:
        print(f"  {MONDAY_REFERENCE} 이(가) 달력에 없다(첫 {SESSIONS_BACK + 1}세션 안이거나 사라짐) — 건너뜀")

    after = {p: _sha256_of(p) for p in (daily_path, weekly_path)}
    if before != after:
        print("[오류] 실행 전후 DB sha256 이 다르다 — 쓰기가 일어났다", file=sys.stderr)
        return 1
    print("DB sha256 불변: 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
