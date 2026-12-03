# t45 — 베이스 후보 5일 평균 거래대금 하한 10억 (progress)

- 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t45` (브랜치 `WT-base-tv-floor`, main b1ebe89에서 시작)
- 근거: 계획 문서 §3 (`/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/reports/aside-review-2026-12-03-plan.md`) + 카드 지시 + 공통 규칙 `common-w6-nospec.md`
- 사용자 결정(2026-12-03): 베이스 후보 판정에 5일 평균 거래대금 하한 **10억**. 무너진 옛 주도주 하한(`TvThresholds.leader_floor` = 50억)과 **별도 상수** `BASE_TV_FLOOR`.

## 0. 코드 확인 (고치기 전 실제 코드 재읽기)

- `my_chart/analysis/weak_base.py:154-179` — `judge_base_candidate(drawdown, slope, box, rs3m)` 4인자, 대금 조건 없음. 결측 우선순위: 낙폭→기울기→박스→RS3M. `judge_collapsed_leader`(128-151)는 대금 결측 시 `(None, REASON_MISSING_AVG_TV)`(= "missing_avg_tv") 처리 — 이 관례를 따른다.
- `my_chart/analysis/trading_value_metrics.py:52` — `leader_floor: float = 50.0` (억 단위). `avg_tv_5d`도 억 단위(같은 모듈 `_mean_volume_metric`, 일봉 `VolumeWon` 억원 원천). 12-02 후보 3종의 값: 더블유게임즈 23.81, 웹젠 7.72, 윈하이텍 0.32(억) — 리더 조사와 일치하는 단위.
- `backend/services/stage_service.py:574-577` — 호출부. `avg_tv = stock.avg_tv_5d.value` 가 이미 계산돼 있고(574행, `_apply_tv_fields` 가 채움 — 무너진 옛 주도주와 같은 출처), 무너진 판정에 그대로 넘긴다(576행).
- 상수 이름 관례: 모듈 내 임계값 상수는 전부 대문자 스네이크(`DRAWDOWN_MAX_PCT`, `RS3M_CHANGE_MIN` 등), `>=` 조건은 `_MIN` 접미사지만 `leader_floor` 선례처럼 "floor"가 하한을 이미 뜻하므로 카드 예시대로 `BASE_TV_FLOOR = 10.0` 로 정한다. 응답 키는 `base_tv_floor`.
- `weak_base_thresholds()`(67-78행) — 6개 상수 + `leader_floor` 복사. 새 키 `base_tv_floor` 를 하나 추가한다(기존 키 그대로).
- 화면: `frontend/src/components/StockExplorer/WeakBaseListBar.tsx:21` — 베이스 후보 칩 title 에 판정 조건 4개가 나열돼 있다("52주 고점 대비 −20% 이하, 30주선 평평, 13주 박스 폭 ≤ 30%, RS3M 변화 ≥ +5"). → 대금 하한을 덧붙인다.
  - 반면 `StockTable.tsx:235-246` 의 열 툴팁은 각 근거 열 하나의 정의만 담는다(낙폭 열 툴팁 = "52주 고점 대비 낙폭 −20% 이하" 같은 식). 판정 조건의 나열이 아니므로 건드리지 않는다. 5일 대금은 기존 `avg_tv_5d` 열 재사용이라 새 열도 없다.
- 공유 파일 규칙 확인: `backend/services/stage_service.py` 577행 1곳을 고친다 — 카드 지시("호출부에서 종목의 5일 평균 대금을 넘긴다")가 요구하는 최소 변경이라 기존 줄 수정이 꼭 필요하다. 이유를 여기에 적는다. `backend/schemas/stage.py` 의 `weak_base_thresholds: dict[str, float]` 는 float 키 추가라 스키마 변경 불필요(주석의 임계값 나열은 이전 상태로 남는다 — 공유 파일 추가만 규칙).

## 1. 환경

- venv: `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python` (3.13.11)
- frontend: `npm ci` 완료 (exit 0)

## 2. 회귀 기준선 (코드 수정 전)

- frontend `npm run test`: **시험 1,072개 통과 / 실패 0**, 파일 124 통과 + 수집 실패 1 (공통 규칙 §2 가 예고한 `e2e/preset-flow.spec.ts` 기존 문제)
- tsc: `tsconfig.app.json` 오류 0, `tsconfig.test.json` 오류 0
- backend/tests: 752 passed, 4 failed, 8 skipped, 52 errors — 기존 실패·오류 집합(전부 기존 문제, 이 카드와 무관):
  - FAILED 4건 + ERROR 52건의 전체 목록: `.moai/state/verify/t45/baseline-backend.log`
- tests: **1,308 passed, 1 skipped, 95 deselected, 1 xpassed, 실패 0**

## 3. 구현 내용

- `my_chart/analysis/weak_base.py`
  - 새 상수 `BASE_TV_FLOOR = 10.0` (억 단위, `>=` 경계 포함 — 무너진 옛 주도주 `leader_floor` 관례와 같다). `leader_floor`(50억)와 별도 상수로 두었다.
  - `judge_base_candidate`에 5번째 인자 `avg_tv_5d` 추가. 결측이면 `(None, REASON_MISSING_AVG_TV)`("missing_avg_tv") — 무너진 옛 주도주와 같은 결측 처리. 결측 우선순위는 대금이 마지막(낙폭→기울기→박스→RS3M→대금).
  - `weak_base_thresholds()`에 키 `base_tv_floor` 하나 추가(기존 키 그대로).
- `backend/services/stage_service.py:577` — `judge_base_candidate(dd, slope, box, rs3m, avg_tv)`. **공유 파일 기존 줄 1곳 수정이 꼭 필요했다**: 카드 지시("호출부에서 5일 평균 대금을 넘긴다")의 본체이며, `avg_tv`는 574행의 무너진 판정과 같은 출처(`stock.avg_tv_5d.value`, `_apply_tv_fields` 가 채움)를 그대로 쓴다.
- `frontend/src/components/StockExplorer/WeakBaseListBar.tsx` — 베이스 후보 칩 title(판정 조건 나열) 끝에 `, 5일 평균 거래대금 ≥ 10억` 을 덧붙인다. 값은 메타 `base_tv_floor` 로만 안다(하드코딩 금지 관례). 키가 없는 이전 응답에서는 대금 조건을 아예 붙이지 않는다(undefined 노출 방지).
- 화면 확인 결과(카드 지시 요구): 판정 조건이 나열된 곳은 베이스 칩 title 하나뿐이었다. `StockTable.tsx:235-246` 의 열 툴팁들은 각 근거 열 하나의 정의만 담는다(예: 박스 열 툴팁 = "13주 박스 폭 30% 이내") — 판정 조건의 나열이 아니므로 건드리지 않았다. 5일 대금은 기존 `avg_tv_5d` 열을 재사용하므로 새 열도 없다.

## 4. 시험

새 시험(`tests/test_weak_base_engine.py`):
- `test_t45_base_tv_floor_boundary_and_missing` — 9.9억→False, 10억→True(경계 포함), 대금 결측→`(None, missing_avg_tv)`, 결측 우선순위(앞 조건 결측이 먼저).
- `test_t45_base_tv_floor_reversal_guard` — 대조 단언(조건이 빠지면 9.9억이 True로 뒤집힌다).

기존 시험 최소 수정(카드가 허용한 범위만):
- `tests/test_weak_base_engine.py` — `judge_base_candidate` 직접 호출 11곳에 5번째 인자 `20.0`(하한 위 값) 추가. 단언은 하나도 바꾸지 않았다. 임계값 딕셔너리 단언에 키 1줄 추가.
- `backend/tests/test_weak_base_api.py` — 임계값 딕셔너리 단언에 키 1줄 추가(`"base_tv_floor": 10.0`).
- `frontend/.../StockExplorerWeakBase.test.tsx` — THRESHOLDS 픽스처에 `base_tv_floor: 10` 1줄 추가 + 부모(StockExplorer) 렌더 시험 2건 추가(메타값이 칩 설명에 반영된다 / 키가 없으면 붙이지 않는다).

되돌림 RED 관측:
- `and float(avg_tv_5d) >= BASE_TV_FLOOR` 한 줄을 실제로 빼고 새 시험 2건을 돌림 → **2 failed** (9.9억 케이스가 True로 뒤집힘). 출력: `.moai/state/verify/t45/revert-red.log`
- 줄 복원 후 같은 시험 2건 → **2 passed**. `git diff` 로 원상태 확인(복원 후 diff stat이 구현 상태와 일치).

## 5. 종료 후 회귀 (기준선과 비교)

- tests: **1,310 passed** (기준선 1,308 + 새 시험 2), 1 skipped, 95 deselected, 1 xpassed, **실패 0** — 기준선과 같거나 개선.
- backend/tests: **752 passed, 4 failed, 52 errors** — 실패·오류 집합이 기준선과 **완전히 같다**(정렬 비교 diff 없음, `after-set.txt` vs `base-set.txt`).
- frontend vitest: **1,074 passed** (기준선 1,072 + 새 시험 2), 실패 0, 수집 실패 1건(`e2e/preset-flow.spec.ts` — 기준선과 같은 기존 문제).
- tsc: app 0 오류, test 0 오류 — 기준선과 같다.
- 증거 로그: `.moai/state/verify/t45/{baseline-backend.log, after-tests.log, after-backend.log, after-frontend.log, revert-red.log, prod-db-1202.log}`

## 6. 운영 DB 읽기 전용 측정 (12-02 기준)

- 방법: 운영 DB(`Output/stock_data_weekly.db` 373MB·`stock_data_daily.db` 508MB)를 sqlite3 backup API(읽기 전용 연결 `mode=ro`)로 임시 사본을 만들고, 사본에서 2026-12-02 이후 행을 삭제해 "12-02 기준" 파이프라인 상태를 재현한 뒤 `get_stage_overview(market="all")` 실제 경로로 계산했다. 운영 DB 자체는 한 번도 쓰지 않았다(읽기 전용 연결만).
- 결과: `as_of_date = 2026-12-02`, `base_candidate true = 1 / false = 2344 / null = 170`. 유일한 후보는 **더블유게임즈(avg_tv_5d = 23.81억)**. 응답 메타 `weak_base_thresholds`에 `base_tv_floor: 10.0` 실림 확인.
- 카드 지시의 예상(후보 1개 = 더블유게임즈; 웹젠 7.72억·윈하이텍 0.32억 미달 제외)과 **일치**한다. 사본 잘라내기가 0행인 이유: 운영 주간 DB의 최신 격자 날짜가 이미 2026-12-02라서 그대로 12-02 기준이 됐다(12-03 오전 4시 갱신분이 격자에는 12-02까지만 반영).

## 7. 확인하지 못한 것 / 남은 것

- 화면 렌더는 개발 서버를 띄우지 못하므로(공통 규칙 §5) 브라우저 실물 확인은 하지 않았다 — 칩 툴팁은 부모 렌더 시험(StockExplorer)과 jsdom title 단언으로만 검증했다. 병합 뒤 리더 화면 확인 대상.
- `backend/schemas/stage.py`의 `weak_base_thresholds` 주석에 임계값 나열("85·60·−20·30·5·섹터 방향 경계 1.0 + leader_floor 복사")는 이전 상태로 남는다 — 공유 파일 추가만 규칙을 지켰다(스키마 자체는 `dict[str, float]`라 변경 불필요).
- `tests/test_weak_base_engine.py`의 기존 주석 "임계값 상수는 여섯 개뿐이다"도 키 추가만 하고 그대로 뒀다(기존 줄 무변경 규칙).
- merged-chip UI(다른 화면)나 StockTable 열 툴팁에는 대금 하한을 붙이지 않았다 — 위 3절의 확인 근거대로다.

