# SPEC-NEW-LISTING-STAGE-001 — 인수 기준 (acceptance.md)

> 검증 층이다. 각 항목은 `Given / When / Then`이고 명령 또는 관측으로 이진 판정한다. 요구사항은 spec.md §3 `REQ-NLS-NNN`이 가진다. 인수 기준 12개(Tier M 상한 16). 사용자 결정 Q1~Q4는 확정 전이다(plan.md). 결정이 권장안과 다르면 해당 AC의 기대값만 바뀐다.

---

## §A 읽는 법과 규칙

1. **실행 환경.** 백엔드: `PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"` 후 `"$PY" -m pytest <파일>`. 프런트: `npm --prefix frontend run <script> -- <경로>` 또는 `npx vitest --root frontend`(저장소 루트 직접 실행은 `.claude/worktrees` 시험이 섞인다). 타입 검사는 `frontend`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`(루트 `-p .`는 빈 통과). 파일 경로는 절대 경로나 `--prefix`를 쓴다(Bash cwd가 호출 간 유지된다).
2. **`[대조]`.** 되돌릴 한 줄을 적용한 코드에서 **실제 RED가 관측**돼야 한다("시험을 썼다"가 아니라 "되돌렸더니 RED를 봤다", lessons #9). 절차: 되돌림 적용 → 시험 실행·RED 출력 저장 → 복원 → GREEN → `git status --short`로 복원 증명. 기대값과 실제값을 같은 식에서 만들지 않는다. 가능하면 차집합 = ∅.
3. **`[불변]`.** 지금도 통과하고 수정 뒤에도 통과해야 한다. RED가 없는 것이 정상이다.
4. **[HARD] 컨테이너 렌더 규칙.** 새 응답 값(`stage: null`, `stage_missing_reason`)을 화면까지 잇는 요구사항(REQ-NLS-009~012)은 **그 값을 받아 `StockTable`에 넘기는 부모 `StockExplorer`를 그려서** 확인한다. 대역은 API 모듈(`api/stage`)과 컨텍스트(`TabContext`·`SelectionContext`)뿐이다(`StockExplorerPbgThresholds.test.tsx:14-24` 선례). 푸터 게시 값을 단언하는 시험은 `ScreenContext` 게시 spy도 대역에 넣는다(`StockExplorerWeakBase.test.tsx` 선례, `StockExplorer.tsx:17,42`). `StockTable`은 대역으로 바꾸지 않는다. 자식에 prop을 직접 넘기는 단위 시험은 보조다.
5. **밀폐.** 백엔드 시험은 `tmp_path` 임시 SQLite만 쓴다. 운영 `Output/*.db`는 라이브 대조(AC-NLS-008·009)만 `mode=ro`로 연다. 서버(`launch-dev.sh`·uvicorn·vite)를 띄우지 않는다. 운영 DB·테마 캐시에 쓰지 않는다.
6. **`[관측]`.** 현행 거동을 아직 읽지 못해 run이 처음 관측해 기록한다. 기대와 다르면 코드 결함이 아니라 SPEC 전제의 변경으로 보고한다.
7. **증거 위치.** `.moai/state/verify/<session>/`(`/tmp` 금지). 기준 커밋 `BASE`는 M0의 `git rev-parse HEAD`. 증거는 요약만 복사.
8. **기준선.** main `32c8772`: backend/tests + tests 실패 4·오류 52(목록 `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t46-fail-set.txt` — 기본 체크아웃, 읽기 전용, 존재 확인함), vitest 1078 통과(`e2e/preset-flow.spec.ts` 수집 실패 1건은 기존), tsc app·test 오류 0.

---

## §B 인수 기준

### AC-NLS-001 — 분류 불가 종목이 `all_stocks`에 들어오고 Stage만 null이다 (REQ-NLS-001·002·003) `[대조]`

- **Given** 임시 주봉 DB: 정상 종목(SMA10·SMA40 있음) 1, `SMA40` NULL 종목 1, `SMA10`·`SMA40` 둘 다 NULL 종목 1, **`SMA10`만 NULL이고 `SMA40`은 있는 종목 1**(기존 시험 픽스처 "결측1"과 같은 형태 — `classify_stage_or_none`이 None을 돌려주는 경우).
- **When** `get_stage_overview(db_path)`의 `all_stocks`를 본다.
- **Then** 네 종목 모두 `all_stocks`에 있다. 정상은 `stage` 1~4 정수·`stage_missing_reason is None`. 나머지 셋은 `stage is None`, `stage_detail is None`, `stage_missing_reason == "insufficient_history"`. `stage2_candidates`에는 분류 불가 종목이 없다.
- **되돌림 한 줄:** `stage_service.py` 제외 분기(`if stage_val is None: continue`)를 복원한다. 기대: 분류 불가 종목 단언 RED.
- 시험 위치: `backend/tests/test_stage_service.py`(기존 파일에 함수 추가).

### AC-NLS-002 — 거짓 0이 나가지 않는다 (REQ-NLS-004) `[대조]`

- **Given** AC-NLS-001의 DB에 `SMA10`만 NULL·`CHG_1M` NULL인 분류 불가 종목을 더한다.
- **When** 응답을 본다.
- **Then** 그 종목의 `sma200`은 `None`, `sma50`은 SMA10이 없으면 `None`·있으면 그 값(소수 둘째 자리), `chg_1m`은 `CHG_1M`이 NULL이면 `None`. 정상 종목의 세 필드는 지금과 같은 값(변경 전 같은 입력으로 만든 기대값 대신 입력 행에서 독립 계산).
- **되돌림 한 줄:** `float(stock.get("SMA40", 0.0) or 0.0)`로 복원. 기대: `sma200 is None` 단언 RED(0.0이 나옴).

### AC-NLS-003 — 서버 집계 분모가 변하지 않는다 (REQ-NLS-006·007) `[불변]`

- **Given** AC-NLS-001의 DB (분류 가능 N개 + 분류 불가 K개).
- **When** `distribution`, `by_sector`, 그리고 `market=kospi|kosdaq` 응답을 본다.
- **Then** `distribution.unclassified_count == K`, `stage1+..+stage4+unclassified_count == total == N+K`, `len(all_stocks) == N+K`, `by_sector` 모든 항목에서 합계 항등식 성립. `all_stocks` 중 `stage is None`인 종목 수 == `unclassified_count`(시장 필터에서도 시장별로 동일). 기존 AC-SAG-027 시험(`test_stage_service.py:98-124`)이 그대로 통과한다.
- **RED 없음이 정상:** 이 AC는 지금도 통과하고 수정 뒤에도 통과해야 하는 `[불변]`이다(분모 계산이 `all_stocks`가 아니라 `raw_stocks`에서 일어나므로). 변경 전(BASE)·후 모두 `distribution`·`by_sector`·`stage2_pct` 시험(`test_stage_service.py:98-124`, `test_sector_detail_service.py:182`)이 GREEN임을 출력으로 저장한다. 변경 후 `all_stocks`의 null-stage 수 == `unclassified_count` 항등식은 AC-NLS-001과 함께 새 단언으로 둔다.

### AC-NLS-004 — 분류된 종목 응답이 `stage_missing_reason: null` 추가 외에는 바뀌지 않는다 (REQ-NLS-014) `[불변]`

- **Given** 동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/weekly.db`와 M0에서 **변경 전(BASE) 코드**로 캡처한 `/api/stage/overview`(`all_stocks`·`stage2_candidates`·`distribution`·`by_sector`) JSON(`.moai/state/verify/<session>/stage-overview-base.json`). 환경 변수 `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 유무와 무관하게 이 캡처가 기준이다.
- **When** 변경 후 같은 픽스처로 같은 응답을 만들어, `stage is not None`인 종목만 골라 BASE 응답과 종목별로 비교한다.
- **Then** (a) 분류된 종목의 모든 필드가 `stage_missing_reason`을 제외하고 BASE와 같다(차집합 = ∅), (b) `stage2_candidates`·`distribution`·`by_sector`가 BASE와 완전히 같고, (c) 신규로 늘어난 행은 모두 `stage is None`이며 그 수 == 24(픽스처 측정치 — 단언은 `unclassified_count`와의 동치). 환경 변수 기준선 시험(`test_price_badges_api.py:142-144` 등)은 있으면 돌려 결과를 증거에 기록하고, **skip은 통과로 세지 않는다**(skip이면 위 (a)~(c)가 REQ-NLS-014의 유일한 검증이다). `tests/test_rsr_m4_rs1m_responses.py`·`tests/test_response_contract.py`는 분류된 종목 부분집합 기준으로 통과한다.

### AC-NLS-005 — 컨테이너를 그려 null 행이 Stage 칸에 `—`로 나온다 (REQ-NLS-008·009·012) `[대조]`

- **Given** `api/stage` 대역이 `all_stocks`에 정상 1행(`stage: 2`, `stage_detail: "Stage 2 Entry"`)과 분류 불가 1행(`stage: null`, `stage_detail: null`, `stage_missing_reason: "insufficient_history"`)을 돌려준다.
- **When** `StockExplorer`(실제 `StockTable` 포함)를 그린다.
- **Then** 예외 없이 렌더된다. 분류 불가 행의 Stage 칸에 `—`와 클래스 `stage-badge--unclassified`가 있고 텍스트 "Snull"이 DOM 어디에도 없다. 툴팁에 "주봉 이력" 문구가 있다. 정상 행은 `S2`와 `★`가 그대로다. 푸터 게시 값 == 표 행 수 == 2.
- **되돌림 한 줄:** `StockTable.tsx` Stage 칸을 `S{c.stage}`로 복원한다. 기대: "Snull" 단언 RED. 두 번째 되돌림: `c.stage_detail.toLowerCase()`로 복원 → TypeError RED.
- 시험 위치: `frontend/src/components/StockExplorer/__tests__/StockExplorer.newListingStage.test.tsx`(신규).

### AC-NLS-006 — Stage 열 정렬에서 null 행이 항상 맨 뒤다 (REQ-NLS-010) `[대조]`

- **Given** AC-NLS-005 컨테이너에 정상 3행(S1·S2·S4)과 분류 불가 2행.
- **When** Stage 열과 `chg_1m` 열 머리글을 각각 눌러 오름·내림으로 정렬한다(총 4가지).
- **Then** 네 경우 모두 값이 null인 행(Stage null / `chg_1m` null)이 DOM 행 순서의 맨 뒤에 있다. 기본 정렬(`rs_12m` 내림차순)에서 `rs_12m = 0.0`인 신규 상장 행의 위치는 REQ-NLS-010 문장대로 맨 뒤쪽이며 null 규칙의 대상이 아님을 단언한다.
- **되돌림 한 줄:** 정렬 비교에서 null 처리 분기를 제거한다(`a[sortKey] ?? ''` 복원). 기대: 오름 또는 내림 중 한 방향에서 RED.

### AC-NLS-007 — Stage 필터와 "미분류" 막대가 일관된다 (REQ-NLS-011·012) `[대조]`

- **Given** AC-NLS-005 컨테이너(분포 `unclassified_count: 1`).
- **When** "미분류" 막대 클릭, Stage 2 막대 클릭, 필터 해제를 차례로 한다.
- **Then** 미분류: 표 1행(분류 불가), Stage 2: 표 1행(정상), 해제: 2행. `visibleRows` 길이와 푸터 게시 값이 각 경우 같다.
- **되돌림 한 줄:** `stockFilter.ts`의 `isUnclassified`가 `stage == null` 행을 통과시키지 않도록 바꾼다(예: `c.stage === 0`). 기대: "미분류" 클릭 시 0행으로 RED. (현행 결함 — 응답에 22행이 없어 빈 표 — 은 서버 쪽 AC-NLS-001·008의 되돌림 RED와 M0 [관측]이 증명한다.)

### AC-NLS-008 — 라이브: `all_stocks` 모집단이 독립 SQL 집합과 같다 (REQ-NLS-015) `[관측]` `[대조]`

- **Given** 운영 주봉·일봉 DB를 `file:...?mode=ro`로만 연다(run 검증 스크립트, 출력 증거 저장). 독립 SQL로 `U_exp` = 최신 주차 `stock_prices` ∖ 지수 중 `SMA10 IS NULL OR SMA40 IS NULL`, `M_exp` = `stock_meta` 행 수.
- **When** 서비스(`get_stage_overview`, 임시 복사본 또는 `mode=ro` 경로)의 응답 `all_stocks`를 읽는다.
- **Then** (a) `{name for s in all_stocks if s.stage is None} == U_exp`(차집합 = ∅ 양방향), (b) `{name for s in all_stocks} == A_exp` — `A_exp`는 독립 SQL(최신 주차 `stock_prices` ∖ 지수 행)의 이름 집합(차집합 = ∅), (c) `distribution`·`by_sector`가 변경 전(BASE 커밋 코드) 결과와 동일. `M_exp`(`stock_meta` 행 수)는 `len(all_stocks)`와 비교해 **관측으로만** 기록한다(일봉·주봉이 서로 다른 날짜에 갱신되면 달라질 수 있으므로 단언하지 않는다. 2026-12-02 측정: 2,537 == 2,537).
- **되돌림 한 줄:** 제외 분기 복원. 기대: (a)·(b) 집합 비교가 22개 차이로 RED.

### AC-NLS-009 — 22종목이 RS·거래대금·낙폭을 받는다 (REQ-NLS-005) `[관측]`

- **Given** AC-NLS-008의 라이브 응답.
- **When** null-stage 종목을 본다.
- **Then** 통과 기준: (a) null-stage 종목 전원 `rs_missing_reason == "insufficient_history"`(t41 재사용 확인, 하나라도 `None`이면 FAIL), (b) 전원 `close > 0`, (c) 전원 `stage_basis`·거래대금 관련 키가 응답에 존재(값이 결측이면 사유 코드로 채워진 것까지 허용 — `missing_badges` 사유 코드를 증거에 기록). 개수는 단언하지 않는다.

### AC-NLS-010 — 다른 소비처가 null을 견딘다 (REQ-NLS-013) `[불변]`

- **Given** `ChartGrid`·`SectorComparePanel` 계열 기존 시험(`ChartGrid.test.tsx`, `ChartGrid.integration.test.tsx`, `ChartGrid.perf.test.tsx`, `ChartCellPriceBadge.test.tsx`, `SectorExploreApp.test.tsx`).
- **When** 타입 완화 후 `tsc`와 해당 시험을 돌린다.
- **Then** 오류 0건·통과. `ChartGrid.tsx`의 `stageMap`이 null을 받으면 `stage ?? null` 경로로 간다는 것을 `ChartGrid` 컨테이너 시험 1건(`all_stocks`에 `stage: null` 포함)으로 확인한다.

### AC-NLS-011 — 타입 검사·회귀 기준선 (REQ-NLS-016) `[불변]`

- **When** `frontend`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`, `npm --prefix frontend run test`(또는 `npx vitest --root frontend`), `"$PY" -m pytest backend/tests tests`.
- **Then** tsc 두 설정 **오류 0건**, vitest 1078 통과 + 신규 시험 통과(기존 `e2e/preset-flow.spec.ts` 수집 실패 1건은 기존), 백엔드 **실패 집합이 기준선과 같거나 줄어든다**(`t46-fail-set.txt` 대비 차집합 = ∅, 단 `test_stage_service.py:81-92`는 의도된 변경이라 갱신 후 GREEN).

### AC-NLS-012 — 계약 변경 공지 (REQ-NLS-016) `[불변]`

- **When** sync 단계에서 `CHANGELOG.md`를 쓴다.
- **Then** `[Unreleased]`에 SPEC-ID 1회(`grep -c SPEC-NEW-LISTING-STAGE-001 CHANGELOG.md` == 1)와 spec §6 공지 문안(`stage`·`stage_detail`·`sma50`·`sma200`·`chg_1m` null 허용, `stage_missing_reason` 추가)이 들어간다.

---

## §C 변경 허용 목록 (예외 행)

기존 시험·파일 중 이 SPEC이 바꾸는 것. 그 밖의 기존 시험 파일은 수정하지 않는다.

| 파일 | 바뀌는 단언 / 변경 |
|---|---|
| `backend/tests/test_stage_service.py:81-92` `test_ac_sag_026_unclassified_excluded_with_stage_none` | "결측1/결측2가 `all_stocks`에 없다" → "있고 `stage is None`·`stage_missing_reason == 'insufficient_history'`". 함수명·docstring 갱신 |
| `backend/tests/test_stage_service.py` (파일 끝) | AC-NLS-001·002·003 시험 추가 |
| `backend/tests/test_price_badges_api.py`, `backend/tests/test_value_leaders_api.py` | `PBG_STRIP_KEYS`·`TV_STRIP_KEYS` 정의 다음 줄에 `\|= {"stage_missing_reason"}` 한 줄 추가(기존 줄 불변) |
| `frontend/src/components/StockExplorer/__tests__/StockExplorer.newListingStage.test.tsx` | 신규(AC-NLS-005~007) |
| `frontend/src/components/StockExplorer/__tests__/StockTable.test.tsx`, `StockTable.m4.test.tsx` | 픽스처가 `Stage2Candidate`를 만들므로 타입 완화로 컴파일은 그대로다. `stage_detail` null 행 단언이 필요하면 추가만(기존 줄 불변) — M0에서 `grep` 후 확정 |
| `frontend/src/types/__tests__/stage.test.ts`, `frontend/src/api/__tests__/stage.test.ts` | 계약 단언에 `stage: null` 케이스 추가만 |
| `frontend/src/components/ChartGrid/__tests__/ChartGrid.integration.test.tsx` | `all_stocks`에 `stage: null` 1행 추가 케이스(AC-NLS-010) |
| `tests/fixtures/golden/minor-groups/default-keysets.json`, `backend/tests/test_group_by_api.py::test_ac_smg_008_default_stage_overview_keys_equal_golden` | run M4에서 실제 깨짐이 관측됨 — `stage2_candidates_item_keys`·`all_stocks_item_keys` 목록에 `stage_missing_reason` 토큰 추가(정렬 위치 유지), note에 갱신 문구. counts·다른 키 목록은 불변. root_keys·distribution_keys·by_sector_item_keys는 깨지지 않았다(관측) |
| `backend/tests/test_sector_explore_api.py::test_ac_sex_011_drawdown_only_new_key_and_rounding` | run M4에서 실제 깨짐이 관측됨 — `:146` 단언의 제외 집합에 `stage_missing_reason` 토큰 추가(t42 `weak_base` 추가 선례와 같은 방식 — 키 하나만 더한다, BASE_KEYS·나머지 단언 불변) |
| `CHANGELOG.md` | sync가 쓴다 |

동결 픽스처(24행 분류 불가)를 쓰고 `all_stocks`를 읽는 시험은 **영향 대상**이다: `test_price_badges_api.py`, `test_weak_base_api.py`, `test_value_leaders_api.py`, `tests/test_response_contract.py`, `tests/test_period_returns.py`, `tests/test_rsr_m4_rs1m_responses.py`, `tests/test_sag_m6_router_wiring.py`, `tests/test_sectors_bubble_market_contract.py`, `tests/test_m6_gap_closure.py`. M0에서 변경 전 통과를 확인하고 M1 직후 RED 파일을 목록화해 이 표에 줄 단위로 올린다(분류된 종목 부분집합으로 좁히기). 입력 DB에 분류 불가 행이 없어 불변인 시험: `test_sector_explore_api.py`, `test_data_freshness_api.py`(M0에서 재확인).
