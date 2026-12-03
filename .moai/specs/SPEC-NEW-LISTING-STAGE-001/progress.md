# SPEC-NEW-LISTING-STAGE-001 — 진행 기록 (progress.md)

## §E.1 Plan-phase Audit-Ready Signal

plan 단계 기록(2026-12-03). 카드 t49(웨이브 6). 작업 위치: 워크트리 `t49`, 브랜치 `WT-new-listing-stage`, 출발 HEAD `32c8772`.

- 산출물: `research.md`, `spec.md`(v0.1.0, `status: draft`, Tier M), `plan.md`, `acceptance.md`, `progress.md`
- 요구사항 16개(REQ-NLS-001~016), 인수 기준 12개(AC-NLS-001~012)
- 이 단계에서 한 일: 운영 주봉·일봉 DB를 `mode=ro` URI로 읽기 전용 조회, 코드 줄 확인, 기존 시험 영향 `grep` 전수 조사. 서버 기동·운영 DB 쓰기·테마 캐시 쓰기·코드 수정은 하지 않았다.
- 잠정 결정: Q1~Q4(plan.md "결정이 필요한 질문")를 권장안으로 채택해 SPEC을 썼고 코디네이터 확인을 기다린다. spec.md `[잠정 결정 …]` 표시.
- plan_status: audit-ready
plan_complete_at: 2026-12-03

### 감사 결과 (plan-auditor, Claude 단독)

- iter1 FAIL 0.74 → iter2 FAIL 0.83(차단 N1·N2) → iter3 **PASS 0.89**(Tier M 기준 0.80). 조건부: N3(툴팁 문구 불일치)는 이후 수정함(delta 미검증).
- 보고서(git 미추적): `.moai/reports/plan-audit/SPEC-NEW-LISTING-STAGE-001-review-{1,2,3}.md`
- 잔여: Q1~Q4 사용자 확정은 run 착수 전 코디네이터 몫. 선택 지적(D8 요구사항 문구, AC-006 "맨 뒤쪽" 느슨함, AC-009(c) 자명 조건)은 미수정.

### 사전 확인 재현 명령 (research.md 증거)

- 분류 불가 집합: 주봉 DB `mode=ro`, 최신 `Date`에서 `SELECT Name,SMA10,SMA40,... FROM stock_prices WHERE Date=? AND (SMA10 IS NULL OR SMA40 IS NULL)` → 22행.
- 일봉 모집단: `SELECT count(*) FROM stock_meta` → 2,537.
- 시험 영향: `grep -rnE "unclassified|classify_stage_or_none|REQ-SAG-02[3-7]" backend/tests tests`, `grep -rln "stage_detail\|all_stocks\|StageStock" backend/tests tests`, `grep -rnE "all_stocks|allStocks" frontend/src`, `grep -rnE "\.stage\b|stage_detail|stage:" frontend/src`.
