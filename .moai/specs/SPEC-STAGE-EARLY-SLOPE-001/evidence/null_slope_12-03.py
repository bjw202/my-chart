import sqlite3, sys, collections
sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t56")
from my_chart.analysis import stage_classifier as sc
DB="/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db"
conn=sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
date="2026-12-03"
stocks={s["Name"]:s for s in sc._load_stocks_for_classification(conn,date)}
rows=conn.execute("select Name from stock_prices where Date=? and SMA40_Trend_4M is null and SMA40 is not null",(date,)).fetchall()
c=collections.Counter()
for (n,) in rows:
    if n in sc._INDEX_NAMES: c["index"]+=1; continue
    r=sc.classify_stage(stocks[n]); c[r.detail]+=1
print("NULL slope & SMA40 notnull:",len(rows), dict(c))
z=conn.execute("select count(*) from stock_prices where Date=? and SMA40_Trend_4M=0",(date,)).fetchone()[0]
print("slope exactly 0.0 stored:",z)
# rows with zero slope among Early
c2=collections.Counter()
for n,s in stocks.items():
    if s["SMA40_slope"]==0.0 and s["SMA40"]:
        c2[sc.classify_stage(s).detail]+=1
print("slope==0.0 loaded (NULL 접힘 포함) 판정:", dict(c2))
print(conn.execute("select count(distinct Date) from stock_prices where SMA40_Trend_4M is null and SMA40 is not null").fetchone())
