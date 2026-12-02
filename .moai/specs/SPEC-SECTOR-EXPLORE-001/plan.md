# SPEC-SECTOR-EXPLORE-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. 이 계획은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **읽는 순서**: 사람이 먼저 볼 곳은 §G(확정된 결정 9건)와 §F(다른 카드와 부딪히는 파일)다. 마일스톤은 "바뀔 가능성이 큰 결정부터" 놓았고(데이터 모델·새 인터페이스·화면 흐름이 앞, 기계적 작업이 뒤), 실행 순서는 §E 끝의 의존 표를 따른다. 결정 Q1~Q9는 2026-12-03에 확정되어 §G가 닫혔다. 남은 사람 관문은 Implementation Kickoff Approval이다.

> **v0.2.1 개정(2026-12-03)**: plan-audit iter-3(PASS 0.92)의 D14를 반영했다. 형제 plan(t39·t41·t42)이 이 SPEC 작성 뒤 고쳐져 줄 번호 인용이 낡았으므로 **형제 plan의 줄 번호 인용을 모두 지웠다**(§B2·§E·§F). 대신 다음을 적었다: t41·t42 모두 두 STRIP_KEYS 시험 파일을 예외 행(확정)으로 올렸다(각자 정의 다음 줄 `|=` 한 줄 / 집합 끝 추가, 이 SPEC은 선언 줄 끝에 덧붙임, 병합 충돌은 리더가 푼다). t41과 t42 사이 병합 순서는 t41 plan이 "순서 무관"으로 적었다. `ChartGrid.tsx`·`AppContent.tsx`를 고치는 형제 카드는 없다. 이 내용은 plan-audit iter-3이 개정 뒤 형제 plan을 읽고 확인한 것이며 이 SPEC 작성자가 개정 뒤에 직접 다시 읽은 것은 아니다. 그래서 run의 M0가 공유 파일을 고치기 전에 형제 plan을 다시 읽는다(§E M0). REQ 15·AC 16 불변.
>
> **v0.2.0 개정(2026-12-03)**: 리더가 결정 Q1~Q9를 모두 A안으로 확정했다(근거=작업자 권장안, 사용자 위임). §G를 "확정된 결정"으로 다시 썼고 열린 결정 표시를 모두 지웠다. 비교 표는 최소 열 집합(종목명·낙폭·RS 변화·1W·3M·Stage)으로 줄였다(REQ 15·AC 16 유지). 웨이브 사실(웨이브 A = t39·t40·t41 동시, t42는 A 병합 뒤)을 §E·§F에 반영하고, 섹터 순위 표(`SectorRankingTable.tsx`)를 금지 경로에 더했으며, 공유 파일은 덧붙이기 전용으로 설계했다(§F).
>
> **v0.1.2 개정(2026-12-03)**: plan-audit iter-2 D13 — 구간 위치의 기준을 "주입 종목을 뺀 목록, 밀리지 않음, 오프셋은 도착 쪽 계산에서만 더함" 한 가지로 통일했다(§A.3, §E M2, AC-SEX-001(e)).
>
> **v0.1.1 개정(2026-12-03)**: plan-audit iter-1(`.moai/reports/plan-audit/SPEC-SECTOR-EXPLORE-001-iter-1.md`)의 D2~D10·D12를 반영했다. §F는 형제 카드 plan 3개를 직접 읽고 다시 썼고, §E에 M0(변경 전 기준선)을 더했으며, §B·§C의 읽을 수 있던 사실은 확인된 값으로 바꿨다. (Q1~Q9는 그 시점에 열려 있었고 v0.2.0에서 확정되었다 — D1.)

## §A 맥락

### A.1 목표

1. 차트 그리드에서 지금 어느 섹터를 보는지, 섹터가 어디서 바뀌는지 보인다(F03).
2. 섹터 이름으로 바로 이동하고, 한 섹터만 모아 볼 수 있다(F03, API `sectors`는 이미 지원).
3. 한 섹터의 종목을 조정기 낙폭·RS 변화 열과 함께 표로 나란히 비교한다(F17).
4. 섹터 띠의 머리글 지표는 S1(SPEC-VALUE-LEADERS-001)이 이미 만든 값을 그대로 표시한다.

### A.2 Tier 판단 — M

- 파일: 수정 7개(백엔드 2, 프론트 4, 문서 1) + 새 소스 3개 + 새 테스트 3개 + 승인된 기존 테스트 수정 2개 = 약 15개(§E). Tier M 범위(5~15개) 상한에 가깝다. 코드 변경량은 새 컴포넌트 2개·유틸 1개·백엔드 필드 1개로 300~1000줄 안으로 가늠한다(추정, 미측정).
- REQ 15개, AC 16개로 Tier M 상한(각 16) 안이다. 비교 표를 최소 열 집합으로 줄여 REQ·AC를 늘리지 않았다. 새 하위 시스템이 없어 Tier L(design.md)은 과하다.
- 화면(UI) 산출물이 있으므로 `plan → design → run` 경로의 조건(acceptance에 프런트 컴포넌트 산출물)에 해당할 수 있다. 이 저장소의 프런트 SPEC 선례(SPEC-DATA-FRESHNESS-001)는 design 단계를 쓰지 않았다. design 단계를 넣을지는 리더가 정한다(이 계획은 넣지 않는 것으로 쓴다).

### A.3 설계 요약 (확정된 결정 기준)

| 영역 | 설계 |
|------|------|
| 구간 계산 | `displayedStocks`(검색 주입 종목 제외)를 연속 같은 대분류로 묶는 순수 함수 `sectorSegments.ts`. 요청 없음 |
| 섹터 띠·점프·섹터만 보기·비교 토글 | 새 컴포넌트 `SectorStrip.tsx`. `ChartGrid.tsx`가 도구줄과 셀 영역 사이에 그린다 |
| 비교 표 | 새 컴포넌트 `SectorComparePanel.tsx`. 값은 `ChartGrid`가 이미 받는 stage overview의 `all_stocks`에서 만든 map. 열은 최소 집합(종목명·낙폭·RS 변화·1W·3M·Stage) |
| 머리글 지표 접근 경로 | **`AppContent`가 `useMarket()`을 호출해 `sectorRanking`을 `ChartGrid`의 선택(optional) prop으로 내린다.** `ChartGrid`는 `useMarket()`을 호출하지 않는다 |
| 지표 기준 라벨 | `AppContent`가 `useAnalysisParams()`로 시장·기간을 읽어 `sectorMetricBasis` prop으로 내린다. 화면 시장 필터와 같은지도 `AppContent`가 계산해 넘긴다 |
| 섹터만 보기 | `AppContent`가 `useScreen()`의 `applyFilters`와 `filters`로 안정된 콜백 `onSectorFilter`와 원시값 `activeSectorFilter`를 만들어 내린다. `ChartGrid`는 `useScreen()`을 호출하지 않는다 |
| 낙폭 | 백엔드 `StageStock.dd_52w_pct`(새 키), 프론트 `types/stage.ts`의 `Stage2Candidate`(= `all_stocks[]` 원소 타입, `:24`·`:104-108`)의 맨 끝 필드로 optional 선언(덧붙임) |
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
| `frontend/src/components/ChartGrid/ChartCell.tsx` | 카드 t39(웨이브 A 동시 진행)가 고치는 파일이다. 이 카드는 건드리지 않고 경계를 그리드 층 띠로 그린다. 바꿀 정당한 이유가 나오면 SPEC 개정 후 허용 |
| `frontend/src/hooks/useChartGrid.ts` | 반환 모양 `{currentPage, gridSize, totalPages, visibleStocks, goToPage, toggleGridSize}`는 기존 테스트 4개가 고정한다. 띠가 필요한 값은 이 반환값과 `displayedStocks`로 충분하다 |
| `frontend/src/components/FilterBar/**`, 프리셋 | 카드 t42 영역. 섹터만 보기는 `AppContent`의 콜백으로 한다 |
| `frontend/src/components/StockExplorer/**`, `StockList` | 범위 밖(`StockTable.tsx` 포함 — 카드 t41·t42가 고치는 파일) |
| `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | 카드 t42가 섹터 RS 1개월 방향 열을 더하는 파일이다. t42는 웨이브 A 병합 뒤 시작한다. 이 카드는 건드리지 않는다(금지 경로) |
| `frontend/src/contexts/{MarketContext,ScreenContext,NavigationContext,SelectionContext}.tsx` | 접근 경로를 `AppContent` 소비로 정해 수정이 필요 없다 |
| SPEC-VALUE-LEADERS-001 이하 모든 다른 SPEC 디렉터리 | 읽기만 한다 |
| `backend/schemas/sector_advanced.py`, `backend/services/sector_advanced_service.py` | 별도 모델(`StockBubbleItem`)이 `near_52w_high`를 쓴다. 이 SPEC은 `StageStock`만 바꾼다 |
| 운영 DB `Output/stock_data_{weekly,daily}.db` | run 단계 검증은 읽기 전용(`mode=ro`)만, 쓰기 금지 |
| `.claude/settings.json`, 테마 캐시 | 쓰기 금지 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | **시장·기간 불일치**: 섹터 지표는 `AnalysisParamsContext`의 시장·기간(`MarketContext.tsx`가 읽음)을 따르고 그리드는 화면 시장 필터(`ScreenRequest.markets`)를 따른다. 같은 섹터 이름이어도 숫자가 그리드 종목 모집단과 어긋날 수 있다 | REQ-SEX-004(라벨과 불일치 안내). 불일치 판정식은 확인됨(§C-7): 화면 시장 = `markets`가 비었거나 둘 다면 `all`, 하나면 소문자, 분석 시장 = `all`/`kospi`/`kosdaq`. 불일치 빈도는 미측정. 확정 Q5=A |
| B2 | **형제 카드와의 파일 겹침**: 웨이브 A(t39·t40·t41 동시, 각자 worktree)와 t42(A 병합 뒤 시작)는 리더 전달값(2026-12-03)이다. 2026-12-03에 t39·t41·t42 plan을 읽은 결과(이후 형제 plan이 개정되어 줄 번호는 인용하지 않는다) `ChartGrid.tsx`·`AppContent.tsx`를 고치는 형제 카드는 없고(리더 확인, 개정 뒤 상태는 plan-audit iter-3이 재확인), t39는 stage 파일도 건드리지 않는다. 실제 겹침은 `stage.py`·`stage_service.py`·`types/stage.ts`(웨이브 A에서는 t41, 이후 t42)와 `global.css`(t39)·`CHANGELOG.md`다. v0.1.0의 "t39와 정면 충돌" 추정은 철회한다 | §F. 공유 파일은 **덧붙이기 전용**으로 설계한다(기존 줄 무수정, 끝에 새 줄). 병합 충돌은 리더가 푼다. 형제 plan은 미커밋 작업 사본이라 개정되면 §F를 다시 확인 — run M0가 공유 파일을 고치기 전에 형제 plan을 다시 읽는다 |
| B3 | **메모 연쇄**: `ChartGrid`는 `React.memo` 얕은 비교로 `ScreenContext` 연쇄를 막는다(`AppContent.tsx:20-23`의 `@MX:NOTE`). 새 prop의 정체성이 매 렌더 바뀌면 이 차단이 깨진다 | `sectorRanking`·`sectorMetricBasis`는 `useMemo`, `onSectorFilter`는 `applyFilters` 외 의존 없는 `useCallback`(현재 필터는 ref로 읽음), `activeSectorFilter`는 문자열 또는 null 원시값. AC-SEX-012가 `ChartGrid.perf` 기존 단언을 그대로 통과해야 함을 확인 |
| B4 | **29개 대분류 대 161개 묶음 키 불일치**: 섹터 지표는 대분류 키, 백엔드 정렬·`sectorKeyOf`는 "대 > 중" 키 | 구간 키를 대분류로 통일(확정 Q4=A)해 띠에 대분류 단위 섹터 지표를 단다. 구간 키 함수를 한 곳(`sectorSegments.ts`)에 둔다 |
| B5 | **검색 주입 종목 맨 앞 삽입**: 구간·쪽 계산이 한 칸씩 어긋날 수 있다 | 확인됨(`ChartGrid.tsx:141-146`): `injectedStock.code`가 `enrichedFilterResults`에 이미 있으면(`alreadyPresent`) 목록 그대로(오프셋 0), 없으면 `masterToStockItem(injectedStock)`을 맨 앞에 붙인다(오프셋 1). 이 항목은 `sector_major: null`·`sector_minor: null`이라(`:54`) 섹터를 알 수 없다 → REQ-SEX-013(칩 없음, 집계 제외, 오프셋만 반영). 확정 Q8=A |
| B6 | **4종목 미만 묶음·구간**: 운영 DB에서 4종목 이하 묶음이 12개. 한 쪽에 여러 섹터가 섞인다 | REQ-SEX-002(칩 여러 개), REQ-SEX-006, 확정 Q9=A |
| B7 | **FilterBar 덮어쓰기**: `FilterBar`는 자기 로컬 상태를 갖고 적용 때 `applyFilters(local)`을 부른다(`FilterBar.tsx:53` `useScreen`, 적용 핸들러). 섹터만 보기로 컨텍스트 필터를 바꾼 뒤 사용자가 `FilterBar`에서 다시 적용하면 `FilterBar`의 로컬 값(섹터 없음)이 덮어써 섹터만 보기가 조용히 풀린다 | 띠는 컨텍스트 `filters.sectors`를 읽어 상태를 표시하므로 표시는 정확하다. 풀림은 알려진 동작으로 두고 AC-SEX-008에 관측 단언을 둔다. FilterBar 선택기 방식은 이 문제가 없지만 t42와 충돌해 채택하지 않았다(확정 Q2=A) |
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
| C-1 | **확인됨(v0.2.0)** — 결정 Q1~Q9 확정 기록이 §G 표에 있음 | `grep -c "^| Q[1-9] " .moai/specs/SPEC-SECTOR-EXPLORE-001/plan.md` | 9. 아니면 blocker |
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
- 공유 파일(§F)은 덧붙이기 전용이다: 기존 줄을 바꾸지 않고 블록·목록의 끝에 새 줄을 더한다. 병합 충돌은 리더가 푼다.
- 섹터 순위 표(`SectorRankingTable.tsx`)와 `ChartCell.tsx`는 건드리지 않는다(카드 t42·t39 영역).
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

기록: 명령·결과 원문·HEAD SHA를 `progress.md` §E.2에 적고, 실패한 테스트 id 목록은 `.moai/state/verify/<session>/baseline-backend.txt`·`baseline-frontend.txt`에 저장해 경로를 인용한다. 비교식: (변경 후 실패 집합) − (M0 실패 집합) = 공집합. 형제 카드가 먼저 병합되어 main이 바뀌었다면 이 카드는 **자기 시작 HEAD에서** M0를 잰다(t42 plan의 M0와 같은 방식). **공유 파일을 처음 고치기 전에 형제 plan(t39·t41·t42)을 다시 읽고** §F가 적은 파일 겹침(특히 두 STRIP_KEYS 시험 파일의 예외 행, 병합 순서, `ChartGrid.tsx`·`AppContent.tsx` 비겹침)이 아직 맞는지 확인한다. 달라졌으면 §F를 고친 뒤 진행한다.

### M1 — 낙폭 필드 (데이터 모델, 확정 Q6=A)

모든 변경은 **덧붙이기 전용**이다(§F). 기존 줄은 바꾸지 않는다.

- `backend/schemas/stage.py`: `StageStock`의 필드 목록 맨 끝(`overheat: OverheatModel | None = None` 다음 줄, 2026-12-03 읽음)에 `dd_52w_pct: float | None = None` 한 줄.
- `backend/services/stage_service.py`: `_load_extended_weekly_fields`(`:153-196`)는 이미 `for name, chg_1w, chg_3m, close, max52 in rows`로 두 값을 푼다(`:187`, 읽음). `out[name] = {`(`:191`) 앞에 `close`·`max52`로 낙폭을 계산하는 새 줄들을 넣고, 딕셔너리의 마지막 항목(`"near_52w_high": near_52w_high,` `:194`) 뒤에 `"dd_52w_pct": dd_52w_pct,` 한 줄을 붙인다. `get_stage_overview`의 `StageStock(...)` 생성 두 곳은 마지막 인수 `near_52w_high=…get("near_52w_high"),`(후보 `:378`, 전체 `:423`) 뒤에 `dd_52w_pct=…get("dd_52w_pct"),` 한 줄씩 붙인다. 두 곳 모두 마지막 인수 줄이 쉼표로 끝나므로(2026-12-03 읽음) 기존 줄을 바꾸지 않는다.
- `frontend/src/types/stage.ts`: `Stage2Candidate`(`all_stocks[]` 원소 타입 — `StageOverviewResponse.all_stocks: Stage2Candidate[]`, `:104-108`)의 맨 끝 필드 뒤, 닫는 중괄호 직전에 `dd_52w_pct?: number | null` 한 줄. 인터페이스 끝의 정확한 줄은 읽지 않았다(미확인 — run 단계가 확인).
- 기존 `_load_extended_weekly_fields`의 호출자는 `stage_service.py:284` 한 곳이고 테스트가 직접 부르지 않는다(plan 단계 grep).

### M2 — 구간·섹터 띠·점프 (화면 구성, 확정 Q1·Q4·Q8·Q9)

- 새 `frontend/src/components/ChartGrid/sectorSegments.ts`(순수 함수 + 단위 테스트).
- 새 `frontend/src/components/ChartGrid/SectorStrip.tsx`(띠 칩, 지표 칸, 기준 라벨, 점프 선택, 비교 토글 자리).
- `ChartGrid.tsx`: 구간 계산 입력은 `enrichedFilterResults`(주입 종목 제외), 현재 쪽 칩은 `visibleStocks`에서 prepend된 주입 종목을 뺀 나머지로 만들고, 도구줄 아래에 `SectorStrip`을 그린다. 점프는 `goToPage(Math.floor((구간.첫위치 + 오프셋) / gridSize))`, 오프셋 = `displayedStocks.length − enrichedFilterResults.length`.
- `AppContent.tsx`: `useMarket()`·`useAnalysisParams()`로 `sectorRanking`·`sectorMetricBasis`를 만들어 내린다.

### M3 — 섹터만 보기 (화면 흐름, 확정 Q2=A)

- `AppContent.tsx`: `onSectorFilter(sector | null)`와 `activeSectorFilter`.
- `SectorStrip.tsx`: "이 섹터만 보기"·"전체 보기" 컨트롤. 이전 섹터 조건은 `ChartGrid`의 ref에 보관.
- 적용 후 `goToPage(0)`(B11).

### M4 — 비교 모드 (화면 구성, 확정 Q3=A·Q7=A)

- 새 `frontend/src/components/ChartGrid/SectorComparePanel.tsx`. **열은 최소 집합: 종목명·낙폭(`dd_52w_pct`)·RS 변화(`rs_1m − rs_12m`)·1W·3M·Stage.** 1개월 RS 열은 두지 않는다(REQ·AC를 Tier M 상한 안에 두기 위한 축소).
- `ChartGrid.tsx`의 기존 stage overview effect(`:102-121`, `[dataVersion]`)에서 `all_stocks`를 읽는 자리에 비교 map(`name → {stage, chg_1w, chg_3m, rs_1m, rs_12m, dd_52w_pct}`)을 함께 만든다. `rs_1m`·`rs_12m`은 RS 변화 계산 입력이다. **새 요청 없음**.
- RS 변화 = `rs_1m − rs_12m`(둘 다 있을 때만).

### M5 — 마무리 (기계적)

- `frontend/src/styles/global.css`: 새 클래스를 **파일 끝**의 새 묶음에 덧붙인다(파일의 마지막 규칙은 `.def-tooltip { … }`, 2026-12-03 읽음). 기존 `.chart-grid-toolbar`(`:788`)·`.chart-grid-cells`(`:810`) 규칙은 바꾸지 않는다.
- 기존 테스트 예외 2건(아래 표 — 선언 줄의 집합 리터럴 끝에 `"dd_52w_pct"` 추가), 새 테스트 3개.
- `CHANGELOG.md` `[Unreleased]` 항목 한 줄 덧붙임(sync 단계가 쓴다 — run 단계는 건드리지 않는다).
- 범위 점검(acceptance.md §범위 점검), 타입 검사 두 설정.

**실행 순서(의존)**: M0(변경 전 기준선) → M1(독립) → M2 → M3·M4(둘 다 M2 뒤, 서로 독립) → M5. M4의 낙폭 열은 M1이 먼저 끝나야 값이 있다.

### 수정 예정 파일

`acceptance.md` 범위 점검의 표·정규식과 같은 집합이다. 한쪽을 바꾸면 다른 쪽도 바꾼다. 웨이브 구성(웨이브 A = t39·t40·t41 동시, t42는 A 병합 뒤 시작)은 리더 전달값이고, "다른 카드와 겹침" 칸의 파일 목록은 형제 카드 plan.md 세 개를 **2026-12-03에 직접 읽고** 쓴 것이다(읽은 위치와 줄은 §F). 세 plan은 그 시점에 형제 worktree의 미커밋 작업 사본이라 이후 개정될 수 있다. 공유 파일은 모두 덧붙이기 전용이다.

| 파일 | 변경 | 마일스톤 | 다른 카드와 겹침 · 덧붙임 규칙 |
|------|------|----------|-------------------------------|
| `backend/schemas/stage.py` | `StageStock` 필드 목록 맨 끝에 `dd_52w_pct` 1줄 덧붙임 | M1 | **공유(덧붙임)**: 웨이브 A의 t41(`rs_missing_reason` 선택 필드)이 같은 파일을 고친다. 둘 다 목록 끝에 덧붙이면 같은 자리 충돌 — 리더가 풀고 두 줄을 모두 남긴다. t39는 이 파일을 건드리지 않는다(리더 확인, 읽은 t39 plan 파일 목록에도 없음). t42(`weak_base`)는 A 병합 뒤 시작 |
| `backend/services/stage_service.py` | 낙폭 계산 새 줄(`_load_extended_weekly_fields` 안), 딕셔너리 끝 키 1줄, `StageStock(...)` 두 곳에 마지막 인수 1줄씩 | M1 | **공유(덧붙임)**: 웨이브 A의 t41이 **같은 함수** `_load_extended_weekly_fields`에 `Volume`·`RS_12M` 읽기를 더하고 **같은 두 생성부**에 필드를 넘긴다. 같은 자리 덧붙임 충돌은 리더가 푼다. t42는 응답 조립 뒤 `_apply_weak_base_fields`로 배선한다 — 다른 자리, A 병합 뒤 |
| `frontend/src/types/stage.ts` | `Stage2Candidate` 맨 끝에 `dd_52w_pct?` 1줄 덧붙임 | M1 | **공유(덧붙임)**: t41(`Stage2Candidate.rs_missing_reason?` — 같은 인터페이스, 웨이브 A), t42(`WeakBase` 타입·`weak_base_thresholds` — A 병합 뒤) |
| `frontend/src/AppContent.tsx` | `useMarket`·`useAnalysisParams` 호출, `ChartGrid`에 새 prop 4~5개, 콜백 | M2·M3 | 없음 — t39·t41·t42 plan 어디에도 이 파일이 없다(확인) |
| `frontend/src/components/ChartGrid/ChartGrid.tsx` | 구간·칩·점프·비교 map·`SectorStrip`/`SectorComparePanel` 렌더, props 인터페이스에 선택 prop 추가 | M2·M3·M4 | **없음** — t39는 이 파일을 건드리지 않는다(리더 확인, plan-audit iter-3이 세 형제 plan에서 재확인). t41 plan은 `ChartGrid/*`를 건드리지 않는 파일로 적었고 t42 plan에도 없다. 웨이브 A에서 이 파일을 고치는 카드는 이 카드뿐 |
| `frontend/src/components/ChartGrid/sectorSegments.ts` (새) | 순수 함수 | M2 | 없음(새 파일) |
| `frontend/src/components/ChartGrid/SectorStrip.tsx` (새) | 띠·점프·섹터만 보기·비교 토글 | M2·M3 | 없음 |
| `frontend/src/components/ChartGrid/SectorComparePanel.tsx` (새) | 비교 표(최소 열 집합) | M4 | 없음 |
| `frontend/src/styles/global.css` | 새 클래스 묶음을 파일 끝에 덧붙임 | M5 | **공유(덧붙임)**: 웨이브 A의 t39가 이 파일을 고친다(`.chart-cell-rs` 근처 규칙). 이 SPEC은 파일 끝에 덧붙여 줄이 떨어져 있다. t41·t42 plan은 이 파일을 적지 않았다(이후 더할 가능성은 배제하지 못함). 접두 `sector-explore-`와 시작 주석 `/* SPEC-SECTOR-EXPLORE-001 */`로 묶는다 |
| `backend/tests/test_price_badges_api.py` (기존) | `PBG_STRIP_KEYS`(`:46`, 현재 `{"stage_basis", "weekly30", "overheat", "pbg_thresholds"}` 한 줄 — 2026-12-03 읽음)의 집합 끝에 `"dd_52w_pct"` 덧붙임 | M5 | **공유(덧붙임, 예외 행 확정)**: t41·t42도 `StageStock`에 새 키를 더하며 두 plan 모두 이 파일의 STRIP_KEYS 수정을 예외 행(확정)으로 올렸다(plan-audit iter-3 확인; t41은 정의 다음 줄에 `|=` 한 줄을 더하고 t42는 A 병합 뒤 집합 끝에 더한다). 이 SPEC은 선언 줄의 집합 끝에 덧붙인다. 같은 줄 병합 충돌은 리더가 풀어 키를 모두 남긴다. 개정 뒤 형제 plan을 이 SPEC 작성자가 직접 다시 읽지는 않았으므로 run M0가 재확인한다 |
| `backend/tests/test_value_leaders_api.py` (기존) | `TV_STRIP_KEYS`(`:56`, 현재 `set(TV_VALUE_KEYS) \| set(TV_FLAG_KEYS) \| {"tv_thresholds", "tv_windows"}` — 2026-12-03 읽음)의 마지막 집합 리터럴 끝에 `"dd_52w_pct"` 덧붙임 | M5 | 위와 같음 |
| `backend/tests/test_sector_explore_api.py` (새) | AC-SEX-011 | M1 | 없음 |
| `frontend/src/__tests__/SectorExploreApp.test.tsx` (새) | AC-SEX-002~010, 012, 013 (`AppContent` 실렌더) | M2~M4 | 없음 |
| `frontend/src/components/ChartGrid/__tests__/sectorSegments.test.ts` (새) | AC-SEX-001 | M2 | 없음 |
| `CHANGELOG.md` | `[Unreleased]` 항목 한 줄 덧붙임 | sync 단계 | **공유(덧붙임)**: t39·t41·t42 plan 모두 sync 단계가 `[Unreleased]`에 쓴다고 적었다(줄 번호는 인용하지 않는다). 같은 절에 한 줄씩 붙이므로 병합 순서에 따라 한 줄 충돌 — 항목은 모두 남긴다(리더가 푼다) |

**건드리지 않는 파일**(허용 목록 밖): `ChartCell.tsx`(t39), `useChartGrid.ts`, `FilterBar/**`, `StockExplorer/**`(`StockTable.tsx` 포함 — t41·t42), `SectorAnalysis/SectorRankingTable.tsx`(t42), `MarketContext.tsx`, `ScreenContext.tsx`, `NavigationContext.tsx`.

## §F 다른 카드와의 겹침 — 리더가 병합 순서를 정할 때 보는 곳

근거는 두 가지다. (1) 웨이브 구성은 리더가 2026-12-03에 전달한 값이며 이 plan이 직접 검증하지 않았다: **웨이브 A = t39(RS 판독성)·t40(이 카드)·t41(신규 상장 결측)이 각자 worktree에서 동시에 진행하고, t42(약한 베이스 목록)는 A가 main에 병합된 뒤 시작한다.** (2) 파일 목록은 형제 카드 plan.md 세 개를 **2026-12-03에 직접 읽은 것**이다. 읽은 파일은 각 형제 worktree의 미커밋 작업 사본이라 이후 개정될 수 있고, 개정되면 이 절을 다시 확인해야 한다.

- t39: `/Users/byunjungwon/orca/workspaces/my_chart/t39/.moai/specs/SPEC-RS-READABILITY-001/plan.md` §1
- t41: `/Users/byunjungwon/orca/workspaces/my_chart/t41/.moai/specs/SPEC-NEW-LISTING-GAP-001/plan.md` "수정 예정 파일"
- t42: `/Users/byunjungwon/orca/workspaces/my_chart/t42/.moai/specs/SPEC-WEAK-BASE-LISTS-001/plan.md` §C

쉬운 말로 정리한다.

- **`ChartGrid.tsx`와 `AppContent.tsx`를 고치는 형제 카드는 없다.** 리더가 확인했다: t39는 stage 파일(`stage.py`·`stage_service.py`·`types/stage.ts`)도 `ChartGrid.tsx`도 건드리지 않는다. 읽은 t39 plan도 같다 — `ChartGrid.tsx` 무수정을 명시하고 수정 파일은 `ChartCell.tsx`·`rsLineStyle.ts`·`chart.py`·`chart_service.py`·`types/chart.ts`·`global.css`다. t41 plan은 `ChartGrid/*`를 "건드리지 않는 파일"로 적었고, t42 plan에도 `ChartGrid`·`AppContent`·`FilterBar`가 없다. plan-audit iter-3이 개정 뒤 세 형제 plan에서 `ChartGrid.tsx`·`AppContent.tsx`를 고치는 카드가 없음을 다시 확인했다. 형제 plan들이 서로 반대로 가정했던 부분은 틀렸다(리더 정정). 이 카드는 `ChartCell.tsx`도 건드리지 않는다.
- **섹터 순위 표는 t42의 파일이다.** t42가 섹터 RS 1개월 방향 열을 `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx`에 더한다(경로는 2026-12-03 `ls`로 확인). t42는 웨이브 A 병합 뒤에 시작하므로 A 안에서 부딪히지 않지만, 이 카드는 그 파일을 **금지 경로**로 둔다(acceptance.md 범위 점검).
- **실제로 겹치는 곳은 아래 공유 파일이다.** 모두 **덧붙이기 전용**으로 설계한다: 기존 줄을 바꾸지 않고, 블록·목록의 끝에 새 줄을 더한다. 둘 이상의 카드가 같은 자리 끝에 덧붙이면 같은 자리 충돌이 나는데, 항목은 모두 남기고 **병합 충돌은 리더가 푼다.**

| 공유 파일 | 같이 고치는 카드 | 이 카드의 덧붙임 |
|-----------|------------------|------------------|
| `backend/schemas/stage.py` | 웨이브 A: t41(`rs_missing_reason`). 이후: t42(`weak_base`, `weak_base_thresholds`) | `StageStock` 필드 목록 맨 끝에 `dd_52w_pct` 1줄 |
| `backend/services/stage_service.py` | 웨이브 A: t41 — **같은 함수** `_load_extended_weekly_fields`와 **같은 두 `StageStock(...)` 생성부**이후: t42 — 응답 조립 뒤 `_apply_weak_base_fields`, 다른 자리 | 계산 새 줄, 딕셔너리 끝 키 1줄, 두 생성부의 마지막 인수 1줄씩 |
| `frontend/src/types/stage.ts` | 웨이브 A: t41(`Stage2Candidate.rs_missing_reason?` — 같은 인터페이스). 이후: t42(`WeakBase`·`weak_base_thresholds`) | `Stage2Candidate` 맨 끝에 `dd_52w_pct?` 1줄 |
| `frontend/src/styles/global.css` | 웨이브 A: t39(`.chart-cell-rs` 근처 규칙). t41·t42 plan은 이 파일을 적지 않았다(이후 더할 가능성은 배제하지 못함) | 파일 끝에 접두 `sector-explore-` 클래스 묶음 |
| `CHANGELOG.md` | t39·t41(웨이브 A), t42(이후) — 각 plan이 sync 단계에서 `[Unreleased]`에 쓴다고 적음 | `[Unreleased]`에 이 카드 항목 한 줄(sync 단계) |
| `backend/tests/test_price_badges_api.py`의 `PBG_STRIP_KEYS`(`:46`), `backend/tests/test_value_leaders_api.py`의 `TV_STRIP_KEYS`(`:56`) | t41·t42도 `StageStock`에 새 키를 더하며 두 plan 모두 이 두 파일의 수정을 **예외 행(확정)**으로 올렸다(plan-audit iter-3 확인): t41은 정의 다음 줄에 `\|=` 한 줄을 더하고, t42는 A 병합 뒤 같은 집합 끝에 더한다. 같은 줄 병합 충돌은 리더가 풀어 키를 모두 남긴다. 이 SPEC 작성자는 개정 뒤 형제 plan을 직접 다시 읽지 않았으므로 run M0가 재확인한다 | 선언 줄의 집합 리터럴 **끝에** `"dd_52w_pct"` 추가(다른 줄 무변경) |
| `frontend/src/components/StockExplorer/StockTable.tsx` | t41·t42 | 이 카드는 건드리지 않는다(`StockExplorer/**` 금지 경로) |

- **기준선 건**: t42 plan의 M0는 `/api/stage/overview`와 `/api/sectors/ranking` 응답 키 목록을 변경 전에 캡처한다. t42는 웨이브 A 병합 뒤 시작하므로 그 M0는 이 카드의 `dd_52w_pct`가 들어간 main에서 잰다. 이 SPEC의 §E M0도 각 카드가 자기 시작 HEAD에서 재는 방식이다.
- **읽기 전용 소비**: t42는 `SectorRankItem`에 선택 필드(`rs_1m_med` 등)를 더한다(`schemas/sector.py`·`types/market.ts`). 이 SPEC은 `SectorRankItem`을 읽기만 하고 모든 필드를 선택으로 다루므로 파일 겹침이 없고, 추가 필드는 띠 표시에 영향이 없다.
- **병합 순서**: 파일 때문에 이 카드를 다른 카드와 직렬로 돌려야 하는 곳은 위 공유 파일뿐이고, 한 줄~몇 줄 단위의 덧붙임이라 어느 순서든 병합 때 리더가 맞출 수 있다. t41과 t42 사이의 병합 순서는 t41 plan이 "순서 무관"(웨이브 A 안에서는 어느 카드가 먼저든 된다)으로 적었다(plan-audit iter-3 확인). 웨이브 구성상 t42는 A 병합 뒤에 시작하므로 이 카드와 t42 사이에는 순서 문제가 없고, 실제 병합 순서는 리더가 정한다. 이 카드는 변경이 가장 작아(필드 1개, 계산 몇 줄, 생성부 인수 1개씩) 어느 순서에서도 충돌 해소 비용이 가장 낮다.
- **라이브 확인**: t39가 셀 머리글을 바꾸면 이 카드의 띠와 한 화면에 나란히 보이므로 라이브 확인은 웨이브 A 병합 뒤 한 번에 한다.

## §G 확정된 결정

2026-12-03 리더가 Q1~Q9를 **모두 A안으로 확정했다**(근거: 작업자 권장안, 사용자 위임). 권장안은 이 저장소에서 같은 종류의 선택을 관측한 기록이 없는 정적 기본값이었고, 사용자가 직접 고른 것이 아니라 위임 권한으로 확정된 것이다. spec.md §2 표와 같은 내용이다.

| 결정 | 주제 | 확정 내용 | 파일 영향 |
|------|------|-----------|-----------|
| Q1 | 섹터 경계 표시의 모양·위치 | 도구줄과 셀 영역 사이의 섹터 띠(strip). 현재 쪽의 섹터를 칩으로 보여 준다 | `ChartCell.tsx` 무수정, 새 컴포넌트 1개 |
| Q2 | 바로가기·필터의 진입점 | 그리드 도구줄에 점프 선택 + 띠의 "이 섹터만 보기". 필터 변경은 `AppContent`가 넘기는 콜백으로 `applyFilters` | `AppContent.tsx`, `ChartGrid.tsx`. `FilterBar` 무수정 |
| Q3 | 비교 보기 | 그리드 모드(토글). 켜면 비교 표가 셀 위에 나온다. 새 탭이 아니다. 표 열은 최소 집합(종목명·낙폭·RS 변화·1W·3M·Stage) | `ChartGrid.tsx`, 새 컴포넌트 1개 |
| Q4 | 구간·머리글 단위 | 대분류(29개). S1 지표 키(`SectorRankItem.name`)·API `sectors` 필터와 같은 단위 | `sectorSegments.ts` |
| Q5 | 머리글 지표의 시장·기간 기준 | `MarketContext` 값(시장·기간은 `AnalysisParamsContext`)을 그대로 쓰고 기준을 라벨로 밝히며 화면 시장 필터와 다르면 안내. 새 요청 없음 | `AppContent.tsx`, `SectorStrip.tsx` |
| Q6 | 조정기 낙폭의 정의 | 52주 최고 종가 대비 `(Close/MAX52 − 1)×100`. 새 필드 `dd_52w_pct` 1개(`MAX52`는 종가의 52봉 이동 최댓값 — `my_chart/price.py:149`) | `stage.py`, `stage_service.py`, `types/stage.ts` |
| Q7 | RS 변화의 정의 | `rs_1m − rs_12m`(응답에 이미 있는 두 값의 차). 새 필드 없음. 라벨에 정의를 적는다 | 프론트 계산만 |
| Q8 | 검색 주입 종목의 취급 | 구간·칩·점프 개수·비교 표에서 제외하고 칩은 만들지 않는다(섹터 미상). 점프 도착 쪽 계산에만 오프셋 1을 반영 | `ChartGrid.tsx` |
| Q9 | 종목이 적은 구간의 점프 | 점프는 구간 첫 종목이 있는 쪽으로. 한 쪽에 여러 섹터가 있으면 띠가 모두 표시. 섹터가 2개 미만이면 선택 비활성. 쪽 수 불변 | `ChartGrid.tsx`, `SectorStrip.tsx` |

확정 결정이 기대는 코드 사실(확인됨, 2026-12-03 읽음):

- Q8: 주입 종목이 목록에 이미 있으면 목록 그대로(평범한 구성원, 오프셋 0)이고, 없으면 `masterToStockItem`이 만든 항목이 맨 앞에 붙는데 이 항목은 `sector_major`·`sector_minor`가 null이라 그리드가 섹터를 알 수 없다(`ChartGrid.tsx:48-67,141-146`).
- Q6: 주봉 DB의 `MAX52`·`MAX10` 열은 이미 있다(`my_chart/db/weekly.py:41,105`). 이 SPEC은 `MAX52`만 쓴다.

채택하지 않은 안(참고용 기록, 이 SPEC의 요구사항에 들지 않는다):

- Q1: 셀 안(머리글) 경계 표시(`ChartCell.tsx`를 고쳐야 해 t39와 같은 파일), 섹터 경계에 빈 셀을 끼워 쪽을 맞추는 방식(쪽 수·종목 번호 계산이 바뀜).
- Q2: `FilterBar`에 섹터 선택기 추가(t42 영역), `SelectionContext.selectedSector` 추종(점프만 되고 섹터만 보기 없음).
- Q3: 새 탭(`TabContext`·`TabNavigation`·`AppContent` 탭 패널 추가), 종목 탐색 탭 재사용(`StockExplorer/**` 수정이 필요해 t41·t42와 겹침).
- Q4: 대 > 중 단위(161개), 대분류 머리글 + 중분류 소칩.
- Q5: 화면 시장 필터에 맞춘 별도 섹터 순위 요청, 시장이 다르면 지표 숨김.
- Q6: 최근 10주 최고 종가 대비(`MAX10`), 최근 고점에서 저점까지 최대 낙폭.
- Q7: 지난주 대비 RS 1M 변화, 두 열 모두.
- Q8: 주입 종목을 일반 구성원으로 포함, 주입 종목이 있는 동안 띠·점프 숨김.
- Q9: 4종목 미만 구간을 쪽 시작에 맞춰 정렬, 4종목 미만 구간을 점프 목록에서 숨김.

## §H 교차 참조

- `spec.md` §2 확정된 결정, §3 요구사항, §3.7 화면 요소 대응
- `acceptance.md` 인수 기준과 범위 점검
- `research.md` §R1~R7 조사 근거, §R8 기존 테스트 영향 조사, §R9 계획 시점에 읽어 확정한 사실(v0.1.1)
- SPEC-VALUE-LEADERS-001(섹터 지표), SPEC-DATA-FRESHNESS-001(`dataVersion`, 합성 테스트 틀 `DataFreshnessApp.test.tsx`), SPEC-PRICE-BADGES-001(`StageStock` 확장 선례, 기준선 비교 테스트), SPEC-TEST-HERMETIC-001(밀폐 테스트)
