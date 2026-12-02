# SPEC-NEW-LISTING-GAP-001 — 진행 기록 (progress.md)

## §E.1 Plan-phase Audit-Ready Signal

plan 단계 기록(2026-12-03). 카드 t41(웨이브 5, 묶음 S7). 작업 위치: 워크트리 `t41`, 브랜치 `WT-new-listing-gap`, 출발 HEAD `eb55199`.

- 산출물: `research.md`, `spec.md`(v0.2.0, `status: draft`, Tier M), `plan.md`, `acceptance.md`, `progress.md`
- 요구사항 16개(REQ-NLG-001~016), 인수 기준 14개(AC-NLG-001~014)
- 이 단계에서 한 일: 운영 일봉·주봉 DB를 `mode=ro` URI로 읽기 전용 조회, 코드 줄 확인, 기존 시험 영향 `grep` 전수 조사. 서버 기동·운영 DB 쓰기·테마 캐시 쓰기·코드 수정은 하지 않았다.
- 결정 Q1~Q5: 2026-12-03 리더 확정(사용자 위임, 근거 = 작업자 권장안), plan.md 결정 기록. 열린 결정 없음.
- plan-auditor 감사: iter1 FAIL 0.75 → iter2 FAIL 0.86 → iter3 **PASS 0.92** → v0.2.0(결정 확정 반영) iter4 **PASS 0.89** (Tier M 기준 0.80). 보고서(git 미추적): `.moai/reports/plan-audit/SPEC-NEW-LISTING-GAP-001-review-{1,2,3,4}.md`
- `plan_status: audit-ready` (v0.2.0 재감사: PASS 0.89, `review-4.md`)

## §E.2 Run-phase Evidence

run 단계(2026-12-03). 작업 위치: 워크트리 `t41`, 브랜치 `WT-new-listing-gap`, BASE `74811dd`(main `eb55199` + plan 문서 2커밋). GLM 작업자 세션에서 직접 구현(하위 에이전트 없음 — 공통 규칙 7).

### 구현 요약 (마일스톤 M1~M6)

- **M0 기준선**: BASE `74811dd` 고정. 라이브 기대 집합(독립 SQL, `mode=ro`): 최신 주차 2026-12-01, M=151 = halted 105 + insufficient_history 37 + excluded 9 — plan 수치와 일치(`live-expected-sets.json`). 회귀 기준선: `tests` 1,273 통과·실패 0 / `backend/tests` 실패 4·오류 52·통과 742(리더 측정과 일치). tsc app·test 0건. vitest 대상 16파일 101통과. [관측] 6건 기록(`m0-observations.md`). AC-NLG-003 관측용 응답 기준선을 캡처 스크립트 2종(운영 경로 차단 내장)으로 생성 — 동결 디렉터에는 캡처 JSON이 없어( MANIFEST.md 만 있음) 증거 디렉터에 새로 캡처하고 기존 STRIP_KEYS가 지우는 키를 기준선에서도 제거해 t36 당시(배지 추가 전)와 동등한 비교 상태로 만든 뒤 변경 전 GREEN(16 passed) 확인.
- **M1 사유 판정 [대조]**: RED 먼저 — `test_nlg_001_missing_reason_groups_and_candidate_null`·`test_nlg_011_missing_columns_query_does_not_break` 2건이 `AttributeError: 'StageStock' object has no attribute 'rs_missing_reason'`로 실패(`red-m1-nlg001.txt`). GREEN — `_load_extended_weekly_fields`가 `PRAGMA table_info`로 열 존재를 확인해 `Volume`·`RS_12M`을 조건부 SELECT(sma5_select 선례), 순수 함수 `_missing_reason`(파일 끝, REQ-NLG-003 순서 + REQ-NLG-004 열 부재 분기), 두 생성부 전달(후보는 REQ-NLG-007에 따라 항상 None). 되돌림 RED: halted 분기 제거 → `'excluded' == 'halted'` 실패 관측 후 복원(`red-revert-nlg001-halted.txt`).
- **M2 스키마·계약**: `StageStock.rs_missing_reason: Literal["halted","insufficient_history","excluded"] | None = None`(블록 끝 추가). 필드 차집합(BASE 스키마 로드 비교): added `['rs_missing_reason']`, removed `[]`, 기본값 None(`nlg004-field-diff.txt`). 되돌림 RED: 선언 제거 → AttributeError 관측 후 복원(`red-revert-nlg004-schema.txt`). STRIP_KEYS 예외 행 2줄 추가 전 RED(2 failed)→ 후 GREEN(16 passed)(`nlg003-stripkeys-pre-red.txt`·`-post-green.txt`) — 키 추가의 필요·충분 모두 실증. 불변: `test_rsr_m4_rs1m_responses`·`test_response_contract`·`test_rsr_m1_denominator`·`test_rsr_characterization`·`test_golden_baseline` 70통과(`nlg003-immutable-tests.txt`).
- **M3·M4 프런트 [대조]**: 타입 `rs_missing_reason?` 추가(types/stage.ts 블록 끝). `StockTable.missingReason.test.tsx` 신규 7시험 — RED 4 failed(사유 렌더)·3 passed(불변) 관측(`red-m3-m4.txt`). GREEN — RS 칸: 사유 있으면 `data-testid="rs-reason-cell"` span(툴팁 지도 `RS_REASON_TITLE`), 없으면 기존 MetricCell. 52W고 칸: `=== null`만 `data-testid="high52-reason-cell"` "계산 불가", undefined·false·true는 기존 `–`·`–`·`●`. 되돌림 RED 3건 관측·복원: RS 칸 분기 제거(3 failed), 52W고 3항 복원(1 failed), 배지 조건 `&& !c.rs_missing_reason` 추가(1 failed)(`red-revert-nlg005-rscell.txt`·`red-revert-nlg007-52w.txt`·`red-revert-nlg008-badge.txt`). 최종 7 passed(`green-m3-m4-final.txt`).
- **M5 컨테이너 [대조][HARD §A.4]**: `StockExplorer.missingReason.test.tsx` 신규 3시험 — api/stage `fetchStageOverview` 대역 + TabContext·SelectionContext 대역(`StockExplorerPbgThresholds.test.tsx` 선례), AnalysisParamsProvider·DataLoadProvider로 감싸 실제 StockExplorer·StockTable을 그려 응답→칸 도달 확인. 되돌림 RED: StockTable prop에 `({ rs_missing_reason, ...rest }) => rest` 매핑 → 컨테이너 2 failed + 자식 단위 7 passed 공존 관측(컨테이너 시험 필요성 실증) 후 복원(diff 0줄)(`red-revert-nlg006-container.txt`).
- **M6 회귀·타입·라이브**: 아래 §E.3 표 참조.

### AC 판정 매트릭스

| AC | 판정 | 증거 |
|---|---|---|
| AC-NLG-001 | PASS | RED(`red-m1-nlg001.txt`)→GREEN 5 passed(`green-m1-final.txt`), 되돌림 RED(`red-revert-nlg001-halted.txt`) |
| AC-NLG-002 | PASS | 라이브 집합 동치 105/37/9·교집합 ∅·합집합=M(`nlg002-live-pass.txt`), 되돌림 RED(I 0/37·E 46/9 DIFF, `nlg002-live-revert-red.txt`) |
| AC-NLG-003 | PASS | STRIP_KEYS 전 RED→후 GREEN(`nlg003-stripkeys-*.txt`), `rsr_m4` 불변 통과 |
| AC-NLG-004 | PASS | 필드 차집합(추가 1건·기본값 None, `nlg004-field-diff.txt`), 되돌림 RED(`red-revert-nlg004-schema.txt`) |
| AC-NLG-005 | PASS | RED 4 failed(`red-m3-m4.txt`)→GREEN, 되돌림 RED(`red-revert-nlg005-rscell.txt`) |
| AC-NLG-006 | PASS | 컨테이너 3 passed(`green-m5-final.txt`), 되돌림 RED 컨테이너 2 failed+단위 GREEN(`red-revert-nlg006-container.txt`) |
| AC-NLG-007 | PASS | RED→GREEN, 되돌림 RED(`red-revert-nlg007-52w.txt`), er2-screens missing 9 유지(18파일 회귀 통과) |
| AC-NLG-008 | PASS | 기존 종목 표 시험 전부 통과(18파일 111통과, `final-vitest-front.log`), 배지 되돌림 RED(`red-revert-nlg008-badge.txt`) |
| AC-NLG-009 | PASS | `git diff --name-only`에 금지 파일 0건, 운영 DB 해시·mtime 시작/종료 동일(`db-hash-start/end.txt`) |
| AC-NLG-010 | PASS | `test_rsr_m1_denominator`·`test_rsr_characterization` 변경 없이 통과(`nlg003-immutable-tests.txt`) |
| AC-NLG-011 | PASS | RED→GREEN 5 passed(열 부재 2형태 픽스처 + 열 부재 플래그 판정) |
| AC-NLG-012 | PASS | tsc app 0건·test 0건(`t41_tsc_app/test_end.txt`) |
| AC-NLG-013 | PASS | 변경 파일이 §C-2 허용 목록 안(아래 범위 점검), run 단계 CHANGELOG 0건 |
| AC-NLG-014 | 미관측 | 병합 뒤 리더 몫(작업자 서버 기동 금지) — Gaps 기록 |

### 회귀 비교 (기준선 대비)

- `pytest tests`: 기준선 1,273 passed·1 skipped·95 deselected·1 xpassed·실패 0 → 최종 **동일**(`final-tests-py.log`·`m6-tests-compare.txt`)
- `pytest backend/tests`: 기준선 4 failed·742 passed·8 skipped·52 errors → 최종 **4 failed·744 passed·8 skipped·52 errors** — 실패·오류 집합 56줄 diff 없음(동일), 통과 +2는 신규 시험 2건(`m6-backend-compare.txt`)
- vitest 대상(StockExplorer 전체 + er2-screens): 기준선 16파일 101통과 → 최종 18파일 111통과(신규 2파일 10시험), 기존 실패 0
- tsc: app 0건·test 0건(기준선과 동일)

### 범위 점검 (AC-NLG-013)

`git diff --numstat 74811dd`(session-memo.md 제외 — 커밋하지 않는 훅 추적 파일): `backend/schemas/stage.py` +5/−1(Literal 임포트 교체), `backend/services/stage_service.py` +60/−3(확장 쿼리 재구성 — plan이 정한 변경), `backend/tests/test_price_badges_api.py` +2/0, `backend/tests/test_stage_service.py` +136/0, `backend/tests/test_value_leaders_api.py` +2/0, `frontend/src/components/StockExplorer/StockTable.tsx` +34/−2(RS 칸 1줄·52W고 1줄 교체 — plan이 정한 변경), `frontend/src/types/stage.ts` +4/0, 신규 시험 2파일. 허용 목록 밖 파일 0건, 금지 파일(daily·weekly·meta_service·stage_classifier·ChartGrid·settings.json) 0건.

## §E.3 Run-phase Audit-Ready Signal

- run_status: audit-ready
- run_complete_at: 2026-12-03
- run_base_sha: 74811dd
- 검증 명령(모두 워크트리 루트, HOME·AI_REPORT_GOOSE_HARNESS_DIR 임시 격리): `pytest tests -q --tb=no -rfE`, `pytest backend/tests -q --tb=no -rfE`, `pytest backend/tests/test_stage_service.py -q`, `pytest backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py -q`(PBG/VLD_BASELINE_DIR 설정), `npm --prefix frontend run test -- src/components/StockExplorer src/components/common/__tests__/er2-screens.test.tsx`, `tsc --noEmit -p tsconfig.app.json`·`-p tsconfig.test.json`, 라이브 대조 스크립트(mode=ro)
- 증거 디렉터: `.moai/state/verify/session-bb9bdbc3-t41/`
- Gaps: AC-NLG-014(라이브 화면) 미관측 — 병합 뒤 리더 몫. 커버리지 수치 미측정 — acceptance가 요구하지 않음. AC-NLG-003의 관측 기준선은 캡처 스크립트로 새로 만들고 strip 전처리를 했음(동결 디렉터에 캡처 JSON 부재 — 위 M0 기록).
- Residual-risk: `_missing_reason`의 Volume NULL(열은 있고 값이 NULL) 종목은 halted를 내지 않고 insufficient_history로 떨어지는데, 독립 SQL 기대 집합의 3치 논리에서는 어느 집합에도 속하지 않는다 — 현재 운영 DB에는 그런 종목이 없음(합 151 = M 실증). DB에 NULL Volume이 생기면 재확인 필요.

## §E.4 Sync-phase Audit-Ready Signal

sync_commit_sha: a7a6502 (docs(SPEC-NEW-LISTING-GAP-001): t41 sync — CHANGELOG 항목과 3-phase close)
sync_complete_at: 2026-12-03
sync_scope: CHANGELOG.md [Unreleased] 항목 추가(t37 항목 보존), spec.md frontmatter status in-progress→completed(3-phase close), progress.md §E.4. plan.md·acceptance.md 본문은 고치지 않았다. PR 없음(공통 규칙 4 — push·main 병합은 리더 몫).

## 사전 확인 요약 (research.md)

| 항목 | 카드(11-30) | 측정(12-03, 데이터 12-01) |
|---|---|---|
| 일봉 `High52W` NULL | 41 | 39 (전부 250봉 미만, 코드 설계대로) |
| 주봉 RS 행 없음 | 154 | 153 (종목 151 = 거래정지 105 + 이력 부족 37 + `dropna` 부수효과 9; 지수 2) |
