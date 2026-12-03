import sqlite3, sys, collections
sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t56")
from my_chart.analysis import stage_classifier as sc
from my_chart.analysis.weekly_grid import compute_weekly_grid
DB="/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db"
g=compute_weekly_grid(DB); date=g.latest.date; grid=list(g.dates)
print("latest", date, "grid n", len(grid))
conn=sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
# NULL slope 40주
n_null=conn.execute("select count(*) from stock_prices where Date=? and SMA40_Trend_4M is null and SMA40 is not null",(date,)).fetchone()[0]
n_all=conn.execute("select count(*) from stock_prices where Date=?",(date,)).fetchone()[0]
print("rows",n_all,"SMA40 notnull & Trend NULL",n_null)
def overlay(res, row, t1, t2):
    st, det = res.stage, res.detail
    if det!="Stage 2 Early": return st, det
    s=row["SMA40_slope"]
    if s is None: return st, det
    if s>=t1: return 2,"Stage 2 Early"
    if s>=t2: return 2,"Stage 2 Early (warn)"
    return 4,"Stage 4 Rebound"
for ma in (30,40):
    stocks = sc._load_stocks_for_classification(conn,date,ma_weeks=30,grid_dates=grid) if ma==30 else sc._load_stocks_for_classification(conn,date)
    base=collections.Counter(); ov_a=collections.Counter(); ov_b=collections.Counter()
    early=0; early_le0=0; early_lt5=0; early_lt10=0; early_zero=0; none_slope=0; zero_nullmark=0
    for s in stocks:
        if s["SMA10"] is None or s["SMA40"] is None: continue
        if s["SMA40_slope"] is None: none_slope+=1; continue
        r=sc.classify_stage(s)
        base[(r.stage)]+=1
        if r.detail=="Stage 2 Early":
            early+=1; sl=s["SMA40_slope"]
            early_le0 += sl<=0; early_lt5 += sl<-0.05; early_lt10 += sl<-0.10; early_zero += sl==0
        # (가) keep+warn: -10~-5 stays stage 2 ; (나) -10~-5 -> stage1
        st,det=overlay(r,s,-0.05,-0.10); ov_a[(st,det if det.startswith("Stage 2 Early") else "x")]+=1
        # variant B: -10~-5 -> Stage1
        if r.detail=="Stage 2 Early":
            sl=s["SMA40_slope"]
            stB = 2 if sl>=-0.05 else (1 if sl>=-0.10 else 4)
        else: stB=r.stage
        ov_b[stB]+=1
    print(f"== {ma}주 == classified {sum(base.values())}, slope None 제외 {none_slope}")
    print(" base stage", dict(sorted(base.items())), "Early",early,"slope<=0",early_le0,"<-5%",early_lt5,"<-10%",early_lt10,"==0",early_zero)
    # variant A: (가) -10~-5 Early 유지(경고), <-10 Stage4
    a=collections.Counter()
    for s in stocks:
        if s["SMA10"] is None or s["SMA40"] is None or s["SMA40_slope"] is None: continue
        r=sc.classify_stage(s)
        if r.detail=="Stage 2 Early" and s["SMA40_slope"]< -0.10: a[4]+=1
        else: a[r.stage]+=1
    print(" 안(가) Early유지+<-10%→S4:", dict(sorted(a.items())), " Early 남음:", early-early_lt10)
    print(" 안(나) -10~-5→S1, <-10→S4:", dict(sorted(ov_b.items())), " Early 남음:", early-early_lt5)
