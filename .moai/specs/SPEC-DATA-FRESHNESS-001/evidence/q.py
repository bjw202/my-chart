import sqlite3, sys
db = {'w':'/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db',
      'd':'/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db'}[sys.argv[1]]
c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
for q in sys.argv[2:]:
    print('SQL>', q)
    cur = c.execute(q)
    if cur.description: print([d[0] for d in cur.description])
    for r in cur.fetchall(): print(r)
