# SPEC-STAGE-MA-001 progress

## §E.1 Plan-phase Audit-Ready Signal

- plan_status: audit-ready
- plan_complete_at: 2026-12-03
- 카드: t50 (웨이브 6, aside 리뷰 F07)
- 기준 커밋: 7eb2796 (main 계열), 브랜치 WT-stage-30w-option
- Tier: M (REQ 15 / AC 16)
- 결정: D1~D7 사용자 확정 대기 ([NEEDS CLARIFICATION], spec §5). 작업자 권장안 전제로 작성
- run 순서: t48 → t49 → t50. M0에서 병합 main 재조회(plan §G.1)
- 사전 조사 증거: research.md
- plan-auditor: iter1 FAIL 0.69 → iter2 FAIL 0.88 → iter3 PASS 0.94 (Tier M 0.80). 보고서 `.moai/reports/plan-audit/SPEC-STAGE-MA-001-review-{2,3}.md`, 1차는 `SPEC-STAGE-30W-001-review-1.md` (git 미추적)

## §F Phase 4 Mode Selection

- Mode Selection — Decision: serial
- 근거: 코딩 중심 구현(SPEC §3 REQ 15개, 백엔드·프런트 다중 도메인이지만 마일스톤 간 의존). 카드 공통 규칙 7항(가능하면 이 세션에서 직접 구현)에 따라 orchestrator-direct serial로 진행. GLM 하위 에이전트 컨텍스트 한계 전례(교훈) 회피.

## §E.2 Run-phase Evidence

### M0 — 병합 main 재조회(plan §G.1)

- 병합: `git merge main` → **3ff90ad** (main 2064bf3 = t48 중분류 그룹 + t49 신규 상장주 Stage null 포함). 충돌 없음.
- `frontend/node_modules` 없음 → `npm --prefix frontend ci` 먼저 실행 완료.
- (1) §C 파일·줄 재확인 — 병합 main 기준:
  - `backend/services/stage_service.py` — `get_stage_overview(weekly_db_path, daily_db_path=None, market="all", group_by="major")` (:259). t48(66e293c)이 `group_by` 인자·`sector_minor_map`·`_apply_tv_fields(group_level=...)`를 추가했다. t49(3b25ece)가 all_stocks에 분류 불가 종목을 포함하고 `stage_missing_reason="insufficient_history"`를 채운다(:479).
  - `backend/schemas/stage.py` — `StageStock.stage: int | None`, `stage_detail: str | None`(:132-133), `stage_missing_reason: Literal["insufficient_history"] | None`(:179). t48은 스키마에 group 관련 필드를 추가하지 않았다(group_by echo는 라우터가 JSON에 얹음).
  - `backend/routers/stage.py` — t48이 `group_by: str = Query(default="major", pattern="^(major|minor)$")`를 추가하고 minor일 때만 `payload["group_by"]="minor"` echo(라우터 :38-42).
  - `frontend/src/types/stage.ts` — `stage: number | null`, `stage_detail: string | null`(:32-33), `stage_missing_reason?: 'insufficient_history' | null`(:73), 응답 루트 `group_by?: 'major' | 'minor'`(:161).
  - `frontend/src/components/StockExplorer/StockExplorer.tsx` — t48이 쿼리 키에 groupBy(:47), `fetchStageOverview(groupBy)`(:48)를 넣었다.
  - `frontend/src/components/ChartGrid/ChartGrid.tsx` — t48이 `groupBy` prop(:108)과 `fetchStageOverview(groupBy === 'minor' ? groupBy : undefined)`(:147), 의존 배열 `[dataVersion, groupBy]`(:183)을 넣었다. t49가 stageMap을 `Map<string, number | null>`로(:117).
  - `frontend/src/api/stage.ts` — **t48이 `fetchStageOverview(groupBy?: string | null)` 시그니처를 이미 추가**했다(:7). plan §C 8행의 단일 인자 전제는 여기서 갈린다.
- (2) t49 Stage null 형식 = `stage: null` + `stage_missing_reason: "insufficient_history"`(사유 Literal은 현재 1값). **D7 결정**: 30주 분류 불가 4경로(SMA10·SMA30 NULL / 기준일 인덱스 <16 / 16칸 전 행 없음 / 16칸 전 SMA30 NULL / SMA10 NULL)는 모두 t49와 **같은 형식**으로 나간다 — `stage=None` + `stage_missing_reason="insufficient_history"`. 사유 Literal 스키마 변경 없음(모두 "주봉 이력 부족"으로 귀결). 경로별 세분화는 엔진(`stage_ma.py`) 반환 사유로만 하고 응답 사유 필드는 1값 유지.
- (3) t48이 `get_stage_overview`에 `group_by` 인자를, `StockExplorer` 쿼리 키에 `groupBy`를 넣은 것 확인 — t50은 둘을 건드리지 않고 `stage_ma`만 얹는다.
- (4) 회귀 기준선(이 워크트리, 병합 3ff90ad 기준, 코드 수정 전 측정):
  - pytest `backend/tests tests`: **실패 6·오류 52** (리더 기준선 t49-fail-set.txt 56줄 = 실패 4·오류 52). 초과분 2건은 `tests/test_registry.py::TestGetStockRegistry::test_code_is_zero_padded_6_digits`, `::TestSectorLookup::test_summary_contains_sector_hierarchy` — 카드 지시의 병렬 부하 흔들림. **단독 재실행 `pytest tests/test_registry.py`: 25 passed** → 기준선 동일 취급.
  - vitest: **1,132 passed**, 수집 실패 1건(`e2e/preset-flow.spec.ts` — 기존). 리더 기준선과 동일.
  - tsc: tsconfig.app.json **0**, tsconfig.test.json **0**. 리더 기준선과 동일.
  - 증거: `.moai/state/verify/t50-w6/{baseline-pytest.txt,baseline-vitest.txt}`
- (5) `weekly.py` 스키마·운영 DB SMA30 열: research §2 그대로(30주 실측은 M5에서 서비스 함수 직접 호출로 재확인).

### M0 — 계약 확정 (카드 지시)

- **fetchStageOverview 시그니처**: `fetchStageOverview(groupBy?: string | null, stageMa?: 30 | 40 | null)` — stageMa는 **두 번째** 인자. REQ-S30-012의 "기존 호출·시험 보존"이 우선: t48 시험이 `fetchStageOverview('minor')`/`fetchStageOverview('major')` 위치 인자를 쓰고(`api/__tests__/groupBy.test.ts:50-54`, `ChartGrid.minor.test.tsx:217-219`), 첫 인자를 stageMa로 바꾸면 그 시험들이 깨진다(공통 규칙 12항 — 예외 행 밖 기존 시험 수정 금지). AC-S30-010의 단일 인자 표기(`fetchStageOverview(40)`)는 이 순서로 적응한다: 새 시험은 `fetchStageOverview(undefined, 40)` / `fetchStageOverview(undefined, 30)` 형태로 같은 본질(30일 때만 `stage_ma` 쿼리)을 단언한다.
- **group_by=minor + stage_ma=30 동시 동작**: 라우터는 두 쿼리를 독립 받는다(`stage_ma` pattern `^(30|40)$` 422, `group_by` 기존 pattern). 분류·distribution·by_sector·all_stocks·stage2_candidates는 **모두 stage_ma 기준**, `group_by`는 종목별 거래대금 그룹 지표 단위만(t48 계약 그대로). 응답 루트에는 `stage_ma`(모델 필드, 항상)와 `group_by` echo(minor일 때만 라우터가 JSON 얹음)가 **독립 공존**한다. 함께 받는 시험: `backend/tests/test_stage_30w_api.py::test_stage_ma_30_with_group_by_minor`(두 echo 공존 + 30주 분포 일관성).
- **stage_basis.ma_weeks 전달**: `price_badges._stage_basis`·`compute_price_badges`에 `ma_weeks: int = 40` 선택 인자(§C 6행 그대로). 예외 결측 경로(`missing_badges`)도 REQ-S30-009(D6: 근거 수치·기준 알림이 같은 응답 안에서 섞이지 않음)를 위해 `ma_weeks` 선택 인자를 받게 한다 — §C 6행 "그 밖의 함수는 수정 없음"의 예외 1건이며, 30주 응답의 결측 배지까지 "40주선"으로 표시되는 오류를 막는다.
