"""t56 읽기 전용 조사: Stage 2 Early 종목의 장기선 기울기 구간별 이후 성과.

운영 DB를 읽기만 한다. 기준일은 1,000종목 이상인 주봉 날짜에서 4주 간격으로 고른다.
"""
import sqlite3
import statistics as st
import sys
import time
from collections import defaultdict

from my_chart.analysis.stage_classifier import classify_all

W = "Output/stock_data_weekly.db"
STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 4
H1, H2 = 8, 13
BUCKETS = [(-9.0, -0.20, "<-20%"), (-0.20, -0.10, "-20~-10%"), (-0.10, -0.05, "-10~-5%"),
           (-0.05, -0.01, "-5~-1%"), (-0.01, 0.005, "-1~+0.5%")]

conn = sqlite3.connect(W)
dates = [r[0] for r in conn.execute(
    "SELECT Date FROM stock_prices GROUP BY Date HAVING COUNT(*)>=1000 ORDER BY Date")]
idx = {d: i for i, d in enumerate(dates)}
close = defaultdict(dict)
for name, d, c in conn.execute("SELECT Name, Date, Close FROM stock_prices"):
    if d in idx and c:
        close[d][name] = c

start = next(i for i, d in enumerate(dates) if d >= "2021-07-01")  # 2020년 기울기 열 전부 NULL
samples = dates[start:len(dates) - H2:STEP]


def fwd(name, d, h):
    j = idx[d] + h
    c0, c1 = close[d].get(name), close[dates[j]].get(name)
    return (c1 / c0 - 1) if c0 and c1 else None


def mkt_median(d, h):
    v = [fwd(n, d, h) for n in close[d]]
    v = [x for x in v if x is not None]
    return st.median(v)


for ma in (30, 40):
    t0 = time.time()
    agg = defaultdict(lambda: {"n": 0, "x8": [], "x13": [], "up13": 0, "s2_13": 0, "dates": 0})
    for d in samples:
        res = classify_all(W, d, ma_weeks=ma)
        later = {r.name: r for r in classify_all(W, dates[idx[d] + H2], ma_weeks=ma)}
        m8, m13 = mkt_median(d, H1), mkt_median(d, H2)
        groups = defaultdict(list)
        for r in res:
            if r.detail == "Stage 2 Early":
                s = r.sma200_slope or 0.0
                if s == 0.0:
                    groups["기울기 0(결측 의심)"].append(r)
                    continue
                for lo, hi, lab in BUCKETS:
                    if lo <= s < hi:
                        groups[lab].append(r)
            elif r.stage == 2:
                groups["(비교) Stage 2 Strong/Weak"].append(r)
        for lab, rs in groups.items():
            a = agg[lab]
            a["dates"] += 1
            for r in rs:
                f8, f13 = fwd(r.name, d, H1), fwd(r.name, d, H2)
                if f8 is None or f13 is None:
                    continue
                a["n"] += 1
                a["x8"].append(f8 - m8)
                a["x13"].append(f13 - m13)
                lr = later.get(r.name)
                if lr is not None:
                    a["up13"] += (lr.sma200_slope or 0) > 0
                    a["s2_13"] += lr.stage == 2 and lr.detail != "Stage 2 Early"
    print(f"\n== {ma}주 기준, 기준일 {len(samples)}개 ({samples[0]}~{samples[-1]}), {time.time()-t0:.0f}s")
    print("구간 | 표본 | 시장 대비 8주 초과(중앙) | 13주 초과(중앙) | 13주 초과>0 비율 | 13주 뒤 선 상승 | 13주 뒤 정식 Stage 2")
    for _, _, lab in BUCKETS + [(0, 0, "기울기 0(결측 의심)"), (0, 0, "(비교) Stage 2 Strong/Weak")]:
        a = agg.get(lab)
        if not a or not a["n"]:
            continue
        n = a["n"]
        print(f"{lab} | {n} | {st.median(a['x8'])*100:+.1f}% | {st.median(a['x13'])*100:+.1f}% | "
              f"{sum(x > 0 for x in a['x13'])/n*100:.0f}% | {a['up13']/n*100:.0f}% | {a['s2_13']/n*100:.0f}%")
    sys.stdout.flush()
