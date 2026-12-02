# plan-audit D-2: A안 창을 하나로 고정해 월요일·화요일을 같은 정의로 다시 잰다.
# 정의: 기준값 = 시장 거래일 달력에서 t 보다 5 세션 앞선 날(t-5 세션)의 일봉 종가. 수익 구간 5개.
# 시장 거래일 달력 = 일봉 DB 날짜 중 행 수가 최근 120 세션 행 수 중앙값의 50% 이상인 날(격자 CG-3 와 같은 문턱).
# 기준일에 행이 없는 종목은 결측(종목 자신의 이전 행으로 대체하지 않음). 읽기 전용(mode=ro).
import sqlite3, statistics
B='/Users/byunjungwon/Dev/my-project-01/my_chart/Output/'
d=sqlite3.connect(f'file:{B}stock_data_daily.db?mode=ro',uri=True)
cnt=d.execute("select Date, count(*) from stock_prices group by Date order by Date").fetchall()
recent=cnt[-120:]
med=statistics.median(n for _,n in recent)
cal=[dt for dt,n in cnt if n>=med*0.5]
sparse=[(dt,n) for dt,n in recent if n<med*0.5]
print('daily median rows (last 120 dates)', med, '| sparse daily dates in last 120:', sparse)
print('calendar tail', cal[-8:])
def close(dt): return dict(d.execute("select Name, Close from stock_prices where Date=? and Close>0",(dt,)).fetchall())
for t in ['2026-11-30','2026-12-01']:
    i=cal.index(t); base=cal[i-5]
    ct, cb = close(t), close(base)
    rets={n: ct[n]/cb[n]-1 for n in ct if n in cb}
    missing=[n for n in ct if n not in cb]
    print(f't={t} base(t-5 sessions)={base} window sessions={cal[i-5:i+1]} n={len(rets)} missing_base={len(missing)} >=10%: {sum(v>=0.10 for v in rets.values())}')
    if t=='2026-11-30':
        prev=cal[i-1]; cp=close(prev)
        one_d={n for n in ct if n in cp and ct[n]/cp[n]-1>=0.10}
        five={n for n,v in rets.items() if v>=0.10}
        old_w={n for n in ct if n in cp and ct[n]/cp[n]-1>=0.10}  # 부분 주 월요일 저장 1W 재구성 = 금요일 대비
        print(f'  Monday: 1D>=10% {len(one_d)} | t-5 >=10% {len(five)} | identical: {one_d==five} | t-5 set minus 1D set: {len(five-one_d)}')
    # 비교용: 옛 측정의 t-4 (11-24 기준) 월요일 값
    if t=='2026-11-30':
        b4=cal[i-4]; c4=close(b4)
        print(f'  (old evidence, t-4 base={b4}) >=10%: {sum(1 for n in ct if n in c4 and ct[n]/c4[n]-1>=0.10)}')
