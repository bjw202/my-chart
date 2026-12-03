# SPEC-STAGE-EARLY-SLOPE-001 progress

## §E.1 Plan-phase Audit-Ready Signal

- plan_status: audit-ready
- plan_complete_at: 2026-12-03
- 카드: t56 (웨이브 8, aside 12-03 I22)
- 기준 커밋: 4a23a86 (main), 브랜치 WT-stage2-falling-ma
- Tier: M (REQ 14 / AC 16)
- 결정: D1~D6 2026-12-04 사용자 확정(작업자 권장안과 동일), spec §5 반영 완료. run은 t52 병합 후 리더 지시
- run 순서: t51·t52 병합 뒤. M0에서 병합 main 재조회(plan §G)
- 사전 조사 증거: research.md (운영 DB 읽기 전용 계산 포함)

## §E.2 Run-phase Evidence

### M0 — 병합 main 재확인 (2026-12-04)

- 병합: `git merge main` → 35f864c 병합, 머지 커밋 fe77a4f, 충돌 없음.
- t52 병합물 재확인(05ab3f2): `stage_classifier.py` StageResult.volume_ratio 46행·classify_stage 계산 84-90행·`_screen_from_stocks` 계산 347-352행·조건 362-365행(이 SPEC이 건드리지 않는 줄). `stage_service.py`(422-435·488-507행)·`schemas/stage.py`(147·188-190행)·`types/stage.ts`(37-38·76-78행)·`StockExplorer/StockTable.tsx`·신규 시험 2(`backend/tests/test_stage_volratio_null_t52.py`, `frontend/…/StockExplorer.volRatioNull.test.tsx`)·골든 키 집합 `tests/fixtures/golden/minor-groups/default-keysets.json`(+2). **응답 키 집합은 t52가 이미 `volume_ratio_missing_reason`을 추가했다** — AC-008의 "변경 전과 같다"는 병합 main 35f864c 키 집합 기준(이 SPEC은 키 0 추가).
- plan.md 줄 갱신(§G 재측정): 기본 분기 147-151→153-157행, 우선순위 1~4 86-145→92-151행, 40주 NULL 접힘 229→235행. 상수 블록 23-29행 변화 없음. spec.md §1.1의 147-151행은 4a23a86 기준 역사적 참조(수정하지 않음 — plan §G 소관만 갱신).
- 기준선 측정(병합 main fe77a4f):
  - pytest `tests backend/tests`: 4 failed / 2,167 passed / 9 skipped / 52 errors — 실패 집합이 리더 기준선 `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/d5aaefbd-main-w8a/fail-set.txt`(실패 4·오류 52, 56줄)와 **동일**(sort 비교 일치). 출력: `.moai/state/verify/bb645d0c-t56/pytest-baseline.txt`·`fail-set.txt`
  - tsc `tsconfig.app.json` 오류 0 / `tsconfig.test.json` 오류 0 (출력: `.moai/state/verify/bb645d0c-t56/tsc-app.txt`·`tsc-test.txt`, exit 0)
  - vitest 전체: 1,160 통과 / 143 파일(파일 수집 실패 1 = `e2e/preset-flow.spec.ts`, 기존 문제). 출력: `.moai/state/verify/bb645d0c-t56/vitest-baseline.txt`
- 영향 시험 확정(acceptance §3 후보 → M0 실측): `grep`으로 slope < -0.10 fixture를 tests·backend/tests 전수 조사 → **해당 0건**. 유일한 음수 기울기 fixture 2건은 무영향: `tests/test_rsr_m3_stage2_ratio_eval.py:30` `_DECLINE` slope -0.02(Close<SMA10·SMA40 → 우선순위 1), `tests/test_stage_ma.py` "A" trend4m -0.02(Close<SMA40 → 우선순위 1). `tests/test_stage_classifier.py` `_make_stock_row` 기본 slope (85-83)/83 ≈ +2.4%(양수), 기존 단언 변경 불필요 예상. t54 기울기 비율 fixture(0.02·-0.003·-0.03·None) 전부 -10% 위 or Close<장기선 → 무영향. 골든 `default-keysets.json`은 키 이름 목록만 저장(값 없음) → 무영향. `test_golden_baseline.py`는 구조 게이트(키 존재·기준일 고정, 분포 값 미단언) → 무영향. 전환 감지 시험(`test_sector_transitions_rank_alignment.py`)은 `_TransitionMetrics` 합성값 직접 사용(분류기 미호출) → 무영향.
- plan R2 해소: 전환 감지(`stage2_delta`)의 기준일 비교는 `_compute_sector_aggregates_core(weekly_db_path, baseline_bar.date, …)`로 28일 anchor 기준일을 **현재 분류기로 재계산**한다(`sector_metrics.py` 1042-1049행) — 저장된 과거 stage2_pct를 읽지 않으므로 새·옛 규칙 혼용 없음. AC 추가 불필요.
- 분포 실측 (고치기 전, 기존 규칙 — `.moai/state/verify/bb645d0c-t56/dist-before.txt`, 스크립트 `evidence/dist_meas_12-03.py`, 운영 DB mode=ro, 기준일 2026-12-03):

| 항목 | 30주 | 40주 |
|---|---|---|
| 분류 대상 | 2512 | 2515 |
| Stage 1 | 42 | 42 |
| Stage 2 | 571 | 393 |
| Stage 3 | 23 | 40 |
| Stage 4 | 1876 | 2040 |
| Early | 472 | 279 |
| Stage 4 Rebound | 0 | 0 |
| 진입 후보(stage2_candidates) | 29 | 21 |

| 섹터 Stage 2 % 상위 5 (구성원 수) | 전(기존 규칙) |
|---|---|
| 운송 (43) | 30.23% |
| PCB (27) | 29.63% |
| 화장품 (52) | 26.92% |
| 인터넷 (177) | 25.14% |
| 전자제품 (93) | 22.58% |

- research §4 예측과 일치(30주 S2 571, 40주 393). AC-013 "후" 숫자는 M2 이후 같은 스크립트로 재측정해 아래에 적는다.
- 재감사(FAIL → 문서 수정 → delta PASS): 1차 재감사 FAIL 0.81(D1 AC-011 배지 문구·D2 줄 번호·D3 §3 누락 행) → 리더 ask → 승인(msg_f497fe7d8cb0, 2026-12-04)으로 spec REQ-ESL-011·acceptance AC-011/AC-012/§3·plan §G 최소 수정 → delta 재감사 **PASS**(D1·D2·D3 전부 해소 확인, 프런트 시험 4통과 관측). 비차단 관찰 1건(spec.md:73의 108-124행 범위 표기는 함수 108-122행 포함, 모호성 없음).

### M1 — RED 관측 (커밋 8b395f8 이전, 2026-12-04)

- `pytest tests/test_stage_classifier.py::TestEarlySlopeRebound -q`:
  ```
  FAILED tests/test_stage_classifier.py::TestEarlySlopeRebound::test_steep_falling_ma_above_price_is_stage4_rebound
  FAILED tests/test_stage_classifier.py::TestEarlySlopeRebound::test_threshold_boundary_is_early
  2 failed, 4 passed, 1 warning in 10.03s
  ```
  (Rebound 단언 2건 RED — 구현 전 `(2, "Stage 2 Early")`가 관측됨. 제어 시험 AC-003·004·005·009 4건은 GREEN.)

### M2 — GREEN (커밋 8b395f8)

- 상수 `_EARLY_REBOUND_SLOPE = -0.10`(@MX:NOTE 근거·단위 주석) + 기본 분기 안 조건 1개 + 독스트링 우선순위 5 문구 갱신. volume_ratio 줄(84-90·347-352·364행)은 건드리지 않았다.
- `pytest tests/test_stage_classifier.py -q` → `20 passed, 1 warning in 9.84s`(기존 14 + 신규 6).

### M3 — 소비처 시험 GREEN (커밋 8b395f8)

- `pytest tests/test_stage_early_slope.py -q` → `3 passed, 1 warning in 9.47s`(AC-006·007·012).
- `pytest backend/tests/test_stage_early_slope_api.py -q` → `4 passed, 1 warning in 10.42s`(AC-008·010 — 분포 2/2·키 집합 고정·소분류 50.0·`_aggregate_members` 50.0).
- `npm run test -- --run src/components/StockExplorer/__tests__/StockTable.earlySlope.test.tsx` → `Tests 4 passed (4)`(AC-011 — Rebound s4·Early RS50 s2·Early RS75 s2-strong·entry 오분류 없음).

### 되돌림 RED 관측 (커밋 8b395f8 위에서 한 줄 되돌림 → RED 관측 → 복구, 2026-12-04)

| AC | 되돌린 한 줄 | 관측 출력(끝부분) | 복구 확인 |
|---|---|---|---|
| 001·006·008·010 | 기본 분기의 `if sma40_slope < _EARLY_REBOUND_SLOPE:` 블록 삭제 | `5 failed`(AC-001 steep·AC-006 both paths·AC-008 distribution·AC-010 소분류·집계), `1 passed`(키 집합 — 키 불변이므로) | `pytest tests/test_stage_early_slope.py tests/test_stage_classifier.py::TestEarlySlopeRebound backend/tests/test_stage_early_slope_api.py -q` → `13 passed` |
| 002 | `<` → `<=` | `FAILED …test_threshold_boundary_is_early` (`1 failed`) | 복구 후 GREEN |
| 003 | 상수 -0.10 → -0.05 | `FAILED …test_moderate_decline_minus5_to_minus10_stays_early` (`1 failed`) | 복구 후 GREEN |
| 004 | 새 분기에서 `close > sma200_proxy` 가드 제거(slope 검사를 elif로) | `FAILED …test_price_below_long_ma_ignores_slope` (`1 failed`) | 복구 후 GREEN |
| 005 | 새 조건을 우선순위 1 앞 early-return으로 이동 | `FAILED …test_priority_1_to_4_results_unchanged` (`1 failed`) | 복구 후 GREEN |
| 007 | `_screen_from_stocks` 조건 1 제거 | `FAILED …test_rebound_stock_not_in_entry_candidates` (`1 failed`) | 복구 후 GREEN |
| 009 | `classify_stage_or_none`의 `SMA40_slope is None` 검사 제거 | `FAILED …test_unclassifiable_rows_stay_none` (`1 failed`) | 복구 후 GREEN |
| 011 | `getStageBadgeClass`의 `if (stage === 4) return 'stage-badge--s4'` 삭제 | `Tests 1 failed \| 3 passed (4)`(첫 행 s1로 하락 — acceptance 예측과 동일) | 복구 후 `4 passed` |
| 012 | 40주 로더 `float(r[4] or 0.0)` → `r[4]` | `FAILED …test_40w_loader_folds_null_slope_and_30w_keeps_none` (`1 failed`) | 복구 후 GREEN |
| 013 | 상수 -0.05로 재측정 | 30주 S2 228(기대 307)·40주 S2 267(기대 316)·후보 14·18(기대 16·20) — **불일치 관측** | 복구 후 같은 스크립트로 기대값 복귀는 AC-013 "후" 실측값과 동일 |
| 014 | 새 시험의 필수 필드 `rs_12m` 제거 | `tsc -p tsconfig.test.json` 오류 2건(기준선 0) | 복구 후 0건 |
| 016 | 허용 목록 밖 파일 생성(`backend/services/_revert_ac016_probe.py`) | `git status --short`에 `?? backend/services/_revert_ac016_probe.py` 출현 | 삭제 후 status 0건 |
| 015 | 해당 없음(측정형 — acceptance 명시) | — | — |

- 복구 무결성: `git diff --stat my_chart/analysis/stage_classifier.py` → 빈 출력(0줄), 전체 작업 트리도 커밋 8b395f8 대비 변경 없음(검증·progress.md 제외). 되돌림 관측 중 배치 8 이후 전체 트리 clean 확인.

### M4 — 운영 DB 분포 재현 (고친 후, 2026-12-04)

- 같은 스크립트(`evidence/dist_meas_12-03.py`), 운영 DB mode=ro, 기준일 2026-12-03. 출력: `.moai/state/verify/bb645d0c-t56/dist-after.txt` / 전: `dist-before.txt`

| 항목 | 30주 전→후 | 40주 전→후 | AC-013 기대(후) |
|---|---|---|---|
| 분류 대상 | 2512→2512 | 2515→2515 | 2512 / 2515 |
| Stage 1 | 42→42 | 42→42 | 42 / 42 |
| Stage 2 | 571→**307** | 393→**316** | 307 / 316 ✓ |
| Stage 3 | 23→23 | 40→40 | 23 / 40 |
| Stage 4 | 1876→**2140** | 2040→**2117** | 2140 / 2117 ✓ |
| Early | 472→**208** | 279→**202** | 208 / 202 ✓ |
| Stage 4 Rebound | 0→**264** | 0→**77** | — |
| 진입 후보(stage2_candidates) | 29→**16** | 21→**20** | — |

- **AC-013 PASS**: Stage별 수·Early 수가 acceptance 기대와 정확히 일치하고 합계(2512·2515)가 변경 전 분류 종목 수와 같다.
- research §4 예측 대비: Rebound 264(30주)·77(40주) = D2 근거 수치(30주 +264·40주 +77)와 정확히 일치.

| 섹터 Stage 2 % 상위 5 (구성원 수) | 전 | 후 |
|---|---|---|
| PCB (27) | 29.63% | **25.93%** |
| 운송 (43) | 30.23% | **25.58%** |
| 인터넷 (177) | 25.14% | **21.71%** |
| 통신 (65) | (상위 5 밖) | **20.00%** |
| 전자제품 (93) | 22.58% | **19.35%** |
| 화장품 (52) | 26.92% | (5위 밖으로 떠남) |

### M5 — 최종 검증 (2026-12-04)

- pytest 전체 회귀: `pytest tests backend/tests -q` → `4 failed, 2180 passed, 9 skipped, 95 deselected, 1 xpassed, 52 errors in 205.61s` — 실패·오류 집합이 M0 기준선과 **동일**(sort 비교 일치, `.moai/state/verify/bb645d0c-t56/fail-set-final.txt` vs `fail-set.txt`). 통과 2167→2180(+신규 13). **AC-015 PASS**
- vitest 전체: `Tests 1164 passed (1164)` / 파일 144(수집 실패 1 = e2e/preset-flow.spec.ts, 기존). 기준선 1160 + 신규 4. **AC-015 PASS**(≥1154)
- tsc: `tsconfig.app.json` 0건 / `tsconfig.test.json` 0건(되돌림 관측 중 발견한 신규 시험의 미사용 import `vi`를 제거해 0 복귀 — 신규 파일 오류 0 충족). **AC-014 PASS**(≤M0 기준선 0)
- AC-016: `git diff --stat fe77a4f..8b395f8` = 10파일(+842/−12) — 분류기 1·시험 4(신규 3+기존 1)·SPEC 문서 4·evidence 스크립트 1, 전부 §2 허용 목록 안. CHANGELOG에 `SPEC-STAGE-EARLY-SLOPE-001` 정확히 1회. **PASS**
- 임시 파일 정리: probe 파일 삭제 완료, 작업 트리에는 progress·CHANGELOG(sync 커밋 예정분)만 남음.

### AC 매트릭 요약 (16/16)

| AC | 결과 | 근거 |
|---|---|---|
| 001 | PASS | M1 RED→M2 GREEN + 되돌림 RED(조건 삭제) |
| 002 | PASS | 경계 시험 GREEN + 되돌림 RED(`<`→`<=`) |
| 003 | PASS | -0.07 Early GREEN + 되돌림 RED(상수 -0.05) |
| 004 | PASS | Stage 4 Late 불변 GREEN + 되돌림 RED(가드 제거) |
| 005 | PASS | 우선순위 6입력 고정 GREEN + 되돌림 RED(우선순위 이동) |
| 006 | PASS | 30·40주 동일 판정 GREEN + 되돌림 RED(조건 삭제 — 두 경로 동시 RED 관측) |
| 007 | PASS | 후보 제외 GREEN + 되돌림 RED(조건 1 제거) |
| 008 | PASS | 분포 2/2·detail 문자열·키 집합 고정 GREEN + 되돌림 RED(stage2=3) |
| 009 | PASS | 분류 불가 (None,None) GREEN + 되돌림 RED(None 검사 제거) |
| 010 | PASS | 소분류 50.0·집계 50.0 GREEN + 되돌림 RED(75.0) |
| 011 | PASS | s4·s2·s2-strong·오분류 없음 GREEN(재감사 D1 반영) + 되돌림 RED(s4 줄 삭제→s1) |
| 012 | PASS | 40주 접힘 0.0·30주 None 비대칭 불변 GREEN + 되돌림 RED(접힘 제거) |
| 013 | PASS | run-time 실측 — 전·후 표(위 M4)가 기대치와 정확 일치 + 되돌림 불일치 관측(-0.05) |
| 014 | PASS | tsc app 0·test 0(신규 파일 오류 0) + 되돌림 RED(필수 필드 제거→2오류) |
| 015 | PASS | 실패 집합 기준선 동일 + vitest 1164 + tsc 0/0 |
| 016 | PASS | 허용 목록 내 10파일 + CHANGELOG 1회 + 되돌림 관측(목록 밖 파일 출현) |

## §E.3 Run-phase Audit-Ready Signal

- run_status: audit-ready
- run_complete_at: 2026-12-04
- run 커밋: 8b395f8 (M0~M3 구현·시험), sync 커밋은 §E.4
- AC: 16/16 PASS(위 매트릭). 되돌림 RED 15건 관측(AC-015 측정형 제외) 후 복원 — `git diff` 0줄 확인
- Gaps(미관측): 라이브 화면 렌더(병합 뒤 리더 몫 — 공통 규칙 6·feedback_screen_check_ego_browser), e2e/preset-flow 수집 실패 1건은 기존 문제로 이 카드 범위 밖
- Residual-risk: 문턱 -10%는 표본 구간 경계값( plan R3 — 상수 1개라 후속 조정 용이). 기울기 0·NULL 접힘은 별도 카드(D5·t58 예정). t59가 같은 파일의 volume_ratio 줄을 병렬 수정 중 — 병합 순서는 리더가 품는다
- 회귀 증거: `.moai/state/verify/bb645d0c-t56/`(pytest-baseline/final, fail-set, vitest-baseline/final, tsc-app/test, dist-before/after)

## §E.4 Sync-phase Audit-Ready Signal

- sync_status: audit-ready
- sync_complete_at: 2026-12-04
- sync 범위: CHANGELOG.md [Unreleased] 블록 끝 1항목 추가(공유 파일 규칙 — 기존 줄 변경 없음), spec.md 상태 전이 in-progress→completed(이 sync 커밋이 수행)
- sync_commit_sha: a897949 (docs(SPEC-STAGE-EARLY-SLOPE-001): sync-phase 산출물 — 3-phase close; 후속 커밋 fa4ef29 — 신규 시험의 미사용 vi import 제거)
- 감사: delta 재감사 PASS(2026-12-04), 4-dimension sync-auditor는 리더가 독립 실행 예정

## §F Phase 4 Mode Selection

- 입력: Tier M, 범위 1파일+시험 4파일, 도메인 1(백엔드 분류기)+프런트 시험, 병렬 이득 낮음(coding-heavy).
- 평가: direct(아님 — 다중 파일·시험 작성), fanout(아님 — 도메인 1·coding-heavy), sweep(아님 — 기계적 대량 변형 아님), agent-team(요청 없음).
- Decision: direct (orchestrator-direct — 웨이브 8 공통 규칙 7에 따라 이 세션에서 직접 구현, GLM 하위 에이전트 컨텍스트 사망 전례 회피)
- 부수 spawn: plan-auditor 2회(1차 재감사·delta 재감사) — run 게이트 의무(카드 지시). 구현 spawn 없음.
