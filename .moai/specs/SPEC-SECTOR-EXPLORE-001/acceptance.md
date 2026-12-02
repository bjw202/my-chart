# SPEC-SECTOR-EXPLORE-001 인수 기준

> **v0.2.1 개정(2026-12-03)**: plan-audit iter-3의 D14·D16을 반영했다. 형제 plan의 개정 뒤 상태(t41·t42의 STRIP_KEYS 예외 행 확정)를 미검증 목록에 맞게 고쳤고, AC-SEX-016(f)의 덧붙임 확인을 `git diff --numstat` 삭제 열 합계로 바꿔 내용이 `-`로 시작하는 줄을 놓치는 한계를 없앴다. AC는 16개 그대로다.
>
> **v0.2.0 개정(2026-12-03)**: 리더가 결정 Q1~Q9를 모두 A안으로 확정했다(근거=작업자 권장안, 사용자 위임). "근거 결정" 표기를 "확정 결정"으로 바꾸고 열린 결정 표시와 조건부 문구를 지웠다. AC-SEX-010의 열을 최소 집합(종목명·낙폭·RS 변화·1W·3M·Stage)으로 줄였다. 금지 경로에 `SectorRankingTable.tsx`(카드 t42)를 더했고, 공유 파일은 덧붙이기 전용임을 AC-SEX-015(b)·AC-SEX-016(f)·예외 행에 적었다. AC는 16개 그대로다.
>
> **v0.1.2 개정(2026-12-03)**: plan-audit iter-2의 D13을 반영했다 — 구간 위치의 기준을 하나로 고정했다. 구간은 주입 종목을 뺀 목록 기준이고 위치는 밀리지 않으며, 오프셋은 점프 도착 쪽 계산에서만 더한다(AC-SEX-001(e)를 AC-SEX-006의 숫자와 맞춤).
>
> **v0.1.1 개정(2026-12-03)**: plan-audit iter-1의 D3~D10을 반영했다 — AC-SEX-006 기대 쪽 번호를 숫자로 고정, AC-SEX-015(a)가 plan.md §E M0의 기준선 기록을 인용, 칩 형식·이유 문구 출처를 REQ에 맞춤, 기존 테스트 표에 백엔드 8개 파일 행 추가, 계획 시점에 읽을 수 있던 사실 확정. (결정 Q1~Q9는 그 시점에 열려 있었고 v0.2.0에서 확정되었다.)
>
> 이 문서는 검증 층이다. 각 항목은 `AC-SEX-###` 이름표가 붙은 Given/When/Then이며, 통과·실패로 판정할 수 있는 명령을 갖는다. 요구사항 원문은 `spec.md` §3(GEARS). 아래 명령은 이 SPEC 작성 중 **실행하지 않았다**(미검증). run 단계가 실행하고 명령과 출력 원문을 `progress.md` §E.2에 기록한다.
>
> **확정 결정**: 결정 Q1~Q9는 2026-12-03에 모두 A안으로 확정되었다(`plan.md` §G). 각 AC의 기대값은 확정된 결정 하나에 대해서만 적었다. 각 AC 아래 "확정 결정" 줄에 기대는 결정을 적었다.
>
> **대조 단언 규칙(교훈 #9)**: "대조 단언"이라 적은 항목은 작성했다는 사실이 아니라 **되돌렸을 때 RED가 관측되는지**로 판정한다. run 작업자는 각 AC에 적힌 한 줄 되돌림을 실제로 적용하고, 테스트가 RED가 되는 출력 원문을 `progress.md` §E.2에 기록한 뒤 되돌림을 원복하고 GREEN을 다시 관측한다. 이 문서 작성 시점에는 미관측이다. 되돌림 RED를 만들 수 없는 AC는 그 이유를 적었다.
>
> **코드베이스 주장 규칙(교훈 #10)**: 코드베이스 주장을 포함하는 AC는 프로브 명령을 가진다. "프로브:" 줄이 그것이다.
>
> **[HARD] 컨테이너 렌더 규칙**: 새 prop이나 새 응답 필드를 화면에 연결하는 요구사항의 AC는 **그 값을 받아 넘기는 부모 컴포넌트를 렌더하는 테스트**로 판정한다. 자식(`ChartGrid`)에 값을 직접 넣어 렌더하는 테스트만으로는 통과로 보지 않는다. 이 SPEC의 부모는 `AppContent`이고, 새 prop(`sectorRanking`, `sectorMetricBasis`, `onSectorFilter`, `activeSectorFilter`)을 모두 `AppContent`가 만들어 `ChartGrid`에 내린다. 따라서 AC-SEX-002~010, 012, 013은 **`AppContent`를 실제 공급자 트리와 함께 렌더**한다. 틀은 `frontend/src/__tests__/DataFreshnessApp.test.tsx`다(공급자 순서 `AnalysisParams > DataLoad > Selection > Market > Tab > Screen > Navigation > Watchlist`, api 모듈 목, `lightweight-charts`·`echarts-for-react` 목). 선례: 웨이브 3에서 `StockExplorer`가 `pbg_thresholds`를 `StockTable`에 넘기지 않았는데 자식 단위 테스트는 통과했다.
>
> **밀폐 규칙**: 모든 테스트는 합성 데이터와 목만 쓴다. 운영 `Output/` DB에 쓰는 검증은 없다. 개발 서버는 띄우지 않는다. 운영 DB는 필요하면 `mode=ro`로만 읽는다(`plan.md` §C-8).
>
> **명령 표기**: `.venv/bin/…`는 저장소 규약 표기다. 이 worktree에는 `.venv`와 `frontend/node_modules`가 없다(plan 단계 관측). run 단계는 주 체크아웃 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/…` 절대 경로로 바꿔 실행하고, pytest는 `HOME`과 `AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출로 돈다(프로젝트 교훈: 실제 `~/.goose-harness` 오염). 프론트 테스트는 `npm --prefix frontend run test -- <패턴>`으로 돈다(저장소 루트의 vitest는 `.claude/worktrees` 테스트까지 모은다). `node_modules` 준비 방식은 run 단계가 §E.2에 적는다.
>
> **두 기준**: (1) 기준선은 run 단계 첫 작업인 `plan.md` §E **M0**(변경 전 HEAD에서 백엔드 전체·프론트 전체·타입 검사 두 설정을 한 번씩 돈 기록)이다. "새 실패 0"은 이 기준선 대비이고, M0 기록(HEAD SHA, 명령, 실패 id 목록 파일 경로)이 `progress.md` §E.2에 없으면 해당 AC는 판정할 수 없어 FAIL이다. (2) "이 카드가 파일을 바꿨는가"(범위 점검, 무변경 확인)는 `git diff --name-only main...HEAD`로 잰다.
>
> **격자 크기**: 아래 쪽 계산은 격자 크기 4를 쓴다. 기본값이 4임은 plan 단계에서 읽어 확인했다(`frontend/src/contexts/NavigationContext.tsx:20`). 그래도 쪽 번호를 단언하는 테스트(AC-SEX-005, 006)는 기본값에 기대지 않고 첫 단계에서 격자 토글로 4를 명시 설정한 뒤 현재 격자 크기가 4임을 단언한다.
>
> **공통 합성 픽스처(`SectorExploreApp.test.tsx`)**: 스크린 응답을 3개 섹터 10종목으로 만든다 — 반도체 5(메모리반도체 2 + 반도체_장비 3), 로봇 3, 조선 2, 목록 순서는 이 순서. 격자 4에서 쪽 구성은 0쪽 = 반도체 4, 1쪽 = 반도체 1 + 로봇 3, 2쪽 = 조선 2. stage overview 응답은 10종목 모두에 대해 `rs_1m`, `rs_12m`, `chg_1w`, `chg_3m`, `stage`, `dd_52w_pct`를 서로 다른 값으로 둔다. 섹터 순위 응답은 반도체·로봇에만 값이 있고 조선은 순위 응답에 없다.

## AC 목록 (16개, Tier M 상한 16)

### AC-SEX-001 — 구간 계산 (REQ-SEX-001, 013 오프셋)

- 확정 결정: Q4=A, Q8=A.
- 렌더 대상: 없음(순수 함수 단위). 이 AC는 요구사항 연결이 아니라 계산 정확성이므로 컨테이너 규칙의 대상이 아니다. 화면 연결은 AC-SEX-002·005·006이 판정한다.
- **Given** 대분류가 [반도체×5, 로봇×3, 조선×2] 순서인 목록, [반도체×2, 로봇×1, 반도체×2](비연속) 목록, 빈 대분류가 섞인 목록, 빈 목록, 그리고 AC-SEX-006 전용 픽스처의 표시 목록 `[X, 반도체×3, 로봇×3, 조선×2]`에서 주입 종목 X를 뺀 목록 `[반도체×3, 로봇×3, 조선×2]`(구간 계산의 입력은 항상 주입 종목을 뺀 목록이다 — REQ-SEX-013). 오프셋 1은 구간 계산의 입력이 아니라 도착 쪽 계산의 입력이다.
- **When** 구간 계산을 호출한다.
- **Then** (a) 첫 목록은 3개 구간, 각 구간의 `첫 위치/끝 위치/개수`가 (0,4,5)(5,7,3)(8,9,2). (b) 비연속 목록은 반도체 구간 2개와 로봇 1개로, 점프 대상 목록용 집계는 반도체를 한 번만 담고 개수는 4다. (c) 빈 대분류는 "기타" 구간이다. (d) 빈 목록은 구간 0개. (e) 주입 종목을 뺀 8종목 목록은 구간 3개이고 `첫 위치/끝 위치/개수`가 (0,2,3)(3,5,3)(6,7,2)다 — 위치는 주입 종목을 뺀 목록 기준이며 오프셋만큼 밀리지 않는다. 같은 구간에 오프셋 1과 격자 크기 4를 넣은 도착 쪽 계산은 floor((첫 위치 + 오프셋) / 4)로 반도체 0, 로봇 1, 조선 1이고(AC-SEX-006 (a)(b)의 숫자와 같다), 오프셋 0이면 반도체 0, 로봇 0, 조선 1이다. (f) 입력 배열이 변경되지 않는다(원본 순서·길이 동일).
- 검증: `npm --prefix frontend run test -- sectorSegments`
- 대조 단언: 연속 비교 `prev.key !== cur.key`를 `false`로 바꾸면(모든 종목이 한 구간) (a)가 RED. 도착 쪽 계산의 오프셋을 항상 0으로 바꾸면 (e)의 로봇 1이 0이 되어 RED. 구간 위치에 오프셋을 미리 더하는 식으로 바꾸면 (e)의 위치 (0,2,3)(3,5,3)(6,7,2)가 밀려 RED(오프셋이 이중으로 더해져 도착 쪽도 틀어진다). 같은 명령으로 관측한다.

### AC-SEX-002 — 섹터 띠가 현재 쪽의 섹터를 보인다 (REQ-SEX-002)

- 확정 결정: Q1=A.
- 렌더 대상: `AppContent`(실제 공급자 트리). 차트 그리드 탭 → `ChartGrid` 안의 띠.
- **Given** 공통 픽스처로 `AppContent`를 렌더하고 스크린 결과가 도착했다.
- **When** (a) 0쪽, (b) 다음 쪽으로 이동해 1쪽, (c) 2쪽을 본다. (d) 스크린 결과가 빈 목록인 경우도 본다.
- **Then** 각 칩은 구간 이름과 `n/N`(n = 이 쪽의 그 섹터 종목 수, N = 전체 목록의 그 섹터 종목 수 — REQ-SEX-002)을 보인다. (a) 반도체 칩 1개(`4/5`), (b) 반도체 칩(`1/5`)과 로봇 칩(`3/3`) 2개가 이 순서로, (c) 조선 칩(`2/2`) 1개, (d) 띠가 그려지지 않는다(띠를 찾는 쿼리가 비어 있다). 도구줄·셀 영역은 기존과 같다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-002"`
- 대조 단언: `ChartGrid.tsx`에서 `<SectorStrip …/>` 렌더 줄을 지우면 (a)~(c)가 RED. 한 쪽에 칩이 둘이어야 하는 (b)를 겨눠 "현재 쪽 첫 종목 섹터만 표시"로 바꾸면 (b)가 RED.

### AC-SEX-003 — 띠에 S1 지표가 그대로 표시되고 결측은 "—"+이유 (REQ-SEX-003)

- 확정 결정: Q5=A, Q4=A.
- 렌더 대상: `AppContent`(실제 `MarketProvider`가 섹터 순위 목 응답을 받음). 값을 넘기는 부모는 `AppContent`다.
- 프로브: `grep -n "sectorRanking" frontend/src/contexts/MarketContext.tsx`(공급자가 `sectorRanking`을 노출함을 확인). `AppContent.tsx`에서 `useMarket()`을 호출해 `ChartGrid`에 내리는 줄이 `grep -n "useMarket" frontend/src/AppContent.tsx`로 보인다.
- **Given** 섹터 순위 목 응답: 반도체 `{rank:1, rs_med:80.5, stage2_pct:40, nh_pct:12, tv_leader_name:{value:"삼성전자",reason:null}}`, 로봇 `{rank:4, rs_med:null, …, tv_leader_name:{value:null, reason:"거래대금 데이터 없음"}}`, 조선은 응답에 없음. 별도 시나리오로 순위 응답이 아직 도착하지 않은 상태(`sectorRanking`이 `null`)도 만든다.
- **When** 0쪽(반도체), 1쪽(반도체·로봇), 2쪽(조선)을 본다.
- **Then** 반도체 칩에 순위 1, RS 중앙값 80.5, Stage 2 40%, 신고가 12%, 거래대금 대장 삼성전자가 보인다. 로봇 칩의 RS 중앙값과 대장 칸은 "—"이고, 대장 칸 툴팁은 응답이 준 이유 "거래대금 데이터 없음"이며 RS 중앙값 칸(평범한 숫자 지표)의 툴팁은 띠가 만드는 고정 문구 "값 없음"이다. 조선 칩의 모든 지표 칸이 "—"이고 툴팁이 "섹터 순위에 없음"이다. 순위 응답 도착 전에는 모든 칩의 지표 칸이 "—"이고 툴팁이 "순위를 불러오는 중"이다(REQ-SEX-003의 세 고정 문구). 어떤 값도 0으로 보이지 않는다. 그리드가 값을 다시 계산하지 않는다 — 목 응답의 숫자와 화면 숫자가 소수 표기 외에 같다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-003"`
- 대조 단언: `AppContent.tsx`에서 `ChartGrid`에 `sectorRanking` prop을 내리는 줄을 지우면 반도체 칸이 전부 "—"가 되어 RED(`ChartGrid`에 직접 prop을 넣는 단위 테스트였다면 GREEN인 되돌림 — 컨테이너 렌더가 필요한 이유). 결측 처리를 `?? 0`으로 바꾸면 로봇 칩이 0을 보여 RED.

### AC-SEX-004 — 기준 라벨과 시장 불일치 안내 (REQ-SEX-004)

- 확정 결정: Q5=A.
- 렌더 대상: `AppContent`.
- 프로브(plan 단계에서 읽어 확인함, run 단계는 다시 돌려 같은지만 본다): `grep -n "markets" frontend/src/types/filter.ts`(`markets: MarketName[]`, 기본 `[]`), `grep -n "if req.markets" backend/services/screen_service.py`(빈 배열은 필터 없음), `grep -n "'all'" frontend/src/contexts/AnalysisParamsContext.tsx`(분석 시장 `all|kospi|kosdaq`).
- **Given** (a) 분석 파라미터 시장 `all`·기간 `1w`, 스크린 필터 `markets: []`. (b) 분석 시장 `kospi`, 스크린 필터 `markets: ['KOSDAQ']`. (c) 분석 시장 `all`, 스크린 필터 `markets: ['KOSPI','KOSDAQ']`. (d) 분석 시장 `kospi`, 스크린 필터 `markets: ['KOSPI']`.
- **When** 0쪽을 본다.
- **Then** 정규화 규칙(REQ-SEX-004: 빈 배열 또는 둘 다 = `all`, 하나 = 소문자)에 따라 (a) 띠에 기준 라벨(시장 all · 기간 1w에 해당하는 글자)이 있고 불일치 안내가 없다. (b) 같은 라벨에 더해 불일치 안내가 보인다. (c) 불일치 안내가 없다. (d) 불일치 안내가 없다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-004"`
- 대조 단언: `AppContent`가 계산한 불일치 값을 항상 `false`로 바꾸면 (b)가 RED. 정규화를 빼고 `markets.join()`을 분석 시장과 문자열 비교하면 (a)가 불일치로 나와 RED. 기준 라벨을 지우면 (a)가 RED.

### AC-SEX-005 — 점프 선택의 목록과 도착 쪽 (REQ-SEX-005, 006)

- 확정 결정: Q2=A, Q9=A.
- 렌더 대상: `AppContent`.
- **Given** 공통 픽스처. 첫 단계에서 격자 토글로 격자 크기를 4로 명시 설정하고(기본값에 기대지 않는다 — 격자 크기 단락), 0쪽에서 시작.
- **When** 점프 선택을 연다.
- **Then** 옵션이 순서대로 "반도체 (5)", "로봇 (3)", "조선 (2)" 3개다. 로봇을 고르면 쪽이 1쪽이 되고(보이는 셀의 종목에 로봇의 첫 종목이 들어 있고), 띠가 반도체·로봇을 모두 이름 댄다. 조선을 고르면 2쪽, 반도체를 고르면 0쪽이다. 스크린 결과가 한 섹터뿐인 경우 점프 선택이 비활성이다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-005"`
- 대조 단언: 도착 쪽 계산 `Math.floor(첫위치/gridSize)`를 `0`으로 바꾸면 로봇·조선 선택이 RED. 비활성 조건(`구간 < 2`)을 `false`로 바꾸면 단일 섹터 단언이 RED.

### AC-SEX-006 — 검색 주입 종목이 있을 때의 점프와 적은 구간 (REQ-SEX-006, 013)

- 확정 결정: Q8=A, Q9=A.
- 렌더 대상: `AppContent`(검색 박스로 종목을 주입).
- 프로브(plan 단계에서 읽어 확인함, run 단계는 다시 돌려 같은지만 본다): `grep -n "alreadyPresent\|sector_major: null" frontend/src/components/ChartGrid/ChartGrid.tsx` → `:143`(이미 있으면 목록 그대로)과 `:54`(주입 항목은 섹터가 null) 두 줄이 나온다. 검색 박스 구동 틀은 `frontend/src/components/ChartGrid/__tests__/StockSearchBox.test.tsx`다.
- **전용 픽스처**(오프셋이 실제로 쪽을 바꾸게 만든 것 — 공통 픽스처로는 오프셋 유무가 도착 쪽을 바꾸지 않는다): 스크린 결과 8종목, 목록 순서 반도체 3, 로봇 3, 조선 2. 격자 크기 4 명시 설정. 종목 마스터에는 스크린 결과에 **없는** 종목 X(반도체 섹터)가 있다.
- **Given** 위 픽스처에서 X를 검색으로 주입했다. 표시 목록은 `[X, 반도체×3, 로봇×3, 조선×2]` 9개, 오프셋 1, 쪽은 0·1·2 세 개.
- **When** (a) 점프 선택에서 로봇을 고른다. (b) 조선을 고른다. (c) 점프 옵션을 읽는다. (d) 0쪽의 띠를 읽는다. (e) 별도 시나리오: 스크린 결과에 **이미 있는** 반도체 종목 Y를 주입한 뒤(표시 목록은 8개 그대로, 오프셋 0) 로봇을 고른다.
- **Then** (a) 정확히 **1쪽**(0부터 센 쪽 번호 1)으로 가고, 그 쪽 첫 셀이 로봇의 첫 종목이다(구간 위치는 주입 종목을 뺀 목록 기준 3, 표시 목록 인덱스 4 = floor((로봇 첫 위치 3 + 오프셋 1) / 4) = 1). (b) 정확히 **1쪽**이고 그 쪽 셀은 로봇 3종목과 조선 첫 종목이다(floor((6 + 1) / 4) = 1), 띠는 로봇 칩 `3/3`과 조선 칩 `1/2` 두 개를 이름 댄다. (c) 옵션은 "반도체 (3)", "로봇 (3)", "조선 (2)" 세 개이고 주입 종목은 어디에도 세어지지 않으며 "기타" 옵션이 없다. (d) 0쪽의 띠는 반도체 칩 `3/3` 하나이고 X를 위한 칩은 없다(X는 섹터를 알 수 없어 칩을 만들지 않는다 — REQ-SEX-013). (e) 정확히 **0쪽**으로 가고(floor(3 / 4) = 0, 오프셋 없음), Y는 반도체 구성원이라 반도체 옵션이 "반도체 (3)"이다. 주입을 해제하면 오프셋이 0으로 돌아와 (a)와 같은 점프가 0쪽으로 간다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-006"`
- 대조 단언: 오프셋 계산을 `0`으로 고정하면 (a)가 0쪽으로 가서 RED. 주입 항목을 구간 집계에 포함하도록 바꾸면 (c)에 "기타 (1)" 옵션이 생겨 RED. 오프셋을 항상 1로 고정하면 (e)가 1쪽으로 가서 RED.

### AC-SEX-007 — 섹터만 보기 (REQ-SEX-007)

- 확정 결정: Q2=A.
- 렌더 대상: `AppContent`. 값을 받아 넘기는 부모는 `AppContent`이고 콜백 `onSectorFilter`가 그 안에서 만들어진다.
- **Given** 스크린 필터가 시장 `kospi`·`chg_1w_min` 5로 적용되어 있다(`applyFilters`로 한 번 적용). `screenStocks` 목 호출 횟수를 센다.
- **When** 로봇 칩의 "이 섹터만 보기"를 누른다.
- **Then** `screenStocks`가 정확히 1번 더 호출되고 그 인자의 `sectors`가 `["로봇"]`, `markets`·`chg_1w_min` 등 나머지 조건은 직전 적용값과 같다. 결과가 도착하면 0쪽이 보인다(현재 쪽이 1쪽이었어도). 띠가 "로봇만 보는 중"을 표시한다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-007"`
- 대조 단언: 콜백의 `sectors: [sector]`를 `sectors: filters.sectors`로 바꾸면 RED. `...filters` 전개를 `DEFAULT_SCREEN_REQUEST`로 바꾸면(다른 조건이 사라짐) `markets` 단언이 RED. `AppContent`에서 `onSectorFilter` prop 전달 줄을 지우면 컨트롤이 그려지지 않아 RED.

### AC-SEX-008 — 전체 보기와 FilterBar 재적용 관측 (REQ-SEX-008)

- 확정 결정: Q2=A.
- 렌더 대상: `AppContent`.
- **Given** AC-SEX-007 직후 상태(섹터만 보기 활성). 이전 섹터 조건은 `[]`.
- **When** (a) "전체 보기"를 누른다. (b) 별도 시나리오: 이전 섹터 조건이 `["반도체"]`였던 상태에서 로봇만 보기를 거쳐 "전체 보기"를 누른다. (c) 별도 시나리오: 섹터만 보기 상태에서 `FilterBar`의 적용 버튼을 누른다.
- **Then** (a) `screenStocks`가 정확히 1번 더 호출되고 `sectors`가 `[]`, 나머지 조건은 섹터만 보기 직전과 같고, 0쪽. (b) 호출 인자의 `sectors`가 `["반도체"]`. (c) `FilterBar`가 자기 로컬 값으로 다시 적용해 섹터만 보기가 풀린다 — 이것이 알려진 동작(plan §B7)임을 단언으로 관측하고 띠의 "로봇만 보는 중" 표시가 사라진다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-008"`
- 대조 단언: 복원 인자를 `DEFAULT_SCREEN_REQUEST`로 바꾸면 (a)의 "나머지 조건 동일" 단언이 RED. 이전 섹터 조건 보관을 지우면 (b)가 RED. (c)는 기존 동작의 관측이라 되돌림 대상이 없다(신규 코드가 아님).

### AC-SEX-009 — 비교 토글은 꺼진 채 시작하고 한 섹터를 보인다 (REQ-SEX-009)

- 확정 결정: Q3=A, Q4=A.
- 렌더 대상: `AppContent`.
- **Given** 공통 픽스처, 0쪽.
- **When** (a) 아무것도 누르지 않는다. (b) 비교 토글을 켠다. (c) 1쪽으로 이동해 본다. (d) 토글을 끈다.
- **Then** (a) 비교 표가 없다(쿼리가 비어 있다). (b) 반도체 5종목이 목록 순서로 표에 있다. (c) 1쪽의 첫 종목은 반도체이므로 표는 여전히 반도체 5종목이다. 2쪽으로 가면 조선 2종목 표가 된다. (d) 표가 사라진다. 비교를 켜도 셀 영역의 종목·쪽 수가 같다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-009"`
- 대조 단언: 토글 초기값을 `true`로 바꾸면 (a)가 RED. 표의 섹터 선택을 "현재 쪽 종목만"으로 바꾸면 (b)의 5종목 단언이 RED.

### AC-SEX-010 — 비교 표의 열·RS 변화·낙폭 표시 (REQ-SEX-010, 012)

- 확정 결정: Q3=A, Q6=A, Q7=A.
- 렌더 대상: `AppContent`(stage overview 목 응답의 `dd_52w_pct`가 `ChartGrid`의 기존 effect를 거쳐 표에 도달하는 연결을 판정한다).
- **Given** 비교 토글이 켜진 상태. 반도체 5종목 중 (a) 종목 A: `rs_1m=90, rs_12m=70, dd_52w_pct=-3.5`, (b) 종목 B: `rs_1m=60, rs_12m=80, dd_52w_pct=-20.12`, (c) 종목 C: `rs_1m=null`, (d) 종목 D: `dd_52w_pct` 키 없음(구 백엔드), (e) 종목 E: 모든 값 있음.
- **When** 표를 본다.
- **Then** 열 머리가 정확히 여섯 개이고 순서대로 종목명·낙폭·RS 변화·1W·3M·Stage다(1개월 RS 열은 없다). A의 RS 변화는 `+20`, B는 `-20`(부호 포함), C는 "—", D의 낙폭은 "—", A의 낙폭은 `-3.5%`, B는 `-20.12%`. 어떤 결측도 0으로 보이지 않는다. RS 변화 머리 툴팁이 "RS 1M − RS 12M"에 해당하는 정의를, 낙폭 머리 툴팁이 "52주 최고 종가 대비"에 해당하는 정의를 담는다(`MAX52`는 종가의 52봉 이동 최댓값이다). 이 두 툴팁 글자 밖에서 "RS 1M" 열 머리는 나오지 않는다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-010"`
- 대조 단언: RS 변화 식을 `rs_12m - rs_1m`으로 바꾸면 A·B가 RED. `ChartGrid`의 기존 effect가 map을 만들 때 `dd_52w_pct`를 빼면(필드 복사 줄 삭제) 낙폭 칸이 전부 "—"가 되어 RED(`SectorComparePanel`에 값을 직접 넣는 단위 테스트였다면 GREEN인 되돌림). 열 집합에 1개월 RS 열을 더하면 열 머리 개수·순서 단언이 RED.

### AC-SEX-011 — 백엔드 낙폭 필드 (REQ-SEX-011)

- 확정 결정: Q6=A.
- 렌더 대상: 없음(백엔드). 합성 주간 DB로 `get_stage_overview`를 직접 호출한다(`backend/tests/test_stage_service.py:88`의 방식).
- 프로브(plan 단계에서 읽어 확인함, run 단계는 다시 돌려 같은지만 본다): `grep -n "MAX 52W" my_chart/price.py` → `:149`에 `price["Close"].rolling(window=52).max()` 한 줄(52주 **최고 종가**, `plan.md` §B13·§C-6). `grep -rn "_load_extended_weekly_fields" tests backend my_chart scripts --include='*.py'` → 호출자는 `stage_service.py:284` 한 곳뿐이고 테스트는 직접 부르지 않는다.
- **Given** 합성 주간 DB에 (a) `Close=90, MAX52=100`, (b) `Close=100, MAX52=100`, (c) `Close=NULL`, (d) `MAX52=NULL`, (e) `MAX52=0` 인 종목들(모두 SMA 열이 있어 분류되는 행).
- **When** `get_stage_overview`를 부른다.
- **Then** `all_stocks`와 `stage2_candidates`의 해당 종목에 (a) `dd_52w_pct == -10.0`, (b) `0.0`, (c)(d)(e) `None`이다. 응답에서 새 키는 `dd_52w_pct` 하나뿐이다(다른 키의 집합·값은 같은 입력에 대해 변경 전과 같다: `near_52w_high`·`chg_1w` 등 기존 키의 값이 불변).
- 검증: `.venv/bin/pytest backend/tests/test_sector_explore_api.py -q`
- 대조 단언: 식 `close / max52 - 1`을 `close / max52`로 바꾸면 (a)(b)가 RED. `max52 > 0` 가드를 지우면 (e)가 0나눗셈 예외 또는 값으로 RED.

### AC-SEX-012 — 새 요청 없음과 셀·페이지 훅 무변경 (REQ-SEX-014)

- 확정 결정: 없음.
- 렌더 대상: `AppContent`(요청 횟수), 그리고 파일 변경 확인(정적).
- 프로브: `git diff --name-only main...HEAD -- frontend/src/components/ChartGrid/ChartCell.tsx frontend/src/hooks/useChartGrid.ts` 출력이 비어 있다.
- **Given** 공통 픽스처로 `AppContent`를 렌더하고 api 목 호출 수를 센다(`fetchStageOverview`, `screenStocks`, `fetchSectorRanking`, 차트 데이터 조회).
- **When** 띠를 보고, 점프로 이동하고, 비교 토글을 켜고 끄고, 쪽을 넘긴다. 섹터만 보기는 누르지 않는다.
- **Then** `fetchStageOverview` 호출이 1회, `screenStocks`가 초기 적용 1회, 섹터 순위 조회가 공급자의 기존 횟수와 같다. 점프·토글·쪽 이동이 호출 수를 늘리지 않는다. 섹터만 보기를 누르면 `screenStocks`만 정확히 1번 늘고 `fetchStageOverview`는 늘지 않는다. 기존 `ChartCellPriceBadge.test.tsx`의 "fetchStageOverview 1회" 단언(`:192-204`)이 수정 없이 통과한다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-012"`, `npm --prefix frontend run test -- ChartCellPriceBadge ChartGrid.perf`
- 대조 단언: 비교 토글 핸들러에 `fetchStageOverview()` 호출 한 줄을 넣으면 호출 수가 2가 되어 RED. 정적 확인(`ChartCell.tsx`·`useChartGrid.ts` 무변경)은 **되돌림 RED를 만들 수 없다** — 파일을 건드리지 않았음을 보이는 부재 확인이라 되돌릴 신규 코드가 없다. 대신 아무 줄이나 추가한 사본에서 위 `git diff` 프로브가 출력을 내는 것을 한 번 관측해 프로브가 동작함을 보인다.

### AC-SEX-013 — 선택 prop이 없을 때와 구 백엔드의 기본 동작 (REQ-SEX-015)

- 확정 결정: 없음.
- 렌더 대상: 두 가지. (a) `ChartGrid`를 새 prop 없이 직접 렌더(기존 테스트 틀), (b) `AppContent`에서 stage overview 목 응답이 `dd_52w_pct` 없이 오는 경우.
- **Given** (a) `ChartGrid.test.tsx` 틀로 새 prop을 주지 않는다. (b) 구 백엔드 응답.
- **When** 렌더하고 비교 토글을 켠다.
- **Then** (a) 띠의 이름·개수와 점프 선택은 나오고, 지표 칸은 "—", "이 섹터만 보기" 컨트롤은 그려지지 않는다. 기존 도구줄 컨트롤(검색 박스, 격자 토글, W/D 토글, 쪽 이동)이 그대로 있다. (b) 낙폭 열이 모두 "—"이고 오류가 없다.
- 검증: `npm --prefix frontend run test -- SectorExploreApp -t "AC-SEX-013"`
- 대조 단언: `onSectorFilter`가 없을 때도 컨트롤을 그리도록(가드 제거) 바꾸면 (a)의 "컨트롤 없음" 단언이 RED. 낙폭 칸의 결측 처리를 제거해 `undefined.toFixed`를 호출하게 하면 (b)가 예외로 RED.

### AC-SEX-014 — 타입 검사 (전체)

- 확정 결정: 없음.
- 렌더 대상: 없음.
- **Given** 구현이 끝난 트리, `frontend/`에서 실행.
- **When** 두 설정으로 검사한다.
- **Then** 두 명령 모두 오류 0건이다. 루트 `-p .`는 빈 통과(`files: []`)이므로 쓰지 않는다.
- 검증: `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 과 `./node_modules/.bin/tsc --noEmit -p tsconfig.test.json` (각각 출력에 `error TS`가 없고 종료 코드 0). 기준선은 main에서 두 설정 모두 0건이라는 리더 전달값이 있으나 이 계획 단계에서 직접 측정하지 않았다. 판정은 `plan.md` §E **M0**가 §E.2에 적은 두 설정의 오류 건수를 기준으로 한다(M0 기록이 0건이 아니면 "새 오류 0"을 오류 수 비교로 판정한다).
- 대조 단언: `frontend/src/types/stage.ts`에서 `dd_52w_pct?: number | null` 줄을 지우고 `SectorComparePanel`이 그 필드를 읽게 두면 `tsconfig.app.json` 검사가 `error TS2339`로 RED. 위 두 명령으로 관측한다.

### AC-SEX-015 — 기존 테스트 보존과 승인된 예외 (전체)

- 확정 결정: 없음.
- 렌더 대상: 없음.
- 프로브(영향 조사 재현): `grep -rln "all_stocks\|near_52w_high\|StageStock" tests backend/tests --include='*.py' | sort` 와 `grep -rln "ChartGrid'" frontend/src --include='*.test.tsx' --include='*.test.ts' | sort` 가 `research.md` §R8·§R9-10의 목록과 같다. 목록에 없는 새 파일이 나오면 아래 표에 행을 더하는 blocker로 보고한다.
- **Given** 구현이 끝난 트리, 그리고 `progress.md` §E.2에 M0 기록(변경 전 HEAD SHA, 명령, 결과 원문, 실패 테스트 id 목록 파일 경로 `.moai/state/verify/<session>/baseline-{backend,frontend}.txt`)이 있다.
- **When** 기존 프론트 테스트 전체와 백엔드 테스트 전체를 M0와 같은 명령·같은 환경으로 돈다.
- **Then** (a) (변경 후 실패 id 집합) − (M0 실패 id 집합) = 공집합이다. M0 기록이 없거나 인용한 파일이 없으면 이 항목은 FAIL이다. (b) 예외로 승인된 두 백엔드 테스트의 수정은 각각 선언 줄 한 줄의 **끝에 키를 덧붙이는 것**뿐이다(`PBG_STRIP_KEYS`·`TV_STRIP_KEYS`의 집합 리터럴 끝에 `"dd_52w_pct"` 추가, 다른 줄 무변경 — 공유 파일 덧붙이기 전용 규칙, `plan.md` §F): `git diff -U0 main...HEAD -- backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py` 의 변경이 파일마다 `-`1줄·`+`1줄(해당 선언 줄 한 쌍)뿐이고, `+` 줄은 `-` 줄 끝에 `"dd_52w_pct"`만 더해진 것이다. (c) 이 둘 외 기존 테스트 파일은 변경되지 않았다(§범위 점검 명령 출력이 비어 있다). (d) 기존 프론트 테스트 중 새 DOM 때문에 실패하는 파일이 나오면 새 요소의 글자를 좁혀 해결하고, 기존 테스트를 고치지 않는다. 그래도 필요하면 blocker로 보고한다(SPEC 개정 후 예외 행 추가).
- 검증: `npm --prefix frontend run test`, `.venv/bin/pytest backend/tests tests -q`, 위 `git diff`.
- 대조 단언: 예외 (b)는 기준선 비교 테스트가 환경 변수(`PBG_BASELINE_DIR`·`VLD_BASELINE_DIR`)가 없으면 건너뛰는 구조라(`test_price_badges_api.py:134-141`, `test_value_leaders_api.py:150-157`) 기본 실행에서는 RED/GREEN이 갈리지 않는다. 그래서 집합에 키가 들어갔는지를 직접 단언한다: `_strip_pbg({"all_stocks":[{"name":"A","dd_52w_pct":-1.0}]}) == {"all_stocks":[{"name":"A"}]}` 와 `_strip_tv`의 동일 형태 호출을 한 번 실행해 GREEN을 관측하고, 집합에서 `"dd_52w_pct"`를 되돌린 뒤 RED를 관측한다(호출 형태는 모듈 임포트 방식에 맞게 run 작업자가 정한다 — 이 모듈이 패키지로 임포트되는지는 미확인).

### AC-SEX-016 — 범위·실행 제약 (전체)

- 확정 결정: 없음.
- 렌더 대상: 없음.
- **Given** 구현이 끝난 브랜치.
- **When** 아래 명령을 돈다.
- **Then** (a) §범위 점검의 두 명령 출력이 비어 있다. (b) 운영 DB를 쓴 흔적이 없다 — `git status --porcelain`에 `Output/`가 없고, 테스트 로그에 운영 DB 경로 쓰기가 없다. (c) 이 브랜치의 모든 커밋 메시지에 `--no-verify` 글자가 없다. (d) 개발 서버를 띄우지 않았다(§E.2에 기록). (e) push하지 않았다. (f) 공유 파일의 변경은 덧붙임뿐이다 — 삭제 줄이 없다.
- 검증: (c) `git log main..HEAD --format=%B | grep -c -- '--no-verify'` 출력 `0`. (e) `git ls-remote --heads origin WT-sector-explore` 출력이 비어 있다(리더가 병합 전에 올린 경우는 예외로 §E.2에 적는다). (f) 덧붙임 전용 확인은 삭제 줄 수를 센다 — 내용을 grep하지 않으므로 내용이 `-`로 시작하는 줄도 놓치지 않는다. 공유 파일 4개: `git diff --numstat main...HEAD -- backend/schemas/stage.py backend/services/stage_service.py frontend/src/types/stage.ts frontend/src/styles/global.css | awk '{d+=$2} END{print d+0}'` 출력 `0`. 두 STRIP_KEYS 시험 파일: `git diff --numstat main...HEAD -- backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py` 출력이 정확히 두 줄이고 각 줄의 추가·삭제 열이 `1`·`1`이다(파일마다 선언 줄 한 줄이 `"dd_52w_pct"`만 끝에 더해진 새 줄로 바뀌므로 삭제 1·추가 1이며, 이 한 쌍이 예외다 — 내용은 AC-SEX-015(b)가 판정한다). 알려진 예외: 파일 끝 줄에 개행이 없던 파일에 줄을 덧붙이면 마지막 줄이 한 쌍으로 잡혀 삭제 열이 1이 될 수 있다 — 그 경우 한 쌍이 개행 추가뿐인지 확인하고 §E.2에 적는다. 이 명령들은 plan 단계에서 실행하지 않았다. 첫 실행 결과를 §E.2에 기록한다.
- 대조 단언: **되돌림 RED를 만들 수 없다** — 범위·부재 확인이라 되돌릴 신규 코드가 없다. 프로브가 동작하는지는 범위 밖 파일 하나를 임시로 바꾼 사본에서 (a)의 출력이 그 파일명을 내는 것을 한 번 관측해 확인한다.

## 범위 점검 (변경 허용 목록)

`plan.md` §E "수정 예정 파일" 표가 허용 목록이다(`CHANGELOG.md` 포함). 아래 표·정규식은 그 표와 양방향으로 같아야 한다. 실제로 바뀌지 않은 파일이 목록에 있는 것은 문제없다. 목록 밖 파일이 바뀌면 범위 위반이다. 기준은 `main...HEAD`다.

| 묶음 | 경로 |
|------|------|
| SPEC | `.moai/specs/SPEC-SECTOR-EXPLORE-001/` |
| 문서 | `CHANGELOG.md` (sync 단계가 씀) |
| 백엔드 | `backend/schemas/stage.py`, `backend/services/stage_service.py` |
| 프론트 | `frontend/src/types/stage.ts`, `frontend/src/AppContent.tsx`, `frontend/src/styles/global.css`, `frontend/src/components/ChartGrid/{ChartGrid.tsx,SectorStrip.tsx,SectorComparePanel.tsx,sectorSegments.ts}` |
| 새 테스트 | `backend/tests/test_sector_explore_api.py`, `frontend/src/__tests__/SectorExploreApp.test.tsx`, `frontend/src/components/ChartGrid/__tests__/sectorSegments.test.ts` |
| 기존 테스트 예외(plan 단계 승인 요청, 덧붙이기 전용) | `backend/tests/test_price_badges_api.py`(`:46` `PBG_STRIP_KEYS`의 집합 끝에 `"dd_52w_pct"` 덧붙임 — 기준선 비교가 응답에 새 키가 생겨도 "기존 필드 불변"으로 판정하도록), `backend/tests/test_value_leaders_api.py`(`:56` `TV_STRIP_KEYS`의 마지막 집합 리터럴 끝에 `"dd_52w_pct"` 덧붙임 — 같은 이유). 두 파일 모두 선언 줄 외 다른 줄은 바꾸지 않는다(덧붙이기 전용) |

```bash
git diff --name-only main...HEAD | grep -v -E '^(\.moai/specs/SPEC-SECTOR-EXPLORE-001/|CHANGELOG\.md$|backend/schemas/stage\.py$|backend/services/stage_service\.py$|frontend/src/(types/stage\.ts|AppContent\.tsx|styles/global\.css)$|frontend/src/components/ChartGrid/(ChartGrid\.tsx|SectorStrip\.tsx|SectorComparePanel\.tsx|sectorSegments\.ts)$|backend/tests/(test_sector_explore_api|test_price_badges_api|test_value_leaders_api)\.py$|frontend/src/__tests__/SectorExploreApp\.test\.tsx$|frontend/src/components/ChartGrid/__tests__/sectorSegments\.test\.ts$)'
```

출력이 비어 있어야 한다. 비어 있지 않으면 해당 파일을 보고하고 SPEC 개정 없이 병합하지 않는다.

**금지 경로 확인**(허용 목록과 별개로 한 번 더):

```bash
git diff --name-only main...HEAD | grep -E 'ChartCell\.tsx$|useChartGrid\.ts$|frontend/src/components/StockExplorer/|frontend/src/components/FilterBar/|frontend/src/contexts/|SectorAnalysis/SectorRankingTable\.tsx$|\.claude/settings\.json$|^Output/|\.moai/specs/SPEC-(VALUE-LEADERS|DATA-FRESHNESS|THEME-TAGS|PRICE-BADGES|SECTOR-UX|SECTOR-AGGREGATION)'
```

출력이 비어 있어야 한다. 금지 경로: `ChartCell.tsx`(정당한 이유가 SPEC 개정으로 허용되지 않는 한), `useChartGrid.ts`, `StockExplorer/**`, `FilterBar/**`, `frontend/src/contexts/**`, `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx`(카드 t42가 섹터 RS 1개월 방향 열을 더하는 파일 — t42는 웨이브 A 병합 뒤 시작), SPEC-VALUE-LEADERS-001과 다른 SPEC 디렉터리, `.claude/settings.json`, 운영 DB·테마 캐시 쓰기.

## 기존 테스트 영향 조사 (웨이브 4 교훈: t37이 기존 테스트를 놓쳤다)

조사 방법과 원문은 `research.md` §R8. 요약 — 수정이 **확정**된 파일은 위 예외 2건뿐이고(둘 다 덧붙이기 전용), 아래는 영향 확인 대상이다. "수정 없음 예상" 칸은 plan 단계에서 단언·목을 읽어 얻은 판단이며, 실제 통과는 AC-SEX-015(a)가 판정한다.

| 파일 | 닿는 것 | 판단 |
|------|---------|------|
| `backend/tests/test_price_badges_api.py` | 응답에 새 키 `dd_52w_pct`가 생겨도 환경 변수 게이트 비교가 "기존 필드 불변"으로 판정되려면 `PBG_STRIP_KEYS`에 새 키가 있어야 함 | **수정 확정(예외 행, 선언 줄 끝에 키 덧붙임)** |
| `backend/tests/test_value_leaders_api.py` | 같은 이유로 `TV_STRIP_KEYS` | **수정 확정(예외 행, 선언 줄 끝에 키 덧붙임)** |
| `backend/tests/test_data_freshness_api.py` (`:205-253` DFR 기준선 비교) | 기준선 키를 기준으로 순회하는 구조(`:234`)로 보여 새 키는 무시될 것 | 수정 없음 예상(본문 전체 미확인 — 환경 변수 게이트라 기본 실행은 건너뜀) |
| `backend/tests/test_stage_service.py` | `get_stage_overview` 직접 호출. 추가 필드는 선택 | 수정 없음 예상 |
| `tests/test_sag_m6_router_wiring.py`(`:148-165`) | `all_stocks` 필수 필드 부분집합 검사 | 수정 없음 예상(부분집합이라 키 추가에 안전) |
| `tests/test_period_returns.py`(`:128-142`) | `model_dump`에서 특정 키만 읽음 | 수정 없음 예상 |
| `tests/test_golden_baseline.py`(`:170-215`) | 골든 `stage-overview.json`의 최상위·`by_sector` 키 존재와 금지 문자열만 검사 | 수정 없음 예상(`all_stocks` 키 집합을 고정하지 않음) |
| `tests/test_m6_gap_closure.py`(`:200-215`) | 별도 모델 `StockBubbleItem` | 영향 없음 |
| `tests/test_m6_gap_closure.py`(`:148-165`) | `all_stocks`의 `trading_value`만 정준값과 비교 | 수정 없음 예상(새 키와 무관) |
| `tests/test_response_contract.py`(`:333`, `:224-246`) | `/api/stage/overview` 상위 키 4개 존재 확인. `_metric_slots`가 `{value, reason}` 두 키뿐인 dict 노드를 전수 스캔 — `dd_52w_pct`는 평범한 float이라 스캔 대상이 아니다 | 수정 없음 예상 |
| `tests/test_ac_sag_037_endpoint_date_consistency.py`(`:115-117,181-191`) | `get_stage_overview(...).as_of_date`만 사용 | 수정 없음 예상 |
| `tests/test_market_api.py`(`:236-269`) | `/api/stage/overview`의 상위 키·분포 합계 단언(`:274` `test_stage2_candidates_have_required_fields` 본문은 읽지 않음) | 수정 없음 예상(키 존재·부분집합 검사로 보임 — 미확인 부분 있음) |
| `tests/test_universe.py`(`:358-363,416-429`) | `stage_service` 소스에 `"Unknown"` 부재 확인, `all_stocks`의 `sector_major` 읽기 | 수정 없음 예상. 단 `stage_service.py` 소스 글자 단언이므로 새 코드에 `"Unknown"` 글자를 넣지 않는다 |
| `tests/test_rsr_m4_rs1m_responses.py`(`:90-104`) | `all_stocks`·`stage2_candidates`의 RS 필드만 비교 | 수정 없음 예상 |
| `tests/test_screen_service.py`, `tests/test_screen_codes_filter.py`, `tests/test_index_prices.py` | 함수 이름에 `all_stocks`가 들어간 스크린·RS 라인 테스트 — `/api/stage/overview` 응답 모양과 무관 | 영향 없음 |
| `tests/fixtures/golden/pre-sector-ux/capture_baseline.py` | 응답 캡처 스크립트(테스트 파일이 아님) | 읽지 않음 — 응답 비교 방식 미확인, AC-SEX-015(a)가 결과로 판정 |
| `frontend/src/components/ChartGrid/__tests__/ChartGrid.test.tsx` | `api/stage`·`api/screen`·`useChartGrid`(고정 모양)·`useScrollSync`·`NavigationContext`(`{selectedIndex:-1}`)·`ChartCell`·`StockSearchBox`·`ScreenContext`·`TabContext`를 목으로 둠. `useMarket()`·`useScreen()`을 `ChartGrid`가 부르지 않으므로 목 변경 불필요 | 수정 없음 예상. 위험: 새 띠 글자 중복(B10) |
| `ChartGrid.perf.test.tsx`, `ChartGrid.integration.test.tsx` | 같은 목 틀, `useChartGrid` 호출 인자·횟수(`:198, 393, 493, 553-641`)와 연쇄 단언 | 수정 없음 예상. `useChartGrid(displayedStocks)` 호출 형태를 바꾸지 않는다. 새 prop 정체성은 `useMemo`/`useCallback`으로 고정(B3) |
| `ChartCellPriceBadge.test.tsx` | 실제 `ChartCell` 렌더, `ScreenContext` 목 없음, `fetchStageOverview` 1회 단언(`:192-204`) | 수정 없음 예상. `ChartGrid`가 `useScreen()`을 부르면 이 테스트가 깨지므로 부르지 않는다(§A.3). 새 띠 글자가 셀 머리글과 겹치지 않아야 함(B10) |
| `frontend/src/components/__tests__/AppContent.test.tsx` | `ChartGrid` 등을 목으로 바꾸고 실제 `MarketProvider`·`SelectionProvider`·`NavigationProvider`·`DataLoadProvider`로 감쌈(`:75-90`). `AppContent`가 `useMarket()`·`useAnalysisParams()`를 부르는 데 필요한 공급자가 모두 있음 | 수정 없음 예상 |
| `frontend/src/__tests__/DataFreshnessApp.test.tsx`, `ThemeAnalysis/__tests__/ThemeFreshness.test.tsx` | 실제 `AppContent` 렌더(`ChartGrid`는 목이 아니다 — `vi.mock`은 api·`lightweight-charts`·`echarts-for-react`뿐). `DataFreshnessApp`은 스크린 목이 섹터 'P'에 종목 2개를 돌려줘 실제 그리드와 띠가 그려지고, 텍스트 조회는 정확한 문자열('DB 업데이트' 등)이다. `ThemeFreshness`는 스크린 목이 `{total:0, sectors:[]}`라 빈 그리드·띠 없음 | 수정 없음 예상. 띠 글자에 'DB 업데이트'·'weekly fetch failed'·'상태 확인 불가'가 들어가지 않는다(`getByText` 중복 방지). 섹터 순위 목이 `sectorRanking` 모양을 돌려주는지는 미확인 |
| `SectorAnalysis/__tests__/M7.static-scan.test.ts` | `AppContent.tsx` 소스 글자 단언 3종(`:169-190`) | 수정 없음. 단 `AppContent` 수정이 세 패턴을 깨지 않아야 함(§A.3) — AC-SEX-015(a)가 판정 |
| `frontend/src/api/__tests__/stage.test.ts`, `types/__tests__/stage.test.ts`, `StockExplorer/**` 테스트, `StatusBar.visibleCount.test.tsx` | `all_stocks` 목. 새 필드는 선택 | 수정 없음 예상 |

**조건부 허용**: 위 "수정 없음 예상" 파일이 새 DOM 때문에 실패하면 (1) 새 요소의 글자를 좁혀 해결하고, (2) 그래도 기존 단언을 바꿔야 하면 run 작업자가 blocker 보고를 낸다. 리더 승인 뒤 SPEC을 개정해 해당 파일을 예외 행(한 줄에 "어느 단언·목이 왜 바뀌는지")으로 추가한 뒤에만 고친다. 이 SPEC은 승인 전에 기존 프론트 테스트를 고치는 것을 허용하지 않는다.

## 엣지 케이스

- 스크린 결과가 빈 목록: 띠·점프·비교 모두 그려지지 않는다(AC-SEX-002 (d), AC-SEX-005).
- 같은 대분류가 연속하지 않는 목록: 점프 옵션은 한 번, 첫 구간으로 이동, 개수는 합(AC-SEX-001 (b)).
- 대분류가 비어 있는 종목: "기타"(AC-SEX-001 (c)). 섹터 순위에 "기타"가 없으면 지표 "—"(AC-SEX-003).
- 격자를 4에서 9로 바꾸면 0쪽으로 돌아간다(`frontend/src/hooks/useChartGrid.ts:33`, 기존 동작). `goToPage`는 `totalPages`로 자르고(`:25`) 목록이 바뀔 때 쪽을 되돌리는 effect는 없다(`research.md` R9-5). 점프는 목록 인덱스 기준이라 바뀐 크기로 다시 정확히 간다.
- 섹터만 보기 결과가 0종목: 띠가 그려지지 않고 "전체 보기" 수단이 사라진다. 이 경우 복귀는 기존 `FilterBar` 초기화에 맡긴다(알려진 한계 — 사용자가 결과 0인 섹터를 고를 수 있는 경우는 점프 목록이 현재 목록에서 만들어지므로 발생하지 않는다. 다른 경로로 결과가 0이 되는 경우는 미검증).
- 섹터 순위 응답이 아직 도착 전(`sectorRanking`이 `null`): 지표 칸이 "—"과 툴팁 "순위를 불러오는 중"으로 보이다가 도착하면 값으로 바뀐다(AC-SEX-003).
- 데이터 갱신 신호(`dataVersion`) 뒤: 기존 effect가 stage overview를 다시 받아 map이 갱신된다(새 코드는 이 경로를 바꾸지 않는다).
- 비교 대상 섹터가 매우 큰 경우: 고정 높이 스크롤(`plan.md` §B9). 가장 큰 대분류의 종목 수는 미측정.

## 품질 게이트와 완료 정의 (Definition of Done)

| 항목 | 기준 | 명령 |
|------|------|------|
| 결정 | Q1~Q9 확정이 `plan.md` §G 표에 기록되고 열린 결정 표시가 SPEC 디렉터리 전체에 없음 | `grep -c "^| Q[1-9] " .moai/specs/SPEC-SECTOR-EXPLORE-001/plan.md` 출력 `9`, 그리고 `grep -rc 'NEEDS[ ]CLARIF' .moai/specs/SPEC-SECTOR-EXPLORE-001/` 의 파일별 출력이 모두 `0`(이 패턴은 자기 글자와 일치하지 않는다) |
| 기준선(M0) | 변경 전 HEAD SHA, 백엔드·프론트 전체·타입 검사 두 설정의 명령·결과 원문, 실패 id 목록 파일 경로가 §E.2에 있음 — 변경 전 기록이 없으면 AC-SEX-014·015 판정 불가 | `plan.md` §E M0 |
| 선행 점검 | `plan.md` §C 점검 중 "확인됨"으로 옮기지 않은 항목(C-1, C-5, C-8)의 결과가 §E.2에 있음 | — |
| 백엔드 | 새 테스트 통과, 기존 테스트 새 실패 0 | `.venv/bin/pytest backend/tests tests -q` |
| 프론트 | 새 테스트 통과, 새 실패 0 | `npm --prefix frontend run test` |
| 타입 | 두 설정 모두 오류 0 | AC-SEX-014의 두 명령 |
| 컨테이너 렌더 | AC-SEX-002~010, 012, 013의 판정 테스트가 `AppContent`를 렌더함 | `grep -n "AppContent" frontend/src/__tests__/SectorExploreApp.test.tsx` 와 `grep -n "render(" frontend/src/__tests__/SectorExploreApp.test.tsx` |
| 범위 | 범위 점검 두 명령 출력 비어 있음 | 위 `git diff` 명령 |
| 운영 DB 무쓰기 | `Output/` 변경 없음, 운영 DB는 `mode=ro` | AC-SEX-016 |
| 대조 단언 | AC별 되돌림 RED 관측 원문을 §E.2에 기록(되돌림 불가 AC 012 정적부·016은 이유 기록) | run 단계 |
| 문서 | `CHANGELOG.md` `[Unreleased]` 항목(sync가 씀), §E.2에 AC별 명령·출력·HEAD SHA | — |
| 화면 확인 | 병합 후 리더가 ego-browser로 확인(개발 서버는 재시작 뒤 — 프로젝트 교훈: Fast Refresh가 낡은 effect를 남김) | run 단계 밖 |

계획 시점에 읽어서 확정한 것(v0.1.1; 웨이브 A = t39·t40·t41 동시, t42는 A 병합 뒤라는 구성은 리더 전달값이라 직접 검증하지 않았다): `ScreenContext.filters`는 마지막 적용값(§B8), 주입 종목 규칙(§B5), `MAX52`는 52주 최고 종가(§B13), `markets` 빈 배열이 전체(§C-7), 격자 기본값 4, 형제 카드 t39·t41·t42의 plan 파일 목록(미커밋 작업 사본을 2026-12-03에 읽음 — `plan.md` §F).

미검증으로 남기는 것: 라이브 화면에서 띠의 실제 모양·여백, 장부 F03 "27번"의 재현, 시장·기간 불일치의 실제 빈도, 가장 큰 대분류의 종목 수(§B9), `test_data_freshness_api.py`의 기준선 비교 본문 전체, `tests/test_market_api.py:274` 본문, `capture_baseline.py`의 비교 방식, t41·t42의 STRIP_KEYS 편집 방식이 개정 뒤에도 그대로인지(plan-audit iter-3은 두 plan 모두 예외 행(확정)으로 올렸다고 확인했다 — 이 SPEC 작성자는 직접 다시 읽지 않았고 run M0가 재확인한다, `plan.md` §F; 같은 줄 병합 충돌은 리더가 푼다), `stage.ts`의 `Stage2Candidate` 인터페이스 끝 줄 위치, 이 문서가 적은 `git diff` 덧붙임 확인 명령의 실제 동작, `DataFreshnessApp`·`ThemeFreshness`에 새 띠가 실제로 끼어도 통과하는지, main의 타입 검사 기준선 0건(리더 전달값 — M0가 측정), worktree의 `node_modules` 준비 방식, 기존 백엔드·프론트 테스트 전체의 현재 통과 여부(M0가 측정).
