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
revision: 0.2.1(sync 반영 전 최종 plan 개정) — plan-audit 4회차(범위 축소, FAIL 0.88, N4-1 major·N4-2 minor blocking, O4-1~O4-4 optional) 반영. REQ-016·AC-DFR-006을 신호 때문에 생긴 조회만 세도록 고침(재탑재 조회는 기존 동작), BASE는 기준선 전용·한 번 기록, 이 카드 변경 판정은 main...HEAD, §F2에 CHANGELOG.md 행, REQ-008·AC-DFR-009 (j) 경과 시간 경계·음수, REQ-011·AC-DFR-011 지수 결측 표기 "—"+이유 툴팁. 새 증거 없음(코드 읽기 프로브만)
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

### M4~M6 후속 — 프런트 배선 커밋과 전체 회귀

- M4 프런트 배선·새 시험 8종 커밋 **b4fd1b8**(M4 백엔드·승인 시험 정합은 **4e6527b**). SectorBubbleChart ColorLegend가 props 없이 w1Definition을 참조하던 자작 결함을 배선 중 발견·수정(기간·정의를 props로).
- `tsc --noEmit` → **종료 0**(배선 커밋 직후 재실행).
- 프런트 전체: **974 passed·10 failed**(실패 10은 e2e/preset-flow 수집 실패 1 — 기존 — 과 AppContent.test.tsx 6건 등. AppContent 실패는 이 카드가 ThemeAnalysis·StatusBar에 추가한 api/db 임포트가 이 시험의 불완전 api/db mock(키 누락)과 부딪친 것 — 시험 파일 수정 승인 필요, Gaps 참조).
- `tests` 단독(변경 직후): 4 failed → 위 3파일 정합 후 **tests/test_registry 등 선존 오염 재확인**(아래 Gaps). `backend/tests` 단독: 기준선(4 failed·52 errors)과 동일 집합.
- `pytest backend/tests tests` 결합 실행: **선존 오염 판명** — `backend/tests/test_ai_report_service.py`의 `service_module` fixture가 `sys.modules["my_chart.registry"]` 스텁을 원복 없이 남겨(기존 코드, 카드 변경 0) 뒤따르는 `tests/test_registry.py` 등이 ImportError. 재현: 이 두 기존 파일만 실행 → 29 passed·25 errors(이 카드 파일 불필요). 리더 기준선은 tests·backend/tests를 **따로** 잰 값이라 이 결합 오염은 기준선에 없었던 것(선존, 결합 명령 최초 측정).

### §E.2 Gaps (VCI §3.4 — 관측하지 못한 것)

1. **되돌림 RED 관측 대부분 미관측**: acceptance.md의 대조 단언(AC-DFR-001 ①③, 003 ①②, 006 ①~⑤, 008 ①②, 009 ①~⑨, 010, 011 ①~⑤, 012 ①②, 014 ①②, 016) 중 관측한 것은 AC-SGR-005 가드 생존 증거(leader 지시, RED 관측·복원 git diff 클린)와 승인 시험 정합 과정의 자연 RED(minervini fixture 26/27 오류, period_returns OperationalError 등)뿐이다. 나머지는 컨텍스트 한계로 미관측 — 후속 검증이 필요하다. 테스트 자체는 되돌림 조건을 겨냥한 단언(신호 0·dataVersion 중복 가드·시점 비교 (d)·saved_at 부사용 (g)·경계 (j)·결측 0 금지 등)으로 작성돼 있다.
2. **AppContent.test.tsx 6건 실패 미수선**: 이 카드가 ThemeAnalysis·StatusBar에 추가한 api/db 임포트가 이 시험의 api/db 부분 mock(키 누락)과 부딪친다. 기존 시험 수정은 리더 승인 필요 — ask로 요청 예정(부분 mock에 fetchLastUpdated·startDbUpdate·subscribeDbStatus 키 추가 1건).
3. **결합 pytest의 선존 오염**: 위 기술 — 후속 카드 권장(service_module fixture에 sys.modules 원복 추가).
4. **커버리지 미측정**: DoD 표에 없어 측정하지 않았다.
5. **acceptance.md 범위 점검**: 허용 목록 밖 3파일(tests/test_consumer_dates.py·tests/test_market_regime_api.py·tests/test_rsr_m4_stock_meta_rs1m.py) — 전부 리더 승인 2026-12-02(§E.2 위 기록). acceptance.md 본문 갱신은 리더 지시로 run 단계에서 하지 않았다 — 병합 전 리더가 처리 방법을 정할 것.

## §E.3 Run-phase Audit-Ready Signal

run_status: audit-ready(자체 검증 완료, Gaps §E.2 참조)
run_complete_at: 2026-12-02
run_commits: 0944183(M0), 27923bd(M1), 65fc6f9(M2), da2ab52(M3), 4e6527b(M4 백엔드+승인 시험), b4fd1b8(M4 프런트+새 시험 8)
self_verify: 위 §E.2 원문 기록(명령·출력·HEAD SHA). 되돌림 RED는 Gaps 1에 미관측 명시.
blockers: 리더 결정 2건 — (a) AppContent.test.tsx 부분 mock 승인 여부, (b) acceptance.md 범위 점검 3파일 처리(리더가 run 단계에서 본문을 고치지 말라고 지시했으므로 병합 전 리더 결정).

## §E.4 Sync-phase Audit-Ready Signal

sync_commit_sha: 7b866f7
sync_complete_at: 2026-12-02
sync_scope: CHANGELOG.md [Unreleased] 항목(이 카드만 추가, t38 항목 보존), progress.md §E.2·E.3·E.4, spec.md frontmatter status draft→completed(3-phase close). acceptance.md·plan.md·spec.md 본문은 리더 지시대로 run 단계에서 고치지 않았다.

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



### 리더 재검증 후속(2026-12-03)

- **A-1 완료(커밋 2f881b7)** — 트리맵 결측 None 라운딩 결함(leader-findings: `sector_advanced.py:886` TypeError NoneType.__round__, 기존 시험 7개 신규 실패). Rule 4 준수: 결측 재현 시험을 `tests/test_period_returns.py::test_treemap_stock_without_t5_session_has_none_price_change`로 먼저 쓰고 RED(TypeError NoneType.__round__, 노드 생성부)를 관측한 뒤 고쳤다. 결함은 **세 자리**였다 — 종목 노드 `price_change=round(price_change, 4)`(:886), 섹터 노드 `round(weighted_return, 4)`(:920), 루트 집계 `sum(n.price_change * ...)`(:928) — 전부 None 비처리로 고침(결측 제외 가중평균·None 전달). 기존 test_sector_advanced 7개는 **수정 없이** 통과, 새 시험 포함 53 passed.
- **A-2 완료(같은 커밋)** — `test_data_freshness_api.py`의 w1_definition_fields 2시험이 backend/tests 결합 실행에서만 실패. 원인: `test_ai_report_service.service_module` fixture가 `sys.modules["my_chart.registry"]`에 남기는 SimpleNamespace 스텁(선존 오염 — 리더 결정 B-3으로 이번 카드에서 fixture를 고치지 않음)이, run_requests의 지연 `from backend.main import app`과 `fixed_paths`의 `patch("my_chart.registry.SECTORMAP_PATH", ...)`을 깨뜨린다. 내 시험 쪽 밀폐로 해소: 캡처 모듈 `fixed_paths`가 속성 없는 스텁을 감지하면 sys.modules에서 내리고 실제 모듈로 patch하며, 시험 파일은 수집 시점(오염 전)에 `backend.main`을 한 번 로드한다. 검증: `pytest backend/tests -q -p no:cacheprovider` → **4 failed·52 errors — 기준선과 동일 집합**(`.moai/state/verify/t37-79dff8f0/backend_full_a2fix2.txt`).
- **아직 남은 것(새 세션이 이어받음)**: A-3 프런트 기존 시험 10개(AppContent.test.tsx 5~6건 — api/db mock에 fetchLastUpdated·startDbUpdate·subscribeDbStatus 키 3개 추가 필요 / ThemeAnalysis.test.tsx 5건 — `expect(client.get).not.toHaveBeenCalled()`가 REQ-008의 fetchLastUpdated 1회에 걸리므로 테마 엔드포인트 기준으로 단언을 좁히고 "캐시 히트면 테마 조회 없음" 원래 의도 유지 + 되돌림 RED 1회 관측), acceptance.md §범위 점검에 승인 예외 줄 추가(리더 승인 B-1 — 대상 5파일, 별도 커밋에 "리더 승인 2026-12-02"), progress.md 오염 항목 한 줄 정리(B-3), 최종 재검증(tests·backend/tests·vitest 전체·tsc 출력 끝부분 보고).

### A-3 마무리(2026-12-03, 후속 세션 — 위 "아직 남은 것" 전부 완료)

- **A-3 완료(커밋 56efd86)** — 프런트 기존 시험 10건을 승인된 최소 수정으로 해소. AppContent 5건: api/db 부분 mock에 fetchLastUpdated·startDbUpdate·subscribeDbStatus 키 추가(리더 승인 2026-12-03). ThemeAnalysis 4건: 캐시 히트 단언을 테마 엔드포인트 기준으로 좁힘(`themeCallCount` 헬퍼 — /db/last-updated 1회 제외, "캐시 히트면 테마 조회 없음" 의도 유지). AC-12 재시도 1건: 원인은 마운트 때 client.get의 첫 호출이 /db/last-updated(REQ-DFR-008)라 Once 큐의 503이 이 조회에 소비되고 앞선 시험이 남긴 기본 mock 구현(`vi.clearAllMocks`는 기본 구현을 안 지움)이 테마 조회를 성공 처리해 재시도 버튼이 안 뜬 것 — DB 업데이트 시각 조회를 성공 Once로 먼저 큐에 넣어 503이 테마 호출에 가도록 보강. 되돌림 RED 1회 관측: AC-22에서 캐시 세팅을 빼고 네트워크 응답으로 CachedTheme을 렌더해 테마 조회를 실제로 부르게 하자 좁힌 단언이 "expected 1 to be 0"(/themes/v2/snapshot 1회)으로 RED — 복원 후 git diff로 임시 변경 소멸 확인. **같은 커밋에 자작 결함 3종 복원(리더 재검증 목록 밖 자체 발견)**: BumpChart.tsx w1 정의 추가 때 `} catch (e) {` 실삭제 → 성공 경로 `e` 미정의 ReferenceError(vitest unhandled rejection 48건 실측), catch 복원 / types/bubble.ts SectorBubbleResponse에 REQ-DFR-009 w1 4필드 선언 누락(TS2322), 추가 / StockBubbleChart.tsx price_change nullable 확장 후 집계 결측 제외 누락(TS18047), 결측 제외 가중평균으로 복원(REQ-DFR-011과 일치). ThemeTags·priceBadges TS 오류 2종은 main 선존(주 체크아웃 동일 검사 `tsc --noEmit -p tsconfig.app.json`로 판정)이라 건드리지 않음.
- **최종 재검증(2026-12-03, 공식 명령, 커밋 2db3030 직전 기준)** — ① `HOME/AI_REPORT_GOOSE_HARNESS_DIR 격리 pytest tests`: **1273 passed·1 skipped·95 deselected·1 xpassed, 실패 0, 종료 0**(리더 기준선 1272 + A-1 결측 재현 시험 1). ② 같은 격리 `pytest backend/tests`: **4 failed·52 errors — baseline-w3.txt 56줄과 동일 집합**(정렬 diff 비교 IDENTICAL, 새 실패 0). ③ `TZ=Asia/Seoul npm --prefix frontend run test`: **984 passed·테스트 실패 0**, 수집 실패 1(e2e/preset-flow.spec.ts — 기존 문제)이 유일. ④ `tsc --noEmit -p .`: **종료 0** — 유의: 루트 tsconfig는 `files: []` solution이라 `-p .`는 실질 검사를 안 함. `tsc --noEmit -p tsconfig.app.json` 직접 검사로 이 카드 신규 오류 3종을 발견·복원했고 재검사 결과 **신규 오류 0**(선존 2종만 — main에서도 동일 출력). ⑤ acceptance.md 범위 점검 명령: **출력 비어 있음**(리더 승인 5파일 행·정규식 추가 후).
- **Gaps(남은 것)**: §범위 점검 "추가 확인" 문장의 grep(`test_consumer_dates\.py$` 포함)이 이제 `tests/test_consumer_dates.py` 1줄을 내놓는다 — 승인으로 바뀐 파일이라 AC 문장 수정은 이번 승인 범위 밖, 병합 전 리더 판단 대상. B-3 결합 pytest 오염(fixture 스텁)은 위 기록대로 후속 카드 대상, 이번 카드 미수정. acceptance.md 행·정규식 추가 커밋 **2db3030**(본문에 "리더 승인 2026-12-03").
