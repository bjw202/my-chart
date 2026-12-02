import sqlite3
c=sqlite3.connect('file:/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db?mode=ro',uri=True)
print('tables:', [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")])
print('stock_meta max(last_updated):', c.execute("select max(last_updated) from stock_meta").fetchone())
print('stock_prices max(Date):', c.execute("select max(Date) from stock_prices").fetchone())
