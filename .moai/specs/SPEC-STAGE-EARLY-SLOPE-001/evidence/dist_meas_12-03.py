"""t56 run-time 분포 실측 (AC-ESL-013) — 운영 DB 읽기 전용, 서버 기동 없음.

12-03 기준 30주·40주 Stage별 종목 수, Early 수, Stage 4 Rebound 수,
진입 후보 수(screen_stage2_entry), 섹터 Stage 2 % 상위 5개 섹터를 잰다.
AC-013 루프: SMA10·SMA40 None 행과 30주 slope None 행은 건너뛰고 classify_stage 호출.
분류기 변경 전(기존 규칙)·후(새 규칙) 같은 스크립트로 각각 실행해 progress.md에 나란히 적는다.
"""
import collections
import sqlite3
import sys

sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t56")
from my_chart.analysis import stage_classifier as sc
from my_chart.analysis.sector_metrics import compute_sector_aggregates
from my_chart.analysis.weekly_grid import compute_weekly_grid

DB = "/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db"
DAILY = "/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db"

g = compute_weekly_grid(DB)
date = g.latest.date
grid = list(g.dates)
print("latest", date)

conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
for ma in (30, 40):
    if ma == 30:
        stocks = sc._load_stocks_for_classification(conn, date, ma_weeks=30, grid_dates=grid)
    else:
        stocks = sc._load_stocks_for_classification(conn, date)
    dist = collections.Counter()
    early = 0
    rebound = 0
    for s in stocks:
        if s["SMA10"] is None or s["SMA40"] is None:
            continue
        if s["SMA40_slope"] is None:
            continue
        r = sc.classify_stage(s)
        dist[r.stage] += 1
        if r.detail == "Stage 2 Early":
            early += 1
        if r.detail == "Stage 4 Rebound":
            rebound += 1
    print(f"== {ma}주 == classified {sum(dist.values())} "
          f"dist {dict(sorted(dist.items()))} Early {early} Rebound {rebound}")
    cands = sc.screen_stage2_entry(DB, date, ma_weeks=ma)
    print(f"  stage2_candidates({ma}주): {len(cands)}")
conn.close()

res = compute_sector_aggregates(DB, date, daily_db_path=DAILY, market="all",
                                compute_rank_change=False)

def _v(m):
    return None if m is None else getattr(m, "value", None)

tops = sorted(
    (a for a in res.aggregates),
    key=lambda a: (_v(a.stage2_pct) is None, -(_v(a.stage2_pct) or 0.0)),
)[:5]
for a in tops:
    print(f"sector_top5 {a.name} stage2_pct {_v(a.stage2_pct)} "
          f"members {a.member_count}")
