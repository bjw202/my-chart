# SPEC-DAILY-INDEX-001 — 설계

작성: 2026-12-02. 근거 줄 번호는 이 트리(HEAD 3a14f75)에서 직접 읽은 값이다. "추정"은 읽은 코드에서 따라 나오지만 측정하지 않은 것이다. 구현 세부(함수 이름·시그니처)는 run 단계의 몫이고, 여기서는 경계와 계약만 정한다.

## 1. 데이터 모델 — 저장 위치 결정

### 1.1 후보

| 안 | 내용 | 기각·채택 근거 |
| --- | --- | --- |
| (a) `stock_prices`에 지수 행 추가 | 주봉이 쓰는 방식(`my_chart/db/weekly.py:342-346`) | 기각. 일봉 `stock_prices`를 Name 필터 없이 읽는 경로가 있다: `my_chart/screening/daily_filters.py:30-52, 82-128`(날짜별 전체 행), `my_chart/analysis/universe.py:105-107`(`GROUP BY Name`). 주봉에서는 소비 모듈마다 제외 필터가 따로 필요했다(`backend/services/market_service.py:30` `_INDEX_NAMES`, `my_chart/analysis/sector_advanced.py:447` `NOT IN ('KOSPI','KOSDAQ')`). `VolumeWon`(`daily.py:152`, `HLC × Volume ÷ 1억`)은 종목 주식 수 기준이라 지수 거래량에 맞지 않는다 |
| **(b) 같은 DB 파일의 별도 `index_prices` 테이블** | 지수 전용 테이블 | **채택.** 기존 읽기 경로가 바뀌지 않고, `_DAILY_COLS`(`daily.py:37-47`, 32열)와 열 순서 정합 위험(`daily.py:32-36` @MX:WARN)을 건드리지 않는다. 같은 파일이라 일봉 DB 경로 설정(`my_chart/config.py:44`, `backend/deps.py:10`)과 적재 트랜잭션을 그대로 쓴다 |
| (c) 지수 전용 DB 파일 | 새 SQLite 파일 | 기각. 경로 설정·백업·정리 대상이 하나 더 생기고, 시장 개요가 이미 일봉 DB 경로를 인자로 받는다(`market_service.py:99-101`)는 이점을 버린다 |

(a)는 실제로 구현해 오염을 재현한 것이 아니다. 위 근거는 읽기 경로 조사이며 위험 근거로만 쓴다.

### 1.2 `index_prices` 스키마

| 열 | 형식 | 비고 |
| --- | --- | --- |
| `Name` | TEXT | `KOSPI` 또는 `KOSDAQ` |
| `Date` | TEXT | `YYYY-MM-DD`. `stock_prices.Date`와 같은 형식(`daily.py:196` `strftime("%Y-%m-%d")`) |
| `Open`, `High`, `Low`, `Close` | REAL | 지수 포인트 |
| `Volume` | REAL | 원본 값 그대로. 단위는 미확인(`research.md` §4), 거래대금 열은 두지 않는다(REQ-DIX-007) |

기본키 `(Name, Date)`. 읽기는 `Name`별 날짜 범위 조회뿐이라 기본키 인덱스로 충분하다(별도 인덱스 없음). 새 테이블이라 열 추가 마이그레이션이 필요 없고 `CREATE TABLE IF NOT EXISTS`로 멱등 처리한다(REQ-DIX-004). 쓰기는 `INSERT OR REPLACE`로 같은 (Name, Date)를 갱신한다(REQ-DIX-002, 현행 `stock_prices` 적재와 같은 방식 `daily.py:273-277`).

### 1.3 `stock_prices`는 바꾸지 않는다 (Q1=A)

사용자가 일봉 RS_Line 기준을 바꾸지 않기로 결정했다(2026-12-02). 따라서 `stock_prices`에 `RS_Line_KOSDAQ` 같은 새 열을 만들지 않고, `_DAILY_COLS`(32열)·CREATE 문·값 튜플의 열 순서 정합 주석 3곳(`daily.py:32-36`)·`_fetch_daily_stock(company, start, kospi_close)` 시그니처(`daily.py:122-125`)도 그대로 둔다. 코스닥 종목의 RS_Line은 계속 종목 종가 ÷ KOSPI 종가다(`daily.py:169-173`). 주봉도 모든 종목에 KOSPI를 넘기므로(`weekly.py:355`) 일봉과 주봉의 RS 기준이 어긋나는 일이 생기지 않는다. 적재가 `daily.py`에서 하는 일은 지수 2개를 한 번씩 받아 `index_prices`에 저장하고, 그중 KOSPI 종가를 같은 응답에서 RS_Line 분모로 쓰는 것뿐이다.

## 2. 모듈 경계

| 계층 | 파일 | 책임 | 하지 않는 것 |
| --- | --- | --- | --- |
| 수집·저장(쓰기) | `my_chart/db/daily.py` | 지수 2개를 실행당 1회씩 받아 `index_prices`에 저장, KOSPI 종가를 RS_Line 분모로 전달 | 판단 계산, RS 기준 변경 |
| 계산(순수) | `my_chart/analysis/market_regime.py` (신규) | 분산일·팔로스루·조정 구간(지수 시계열 입력), 종목 RS 변화·도달 순서(종목 가격 시계열 입력), **기준값 단일 정의 지점(§2.1)**. DB 접근 없는 순수 함수 | DB 연결, HTTP, 응답 스키마 |
| 읽기 | `market_regime.py`의 지수 시계열 읽기 함수 1개 | `index_prices`에서 한 지수의 종가·거래량 시계열을 읽는다. 판단·조정 구간이 모두 이 함수를 쓴다(@MX:ANCHOR 후보) | 종목 일봉 읽기 |
| 조립 | `backend/services/market_service.py` | `get_market_overview`가 `regime`을 만들어 응답에 얹고, 실패를 격리한다 | 기존 필드 변경 |
| 계약 | `backend/schemas/market.py`, `frontend/src/types/market.ts` | `regime`과 하위 필드 타입 | |
| 표시 | `MarketPhaseCard.tsx`(+`MarketOverview.tsx`가 속성 전달) | 분산일 개수·팔로스루 날짜 표시 | 계산 |

의존 방향은 한쪽이다: 표시 ← 조립 ← 계산·읽기 ← DB. 쓰기 계층(`daily.py`)은 계산 계층을 모른다. 종목 단위 계산(REQ-DIX-017·018)은 조립 계층이 부르지 않는다(spec.md §2.4).

### 2.1 기준값 단일 정의 계약 (REQ-DIX-019, Q2 결정)

사용자가 확정한 기준값 7개(분산일 하락률 0.2%, 집계 창 25거래일, 압박 기준 5개, 팔로스루 상승률 1.25%, 상승일 범위 4~7일째, 고점 탐색 252거래일, 조정 판정 최소 낙폭 5%)는 `market_regime.py` 안의 한 곳(상수 블록 또는 불변 데이터클래스 하나)에서만 정의한다. 지켜야 할 경계만 정한다(이름과 형태는 run 단계의 몫).

- 계산 함수(분산일 판정, 팔로스루 판정, 조정 구간)는 기준값을 매개변수로 받고, 생략하면 정의 지점의 값을 쓴다. 시험은 매개변수로 값 하나씩 덮어써 결과가 바뀌는 것을 확인한다(AC-DIX-018).
- 조립 계층(`market_service.py`)·스키마·프론트는 기준값 숫자를 다시 쓰지 않는다. 화면에 기준값을 보여야 하면 응답에 값을 실어 보내는 것은 이 SPEC의 범위 밖이다.
- 비율 비교의 허용 오차 1e-9는 기준값 7개에 속하지 않는다(고정 구현 상수, 사용자 조정 대상 아님).
- 정의 지점에는 "기준값은 여기서만 정의하고 시험은 매개변수로 덮어쓴다"는 @MX:NOTE를 둔다(`plan.md` §I).

## 3. 흐름

### 3.1 적재 (쓰기)

```
price_daily_db
  ├─ KOSPI·KOSDAQ 각 1회 수집 (스레드 풀 시작 전, 메인 스레드)   ← 현행 KOSPI 수집 자리 daily.py:256-263
  │    ├─ 성공: 종가 시리즈를 보관 (KOSPI만 RS_Line 분모로 쓰인다. KOSDAQ 종가는 저장만 한다 — Q1=A)
  │    │         그 지수의 행 전부를 한 번의 쓰기+커밋으로 index_prices에 저장
  │    └─ 실패: 경고 로그, 그 지수의 행은 쓰지 않음, 분모는 없음(RS는 NULL)
  └─ 종목 적재 (현행 그대로, 스레드 풀 → 배치 INSERT)
```

지수 쓰기는 스레드 풀 시작 전에 메인 스레드에서 끝나므로 종목 적재의 DB 접근 방식(워커는 수집만, 쓰기는 메인 스레드의 배치 — `daily.py:279-303`)을 바꾸지 않는다. 행을 한 번에 쓰고 커밋하므로 실패한 지수가 일부 행만 남기지 않는다(REQ-DIX-003). 빈 응답이면 행을 쓰지 않는다.

### 3.2 시장 개요 요청 (읽기)

```
GET /api/market/overview → get_market_overview(weekly, daily_db_path)
  ├─ 기존 계산 (breadth, cycle, history, sector_alerts)            ← 변경 없음
  └─ regime 조립 (신규, try/except로 격리)
       ├─ daily_db_path가 None → regime = null (읽지 않음)
       ├─ index_prices 읽기 → 지수별 시계열 (KOSPI, KOSDAQ)
       ├─ 시장 판단(009~013) + 조정 구간(016) 계산
       ├─ 테이블 없음/빈 테이블 → regime = null
       └─ 예외 → 경고 로그, regime = null (응답은 정상)
```

## 4. 오류 처리

| 상황 | 동작 | 근거 |
| --- | --- | --- |
| 지수 수집 예외 | 경고 로그, 그 지수 행 미작성, 종목 적재 계속 | REQ-DIX-003, 현행 `daily.py:256-263`의 성질 보존 |
| 지수 응답이 빈 DataFrame | 행 미작성, 경고 | 엣지 케이스 |
| `index_prices` 테이블 없음(옛 DB) | 읽기 쪽: `regime` null. 쓰기 쪽: 적재가 생성 | REQ-DIX-004, 014 |
| 한 지수 행만 없음 | 그 지수 항목만 null | REQ-DIX-014 |
| `regime` 조립 중 예외 | 경고 로그 후 `regime` null, 응답 전체는 정상(503 아님) | REQ-DIX-014. `sector_alerts`의 격리 방식과 같음(`market_service.py:160-178`, 실패 시 None) |
| `daily_db_path`가 None(`get_market_overview`의 기본값, `market_service.py:99-101`) | `regime` null. 예외도 로그도 아님. 기존 6개 필드는 현행과 같음 | REQ-DIX-014 |
| 지수 이력 26거래일 미만 | 개수·압박·팔로스루·건너뛴 거래일 수 값 없음 + `insufficient_history` | REQ-DIX-011 |
| 거래량 0·결측 | 창 안에서 자기 거래량 또는 직전 거래일 거래량이 무효인 거래일을 한 번씩 센다. 그 거래일은 분산일·팔로스루 후보에서 빠진다 | REQ-DIX-012 |

`regime` 조립의 실패 격리는 시장 개요 전체가 503으로 떨어지는 것을 막기 위한 것이다(라우터는 예외를 503으로 바꾼다 `backend/routers/market.py:24-30`).

## 5. 요청 지연 (추정, 미측정)

`regime`은 `index_prices`의 두 지수 × 최대 약 490거래일(730일 창에서 추정, 사전 검증이 13개월 266행이었음)만 읽고 순수 계산하므로 추가 지연은 작을 것으로 추정한다. 종목 일봉은 읽지 않는다. 종목 단위 계산을 요청 경로에 넣으면 등록부 2,538종목 × 최대 252행(약 64만 행, 추정)을 요청마다 읽게 되어 이 SPEC은 그것을 하지 않는다(spec.md §2.4). 실제 지연은 측정하지 않았으며, run 단계에서 기존 응답 시간 단언(`tests/test_market_api.py`의 500ms 시험)이 계속 통과하는지로 회귀만 본다.

## 6. 계약 고정 사항

- 분산일·팔로스루·조정 구간은 지수 행 수 기준 "거래일"로 센다(달력일 아님).
- 거래량은 인접 거래일 값끼리만 비교한다. 단위가 일정하다는 가정이 미확인이므로(`research.md` §4) 이 가정은 @MX:NOTE로 남긴다.
- 기준값 7개는 `market_regime.py`의 한 곳에서만 정의한다(§2.1, REQ-DIX-019).
- 비율 비교(분산일 0.2%, 팔로스루 1.25%, 조정 중 5%)는 경계를 포함하고 절대 허용 오차 1e-9를 둔다(spec.md §3.0). 예: 810 ÷ 800 − 1은 부동소수점으로 0.012499999999999956이라 허용 오차 없이는 정확히 +1.25%인 날을 놓친다. 거래량 비교는 허용 오차 없는 엄격 비교다.
- 건너뛴 거래일은 창 안에서 자기 또는 직전 거래일의 거래량이 무효(결측·0)인 거래일을 가격과 무관하게 한 번씩 센 값이다(REQ-DIX-012). 창 직전 거래일과 시계열 첫 거래일은 센 대상이 아니다.
- 종목 신고가 도달 순서의 252거래일은 소속 시장 지수의 거래일로 세어 지수 고점일에서 거슬러 센다. 소속 시장 지수에 조정 구간이 없으면 그 시장의 종목은 모두 값 없음이다(REQ-DIX-018).
- 지수는 도달 순서 개체가 아니다(spec.md §2.4): 지수 고점은 252거래일 종가 최고라 저점 이후 그 값을 넘는 날이 정의상 없다.
