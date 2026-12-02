# SPEC-CHART-SMA-COLOR-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

```yaml
plan_status: audit-ready
plan_complete_at: 2026-12-02
tier: S
spec_version: "0.3.0"
artifacts: [spec.md, plan.md, acceptance.md, progress.md]
audit_history:
  - review: ".moai/reports/plan-audit/SPEC-CHART-SMA-COLOR-001-review-1.md"
    verdict: FAIL
    score: 0.76
    blocking: [D1, D2]
    revised_in: "0.2.0"
  - review: ".moai/reports/plan-audit/SPEC-CHART-SMA-COLOR-001-review-2.md"
    verdict: PASS-WITH-DEBT
    score: 0.94
    debts_resolved_in_0_3_0: [D11, D12]
user_decision_2026_12_02: "color #e879f9 replaces #c084fc; maColors.ts split approved"
```

0.2.0은 review-1의 차단 결함 D1·D2와 경미한 결함 D3·D4·D5(한 문장)·D7·D8·D10을 반영했다. D6·D9는 적용하지 않았다. delta 재감사는 아직 실행하지 않았다 (이 신호는 재감사 요청 가능 상태만 뜻한다).

## §E.2 Run-phase Evidence

기준 커밋 SHA (AC-7 기준): `4d7dd30fcb8781becd59479fd14bdaf231c3e114` (이 실행의 `git rev-parse HEAD`, SPEC 0.3.0 커밋)
원문 출력 보관 위치: `.moai/state/verify/t33/` (git 미추적)

**환경**: `npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t33/frontend ci` -> 411 packages, 종료 코드 0. 락 파일 `git status` 변화 없음.
**실행 주의**: 리더 지시의 `npm --prefix <frontend> exec vitest run --root <frontend> src/components/ChartGrid`는 저장소 루트를 cwd로 쓰므로 `vite.config.ts`의 test 설정(jsdom, globals)이 로드되지 않았다. 303개 파일이 수집되어 243개가 `document is not defined`/`vi is not defined`로 실패했다(환경 문제, 코드 무관). 같은 범위를 `npm --prefix <frontend> run test -- src/components/ChartGrid`로 다시 실행해 측정했다.

### 변경 전 기준선 (HEAD 4d7dd30)
- `npm --prefix <frontend> run test -- src/components/ChartGrid` -> 종료 0, `Test Files 6 passed (6)`, `Tests 60 passed (60)`
- `npm --prefix <frontend> run typecheck` -> 종료 0
- `npm --prefix <frontend> run lint` -> 종료 1, `47 problems (45 errors, 2 warnings)` (기존 부채, 이 카드와 무관)

### 동작 불변 이동 후 (M3, 값 그대로)
typecheck 종료 0, lint 동일 `47 problems (45 errors, 2 warnings)`, ChartGrid 테스트 `6 passed / 60 passed`.

### RED (새 테스트, 옛 값 상태)
`npm --prefix <frontend> run test -- ChartCellMaColors` -> 종료 1, `Tests 4 failed | 3 passed (7)`
```
AC-1 AssertionError: expected 1.4125058924158513 to be greater than or equal to 4.5
AC-2 AssertionError: expected 1.4125058924158513 to be greater than or equal to 4.5
AC-3(일봉) AssertionError: expected 0.12422360248433506 to be greater than or equal to 45
AC-3(주봉) AssertionError: expected 0.12422360248433506 to be greater than or equal to 45
```
(AC-4와 보조 함수 자체 검증 3개는 통과)

### GREEN (sma200, sma40 -> `#e879f9`)
`npm --prefix <frontend> run test -- ChartCellMaColors` -> 종료 0, `Tests 7 passed (7)`

### 최종 AC 판정 (HEAD 변경 후 작업 트리)
| AC | 명령 | 관측 | 판정 |
| --- | --- | --- | --- |
| AC-1 | `run test -- ChartCellMaColors` | sma200 대비비 통과(6.93, python 재계산값) | PASS |
| AC-2 | 같음 | sma40 대비비 통과 | PASS |
| AC-3 | 같음 | 최소 색상각 차이 일봉 68, 주봉 74(python 재계산), 단언 45 이상 통과 | PASS |
| AC-4 | 같음 | 색·키 집합 단언 통과 | PASS |
| AC-5 | `grep -rni "073b4c" frontend/src` | 출력 0줄, 종료 1 | PASS |
| AC-6 | typecheck / lint / `run test -- src/components/ChartGrid` | 종료 0 / 종료 1(기준선과 동일한 47 problems, `ChartCell.tsx` 안 줄 번호만 -15 이동) / `Test Files 7 passed (7)`, `Tests 67 passed (67)` (기준 60 + 신규 7) | PASS |
| AC-7 | `git cat-file -e 4d7dd30...^{commit}` 후 diff 검사 | cat-file 종료 0, diff 검사 출력 0줄 | PASS |

변경 파일 집합 (`git status --short`, D11 제외 경로 적용): `M ChartCell.tsx`, `?? __tests__/ChartCellMaColors.test.ts`, `?? maColors.ts` 세 줄. 락 파일 변화 없음.

### 미검증 (Gaps)
- **육안 확인 대기**: DoD의 RS 선 켬/끔 비교(개발 서버 필요)는 지시에 따라 하지 않았다. 병합 뒤 리더와 사용자가 화면에서 확인한다. 색상각 차이 45도의 RS 선과의 혼동 여부는 이 확인으로만 판정된다.
- 전체 frontend 테스트(`npm run test`)는 지시에 따라 실행하지 않았다(ChartGrid 범위만).
- lint 기존 오류 45개는 이 카드 범위 밖이라 손대지 않았다.
- 출처 보고서 `swing-scan-feedback-2026-12-01.md`는 이 워크트리에 없어 확인하지 못했다.

## §E.3 Run-phase Audit-Ready Signal

```yaml
run_status: audit-ready
run_complete_at: 2026-12-02
visual_check: "육안 확인 대기 (RS 선 켬/끔, 병합 뒤 리더·사용자)"
```

## §E.4 Sync-phase Audit-Ready Signal

```yaml
sync_status: audit-ready
sync_complete_at: 2026-12-02
sync_commit_sha: pending-backfill-orchestrator
changelog: updated
visual_check: pending
```

공개한 미검증 사항:
- 육안 확인 대기 (병합 뒤 리더·사용자): RS 선 켬/끔 비교는 개발 서버가 필요해 하지 않았다.
- run 단계는 orchestrator-direct로 수행했다(manager-develop 미스폰). 그래서 draft -> in-progress 전환에 별도 run 커밋이 없고, status는 sync 커밋에서 draft -> completed로 한 번에 바뀐다.
- ChartGrid 범위 테스트만 실행했고 전체 frontend 테스트는 실행하지 않았다. lint 기존 오류 45개는 손대지 않았다.
- 출처 보고서 `swing-scan-feedback-2026-12-01.md`는 이 워크트리에 없어 확인하지 못했다.
