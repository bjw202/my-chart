# SPEC-SECTOR-EXPLORE-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

plan_status: audit-ready
plan_complete_at: 2026-12-03
plan_artifacts: spec.md, plan.md, acceptance.md, research.md (tier: M)
plan_revision: 0.2.1 (0.2.0 위에 plan-audit iter-3 D14 형제 plan 줄 번호 인용 제거·개정 뒤 사실 반영, D16 덧붙임 확인을 numstat으로 교체, D17 중첩 상태 폴더 삭제)
decisions_resolved: Q1~Q9 모두 A안으로 확정(2026-12-03, 리더, 근거=작업자 권장안, 사용자 위임 — 사용자가 직접 고른 것은 아님). 확정 내용은 plan.md §G와 spec.md §2. 남은 사람 관문은 Implementation Kickoff Approval(리더가 받음)
run_precondition: 웨이브 A(t39·t40·t41 동시, t42는 A 병합 뒤) 안에서 공유 파일 병합 순서는 리더가 정함(plan.md §F, 덧붙이기 전용), run 첫 작업으로 plan.md §E M0 기준선과 §C 점검
unverified: 실행 검증 없음(코드 변경 없음). acceptance.md 마지막 문단과 research.md §R7·§R8 참조. 형제 plan(t39·t41·t42)의 개정 뒤 상태는 plan-audit iter-3의 확인에 의존하며 작성자가 직접 다시 읽지 않았다 — run M0가 재확인

## §E.2 Run-phase Evidence

### M0 — 변경 전 기준선 (2026-12-03, HEAD f6ecbb85ba2de3a9717a124d9ccff6807aa583a0)

- **node_modules 준비**: `npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t40/frontend ci` — 종료 코드 0.
- **백엔드 전체**(`HOME·AI_REPORT_GOOSE_HARNESS_DIR`를 임시 디렉터리로 격리, 워크트리 루트에서 1회 호출):
  `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest backend/tests tests -q`
  → `6 failed, 2013 passed, 9 skipped, 95 deselected, 1 xpassed, 1 warning, 52 errors in 173.86s (exit 1)`
  - 실패·오류 id 목록: `.moai/state/verify/d0b2dac4-t40/baseline-backend.txt`(58행)
  - 구성: backend/tests 4 failed + 52 errors(리더 기준값과 동일), tests/ 2 failed(`tests/test_registry.py` 2건 — 리더 기준값 "tests/ 실패 0"과 다름. 격리 환경 차이로 추정하며 원인 미규명. AC-SEX-015(a) 비교는 이 M0 집합 기준이므로 판정에는 영향 없음)
- **프론트 전체**: `npm --prefix frontend run test` → `Test Files 1 failed | 115 passed (116)`, `Tests 984 passed (984)`. 실패 파일은 `e2e/preset-flow.spec.ts` 수집 실패(기존 문제 — Playwright describe 오류). 목록: `.moai/state/verify/d0b2dac4-t40/baseline-frontend.txt`
- **타입 검사 두 설정**: `frontend/`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` → 오류 0(exit 0), `-p tsconfig.test.json` → 오류 0(exit 0)
- **환경 변수**: `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR`·`DFR_BASELINE_DIR` 모두 unset → 기준선 비교 시험은 기본 실행에서 건너뛰어짐

### M0 형제 plan 재확인 (공유 파일 수정 전, 2026-12-03)

- t41 plan(`SPEC-NEW-LISTING-GAP-001/plan.md`): STRIP_KEYS 두 파일 예외 행(확정) — 정의 **다음 줄에** `PBG_STRIP_KEYS |= {"rs_missing_reason"}` 한 줄 추가 방식. `ChartGrid/*`는 "건드리지 않는 파일" 명시, `AppContent` 없음. stage.py·stage_service.py·types/stage.ts는 같은 자리 덧붙임(충돌은 리더가 풀고 두 줄 모두 유지).
- t42 plan(`SPEC-WEAK-BASE-LISTS-001/plan.md`): 웨이브 B(A 병합 뒤). `SectorRankingTable.tsx`에 "★ t40" 표기가 남아 있으나 이 카드는 그 파일을 고치지 않으므로 무충돌. `dd_52w_pct` 정의 비교는 t42의 M0 몫.
- t39 plan(`SPEC-RS-READABILITY-001/plan.md`): global.css 파일 끝 `/* SPEC-RS-READABILITY-001 */` 묶음 + `.chart-cell-rs-summary-*` 선택자. stage 파일·ChartGrid.tsx·StockTable.tsx 무수정 명시. 현재 파일 끝이 줄바꿈으로 끝난다는 관측(2958줄, 마지막 바이트 0a)은 본 워크트리에서 재확인됨.
- 결론: plan.md §F의 파일 겹침 사실이 모두 유효 — SPEC 개정 없이 진행.

### §C 사전 점검 결과

- C-1: `grep -c "^| Q[1-9] " plan.md` → `9` ✓
- C-3: `grep -rn "updateFilters" frontend/src …` 시험 파일 밖 호출처 0(`ScreenContext.tsx` 정의 4곳뿐) ✓
- C-4: `alreadyPresent`(143·144행)·`sector_major: null`(54행) 확인 ✓
- C-5: `AppContent` 실렌더 시험 — grep 7파일 중 `ChartGrid.test/perf/integration` 3개는 주석 언급만 하고 렌더하지 않음 → plan이 센 4개(`AppContent.test`·`DataFreshnessApp`·`ThemeFreshness`·`M7.static-scan`)와 동일 ✓
- C-6: `MAX 52W` → `my_chart/price.py:149` `price["Close"].rolling(window=52).max()` ✓
- C-7: `markets: MarketName[]`(filter.ts:35)·기본 `[]`(:87) ✓
- C-8(읽기 전용, 주 체크아웃 DB): 대분류 29개, 대분류별 최대 종목 수 **337**(헬스케어). §B9 — 비교 표는 고정 최대 높이(240px)+스크롤로 구현함. 운영 DB는 `mode=ro`로만 조회.

### AC 검증 결과 (명령·출력 원문 요약 — 되돌림 RED는 각 항목 아래)

모든 프론트 시험: `npm --prefix frontend run test -- <패턴>`(vitest root=frontend). 모든 백엔드 시험: 격리 환경 + 주 체크아웃 venv 절대 경로. `cd` 후 상대 경로 함정 피하려고 npm --prefix·절대 경로 사용.

| AC | 명령 | 결과 |
|----|------|------|
| 001 | `… run test -- sectorSegments` | 6 passed. RED 관측 3건 — ①`prevKey === key`→`false`: 4 failed(“×(a)…(0,4,5)(5,7,3)(8,9,2)” 포함) ②`jumpPageOf` offset 제거: 1 failed(“×(e)…”) ③구간 위치에 +1 선반영: 2 failed(“×(a)…×(e)…”). 각 복원 뒤 6 passed 재관측, `git diff --stat` 해당 파일 0줄 |
| 002 | `… run test -- SectorExploreApp -t "AC-SEX-002"` | 2 passed. RED — ①`<SectorStrip …/>` 렌더 `{false && …}` 화: 1 failed(“×(a)(b)(c)…”) ②pageChips에 `|| order.length > 0`(첫 섹터만): 1 failed(“×(a)(b)(c)…”). 복원 뒤 GREEN |
| 003 | `-t "AC-SEX-003"` | 2 passed. RED — ①AppContent `sectorRanking={undefined}`: 2 failed(컨테이너 규칙 증거 — 부모 prop을 끊으면 RED) ②plain 지표 결측 '0' 표시: 2 failed. 복원 뒤 GREEN |
| 004 | `-t "AC-SEX-004"` | 4 passed. RED — ①`mismatch: false`: (b) 1 failed ②`markets.join(',') !== market`(정규화 제거): 3 failed((a)(c)(d)) ③기준 라벨 `{false && …}`: 2 failed((a)(b)). 복원 뒤 GREEN |
| 005 | `-t "AC-SEX-005"` | 2 passed. RED — ①`jumpPageOf` → `return 0`: 1 failed(“×옵션은 순서대로…”) ②`disabled={false}`: 1 failed(“×스크린 결과가 한 섹터뿐…”). 복원 뒤 GREEN |
| 006 | `-t "AC-SEX-006"` | 4 passed. RED — ①`jumpPageOf(…, 0, …)` 오프셋 고정: 2 failed((a)(d)·대조) ②`deriveSectorJumpOptions(displayedStocks)` 주입 포함: 1 failed((c)에 "기타 (1)" 발생) ③오프셋 항상 1: 2 failed((e)·대조). 복원 뒤 GREEN |
| 007 | `-t "AC-SEX-007"` | 1 passed. RED — ①`sectors: [sector]`→기존 sectors 통과: 4 failed ②`{ ...current, … }`→`{ ...DEFAULT_SCREEN_REQUEST, … }`: 2 failed ③`onSectorFilter` prop 전달 제거: 3 failed. 복원 뒤 GREEN |
| 008 | `-t "AC-SEX-008"` | 3 passed. RED — ①복원 인자 `DEFAULT_SCREEN_REQUEST`: (a) 1 failed ②`prevSectorsRef.current = []` 캡처 제거: (b) 1 failed. 복원 뒤 GREEN |
| 009 | `-t "AC-SEX-009"` | 1 passed. RED — ①`useState(true)`: 2 failed((a)·010 열단언 연쇄) ②비교 행을 현재 쪽 slice로 제한: 2 failed((b) 5종목). 복원 뒤 GREEN |
| 010 | `-t "AC-SEX-010"` | 1 passed. RED — ①`rs12m - rs1m`: 1 failed ②compareMap에 `dd52w: null` 고정: 1 failed(컨테이너 규칙 증거) ③RS 1M 열 추가: 1 failed(열 머리 7개). 복원 뒤 GREEN |
| 011 | `pytest backend/tests/test_sector_explore_api.py -q` | GREEN `2 passed, 1 warning in 10.17s`. RED — ①식을 `close / max52`로: 2 failed ②`float(max52) > 0` 가드 제거: 1 failed(MAX52=0 행에서 실패). 복원 뒤 `2 passed`, diff 0줄 |
| 012 | `-t "요청을 늘리지 않고"` + ChartCellPriceBadge·ChartGrid.perf | 1 passed(호출 수 델타 0, 섹터만 보기 screenStocks +1). RED — 토글 핸들러에 `void fetchStageOverview()` 추가: `AssertionError: expected 2 to be +0`. 정적 프로브: `git diff --name-only main...HEAD -- ChartCell.tsx useChartGrid.ts` 비어 있음 ✓. 프로브 동작 관측 — ChartCell.tsx에 한 줄 추가+임시 커밋 뒤 같은 명령이 파일명을 출력함을 관측하고 soft reset·restore로 완전 복원(비고: `main...HEAD` 프로브는 커밋된 변경만 보므로 미커밋 사본에서는 출력이 없다 — 관측은 커밋 사본으로 수행). |
| 013 | `-t "AC-SEX-013"` | 2 passed. RED — ①`hasFilterControl = true` 가드 제거: (a) 1 failed ②낙폭 결측 처리 제거(`(row.dd52w as number).toFixed(2)`): (b) `TypeError: Cannot read properties of null (reading 'toFixed')`로 1 failed. 복원 뒤 GREEN |
| 014 | `tsc --noEmit -p tsconfig.app.json`·`-p tsconfig.test.json` | 둘 다 오류 0(exit 0) — 최종 트리. RED — types/stage.ts에서 `dd_52w_pct` 필드 제거: `src/components/ChartGrid/ChartGrid.tsx(145,26): error TS2339: Property 'dd_52w_pct' does not exist on type 'Stage2Candidate'`, exit 2. 복원 뒤 둘 다 0건 |
| 015 | 프론트 전체 `npm run test` / 백엔드 전체 격리 pytest / strip 직접 호출 | 프론트: `Test Files 1 failed | 117 passed (118)`, `Tests 1013 passed (1013)` — 실패 파일은 기준선과 같은 `e2e/preset-flow.spec.ts` 수집 실패뿐, (변경 후 실패 집합) − (M0) = 공집합 ✓. 백엔드: `6 failed, 2015 passed, 9 skipped, 1 xpassed, 52 errors in 173.52s` — 실패·오류 id 집합이 기준선과 동일(`comm -13 baseline after` 빈 출력, 2015 = 2013 + 신규 2) ✓. (b) GREEN — `_strip_pbg({'all_stocks':[{'name':'A','dd_52w_pct':-1.0}]}) == {'all_stocks':[{'name':'A'}]}` 및 `_strip_tv` 동일 관측(importlib로 파일 로드). RED — PBG_STRIP_KEYS에서 키 제거 시 `{'all_stocks': [{'name': 'A', 'dd_52w_pct': -1.0}]}`(키 생존) 관측 뒤 복원·GREEN. (c) 이 둘 외 기존 시험 파일 미변경 — 아래 범위 점검 ✓ |
| 016 | 범위 점검 명령 5종 | (a) 허용 목록 밖 파일 grep — 빈 출력 ✓. 금지 경로 grep — 빈 출력 ✓. (b) `git status --porcelain`에 `Output/` 없음, 운영 DB는 mode=ro 조회만(C-8). (c) `git log main..HEAD --format=%B \| grep -c -- '--no-verify'` → `0` ✓. (d) 개발 서버 미기동(이 기록이 증거). (e) `git ls-remote --heads origin WT-sector-explore` → 0행 ✓. (f) 공유 파일 4개 `git diff --numstat … awk '{d+=$2} END{print d+0}'` → `0` ✓. STRIP_KEYS 두 파일 numstat — `1 1`·`1 1`(정확히 두 줄, 파일마다 선언 줄 한 쌍) ✓ |

### 커밋 목록 (run 단계)

- `4b25ddd` M1 — dd_52w_pct 필드(backend 3 + types/stage.ts, 170 insertions·0 deletions)
- `cb3ecde` M2~M4 — sectorSegments·SectorStrip·SectorComparePanel·ChartGrid·AppContent + 신규 시험 2파일
- `d6a3d20` M5 — global.css 묶음(117 insertions·0 deletions) + STRIP_KEYS 예외 2건(numstat 1/1씩)

### 되돌림 RED 미관측 항목

- AC-SEX-012 정적부·AC-SEX-016 — 부재·범위 확인이라 되돌릴 신규 코드가 없다(acceptance.md에 명시된 대로 이유 기록으로 갈음). 프로브 자체의 동작은 012에서 관측했다.
- AC-SEX-008(c) — 기존 동작(FilterBar 덮어쓰기)의 관측 단언이라 되돌림 대상이 없다(acceptance.md 명시).

### 알려진 제약·정직 기록

- M0 백엔드 기준선에서 `tests/test_registry.py` 2건의 실패가 관측됐다(리더 기준값 tests/ 0 실패와 다름). 같은 명령·같은 환경의 M0 집합으로 비교했으므로 AC-SEX-015(a) 판정은 유효하나, 원인(격리 HOME 환경 변수 차이 추정)은 규명하지 못했다 — 리더의 독립 재검증 때 같은 명령으로 확인 권장.
- `main...HEAD` 기반 범위 프로브는 커밋되지 않은 작업 트리 변경을 보지 못한다(git 의미론). AC-SEX-012·016의 프로브 동작 관측은 임시 커밋 사본으로 수행하고 완전 복원했다.
- AC-SEX-006의 "주입 해제"는 실제 앱 경로가 `초기화`(FilterBar handleReset → clearResults로 결과도 비움)이므로, 시험은 초기화 → 스크린 재적용 → 점프의 실제 흐름으로 관측했다.

## §E.3 Run-phase Audit-Ready Signal

run_status: complete
run_complete_at: 2026-12-03
run_revision: 0.2.1 (plan 개정 없음 — §C·M0 확인으로 SPEC 가정 모두 유효)
ac_matrix: AC-SEX-001~016 중 001~015 PASS(대조 단언 RED 관측 포함), 016 PASS(범위·실행 제약 전 항목). 012 정적부·016은 되돌림 RED 불가 항목(이유 기록).
verification: 백엔드 전체 6 failed+52 errors(기준선과 동일 집합, 새 실패 0)·프런트 전체 1013 passed(새 실패 0)·tsc 두 설정 0건·신규 시험 백엔드 2 + 프런트 29 전부 통과. 증거 파일: .moai/state/verify/d0b2dac4-t40/{baseline-backend.txt,after-backend.txt,baseline-frontend.txt}
unresolved: tests/test_registry.py 기준선 2 실패의 환경 원인 미규명(기준선 집합 포함이라 판정 무영향), 라이브 화면 확인은 병합 뒤 리더 몫(§D — 개발 서버 미기동)
head_at_run_close: d6a3d20 (M5 커밋)

## §E.4 Sync-phase Audit-Ready Signal

sync_status: complete
sync_complete_at: 2026-12-03
sync_artifacts: CHANGELOG.md [Unreleased] 항목 1개(Added, 섹터 단위 탐색), SPEC frontmatter in-progress → completed(이 커밋이 전환 운반)
mx_tag_changes: 새 코드에 @MX:NOTE 1건 없음 — 새 함수에 SPEC 주석으로 근거를 남겼고 MX 게이트 대상(복잡도·위험 구조) 신설 없음
sync_commit_sha: 315fb19 (물리적 자기참조 제약으로 뒤따르는 문서 커밋에서 백필 — D3 예외)
unverified: 라이브 화면 확인(병합 뒤 리더), 운영 DB 기준 t42 정의 비교(t42의 M0 몫)
