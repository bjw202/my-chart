import sys, json
sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t57")
S="/private/tmp/claude-501/s/794349675000/scratchpad/db/"
W=S+"stock_data_weekly.db"; D=S+"stock_data_daily.db"
from backend.services.sector_ranking_service import get_sector_ranking
from my_chart.analysis.sector_metrics import compute_group_universe, compute_sector_aggregates
r = get_sector_ranking(W, D, group_by="minor")
print("date", r.date, "data", len(r.data), "sectors", len(r.sectors), "excluded", len(r.excluded))
uni = compute_group_universe(W, r.date, daily_db_path=D, group_level="minor")
print("universe", len(uni), "small", sum(1 for v in uni.values() if len(v)<5))
small = {k:v for k,v in uni.items() if len(v)<5}
for k,v in sorted(small.items(), key=lambda kv:(len(kv[1]),kv[0])): print(len(v), k, v)
print("excluded:", [(e.sector,e.reason,e.count) for e in r.excluded])
