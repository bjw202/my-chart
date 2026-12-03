# t46 — 테마 3일 등락률을 서버에서 계산 (progress)

브랜치: `WT-theme-3d-change` (main b1ebe89에서 시작) · 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t46`
근거: 카드 지시 + 계획 문서 `aside-review-2026-12-03-plan.md` §0·§4 + 공통 규칙 `common-w6-nospec.md`
리더 결정(ask 답변 msg_be610ce5cdbb, 2026-12-03): 옵션 D — 3거래일 창은 기존 표준 시장 거래일 달력
`my_chart/analysis/period_returns.py`의 `market_trading_calendar(conn)`을 재사용해 잡는다.

## 1. 실황 확인 (고치기 전)

모멘텀 점수 결측 추정을 실제로 관측했다 — `tests/fixtures/naver_theme_v2/list_synthetic.json`을
실제 파서·분석기로 돌렸다:

```
theme_name  change_pct change_pct_3d momentum_score
0         전선         9.2          None            NaN
1      AI 로봇         7.5          None            NaN
2       2차전지         5.0          None            NaN
3       보합테마         0.0          None            NaN
4       하락테마        -2.5          None            NaN
momentum_score isna all: True
change_pct_3d isna all: True
```

파서(`naver_theme_v2/parser.py:47`)가 `None`을 넣고, `build_strong_themes`(`naver_theme/analyzer.py:21-22`)의
수식 `change_pct×0.6 + change_pct_3d×0.4`에서 None→NaN이 전파된다. 추정이 실증으로 확인됨.

## 2. 설계 결정

- **계산 위치는 서비스 단계**(`collect_and_analyze_v2`): 파서는 API 원천이 값을 주지 않으므로 None을 유지해야
  하고(REQ-TTF-001), 소속 종목은 detail 응답(`stocks_df`)에서 나오므로 detail 수집 뒤에만 계산 가능.
- **momentum 재계산**: snapshot 경로에서 `build_strong_themes`는 detail 수집 **전**에 불린다 — 3일 값을
  themes_df에 채운 뒤 **다시 빌드**해 momentum_score를 계산한다. 정렬 키는 change_pct라 상위 N·순서는 불변
  (새 시험 `test_service_snapshot_fills_3d_and_momentum`이 순서까지 단언).
- **REQ-NT3-014 description 매핑 블록 이동**: 재빌드가 매핑을 덮어쓰므로 매핑 블록(기존 109-113행)을
  stocks_df 생성·재빌드 뒤로 이동했다. 기존 줄을 지우지 않고 위치만 옮겼다(`git diff`로 확인).
- **3거래일 창 — 리더 결정(옵션 D)**: 창은 `market_trading_calendar(conn)` 결과 중 `<= base_date`인 날짜의
  마지막 4개(기준일 + 3거래일 전). 달력은 날짜별 행 수 중앙값×50% 미만인 **희소 날짜(잔존 행 하나뿐인 날 등)를
  거래일에서 뺀다** — 종목 한두 개짜리 날짜로 창을 잡으면 수익률이 어긋난다(주봉 잔여 행과 같은 종류의 위험).
  `period_returns.py`의 달력 관용구는 이미 허용목록 등록(L6·L7, 리더 승인 2026-12-02)이라 재사용으로
  새 관용구 지점이 생기지 않는다. 카드 지시의 초안(`DISTINCT Date … LIMIT 3`)은 리더 지적대로
  희소 날짜를 세고, 창도 "3거래일 전"이 아니라 2거래일 전이 되는 결함이 있었다 — 모두 바로잡음.
- **기준일(소비일)**: 대표 종목(`REFERENCE_STOCK`="삼성전자")의 마지막 날짜, `ORDER BY Date DESC LIMIT 1` —
  meta_service가 stock_meta 재구성 때 쓰는 같은 논리. 운영 DB에서 전체 최신(2026-12-02)과 동일 값 관측.
  순진한 전체 테이블 최댓값 조회(주봉 잔여 오염 위험)는 피했다(AC-SGR-005 취지).
- **기준일이 달력에 없으면 결측 + 이유 기록**: `stats["base_date_not_in_calendar"]=1`,
  3거래일 전이 없으면 `stats["window_too_short"]=1`.
- **momentum_score 재계산과 순서**: 위 재빌드 뒤에 description 매핑이 실행되도록 옮겼다(t46, 이유 주석).
- **종목 식별**: 소속 종목은 `stock_code`(itemCode), 일봉 DB `stock_prices`는 종목명(Name) 기준 키.
  `stock_meta`(code→name) 매칭을 먼저 하고, 실패하면 네이버가 준 `stock_name`으로 폴백한다.
- **결측 유지**: 유효 종목 0개면 중앙값을 만들지 않아 해당 테마는 None으로 남는다(REQ-TTF-001).
  일봉 DB 부재·조회 실패도 서비스 전체 실패로 만들지 않고 결측 유지(sqlite3.Error/OSError 폴백) —
  워크트리처럼 운영 DB가 없는 환경의 기존 서비스 시험 회귀를 막는다.
- **quick 모드(skip_details=True)**: 소속 종목이 없어 계산 불가 → 결측 유지,
  `change_pct_3d_base_date`는 None.
- **metadata additive 2필드**: `change_pct_3d_base_date`(기준일), `change_pct_3d_match`(통계 dict:
  themes_filled / codes_missing_meta / members_excluded / members_valid / base_date_not_in_calendar /
  window_too_short). 프런트 타입은 건드리지 않았다.
- **화면**: `ThemeRankingTable`은 값이 오면 그대로 표시하는 구조(`toMetricValue` 결측만 '–')라 렌더 로직 무수정,
  열 제목에 `title="소속 종목 3거래일 수익률 중앙값"` 툴팁만 추가. 새 값·새 prop 연결이 아니라 기존 값 흐름이므로
  새 화면 연결 시험은 불필요(공통 규칙 §3).
- **V1 경로(`/themes/snapshot`) 무수정**: 화면은 v2 엔드포인트를 쓴다(`api/themes.ts:73,81`) — 카드 범위 밖.

## 3. 기존 시험 수정 — 없음 (전부 유지)

- `test_naver_theme_v2_parser.py:224-230` — 파서 단계 None 단언: 새 설계에서도 파서 단계는 None이므로 유지.
- `test_naver_theme_v2_service.py::test_strong_themes_order_and_missing_3d_momentum` — quick 경로 기준:
  quick은 소속 종목이 없어 결측이 정상이므로 유지.
- `test_naver_theme_v2_routes.py::test_v2_routes_serialize_nan_as_null` — 서비스를 우회해 직접 구성한
  fixture이므로 유지.
- `tests/test_consumer_dates.py` — **수정 없이 통과**(리더 결정대로 달력을 재사용해 새 관용구 지점이 없다).
  독립 실행 출력: `.moai/state/verify/t46/final_consumer_dates.txt` — `26 passed, 1 warning in 11.15s`.

## 4. 새 시험 — `tests/test_theme_3d_returns.py` (13건)

픽스처 일봉 DB(임시 sqlite: stock_prices Name/Date/Close + stock_meta code/name) 기반:

- 홀수(3종목) 중앙값 / 짝수(4종목) 중앙값 2.5 — 평균 4.0과 다름(되돌림 RED 감지점)
- 신규 상장(2거래일만) 제외 / 전부 결측이면 medians 비어 있음(None 유지, window_too_short 기록)
- 창은 달력의 마지막 4개: 주말 부재 + 11-27 구성에서 3거래일 전 = 11-27, 수익률 150%
  (달력일 3일이면 결측, 두 거래일 전이면 66.67% — 둘 다 실패하게 설계)
- **희소 날짜 제외(리더 지시 2)**: 11-29에 잔존 행 하나(丁)를 끼우면 창의 3거래일 전이 11-27로 유지되고
  丁은 제외 — `test_sparse_dates_excluded_from_window`
- 기준일이 달력에 없으면 결측 + `base_date_not_in_calendar` 기록
- stock_meta 미매칭 → stock_name 폴백 성공 / DB mtime 불변(읽기 전용 관측) / 빈 DB(base_date None) /
  빈 stocks_df(noop)
- 서비스 수준 2건: 파서+detail fixture 목킹(네이버 네트워크 없음) + 픽스처 DB를
  `backend.services.naver_theme_v2.service.DAILY_DB_PATH`로 주입 → themes 5테마 `change_pct_3d`=2.5·
  strong momentum_score 수식 일치·metadata 기준일·통계. quick 모드 결측 유지 1건.

### RED·GREEN·되돌림 RED 관측

1. **구현 전** (모듈 부재):
```
E   ModuleNotFoundError: No module named 'backend.services.naver_theme_v2.theme_returns'
1 error in 9.96s
```
2. **계산 모듈만 구현·서비스 미연결** (행위 RED — 연결이 없으면 값이 채워지지 않음):
```
FAILED tests/test_theme_3d_returns.py::test_service_snapshot_fills_3d_and_momentum
FAILED tests/test_theme_3d_returns.py::test_service_quick_mode_keeps_3d_missing
2 failed, 9 passed in 9.98s
```
3. **연결 후**: `11 passed in 9.99s`
4. **되돌림 RED (a)** — `statistics.median` → `statistics.mean`:
```
FAILED tests/test_theme_3d_returns.py::test_median_odd_count - assert 3.00000...
FAILED tests/test_theme_3d_returns.py::test_median_even_count_differs_from_mean
2 failed, 9 passed in 9.71s
```
5. **되돌림 RED (b)** — service.py의 채우기 루프를 `pass`로 끊음:
```
FAILED tests/test_theme_3d_returns.py::test_service_snapshot_fills_3d_and_momentum
1 failed, 10 passed in 10.02s
```
6. **되돌림 RED (c) — 리더 지시: 달력 대신 DISTINCT 조회로 되돌림**
   (`.moai/state/verify/t46/red_revert_distinct.txt`):
```
FAILED tests/test_theme_3d_returns.py::test_sparse_dates_excluded_from_window
FAILED ... (test_median_odd_count, test_median_even_count_differs_from_mean, 등 8건)
8 failed, 5 passed in 9.87s
```
   희소 날짜 시험이 실패했다 — DISTINCT 조회는 11-29(잔존 행 하나)를 거래일로 세어 창의 3거래일 전이
   11-29가 되고 甲이 그 날 봉이 없어 결측 처리된다. 함께 실패한 7건은 RED-PROBE의 DISTINCT 조회가
   내림차순 리스트를 돌려준 데서(달력은 오름차순) 창 로직의 `calendar[-1] != base_date` 방어가
   조기 결측으로 빠진 것 — 창 로직 전체가 달력의 오름차순 가정 위에 있다는 뜻이며, DISTINCT로의
   되돌림이 창 계산을 완전히 깨뜨림을 함께 보여준다.
7. **복원**: `git diff`로 RED-PROBE 잔여 0건 확인 → `39 passed in 10.21s`
   (새 시험 13건 + `tests/test_consumer_dates.py` 26건 — **consumer_dates 무수정 통과**).

증거 파일: `.moai/state/verify/t46/red_revert_median_to_mean.txt`, `red_revert_wire_cut.txt`,
`red_revert_distinct.txt`, `ac005_distinct_only.txt`

## 5. 운영 DB 검증 (읽기 전용 조회만 — 캐시에는 쓰지 않음)

현재 테마 캐시 `Output/naver_theme_stock_tags.json`(2026-12-02 21:50 수집, links 6,589건)에서 소속 종목이
많은 테마 3개를 골라, **구현 함수 그대로** 운영 일봉 DB(mode=ro)에서 계산했다.
구현 함수는 태그 캐시의 정수 theme_id를 받아 계약대로 동작한다(테마명 문자열 입력은 ValueError로 거절).

**창(리더 결정 옵션 D, 기준일 + 3거래일 전 = 달력 마지막 4개)**:
- 기준일 2026-12-02 · 창: `2026-12-02, 2026-12-01, 2026-11-30, 2026-11-27`

| 테마 | 소속 | 유효 | 중앙값(초안 창: ~11-30) | 중앙값(최종 창: ~11-27) |
|---|---|---|---|---|
| 자동차부품(id=27) | 146 | 146 | -0.23% | **+1.82%** |
| 2차전지(id=64) | 143 | 142 | -0.93% | **+2.77%** |
| 지주사(id=111) | 127 | 124 | -0.19% | **+1.75%** |

- 전후 차이의 원인: 초안 창(3거래일, ~11-30)은 12-01 한 세션만 담았고, 최종 창(4거래일, ~11-27)은
  12-01·12-02 반등 두 세션을 담는다 — "3거래일 수익률"의 정의 차이가 그대로 부호 차이로 나타난다.
- meta 미매칭 4건(2차전지 1 + 지주사 3)은 stock_name 폴백으로도 회복되지 않았다(운영 DB에 해당 봉 없음).
  실패 건수는 `metadata["change_pct_3d_match"]["codes_missing_meta"]`로 응답에 남는다.
- 별도로 짠 원시 스크립트(`probe_op_db.py`)의 독립 계산(초안 창 기준)과 구현 함수의 초안 창 결과가
  중앙값·유효 수 모두 정확히 일치했다(-0.23/-0.93/-0.19, 146/142/124).

증거 파일: `opdb_impl_calc.txt`(초안 창), `opdb_example_calc.txt`(독립 대조), `opdb_impl_calc_v2.txt`(최종 창)

## 6. 회귀 기준선 vs 종료 후

| 검증 | 기준선 (b1ebe89) | 종료 후 (최종) |
|---|---|---|
| `pytest tests` | 1308 passed, 1 skipped, 95 deselected, 1 xpassed, FAILED/ERROR 0건 | **1321 passed, 1 skipped, 95 deselected, 1 xpassed — FAILED/ERROR 0건** (기준선 +13 = 새 시험 13건) |
| `pytest backend/tests` | 752 passed, 4 failed, 52 errors, 8 skipped — 기존 문제(bubble 51 + minervini 3) | **752 passed, 4 failed, 52 errors, 8 skipped — 실패 집합 baseline과 동일(diff 빈)** |
| 프런트 `npm run test` | 1072 passed, 수집 실패 1건(`e2e/preset-flow.spec.ts` — 기존 문제) | **1072 passed, 수집 실패 1건 — 기준선과 동일** |
| `tsc -p tsconfig.app.json` | 오류 0건 | **오류 0건** |
| `tsc -p tsconfig.test.json` | 오류 0건 | **오류 0건** |
| `pytest tests/test_consumer_dates.py` | (기준선 내 포함) | **26 passed — 수정 없이 통과** |

기존 실패 집합: `.moai/state/verify/t46/baseline_tests_failures.txt`(0건)·`baseline_backend_failures.txt`(56줄)
vs 종료 후 대조 — 결과는 §8.

## 7. 확인하지 못한 것 / 남은 것

- **화면 실물 렌더 미확인**: 개발 서버를 띄우지 않는 공통 규칙(§5)으로 화면 확인은 병합 뒤 리더 몫.
  테마 화면은 브라우저 localStorage 캐시를 쓰므로 새 값을 보려면 수동 갱신이 필요하다(리더 처리).
- **라이브 API 전체 경로 미호출**: 서비스 시험은 네이버 응답을 목킹한다 — 실제 응답과 fixture의 스키마 차이가
  있으면(live 전용) 이 카드에서 확인되지 않는다.
- 운영 일봉 DB의 meta 미매칭 4건의 원인(상장폐지·이름 불일치 등)은 이 카드에서 따지지 않았다.
- 첫 RED-PROBE(중앙값→평균) 시 관측에서 "test_median_odd_count - assert 3.0"은 평균(3.0)이 중앙값 기대(2.0)와
  다른 것의 관측이다.

## 8. 종료 후 결과 (재검증 완료)

```
$ pytest tests -q
1321 passed, 1 skipped, 95 deselected, 1 xpassed in 133.77s (0:02:13)

$ pytest backend/tests -q
4 failed, 752 passed, 8 skipped, 1 warning, 52 errors in 45.86s
  → 실패 집합 baseline_backend_failures.txt(56줄)와 diff = 빈 출력(동일, 모두 기존 문제)

$ npm --prefix frontend run test
Test Files  1 failed | 124 passed (125)      ← e2e/preset-flow.spec.ts 수집 실패 1건(기존 문제)
Tests       1072 passed (1072)

$ tsc --noEmit -p tsconfig.app.json   → 오류 0건
$ tsc --noEmit -p tsconfig.test.json  → 오류 0건
```

증거: `.moai/state/verify/t46/final2_tests_py.txt`·`final2_backend_tests_py.txt`·`final2_backend_failures.txt`·
`final2_front_vitest.txt`·`final2_tsc_app.txt`·`final2_tsc_test.txt`·`final_consumer_dates.txt`

