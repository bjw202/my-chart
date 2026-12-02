# plan-audit D-7: 정리 조건 ①~④ 각각을 하나씩 뺐을 때 결과가 바뀌는지(변별력) 잰다.
# (가) 운영 주봉 DB — 읽기 전용(mode=ro). (나) 메모리 안 합성 DB — 디스크에 아무것도 쓰지 않는다.
import sqlite3, statistics
from datetime import date
IDX = ('KOSPI', 'KOSDAQ')

def rows_for(c, drop=None):
    cnt = dict(c.execute("select Date,count(*) from stock_prices where Name not in (?,?) group by Date", IDX).fetchall())
    weeks = {}
    for d in cnt:
        weeks.setdefault(date.fromisoformat(d).isocalendar()[:2], []).append(d)
    reps = {max(v) for v in weeks.values()}
    thr = statistics.median(cnt[d] for d in reps) * 0.5
    latest = max(reps)
    active = {r[0] for r in c.execute("select Name from stock_prices where Date=?", (latest,))}
    lastd = dict(c.execute("select Name,max(Date) from stock_prices group by Name").fetchall())
    conds = {
        1: lambda n, d: d not in reps,
        2: lambda n, d: cnt[d] < thr,
        3: lambda n, d: n not in active,
        4: lambda n, d: lastd[n] == d,
    }
    out = []
    for n, d in c.execute("select Name,Date from stock_prices where Name not in (?,?)", IDX):
        if all(f(n, d) for k, f in conds.items() if k != drop):
            out.append((n, d))
    return sorted(out)

print('## (가) 운영 주봉 DB, 읽기 전용')
prod = sqlite3.connect('file:/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db?mode=ro', uri=True)
base = rows_for(prod)
print('all four ->', len(base))
for k in (1, 2, 3, 4):
    r = rows_for(prod, drop=k)
    print(f'drop ({k}) ->', len(r), '| extra vs all-four:', len(set(r) - set(base)))

print('## (나) 합성 DB (메모리, 쓰기 없음)')
m = sqlite3.connect(':memory:')
m.execute('create table stock_prices(Name text, Date text)')
full = [f'S{i:03d}' for i in range(20)]           # 전 종목 20개
dates = ['2026-11-06', '2026-11-13', '2026-11-20', '2026-11-27']  # 금요일 = 대표
for d in dates:
    m.executemany('insert into stock_prices values(?,?)', [(n, d) for n in full])
# 잔존 R1: 11-13 뒤 적재가 멈춘 종목의 마지막 행(11-17 화요일 = 비대표·희소 날짜)
m.executemany('insert into stock_prices values(?,?)', [('R1', '2026-11-06'), ('R1', '2026-11-13'), ('R1', '2026-11-17')])
# 대조 C4: 희소 날짜(11-10) 행이지만 그 뒤에도 행이 있는 종목(마지막 행 아님). 최신 대표 날짜엔 없음.
m.executemany('insert into stock_prices values(?,?)', [('C4', '2026-11-06'), ('C4', '2026-11-10'), ('C4', '2026-11-13')])
# 대조 C2: 비대표지만 행 수가 임계 이상인 날짜(11-25, 전 종목 15개가 주중 재적재)의 마지막 행
m.executemany('insert into stock_prices values(?,?)', [(n, '2026-11-25') for n in full[:15]])
m.executemany('insert into stock_prices values(?,?)', [('C2', '2026-11-20'), ('C2', '2026-11-25')])
# 같은 주(11-23~29)의 대표는 11-27이므로 11-25는 비대표. 단 full[:15]는 11-27에도 행이 있어 ④로 빠진다.
base = rows_for(m)
print('all four ->', base)
for k in (1, 2, 3, 4):
    r = rows_for(m, drop=k)
    print(f'drop ({k}) ->', r, '| extra:', sorted(set(r) - set(base)))
