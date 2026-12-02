# coding: utf-8
"""SPEC-PRICE-BADGES-001 실데이터 읽기 전용 점검 — AC-PBG-005(offset)·016(badges).

운영 주봉·일봉 DB를 ``file:…?mode=ro`` 로만 연다(쓰기 없음, 개발 서버 기동 없음).
``(라) stage_dist`` 는 서비스 응답 경로가 rw 연결로 열므로, DB를 임시 디렉터리로
복사해 그 복사본에서 응답을 만들고 같은 복사본에 분류기를 직접 적용해 비교한다
(운영 DB에는 ro 조회만 한다).

사용:
    python scripts/spec_checks/check_price_badges_live.py offset \
        --weekly /path/stock_data_weekly.db
    python scripts/spec_checks/check_price_badges_live.py badges \
        --weekly /path/stock_data_weekly.db --daily /path/stock_data_daily.db

판정 줄(acceptance.md AC-PBG-005·016 형식):
    PBG_LIVE offset n=<N> max_abs_diff=<x> PASS|FAIL        (N ≥ 1000, diff ≤ 1e-9)
    PBG_LIVE from_sma50 sample=<종목> stored=<a> recomputed=<b> PASS|FAIL
    PBG_LIVE level_sum extended=… overheated=… none=… missing=… total=… PASS|FAIL
    PBG_LIVE position_sum above=… equal=… below=… missing=… total=… PASS|FAIL
    PBG_LIVE stage_dist response=<s1,s2,s3,s4> direct=<s1,s2,s3,s4> PASS|FAIL
    PBG_LIVE range flagged_share=<x> PASS|FAIL               (0 < x < 0.20)
"""
from __future__ import annotations

import argparse
import shutil
import sqlite3
import statistics
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

_INDEX_NAMES = ("KOSPI", "KOSDAQ")


def ro_connect(path: str) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def grid_dates(db_path: str) -> list[str]:
    """정규 격자 날짜 목록(CG-1·CG-3 규칙) — 읽기 전용.

    ``compute_weekly_grid`` 는 rw 연결로 여므로, 스크립트는 같은 규칙의 지역 복제로
    읽기 전용을 지킨다(격자 규칙 자체는 weekly_grid CG-1/CG-3 그대로).
    """
    conn = ro_connect(db_path)
    try:
        q = ("SELECT Date, COUNT(*) FROM stock_prices "
             f"WHERE Name NOT IN ({', '.join(['?'] * len(_INDEX_NAMES))}) GROUP BY Date")
        date_counts: dict[str, int] = dict(conn.execute(q, _INDEX_NAMES).fetchall())
    finally:
        conn.close()
    weeks: dict[tuple[int, int], list[str]] = {}
    for d in date_counts:
        iy, iw, _ = date.fromisoformat(d).isocalendar()
        weeks.setdefault((iy, iw), []).append(d)
    rep = sorted(max(v) for v in weeks.values())
    if not rep:
        return []
    median = statistics.median(date_counts[d] for d in rep)
    threshold = median * 0.5
    return [d for d in rep if date_counts[d] >= threshold]


# ---------------------------------------------------------------------------
# offset — AC-PBG-005 (4칸 규칙이 저장 SMA40_Trend_1M 을 재현하는가)
# ---------------------------------------------------------------------------

def cmd_offset(weekly: str) -> int:
    from my_chart.analysis.price_badges import prev4_grid_date

    dates = grid_dates(weekly)
    if not dates:
        print("PBG_LIVE offset n=0 max_abs_diff=nan FAIL (빈 격자)")
        return 1
    ref = dates[-1]
    prev4 = prev4_grid_date(dates, ref)
    conn = ro_connect(weekly)
    try:
        now_map = dict(conn.execute(
            "SELECT Name, SMA40 FROM stock_prices WHERE Date = ?", (ref,)).fetchall())
        prev_map = (dict(conn.execute(
            "SELECT Name, SMA40 FROM stock_prices WHERE Date = ?", (prev4,)).fetchall())
            if prev4 else {})
        trend_map = dict(conn.execute(
            "SELECT Name, SMA40_Trend_1M FROM stock_prices WHERE Date = ?",
            (ref,)).fetchall())
    finally:
        conn.close()

    n = 0
    max_diff = 0.0
    for name, sma40_now in now_map.items():
        if name in _INDEX_NAMES:
            continue
        stored = trend_map.get(name)
        prev = prev_map.get(name)
        if stored is None or sma40_now is None or prev is None or prev == 0:
            continue
        diff = abs((float(sma40_now) / float(prev) - 1.0) - float(stored))
        n += 1
        max_diff = max(max_diff, diff)
    ok = n >= 1000 and max_diff <= 1e-9
    print(f"PBG_LIVE offset n={n} max_abs_diff={max_diff:.2e} "
          f"{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# badges — AC-PBG-016 ((가)~(마) 불변식·범위)
# ---------------------------------------------------------------------------

def cmd_badges(weekly: str, daily: str) -> int:
    from my_chart.analysis.price_badges import overheat_level, sma30_position, slope_state
    from my_chart.analysis.price_badges import prev4_grid_date

    dates = grid_dates(weekly)
    ref = dates[-1]
    prev4 = prev4_grid_date(dates, ref)

    wconn = ro_connect(weekly)
    try:
        name_rows = wconn.execute(
            "SELECT Name, Close, SMA10, SMA30, CHG_3M FROM stock_prices "
            "WHERE Date = ?", (ref,)).fetchall()
        prev_map: dict[str, float | None] = {}
        if prev4:
            prev_map = dict(wconn.execute(
                "SELECT Name, SMA30 FROM stock_prices WHERE Date = ?",
                (prev4,)).fetchall())
    finally:
        wconn.close()

    dconn = ro_connect(daily)
    try:
        f50_map = dict(dconn.execute(
            "SELECT Name, FromSMA50 FROM stock_prices WHERE Date = ?",
            (ref,)).fetchall())
    finally:
        dconn.close()

    # (가) from_sma50 — 저장값 최대 종목을 최근 50 일봉 종가로 재계산한다.
    usable = {k: v for k, v in f50_map.items()
              if k not in _INDEX_NAMES and v is not None}
    sample = max(usable, key=usable.get) if usable else None
    if sample is None:
        print("PBG_LIVE from_sma50 sample=none stored=none recomputed=none FAIL")
        return 1
    dconn = ro_connect(daily)
    try:
        closes = [r[0] for r in dconn.execute(
            "SELECT Close FROM stock_prices WHERE Name = ? ORDER BY Date DESC "
            "LIMIT 50", (sample,)).fetchall()]
    finally:
        dconn.close()
    stored = float(usable[sample])
    recomputed: float | None = None
    if len(closes) >= 50:
        sma50 = sum(float(c) for c in closes[:50]) / 50.0
        if sma50 > 0:
            recomputed = (float(closes[0]) - sma50) / sma50 * 100.0
    ga_ok = recomputed is not None and round(stored, 2) == round(recomputed, 2)
    print(f"PBG_LIVE from_sma50 sample={sample} stored={stored:.2f} "
          f"recomputed={recomputed:.2f} {'PASS' if ga_ok else 'FAIL'}"
          if recomputed is not None else
          f"PBG_LIVE from_sma50 sample={sample} stored={stored:.2f} "
          f"recomputed=none FAIL")

    # (나)(다)(마) — 전 종목 1회 순회.
    extended = overheated = none_c = missing_lvl = 0
    above = equal = below = missing_pos = 0
    for name, close, sma10, sma30, chg_3m in name_rows:
        if name in _INDEX_NAMES:
            continue
        f50 = f50_map.get(name)
        dev = None
        if close is not None and sma10 is not None and float(sma10) > 0:
            dev = (float(close) - float(sma10)) / float(sma10) * 100.0
        c3 = None if chg_3m is None else float(chg_3m) * 100.0
        level, _reason, _eval = overheat_level(
            None if f50 is None else float(f50), dev, c3)
        if level == "extended":
            extended += 1
        elif level == "overheated":
            overheated += 1
        elif level == "none":
            none_c += 1
        else:
            missing_lvl += 1

        if sma30 is None:
            missing_pos += 1
        else:
            pos, _dist = sma30_position(
                None if close is None else float(close), float(sma30))
            if pos == "above":
                above += 1
            elif pos == "below":
                below += 1
            elif pos == "equal":
                equal += 1
            else:
                missing_pos += 1

    total = sum(1 for name, *_ in name_rows if name not in _INDEX_NAMES)
    na_ok = extended + overheated + none_c + missing_lvl == total
    print(f"PBG_LIVE level_sum extended={extended} overheated={overheated} "
          f"none={none_c} missing={missing_lvl} total={total} "
          f"{'PASS' if na_ok else 'FAIL'}")
    da_ok = above + equal + below + missing_pos == total
    print(f"PBG_LIVE position_sum above={above} equal={equal} below={below} "
          f"missing={missing_pos} total={total} {'PASS' if da_ok else 'FAIL'}")

    flagged = extended + overheated
    share = flagged / total if total else 0.0
    ma_ok = 0.0 < share < 0.20
    print(f"PBG_LIVE range flagged_share={share:.4f} {'PASS' if ma_ok else 'FAIL'}")

    # (라) — 서비스 응답 분포 vs 분류기 직접 적용. 서비스는 rw 연결로 열므로
    # 임시 복사본에서 응답을 만든다(운영 DB에는 ro 조회만 했다).
    resp_counts, direct_counts = _stage_dist_via_copy(weekly, daily, ref, dates)
    ra_ok = resp_counts == direct_counts
    print(f"PBG_LIVE stage_dist response={resp_counts} direct={direct_counts} "
          f"{'PASS' if ra_ok else 'FAIL'}")

    all_ok = ga_ok and na_ok and da_ok and ma_ok and ra_ok
    return 0 if all_ok else 1


def _stage_dist_via_copy(
    weekly: str, daily: str, ref: str, dates: list[str],
) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int]]:
    """복사본에서 서비스 응답 분포와 직접 분류 분포를 계산한다((라))."""
    with tempfile.TemporaryDirectory(prefix="pbg-live-") as td:
        w_copy = str(Path(td) / "weekly.db")
        d_copy = str(Path(td) / "daily.db")
        shutil.copy2(weekly, w_copy)
        shutil.copy2(daily, d_copy)

        from backend.services.stage_service import get_stage_overview

        response = get_stage_overview(w_copy, daily_db_path=d_copy, market="all")
        dist = response.distribution
        resp_counts = (dist.stage1, dist.stage2, dist.stage3, dist.stage4)

        conn = ro_connect(w_copy)
        try:
            from my_chart.analysis.stage_classifier import (
                _load_stocks_for_classification,
                classify_stage_or_none,
            )

            rows = _load_stocks_for_classification(conn, ref)
        finally:
            conn.close()
        direct = {1: 0, 2: 0, 3: 0, 4: 0}
        for row in rows:
            stage, _detail = classify_stage_or_none(row)
            if stage is not None:
                direct[stage] += 1
        return resp_counts, (direct[1], direct[2], direct[3], direct[4])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_off = sub.add_parser("offset", help="AC-PBG-005 — 4칸 규칙 vs 저장 SMA40_Trend_1M")
    p_off.add_argument("--weekly", required=True)
    p_bad = sub.add_parser("badges", help="AC-PBG-016 — 배지 불변식·범위")
    p_bad.add_argument("--weekly", required=True)
    p_bad.add_argument("--daily", required=True)
    args = parser.parse_args(argv)

    if args.cmd == "offset":
        return cmd_offset(args.weekly)
    return cmd_badges(args.weekly, args.daily)


if __name__ == "__main__":
    raise SystemExit(main())
