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
- 캡처 실행: `git diff --quiet 3964dee -- backend my_chart frontend/src && echo UNMODIFIED` → `UNMODIFIED`. `.../.venv/bin/python scripts/spec_checks/capture_data_freshness_baseline.py --out .moai/state/verify/t37-79dff8f0/data-freshness-baseline` → base_sha **3964dee**·응답 13개 전부 200·운영 경로 열람 0(isolation 통과). MANIFEST와 원문은 같은 디렉터리. M0 커밋 HEAD SHA: <M0-SHA-PLACEHOLDER>

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
