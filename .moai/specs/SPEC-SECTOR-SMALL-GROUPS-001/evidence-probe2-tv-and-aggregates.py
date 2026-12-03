import sys, json, logging
logging.disable(logging.CRITICAL)
sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t57")
S="/private/tmp/claude-501/s/794349675000/scratchpad/db/"
W=S+"stock_data_weekly.db"; D=S+"stock_data_daily.db"
from my_chart.analysis import trading_value_metrics as tvm
from my_chart.analysis.sector_metrics import compute_group_universe, compute_sector_aggregates
date="2026-12-03"
uni = compute_group_universe(W, date, daily_db_path=D, group_level="minor")
small = {k for k,v in uni.items() if len(v)<5}
snap = tvm.compute_tv_snapshot(W, D, date, group_level="minor")
print("snapshot groups", len(snap.group_metrics), "small present", len(small & set(snap.group_metrics)))
def f(m): return None if m.value is None else round(m.value,2) if not m.reason else m.reason
for k in sorted(small, key=lambda k:(len(uni[k]),k)):
    g = snap.group_metrics.get(k)
    print(k, len(uni[k]), "leader", g.leader.value or g.leader.reason, "top1", f(g.top1_share), "single", g.single_member, "conc", g.concentrated, "breadth", f(g.breadth), "mult", f(g.multiple), "action", g.action, "shchg", f(g.share_change))
print("--- agg apply_min_members=False")
res = compute_sector_aggregates(W, date, daily_db_path=D, group_level="minor", apply_min_members=False, as_of=date)
print("aggs", len(res.aggregates), "excluded", [(e.sector,e.reason,e.count) for e in res.excluded])
for a in res.aggregates:
    if a.name in small:
        print(a.name, "n", a.member_count, "capw", a.cap_weighted_available, "ret1w", a.returns["1w"].value, a.returns["1w"].reason, "excess1w", a.excess_returns["1w"].value, "rank", a.rank, "rs_avg", a.rs_avg.value, "stage2", a.stage2_pct.value, "nh", a.nh_pct.value, "tv5", getattr(a.trading_value.get("1w"),"value",None))
