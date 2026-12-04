import sys, logging
logging.disable(logging.CRITICAL)
sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t57")
S="/private/tmp/claude-501/s/794349675000/scratchpad/db/"
W=S+"stock_data_weekly.db"; D=S+"stock_data_daily.db"
date="2026-12-03"
from my_chart.analysis import trading_value_metrics as tvm
from my_chart.analysis.sector_metrics import compute_group_universe
uni = compute_group_universe(W, date, daily_db_path=D, group_level="minor")
small = {k:v for k,v in uni.items() if len(v)<5}
snap = tvm.compute_tv_snapshot(W, D, date, group_level="minor")
names=[n for v in small.values() for n in v]
print("small stocks", len(names), "in per_stock", sum(1 for n in names if n in snap.per_stock))
for n in small["생명보험"]:
    sh,rk,ld = snap.per_stock[n]; print(n, "share", None if sh.value is None else round(sh.value,1), "rank", rk, "leader", ld)
# stage_service per-stock fill
from backend.services import stage_service as ss
import inspect
print([n for n in dir(ss) if "overview" in n.lower()][:5])
from backend.services.sector_detail_service import get_sector_detail
r = get_sector_detail(D, "생명보험", weekly_db_path=W, group_by="minor")
print("detail fields", list(r.model_dump().keys()))
print("detail top_stocks", [(t.name) for t in r.top_stocks])
