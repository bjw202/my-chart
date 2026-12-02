# SPEC-NEW-LISTING-GAP-001 — 사전 확인 (research.md)

> 카드 t41(웨이브 5, 묶음 S7). plan 단계의 읽기 전용 조사다. 운영 DB는 `mode=ro` URI로만 열었고 서버·수집·쓰기는 하지 않았다. 측정일은 2026-12-03, 두 DB의 최신 거래일은 둘 다 2026-12-01이다. 코드 줄 번호는 HEAD `eb55199` 기준이다.
> 명령은 모두 `python3 -I`로 `sqlite3.connect("file:<DB>?mode=ro", uri=True)`를 열어 실행했다. DB 경로: `/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_{daily,weekly}.db`.

---

## R1. 카드 수치를 다시 센 결과

카드의 41·154는 11-30 관찰값이다. 지금(12-01 기준) 값은 아래와 같다.

| 항목 | 카드(11-30) | 지금(12-01) | 측정 명령(요지) |
|---|---|---|---|
| 일봉 최신일 행 수 / `High52W IS NULL` | 41 | 2,537 / **39** | `select count(*),sum(High52W is null) from stock_prices where Date='2026-12-01'` → `(2537, 39, 39)` (`LOW_52W`도 같은 39) |
| 주봉 최신일 가격 행 | 2,539 | 2,539 | `select count(*) … where Date='2026-12-01'` → `2539` |
| 주봉 최신일에 `relative_strength` 행 없는 종목 | 154 | **153** (지수 `KOSPI`·`KOSDAQ` 2개 포함, 종목은 151) | `… Name not in (select Name from relative_strength where Date='2026-12-01')` → `153` |
| 주봉 전 기간 RS 행이 하나도 없는 종목 | — | 52 | `select count(distinct Name) … not in (select Name from relative_strength)` → `52` |
| `stock_meta` 행 / `high52w` NULL / `rs_12m` NULL | — | 2,537 / 39 / 151 | `select count(*),sum(high52w is null),sum(rs_12m is null) from stock_meta` → `(2537, 39, 151)` |

두 수치는 카드가 묶어서 부른 "상장 1년 미만"이 아니다. 아래 R2·R3처럼 원인이 갈린다.

## R2. 일봉 `High52W` 결측 39종목 — 데이터가 원래 없다

- 적재 코드: `my_chart/db/daily.py:173` `df["HIGH_52W"] = df["High"].rolling(window=250, min_periods=250).max()`, `:227` `price["High_52w"] = price["HIGH_52W"]`(→ `stock_prices.High52W`, `:273`). **250거래일 미만이면 NaN이 되는 것이 코드의 설계다.**
- 결측 39종목의 일봉 행 수: 최소 10, 최대 247, 평균 160.5 (`select min(c),max(c),avg(c) from (select Name,count(*) c … group by Name)` → `(10, 247, 160.46…)`).
- 값이 있는 종목의 행 수 최소는 250(삼성에피스홀딩스·삼양바이오팜), 최대 669 → 경계가 정확히 250이다.
- 결론: **결측 39건은 전부 적재 코드의 결함이 아니라 데이터가 아직 250봉이 안 쌓인 신규 상장 등으로 일봉이 250봉 미만인 종목이다.** 코드를 고쳐서 없앨 결측이 아니고, "가용 기간으로 계산할지"는 정책 결정이었고 사유만 표시하는 쪽으로 확정되었다(plan.md 결정 기록 Q1).
- 소비처: `High52W`는 일봉 필터(`my_chart/screening/daily_filters.py`)와 `stock_meta.high52w`(`backend/services/meta_service.py:197·207`)로 흘러간다. 가용 기간으로 바꾸면 "52주 고점" 의미가 종목마다 달라져 이 필터들의 결과가 바뀐다(가용 기간 계산을 택하지 않은 이유 — plan.md 결정 기록 Q1).

## R3. 주봉 RS 등급 결측 — 원인이 네 가지로 갈린다

최신 주차(2026-12-01) 결측 153행을 한 번씩만 세는 순서(지수 → 우선주 → 거래량 0 → RS 원시값 NULL → 기타)로 분류한 결과다.

| 분류 | 개수 | 근거 |
|---|---|---|
| (a) 지수 행 `KOSPI`·`KOSDAQ` | 2 | `my_chart/db/weekly.py` `_RS_INDEX_NAMES` 제외(REQ-RSR-002). 설계. |
| (b) 거래량 0(거래정지) | **105** | 가격 행 `Volume = 0` — `_filter_rs_universe`의 `(df["Volume"] != 0)`(`weekly.py:420`)가 순위 분모에서 뺀다. 105건 모두 주봉 이력이 362봉(만 년치 전체)이다 → 신규 상장이 아니다. |
| (c) 이력 부족(`RS_12M` 원시값 NULL) | **37** | `select count(*) from stock_prices where Date='2026-12-01' and RS_12M is null and Name in (<결측>)` → 37, 이 37종목의 주봉 행 수는 3~52. `RS_12M` 값이 있는 종목의 최소 행 수는 53(`select min(c) … Name in (select … RS_12M is not null)` → `53`) → **경계는 53봉**. 거래정지와 겹치는 종목은 0(`Volume=0 and RS_12M is null` → 0). |
| (d) 적재 코드의 `dropna` | **9** | 이 9종목은 `RS_1M~RS_12M` 다섯 값이 모두 있는데도 RS 행이 없다. 비어 있는 열은 `SMA40_Trend_4M` 하나뿐이다(그린광학·삼성에피스홀딩스·더핑크퐁컴퍼니 3개를 직접 확인: `[c for c,v in zip(cols,row) if v is None]` → `['SMA40_Trend_4M']`; 나머지 6개는 이름 목록으로 확인). 이 9종목의 주봉 행 수는 53~55(에임드바이오 53)로, `SMA40_Trend_4M`이 모이는 봉 수(≥56)에 아직 못 미친 종목이다. |

합계 2 + 105 + 37 + 9 = 153. 종목만 보면 151(= 105 + 37 + 9).

- **(d)는 적재 코드의 동작이 원인이다.** `weekly.py:416` `_filter_rs_universe`의 `df = df.dropna()`가 `SELECT *`로 읽은 **모든 열** 중 하나라도 NULL이면 순위에서 뺀다. RS 계산에 쓰지 않는 `SMA40_Trend_4M` 때문에 RS를 못 받는 것이다. 다만 이 거동은 SPEC-RS-REBALANCE-001 REQ-RSR-023("결측 행, 현행 유지", `.moai/specs/SPEC-RS-REBALANCE-001/spec.md:145`)이 **일부러 유지**한 것이고, `tests/test_rsr_m1_denominator.py:262-276`(AC-RSR-018)이 "`SMA40_Trend_4M=None`인 종목 W는 등급이 없다"를 단언한다(`# 명인제약 형태`). 그 SPEC은 "범위를 다섯 열로 좁히지도 넓히지도 않는다"고 적었다. → 바꾸려면 REQ-RSR-023을 되돌리는 사용자 결정이 필요하다(Q2).
- (b)는 REQ-RSR-002가 정한 설계다(거래정지 종목은 순위 분모가 아니다). 신규 상장이 아니라 거래정지가 맞는 사유다.
- (c)만이 카드가 말한 "상장 1년 미만"에 해당하고(53주 ≈ 1년), 데이터가 원래 없다.

→ **결론: 카드의 "154종목"은 거의 전부 신규 상장이 아니다. 신규 상장은 37종목(24%), 거래정지가 105종목(69%)이며, 적재 코드 부수효과가 9종목(6%)이다.** 화면에 "상장 1년 미만"이라는 하나의 사유를 붙이면 105종목이 틀린 설명을 받는다. 사유는 둘로 나눠야 한다(spec.md REQ-NLG-003).

## R4. 상장일을 직접 알 수 있는가

`stock_meta` 스키마(`select sql from sqlite_master where name='stock_meta'`)는 `code,name,market,market_cap,sector_*,product,close,change_1d,ema*,sma*,high52w,chg_*,rs_12m,…,last_updated`이고 **상장일 열이 없다.** 일봉·주봉 `stock_prices`에도 없다. 따라서 "상장 1년 미만"은 상장일이 아니라 **적재된 봉 수**(일봉 250 미만 / 주봉 53 미만)로만 판별된다. 이는 정확한 상장일이 아니라 "이 DB에 쌓인 이력이 모자람"이다 — 이력이 DB 시작 시점에 잘렸을 수도 있는 종목도 이 정의로는 같은 사유가 된다(최신 주봉 이력은 362봉이라 이 DB의 전체 길이가 약 7년이므로 실제로는 신규 상장과 일치한다). 사유 문구는 "상장 1년 미만"이 아니라 **"이력 부족"** 으로 쓰는 것을 권장한다(Q3).

## R5. 결측 값이 화면에 보이는 방식 (코드 줄)

| 위치 | 코드 | 결측 때 보이는 것 |
|---|---|---|
| Stage 판정 | `my_chart/analysis/stage_classifier.py:79` `rs_12m = float(stock_row.get("RS_12M_Rating", 0.0) or 0.0)` | RS 없음을 **0.0으로 바꿔** 판정에 넣는다. 다만 `:172-173` `SMA10`/`SMA40`이 NULL이면 `(None, None)`으로 분류에서 제외(주봉 `SMA40` NULL 22종목). |
| 종목 표 응답 | `backend/services/stage_service.py:397` `rs = float(stock.get("RS_12M_Rating", 0.0) or 0.0)` → `:412` `rs_12m=round(rs, 2)` | 결측이 **0.0으로 응답에 나간다**. 스키마 `backend/schemas/stage.py:101` `rs_12m: float`(비선택). 같은 응답의 `rs_1m`은 `_round_or_none`(`stage_service.py:59-61`)으로 결측을 `None` 그대로 보존한다(REQ-RSR-012). |
| 종목 표 RS 칸 | `frontend/src/components/StockExplorer/StockTable.tsx:347-348` `<MetricCell value={c.rs_12m} format={rating0} />` | 0.0이 그대로 "0"으로 보인다(결측 `–`가 아님). 결측 종목 중 Stage 분류가 되는 129종목(= 151 − 22, 직접 측정: `SMA10 and SMA40 not null` → 129)이 이 표에 RS 0으로 들어온다. |
| 종목 표 52W고 칸 | `stage_service.py:187-190` `near_52w_high = float(close) >= float(max52) * (1 - _NEAR_52W_THRESHOLD)` (`max52`가 NULL이면 `None`), `StockTable.tsx:377-378` `{c.near_52w_high ? '●' : '–'}` | `None`과 "근접 아님(False)"이 둘 다 `–`로 보인다. 주봉 `MAX52` NULL은 34종목(`sum(MAX52 is null) … where Date='2026-12-01'` → 34). |
| 공용 칸 컴포넌트 | `frontend/src/components/common/MetricCell.tsx` 헤더 주석(ER-1/ER-2) | 이미 5상태를 처리한다: 결측 `–`, `reason: 'insufficient'` → "계산 불가"(툴팁 `표본이 부족해 계산할 수 없습니다`). 결측을 0·50으로 채우지 말라는 규칙이 코드에 적혀 있다. |
| 차트 셀 | `frontend/src/components/ChartGrid/ChartGrid.tsx:59` `rs_12m: null` | 차트 셀에는 RS를 `null`로 시작해 `MetricCell`이 그린다(차트 셀은 t39 RS 가독성 카드의 영역). |

핵심 불일치: **같은 응답 안에서 `rs_1m`은 결측을 `null`로 보존하는데 `rs_12m`만 0.0으로 바꾼다.** 화면의 RS 칸이 `rs_12m`이라 신규 상장·거래정지 종목이 "RS 0"으로 보인다.

## R6. 같은 파일을 고치는 다른 카드와의 겹침 가능성

| 파일 | t41 | 겹칠 수 있는 카드 |
|---|---|---|
| `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts` | 사유 필드 추가 | t40(`dd_52w_pct` 필드 추가, 같은 블록 끝 추가) |
| `frontend/src/components/StockExplorer/StockTable.tsx` | RS·52W고 칸 표시 | 웨이브 A의 t39는 이 칸을 고치지 않음 |
| `my_chart/db/weekly.py` | (수정하지 않음 — Q2 확정) `_filter_rs_universe` | meta·weekly를 고치는 다른 카드 |
| `my_chart/db/daily.py` | (수정하지 않음 — Q1 확정) `HIGH_52W` window | 같음 |
| `backend/services/meta_service.py` | (수정하지 않음) | 같음 |

권장안(사유만 표시, 적재 코드 불변)이면 `weekly.py`·`daily.py`·`meta_service.py`는 건드리지 않는다.

## R7. 확인하지 못한 것

- 운영 화면에서 실제로 RS 0이 어떻게 보이는지 라이브로 보지 않았다(서버 기동 금지). 코드 줄로만 확인했다.
- 9종목(d)의 이름 전체를 이 문서에 옮기지 않았다(3종목만 직접 확인, 나머지는 같은 쿼리의 집계). run 단계 M0에서 목록을 `.moai/state/verify/`에 저장한다.
- `stock_meta.rs_12m` NULL 151은 주봉 결측 151(종목)과 개수가 같지만 종목 집합이 같은지는 대조하지 않았다.
