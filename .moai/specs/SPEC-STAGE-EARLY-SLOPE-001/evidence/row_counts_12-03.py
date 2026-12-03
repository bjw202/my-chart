"""읽기 전용: 12-03 분류 입력 행 수 분해 (AC-ESL-013 합계 근거). 운영 DB는 mode=ro."""
import sqlite3, sys
sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t56")
from my_chart.analysis import stage_classifier as sc
from my_chart.analysis.weekly_grid import compute_weekly_grid
DB = "/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db"
g = compute_weekly_grid(DB); date = g.latest.date; grid = list(g.dates)
conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
print("date", date)
for ma in (30, 40):
    stocks = (sc._load_stocks_for_classification(conn, date, ma_weeks=30, grid_dates=grid)
              if ma == 30 else sc._load_stocks_for_classification(conn, date))
    sma_none = sum(1 for s in stocks if s["SMA10"] is None or s["SMA40"] is None)
    slope_none = sum(1 for s in stocks if s["SMA10"] is not None and s["SMA40"] is not None and s["SMA40_slope"] is None)
    ok = sum(1 for s in stocks if s["SMA10"] is not None and s["SMA40"] is not None and s["SMA40_slope"] is not None)
    print(f"{ma}주 loaded={len(stocks)} SMA10/SMA40 None={sma_none} slope None(SMA 있음)={slope_none} 분류대상={ok}")
