# plan-audit iter-2 N-3: "저장 CHG_1W" 수치가 저장 값 관측인지 일봉 재구성인지 가른다.
# (1) 주봉 DB 최근 날짜와 2026-11-30 행 존재 여부
# (2) 주봉 DB 12-01 저장 CHG_1W >= 10% 종목 수(실제 저장 값)
# (3) 일봉 종가 12-01/11-27 - 1 >= 10% 종목 수(2일 비율 재구성, 이전 문서의 244)
# (4) 일봉 종가 11-30/11-27 - 1 >= 10% 와 일봉 Change(11-30) >= 10 의 집합(이전 문서의 139, 재구성)
# (5) 12-01 저장 CHG_1W 와 일봉 2일 비율의 불일치 종목 수
# 지수 행(KOSPI, KOSDAQ)은 종목 수에서 뺀다. 읽기 전용(mode=ro).
import sqlite3

ROOT = "/Users/byunjungwon/Dev/my-project-01/my_chart/Output"
W = sqlite3.connect(f"file:{ROOT}/stock_data_weekly.db?mode=ro", uri=True)
D = sqlite3.connect(f"file:{ROOT}/stock_data_daily.db?mode=ro", uri=True)
IDX = "Name NOT IN ('KOSPI','KOSDAQ')"

dates = [r[0] for r in W.execute(
    f"SELECT DISTINCT Date FROM stock_prices WHERE {IDX} ORDER BY Date DESC LIMIT 4")]
print("(1) weekly latest dates:", sorted(dates))
print("    weekly rows on 2026-11-30:",
      W.execute(f"SELECT COUNT(*) FROM stock_prices WHERE Date='2026-11-30' AND {IDX}").fetchone()[0])

print("    weekly CHG_1W sample range on 2026-12-01 (min, max):",
      W.execute(f"SELECT MIN(CHG_1W), MAX(CHG_1W) FROM stock_prices WHERE Date='2026-12-01' AND {IDX}").fetchone())
stored = {n: v for n, v in W.execute(
    f"SELECT Name, CHG_1W FROM stock_prices WHERE Date='2026-12-01' AND {IDX}")}
stored_ge = {n for n, v in stored.items() if v is not None and v >= 0.10}
print("(2) stored weekly CHG_1W >= 0.10 on 2026-12-01:", len(stored_ge), "/ rows", len(stored))


def closes(day):
    return {n: c for n, c in D.execute(f"SELECT Name, Close FROM stock_prices WHERE Date=? AND {IDX}", (day,))}


c1127, c1130, c1201 = closes("2026-11-27"), closes("2026-11-30"), closes("2026-12-01")
two_day = {n: c1201[n] / c1127[n] - 1 for n in c1201 if n in c1127 and c1127[n]}
two_ge = {n for n, v in two_day.items() if v >= 0.10}
print("(3) daily Close 12-01/11-27 - 1 >= 10% (reconstruction):", len(two_ge))

mon = {n: c1130[n] / c1127[n] - 1 for n in c1130 if n in c1127 and c1127[n]}
mon_ge = {n for n, v in mon.items() if v >= 0.10}
chg_ge = {n for n, v in D.execute(
    f"SELECT Name, Change FROM stock_prices WHERE Date='2026-11-30' AND {IDX}") if v is not None and v >= 10}
print("(4) daily Close 11-30/11-27 - 1 >= 10% (reconstruction):", len(mon_ge),
      "| daily Change(11-30) >= 10:", len(chg_ge), "| identical sets:", mon_ge == chg_ge)

common = [n for n in stored if n in two_day and stored[n] is not None]
diff = [n for n in common if abs(stored[n] - two_day[n]) > 1e-6]
print("(5) 12-01 stored CHG_1W vs daily 2-day ratio: compared", len(common), "| differ (>1e-6)", len(diff),
      "| stored>=10% only", len(stored_ge - two_ge), "| reconstruction>=10% only", len(two_ge - stored_ge))
