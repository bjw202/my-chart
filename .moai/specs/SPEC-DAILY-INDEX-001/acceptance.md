# SPEC-DAILY-INDEX-001 — 인수 기준

공통 규칙:
- 모든 테스트는 임시 DB(`tmp_path`)와 가짜 HTTP로 돈다. 실제 네트워크와 운영 DB는 쓰지 않는다.
- **밀폐(hermetic) 보장 범위**: `tests/conftest.py`의 autouse 픽스처 `hermetic_db_paths`(L71-L72)는 `tests/` 아래 파일에만 적용된다(`pyproject.toml`의 `testpaths = ["tests"]`, 이 픽스처의 정의 위치). `backend/tests/conftest.py`에는 그 픽스처가 없고 goose 네트워크 가드만 있다. 그래서 이 SPEC의 새 Python 테스트 3개(`test_index_prices`, `test_market_regime`, `test_market_regime_api`)는 모두 `tests/` 아래에 둔다. 그래도 `hermetic_db_paths`는 경로에 "Output"이 들어 있을 때만 바꾸므로(같은 파일의 조건부 대체 설명), 각 시험은 스스로 쓰는 DB 경로를 명시적으로 `tmp_path`로 만들고, 시장 개요 API 시험은 `backend.routers.market.WEEKLY_DB_PATH`·`DAILY_DB_PATH`를 직접 패치한다(`tests/test_market_api.py:136-137`와 같은 방식). 시험 안에서 이 경로가 `tmp_path`로 시작하는지도 단언한다(가드 단언).
- **지수 응답 가짜는 심볼을 구분해야 한다.** 새 적재 시험은 `my_chart.db.daily.price_naver`를 `lambda name, *a, **kw: frames.get(name, stock_df)` 형태(KOSPI·KOSDAQ·종목 이름별 DataFrame)로 패치한다. 기존 `tests/test_rs_line.py`의 가짜(L169, L189, L209, L244)는 심볼과 무관하게 종목 프레임을 돌려주지만, 그 시험들은 `_fetch_daily_stock`을 직접 부를 뿐 적재 함수(`price_daily_db`)를 거치지 않으므로 영향이 없다. 적재 함수를 그 가짜로 돌리면 종목 행이 지수 행으로 저장되고 `RS_Line_KOSDAQ`이 1.0이 되므로, 새 시험에 그 가짜를 재사용하지 않는다. `time.sleep`도 `my_chart.db.daily.time.sleep`으로 패치하고, 등록부는 `mock_sectormap` 픽스처(Market이 모두 KOSPI)나 `my_chart.registry._load_sectormap` 패치로 대신한다.
- 가짜 지수 응답은 `price_naver` 반환 형식(날짜 인덱스, Open·High·Low·Close·Volume 열; `tests/test_rs_line.py:140` `_make_stock_df`와 같은 형식)이며, 저장되는 `Date`는 `YYYY-MM-DD` 문자열이다.
- Python 명령은 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest …`로 실행한다(작업 트리 루트에서).
- 기대값은 전부 **손으로 계산한 리터럴**이다. 구현이 쓰는 같은 함수로 기대값을 만들지 않는다.
- 각 AC의 "잡는 잘못된 구현"은 그 AC가 실패시키는 구체적 오구현이다.

## M1 — 수집과 저장

### AC-DIX-001 — 지수 OHLCV 저장 (REQ-DIX-001, 007)
- **Given** KOSPI·KOSDAQ 가짜 응답이 각각 3행이고 각 열 값이 서로 다르며(예: KOSPI 2026-11-30 → 시 5012.87, 고 5221.17, 저 5012.87, 종 5221.17, 거래량 255468) 종목 응답도 있는 임시 DB에서
- **When** 일봉 적재를 한 번 실행하면
- **Then** `index_prices`의 6개 행이 응답 리터럴과 열별로 일치하고(`Date`는 `2026-11-30` 형식), 거래량은 255468 그대로이며, 열 이름 집합이 정확히 `{Name, Date, Open, High, Low, Close, Volume}`이다.
- **검사**: `pytest tests/test_index_prices.py -k "ohlcv" -q` → 통과
- **잡는 잘못된 구현**: 열 순서가 뒤섞여 저장, 거래량을 1000으로 나누거나 거래대금으로 변환, 거래대금 열 추가, 날짜를 `YYYYMMDD`로 저장.

### AC-DIX-002 — 멱등과 갱신 (REQ-DIX-002)
- **Given** AC-DIX-001의 DB에서
- **When** 같은 입력으로 한 번 더 실행하면 행 수가 6으로 같고 값도 같다. 이어서 KOSPI 2026-11-30 종가만 5300.00으로 바꿔 실행하면
- **Then** 그 행의 종가가 5300.00이고 행 수는 여전히 6이다.
- **검사**: `pytest tests/test_index_prices.py -k "idempotent" -q`
- **잡는 잘못된 구현**: 중복 삽입으로 행이 12가 됨, `INSERT OR IGNORE`라서 갱신이 안 됨.

### AC-DIX-003 — 한 지수 실패 시 계속 (REQ-DIX-003)
- **Given** KOSDAQ 응답이 예외를 던지는 가짜
- **When** 적재를 실행하면
- **Then** 예외 없이 끝나고, `index_prices`에 Name=KOSPI 행만 있으며(KOSDAQ 0행), `stock_prices` 종목 행은 저장되고, 경고 로그에 `KOSDAQ`가 들어 있다(`caplog`).
- **검사**: `pytest tests/test_index_prices.py -k "failure" -q`
- **잡는 잘못된 구현**: 예외가 위로 올라와 종목 적재가 중단됨, 빈 행이나 반쪽 행을 씀, 경고 없이 삼킴.

### AC-DIX-004 — 종목 테이블 오염 없음 (REQ-DIX-005)
- **Given** AC-DIX-001의 적재 결과에서
- **When** `SELECT DISTINCT Name FROM stock_prices`를 조회하면
- **Then** 결과에 `KOSPI`와 `KOSDAQ`이 없다. 그리고 `index_prices`의 Name 집합은 `{KOSPI, KOSDAQ}`다.
- **대조 단언**: 지수 행을 `stock_prices`에도 쓰도록 임시 사본 코드를 바꾸면 이 테스트가 실패해야 한다(되돌림 RED를 run 증거에 기록).
- **검사**: `pytest tests/test_index_prices.py -k "pollution" -q`
- **잡는 잘못된 구현**: 주봉처럼 `stock_prices`에 지수 행을 넣는 안 (a).

### AC-DIX-005 — 기존 DB 마이그레이션 (REQ-DIX-004)
- **Given** `index_prices`가 없는 기존 형태 일봉 DB(현행 `_ensure_daily_table`로 만든 것)
- **When** 적재를 실행하면
- **Then** `index_prices`가 생기고, `PRAGMA table_info(stock_prices)`의 열 이름 목록이 실행 전과 같다(M4 비활성 기준).
- **검사**: `pytest tests/test_index_prices.py -k "legacy" -q`
- **잡는 잘못된 구현**: 지수 테이블을 만들다가 `stock_prices` 열을 바꿈, 신규 DB에서만 동작.

### AC-DIX-006 — 지수당 요청 1회 (REQ-DIX-006)
- **Given** 호출 인자를 기록하는 심볼 구분 가짜 `price_naver`(종목 3개)
- **When** 적재를 한 번 실행하면
- **Then** 첫 인자가 `"KOSPI"`인 호출이 정확히 1회, `"KOSDAQ"`인 호출이 정확히 1회다.
- **검사**: `pytest tests/test_index_prices.py -k "request_count" -q`
- **잡는 잘못된 구현**: 종목마다 지수를 다시 받음, RS_Line용과 저장용으로 KOSPI를 두 번 받음.

## M2 — 시장 국면 판단

### AC-DIX-007 — 분산일 정의 (REQ-DIX-008, 009)
- **Given** 30거래일 합성 지수 시계열(프로즌 리터럴)에서 마지막 25거래일 안에 다음 거래일이 있다: 종가 −0.30%·거래량 증가(분산일 ①), −0.25%·거래량 증가(분산일 ②), −0.15%·거래량 증가(미달), −0.50%·거래량 감소(미달), −0.30%·거래량 증가(분산일 ③). 모두 미리 날짜와 값을 고정한다.
- **When** 기준일을 마지막 거래일로 시장 판단을 계산하면
- **Then** 분산일 개수가 3이고 날짜 목록이 고정한 3개 리터럴(①②③)과 같다.
- **경계 사례(0.2% 하락 경계, 비율 비교 규칙 §3.0)**: 별도 시계열 둘. 각 30거래일이며 날짜 배치는 AC-DIX-013과 같다(D1 = 2026-10-19, 평일 연속, D30 = 2026-11-27). D1~D29는 종가 1000·거래량 100이고 D30의 거래량은 101이다. (R1) D30 종가 998.0(정확히 −0.2%), (R2) D30 종가 998.1(−0.19%).
  - **Then**: R1은 분산일 개수 1, 날짜 목록 `["2026-11-27"]`이다(경계 포함). R2는 개수 0, 날짜 목록이 비어 있다. 두 경우 건너뛴 거래일 수는 0이다.
  - 손계산: R1 998.0 ÷ 1000 − 1 = −0.002(부동소수점으로는 −0.0020000000000000018이며 규칙의 허용 오차 안), R2 998.1 ÷ 1000 − 1 = −0.0019로 −0.002 + 1e-9보다 크다.
- **검사**: `pytest tests/test_market_regime.py -k "distribution_definition or distribution_boundary" -q`
- **잡는 잘못된 구현**(손계산: 정답 3, 거래량 조건 누락 4, 하락률 기준 누락 4, 둘 다 누락 5): 거래량 조건 누락은 개수 4이고 날짜 목록에 −0.50%·거래량 감소 날짜가 섞인다. 하락률 기준 누락은 개수 4이고 날짜 목록에 −0.15% 날짜가 섞인다. 두 조건 모두 누락이면 개수 5다. 개수가 4로 같은 두 오구현은 날짜 목록 단언으로 가려낸다. 거래량 비교를 20일 평균과 하면 날짜 목록이 맞지 않는다. 경계 사례: 경계를 제외하는 엄격 부등호(R1을 놓쳐 개수 0), 경계 바깥을 포함하도록 기준을 느슨하게 둠(R2를 세어 개수 1).

### AC-DIX-008 — 창 경계 (REQ-DIX-009)
- **Given** 분산일이 정확히 기준일로부터 25번째 거래일(창 안 맨 앞)에 1개, 26번째(창 밖)에 1개 있는 시계열
- **When** 계산하면
- **Then** 개수는 1이고 25번째 날짜가 목록에 있고 26번째 날짜는 없다.
- **검사**: `pytest tests/test_market_regime.py -k "window_edge" -q`
- **잡는 잘못된 구현**: 창이 24 또는 26거래일, 달력일 25일로 센 구현.

### AC-DIX-009 — 팔로스루 데이 (REQ-DIX-010)
- **Given** 25거래일 창 안에서 저점 뒤 상승 1~8일째가 정해진 시계열 변형 5개: (V★) 5일째 +1.40%·거래량 증가, (V1) 3일째 +2.00%·거래량 증가, (V2) 8일째 +1.40%·거래량 증가, (V3) 5일째 +1.00%·거래량 증가, (V4) 5일째 +1.50%·거래량 감소
- **When** 각각 계산하면
- **Then** V★는 5일째 날짜 리터럴을 내고, V1~V4는 팔로스루 데이 없음을 낸다.
- **경계 사례(1.25% 상승 경계, 비율 비교 규칙 §3.0)**: 별도 시계열 둘. 각 30거래일이며 날짜 배치는 AC-DIX-013과 같다(D1 = 2026-10-19, 평일 연속). 기준일 D30, 창 D6~D30.
  - 종가: D1~D9 1000, D10 700(창 안 최저, 가장 이른 날), D11 720, D12 760, D13 790, D14 800, D15는 (V5) 810.0 / (V6) 809.9, D16~D30 D15와 같은 값(V5 810.0, V6 809.9). 거래량: D1~D13 100, D14 90, D15 101, D16~D30 100.
  - 손계산: 저점 D10. 상승 1일째 D11(720 > 700), 2일째 D12, 3일째 D13, 4일째 D14, 5일째 D15. D14는 790 → 800으로 +1.27%이지만 거래량이 100 → 90으로 줄어 후보가 아니다. D15는 800 → 810.0이면 정확히 +1.25%이고 거래량 90 → 101로 늘었다. 809.9이면 +1.2375%라 1.25% − 1e-9보다 작다. D10은 −30%이지만 거래량이 100 → 100으로 같아 분산일이 아니다(분산일 0).
  - **Then**: (V5) 팔로스루 데이가 5일째 D15 날짜 `2026-11-06`이다. (V6) 팔로스루 데이 없음이다.
  - 부동소수점: 810 ÷ 800 − 1은 0.012499999999999956으로 0.0125보다 작게 계산된다(IEEE 754 배정밀도). 허용 오차 없이 `>= 0.0125`로 비교하면 V5가 틀린다.
- **검사**: `pytest tests/test_market_regime.py -k "follow_through" -q` (경계 시험 이름에도 `follow_through`를 넣는다)
- **잡는 잘못된 구현**: 상승일 범위를 무시(V1·V2 통과), 상승률 기준 누락(V3), 거래량 조건 누락(V4), 허용 오차 없이 부동소수점 직접 비교하거나 경계를 제외(V5에서 팔로스루 데이를 놓침), 기준을 1.2%처럼 느슨하게 둠(V6에서 팔로스루 데이를 냄).

### AC-DIX-010 — 이력 부족은 0이 아니다 (REQ-DIX-011)
- **Given** 지수 이력이 20거래일인 DB, 25거래일인 DB, 정확히 26거래일인 DB
- **When** 시장 판단을 계산하면
- **Then** 20·25거래일은 분산일 개수·압박 표시·팔로스루 데이·건너뛴 거래일 수가 값 없음이고 사유가 `insufficient_history`다. 26거래일은 분산일 개수와 건너뛴 거래일 수가 숫자로 나오고 사유가 값 없음이다.
- **검사**: `pytest tests/test_market_regime.py -k "insufficient" -q`
- **잡는 잘못된 구현**: 이력이 부족한데 0을 내서 "분산일 없음"처럼 보이게 함, 경계를 25로 잡음.

### AC-DIX-011 — 거래량 무효 거래일과 건너뛴 거래일 수 (REQ-DIX-012)
- **Given** 날짜 배치는 AC-DIX-013과 같다(D1 = 2026-10-19, 평일 연속). 기준일은 각 시계열의 마지막 거래일이다. 아래에 적지 않은 날의 거래량은 모두 100(유효)이다. 정의는 spec.md §3.0·REQ-DIX-012: 창 안 거래일 중 자기 또는 직전 거래일의 거래량이 무효(0 또는 결측)인 날을 한 번씩 센다.
  - (A) 30거래일(창 D6~D30, 창 직전 D5). D1~D29 종가 1000. D30 종가 990(−1.00%), 거래량 0.
  - (B) 30거래일(창 D6~D30). D1~D19 종가 1000, D20~D30 종가 990. D20(−1.00% 하락일) 거래량 0. (B′) (B)와 같되 D20 거래량을 0 대신 결측(NULL)으로 둔다.
  - (C) 26거래일(이력이 정확히 26거래일, 창 D2~D26, 창 직전이자 시계열 첫 거래일이 D1). D1 종가 1000·거래량 0. D2 종가 990(−1.00%)·거래량 150. D3~D26 종가 990.
- **When** 각각 계산하면
- **Then** (손계산)
  - (A) 건너뛴 거래일 수 **1**(D30 자기 거래량 무효. D30이 기준일이라 다음 거래일이 없다). 분산일 개수 0(D30은 −1.00%이지만 거래량 비교 불가라 세지 않음). 팔로스루 데이 없음.
  - (B) 건너뛴 거래일 수 **2**(D20 자기 거래량 무효, D21 직전 거래량 무효. D22는 D21과 비교하므로 유효). 분산일 개수 0(D20은 −1.00% 하락일이지만 건너뜀). D21은 가격 변동이 없어도 센다. (B′)도 같은 값이다.
  - (C) 건너뛴 거래일 수 **1**(D2: 직전 D1 거래량 무효. D1은 창 직전이자 시계열 첫 거래일이라 센 대상이 아니다. D3는 D2의 150과 비교하므로 유효). 분산일 개수 0(D2는 −1.00%이고 150 > 0이지만 직전 거래량이 무효라 세지 않음). 이력이 26거래일이라 `insufficient_history`가 아니며 값은 숫자다.
  - 세 시계열 모두 `reason`은 값 없음, 창 안 종가는 팔로스루 데이를 만들 상승이 없다.
- **검사**: `pytest tests/test_market_regime.py -k "missing_volume" -q`
- **잡는 잘못된 구현**: 자기 거래량이 무효인 날만 센다(B가 1), 직전 거래량 무효만 센다(A가 0), 마지막 날의 존재하지 않는 다음 날이나 창 직전·시계열 첫 거래일을 센다(A가 2 또는 C가 2), 0을 유효한 값으로 비교해 D2를 분산일로 셈(C의 분산일 개수 1), 결측(NULL)과 0을 다르게 다룸(B′가 B와 다름), 건너뛴 수를 내지 않거나 가격이 변한 날만 셈(B의 D21 누락). 건너뛴 수를 정확한 숫자로 단언하므로 조용한 처리와 과다·과소 집계가 모두 잡힌다.

### AC-DIX-012 — 압박 표시 (REQ-DIX-013)
- **Given** 분산일이 정확히 4개인 시계열과 정확히 5개인 시계열
- **When** 계산하면
- **Then** 4개는 압박 거짓, 5개는 압박 참이다.
- **검사**: `pytest tests/test_market_regime.py -k "pressure" -q`
- **잡는 잘못된 구현**: 기준을 초과(>5)로 해석, 4로 낮춤.

### AC-DIX-013 — 응답이 추가만 한다 (REQ-DIX-014)
- **Given** 임시 일봉 DB에 `index_prices`가 있고, 주봉 DB는 `tests/test_market_api.py`의 `api_weekly_db`(L78-L123)와 같은 형태로 시험 파일 안에서 만든다. 두 DB 경로를 `backend.routers.market.WEEKLY_DB_PATH`·`DAILY_DB_PATH`로 패치한다(§공통 규칙). 지수 시계열은 다음 **프로즌 30거래일**이다. D1은 2026-10-19, 평일 연속이고 D30은 2026-11-27, D27은 2026-11-24, D28은 2026-11-25이다.
  - KOSPI 종가·거래량: D1 1000·100, D2 900·80, D3~D26 900·100(변화 없음), D27 897.75·110, D28 895.5·120, D29 895.5·100, D30 900·90.
  - KOSDAQ 종가·거래량: D1 450·100, D2 500·110, D3 450·80, D4~D27 450·100(변화 없음), D28 448.0·110, D29 448.0·100, D30 450·100.
  - 손계산: KOSPI 분산일은 D27(−0.25%, 거래량 증가)과 D28(−0.2506%, 거래량 증가) 2개, 압박 거짓, 팔로스루 데이 없음(저점 D28 뒤 상승 1일째 D30뿐), 고점일 D1, 저점일 D28(D29와 같은 값이라 이른 날), 낙폭 895.5÷1000−1 = −0.1045, 조정 중 참. KOSDAQ 분산일은 D28 1개, 압박 거짓, 팔로스루 데이 없음, 고점일 D2, 저점일 D28, 낙폭 448÷500−1 = −0.104, 조정 중 참. 건너뛴 거래일 수는 둘 다 0(모든 거래량이 유효하고 시계열 첫 거래일 D1은 창 D6~D30 밖), 사유는 둘 다 값 없음(이력 30거래일).
- **When** `GET /api/market/overview`를 요청하면
- **Then**
  1. 응답 코드 200이고, 기존 최상위 필드 6개(`kospi`, `kosdaq`, `breadth`, `cycle`, `breadth_history`, `sector_alerts`)의 키가 모두 응답에 있다.
  2. `regime.kospi`가 `distribution_count` 2, `distribution_dates` `["2026-11-24", "2026-11-25"]`, `pressure` false, `follow_through_date` null, `skipped_days` 0, `reason` null이고, `regime.kospi.correction`이 `peak_date` `2026-10-19`, `trough_date` `2026-11-25`, `drawdown` −0.1045(`pytest.approx`), `in_correction` true다.
  3. `regime.kosdaq`가 `distribution_count` 1, `distribution_dates` `["2026-11-25"]`, `pressure` false, `follow_through_date` null이고, `regime.kosdaq.correction`이 `peak_date` `2026-10-20`, `trough_date` `2026-11-25`, `drawdown` −0.104(`approx`), `in_correction` true다. KOSPI와 KOSDAQ 값이 서로 다르므로 두 항목을 바꿔 채운 구현이 잡힌다.
  4. 같은 요청을 `index_prices`가 없는 일봉 DB(같은 `stock_prices`)로 보내면 응답 200, `regime`은 null이며, 기존 6개 필드의 값이 `index_prices`가 있는 (1)~(3)의 응답과 서로 같다.
  5. KOSPI 행만 있는 `index_prices`로 보내면 `regime.kospi`는 (2)와 같고 `regime.kosdaq`는 null이다.
  6. 응답 본문 어디에도 종목별 RS 변화·도달 순서 필드가 없다(최상위·`regime` 키 집합이 §REQ-DIX-014에 적힌 것과 정확히 같다).
  7. 가드 단언: 이 시험이 쓴 두 DB 경로가 `tmp_path`로 시작한다.
  8. 일봉 DB 경로 미지정: 같은 주봉 DB로 `get_market_overview(weekly_db_path)`(`daily_db_path` 생략, 즉 None)를 직접 호출하면 예외 없이 끝나고 `regime`이 None이며, 기존 최상위 필드 6개의 키가 모두 있다. `sector_alerts`를 뺀 5개 필드(`kospi`, `kosdaq`, `breadth`, `cycle`, `breadth_history`)의 값은 (4)의 응답과 같다. `sector_alerts`는 None일 때 등가중 폴백이라 값이 다를 수 있어 비교에서 뺀다(현행 동작, `market_service.py` `get_market_overview` docstring).
  9. 조립 중 예외 격리: `index_prices`가 있는 (2)의 DB에서, `get_market_overview`가 부르는 지수 시계열 읽기 함수(design.md §2의 읽기 계층. 함수 이름은 run 단계에서 정해지므로 시험이 그 이름을 패치한다)를 예외를 던지는 가짜로 바꾸고 같은 API를 요청하면 응답 코드 200(503이 아님)이고 `regime`이 null이며, 기존 6개 필드의 값이 (4)의 응답과 서로 같고, `caplog`에 WARNING 이상 로그가 1건 이상 있다.
- **검사**: `pytest tests/test_market_regime_api.py -q`
- **잡는 잘못된 구현**: 기존 필드명을 바꾸거나 `kosdaq`를 응답에서 뺌(키 단언 1), `index_prices` 부재 시 500(4), 판단 실패가 시장 개요 전체를 막음(4·5), KOSPI와 KOSDAQ 값을 바꿔 채움(2·3), 낙폭·조정 중 필드 누락(2·3), 종목별 값을 응답에 얹음(6), `daily_db_path`가 None일 때 예외(8), 조립 예외가 라우터까지 올라가 503이 됨(9), 예외를 로그 없이 삼킴(9).

### AC-DIX-014 — 화면 표시와 부재 (REQ-DIX-015)
- **Given** 시장 판단이 있는 속성(KOSPI 분산일 3, KOSDAQ 분산일 1, KOSPI 팔로스루 데이 `2026-11-20`, KOSDAQ 팔로스루 데이 null)과 시장 판단이 null인 속성으로 `MarketPhaseCard`를 렌더링하면(Q3 권고 기준)
- **When** `data-testid`가 `regime-distribution-kospi`, `regime-distribution-kosdaq`, `regime-ftd-kospi`, `regime-ftd-kosdaq`인 요소를 조회하면
- **Then** 판단이 있으면 앞의 둘의 텍스트에 각각 `3`, `1`이 들어 있고, `regime-ftd-kospi`에 `2026-11-20`이, `regime-ftd-kosdaq`에 `없음`이 들어 있다. 판단이 null이면 네 요소가 모두 없다. 기존 배지·종가 표시는 두 경우 모두 유지된다. 텍스트에 `undefined`·`NaN`이 없다.
- **검사(고정)**: 저장소 루트에서 `frontend/node_modules/.bin/vitest run --root frontend src/components/MarketOverview/__tests__/MarketPhaseCardRegime.test.tsx` → 종료 코드 0, 출력에 `.claude/worktrees` 경로가 없다. 사전 조건: `npm --prefix frontend install`로 의존성이 설치돼 있어야 한다(plan 시점 이 작업 트리에는 `frontend/node_modules`가 없음을 확인했다).
- **잡는 잘못된 구현**: null일 때 `undefined`·`NaN`을 그림, 판단이 있어도 안 보임, 기존 카드 요소를 지움, 팔로스루 데이가 없을 때 빈칸.

## M3 — 조정 구간 지표

### AC-DIX-015 — 낙폭과 조정 중 판정 (REQ-DIX-016)
- **Given** 종가 리터럴 시계열 6개(날짜는 D로 표기, 기본 최소 낙폭 5%):
  - (a) 고점 1000(D5), 저점 800(D15), 기준일 D20 종가 900
  - (b) 기준일이 고점(기준일 종가가 구간 최고)
  - (c) 고점 1000(D5), 저점 960(D15), 기준일 D20 종가 970
  - (d) 고점 1000, 저점 750, 최소 낙폭을 25%로 바꿔 계산
  - (e) 고점 값이 같은 두 날(D5, D9: 1000), 이후 저점 값이 같은 두 날(D12, D14: 800)
  - (f) 260거래일 시계열에서 가장 높은 종가(2000)가 기준일로부터 253번째 거래일에 있고 창 안 최고는 1000
- **When** 각각 계산하면
- **Then**
  - (a) 고점일 D5, 저점일 D15, 낙폭 −0.2(`pytest.approx`), 조정 중 참.
  - (b) 고점일이 기준일, 저점일·낙폭 값 없음, 조정 중 거짓.
  - (c) 고점일 D5, 저점일 D15, 낙폭 −0.04(`approx`), 조정 중 거짓(−5%보다 얕음).
  - (d) 낙폭 −0.25(750÷1000−1, 2진수로 정확), 조정 중 참(경계 포함). 저점이 760이면 거짓.
  - (e) 고점일 D9(같으면 가장 최근), 저점일 D12(같으면 가장 이른).
  - (f) 고점이 1000인 날(창 안 최고)이고 2000인 날은 무시된다.
- **검사**: `pytest tests/test_market_regime.py -k "drawdown" -q`
- **잡는 잘못된 구현**: 낙폭을 기준일 종가(900) 기준으로 계산(−0.1), 고점이 아닌 시작일 기준, 조정 중 여부를 "고점일이 기준일이 아님"만으로 판정(c 실패), 임계값을 상수로 굳혀 변경 불가(d 실패), 경계를 제외(d 실패), 동률 규칙 반대(e), 창 252를 무시(f).

### AC-DIX-016 — 종목 RS 변화 (REQ-DIX-017)
- **Given** KOSPI 구간 수익률 −20%(1000→800)이고 KOSDAQ 구간 수익률 −10%(500→450)인 지수 시계열, 종목 5개: KOSPI 종목 A(−10%), KOSPI 종목 B(−30%), KOSDAQ 종목 C(−10%), 고점일에 가격이 없는 KOSPI 종목 D, 등록부 Market 값이 `KOSPI`·`KOSDAQ`이 아닌 종목 E
- **When** 계산하면
- **Then** A=+0.125, B=−0.125, C=0.0(KOSDAQ 구간 기준, `pytest.approx`)이고 D와 E는 값 없음이다. C를 KOSPI 기준으로 계산하면 +0.125이므로 다르다.
- **검사**: `pytest tests/test_market_regime.py -k "rs_change" -q`
- **잡는 잘못된 구현**: 모든 종목에 KOSPI를 씀(C 불일치), 결측을 0으로 채움(D), 시장 구분 없는 종목에 KOSPI를 기본 적용(E), 단순 수익률 차이(A=+0.10).

### AC-DIX-017 — 신고가 도달 순서 (REQ-DIX-018)
- **Given (a)** 거래일 D1~D40(기준일 D40)의 합성 지수·종목 시계열. 지수 종가는 다음 리터럴로 고정한다.
  - KOSPI: D1 950, D2 960, D3 1000, D4~D11 순서대로 980·960·940·920·900·880·860·840, D12 800, D13~D40 850. 따라서 최고 종가 1000이 D3에만 있어 고점일 D3, 고점 뒤 최저 800이 D12에만 있어 저점일 D12, 낙폭 800÷1000−1 = −0.2다.
  - KOSDAQ: D1~D5 순서대로 450·460·470·480·490, D6 500, D7~D17 480, D18 400, D19~D40 450. 최고 500이 D6에만 있어 고점일 D6, 뒤 최저 400이 D18에만 있어 저점일 D18, 낙폭 −0.2다.
  - 종목(명시하지 않은 날의 종가는 모두 100 이하):
  - A(KOSPI): D1~D3 종가 최고 100, D8에 101(저점 D12 이전), D25에 101
  - B(KOSPI): D1~D3 최고 100, 이후 D35에 101이 처음
  - E(KOSPI)와 F(KOSPI): 각각 D1~D3 최고 100, D30에 101이 처음
  - C(KOSPI): 모든 거래일 종가가 100 이하
  - K(KOSDAQ): D1~D3 종가 90, D4 95, D5 98, D6 100, D7~D14 95, D15 101, D16~D31 95, D32 102
  - G: 등록부 Market 값이 `KOSPI`·`KOSDAQ`이 아닌 종목(D30에 가격 상승이 있어도 무관)
- **When** 계산하면
- **Then (a)** 도달 순서가 [A(D25), E(D30), F(D30), K(D32), B(D35)]이고(같은 날 E, F는 이름순), 값 없음 목록이 {C, G}이며, 순서와 값 없음 어디에도 KOSPI·KOSDAQ 지수가 없다. K의 도달일이 D32인 것은 KOSDAQ 구간(기준 수준 100, 저점 D18 이후 첫 초과)을 쓰기 때문이다. KOSPI 구간(기준 수준 90, 저점 D12 이후)을 쓰면 D13이 나와 다르다.
- **Given (b) 조정 구간이 없는 지수** (a)와 같은 KOSDAQ 종가·종목 A(KOSPI)·K(KOSDAQ)에, KOSPI 지수 종가만 D1~D40이 901, 902, …, 940(하루에 1씩 올라 기준일 D40이 최고)이다.
- **Then (b)** KOSPI는 고점일이 기준일 D40이라 저점일이 값 없음(조정 구간 없음). 도달 순서가 [K(D32)]이고 값 없음 목록이 {A}다(KOSPI에 조정 구간이 없으면 KOSPI 종목은 모두 값 없음이고, KOSDAQ 종목은 KOSDAQ 구간으로 계산된다).
- **Given (c) 252거래일 기준점** 거래일 D1~D300(기준일 D300). KOSPI 지수 종가: D1~D279 900, D280 1000, D281~D289 950, D290 800, D291~D300 850. 종목 S(KOSPI) 종가: D10 130, D40 120, D290 90, D291 110, D295 125, 그 밖의 모든 날 100.
- **Then (c)** 지수의 최근 252거래일 창은 D49~D300이며 최고 1000이 D280에만 있어 고점일 D280, 뒤 최저 800이 D290에만 있어 저점일 D290이다. S의 기준 수준 구간은 고점일 D280을 마지막 날로 하는 252거래일 D29~D280(280−252+1 = 29)이고 그 안의 S 최고는 D40의 120(D10의 130은 구간 밖)이다. 따라서 S의 도달일은 D290 이후 120을 처음 넘는 D295(125)다. D291의 110은 120 이하라 도달이 아니다.
- **검사**: `pytest tests/test_market_regime.py -k "arrival_order" -q` (사례 (a)·(b)·(c) 모두 이 이름 아래에 둔다)
- **잡는 잘못된 구현**: 저점 이전 날짜를 도달로 셈(A=D8), 모든 종목에 KOSPI 구간을 씀(K=D13), 같은 날 순서가 실행마다 달라짐, 미도달을 마지막 순위로 채움(C), 시장 구분 없는 종목을 KOSPI로 간주(G), 지수를 개체에 넣음. (b): 조정 구간이 없는 지수의 종목을 값으로 채움(A가 순서에 들어감) 또는 예외를 던짐, 한 지수의 조정 구간 부재가 다른 지수의 종목까지 값 없음으로 만듦(K 누락). (c): 252거래일을 기준일에서 거슬러 셈(기준 수준 100, 도달일 D291), 252 제한이 없음(기준 수준 130, 도달 없음).

## M4 — 코스닥 기준 RS_Line

### AC-DIX-018 — 새 열 계산 (REQ-DIX-019, 020)
- **Given** KOSPI 종가 3일(5000, 5100, 5200)과 KOSDAQ 종가 3일(900, 880, 940), 종목 종가 3일(10000, 10200, 10400)을 주는 심볼 구분 가짜(§공통 규칙)
- **When** 적재 함수로 적재하면
- **Then** `RS_Line_KOSDAQ`가 10000/900, 10200/880, 10400/940과 일치하고(`approx`), `PRAGMA table_info(stock_prices)`에서 마지막(33번째, cid 32) 열이다. KOSDAQ 응답이 실패하면 값은 NULL이다.
- **검사**: `pytest tests/test_index_prices.py -k "rs_line_kosdaq" -q`
- **잡는 잘못된 구현**: 분모에 KOSPI를 씀, 열이 중간에 삽입돼 열 순서가 밀림, 실패 시 0이나 NaN 문자열 저장, 심볼 비구분 가짜에서만 통과(분모가 종목 종가가 되어 1.0).

### AC-DIX-019 — 기존 RS_Line 불변 (REQ-DIX-021, 022)
- **Given** AC-DIX-018과 같은 입력, 등록부를 `my_chart.registry._load_sectormap` 패치와 캐시 `my_chart.registry._df_stock` 초기화로 `Market`이 `KOSDAQ`인 종목 1개로 대신한다(`mock_sectormap`은 Market이 모두 KOSPI라 쓰지 않는다)
- **When** 적재 후 `RS_Line`을 조회하면
- **Then** `RS_Line`이 10000/5000, 10200/5100, 10400/5200 리터럴과 같다(코스닥 종목도 KOSPI 기준). 그리고 저장소 루트에서 `grep -rln "RS_Line_KOSDAQ" backend frontend/src`가 출력 없이 종료 코드 1이다(차트 응답 경로가 새 열을 읽지 않음). 기존 차트 응답 시험 `pytest tests/test_rs_line.py -k "TestChartApiRsLine" -q`가 수정 없이 통과한다.
- **검사**: `pytest tests/test_index_prices.py -k "rs_line_unchanged" -q`와 위 grep과 기존 차트 시험
- **잡는 잘못된 구현**: 코스닥 종목의 `RS_Line`을 조용히 KOSDAQ으로 바꿈, 차트가 새 열을 읽음.

### AC-DIX-020 — 열 추가 멱등 (REQ-DIX-019)
- **Given** 32열짜리 기존 일봉 DB
- **When** 열 보장을 두 번 호출하면
- **Then** 오류가 없고 `RS_Line_KOSDAQ` 열이 정확히 1개이며, 기존 32열의 이름과 순서가 같다. `tests/test_daily.py`의 열 수 단언은 33으로 갱신돼 통과한다(이것이 이 SPEC이 허용하는 기존 테스트 변경의 전부이며 AC-DIX-022가 확인한다).
- **검사**: `pytest tests/test_daily.py tests/test_index_prices.py -k "daily_cols or legacy_alter" -q`
- **잡는 잘못된 구현**: 두 번째 실행에서 `duplicate column` 오류, 열 순서 재배치.

## 범위 점검과 회귀

### AC-DIX-021 — 범위 점검 (변경 허용 목록) (spec.md §5 PRESERVE, REQ-DIX-005, 021, 022)
- **Given** run 완료 시점의 작업 트리에서
- **When** 다음을 실행하면

  ```bash
  git diff --name-only main...HEAD | grep -v -E '^(my_chart/db/daily\.py|my_chart/analysis/market_regime\.py|backend/services/market_service\.py|backend/schemas/market\.py|frontend/src/types/market\.ts|frontend/src/components/MarketOverview/(MarketPhaseCard|MarketOverview)\.tsx|frontend/src/components/MarketOverview/__tests__/MarketPhaseCardRegime\.test\.tsx|tests/(test_index_prices|test_market_regime_api|test_market_regime|test_daily)\.py|CHANGELOG\.md|\.moai/specs/SPEC-DAILY-INDEX-001/.*)$'
  ```
- **Then** 출력이 없다(grep 종료 코드 1). 허용 목록 밖의 경로가 하나라도 있으면 그 줄이 출력된다. 이 정규식을 plan 단계에서 샘플 경로로 실행해 허용 14개(`design.md` 포함)가 통과하고 `tests/test_rs_line.py`, `backend/tests/test_market_regime_api.py`, `my_chart/analysis/sector_advanced.py`, 기존 `MarketPhaseCard.test.tsx`, `ChartCell.tsx`가 걸러짐을 확인했다.
- **허용 목록 설명**: 위 경로 전부이며 `CHANGELOG.md`는 sync 단계가 쓴다. `tests/test_rs_line.py`는 목록에 없다(이 SPEC은 수정하지 않는다). Q1=A이면 `tests/test_daily.py`가 빠지고, Q3 답이 ContextBar이면 프론트 경로가 `ContextBar` 쪽으로 바뀐다.
- **잡는 잘못된 구현**: t34 영역(`sector_advanced.py`, `ChartCell.tsx` 등)이나 주봉 모듈을 함께 수정.

### AC-DIX-022 — 기존 테스트 회귀 없음 (PRESERVE) (spec.md §5 PRESERVE, REQ-DIX-005, 014, 021, 022)
- **Given** 구현 완료 후
- **When** 저장소 루트에서 다음 세 묶음을 실행하면

  ```bash
  # (1) Python — 새 시험과 기존 시험을 함께, 실패 0건
  /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest tests/test_daily.py tests/test_rs_line.py tests/test_db_service.py tests/test_universe.py tests/test_market_api.py tests/test_index_prices.py tests/test_market_regime.py tests/test_market_regime_api.py backend/tests -q

  # (2) 프론트엔드 — 시장 개요 시험과 타입 검사. 경로는 반드시 --root frontend (저장소 루트에서 그냥 돌리면 .claude/worktrees의 시험까지 모은다)
  frontend/node_modules/.bin/vitest run --root frontend src/components/MarketOverview
  npm --prefix frontend run typecheck

  # (3) 기존 테스트 편집 점검 — 수정·삭제된 테스트 파일이 tests/test_daily.py뿐이다
  git diff --name-only --diff-filter=MD main...HEAD -- tests backend/tests ':(glob)frontend/src/**/__tests__/**' | grep -v -E '^tests/test_daily\.py$'
  git diff -U0 main...HEAD -- tests/test_daily.py | grep -E '^[+-].*assert'
  ```
- **Then**
  1. (1)은 종료 코드 0이고 출력에 `failed`가 없다.
  2. (2)의 vitest는 종료 코드 0이고 시험 파일 목록이 `src/components/MarketOverview/__tests__/` 아래 파일뿐이다(`.claude/worktrees` 경로 없음). `npm --prefix frontend run typecheck`(= `tsc -b`, `frontend/package.json:10`)는 종료 코드 0이다. 사전 조건: `npm --prefix frontend install` 완료.
  3. (3)의 첫 명령은 출력이 없다(종료 코드 1). 둘째 명령은 정확히 두 줄 — `- … assert len(_DAILY_COLS) == 32`와 `+ … assert len(_DAILY_COLS) == 33` — 이다. 즉 기존 테스트 케이스를 고치거나 지우지 않고, 추가와 이 열 수 단언 한 줄 갱신만 한다. 새 시험 파일은 추가(A)라 첫 명령에 걸리지 않는다. Q1=A이면 둘째 명령은 출력이 없고 `tests/test_daily.py`도 수정하지 않는다.
- **잡는 잘못된 구현**: 기존 테스트를 고쳐서 통과시킴(명령 (3)), 프론트 타입이 깨졌는데 Python만 돌림((2)), 저장소 루트의 vitest가 다른 작업 트리 시험을 모아 거짓 실패/통과를 냄(`--root frontend`).

## 엣지 케이스

- 지수 응답이 비어 있는 날(휴장, 미래 날짜): 행을 저장하지 않고 경고를 남긴다.
- 지수 거래일과 종목 거래일이 어긋나는 날: RS 계산은 종가 재정렬(reindex) 결과가 비면 NULL이다(현행 방식과 같다).
- 이력이 252거래일보다 짧은 지수: 있는 만큼으로 고점을 찾는다.
- 지수 이력이 1거래일뿐: 고점일이 기준일이라 조정 구간이 없다(AC-DIX-015 (b)와 같은 경로).

## 추적표 (REQ → AC)

| REQ | AC | REQ | AC |
| --- | --- | --- | --- |
| 001 | 001 | 012 | 011(건너뛴 거래일 A·B·B′·C) |
| 002 | 002 | 013 | 012 |
| 003 | 003 | 014 | 013(응답 가산성 1~7, `daily_db_path` None 8, 조립 예외 9), 022 |
| 004 | 005 | 015 | 014 |
| 005 | 004, 021, 022 | 016 | 013(조정 구간 필드), 015 |
| 006 | 006 | 017 | 016 |
| 007 | 001 | 018 | 017(a 순서·b 조정 구간 없음·c 252 기준점) |
| 008 | 007(0.2% 경계 R1·R2) | 019 | 018, 020 |
| 009 | 007, 008, 013 | 020 | 018 |
| 010 | 009(1.25% 경계 V5·V6), 013(팔로스루 필드) | 021 | 019, 021, 022 |
| 011 | 010(`skipped_days` 값 없음 포함) | 022 | 019, 021, 022 |

## 완료 정의 (Definition of Done)

1. AC-DIX-001~022 전부 통과, 각 통과 출력을 `progress.md` §E.2에 원문 인용.
2. 되돌림 RED: AC-DIX-004(오염), AC-DIX-009(팔로스루 변형과 1.25% 경계), AC-DIX-011(건너뛴 거래일 정의), AC-DIX-016(시장 구분), AC-DIX-017(소속 시장 지수와 252 기준점)에서 구현을 일부러 틀리게 한 사본이 실패하는 출력을 기록.
3. 커버리지 85% 이상(신규 모듈 `my_chart/analysis/market_regime.py`: `pytest --cov=my_chart.analysis.market_regime tests/test_market_regime.py`), Python 린트(`ruff check`, 설정 `pyproject.toml` `[tool.ruff.lint]`; 설치 여부는 run 첫 단계에서 확인)와 `npm --prefix frontend run typecheck` 오류 0.
4. 운영 DB를 건드리지 않았다는 증거: 새 시험의 가드 단언(두 DB 경로가 `tmp_path`로 시작)이 통과하고, `git status`에 운영 DB 파일 변경이 없다.
