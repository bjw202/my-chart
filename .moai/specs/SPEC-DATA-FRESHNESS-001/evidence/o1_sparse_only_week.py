# plan-audit iter-2 O-1: 잔존 행 하나만 있는 주(주 전체가 희소)를 격자와 정리 판정이 어떻게 다루는지 본다.
# 합성 주봉 DB를 임시 디렉터리에 만든다(운영 DB 무접촉). 저장소의 weekly_grid 를 그대로 import 한다.
#   전 종목 20개: 금요일 4개(11-06, 11-13, 11-20, 11-27)에 행.
#   종목 S: 10-28(수) 한 행만 있고 그 주에 다른 행이 없다(주 전체가 희소). S 는 그 뒤 행이 없다.
# 판정 ①은 evidence/f12_criterion_ablation.py 와 같은 방식(대표 = ISO 주의 MAX(Date), CG-3 적용 전)으로 계산한다.
import os, sqlite3, statistics, sys, tempfile
from datetime import date

sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t37")
from my_chart.analysis.weekly_grid import compute_weekly_grid  # noqa: E402

rows = [(f"N{i:02d}", d, 100.0) for i in range(20) for d in ("2026-11-06", "2026-11-13", "2026-11-20", "2026-11-27")]
rows.append(("S", "2026-10-28", 50.0))

with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "w.db")
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE stock_prices (Name TEXT, Date TEXT, Close REAL)")
    c.executemany("INSERT INTO stock_prices VALUES (?,?,?)", rows)
    c.commit()

    grid = compute_weekly_grid(path, as_of="2026-12-02")
    print("grid dates:", grid.dates)
    print("grid exclusions (CG-3):", [(e.date, e.row_count) for e in grid.exclusions])

    cnt = dict(c.execute("SELECT Date, COUNT(*) FROM stock_prices GROUP BY Date"))
    weeks = {}
    for d in cnt:
        weeks.setdefault(date.fromisoformat(d).isocalendar()[:2], []).append(d)
    reps = {max(v) for v in weeks.values()}
    thr = statistics.median(cnt[d] for d in reps) * 0.5
    latest = max(reps)
    lastd = dict(c.execute("SELECT Name, MAX(Date) FROM stock_prices GROUP BY Name"))
    active = {n for (n,) in c.execute("SELECT Name FROM stock_prices WHERE Date=?", (latest,))}
    c.close()

    print("CG-1 representative candidates (criterion ① basis):", sorted(reps), "| threshold", thr)
    s = ("S", "2026-10-28")
    conds = {
        "①": s[1] not in reps,
        "②": cnt[s[1]] < thr,
        "③": s[0] not in active,
        "④": lastd[s[0]] == s[1],
    }
    print("S row conditions:", conds, "| detected by ①~④:", all(conds.values()))
    grid_dates = set(grid.dates)
    print("alternative ① (date not in grid.dates):", s[1] not in grid_dates)
