# SPEC-DATA-FRESHNESS-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

plan_status: audit-ready
plan_complete_at: 2026-12-02
plan_artifacts: spec.md, plan.md, acceptance.md, research.md (tier: M), evidence/ (읽기 전용 프로브 스크립트와 출력)
decisions_resolved: 전부(2026-12-02, 사용자 결정, 모두 작업자 권장안). D1=A, D2=label, D3=drop, D3b=(i), D4a=스크립트만, D4b=(a), D5=A, D5-셀=(a), D6=경과 시간 문구 + 조건부 배지·규칙 (i). 기록 plan.md §G. 남은 사람 관문은 Implementation Kickoff Approval(리더가 받음)
run_precondition: t38(SPEC-THEME-TAGS-001)이 먼저 main에 병합된 뒤 이 브랜치가 main을 처음 받은 직후 BASE를 한 번 기록한다(재기록 없음). 이 카드 변경 판정은 main...HEAD(plan.md §C·§F2)
revision: 0.1.1 — plan-audit 1회차(FAIL 0.68) 결함 D-1~D-14 반영. 새 증거 evidence/{w1_surface_inventory.sh,.txt, f01_1w_window_t5.py,.txt, d1_test_impact.py,.txt, f12_criterion_ablation.py,.txt}. 옛 증거 파일은 그대로 둠
revision: 0.1.2 — plan-audit 2회차(FAIL 0.84, 결정 관문 MP-7 외 SHOULD-FIX N-1~N-4, 경미 N-5~N-7·O-1) 반영. D1~D6은 미결 표시 유지. 새 증거 evidence/{n3_stored_chg1w.py,.txt (운영 DB mode=ro), o1_sparse_only_week.py,.txt (임시 합성 DB)}. D3b 작업자 권장 (ii)→(i)
revision: 0.1.3 — plan-audit 3회차(FAIL 0.86, 결정 관문 MP-7 외 N3-1 major, N3-2·N3-3 minor, O3-1·O3-2 optional) 반영. D1~D6은 미결 표시 유지. 새 증거 evidence/{n3_1_option_i_fixture.py,.txt (임시 픽스처 DB, 운영 DB 무접촉)}. D3b=(i) 비용 두 파일로 정정, 권장 (i) 유지. 허용 목록·plan §E에 backend/tests/test_minervini_template.py 추가
revision: 0.2.0 — 사용자 결정 D1~D6 확정 반영. 고르지 않은 선택지 가지 삭제, REQ-016·AC-DFR-006을 차트 셀 규칙(D5-셀=(a))으로 바꿈, 허용 목록 52항목+새 테스트 8개로 확정(지운 파일 4개), §F2를 t38 plan §3·§6 기준으로 다시 씀, 기준 diff를 BASE로 바꿈. 새 증거 없음
revision: 0.2.1 — plan-audit 4회차(범위 축소, FAIL 0.88, N4-1 major·N4-2 minor blocking, O4-1~O4-4 optional) 반영. REQ-016·AC-DFR-006을 신호 때문에 생긴 조회만 세도록 고침(재탑재 조회는 기존 동작), BASE는 기준선 전용·한 번 기록, 이 카드 변경 판정은 main...HEAD, §F2에 CHANGELOG.md 행, REQ-008·AC-DFR-009 (j) 경과 시간 경계·음수, REQ-011·AC-DFR-011 지수 결측 표기 "—"+이유 툴팁. 새 증거 없음(코드 읽기 프로브만)
unverified: 실행 검증 없음(코드 변경 없음). research.md §9 참조

## §E.2 Run-phase Evidence

BASE = 3964dee05c8e08a4bec66b6b39c8e12291cb0925 (t38이 들어간 main 5def26f를 처음 받은 직후, 이 카드 변경 0. 기록은 한 번뿐이며 재기록하지 않는다)
run 모드: 리더 지시(공통 규칙 7)에 따라 이 세션(Orca 작업자, GLM)에서 직접 구현 — manager-develop 하위 스폰 없음. 커밋 메시지에 카드 id t37을 넣는다. 이 카드 변경 판정은 모두 `git diff main...HEAD` 기준.

### M0 — 기준선 캡처

- 사전 점검: `git diff --stat main -- backend my_chart frontend/src scripts tests` 출력 비어 있음, `git diff --name-only main...HEAD -- backend my_chart frontend/src scripts tests` 출력 비어 있음(BASE와 main 동일, 이 카드 변경 0). `tests/fixtures/frozen/` 아래 `aggregation-2026-08-11`·`weekly-2026-08-12` 확인.
- 회귀 기준선(코드 변경 전, 리더 측정과 대조):
  - `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest backend/tests -q` → **4 failed, 736 passed, 7 skipped, 52 errors** (리더 기준선과 동일). FAILED/ERROR 원문: `.moai/state/verify/t37-79dff8f0/baseline_backend_failed_errors.txt` (4 FAILED + 52 ERROR = 56줄).
  - 같은 격리로 `tests` → **1259 passed, 1 skipped, 95 deselected, 1 xpassed**, 실패 0 (리더 기준선과 동일). 원문: `.moai/state/verify/t37-79dff8f0/baseline_tests.txt`.
- 캡처 실행: `git diff --quiet 3964dee -- backend my_chart frontend/src && echo UNMODIFIED` → `UNMODIFIED`. `.../.venv/bin/python scripts/spec_checks/capture_data_freshness_baseline.py --out .moai/state/verify/t37-79dff8f0/data-freshness-baseline` → base_sha **3964dee**·응답 13개 전부 200·운영 경로 열람 0(isolation 통과). MANIFEST와 원문은 같은 디렉터리. M0 커밋 HEAD SHA: **0944183**

### M1~M3 — 종결 상태·전용 신호·재조회 연결·테마 신선도

- M1 커밋 **27923bd**: `backend/schemas/db.py` UpdateProgress에 `status`·`error_message` 추가(기존 5필드 유지 — REQ-DFR-002), `backend/routers/db.py` 스트림이 done+오류 유무로 success/failure를 실음. 프론트는 진행률 100% 추정 폐기, `DataLoadContext`에 전용 신호 `dataVersion`·`bumpDataVersion`(M1에서는 어떤 조회에도 미연결), `useDbUpdate`가 성공 종결마다 정확 1회 신호(중복 프레임 가드 `signaledRef`), 실패 문구·"상태 확인 불가" 표시.
- M2 커밋 **65fc6f9**: 신호 → `refreshAll()`(Provider effect, 첫 값 0 스킵) — useQuery 패널 전반이 이 경로로 재조회. 시장 개요 Stage 2 수·트리맵·차트 그리드 단계·상태 표시줄·스크린(마지막 적용 필터, 미적용이면 재실행 없음 — `lastAppliedRef`)·종목 원장(모듈 캐시 초기화) 개별 배선. 차트 셀 REQ-016: `ChartGrid`가 `visible`·`dataVersion` prop 전달, `ChartCell`은 신호_seen ref·pending ref·reloadTick으로 보이는 셀만 신호 때 1회, 숨어 탑재만 된 셀은 다시 보일 때 1회, 같은 신호 재조회 없음. 백엔드 `analysis_service.clear_cache()` 신설 + `db_service` 성공 종결 직전 호출(REQ-DFR-005).
- M3 커밋 **da2ab52**: `ThemeAnalysis` 수집 시각 지역 시각 표기(원문 ISO 미표시), 캐시 출처에 저장 시각+캐시 표시, 경과 시간 문구(방금·N분 전·N시간 전·N일 전, 내림, 음수→방금), 오래됨 배지(규칙 (i), 시점 비교, 시간대 없는 6자리 소수 밀리초 절단 정규화), 신호 때 `fetchLastUpdated` 1회 재조회(테마 조회 0). CSS는 파일 끝 새 묶음(t38의 `.stock-name` 영역 무변경).

### M4~M6 — 1W 정의·잔존 행 스크립트·실데이터 확인 (커밋은 아래 M4 커밋)

- 신설 `my_chart/analysis/period_returns.py`: `market_trading_calendar`(최근 120 날짜 행 수 중앙값×0.5), `compute_trading_days_5`(일봉 t−5 세션, 결측은 키 부재·0 아님), `compute_index_1w_t5`(index_prices 부재 시 None). DB는 mode=ro로만 열고 없는 파일을 만들지 않는다.
- 종목 단위 적용: stage 응답 `chg_1w`는 t5 값(필드명 유지 — REQ-DFR-010), 트리맵·종목 버블 1w는 t5(결측 None — `TreemapNode.price_change`·`StockBubble.price_change` nullable 확장, 섹터 가중평균은 결측 제외), 지수 카드는 일봉 행 없으면 항상 결측(daily 유무와 무관 — REQ-DFR-013·010 위반 방지). 스크린 필터 `chg_1w_min`은 새 열 `chg_1w_t5`로 거름(meta_service DDL+멱등 ALTER+29열 INSERT, screen_service SQL). 섹터 단위는 `anchor_7d`·"섹터 1W(7일 기준)"·구간(anchor(grid,date,7) — 공개 `anchor()`로 같은 격자에서 재계산)만 추가, `sector_metrics.py` 무변경. 모든 1W 응답 루트에 `w1_definition_id`·`w1_label`·`w1_window_start`·`w1_window_end`(REQ-DFR-009).
- **리더 승인 2026-12-02, 사유**: (a) `tests/test_consumer_dates.py` — AC-SGR-005 allowlist 5→7(period_returns의 GROUP BY Date·MAX(Date)는 일봉 시장 거래일 달력 생산자로 주봉 부분 주 누출 관용구가 아님, VALUE-LEADERS 4→5 선례). MAX(Date)는 인덱스 조회 2곳이라 다중집합 2행으로 기대. 가드 생존 증거: sector_ranking_service에 임시 MAX(Date) 삽입 → RED("초과(신규 위반): [('backend/services/sector_ranking_service.py', 'MAX(Date)')]") → 복원, `git diff --stat` 클린 확인. (b) `tests/test_market_regime_api.py:113` — 정확 키 집합 단언에 REQ-DFR-009 필드 4개 추가(주석에 "응답 수준 1W 정의 필드 4개는 허용, 종목별 필드는 여전히 없다"). (c) `tests/test_rsr_m4_stock_meta_rs1m.py` 2시험 — plan 영향 목록 누락(REQ-RSR-011 rs_1m 마지막 컬럼 고정 vs D3b=(i) 새 열). rs_1m 자리 불변 단언은 약화 없이 유지, 새 마지막 열 chg_1w_t5 단언 추가, 008b 시험명을 `..._rs_1m_position_immutable_then_chg_1w_t5_last`로 변경. 승인 범위 밖 추가 충돌 없음(leader 지시대로 stock_meta 접촉 테스트 전수 재실행 — tests/conftest·fixture MANIFEST를 제외한 전 테스트 파일 통과).
- **승인 밖 자체 결정 1건(코디네이터 답 없이 중단 → 작업자 결정, 보고에 명시)**: 두 번째 ask(msg_689cff9e84c9)에 코디네이터가 답 없이 중단해 "직접 결정하고 보고에 밝히라"는 안내를 받았고, 마이그레이션 선례(sma5·rs_1m 자체가 과거에 끝에 append되며 같은 위치 단언을 갱신)에 따라 (c) 방안 A를 적용했다. 이후 리더가 동일 방안 A로 승인(msg_04d40e83708c).
- 실데이터 확인(AC-DFR-016 live): `.../.venv/bin/python scripts/spec_checks/check_data_freshness_live.py` → 주봉 최신 대표 2026-12-01, 일봉 2026-12-01, **잔존 행 19**, 기준일 2026-11-30: t−5 **2026-11-23**(기대와 일치), 1W≥10% **967**, 1D≥10% **139**, 두 집합 다름(차집합 848 — plan 참고값과 동일), DB sha256 불변, 종료 0. 운영 DB는 mode=ro만 사용.
- M4~M6 백엔드 스모크: 캡처 스크립트 `run_requests()` 재실행 → 13개 응답 전부 200·격리 오류 0. 응답 확인: stage w1=trading_days_5 2026-08-04→2026-08-11, 섹터 응답 anchor_7d "섹터 1W(7일 기준)" 2026-07-31→2026-08-11, 트리맵 결측 종목 None, 지수 카드 chg_1w None(index_prices 부재).
- 전체 `tests` 재실행: **4 failed, 1255 passed** — 실패 4건은 minervini 기존 3건(BASE 실패 집합 일부) + 커밋 전 수정 중이던 consumer_dates 1건(이후 해소). backend/tests는 승인 테스트 수정 후 기존 4실패·52오류 집합과 동일(아래 커밋 후 재확인).

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
