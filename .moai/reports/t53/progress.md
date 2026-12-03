# t53 — Breadth를 시장별로 세고 지수 기울기 계산을 바로잡는다 (진행 기록)

- 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t53` (브랜치 `WT-breadth-market-filter`, main ab7fabb에서 시작)
- 작업일: 2026-12-03
- 증거 디렉터리: `.moai/state/verify/t53/` (git 무시)

## 1. 무엇을 고쳤는가

| 결함 | 수정 | 파일 |
|---|---|---|
| D1 `compute_breadth`가 `market`을 받지만 전 종목을 센다 | 일봉 DB `stock_meta`(읽기 전용, `mode=ro`)에서 시장별 종목명 집합을 읽는 `load_market_names()`를 추가하고, `_query_stocks_at_date`·`compute_breadth`·`compute_breadth_history`에 `market_names` 인자로 적용 | `my_chart/analysis/market_breadth.py` |
| D2 `breadth.kosdaq`이 늘 null | 같은 함수로 KOSDAQ Breadth를 계산해 스키마에 채움(0종목이면 None 유지). 화면(KOSPI만 표시)은 변경 없음 — 프런트 타입 `kosdaq: BreadthData \| null`은 이미 존재 | `backend/services/market_service.py` |
| D3 지수 기울기가 `SMA40_Trend_4M`(비율)을 16주 전 40주선 가격으로 오독 | `sma200_slope` = 저장 비율 `SMA40_Trend_4M` 그대로(종목 Stage와 동일 입력), `sma50_slope` = 정규 주간 격자 4바 전 SMA10 대비 `(SMA10_now - SMA10_4바전)/SMA10_4바전`. 주봉에 SMA10 추세 저장 열이 없어(스키마 확인: `SMA40_Trend_*`만 존재) 행에서 직접 계산 — 어느 쪽을 썼는지: **저장 열 미사용, 격자 4바 전 행 조회** | `backend/services/market_service.py` (`_load_index_data`, `_sma10_ref_date`) |

호출부(market_service 178·193행)와 `compute_breadth_history` 시그니처를 함께 맞췄다.
`backend/schemas/market.py`는 변경하지 않았다(지시서 전제대로 불필요 — `kosdaq` 필드가 이미 Optional로 존재).

### 실패 처리 계약 (일봉 DB·stock_meta 읽기 실패)
- `load_market_names`는 경로 부재·테이블 부재 시 **빈 집합 + 경고 로그**로 접는다(전 종목 폴백 금지).
- 빈 집합이 들어가면 0종목 빈 `BreadthResult`(total_stocks=0) — API에서 kosdaq은 None(결측), kospi는 0 값.
- 시험 4건으로 고정: `test_missing_db_returns_empty_with_warning`, `test_missing_stock_meta_table_returns_empty_with_warning`, `test_none_path_returns_empty`, `test_empty_names_yields_empty_result` + 서비스 수준 `test_missing_stock_meta_falls_back_to_empty_not_all_stocks`.
- `market_names=None`은 "필터 없음"(레거시 계약)으로 남겨 기존 픽스처 단위 시험을 깨지 않았다. 운영 호출부(market_service)는 항상 집합을 넘긴다.

## 2. 회귀 기준선 (코드 수정 전 측정)

- `pytest tests`: **1346 passed, 1 skipped, 95 deselected, 1 xpassed, 0 failed** (141.9초)
- `pytest backend/tests`: **4 failed, 785 passed, 8 skipped, 52 errors** (75.0초)
- backend 실패·오류 56줄을 리더 기준 목록 `.moai/state/verify/9fda51a9-w6/t50-fail-set.txt`와 대조 → **diff 없음(동일)**. 복사본: `.moai/state/verify/t53/t53-baseline-fail-set.txt`
- 프런트는 이 카드에서 한 글자도 고치지 않았다(파일 목록은 §6) — 프런트 기준선(vitest 1,154·tsc 0) 측정은 생략하고 리더 값을 그대로 인용한다.

## 3. 재현 시험 RED → GREEN

- RED(고치기 전): 새 시험 2파일 실행 → `ImportError: cannot import name 'load_market_names'`로 수집 실패 (exit 2). 출력: `.moai/state/verify/t53/red-before-fix.txt`
- GREEN(고친 후): **17 passed** (breadth 11 + service 6). 출력: `.moai/state/verify/t53/green-after-fix2.txt`
  - 중간에 5 failed가 있었는데 원인은 **시험 픽스처 결함**(stock_meta code PRIMARY KEY 중복 → INSERT OR REPLACE가 행을 덮어씀)이었고 구현이 아니라 픽스처를 고쳐 해소했다(green-after-fix.txt 참고).

## 4. 되돌림 RED 3건

| # | 되돌린 줄 | 관측 | 출력 |
|---|---|---|---|
| R1 | `market_breadth.py` 시장 필터 1줄(`if market_names is not None and name not in market_names: continue` 제거) | **4 failed** (kospi-only, kosdaq-differs, empty-names, history-filter) | `revert-red-1-filter.txt` |
| R2 | `market_service.py` kosdaq 연결 1줄(`kosdaq=(...)` → `kosdaq=None`) | **1 failed** (`test_kosdaq_breadth_filled_and_differs`) | `revert-red-2-kosdaq.txt` |
| R3 | `market_service.py` 기울기 1줄(`sma200_slope = trend_4m` → 구 공식 `(sma200-trend_4m)/trend_4m`) | **2 failed** (`test_sma200_slope_is_stored_trend_ratio`, `test_load_index_data_unit`) | `revert-red-3-slope2.txt` |

- 정직 기록: R3의 1차 시도(`revert-red-3-slope.txt`)는 구 공식을 **주석으로만** 넣고 활성 줄을 바꾸지 않아 3 passed — 실험이 무효였다. 활성 줄을 실제로 되돌린 2차 시도에서 실패를 관측했다.
- 각 복원 뒤 새 시험 17건 재실행 → **17 passed**, `git status`로 수정 파일이 의도된 4개(소스 2 + 시험 2)뿐임을 확인.

## 5. 기존 시험 수정

**없음.** 기존 시험은 전 종목 계약을 단언하는 곳이 없었다(픽스처가 단일 시장이거나 `market_names=None` 레거시 경로를 지나므로). 모든 변경은 새 시험 파일 2개다. 기존 시험 중에서는 `tests/test_market_breadth_grid.py` AC-MBR-006/007(소유 스캔: `MAX(Date)`·`DISTINCT Date` 금지, `compute_breadth_history(` 호출 1줄 + `weeks=52`)과 `tests/test_consumer_dates.py` AC-SGR-005(서비스 파일 기준일 관용구 금지) 제약을 확인하며 작업했다 — 최종 전체 실행에서 계속 통과한다(§7).

## 6. 운영 DB 읽기 전용 실측 (서비스 함수 직접 호출, 서버 기동 없음)

기준일 2026-12-03 (정규 격자 최신 바). 원본 JSON: `ops_before.json` / `ops_after.json`, 측정 스크립트: `measure_before.py` / `measure_after.py`.
DB 무기록 확인: 조회 전후 `stock_data_weekly.db`·`stock_data_daily.db`의 mtime·크기 동일(390,672,384 / 533,778,432 바이트).

### 6-1. Breadth·지수·시장 판단 전후

| 항목 | 고치기 전(전 종목 2,537) | 고친 후 KOSPI(822) | 고친 후 KOSDAQ(1,715) |
|---|---|---|---|
| pct_above_sma50 | 39.77 | **37.23** | 40.99 |
| pct_above_sma200 | 16.16 | **15.45** | 16.50 |
| nh_nl_ratio (diff) | 0.2941 (−140) | **0.2320 (−67)** | 0.3302 (−73) |
| ad_ratio | 4.68 | **4.0127** | 5.0749 |
| breadth_score | 46.34 | **43.97** | 47.63 |
| 지수 sma50_slope | 59846.9606 (구 공식, 비정상) | **−0.1104** | — (화면 미표시, 미채움) |
| 지수 sma200_slope | 70314.4248 (구 공식, 비정상) | **0.0940** (= SMA40_Trend_4M 저장값) | — |
| 시장 판단 phase / confidence | bear / 66 | **bear / 83** | — |

기준(criteria) 방향 전후: c1 KOSPI vs SMA50/200 bear→bear, **c2 SMA50 slope bull(59846.96, 오독값)→bear(−0.1104)**, c3 %above SMA50 bear(39.77)→bear(37.23), c4 %above SMA200 bear(16.16)→bear(15.45), c5 NH-NL bear(0.294)→bear(0.232), c6 Breadth score sideways(46.34)→sideways(43.97). 5 bear + 1 sideways가 되어 confidence 66→83.

52주 이력(전부 KOSPI 기준으로 교체): 첫 주 2025-12-05 pct50 **60.37**(구 49.03)·pct200 **60.61**(구 46.62), 마지막 2026-11-27 pct50 **21.90**(구 22.07)·pct200 **12.65**(구 11.63), 52바 유지.

### 6-2. 과거 주의 stock_meta 결측(상장폐지 등) 영향 재측정

| 시점 | 주간 종목 행 | 현재 stock_meta에 없는 행 | KOSPI 행(집합 기준) | KOSDAQ 행 |
|---|---|---|---|---|
| 52주 윈도우 첫 주 2025-12-05 | 2,529 | **29 (1.1%)** | 820 / 현재 822 | 1,680 / 현재 1,715 |
| 2026-01-02 | 2,539 | 29 | 821 | 1,689 |
| 전체 이력 최고령 2020-01-03 | 2,007 | 28 | 740 | 1,239 |

- 결측 29행 예시: NPX, 노블엠앤비, 더존비즈온, 동양생명, 부산주공 등(상장폐지·이전상장 추정).
- 방향이 반대인 수도 있다: 현재 stock_meta 2,537종목 중 52주 첫 주에 주간 행이 없는 종목은 KOSPI 2·KOSDAQ 35개(신규상장·데이터 누락) — 이래서 "history 첫 주가 전 종목이 아닌 2,529행"이다.
- 해석: 과거 주 Breadth는 "당시 상장 종목"이 아니라 "현재 stock_meta 소속 종목의 당시 값"이 된다. 52주 첫 주 기준 KOSPI 2종목(0.2%)·KOSDAQ 35종목(2.0%)이 분모에서 빠진다. 대형 결손은 아니지만 시간이 갈수록(2020년 시점엔 28/2,007=1.4%) 누적될 수 있다 — @MX:NOTE로 코드에 남겼다.

## 7. 최종 전체 회귀 (수정 후)

- `pytest tests`: **1363 passed, 1 skipped, 95 deselected, 1 xpassed, 0 failed** (143.4초) — 기준선 1346 passed에서 정확히 신규 시험 17건만 늘었다. 출력: `final-tests.txt`
- `pytest backend/tests`: **4 failed, 785 passed, 8 skipped, 52 errors** (74.2초) — 기준선과 통과·실패 수 동일. FAILED/ERROR 56줄을 기준선 집합과 diff → **차이 없음**. 출력: `final-backend-tests.txt`, 집합: `t53-baseline-fail-set.txt` vs `t53-final-fail-set.txt`

## 8. 확인하지 못한 것 / 한계

- 프런트 빌드·화면 확인은 하지 않았다(공통 규칙 5 — 병합 뒤 리더 몫). `breadth.kosdaq`을 쓰는 프런트 컴포넌트는 없다(타입에만 존재, 화면은 KOSPI만 표시 유지).
- `sma50_slope`의 "4바 전"은 정규 주간 격자 기준 4바(약 4주)다. `SMA40_Trend_4M`의 4개월(≈17주) 창과 창 길이가 다르다 — 지시서(D3)의 정의를 그대로 따른 것으로, 창 일치가 필요하면 별도 카드.
- 운영 DB에서 KOSDAQ Breadth의 이력(52주)은 API에 실지 않는다(이력은 D1에 따라 KOSPI 기준 유지).
- measure 스크립트의 서비스 호출은 sqlite를 읽기용으로만 썼지만 연결 자체는 코드 내 기존 방식(`sqlite3.connect`)이다 — mode=ro는 내가 새로 쓴 `load_market_names`와 실측의 직접 질의에 적용했다. 무기록은 mtime·크기 대조로 확인했다.
