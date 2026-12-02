# SPEC-VALUE-LEADERS-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

```yaml
plan_status: audit-ready
plan_complete_at: 2026-12-02
tier: L
spec_version: "0.3.1"
artifacts: [spec.md, plan.md, acceptance.md, design.md, research.md, progress.md]
card: t34
bundle: S1
base_sha: 3a14f75
open_decisions: []
resolved_decisions:
  ids: [D-1, D-2, D-3, D-4, D-5, D-6, D-7, D-8, D-9, D-10, D-11, D-12, D-13]
  choice: "A (all 13)"
  resolved_at: 2026-12-02
  source: "사용자 답변(리더 경유)"
  recorded_in: "plan.md §G 확정된 결정"
audit_history:
  - review: .moai/specs/SPEC-VALUE-LEADERS-001/plan-audit.md
    spec_version: "0.1.0"
    verdict: FAIL
    score: 0.80
    addressed_in: "0.2.0"
  - review: .moai/specs/SPEC-VALUE-LEADERS-001/plan-audit.md (2회차 절)
    spec_version: "0.2.0"
    verdict: FAIL
    score: 0.86
    addressed_in: "0.2.1"
  - review: .moai/specs/SPEC-VALUE-LEADERS-001/plan-audit.md (3회차 절)
    spec_version: "0.3.0"
    verdict: PASS
    score: 0.92
    minor_debts: [O1, O2, O3, O4]
    addressed_in: "0.3.1"
```

plan-audit 1회차는 0.1.0에 대해 FAIL(0.80)이었고 0.2.0에서 결함 D2~D17을 반영했다. 2회차는 0.2.0에 대해 FAIL(0.86)이었고 0.2.1에서 acceptance.md의 결함 N1~N4를 반영했다. 1회차 결함 D1(미해결 결정 표지)은 0.3.0에서 해소됐다. 2026-12-02 사용자 답변(리더 경유)으로 결정 13건(D-1~D-13)이 모두 A안으로 확정됐고, plan.md §G를 "확정된 결정"으로 다시 썼으며 spec.md·acceptance.md·design.md·research.md의 조건부 문안을 확정안으로 정리했다. 3회차는 0.3.0에 대해 PASS(0.92)였고 선택 결함 O1~O4를 남겼다. 사용자가 run 단계를 승인했다(리더 경유). 0.3.1에서 O1~O4와 카드 지시(수정 금지 파일, `market.ts` 블록 제한)를 반영했다. 3회차 판정은 0.3.0 문안에 대한 것이며, 0.3.1 변경분(spec.md REQ-VLD-016과 HISTORY, acceptance.md AC-VLD-013·016·§5, plan.md·design.md·research.md 문구)은 그 판정 뒤에 생겼다. 변경분만 범위로 하는 확인을 거치는 편이 안전하다. Tier L 통과 기준은 0.85다.

## §E.2 Run-phase Evidence

증거 원문 디렉터리: `.moai/state/verify/0c8828ef-t34/` (git 추적 밖). 인터프리터는 모두 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`(아래 `PY`), 작업 디렉터리는 워크트리 루트, `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`는 매 실행 `mktemp -d`로 격리했다.

### M0 — 회귀 기준선과 응답 기준선 (기준 SHA afdb611, 운영 코드 변경 0줄)

- 회귀 기준선 (`baseline-tests.txt`, `baseline-backend.txt`):
  - `PY -m pytest tests -q` → `1093 passed, 1 skipped, 95 deselected, 1 xpassed in 97.68s`
  - `PY -m pytest backend/tests -q` → `4 failed, 717 passed, 4 skipped, 1 warning, 58 errors in 33.26s`
    - 실패·오류 62건 목록은 `baseline-backend-failset.txt`. 오류 58건은 `backend/main.py:23`의 `ImportError: cannot import name 'get_sector_registry'`다. 원인은 `backend/tests/test_ai_report_service.py:42`가 `sys.modules["my_chart.registry"]`를 `SimpleNamespace` 스텁으로 바꾼 채 되돌리지 않는 것이다(기존 결함, 이 SPEC 범위 밖).
- 응답 기준선 캡처 직전 상태: `git rev-parse HEAD` → `afdb611bca573e266dcee86e190bc8d803b904d7`, `git status --short` → `.moai/state/session-memo.md`(M), `.moai/harness/`·`.moai/lessons-inbox.jsonl`·`.moai/logs/`(??), `scripts/spec_checks/capture_value_leaders_baseline.py`(??, 이 스크립트 자신). 운영 코드 변경 0줄.
- 명령: `PY scripts/spec_checks/capture_value_leaders_baseline.py --out .moai/state/verify/0c8828ef-t34/value-leaders-baseline` → 종료 코드 0 (`capture-output.txt`)

```
backend 패키지 경로: /Users/byunjungwon/orca/workspaces/my_chart/t34/backend
base_sha: afdb611bca573e266dcee86e190bc8d803b904d7
  200  screen-default.json
  200  sectors-ranking-all-1m.json
  200  sectors-ranking-all-1w.json
  200  sectors-ranking-all-3m.json
  200  sectors-ranking-kosdaq-1m.json
  200  sectors-ranking-kosdaq-1w.json
  200  sectors-ranking-kosdaq-3m.json
  200  sectors-ranking-kospi-1m.json
  200  sectors-ranking-kospi-1w.json
  200  sectors-ranking-kospi-3m.json
  200  stage-overview-all.json
  200  stage-overview-kosdaq.json
  200  stage-overview-kospi.json
  MANIFEST.json
  sha256 registry.xlsx: f2266584596f0f9768ad90aeaf8452aeb6f6cd16146ef832d43c7717a4351a98
  sha256 daily.db: 2ed65078be96dcad44f2cebd36b62e8f5ff9aa2e4b5babd9cd9568e8964b3692
  sha256 weekly.db: f89f027ab7ca748d380968abb83f83e7407951c13673e7ccf363e8cb0b2b4002
```

- 스크립트는 운영 경로 차단(`sqlite3.connect` 기록 중 `Output`·`stock_data_` 0건, 기록 1건 이상)과 레지스트리 고정(`pandas.read_excel` 기록 중 운영 섹터맵 0건, 픽스처 1건 이상)을 통과해야만 파일을 쓴다. 비교 테스트는 이 모듈을 파일 경로로 불러와 같은 경로 고정 목록·요청 목록·단언을 그대로 쓴다.

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
