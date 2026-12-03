# t55 — Chart Grid 패턴 조건의 Open·High·Low를 실제 값으로 계산한다

- 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t55` (브랜치 `WT-screen-ohl-columns`, main ab7fabb에서 시작)
- 공통 규칙: `.moai/state/orca-trial/common-w7-nospec.md` 전문 읽고 따름 (2026-12-03)
- 시작 전 `git rev-parse --show-toplevel` → `/Users/byunjungwon/orca/workspaces/my_chart/t55` 확인(0단계 통과)

## 0. 조사 (고치기 전 실측)

- `backend/services/screen_service.py:33-44` `_INDICATOR_COLUMN`: `Open`/`High`/`Low` 모두 `close` 매핑 확인.
  27행 주석 "Open/High/Low map to close since stock_meta uses only close for daily price" 확인.
- `backend/services/meta_service.py:23-55` `_STOCK_META_DDL`: 29열, 마지막 열 `chg_1w_t5`. open/high/low 없음 확인.
- 이전(마이그레이션) 경로: `_MINERVINI_META_COLS`(sma150, low52w, sma200_20d_ago, sma5) + `_RS_META_COLS`(rs_1m) + `_T5_META_COLS`(chg_1w_t5) → `_ensure_meta_minervini_columns`(meta_service.py:127)가 멱등 ALTER. INSERT는 위치 기반 29개 `?`.
- 일봉 `stock_prices`에는 `Open`/`High`/`Low` REAL 열 존재 확인(`my_chart/db/daily.py:65,111` DDL).
- 화이트리스트 `backend/schemas/screen.py:12` `IndicatorName` — 선택지 그대로 두므로 수정 없음.
  프런트(`PatternBuilder.tsx`, `frontend/src/types/filter.ts`)도 수정 없음.
- `stock_meta`를 `SELECT *`/위치 인덱스로 읽는 코드 조사:
  - `SELECT * FROM stock_meta`는 `tests/test_rsr_m4_stock_meta_rs1m.py:230` 하나뿐 — `sqlite3.Row`를 `dict(r)`로 바꿔 이름 키로 접근하므로 열 추가로 값 오염 없음. 다만 이 파일이 **열 목록·열 수 고정 단언**(`cols == _LEGACY_COLS + ["rs_1m","chg_1w_t5"]`, `len(info)==29`, 마지막 열 `chg_1w_t5`)을 가진다 → 허용된 범위(열 수·열 목록 고정 단언)로 새 정의로 수정.
  - 그 밖의 `FROM stock_meta` 조회는 전부 이름 기반 열 목록(`screen_service.py:194-201`, `universe.py:103`, `sector_metrics.py:206`, `sector_advanced.py:185`, 서비스·라우터 전체) → 열 append는 위치 시프트가 없어 안전. 위치 인덱스 언패킹(`screen_service.py:231-233` 16열 튜플)은 자체 SELECT의 이름 열 목록과 짝이므로 영향 없음.

## 1. 회귀 기준선 (코드 수정 전 측정)

- 리더 기준선(main ab7fabb): pytest 실패 4·오류 52(56줄, t50-fail-set.txt), vitest 1,154 통과, tsc app·test 오류 0.
  이 카드는 서버만 고치므로 프런트 기준선은 대상에서 제외(프런트 파일 미수정).
- `backend/tests` (수정 전, 직접 실행): **4 failed, 785 passed, 8 skipped, 52 errors in 74.94s**
  - 실패·오류 집합 56줄: `.moai/state/verify/t55/baseline_backend_failset.txt` (리더 t50-fail-set.txt와 동일 집합 확인 — 52 ERROR는 test_bubble_* 픽스처 오류, 4 FAILED는 test_bubble_empty_date_edge 1 + test_minervini_template TestGroupC 3)
  - minervini GroupC 3건은 선행 존재 실패(패턴 매핑과 무관, WHERE/픽스처 문제) — 종료 후 동일 집합 유지로 검증.
- `tests` (수정 전, 직접 실행): **1346 passed, 1 skipped, 95 deselected, 1 xpassed in 142.93s** — 실패 0건.
  로그: `.moai/state/verify/t55/baseline_tests.txt`. (새 시험 추가는 pytest 수집 완료 후였으므로 이 기준선에 미포함 — 정확한 '이전' 값)

## 2. 재현 시험 (RED 선관측)

- `tests/test_screen_service.py`에 `TestOHLPattern` 추가(4시험): stock_meta에 open/high/low 열을 가진 픽스처에서
  ① Close > Open → 양봉만 ② Close < High → close<high만 ③ Close > Low → close>low만 ④ 매핑 단언(Open→open 등).
- `tests/test_meta_service.py`에 `TestOHLMetaColumns` 추가(3시험):
  ① 새 DB rebuild → open/high/low 열 생성 + 최신 일봉 행(두 날짜 픽스처로 최신성 검증) 값 채움
  ② 29열(t55 이전) 레거시 stock_meta → `_ensure_meta_minervini_columns` 열 추가(멱등) + rebuild 뒤 값 채움
  ③ 일봉에 Open/High/Low 열이 아예 없는 방어 경로 → NULL 유지.
- **RED 관측 (고치기 전, 직접 실행): 7 failed in 9.74s** — 로그 `.moai/state/verify/t55/repro_red.txt`
  - `test_close_gt_open_returns_bullish_only`: `양봉(000001)만 나와야 한다: []` — **0건 재현**(운영 버그 그대로: Open이 close에 매핑되어 close>close는 항상 거짓)
  - `test_close_lt_high...`/`test_close_gt_low...`: 같은 사유로 0건
  - `test_ohl_map_to_actual_columns`: `assert 'close' == 'open'`
  - meta 3건: `assert ['sma5', 'rs_1m', 'chg_1w_t5'] == ['open', 'high', 'low']` — 열 부재 재현

## 2a. 운영 DB 사전 관측 (읽기 전용 mode=ro, 수정 전)

- `/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db` (533MB, 2026-12-03 17:00 갱신):
  - 최신 일봉 날짜 = **2026-12-03**, 그날 stock_prices 행 = 2,537건
  - 직접 조회 `Close > Open` = **1,870건**, Open NULL = 0건
  - stock_meta = 29열(open/high/low 없음), 2,537행(일봉 최신일 행 수와 동일 — 등록부가 일봉 종목 전부를 커버)
  - 이후 복사본에서의 실측 비교 기준값으로 쓴다.

## 3. 구현

- `backend/services/meta_service.py`
  - `_STOCK_META_DDL`: 맨 끝에 `open REAL, high REAL, low REAL` 추가(29열 → 32열, 기존 열 순서 불변)
  - `_OHL_META_COLS = ("open", "high", "low")` 신설 → `_ensure_meta_minervini_columns` 루프에 추가(멱등 ALTER, 레거시 29열 DB 자동 이전)
  - 일봉 SELECT 두 분기 모두 맨 끝에 `, Open, High, Low` append(`has_ohl_price_cols` 가드 — 레거시 일봉 DB는 NULL). 기존 인덱스(d[0..11]) 보존, OHL은 `d[-3:]`로 읽음
  - INSERT 튜플 30~32번째로 `open_px/high_px/low_px` append. 자리표시자를 리터럴 `?` 나열에서 `len(rows_to_insert[0])` 유도로 바꿈 — 리터럴 카운트는 본 카드에서 실제로 틀렸던(36 vs 32) 오류원이며, 튜플 길이 유도는 이 오류류를 원천 제거한다
- `backend/services/screen_service.py`: `_INDICATOR_COLUMN`의 Open/High/Low를 `open`/`high`/`low`로, 27행 주석을 사실에 맞게 수정. @MX:ANCHOR 계약 주석은 유지(여전히 유효). `test_indicator_column_map_covers_all_whitelist_values` 계속 통과 확인
- `stock_meta` 위치 읽기 전수 재확인: **INSERT INTO stock_meta는 meta_service 한 곳뿐**. minervini rebuild 시험(backend/tests)은 열 존재 검사라 무영향

## 4. GREEN + 되돌림 RED

- **GREEN (직접 실행): `tests/test_screen_service.py tests/test_meta_service.py` → 54 passed in 9.74s**
- **되돌림 RED ① (매핑 한 줄 Open→close 복원): TestOHLPattern 2 failed** — `test_close_gt_open_returns_bullish_only`(0건 재현), `test_ohl_map_to_actual_columns`('close'=='open'). 복원 후 54 passed 복귀
- **되돌림 RED ② (채움 줄을 None 고정): TestOHLMetaColumns 2 failed** — `test_rebuild_creates_ohl_columns_filled_from_latest_daily_row`, `test_legacy_stock_meta_without_ohl_gets_columns_added_and_filled`(값 NULL). NULL 방어 시험 1건은 예상대로 통과. 복원 후 54 passed 복귀
- 복원은 역방향 Edit로 수행(매핑 ①은 git checkout이 파일 전체를 되돌려 수정을 재적용한 전례 있음 — 최종 diff로 정상 확인). `git diff --stat` = 의도한 4파일만

## 5. 실측 (운영 일봉 DB 복사본, 소스는 읽기 전용)

- 복사: sqlite backup API로 일관성 스냅숏 → `.moai/state/verify/t55/daily_copy.db`(533MB)·`weekly_copy.db`(390MB). 원본·복사본 바이트 동일. **네트워크 호출 없음 확인**(섹터 등록부는 워크트리 Input/sectormap-original.xlsx 로컬 로드, trading_days_5 산출은 일봉 DB 내부 조회)
- 이전+메타 생성 실행(워크트리 코드): **29열 → 32열**, tail-3 = open/high/low, **앞 29열 순서 불변**, 2,537종목 삽입
- 비교 (최신 거래일 2026-12-03):

  | 항목 | 값 |
  |---|---|
  | stock_meta `close > open` | **1,870** |
  | stock_prices 직접 조회 `Close > Open`(같은 이름 집합) | **1,870** |
  | stock_prices 직접 조회 `Close > Open`(전체) | **1,870** |
  | stock_meta `close < open` | 515 |
  | stock_meta OHL NULL | 0 |

  - **정확히 일치.** 표본 5종목(3S, AJ네트웍스, AK홀딩스, APS, AP시스템)의 meta open/high/low/close가 stock_prices 최신일 값과 전부 동일. 증거: `.moai/state/verify/t55/real_measurement.txt`
- 참고: 실측 실행에 "Input/basic_data.xlsx 파일 없음 — 시가총액 미반영" 경고 — 워크트리에 basic_data.xlsx가 없어서이며(시가총액만 NULL, OHL 비교와 무관). 메인 레포에서 실행하면 해당 없음
- 복사본은 실측 후 삭제(verify 디렉터는 git 무시 영역)

## 6. 운영 DB 반영 경로 (병합 뒤 리더 실행용)

- **열 추가가 일어나는 시점**: 서버 시작 시가 아니라 **다음 DB 업데이트 실행 중**(`POST /api/db/update` → `db_service._run_update` Phase 4 → `rebuild_stock_meta` → `_rebuild` 선두의 `_ensure_meta_minervini_columns`가 멱등 ALTER). 서버 시작에는 stock_meta 재구축이 없음(backend/main.py 확인)
- **값이 채워지는 시점**: 같은 rebuild 안에서 — ALTER 직후 전 행 DELETE + 재삽입이라 최신 일봉 Open·High·Low가 즉시 채워진다(열만 있고 값이 빈 부분 상태 없음)
- **NULL일 때**: 일봉 DB에 Open/High/Low 열이 아예 없는 경우(극히 오래된 일봉 DB)만 NULL — 패턴 조건에서 NULL 비교는 거짓이라 해당 종목은 제외. 실측 NULL 0건
- **열이 없는 동안(병합 직후 ~ 다음 DB 업데이트/수동 재구축 전)**: 패턴 조건이 Open/High/Low를 참조하면 `sqlite3.OperationalError: no such column: open` → 스크린 API **503**(`backend/routers/screen.py:28-30`; scratch DB 관측). Close/SMA 계열 조건과 나머지 화면은 영향 없음
- **리더가 병합 뒤 실행할 명령** (백업 먼저, 네트워크 불필요 — 섹터 등록부·시가총액 모두 로컬 파일):

```bash
cd /Users/byunjungwon/Dev/my-project-01/my_chart
cp Output/stock_data_daily.db Output/stock_data_daily.db.bak-$(date +%Y%m%d-%H%M)
/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -c "
from backend.services.meta_service import rebuild_stock_meta
rebuild_stock_meta('Output/stock_data_daily.db', 'Output/stock_data_weekly.db')
"
```

- 주의: **반드시 메인 레포에서 병합된 코드로 실행**한다. meta_service가 `Input/basic_data.xlsx`를 자기 파일 위치 기준(`Path(__file__).parents[2]/Input`)으로 읽는데, 워크트리에서 실행하면 basic_data.xlsx가 없어 시가총액이 전부 NULL로 재구축된다. 메인 레포의 병합된 코드는 메인 레포의 Input을 읽으므로 정상
- 서버가 떠 있어도 이 재구축은 `POST /api/db/update`가 쓰는 것과 같은 파일이며 재구축 자체는 수 초 만에 끝난다. 업데이트 진행 중(409 응답 상황)에는 겹치지 않게끔 실행 전 확인 권장

## 7. 허용된 기존 시험 수정 목록

- `tests/test_rsr_m4_stock_meta_rs1m.py::test_ac_rsr_008_legacy_stock_meta_gets_rs_1m_appended` — 열 목록 고정 단언을 `+ ["open", "high", "low"]`로 (허용 범주: 열 목록 고정 단언)
- `tests/test_rsr_m4_stock_meta_rs1m.py::test_ac_rsr_008b_new_db_rs_1m_position_immutable_then_chg_1w_t5_last` — "마지막 열=chg_1w_t5, 29열" 단언을 "chg_1w_t5 cid 28 + 맨 끝 3열 open/high/low, 32열"로, 테스트명도 `..._then_chg_1w_t5_then_ohl_last`로 (허용 범주: 열 수·열 목록 고정 단언). 수정 후 단독 실행 3 passed
- 이 두 건 외 **기존 시험은 하나도 고치지 않았다**(약화·삭제 없음)

## 8. 종료 후 회귀

- `tests` (직접 실행): **1353 passed, 1 skipped, 95 deselected, 1 xpassed in 140.40s — 실패 0건**
  - 기준선 1346 passed + 신규 시험 7건(TestOHLPattern 4 + TestOHLMetaColumns 3) = 1353로 정확히 증가. 기존 실패 0건 유지
  - 로그: `.moai/state/verify/t55/final_tests.txt`
- `backend/tests` (직접 실행): **4 failed, 785 passed, 8 skipped, 52 errors in 74.42s**
  - 실패·오류 집합이 기준선과 **완전히 동일**(`diff baseline_backend_failset.txt final_backend_failset.txt` → 빈 출력, "FAIL SET IDENTICAL"). 선행 존재 실패만 유지, 신규 실패 0건
  - 로그: `.moai/state/verify/t55/final_backend_tests.txt`, 비교 파일: `baseline_backend_failset.txt` vs `final_backend_failset.txt`
- 프런트는 미수정(이 카드는 서버만) — vitest/tsc 기준선 대상 아님
- 임시 파일 정리: 운영 DB 복사본 2건(daily_copy.db·weekly_copy.db) 실측 후 삭제, 임시 HOME/AI_REPORT_GOOSE_HARNESS_DIR은 OS 임시 영역의 익명 mktemp 디렉터

## 9. 확인하지 못한 것 (미관측)

- 실제 서버 기동 후 화면(스크린 탭)에서 "Close > Open" 조건 동작 — 공통 규칙 5항(개발 서버 금지)으로 미관측. 병합 뒤 리더가 화면 확인 대상
- 운영 DB에 대한 실제 ALTER 실행 — 금지 사항(운영 DB 쓰기 금지)으로 미실행. 위 6절 절차대로 리더가 실행
- `backend/tests/test_stage_30w_api.py` 등이 갖는 테스트 로컬 `_STOCK_META_DDL` 픽스처(독자 DDL)는 변경 코드와 무관해 실행만으로 검증(전부 통과)
- pre-commit 훅은 커밋 시 통과 여부로만 관측한다(아래 커밋 기록)
