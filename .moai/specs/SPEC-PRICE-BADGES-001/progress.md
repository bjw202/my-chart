# SPEC-PRICE-BADGES-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

plan_status: audit-ready
plan_complete_at: 2026-12-02
plan_artifacts: spec.md, plan.md, acceptance.md, research.md (tier: M)
decisions_resolved: D1~D8 2026-12-02 확정(전부 작업자 권장안, plan.md §G). 남은 사람 관문은 Implementation Kickoff Approval(리더가 받음)
unverified: 실행 검증 없음(코드 변경 없음). research.md §9 참조

## §E.2 Run-phase Evidence

- 실행 주체: Orca 카드 t36 GLM 작업자 세션(워크트리 `WT-price-badges`). 카드 지시 rule 7에 따라 **하위 에이전트 없이 이 세션에서 직접 구현**했다(GLM 하위 컨텍스트 사망 전례 회피). 커밋은 명시 경로로만 스테이징했다.
- 명령 표기: worktree에 `.venv`가 없어 acceptance.md §머리글 규칙대로 주 체크아웃 절대 경로 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`을 썼다. pytest는 워크트리 루트에서 `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리해 한 번의 호출로 돌렸다(실제 `~/.goose-harness` 미접촉).
- 증거 경로: `.moai/state/verify/d73bae9c-a6bb-48e3-9dcc-b7279ec08b98/`(기준선·live 원문·회귀 원문 포함).

### M0 — 변경 전 기준선 캡처 (AC-PBG-002, HARD 선행)

- 캡처 직전 상태 기록:
  - `git rev-parse HEAD` → `75694e5f6cd924dab9e0c22d0a0e790236644d68`
  - `git diff --quiet 2e4e550 -- backend/services/stage_service.py backend/schemas/stage.py my_chart/analysis/stage_classifier.py && echo UNMODIFIED` → `UNMODIFIED`
- 스크립트 추가 커밋: `a5b10f3`(scripts/spec_checks/capture_price_badges_baseline.py 단독)
- 캡처 실행: `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python scripts/spec_checks/capture_price_badges_baseline.py --out .moai/state/verify/d73bae9c-a6bb-48e3-9dcc-b7279ec08b98/price-badges-baseline` → 종료 0
  ```
  base_sha: a5b10f331b3280afcf34166ba95e265b9f10d458
    200  stage-overview-all.json
    200  stage-overview-kosdaq.json
    200  stage-overview-kospi.json
    MANIFEST.json
    sha256 registry.xlsx: f2266584596f0f9768ad90aeaf8452aeb6f6cd16146ef832d43c7717a4351a98
    sha256 daily.db: 2ed65078be96dcad44f2cebd36b62e8f5ff9aa2e4b5babd9cd9568e8964b3692
    sha256 weekly.db: f89f027ab7ca748d380968abb83f83e7407951c13673e7ccf363e8cb0b2b4002
  ```
  격리 오류 0건(운영 DB·섹터맵 미접촉 단언 통과).

### 회귀 기준선 (코드 변경 전, 리더 공통 규칙 2)

- `pytest tests -q` → `1197 passed, 1 skipped, 95 deselected, 1 xpassed` — FAILED/ERROR 0건 (baseline_tests.txt)
- `pytest backend/tests -q` → `4 failed, 724 passed, 6 skipped, 58 errors` — FAILED/ERROR 62행을 baseline_backend_failures.txt로 저장. 리더 예고(실패 4·오류 58)와 일치. 원인은 t34 때 확인된 `test_ai_report_service.py` registry 스텁 누수 등 기존 결함.

### AC 실행 결과

| AC | 명령 | 결과 |
|----|------|------|
| 001 | `pytest backend/tests/test_price_badges_api.py -q -k "stage_basis"` | PASS — 근거 close 120·sma10 110·sma40 100·기울기 25.0(저장 열 0.25×100)·이격 9.09/20.0. 저장 열만 0.10으로 바꾸면 10.0으로 따라감(대조 관측) |
| 002 | `PBG_BASELINE_DIR=… pytest backend/tests/test_price_badges_api.py -q -rs -k "existing_fields_unchanged"` | PASS — **건너뜀 0, 통과 1**. 3건 응답을 PBG 새 키 제거 후 기준선과 비교, 동일. stage 값을 바꾼 되돌림에서 RED 관측 |
| 003 | `pytest tests/test_price_badges.py -q -k "sma30_position"` | PASS — above/equal/below 3상태(105/100/95), 같음 보존. `>`→`>=` 되돌림 RED |
| 004 | `pytest tests/test_price_badges.py -q -k "sma30_slope_state"` | PASS — ±1% 경계 포함(101→rising, 99→falling, 100.99/99.01/100→flat). `>=`→`>` 되돌림 RED |
| 005 | 픽스처 `pytest tests/test_price_badges.py -q -k "four_bar_offset"` / 실데이터 `python scripts/spec_checks/check_price_badges_live.py offset --weekly …/stock_data_weekly.db` | 픽스처 PASS(부분 주·완성 주 모두 저장 SMA40_Trend_1M과 오차 0, 일수 anchor(28)와 다름을 격자에서 관측) / 실데이터 `PBG_LIVE offset n=2513 max_abs_diff=0.00e+00 PASS` 종료 0. 4칸→5칸 되돌림 RED(3 test) |
| 006 | `npm --prefix frontend run test -- StockTablePriceBadges ChartCellPriceBadge` | PASS — Stage 배지 `S2`·클래스 불변, 30주 성분은 별도("30주"·"하락") 반달 |
| 007 | `pytest tests/test_price_badges.py -q -k "missing"` + API `-k weekly_sma30_unavailable` | PASS — (가) insufficient_history·(나) missing_4bar_value·(다) missing_reference_bar·(라) weekly_sma30_unavailable, 이유 4종 집합 크기 4. 결측을 보합으로 채운 되돌림 RED. 동결 픽스처(SMA30 열 없음) 응답 200 + 전 종목 weekly_sma30_unavailable |
| 008 | `pytest tests/test_price_badges.py -q -k "from_sma50"` | PASS — A 81.78(% 그대로), B daily_row_missing, C from_sma50_null, 경로 없음 daily_db_unavailable. ×100 되돌림 RED(8178 관측) |
| 009 | `pytest tests/test_price_badges.py -q -k "deviation or chg3m"` | PASS — 이격 30.0, chg_3m은 응답 기존 값(55.12) 재사용. 0 분모는 결측(예외 없음) |
| 010 | `pytest tests/test_price_badges.py -q -k "level"` | PASS — (30,0,0)연장·(29.99,0,0)없음·(30,15,0)과열·(30,15,50)과열·(결측,15,결측)연장(1/3)·전 결측 단계 결측(0/3). `>=`→`>` 되돌림 RED(5 test), 연장을 "하나 이상"으로 되돌림 RED |
| 011 | 백엔드 `-k threshold_meta` / 프런트 StockTablePriceBadges | PASS — 메타 반영(30/15/50), 상수 변경 시 메타·경계 따라감. 프런트 title 문구가 메타를 따르며 자체 상수 되돌림 RED |
| 012 | `npm run test -- StockTablePriceBadges` (stockTableColumns 수정 없음) | PASS — 연장·과열 배지, 없음 배지 없음, 결측 "—"+이유, 접기 단계 3에서 Stage 칸·배지 유지, 5일대금 접힘 요약(기존 동작) 불변 |
| 013 | `npm run test -- ChartCellPriceBadge ChartCellRsBadge ChartGrid` | PASS — 배지 있으면 stage-badge 옆 연장·과열+30주 표지(30↑/30=/30↓), 기존 머리글 요소 전부 유지, 없으면 pbg 요소 0건. **fetchStageOverview mount당 1회**(셀 4개 렌더에도 1회 — 대조 단언) |
| 014 | API `-k "exception_isolated or query_count"` | PASS — 계산 예외 시 200·기존 필드 유지·전 필드 calc_unavailable·경고 로그. 종목 5개/50개 픽스처 모두 주봉 2·일봉 1(동일 상수). except 제거 되돌림 RED(500) |
| 015 | `pytest tests/test_response_contract.py backend/tests/test_stage_service.py tests/test_stage_classifier.py tests/test_consumer_dates.py -q` | PASS — 57 passed. 날짜 관용구 가드 통과(새 조회는 `WHERE Date = ?`만 사용 — **tests/test_consumer_dates.py 수정 불필요**, 조건부 승인 요청 없음). 기존 테스트 파일 수정 0건 |
| 016 | `python scripts/spec_checks/check_price_badges_live.py badges --weekly … --daily …` | PASS 종료 0 — 아래 원문 |

- AC-PBG-016 실데이터 원문(`pbg_live_badges.txt`, 종료 코드 0; 운영 DB는 `file:…?mode=ro`로만 열고 (라)는 임시 복사본에서 서비스 응답 생성):
  ```
  PBG_LIVE from_sma50 sample=썸에이지 stored=177.30 recomputed=177.30 PASS
  PBG_LIVE level_sum extended=90 overheated=48 none=2393 missing=6 total=2537 PASS
  PBG_LIVE position_sum above=489 equal=68 below=1969 missing=11 total=2537 PASS
  PBG_LIVE range flagged_share=0.0544 PASS
  PBG_LIVE stage_dist response=(43, 349, 42, 2081) direct=(43, 349, 42, 2081) PASS
  ```
  plan §G의 파생값(연장 90=138−48, 과열 48, 단계 결측 6, 해당 없음 2,393, 합 2,537)과 정확히 일치. plan §G가 "직접 관측 아님"으로 적어둔 90·53 중 연장 90은 이제 직접 관측됐다. (가) 표본은 썸에이지(저장값 최대 종목)다.
- 실데이터 DB 상태는 세션 기준일(2026-12-02)이며 plan 작성 시(2026-12-01)와 position 합계 구성이 일부 다르다(above 489·equal 68·below 1969·missing 11 — plan §4의 comparable 2,515 기준 표와 분모 정의가 다른 것). 판정은 불변식·범위 방식이라 무관하다.

### 되돌림 RED 관측 원문 (대조 단언 — 9건 전부 관측)

| AC | 되돌림 내용 | RED 출력 |
|----|------------|----------|
| 001 | 근거 기울기를 저장열 대신 재계산 흉내(55.0)로 | `FAILED backend/tests/test_price_badges_api.py::test_stage_basis_ac001` |
| 002 | stage 값 하나를 `(stage % 4)+1`로 변경 | `FAILED backend/tests/test_price_badges_api.py::test_existing_fields_unchanged` (PBG_BASELINE_DIR 실행) |
| 003 | 위 판정 `>`→`>=` | `FAILED tests/test_price_badges.py::test_sma30_position_three_states[100.0-100.0-equal-0.0]` + `::test_sma30_position_reversal_guard_gt_to_gte` (2 failed) |
| 004 | 상승 경계 `>=`→`>` | `FAILED tests/test_price_badges.py::test_sma30_slope_state_boundary[100.0-101.0-rising-1.0]` |
| 005 | 4칸→5칸 | `FAILED ::test_four_bar_offset_reversal_guard_five_bar` 외 3 failed |
| 007 | (가) 결측을 보합으로 채움 | `FAILED ::test_missing_cases_distinct_reasons` |
| 008 | FromSMA50 ×100 | `FAILED ::test_from_sma50_paths - assert 8178.0 == 8…` |
| 010 | 도달 판정 `>=`→`>` | `FAILED ::test_overheat_level_reversal_guards` 외 5 failed |
| 011 | 프런트 title을 자체 상수 30으로 | `Tests 1 failed │ 5 passed (6)` (StockTablePriceBadges 메타 따름 테스트) |
| 014 | except 재던지기(격리 제거) | `FAILED backend/tests/test_price_badges_api.py::test_exception_isolated_ac014` |

모든 되돌림은 임시 편집 후 `git checkout -- <파일>`로 복원했고, 복원 후 `git status`에 코드 파일 변경이 남지 않음을 확인했다.

### 프런트 검증

- `cd frontend && ./node_modules/.bin/tsc --noEmit -p .` → 종료 0
- `npm --prefix frontend run test` → **923 passed**, 파일 107 passed / 1 failed — 실패 파일은 `e2e/preset-flow.spec.ts` 수집 실패로 **기존 문제**(리더 공통 규칙 3 예고)다.
- 신규 테스트 12건(StockTablePriceBadges 6 + ChartCellPriceBadge 6) 전부 통과.

### 커밋 목록 (run)

- a5b10f3 M0 캡처 스크립트
- 2728508 M3+M1 계산 엔진·계약(+status draft→in-progress)
- 3778f1d M4+M5 서비스 배선·실데이터 점검
- 115a825 M2 프런트 표시면

### 관측·한계

- `my_chart.config` 임포트는 `Output/` 디렉터리를 만든다(acceptance 예고 부작용 — 관측됨). 워크트리의 `Output/stock_data_daily.db`(0바이트)는 테스트 실행 중 기본 경로 열림으로 생긴 빈 파일이며 `.gitignore`(`Output/`·`*.db`) 대상이라 커밋되지 않는다. live 스크립트의 offset·(가)(나)(다)(마) 경로는 config 임포트 없이 동작한다.
- 커버리지 측정은 하지 않았다(acceptance DoD 표에 커버리지 행이 없고, 새 모듈은 단위 26건 + API 6건으로 덮인다 — Gaps로 기록).
- 화면 확인은 하지 않았다(개발 서버 기동 금지 — 카드 지시. 병합 후 리더·사용자가 확인).

### §E.3 Run-phase Audit-Ready Signal

run_status: audit-ready
run_complete_at: 2026-12-02
ac_matrix: AC-PBG-001~016 전부 실행 PASS (AC-PBG-002는 PBG_BASELINE_DIR 명시 실행 — 건너뜀 0·통과 1)
reversal_reds: AC-PBG-001·002·003·004·005·007·008·010·011·014 — 10항목 9되돌림 전부 RED 관측(002·001 등 API 되돌림 포함)
regression: tests 1197 passed(기준선과 동일, 새 실패 0) / backend/tests 724 passed·기존 실패 집합 동일(4 failed·58 errors — final_*_failures.txt 비교)
scope: `git diff --name-only 2e4e550...HEAD` 허용 목록 밖 0건(acceptance 범위 점검 명령 출력 비어 있음). `tests/test_consumer_dates.py` 수정 없음(가드 자체 통과)
commits: a5b10f3, 2728508, 3778f1d, 115a825 (push 없음 — 카드 지시)
evidence: .moai/state/verify/d73bae9c-a6bb-48e3-9dcc-b7279ec08b98/
gaps: 커버리지 미측정, 화면 확인 미실시(병합 후 예정), RRG·섹터 표면 미확인(D4 범위 밖)
mx: 신규 엔진 입구 compute_price_badges에 @MX:NOTE(조회 상한 계약). 그 외 신규 함수는 모듈 docstring·주석에 SPEC 참조 명기

## §E.4 Sync-phase Audit-Ready Signal

sync_status: completed
sync_complete_at: 2026-12-02
sync_commit_sha: 2ed60d16dc0f2f8c4f32559110a06306cb826d4d
docs_updated: CHANGELOG.md([Unreleased] Added 항목), spec.md(frontmatter status: in-progress → completed — 본문 무변경), progress.md §E.4
run_evidence: §E.2 — AC-PBG-001~016 PASS, 되돌림 RED 10항목, 회귀 비교(새 실패 0), 범위 점검 통과
sync_scope_note: sync는 이 단일 커밋으로 닫는다(3-phase close). push·PR·main 병합은 카드 지시상 하지 않는다
