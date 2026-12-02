# SPEC-THEME-TABLE-FIX-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

```yaml
plan_status: audit-ready
plan_complete_at: 2026-12-02
tier: M
spec_version: "0.2.0"
artifacts: [spec.md, plan.md, acceptance.md, research.md, progress.md, plan-audit.md]
cards: [t14, t15]
base_sha: 3fd6da4
decisions:
  decided_at: 2026-12-02
  decided_by: user
  recorded_in: "plan.md '결정 기록'"
  values: "Q1=A, Q2=a, Q3=A, Q4=A, Q5=A"
  summary:
    Q1: "3일 열 유지, 결측은 '–', 일봉 DB 계산 안 함 (three_day.py 없음)"
    Q2: "momentum_score도 결측 — V1 분석기 무수정, NaN이 null로 직렬화"
    Q3: "대표종목 = topItems 이름을 ', '로 이음(주어진 3개 전부), 빈 topItems는 결측"
    Q4: "API 필드는 문자열 유지 (top_stocks_preview: string | null)"
    Q5: "CACHE_VERSION 'v1' → 'v2', 그 밖의 수동 갱신 설계는 그대로"
open_decisions: []
requirement_count: 14
acceptance_count: 15
edit_files_final: 13   # plan.md '수정 예정 파일 목록' 1~13 (11번 픽스처는 선택). service.py는 변경 없음
depends_on: [SPEC-THEME-DISPLAY-UNIFY-001]
depends_on_note: "v0.2.0에서 SPEC-NAVER-THEME-003을 related_specs로 옮김 — 003·CONSOLIDATED 모두 status Implemented(enum 밖)라 run 사전 점검이 멈추나, 003의 REQ-NT3-015/016은 ThemeAnalysis.tsx:16-17·:34·:92·:129·:168·:208에 있음. 대안: override + .moai/logs/depends-on-override.log (plan.md 'run 사전 점검: depends_on')"
spec_lint:
  command: "moai spec lint .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md"
  output: "✓ No findings — all SPEC documents are valid"
  exit: 0
  measured_at: "2026-12-02, v0.2.0 작성 직후"
audit_history:
  - review: .moai/specs/SPEC-THEME-TABLE-FIX-001/plan-audit.md
    spec_version: "0.1.0"
    verdict: FAIL
    score: 0.84
    blocking: [D1, D2]
    d1_note: "D1은 의도된 정지점 — Q1~Q5가 사용자 결정 대기. 선택지를 고르지 않았다"
    addressed_in: "0.1.1 (D2~D14; D1 제외)"
  - review: .moai/specs/SPEC-THEME-TABLE-FIX-001/plan-audit.md ("2회차 감사" 절)
    spec_version: "0.1.1"
    verdict: FAIL   # 엄격 판정, MP-7 단독(의도된 결정 대기). 결정 조건부 판정 PASS-WITH-DEBT
    score: 0.90
    addressed_in: "N1·N3는 오케스트레이터가 0.1.1 위에서 직접 수정, N2는 0.2.0"
  - review: .moai/specs/SPEC-THEME-TABLE-FIX-001/plan-audit.md ("3회차 감사" 절)
    spec_version: "0.2.0"
    verdict: PASS
    score: 0.96
    remaining: "E1(spec.md:29 HISTORY 문구), E3(ThemeAnalysis.tsx 인용 행 :92→:93, :168→:170) — MINOR, spec/plan 재편집 시 재감사 유발하므로 보류"
```

plan 단계 산출물은 이 SPEC 폴더의 문서 5개다. 코드는 건드리지 않았고 서버도 띄우지 않았다. plan-auditor 감사는 2회 했다. 1회차는 위 `audit_history`에, 2회차(v0.1.1, 엄격 판정 FAIL — MP-7 단독, 조건부 판정 PASS-WITH-DEBT, 0.90)는 `plan-audit.md`의 "2회차 감사" 절에 있다. v0.2.0은 2회차가 남긴 D1(사용자 결정)·N2(AC-005 모멘텀 가지)를 정리했고, N1(AC-003 Given 조립법)·N3(이 문단)의 수정은 그대로 유지한다.

## §E.2 Run-phase Evidence

_<pending run-phase>_

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
