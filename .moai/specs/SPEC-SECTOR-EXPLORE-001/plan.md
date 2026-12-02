# SPEC-SECTOR-EXPLORE-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. 이 계획은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **읽는 순서**: 사람이 먼저 볼 곳은 §G(결정이 필요한 질문 9건)와 §F(다른 카드와 부딪히는 파일)다. 마일스톤은 "바뀔 가능성이 큰 결정부터" 놓았고(데이터 모델·새 인터페이스·화면 흐름이 앞, 기계적 작업이 뒤), 실행 순서는 §E 끝의 의존 표를 따른다. 결정 Q1~Q9가 확정되기 전에는 run 단계를 시작하지 않는다(Implementation Kickoff Approval 전에 §G를 닫는다).

> **v0.1.2 개정(2026-12-03)**: plan-audit iter-2 D13 — 구간 위치의 기준을 "주입 종목을 뺀 목록, 밀리지 않음, 오프셋은 도착 쪽 계산에서만 더함" 한 가지로 통일했다(§A.3, §E M2, AC-SEX-001(e)).
>
> **v0.1.1 개정(2026-12-03)**: plan-audit iter-1(`.moai/reports/plan-audit/SPEC-SECTOR-EXPLORE-001-iter-1.md`)의 D2~D10·D12를 반영했다. §F는 형제 카드 plan 3개를 직접 읽고 다시 썼고, §E에 M0(변경 전 기준선)을 더했으며, §B·§C의 읽을 수 있던 사실은 확인된 값으로 바꿨다. **Q1~Q9(§G)는 의도적으로 열어 둔다**(D1 — 사용자 결정 관문).

## §A 맥락

### A.1 목표

1. 차트 그리드에서 지금 어느 섹터를 보는지, 섹터가 어디서 바뀌는지 보인다(F03).
2. 섹터 이름으로 바로 이동하고, 한 섹터만 모아 볼 수 있다(F03, API `sectors`는 이미 지원).
3. 한 섹터의 종목을 조정기 낙폭·RS 변화 열과 함께 표로 나란히 비교한다(F17).
4. 섹터 띠의 머리글 지표는 S1(SPEC-VALUE-LEADERS-001)이 이미 만든 값을 그대로 표시한다.

### A.2 Tier 판단 — M

- 파일: 수정 7개(백엔드 2, 프론트 4, 문서 1) + 새 소스 3개 + 새 테스트 3개 + 승인된 기존 테스트 수정 2개 = 약 15개(§E). Tier M 범위(5~15개) 상한에 가깝다. 코드 변경량은 새 컴포넌트 2개·유틸 1개·백엔드 필드 1개로 300~1000줄 안으로 가늠한다(추정, 미측정).
- REQ 15개, AC 16개로 Tier M 상한(각 16) 안이다. 새 하위 시스템이 없어 Tier L(design.md)은 과하다.
- 화면(UI) 산출물이 있으므로 `plan → design → run` 경로의 조건(acceptance에 프런트 컴포넌트 산출물)에 해당할 수 있다. 이 저장소의 프런트 SPEC 선례(SPEC-DATA-FRESHNESS-001)는 design 단계를 쓰지 않았다. design 단계를 넣을지는 리더가 정한다(이 계획은 넣지 않는 것으로 쓴다).

### A.3 설계 요약 (결정 권장안 기준)

| 영역 | 설계 |
|------|------|
| 구간 계산 | `displayedStocks`(검색 주입 종목 제외)를 연속 같은 대분류로 묶는 순수 함수 `sectorSegments.ts`. 요청 없음 |
| 섹터 띠·점프·섹터만 보기·비교 토글 | 새 컴포넌트 `SectorStrip.tsx`. `ChartGrid.tsx`가 도구줄과 셀 영역 사이에 그린다 |
| 비교 표 | 새 컴포넌트 `SectorComparePanel.tsx`. 값은 `ChartGrid`가 이미 받는 stage overview의 `all_stocks`에서 만든 map |
| 머리글 지표 접근 경로 | **`AppContent`가 `useMarket()`을 호출해 `sectorRanking`을 `ChartGrid`의 선택(optional) prop으로 내린다.** `ChartGrid`는 `useMarket()`을 호출하지 않는다 |
| 지표 기준 라벨 | `AppContent`가 `useAnalysisParams()`로 시장·기간을 읽어 `sectorMetricBasis` prop으로 내린다. 화면 시장 필터와 같은지도 `AppContent`가 계산해 넘긴다 |
| 섹터만 보기 | `AppContent`가 `useScreen()`의 `applyFilters`와 `filters`로 안정된 콜백 `onSectorFilter`와 원시값 `activeSectorFilter`를 만들어 내린다. `ChartGrid`는 `useScreen()`을 호출하지 않는다 |
| 낙폭 | 백엔드 `StageStock.dd_52w_pct`(새 키), 프론트 `types/stage.ts`의 `Stage2Candidate`(= `all_stocks[]` 원소 타입, `:24`·`:104-108`)에 `near_52w_high?`(`:47`) 옆으로 optional 선언 |
| RS 변화 | 프론트에서 `rs_1m − rs_12m` 계산(새 필드 없음) |
| 검색 주입 종목 | 구간·칩 계산 입력은 `enrichedFilterResults`(주입 종목 제외)이고 구간 위치도 이 목록 기준이라 밀리지 않는다. 점프 도착 쪽 계산에서만 오프셋(`displayedStocks.length − enrichedFilterResults.length`, 0 또는 1)을 더한다. 주입 종목은 목록에 없을 때 섹터가 null이라 칩이 없다(`ChartGrid.tsx:48-67,141-146`) |

**접근 경로를 이렇게 고른 이유** (`useMarket()`은 공급자 밖에서 던진다, `frontend/src/contexts/MarketContext.tsx:110-113`):

- `ChartGrid`를 마운트하는 기존 테스트 5개 중 `AppContent.test.tsx`는 `ChartGrid`를 목(mock)으로 바꾸고, 나머지 4개(`ChartGrid.test/perf/integration`, `ChartCellPriceBadge`)는 `MarketProvider`·`ScreenProvider` 없이(또는 `ScreenContext`를 목으로) `ChartGrid`를 직접 렌더한다(research.md §R8). `ChartGrid` 안에서 `useMarket()`을 부르면 이 4개가 전부 던진다.
- `AppContent`를 실제로 렌더하는 테스트(`AppContent.test.tsx`는 `renderApp`에 `AnalysisParamsProvider > DataLoadProvider > MarketProvider > TabProvider > SelectionProvider > ScreenProvider > NavigationProvider > WatchlistProvider`를 둠 — `AppContent.test.tsx:75-90`)는 이미 `MarketProvider`를 감싼다.
- 대안(문서화만 하고 채택하지 않음): `useDataVersion()`처럼 공급자 밖에서 기본값을 돌려주는 비던짐 접근(`frontend/src/contexts/DataLoadContext.tsx:189-191`)을 `MarketContext`에 새로 만드는 방식. `MarketContext.tsx`를 건드려야 해서 허용 목록이 늘어나고 t37이 이 파일을 바꾼 이력(SPEC-DATA-FRESHNESS-001)과 겹칠 수 있어 채택하지 않았다.
- `M7.static-scan.test.ts`가 `AppContent.tsx` 소스 글자를 읽어 단언한다(`:162-190`): `display: activeTab === '…' ? 'flex' : 'none'` 패턴이 5개 이상, `activeTab === '…' && <` 패턴 없음, `useState.*selectedSector`·`useState.*period` 한 줄 패턴 없음. `AppContent` 수정은 이 세 단언을 지켜야 한다(새 상태 이름에 `selectedSector`·`period`를 `useState` 같은 줄에 쓰지 않는다).

### A.4 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|------|------|
| `frontend/src/components/ChartGrid/ChartCell.tsx` | 카드 t39·t41과 충돌. 경계는 그리드 층 띠로 그린다. 바꿀 정당한 이유가 나오면 SPEC 개정 후 허용 |
| `frontend/src/hooks/useChartGrid.ts` | 반환 모양 `{currentPage, gridSize, totalPages, visibleStocks, goToPage, toggleGridSize}`는 기존 테스트 4개가 고정한다. 띠가 필요한 값은 이 반환값과 `displayedStocks`로 충분하다 |
| `frontend/src/components/FilterBar/**`, 프리셋 | 카드 t42 영역. 섹터만 보기는 `AppContent`의 콜백으로 한다 |
| `frontend/src/components/StockExplorer/**`, `StockList` | 범위 밖 |
| `frontend/src/contexts/{MarketContext,ScreenContext,NavigationContext,SelectionContext}.tsx` | 접근 경로를 `AppContent` 소비로 정해 수정이 필요 없다 |
| SPEC-VALUE-LEADERS-001 이하 모든 다른 SPEC 디렉터리 | 읽기만 한다 |
| `backend/schemas/sector_advanced.py`, `backend/services/sector_advanced_service.py` | 별도 모델(`StockBubbleItem`)이 `near_52w_high`를 쓴다. 이 SPEC은 `StageStock`만 바꾼다 |
| 운영 DB `Output/stock_data_{weekly,daily}.db` | run 단계 검증은 읽기 전용(`mode=ro`)만, 쓰기 금지 |
| `.claude/settings.json`, 테마 캐시 | 쓰기 금지 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | **시장·기간 불일치**: 섹터 지표는 `AnalysisParamsContext`의 시장·기간(`MarketContext.tsx`가 읽음)을 따르고 그리드는 화면 시장 필터(`ScreenRequest.markets`)를 따른다. 같은 섹터 이름이어도 숫자가 그리드 종목 모집단과 어긋날 수 있다 | REQ-SEX-004(라벨과 불일치 안내). 불일치 판정식은 확인됨(§C-7): 화면 시장 = `markets`가 비었거나 둘 다면 `all`, 하나면 소문자, 분석 시장 = `all`/`kospi`/`kosdaq`. 불일치 빈도는 미측정. 결정 Q5 |
| B2 | **형제 카드와의 파일 겹침**: 2026-12-03에 t39·t41·t42 plan을 직접 읽은 결과 `ChartGrid.tsx`·`AppContent.tsx`를 고치는 형제 카드는 없다(t39 plan `:39`가 `ChartGrid.tsx` 무수정을 명시). 실제 겹침은 `stage.py`·`stage_service.py`·`types/stage.ts`(t41·t42와 3자)다. v0.1.0의 "t39와 정면 충돌" 추정은 철회한다 | §F. 형제 plan은 미커밋 작업 사본이라 개정되면 §F를 다시 확인 |
| B3 | **메모 연쇄**: `ChartGrid`는 `React.memo` 얕은 비교로 `ScreenContext` 연쇄를 막는다(`AppContent.tsx:20-23`의 `@MX:NOTE`). 새 prop의 정체성이 매 렌더 바뀌면 이 차단이 깨진다 | `sectorRanking`·`sectorMetricBasis`는 `useMemo`, `onSectorFilter`는 `applyFilters` 외 의존 없는 `useCallback`(현재 필터는 ref로 읽음), `activeSectorFilter`는 문자열 또는 null 원시값. AC-SEX-012가 `ChartGrid.perf` 기존 단언을 그대로 통과해야 함을 확인 |
| B4 | **29개 대분류 대 161개 묶음 키 불일치**: 섹터 지표는 대분류 키, 백엔드 정렬·`sectorKeyOf`는 "대 > 중" 키 | 구간 키를 대분류로 통일(Q4=A). 중분류 단위를 고르면(Q4=B) 띠에 지표를 못 단다. 구간 키 함수를 한 곳(`sectorSegments.ts`)에 둔다 |
| B5 | **검색 주입 종목 맨 앞 삽입**: 구간·쪽 계산이 한 칸씩 어긋날 수 있다 | 확인됨(`ChartGrid.tsx:141-146`): `injectedStock.code`가 `enrichedFilterResults`에 이미 있으면(`alreadyPresent`) 목록 그대로(오프셋 0), 없으면 `masterToStockItem(injectedStock)`을 맨 앞에 붙인다(오프셋 1). 이 항목은 `sector_major: null`·`sector_minor: null`이라(`:54`) 섹터를 알 수 없다 → REQ-SEX-013(칩 없음, 집계 제외, 오프셋만 반영). 결정 Q8 |
| B6 | **4종목 미만 묶음·구간**: 운영 DB에서 4종목 이하 묶음이 12개. 한 쪽에 여러 섹터가 섞인다 | REQ-SEX-002(칩 여러 개), REQ-SEX-006, 결정 Q9 |
| B7 | **FilterBar 덮어쓰기**: `FilterBar`는 자기 로컬 상태를 갖고 적용 때 `applyFilters(local)`을 부른다(`FilterBar.tsx:53` `useScreen`, 적용 핸들러). 섹터만 보기로 컨텍스트 필터를 바꾼 뒤 사용자가 `FilterBar`에서 다시 적용하면 `FilterBar`의 로컬 값(섹터 없음)이 덮어써 섹터만 보기가 조용히 풀린다 | 띠는 컨텍스트 `filters.sectors`를 읽어 상태를 표시하므로 표시는 정확하다. 풀림은 알려진 동작으로 두고 AC-SEX-008에 관측 단언을 둔다. 결정 Q2의 다른 선택지(FilterBar 선택기)는 이 문제가 없지만 t42와 충돌 |
| B8 | **컨텍스트 `filters`가 적용값인가 초안값인가** | 확인됨: `applyFilters`가 `lastAppliedRef.current = newFilters`와 `setFilters(newFilters)`를 함께 한다(`ScreenContext.tsx:39-41`). `updateFilters`는 정의(`:14,55,79`)만 있고 프로덕션 호출처가 없다(`grep -rn updateFilters frontend/src --include='*.ts' --include='*.tsx'`에서 시험 파일을 뺀 결과가 `ScreenContext.tsx`뿐 — 2026-12-03 실행). 따라서 `filters`는 마지막 적용값과 같고 `AppContent`는 `useScreen().filters`를 직접 읽는다. 단 `clearResults`는 `filters`를 기본값으로, `lastAppliedRef`를 null로 되돌린다(`:61-62`) — 초기화 직후 `filters.sectors`는 빈 배열 |
| B9 | **큰 대분류의 비교 표**: 가장 큰 대분류의 종목 수를 측정하지 않았다(묶음 최대 123, research.md §R1; 대분류 최대는 미측정). 표가 너무 길어질 수 있다 | 고정 최대 높이 + 스크롤. 가상 스크롤은 범위 밖. 대분류 최대 종목 수를 run 단계 M4에서 실측해 §E.2에 기록(읽기 전용) |
| B10 | **기존 테스트의 같은 글자 중복 일치**: 새 띠 칩 글자가 셀 머리글 글자와 같으면 `getByText`가 여러 개를 찾아 실패한다(`ChartCell.tsx:370-374`가 "대 > 중"을 그림) | 칩 글자는 하나의 텍스트 노드에 "섹터 {이름} · {n}/{N}종목" 형식으로 둔다(셀 머리글과 다름). §C-5에서 5개 파일을 먼저 돌려 확인 |
| B11 | **`goToPage` 경계**: `useChartGrid.goToPage`는 `totalPages`로 범위를 자른다(`useChartGrid.ts:26`). 목록이 바뀌는 순간 옛 `totalPages`로 자르면 0쪽 복귀가 틀어질 수 있다 | 섹터만 보기 적용 후 도착 쪽은 `applyFilters`의 Promise가 끝난 뒤 `goToPage(0)`(0은 항상 유효) |
| B12 | **격자 크기 토글은 0쪽으로 돌아간다**(`useChartGrid.ts:33`). 점프로 이동한 쪽이 크기 토글로 풀린다 | 기존 동작이며 바꾸지 않는다. 구간 위치는 목록 기준 인덱스라 크기가 바뀌어도 다음 점프가 정확하다 |
| B13 | **`MAX52` 정의**(v0.1.0은 미확인이었다) | 확인됨: `MAX52`는 주봉 종가의 52봉 이동 최댓값이다 — `my_chart/price.py:149` `price["MAX 52W"] = price["Close"].rolling(window=52).max()`, `my_chart/db/weekly.py:41`의 `MAX10, MAX52`와 `:61`의 `MAX 10W, MAX 52W`가 같은 순서의 짝으로 보이고(짝짓기 코드는 읽지 않음), `sector_metrics.py:301` 주석이 "`MAX52`(Close 기반)"라고 적는다. 현재 봉을 포함하므로 종가 ≤ `MAX52`, 52봉 미만이면 NaN→NULL. 그래서 SPEC 문구를 "52주 고가"에서 "52주 최고 종가"로 고쳤다(v0.1.1, 계산식은 같음) |
| B14 | **worktree에 `frontend/node_modules`가 없다**(plan 단계 관측) | run 단계가 설치 방식을 정해 §E.2에 적는다. 기준선 대비 새 실패 판정은 같은 환경으로 한다 |

## §C 사전 점검 (run 단계 첫 작업, 코드 변경 전)

| 번호 | 점검 | 명령(예) | 판정 |
|------|------|----------|------|
| C-1 | 결정 Q1~Q9 확정 기록이 §G에 있음 | `grep -c "결정됨" .moai/specs/SPEC-SECTOR-EXPLORE-001/plan.md` | Q별 1줄씩 9 이상. 아니면 blocker |
| C-2 | 기준선 캡처는 **§E의 M0**로 옮겼다(변경 전 HEAD에서 백엔드 전체·프론트 전체·tsc 두 설정) | — | M0 기록이 AC-SEX-015(a)의 비교 대상 |
| C-3 | **확인됨(plan 단계)** — `applyFilters`가 `setFilters`와 `lastAppliedRef`를 함께 갱신하고 `updateFilters` 프로덕션 호출처는 0(B8) | `grep -rn "updateFilters" frontend/src --include='*.ts' --include='*.tsx'` | run 단계는 같은 명령을 다시 돌려 시험 파일 밖 호출처가 여전히 0인지만 본다(아니면 blocker) |
| C-4 | **확인됨** — `alreadyPresent`면 목록 그대로, 아니면 `masterToStockItem`을 맨 앞에 붙임(오프셋 0/1), 맨 앞 항목은 `sector_major: null`(B5) | `grep -n "alreadyPresent\|sector_major: null" frontend/src/components/ChartGrid/ChartGrid.tsx` | `:143`·`:54` 두 줄이 나온다 |
| C-5 | `AppContent`를 렌더하는 모든 테스트 목록 | `grep -rln "AppContent" frontend/src --include='*.test.tsx' --include='*.test.ts'` | plan이 센 4개(`AppContent.test`, `DataFreshnessApp`, `ThemeFreshness`, `M7.static-scan`) 외 파일이 있으면 `useMarket()` 접근 경로를 다시 점검 |
| C-6 | **확인됨** — `MAX52` = 주봉 종가의 52봉 이동 최댓값(B13) | `grep -n "MAX 52W" my_chart/price.py` | `:149`에 `price["Close"].rolling(window=52).max()` 한 줄 |
| C-7 | **확인됨** — `markets: MarketName[]`(`'KOSPI'` 또는 `'KOSDAQ'`), 빈 배열이 전체(`filter.ts:17,35,87`, `screen_service.py:119-122`); 분석 시장은 `'all'`·`'kospi'`·`'kosdaq'`(`AnalysisParamsContext.tsx:10`)(B1) | `grep -n "markets" frontend/src/types/filter.ts` | REQ-SEX-004의 정규화 규칙에 반영됨 |
| C-8 | 대분류별 종목 수 최대값(B9, 읽기 전용) | `sqlite3 'file:Output/stock_data_daily.db?mode=ro' "select max(c) from (select count(*) c from stock_meta group by 산업명_대)"` (실제 컬럼명은 §R1 방식으로 확인) | 값을 §E.2에 기록 |

## §D 제약 (run 단계)

- 개발 서버(`launch-dev.sh`, uvicorn, vite)를 띄우지 않는다. 화면 확인은 병합 후 리더가 ego-browser로 한다.
- 운영 DB는 `mode=ro`로만 연다. 백엔드 테스트는 합성 DB로만 돈다.
- push하지 않는다(통합 푸시는 리더 절차). 커밋 메시지에 카드 id `t40`을 넣고, `--no-verify`라는 글자를 메시지 본문에도 쓰지 않는다(pre-commit 가드가 글자만으로 오탐한다 — 프로젝트 교훈).
- 파일을 3개 이상 바꾸므로 단위별로 쪼개 커밋한다(§E 마일스톤 단위).
- 프론트 테스트는 `npm --prefix frontend run test -- <패턴>`으로 돈다(저장소 루트의 vitest는 `.claude/worktrees` 테스트까지 모아 가짜 실패를 낸다). 타입 검사는 `frontend/`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`, `-p tsconfig.test.json` 두 번이다. 루트 `-p .`는 `files: []`라 빈 통과이므로 쓰지 않는다.
- 백엔드 테스트는 주 체크아웃의 `.venv` 절대 경로로, `HOME`과 `AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리해 한 번의 호출로 돈다.

## §E 마일스톤과 수정 예정 파일

> 마일스톤은 **바뀔 가능성이 큰 결정부터** 놓았다(데이터 모델·새 인터페이스 → 화면 흐름 → 화면 구성 → 기계적 작업). 실행 순서는 아래 의존 표를 따른다.

### M0 — 변경 전 기준선 캡처 (Priority High, 코드 변경 없음)

기준선이 없으면 AC-SEX-015(a)의 "새 실패 0건"은 비교 대상이 없다(감사 D5). 위 M1~M5의 변경 가능성 순서와 별개로 **run 착수 직후 가장 먼저** 한다. M0 이전에는 어떤 파일도 바꾸지 않는다.

1. `git rev-parse HEAD` — 기준선이 잰 HEAD SHA.
2. 백엔드 전체: 주 체크아웃 `.venv/bin/pytest backend/tests tests -q` (HOME·`AI_REPORT_GOOSE_HARNESS_DIR` 격리, §D).
3. 프론트 전체: `npm --prefix frontend run test`.
4. 타입 검사 두 설정: `frontend/`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 와 `-p tsconfig.test.json`.
5. 환경 변수 비교(`PBG_BASELINE_DIR`·`VLD_BASELINE_DIR`·`DFR_BASELINE_DIR`)가 설정되어 있는지 확인해 적는다 — 설정이 없으면 기본 실행에서 그 비교는 건너뛰어진다(`test_price_badges_api.py:134-141`, `test_value_leaders_api.py:150-157`, `test_data_freshness_api.py:210-212`).

기록: 명령·결과 원문·HEAD SHA를 `progress.md` §E.2에 적고, 실패한 테스트 id 목록은 `.moai/state/verify/<session>/baseline-backend.txt`·`baseline-frontend.txt`에 저장해 경로를 인용한다. 비교식: (변경 후 실패 집합) − (M0 실패 집합) = 공집합. 형제 카드가 먼저 병합되어 main이 바뀌었다면 이 카드는 **자기 시작 HEAD에서** M0를 잰다(t42 plan M0와 같은 방식).

### M1 — 낙폭 필드 (데이터 모델, 결정 Q6)

- `backend/schemas/stage.py` `StageStock`에 `dd_52w_pct: float | None = None`.
- `backend/services/stage_service.py` `_load_extended_weekly_fields`(`:153-196`)가 `Close`·`MAX52`로 낙폭을 계산해 `out[name]`에 `dd_52w_pct` 추가, `get_stage_overview`의 `StageStock(...)` 생성 두 곳(`:359-379` 후보 목록, `:404-424` 전체 목록)에 `dd_52w_pct=...get("dd_52w_pct")` 한 줄씩.
- `frontend/src/types/stage.ts`의 `Stage2Candidate`(`all_stocks[]` 원소 타입 — `StageOverviewResponse.all_stocks: Stage2Candidate[]`, `:104-108`)에 `near_52w_high?`(`:47`) 옆으로 `dd_52w_pct?: number | null`.
- 기존 `_load_extended_weekly_fields`의 호출자는 `stage_service.py:284` 한 곳이고 테스트가 직접 부르지 않는다(plan 단계 grep).

### M2 — 구간·섹터 띠·점프 (화면 구성, 결정 Q1·Q4·Q8·Q9)

- 새 `frontend/src/components/ChartGrid/sectorSegments.ts`(순수 함수 + 단위 테스트).
- 새 `frontend/src/components/ChartGrid/SectorStrip.tsx`(띠 칩, 지표 칸, 기준 라벨, 점프 선택, 비교 토글 자리).
- `ChartGrid.tsx`: 구간 계산 입력은 `enrichedFilterResults`(주입 종목 제외), 현재 쪽 칩은 `visibleStocks`에서 prepend된 주입 종목을 뺀 나머지로 만들고, 도구줄 아래에 `SectorStrip`을 그린다. 점프는 `goToPage(Math.floor((구간.첫위치 + 오프셋) / gridSize))`, 오프셋 = `displayedStocks.length − enrichedFilterResults.length`.
- `AppContent.tsx`: `useMarket()`·`useAnalysisParams()`로 `sectorRanking`·`sectorMetricBasis`를 만들어 내린다.

### M3 — 섹터만 보기 (화면 흐름, 결정 Q2)

- `AppContent.tsx`: `onSectorFilter(sector | null)`와 `activeSectorFilter`.
- `SectorStrip.tsx`: "이 섹터만 보기"·"전체 보기" 컨트롤. 이전 섹터 조건은 `ChartGrid`의 ref에 보관.
- 적용 후 `goToPage(0)`(B11).

### M4 — 비교 모드 (화면 구성, 결정 Q3·Q7)

- 새 `frontend/src/components/ChartGrid/SectorComparePanel.tsx`.
- `ChartGrid.tsx`의 기존 stage overview effect(`:102-121`, `[dataVersion]`)에서 `all_stocks`를 읽는 자리에 비교 map(`name → {stage, chg_1w, chg_3m, rs_1m, rs_12m, dd_52w_pct}`)을 함께 만든다. **새 요청 없음**.
- RS 변화 = `rs_1m − rs_12m`(둘 다 있을 때만).

### M5 — 마무리 (기계적)

- `frontend/src/styles/global.css`: 새 클래스를 **파일 끝**의 새 묶음에 둔다(기존 `.chart-grid-toolbar`(`:788`)·`.chart-grid-cells`(`:810`) 규칙은 바꾸지 않는다).
- 기존 테스트 예외 2건(아래 표), 새 테스트 3개.
- `CHANGELOG.md` `[Unreleased]` 항목(sync 단계가 쓴다 — run 단계는 건드리지 않는다).
- 범위 점검(acceptance.md §범위 점검), 타입 검사 두 설정.

**실행 순서(의존)**: M0(변경 전 기준선) → M1(독립) → M2 → M3·M4(둘 다 M2 뒤, 서로 독립) → M5. M4의 낙폭 열은 M1이 먼저 끝나야 값이 있다.

### 수정 예정 파일

`acceptance.md` 범위 점검의 표·정규식과 같은 집합이다. 한쪽을 바꾸면 다른 쪽도 바꾼다. "다른 카드와 겹침" 칸은 형제 카드 plan.md 세 개를 **2026-12-03에 직접 읽고** 쓴 것이다(읽은 위치와 줄은 §F). 세 plan은 그 시점에 형제 worktree의 미커밋 작업 사본이라 이후 개정될 수 있다.

| 파일 | 변경 | 마일스톤 | 다른 카드와 겹침 |
|------|------|----------|------------------|
| `backend/schemas/stage.py` | `StageStock`에 `dd_52w_pct` 1줄 | M1 | **확정 3자 겹침**: t41(`rs_missing_reason` 선택 필드, t41 plan `:76`), t42(`StageStock.weak_base`와 응답 루트 `weak_base_thresholds`, t42 plan `:50`). 모두 필드 추가라 줄 충돌은 작다 |
| `backend/services/stage_service.py` | 낙폭 계산(`_load_extended_weekly_fields` 안)과 `StageStock` 생성 두 곳에 1줄씩 | M1 | **확정 3자 겹침**: t41은 **같은 함수** `_load_extended_weekly_fields`에 `Volume`·`RS_12M` 읽기를 더하고 **같은 두 `StageStock(...)` 생성부**에 필드를 넘긴다(t41 plan `:77`). t42는 응답 조립 뒤 `_apply_weak_base_fields`로 배선한다(t42 plan `:51`) — 다른 자리 |
| `frontend/src/types/stage.ts` | `Stage2Candidate`에 `dd_52w_pct?` 1줄 | M1 | **확정 3자 겹침**: t41(`Stage2Candidate.rs_missing_reason?`, t41 plan `:78` — 같은 인터페이스), t42(`WeakBase` 타입·`weak_base_thresholds`, t42 plan `:56`) |
| `frontend/src/AppContent.tsx` | `useMarket`·`useAnalysisParams` 호출, `ChartGrid`에 새 prop 4~5개, 콜백 | M2·M3 | 없음 — t39·t41·t42 plan 어디에도 이 파일이 없다(확인) |
| `frontend/src/components/ChartGrid/ChartGrid.tsx` | 구간·칩·점프·비교 map·`SectorStrip`/`SectorComparePanel` 렌더, props 인터페이스에 선택 prop 추가 | M2·M3·M4 | **없음(철회)** — t39 plan `:39`가 `ChartGrid.tsx` 무수정을 명시, t41 plan `:85`가 `ChartGrid/*`를 건드리지 않는 파일로 적음, t42 plan §C.1에 없음. v0.1.0의 "t39와 직접 충돌"은 근거 없는 추정이었다 |
| `frontend/src/components/ChartGrid/sectorSegments.ts` (새) | 순수 함수 | M2 | 없음(새 파일) |
| `frontend/src/components/ChartGrid/SectorStrip.tsx` (새) | 띠·점프·섹터만 보기·비교 토글 | M2·M3 | 없음 |
| `frontend/src/components/ChartGrid/SectorComparePanel.tsx` (새) | 비교 표 | M4 | 없음 |
| `frontend/src/styles/global.css` | 새 클래스 묶음을 파일 끝에 추가 | M5 | 형제 plan 중 t39만 이 파일을 적었다(`.chart-cell-rs` 근처 `:857-858`, t39 plan `:33`). 이 SPEC은 파일 끝에 붙이므로 줄이 떨어져 있다. t41·t42 plan은 이 파일을 적지 않았다(이후 더할 가능성은 배제하지 못함). 접두 `sector-explore-`와 시작 주석 `/* SPEC-SECTOR-EXPLORE-001 */`로 묶는다 |
| `backend/tests/test_price_badges_api.py` (기존) | `PBG_STRIP_KEYS`(`:46`)에 `"dd_52w_pct"` 추가 | M5 | 같은 줄 가능성: t41·t42도 `StageStock`에 새 키를 더하지만 두 plan은 이 파일의 STRIP_KEYS 수정을 예외로 올리지 않았다(t41 acceptance `:122`는 "변경 없음 예상") — 미확인, §F |
| `backend/tests/test_value_leaders_api.py` (기존) | `TV_STRIP_KEYS`(`:56`)에 `"dd_52w_pct"` 추가 | M5 | 위와 같음(t41 acceptance `:123`) |
| `backend/tests/test_sector_explore_api.py` (새) | AC-SEX-011 | M1 | 없음 |
| `frontend/src/__tests__/SectorExploreApp.test.tsx` (새) | AC-SEX-002~010, 012, 013 (`AppContent` 실렌더) | M2~M4 | 없음 |
| `frontend/src/components/ChartGrid/__tests__/sectorSegments.test.ts` (새) | AC-SEX-001 | M2 | 없음 |
| `CHANGELOG.md` | `[Unreleased]` 항목 | sync 단계 | **t39·t41·t42 plan 모두 sync 단계가 `[Unreleased]`에 쓴다고 적었다**(t39 plan `:37`, t41 plan `:84` "모든 카드", t42 plan `:64`). 네 카드가 같은 절에 한 줄씩 붙이므로 병합 순서에 따라 한 줄 충돌 — 항목은 모두 남긴다 |

**건드리지 않는 파일**(허용 목록 밖): `ChartCell.tsx`, `useChartGrid.ts`, `FilterBar/**`, `StockExplorer/**`, `MarketContext.tsx`, `ScreenContext.tsx`, `NavigationContext.tsx`.

## §F 다른 카드와의 겹침 — 리더가 실행 순서를 정할 때 보는 곳

근거: 형제 카드 plan.md 세 개를 **2026-12-03에 직접 읽었다.** 읽은 파일은 각 형제 worktree의 미커밋 작업 사본이라 이후 개정될 수 있고, 개정되면 이 절을 다시 확인해야 한다.

- t39: `/Users/byunjungwon/orca/workspaces/my_chart/t39/.moai/specs/SPEC-RS-READABILITY-001/plan.md` §1(`:21-39`)
- t41: `/Users/byunjungwon/orca/workspaces/my_chart/t41/.moai/specs/SPEC-NEW-LISTING-GAP-001/plan.md` "수정 예정 파일"(`:70-87`)
- t42: `/Users/byunjungwon/orca/workspaces/my_chart/t42/.moai/specs/SPEC-WEAK-BASE-LISTS-001/plan.md` §C(`:41-72`)

쉬운 말로 정리한다.

- **`ChartGrid.tsx`와 `AppContent.tsx`를 고치는 형제 카드는 없다.** t39 plan은 `ChartGrid.tsx`를 건드리지 않는다고 명시하고(`:39`), 수정 파일은 `ChartCell.tsx`·`rsLineStyle.ts`·`chart.py`·`chart_service.py`·`types/chart.ts`·`global.css`다. t41 plan은 `ChartGrid/*`를 "건드리지 않는 파일"로 적었고(`:85`), t42 plan §C.1의 16행에도 `ChartGrid`·`AppContent`·`FilterBar`가 없다. 이 SPEC은 `ChartCell.tsx`를 건드리지 않는다. 그래서 v0.1.0의 "t39와 `ChartGrid.tsx` 정면 충돌, 줄 단위 분리 규칙" 판단은 철회한다 — 형제 plan을 읽지 않은 추정이었다.
- **실제로 겹치는 곳은 백엔드 응답 모양 세 파일이다.** `backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/types/stage.ts`를 t40(`dd_52w_pct`), t41(`rs_missing_reason`, t41 plan `:76-78`), t42(`weak_base`와 응답 루트 `weak_base_thresholds`, t42 plan `:50-51,56`)가 모두 고친다. 셋 다 필드를 더하는 변경이라 줄 충돌은 작다. 다만 **t40과 t41은 같은 함수 `_load_extended_weekly_fields`와 같은 두 `StageStock(...)` 생성부(t41 plan `:77`의 `:367`·`:412`)를 건드리고, 같은 인터페이스 `Stage2Candidate`를 건드린다.** t42는 응답 조립 뒤 `_apply_weak_base_fields`로 배선한다(t42 plan `:51`)는 점에서 다른 자리다.
- **기준선 건**: t42 plan M0(`:78`)는 `/api/stage/overview`와 `/api/sectors/ranking` 응답 키 목록을 변경 전에 캡처한다. 이 SPEC이 `dd_52w_pct`를 더하므로, 나중에 run하는 카드는 **먼저 병합된 카드의 키가 들어간 main에서** 자기 M0를 다시 잰다. 이 SPEC의 §E M0도 각 카드가 자기 시작 HEAD에서 재는 방식이다.
- **같은 줄을 여러 카드가 만질 수 있는 시험 파일**: `backend/tests/test_price_badges_api.py:46`(`PBG_STRIP_KEYS`)와 `backend/tests/test_value_leaders_api.py:56`(`TV_STRIP_KEYS`). 이 SPEC은 여기에 `"dd_52w_pct"`를 추가한다. t41·t42도 `StageStock`에 새 키를 더하므로 환경 변수 기준선 비교에서 같은 문제가 생길 수 있는데, 두 plan은 이 두 파일의 수정을 예외로 올리지 않았다(t41 acceptance `:122-123`은 "변경 없음 예상", t42는 `_CountingConn` 복사만 언급). **이 부분은 확인하지 못했다.** 둘 이상이 같은 집합에 키를 더하면 같은 줄 충돌이므로, 나중 카드가 먼저 병합된 카드의 줄에 키를 이어 붙인다.
- **`global.css`**: 형제 plan 중 t39만 이 파일을 적었다(`.chart-cell-rs` 근처 `:857-858`). 이 SPEC은 파일 끝에 접두 클래스 묶음을 붙여 줄이 떨어져 있다. t41·t42 plan은 이 파일을 목록에 넣지 않았다(나중에 더할 가능성은 배제하지 못한다).
- **`CHANGELOG.md`**: t39·t41·t42 plan 모두 sync 단계가 `[Unreleased]`에 쓴다고 적었다(t39 `:37`, t41 `:84`, t42 `:64`). 네 카드가 같은 절에 한 줄씩 붙이므로 병합 순서에 따라 한 줄 충돌이 난다(항목은 모두 남긴다).
- **읽기 전용 소비**: t42는 `SectorRankItem`에 선택 필드(`rs_1m_med` 등)를 더한다(`schemas/sector.py`·`types/market.ts`, t42 plan `:52,57`). 이 SPEC은 `SectorRankItem`을 읽기만 하고 모든 필드를 선택으로 다루므로 파일 겹침이 없고, 추가 필드는 띠 표시에 영향이 없다.
- **결정에 따라 바뀌는 겹침**: Q3=C(종목 탐색 탭 재사용)를 고르면 `StockExplorer/**`(`StockTable.tsx`·`StockExplorer.tsx`·`stockFilter.ts`)를 고치게 되어 t41·t42와 확정 겹침이 생긴다(t41 plan `:79`, t42 plan `:58-62`). Q1=B(셀 안 표시)를 고르면 `ChartCell.tsx`를 고치게 되어 t39와 확정 겹침이 생긴다(t39 plan `:32`). Q2=B(필터 바 선택기)는 t42의 권장안이 `FilterBar`를 고치지 않으므로(t42 §C.1에 없음) 지금은 겹침이 없다. 권장안(A)은 이 셋을 모두 피한다.
- **권장 순서**: 파일 때문에 이 카드를 다른 카드와 직렬로 돌려야 하는 곳은 위 백엔드 세 파일뿐이고, 한 줄~몇 줄 단위라 어느 순서든 병합 때 손으로 맞출 수 있다. t41·t42 plan은 서로를 앞세우라고 적어 권고가 엇갈린다(t41 plan `:87`은 자신을 t39·t42 뒤로, t42 plan `:70`은 t41·t39를 먼저로) — 이 카드가 정할 일이 아니다. 이 카드는 변경이 가장 작아(필드 1개, 계산 1줄, 생성부 인수 1개씩) 어느 순서에서도 충돌 해소 비용이 가장 낮다. **"`ChartCell.tsx`·`ChartGrid.tsx`를 고치는 카드와 같은 웨이브를 피한다"는 원래 제약은 권장안에서는 해당하지 않는다**(이 SPEC은 `ChartCell.tsx`를 건드리지 않고 t39는 `ChartGrid.tsx`를 건드리지 않는다). 다만 t39가 셀 머리글을 바꾸면 띠와 한 화면에 나란히 보이므로 라이브 확인은 병합 뒤 한 번에 한다.

## §G 결정이 필요한 질문

사용자가 정할 항목이다. 선택지 설명은 사실만 적었고, 권장안은 작업자의 의견이다. 아래 표기는 결정이 나기 전까지 남긴다. 결정이 나면 "결정됨 (날짜, 선택)"으로 바꾸고 spec.md §2 표를 맞춘다. 권장안은 이 저장소에서 같은 종류의 사용자 선택을 관측한 기록이 없어 **정적 기본값**이다(관측 N건 필요, 개인화 근거 없음).

### Q1 — 섹터 경계 표시의 모양과 위치 — [NEEDS CLARIFICATION: Q1]

| 선택지 | 내용 | 파일 영향 |
|--------|------|-----------|
| A (권장) | 도구줄과 셀 영역 사이의 섹터 띠(strip). 현재 쪽의 섹터를 칩으로 보여 준다 | `ChartCell.tsx` 무수정, 새 컴포넌트 1개 |
| B | 셀 안(머리글)에 섹터가 바뀌는 지점 표시(색 띠·구분선) | `ChartCell.tsx` 수정 — t39가 같은 파일을 확정 수정(t39 plan `:32`)하므로 같은 파일 충돌 |
| C | 섹터가 바뀌는 지점에 빈 셀을 끼워 쪽이 섹터에 맞춰지게 함 | 쪽 수가 늘고 종목 번호 계산이 바뀜. `useChartGrid` 반환 의미 변경 |

권장 조건: Recommended when `ChartCell.tsx`를 t39와 겹치지 않게 고칠 수 없고, "지금 어느 섹터인지"가 핵심 필요일 때. 쪽마다 정확히 섹터가 한 개만 보여야 한다면 C가 맞다.

### Q2 — 바로가기와 필터의 진입점 — [NEEDS CLARIFICATION: Q2]

| 선택지 | 내용 | 파일 영향 |
|--------|------|-----------|
| A (권장) | 그리드 도구줄에 점프 선택 + 띠의 "이 섹터만 보기"(필터 변경은 `AppContent`가 넘기는 콜백으로 `applyFilters`) | `AppContent.tsx`, `ChartGrid.tsx`. `FilterBar` 무수정 |
| B | `FilterBar`에 섹터 선택기를 추가 | `FilterBar/**` 수정, t42와 충돌. `FilterBar`가 필터 상태를 소유하므로 덮어쓰기 문제(B7)가 없다 |
| C | `SelectionContext.selectedSector`를 따라가기(섹터 분석 탭에서 고른 섹터로 그리드가 자동 이동, 필터는 안 바꿈) | 그리드가 `useSelection`을 소비. 점프만 되고 "섹터만 보기"는 없음. 다른 탭의 선택이 그리드 위치를 암묵적으로 바꿈 |

권장 조건: Recommended when `FilterBar`·프리셋을 t42가 고치고 있어 이 카드가 건드리지 않아야 하고, 섹터만 보기 뒤 `FilterBar`에서 다시 적용하면 풀리는 동작(B7)을 받아들일 수 있을 때.

### Q3 — 비교 보기: 새 화면인가, 그리드 모드인가 — [NEEDS CLARIFICATION: Q3]

| 선택지 | 내용 | 파일 영향 |
|--------|------|-----------|
| A (권장) | 그리드 모드(토글). 켜면 비교 표가 셀 위에 나온다 | `ChartGrid.tsx`, 새 컴포넌트 1개 |
| B | 새 탭(비교 화면) | `TabContext`·`TabNavigation`·`AppContent` 탭 패널 추가. `M7.static-scan`이 탭 패널 개수(`display: activeTab` 패턴 5개 이상)를 단언 — 6개로 늘면 통과는 하되 의미가 바뀜 |
| C | 기존 종목 탐색 탭 재사용(`StockTable`에 낙폭 열 추가, `selectedSector` 필터는 이미 지원 `stockFilter.ts:16-32`) | `StockExplorer/**` 수정(이 SPEC의 금지 경로) — t41·t42도 `StockTable.tsx` 등을 확정 수정(§F). 종목 탐색 탭은 차트 그리드와 별도 화면이라 "그리드 안에서 비교"는 아님 |

권장 조건: Recommended when 비교가 그리드에서 섹터를 훑다가 바로 이어지는 흐름이고, 새 탭·`StockExplorer` 수정을 피해야 할 때. 종목 탐색 탭의 정렬·필터·표 기능을 그대로 쓰고 싶다면 C가 코드는 가장 적다.

### Q4 — 구간·머리글 단위: 대분류인가 대 > 중인가 — [NEEDS CLARIFICATION: Q4]

| 선택지 | 내용 | 영향 |
|--------|------|------|
| A (권장) | 대분류(29개) | S1 지표 키(`SectorRankItem.name`)와 API `sectors` 필터와 같은 단위. 점프 선택 최대 29개 |
| B | 대 > 중(161개) | 경계가 더 촘촘. S1 지표가 대분류 단위뿐이라 띠에 지표를 못 달거나 대분류 지표를 중분류 칩에 반복 표시. 섹터만 보기는 대분류까지만 가능. 점프 선택 최대 161개 |
| C | 대분류 머리글 + 중분류 소칩 | 칩이 많아져 4종목 쪽에서 띠가 번잡. 구간 계산 두 단위 |

권장 조건: Recommended when 띠에 S1 지표를 표시해야 하고 필터 API가 대분류만 받는 현재 제약을 받아들일 때.

### Q5 — 머리글 지표의 시장·기간 기준 — [NEEDS CLARIFICATION: Q5]

| 선택지 | 내용 | 영향 |
|--------|------|------|
| A (권장) | `MarketContext`의 값(시장·기간은 `AnalysisParamsContext`)을 그대로 쓰고, 기준을 라벨로 밝히며 화면 시장 필터와 다르면 안내 | 새 요청 없음 |
| B | 그리드 전용으로 화면 시장 필터에 맞춰 섹터 순위를 별도 요청 | 새 요청과 새 상태. 두 곳의 값이 어긋날 수 있음(같은 섹터가 컨텍스트와 그리드에서 다른 숫자) |
| C | 시장이 같을 때만 지표를 보이고 다르면 숨김 | 불일치일 때 띠에 지표가 없음 |

권장 조건: Recommended when 요청 수를 늘리지 않아야 하고, 시장 필터를 바꿔 쓰는 일이 드물어 라벨 안내로 충분할 때. 불일치 빈도는 미측정.

### Q6 — 조정기 낙폭의 정의 — [NEEDS CLARIFICATION: Q6]

| 선택지 | 내용 | 영향 |
|--------|------|------|
| A (권장) | 52주 최고 종가 대비 `(Close/MAX52 − 1)×100` | `MAX52` 열이 이미 있고 종가의 52봉 이동 최댓값이다(`weekly.py:41,105`, `price.py:149`). 새 필드 `dd_52w_pct` 1개 |
| B | 최근 10주 최고 종가 대비 `(Close/MAX10 − 1)×100` | `MAX10` 열도 이미 있음(`weekly.py:41,105`, 종가의 10봉 이동 최댓값 `price.py:148`). "조정기"를 짧은 구간으로 봄. 필드 이름·라벨이 달라짐 |
| C | 최근 고점에서 저점까지 최대 낙폭(구간 계산) | 주봉 이력을 읽어 구간을 계산해야 해 서비스 로직이 크게 늘어남 |

권장 조건: Recommended when "조정기"가 "52주 최고점에서 얼마나 내려왔는가"를 뜻하고 `near_52w_high`와 같은 기준을 쓰는 것이 일관적일 때. 스윙 관점에서 더 짧은 구간 고점이 의미 있다면 B가 맞다. 어느 쪽이 사용자가 말한 "조정기 낙폭"인지는 카드 원문에 정의가 없어 모른다.

### Q7 — RS 변화의 정의 — [NEEDS CLARIFICATION: Q7]

| 선택지 | 내용 | 영향 |
|--------|------|------|
| A (권장) | `rs_1m − rs_12m`(응답에 이미 있는 두 값의 차) | 새 필드 없음. 라벨에 정의를 적는다 |
| B | 지난주 대비 RS_1M 변화 | 이전 주 RS를 백엔드가 따로 읽어야 함(새 조회·새 필드) |
| C | 두 열(A와 B)을 모두 | A의 비용 + B의 비용 |

권장 조건: Recommended when "RS 변화"가 "최근 RS가 장기 RS보다 얼마나 올랐나"로 충분하고 백엔드 조회를 늘리지 않아야 할 때.

### Q8 — 검색 주입 종목의 취급 — [NEEDS CLARIFICATION: Q8]

| 선택지 | 내용 | 영향 |
|--------|------|------|
사실(확인됨, `ChartGrid.tsx:48-67,141-146`): 주입 종목이 목록에 이미 있으면 목록 그대로(평범한 구성원)이고, 없으면 `masterToStockItem`이 만든 항목이 맨 앞에 붙는데 이 항목은 `sector_major`·`sector_minor`가 null이라 그리드가 섹터를 알 수 없다. 아래 선택지는 "목록에 없는 주입 종목"에 대한 것이다.

| 선택지 | 내용 | 영향 |
|---|---|---|
| A (권장) | 구간·칩·점프 개수·비교 표에서 제외하고 칩은 만들지 않는다(섹터 미상). 점프 도착 쪽 계산에만 오프셋 1을 반영 | 주입 종목 때문에 점프 도착 쪽이 틀리지 않음. 주입 종목이 보이는 쪽의 띠에 그 종목 칩은 없음 |
| B | 일반 구성원으로 포함 | 섹터가 null이라 맨 앞에 "기타" 1종목 구간이 생기고(목록에 "기타"가 있으면 별개 구간으로 갈라짐), 점프 선택에 "기타 (1)"이 끼어듦 |
| C | 주입 종목이 있는 동안 띠·점프를 숨김 | 검색 후 섹터 이동 수단이 없어짐 |

권장 조건: Recommended when 주입 종목이 목록에 없는 종목을 검색하는 경우가 주 사용이고(맨 앞 한 칸을 차지하며 섹터를 알 수 없음), 그 종목의 섹터 칩보다 점프 정확성이 중요할 때.

### Q9 — 종목이 적은 구간·결과가 적을 때의 점프 — [NEEDS CLARIFICATION: Q9]

| 선택지 | 내용 | 영향 |
|--------|------|------|
| A (권장) | 점프는 구간 첫 종목이 있는 쪽으로. 한 쪽에 여러 섹터가 있으면 띠가 모두 표시. 구간이 1개 이하면 선택 비활성 | 쪽 수 불변 |
| B | 4종목 미만 구간은 쪽 시작에 맞춰 정렬 | Q1=C와 같은 종류의 쪽 재구성 필요 |
| C | 4종목 미만 구간을 점프 목록에서 숨김 | 운영 DB 기준 12개 묶음이 점프에서 빠짐 |

권장 조건: Recommended when 쪽 구성을 바꾸지 않고, 작은 섹터도 점프로 찾을 수 있어야 할 때.

## §H 교차 참조

- `spec.md` §2 결정 요약, §3 요구사항, §3.7 화면 요소 대응
- `acceptance.md` 인수 기준과 범위 점검
- `research.md` §R1~R7 조사 근거, §R8 기존 테스트 영향 조사, §R9 계획 시점에 읽어 확정한 사실(v0.1.1)
- SPEC-VALUE-LEADERS-001(섹터 지표), SPEC-DATA-FRESHNESS-001(`dataVersion`, 합성 테스트 틀 `DataFreshnessApp.test.tsx`), SPEC-PRICE-BADGES-001(`StageStock` 확장 선례, 기준선 비교 테스트), SPEC-TEST-HERMETIC-001(밀폐 테스트)
