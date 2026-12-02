# 정리 기준 후보를 읽기 전용으로 측정한다(쓰기 없음).
# 기준: (1) 행의 날짜가 그 ISO 주의 대표 날짜(MAX(Date))가 아님
#       (2) 그 날짜의 종목 행 수가 대표 바 행 수 중앙값의 50% 미만(CG-3과 같은 임계)
#       (3) 그 종목이 최신 대표 날짜에 행이 없음(더 이상 적재되지 않음)
#       (4) 그 행이 그 종목의 마지막 행
import sqlite3, statistics
from datetime import date
c=sqlite3.connect('file:/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db?mode=ro',uri=True)
IDX=('KOSPI','KOSDAQ')
cnt=dict(c.execute("select Date,count(*) from stock_prices where Name not in (?,?) group by Date",IDX).fetchall())
weeks={}
for d in cnt: weeks.setdefault(date.fromisoformat(d).isocalendar()[:2],[]).append(d)
reps={max(v) for v in weeks.values()}
med=statistics.median(cnt[d] for d in reps); thr=med*0.5
latest=max(reps)
active={r[0] for r in c.execute("select Name from stock_prices where Date=?",(latest,))}
lastd=dict(c.execute("select Name,max(Date) from stock_prices group by Name").fetchall())
cand=[(n,d) for n,d in c.execute("select Name,Date from stock_prices where Name not in (?,?)",IDX)
      if d not in reps and cnt[d]<thr and n not in active and lastd[n]==d]
print('latest rep', latest, 'median', med, 'threshold', thr)
print('non-rep dates below threshold:', sorted(d for d in cnt if d not in reps and cnt[d]<thr))
print('candidate rows', len(cand), 'distinct names', len({n for n,_ in cand}))
# 기준 (3)(4)를 빼면 몇 행이 더 잡히는가 — 기준이 넓어지는지 확인
loose=[(n,d) for n,d in c.execute("select Name,Date from stock_prices where Name not in (?,?)",IDX) if d not in reps and cnt[d]<thr]
print('rows on non-rep below-threshold dates (without (3)(4)):', len(loose))
# 비대표 날짜 중 임계 이상인 것(주중 재적재 잔존 등)
print('non-rep dates at/above threshold:', sorted((d,cnt[d]) for d in cnt if d not in reps and cnt[d]>=thr))
