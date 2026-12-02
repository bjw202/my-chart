import sqlite3
B='/Users/byunjungwon/Dev/my-project-01/my_chart/Output/'
d=sqlite3.connect(f'file:{B}stock_data_daily.db?mode=ro',uri=True)
w=sqlite3.connect(f'file:{B}stock_data_weekly.db?mode=ro',uri=True)
def dclose(dt): return dict(d.execute("select Name, Close from stock_prices where Date=?",(dt,)).fetchall())
print('daily dates', [r[0] for r in d.execute("select distinct Date from stock_prices where Date>='2026-11-18' order by Date")])
print('daily Change sample', d.execute("select Name, Change, Close from stock_prices where Date='2026-11-30' and Name='삼성전자'").fetchall(), d.execute("select Close from stock_prices where Date='2026-11-27' and Name='삼성전자'").fetchall())
c1130, c1127, c1124, c1120, c1201 = dclose('2026-11-30'), dclose('2026-11-27'), dclose('2026-11-24'), dclose('2026-11-20'), dclose('2026-12-01')
chg = dict(d.execute("select Name, Change from stock_prices where Date='2026-11-30'").fetchall())
# Monday (11-30) weekly bar = Close(11-30)/Close(Fri 11-27)-1 by construction of pct_change(1) on weekly bars
mon_1w = {n: c1130[n]/c1127[n]-1 for n in c1130 if c1127.get(n)}
a = {n for n,v in mon_1w.items() if v>=0.10}
ch_unit = 'ratio' if max(abs(v or 0) for v in chg.values())<5 else 'pct'
b = {n for n,v in chg.items() if v is not None and (v if ch_unit=='ratio' else v/100)>=0.10}
print('Change unit', ch_unit, '| Mon 1W>=10%:', len(a), '| 1D>=10% on 11-30:', len(b), '| identical sets:', a==b, '| intersection', len(a&b))
five = {n: c1130[n]/c1124[n]-1 for n in c1130 if c1124.get(n)}
print('Mon 5-trading-day>=10%:', sum(1 for v in five.values() if v>=0.10))
# Tuesday 12-01 (current DB): stored weekly CHG_1W vs alternatives
st = dict(w.execute("select Name, CHG_1W from stock_prices where Date='2026-12-01' and CHG_1W is not null").fetchall())
names=[n for n in st if c1201.get(n) and c1127.get(n) and c1124.get(n) and c1120.get(n)]
diff_store_vs_2d = max(abs(st[n]-(c1201[n]/c1127[n]-1)) for n in names)
print('n', len(names), 'max|stored CHG_1W - (C1201/C1127-1)|=', round(diff_store_vs_2d,6))
for lab, base in [('stored(vs 11-27, 2d)', c1127), ('5 trading days(vs 11-24)', c1124), ('anchor(t,7)=11-20 (sector rank)', c1120)]:
    vals=[c1201[n]/base[n]-1 for n in names]
    print(lab, '>=10%:', sum(v>=0.10 for v in vals))
bad=[(n, round(st[n],4), round(c1201[n]/c1127[n]-1,4)) for n in names if abs(st[n]-(c1201[n]/c1127[n]-1))>1e-4]
print('stored vs 2d mismatches (>1e-4):', len(bad), bad[:8])
wc = dict(w.execute("select Name, Close from stock_prices where Date='2026-11-27'").fetchall())
print('weekly 11-27 close vs daily 11-27 close mismatch:', sum(1 for n in names if wc.get(n) and abs(wc[n]-c1127[n])>1e-6))
w1201 = dict(w.execute("select Name, Close from stock_prices where Date='2026-12-01'").fetchall())
mm=[n for n in names if w1201.get(n) and abs(w1201[n]-c1201[n])>1e-6]
print('weekly 12-01 close vs daily 12-01 close mismatch:', len(mm), [(n,w1201[n],c1201[n]) for n in mm[:4]])
ok=[n for n in names if n not in mm and abs(wc.get(n,0)-c1127[n])<1e-6]
print('among close-consistent names, stored vs 2d mismatches:', sum(1 for n in ok if abs(st[n]-(c1201[n]/c1127[n]-1))>1e-4), 'of', len(ok))
