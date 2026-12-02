import pandas as pd, sqlite3
P='/Users/byunjungwon/Dev/my-project-01/my_chart/'
df = pd.read_excel(P+'Input/sectormap-original.xlsx', header=8, dtype=str)
namecol = [c for c in df.columns if c in ('종목명','Name')]
print('columns', list(df.columns)[:8], 'namecol', namecol, 'rows', len(df))
names = set(df[namecol[0]].astype(str).str.strip())
S=['에코마케팅','일정실업','노블엠앤비','바이온','아이엠','프로브잇','NPX','아크솔루션스','더존비즈온','스타코링크','신세계푸드','시스웍','알에프세미','카프로','수성웹툰','디에이테크놀로지','한창','에코볼트','코람코더원리츠']
print('sparse names present in sectormap:', [s for s in S if s in names])
w=sqlite3.connect(f'file:{P}Output/stock_data_weekly.db?mode=ro',uri=True)
wn={r[0] for r in w.execute("select distinct Name from stock_prices")} - {'KOSPI','KOSDAQ'}
print('weekly distinct names', len(wn), '| not in sectormap', len(wn-names))
lastd=dict(w.execute("select Name, max(Date) from stock_prices group by Name").fetchall())
gone=sorted(wn-names)
print('names absent from sectormap whose last row is < 2026-12-01:', sum(1 for n in gone if lastd[n]<'2026-12-01'))
cnt=dict(w.execute("select Date,count(*) from stock_prices group by Date").fetchall())
print('of those, last row on a sparse (<=5) date:', sum(1 for n in gone if cnt[lastd[n]]<=5), '| last row on a full date:', sum(1 for n in gone if cnt[lastd[n]]>5))
