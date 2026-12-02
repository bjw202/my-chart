import sqlite3, statistics
from datetime import date
c=sqlite3.connect('file:/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db?mode=ro',uri=True)
dc=dict(c.execute("select Date,count(*) from stock_prices where Name not in ('KOSPI','KOSDAQ') group by Date").fetchall())
weeks={}
for d in dc: weeks.setdefault(date.fromisoformat(d).isocalendar()[:2],[]).append(d)
reps=sorted(max(v) for v in weeks.values())
med=statistics.median(dc[d] for d in reps)
print('reps',len(reps),'median',med,'excluded reps',[(d,dc[d]) for d in reps if dc[d]<med*0.5])
sparse=[d for d in dc if dc[d]<=5]
print('sparse dates',len(sparse),'sparse dates that are ISO-week reps:',[d for d in sparse if d in reps])
print('weeks containing sparse dates -> rep:',sorted({(d, max(weeks[date.fromisoformat(d).isocalendar()[:2]])) for d in sparse}))
# naive consumers: second-latest distinct date / MAX(Date) per name
print('naive 2nd-latest distinct Date:', c.execute("select distinct Date from stock_prices order by Date desc limit 4").fetchall())
