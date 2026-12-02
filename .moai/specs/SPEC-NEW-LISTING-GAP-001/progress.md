# SPEC-NEW-LISTING-GAP-001 — 진행 기록 (progress.md)

## §E.1 Plan-phase Audit-Ready Signal

plan 단계 기록(2026-12-03). 카드 t41(웨이브 5, 묶음 S7). 작업 위치: 워크트리 `t41`, 브랜치 `WT-new-listing-gap`, 출발 HEAD `eb55199`.

- 산출물: `research.md`, `spec.md`(v0.1.0, `status: draft`, Tier M), `plan.md`, `acceptance.md`, `progress.md`
- 요구사항 16개(REQ-NLG-001~016), 인수 기준 14개(AC-NLG-001~014)
- 이 단계에서 한 일: 운영 일봉·주봉 DB를 `mode=ro` URI로 읽기 전용 조회, 코드 줄 확인, 기존 시험 영향 `grep` 전수 조사. 서버 기동·운영 DB 쓰기·테마 캐시 쓰기·코드 수정은 하지 않았다.
- 열린 결정: Q1 일봉 52주 고점 계산/표시, Q2 `dropna` 9종목, Q3 사유 분류·문구, Q4 표시 위치, Q5 `rs_12m` null 여부(plan.md). 모두 사용자 답 대기(plan.md 표시 참조).
- plan-auditor 감사: iter1 FAIL 0.75 → iter2 FAIL 0.86 → iter3 **PASS 0.92** (Tier M 기준 0.80). 보고서(git 미추적): `.moai/reports/plan-audit/SPEC-NEW-LISTING-GAP-001-review-{1,2,3}.md`
- `plan_status: audit-ready` (단, plan.md Q1~Q5 사용자 결정이 남아 kickoff 승인 전에 확정 필요)

## §E.2 Run-phase Evidence

(run 단계에서 작성)

## 사전 확인 요약 (research.md)

| 항목 | 카드(11-30) | 측정(12-03, 데이터 12-01) |
|---|---|---|
| 일봉 `High52W` NULL | 41 | 39 (전부 250봉 미만, 코드 설계대로) |
| 주봉 RS 행 없음 | 154 | 153 (종목 151 = 거래정지 105 + 이력 부족 37 + `dropna` 부수효과 9; 지수 2) |
