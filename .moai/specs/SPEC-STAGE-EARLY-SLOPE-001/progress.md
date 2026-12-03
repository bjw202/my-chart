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
