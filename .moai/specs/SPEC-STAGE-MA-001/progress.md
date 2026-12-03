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
- **group_by=minor + stage_ma=30 동시 동작**: 라우터는 두 쿼리를 독립 받는다(`stage_ma` pattern `^(30|40)$` 422, `group_by` 기존 pattern). 분류·distribution·by_sector·all_stocks·stage2_candidates는 **모두 stage_ma 기준**, `group_by`는 종목별 거래대금 그룹 지표 단위만(t48 계약 그대로). 응답 루트에는 `stage_ma`(모델 필드, 항상)와 `group_by` echo(minor일 때만 라우터가 JSON 얹음)가 **독립 공존**한다. 함께 받는 시험: `backend/tests/test_stage_30w_api.py::TestStageMaWithGroupByMinor`(두 echo 공존 + 30주 분포 일관성) — 3개 시험.
- **stage_basis.ma_weeks 전달**: `price_badges._stage_basis`·`compute_price_badges`에 `ma_weeks: int = 40` 선택 인자(§C 6행 그대로). 예외 결측 경로(`missing_badges`)도 REQ-S30-009(D6: 근거 수치·기준 알림이 같은 응답 안에서 섞이지 않음)를 위해 `ma_weeks` 선택 인자를 받게 한다 — §C 6행 "그 밖의 함수는 수정 없음"의 예외 1건이며, 30주 응답의 결측 배지까지 "40주선"으로 표시되는 오류를 막는다.

### M1 — 엔진 (커밋 당시 워크트리)

- `my_chart/analysis/stage_ma.py` 신설: `prev_n_grid_date`(위치 기준 N칸 전), `load_sma30_classification_inputs`(기준일·16칸 전 2회 일괄 질의, 사유 코드 5종), 상수 `SLOPE_PREV_GRID_STEPS=16`·`MA_WEEKS_CHOICES=(30,40)`.
- `stage_classifier.py`: `_load_stocks_for_classification(conn, date, ma_weeks=40, grid_dates=None)`, `classify_all(db_path, date, ma_weeks=40)`, `screen_stage2_entry(db_path, date, ma_weeks=40)` — 40주 기본 경로는 기존과 바이트 동일. `_screen_from_stocks` 추출(40주·30주 조건 검사 공유). `classify_stage_or_none`에 기울기 결측 검사 추가(REQ-S30-006 D7 — 40주 로더는 0.0 접기라 이 검사에 안 걸림).
- TDD: `tests/test_stage_ma.py` 17 시험. RED 관측: 수집 오류(모듈 부재) → 구현 후 17 passed.
- **AC-S30-001 되돌림 RED**: `SLOPE_PREV_GRID_STEPS = 16 → 4` → `FAILED tests/test_stage_ma.py::TestSlopePrev16Grid::test_slope_is_position_16_bars_not_112_days` (1 failed) → 복원(16) → 17 passed.
- **AC-S30-002 되돌림 RED**: 로더 SELECT `sp.SMA30` → `sp.SMA40` → `FAILED ...::TestMaWeeks30Classification::test_ma30_reads_sma30_and_16bar_slope` (1 failed) → 복원, diff 0.
- **AC-S30-005 되돌림 RED**: (라) 분기 제거 + `float(prev or 0.0)` 접기 → `FAILED TestUnclassifiedPaths::test_reference_sma30_null_is_unclassified` 등 **3 failed** → 복원, diff 0.
- **AC-S30-008 되돌림 RED**: prev 조회를 종목별 `SELECT … WHERE Name = ?` 루프로 → `FAILED TestQueryCountBatched::test_query_count_independent_of_stock_count` (1 failed) → 복원, diff 0.

### M2 — 서비스·라우터·스키마 (커밋 5860c06)

- `schemas/stage.py`: 응답 루트 `stage_ma: int = 40`(REQ-S30-002), `StageBasisModel.ma_weeks: int = 40`(REQ-S30-009 D6).
- `routers/stage.py`: `stage_ma: str = Query(default="40", pattern="^(30|40)$")` + int 변환. `Literal[30,40]` 미채용(plan §C 4행 감사 프로브 근거 유지). group_by echo와 stage_ma echo는 독립 공존.
- `stage_service.py`: `get_stage_overview(..., stage_ma=40)` — 30주 로더에 격자 전달, 후보 선별에 ma_weeks 전달, `_apply_price_badge_fields(..., ma_weeks)` 배선.
- `price_badges.py`: `_stage_basis`·`compute_price_badges`·`missing_badges`에 `ma_weeks` 선택 인자.
- `backend/tests/test_stage_30w_api.py` 14 시험(AC-003·004·006·007·009 + group_by 조합 3). RED 관측: `get_stage_overview() got an unexpected keyword argument 'stage_ma'` 등 14 failed → 구현 후 14 passed.
- **기존 시험 예외 행 1건(acceptance §2.3 절차)**: `tests/test_price_badges.py::test_missing_badges_reason_bundle` — stage_basis 순회 단언이 새 정수 키 `ma_weeks`에서 TypeError. §2.3 "그 밖에 grep에 걸린 … 수정이 필요하면 그 파일·단언 한 줄을 progress에 적고 이 표에 올린다"에 따라 `elif key == "ma_weeks": assert metric == 40` 분기 추가.
- **AC-S30-003 되돌림 RED**: 라우터 default `"40"→"30"` → `FAILED TestStageMaWithGroupByMinor::test_minor_only_keeps_t48_contract` (1 failed) → 복원.
- **AC-S30-004 되돌림 RED**: pattern `"^(30|40)$"→"^\d+$"` → `FAILED TestValidationAndEcho::test_invalid_values_are_422` (1 failed) → 복원.
- **AC-S30-006 되돌림 RED**: 후보 선별 ma_weeks 전달 제거 → `FAILED TestSingleBasis::test_all_surfaces_use_stage_ma_30` (1 failed) → 복원.
- **AC-S30-007 되돌림 RED**: `compute_price_badges` 내 `_stage_basis(row, ma_weeks)` → `_stage_basis(row)` → `FAILED TestStageBasisFollowsSelection::test_ma30_basis_is_sma30_with_ma_weeks` (1 failed) → 복원.
- **AC-S30-009 되돌림 RED**: 모듈 전역 `_STAGE_MA` 오염 시나리오(stage_classifier 전역 + 로더가 전역 읽기 + stage_ma=30 서비스가 전역을 30으로 오염) → `FAILED TestOutsideResponsesUntouched::test_sector_responses_unchanged_after_stage_ma_30` (1 failed) → git checkout 복원, diff 0. (첫 시도의 `ma_weeks = ma_weeks or _STAGE_MA` 패치는 40이 truthy라 전역을 안 읽어 RED 미관측 — 패치를 `if ma_weeks == 40: ma_weeks = _STAGE_MA`로 고쳐 관측.)

### M3 — 프런트 API·컨텍스트·타입

- `api/stage.ts`: `fetchStageOverview(groupBy?, stageMa?)` — 30일 때만 `stage_ma` 쿼리, minor일 때만 `group_by` 쿼리(둘 독립).
- `types/stage.ts`: `StageBasis.ma_weeks?: 30|40`(부재 40 취급), `StageOverviewResponse.stage_ma?: 30|40`.
- `AnalysisParamsContext.tsx`: `stageMa`·`setStageMa`·`STAGE_MA_KEY`('mychart.stageMa')·localStorage 저장·복원·오염값('35'·'abc'·접근 예외) 40 접기. 복원은 마운트 시 1회(첫 stage 조회가 저장값 기준 — AC-S30-013 (나) 되돌림의 RED 근거).
- 새 시험: `stage.stageMa.test.ts`(6) + `AnalysisParamsContext.stageMa.test.tsx`(6). RED 관측: 9 failed + 2 errors(stageMa·STAGE_MA_KEY 미존재) → 구현 후 12 passed.
- **AC-S30-010 되돌림 RED**: API 조건 `stageMa === 30` → `stageMa === 30 || stageMa === 40` → `1 failed`(stageMa=40 쿼리 없음 단언) → 복원.
- **AC-S30-011 되돌림 RED**: 복원 검증 제거(`Number(raw) as StageMaWeeks`) → `2 failed`('35' 케이스) → 복원.

### M4 — 토글·세 화면 배선·근거 문구

- `StageDistributionBar.tsx`: 선택 prop `stageMa`·`onStageMaChange`, 토글 버튼 2개(`data-testid="stage-ma-toggle-{40|30}"`)·상태 라벨(`stage-ma-basis-label`, "Stage 기준 30주선/40주선") — prop 없으면 렌더 안 함(이전 모양 불변).
- `StockExplorer.tsx`: 쿼리 키 `{groupBy, stageMa}`, `fetchStageOverview(groupBy, stageMa)`, 토글에 전역 stageMa·setStageMa 전달(부모 배선).
- `ChartGrid.tsx`: `useAnalysisParams().stageMa` → `fetchStageOverview(…, stageMa)`, 의존 배열 `[dataVersion, groupBy, stageMa]`.
- `MarketOverview.tsx`: `useAnalysisParams().stageMa` → `fetchStageOverview(undefined, stageMa)`, 의존 배열 `[dataVersion, stageMa]`.
- `priceBadges.ts`: `stageCellTitle` 근거 문구 장기선 라벨을 `ma_weeks`로(30주 응답 "30주선", 부재 "40주선").
- 새 시험 3파일(StockExplorer 5·ChartGrid 3·MarketOverview 2 = 10). RED 관측: 9 failed → 구현 후 10 passed.
- **기존 시험 수정(acceptance §2.3 예외 행 — "useAnalysisParams 예외 — Provider 래퍼 추가 한 줄")**: ChartGrid 5파일·MarketOverview 3파일에 `useAnalysisParams` 모의 추가(기본 40주), `SectorExploreApp.test.tsx` 1곳에 `AnalysisParamsProvider` 래퍼 추가(Provider-less ChartGrid 직접 렌더 시험), `ChartGrid.minor.test.tsx`의 t48 인자 단언 2곳에 stageMa 인자 반영(`toHaveBeenLastCalledWith(undefined)` → `(undefined, 40)` 등 — fetchStageOverview가 2인자가 된 필연적 수정).
- **AC-S30-012(가) 되돌림 RED**: StockExplorer fetch에서 stageMa 인자 제거 → **5 failed** → 복원.
- **AC-S30-012(나) 되돌림 RED**: `basisLabel` "40주선" 하드코딩 → **1 failed** → 복원.
- **AC-S30-013(가) 되돌림 RED**: ChartGrid effect 의존에서 stageMa 제외 → **1 failed** → 복원.
- **AC-S30-013(나) 되돌림 RED**: 복원을 마운트 후 effect로 → **2 failed**(첫 호출 30 단언) → 복원.
- **AC-S30-013(다) 되돌림 RED**: MarketOverview effect 의존에서 stageMa 제외 → **1 failed** → 복원.
- **AC-S30-014 되돌림 RED**: Provider 기본값 30 → **3 failed**(NthCalledWith(1,'major',40)) → 복원.

### M5 — 30주 분포 실측 + 전체 회귀

- **30주 분포 실측(운영 DB 읽기 전용 — 서비스 함수 직접 호출, 서버 기동 없음)**:
  - DB: `/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db` (기준일 **2026-12-02**), `get_stage_overview(DB)` vs `get_stage_overview(DB, stage_ma=30)`.
  - 40주: S1=43 S2=341 S3=43 S4=2088 미분류=22 total=2537 / 후보 10
  - 30주: S1=42 S2=491 S3=21 S4=1958 미분류=25 total=2537 / 후보 16
  - **바뀐 종목 228**(plan 실측 225와 같은 규모 — 같은 기준일 측정에서 +3), 방향별: 4→2 155·2→4 23·3→2 19·3→4 13·4→3 6·2→3 4·4→None 3(D7 탈락 3종목)·1→2 3·그 외.
  - Stage 2 증가: 341→491(**+150 — plan·spec §5 D5 실측과 정확히 일치**).
  - 30주 분류 불가 25(40주 22 대비 +3) — 사유 전부 `insufficient_history`(t49 형식과 동일, D7 결정 확인).
- **기존 시험 예외 2건(acceptance §2.3·카드 지시 절차)**:
  - `tests/test_price_badges.py::test_missing_badges_reason_bundle` — `elif key == "ma_weeks": assert metric == 40` 분기 추가(위 M2 기록).
  - **t48 골든 갱신**(카드 지시 "t48 골든…이 깨지면 SPEC 변경 허용 목록에 넣고 바뀌는 단언을 progress.md에 한 줄씩 적은 뒤 고친다"): `tests/fixtures/golden/minor-groups/default-keysets.json`의 `stage_overview.root_keys`에 `"stage_ma"` 1행 추가(REQ-S30-002의 새 루트 키). t49의 `stage_missing_reason` 토큰 추가 선례와 같은 형태. 갱신 뒤 `backend/tests/test_group_by_api.py` 16 passed.
- **AC-S30-016 되돌림 RED 관측(전체 pytest, 라우터 default "40"→"30" 상태)**: **35 failed·52 errors** — 정상 최종(7 failed·52 errors) 대비 **새 실패 28건**(사라진 실패 0). 예: `test_group_by_api.py::test_ac_smg_008_default_stage_overview_keys_equal_golden`(골든 키·분류 값 불일치), `test_ac_smg_024_no_new_key_anywhere_in_default_raw_json`, `test_stage_30w_api.py::TestStageMaWithGroupByMinor::test_minor_only_keeps_t48_contract`, `test_price_badges_api.py::test_stage_basis_ac001`, `test_value_leaders_api.py::test_response_shape_and_meta_ac016` 등 라우터 기본 응답 계약 전반이 RED. 전체 목록: `.moai/state/verify/t50-w6/ac016-reverted-failset.txt`. 복원(default="40") 확인 후 통과.
- **AC-S30-015 되돌림 RED 관측**: `types/stage.ts`의 `stage_ma`를 필수로 → `tsc -p tsconfig.test.json` **13 errors**(모의들이 stage_ma 누락 위반 — TS2741) → 복원(optional) 뒤 두 설정 0/0.

### M5 — 회귀·타입 검사 결과

- pytest(전체): 정상 상태 최종 — **실패 7·오류 52**(기준선 실패 4·오류 52 대비 초과분 3건: `tests/test_registry.py` 2건은 병렬 부하 흔들림 — **단독 재실행 25 passed ×2회**(M0·M5) 비재현; `test_group_by_api.py::test_ac_smg_008…golden` 1건은 stage_ma 새 키로 깨진 t48 골든 — **골든 갱신으로 해소, 파일 전체 16 passed**). 골든 갱신 후 최종 실행은 아래 §E.3 참조.
- vitest(전체): **1,154 passed**, 수집 실패 1건(`e2e/preset-flow.spec.ts` — 기존). 기준선 1,132 + 새 시험 22(6+6+10) = 1,154 정확히 일치.
- tsc: tsconfig.app.json **0**·tsconfig.test.json **0**.

## §E.3 Run-phase Audit-Ready Signal

- run_status: complete
- run_complete_at: 2026-12-03
- 브랜치: WT-stage-30w-option (워크트리 /Users/byunjungwon/orca/workspaces/my_chart/t50)
- run 커밋: beb9585(M0)·8550a25(M1)·5860c06(M2)·5de3078(M3)·38710f3(M4) + sync 커밋(§E.4)
- AC 매트릭스(16/16 PASS — 되돌림 RED 관측 원문은 §E.2 각 M행):

| AC | 상태 | 되돌림 RED 관측 |
|----|------|----------------|
| AC-S30-001 | PASS | SLOPE_PREV_GRID_STEPS 16→4 → 1 failed |
| AC-S30-002 | PASS | 로더 SELECT SMA30→SMA40 → 1 failed |
| AC-S30-003 | PASS | 라우터 default 40→30 → 1 failed |
| AC-S30-004 | PASS | pattern 느슨화(^\d+$) → 1 failed |
| AC-S30-005 | PASS | (라) 분기 제거+NULL→0.0 접기 → 3 failed |
| AC-S30-006 | PASS | 후보 ma_weeks 전달 제거 → 1 failed |
| AC-S30-007 | PASS | _stage_basis(row) 40 고정 → 1 failed |
| AC-S30-008 | PASS | prev 조회 종목별 루프 → 1 failed |
| AC-S30-009 | PASS | 모듈 전역 _STAGE_MA 오염 → 1 failed |
| AC-S30-010 | PASS | API 조건 30만→30+40 → 1 failed |
| AC-S30-011 | PASS | 복원 검증 제거 → 2 failed |
| AC-S30-012 | PASS | (가) 배선 제거 → 5 failed·(나) 문구 하드코딩 → 1 failed |
| AC-S30-013 | PASS | (가) 의존 제거 1·(나) effect 복원 2·(다) MO 의존 제거 1 failed |
| AC-S30-014 | PASS | Provider 기본 30 → 3 failed |
| AC-S30-015 | PASS | types stage_ma 필수화 → tsc test 13 errors |
| AC-S30-016 | PASS | 라우터 default 30 → 전체 pytest 새 실패 28건(35 failed) |

- 모든 되돌림은 복원 뒤 `git diff` 0줄 확인(§E.2 각 행)·복원 후 GREEN 재확인.
- 기본 응답 불변: stage_ma 생략 응답은 t48 골든 키 집합 + `stage_ma` 1키만 갱신(REQ-S30-003 — 새 키는 SPEC이 정한 것).
- 신규 시험: 파이썬 31건(tests/test_stage_ma.py 17 + backend/tests/test_stage_30w_api.py 14), 프런트 22건(api 6·context 6·컴포넌트 10).
- 범위: 변경 파일이 acceptance §2.1·§2.2·§2.3 + 카드 지시 허용(t48 골든) 안 — `git diff --numstat main..HEAD` 공유 파일 삭제 열은 SPEC이 정한 배선·추출·래퍼 재들여쓰기 값.

## §E.4 Sync-phase Audit-Ready Signal

- sync_status: complete
- sync_complete_at: 2026-12-03
- sync_commit_sha: pending-backfill-t50
- sync 산출물: CHANGELOG.md t50 항목, progress §E.3·§E.4, spec frontmatter `status: completed` + version 1.0.0 + HISTORY
- PR 없음(카드 지시 — 커밋까지만, push·PR·main 병합은 리더)
- 공통 규칙 준수: 개발 서버 미기동·운영 DB 읽기 전용만 사용·`.claude/settings.json` 미변경·git add 명시적 경로·session-memo 미커밋·`--no-verify` 문자열 미사용(커밋 게이트 통과 — M2 커밋에서 gate 실패 1회는 기존 시험 깨짐 발견으로 정상 작동, 수정 후 통과)
