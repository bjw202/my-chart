# SPEC-DATA-FRESHNESS-001 인수 기준

> 이 문서는 검증 층이다. 각 항목은 `AC-DFR-###` 이름표가 붙은 Given/When/Then이며, 통과·실패로 판정할 수 있는 명령을 갖는다. 요구사항 원문은 `spec.md` §3(GEARS). 아래 명령은 이 SPEC 작성 중 **실행하지 않았다**(미검증). run 단계가 실행하고 명령과 출력 원문을 `progress.md` §E.2에 기록한다.
>
> **근거 결정**: 결정 D1~D6과 하위 결정(D3b·D4a·D4b·D5-셀)은 2026-12-02 사용자가 확정했다(`spec.md` §2, 기록은 `plan.md` §G). 각 AC 아래 "근거 결정" 줄에 기대는 확정값을 적었다. 각 AC의 기대값은 확정값 하나에 대해서만 적었고, 다른 선택지의 분기는 두지 않는다.
>
> **대조 단언 규칙(교훈 #9)**: "대조 단언"이라 적은 항목은 작성했다는 사실이 아니라 **되돌렸을 때 RED가 관측되는지**로 판정한다. 되돌림 RED 관측은 run 단계에서 한다. 이 문서 작성 시점에는 미관측이다. 대조 단언은 되돌렸을 때 실제로 결과가 달라지는 조건을 겨눈다(다른 조건에서 따라 나오는 조건을 빼는 되돌림은 RED를 만들 수 없으므로 쓰지 않는다).
>
> **코드베이스 주장 규칙(교훈 #10)**: 코드베이스 주장을 포함하는 AC는 프로브 명령을 가진다. "프로브:" 또는 "검증:" 줄이 그것이다.
>
> **[HARD] 컨테이너 렌더 규칙**: 새 prop이나 새 응답 필드를 화면에 연결하는 요구사항의 AC는 **그 값을 받아 넘기는 부모(컨테이너) 컴포넌트를 렌더하는 테스트**로 판정한다. 자식 컴포넌트에 값을 직접 넣어 렌더하는 단위 테스트만으로는 통과로 보지 않는다. 선례: 웨이브 3에서 `StockExplorer`가 `pbg_thresholds`를 `StockTable`에 넘기지 않았는데 자식 단위 테스트는 통과했다. 이 SPEC에서 해당하는 AC는 001~004, 006, 008~011, 013이며, 각 AC의 "렌더 대상" 줄이 어느 컨테이너 경로를 렌더하는지 적는다.
>
> **밀폐 규칙**: 모든 테스트는 픽스처 DB(`tests/fixtures/frozen/…` 또는 그 임시 사본, 또는 테스트가 임시 디렉터리에 만드는 합성 DB)만 쓴다. 운영 `Output/` DB에 쓰는 검증은 없다. 개발 서버(`launch-dev.sh`, uvicorn, vite)는 띄우지 않는다. 운영 DB는 AC-DFR-016의 읽기 전용 확인(`mode=ro`)에서만 연다.
>
> **명령 표기**: `.venv/bin/…`는 저장소 규약 표기다. 이 worktree에는 `.venv`가 없으므로 run 단계는 주 체크아웃 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/…` 절대 경로로 바꿔 실행하고 실제 명령을 §E.2에 적는다. pytest는 `HOME`과 `AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출로 돌린다(프로젝트 교훈: 실제 `~/.goose-harness` 오염). 프론트 테스트는 저장소 루트가 아니라 `npm --prefix frontend run test -- <패턴>`으로 돈다(루트 실행은 워크트리 테스트까지 모아 거짓 실패).
>
> **두 기준**: (1) `BASE`는 `plan.md` §F2 선행 조건에서 카드 t38이 병합된 main을 이 브랜치에 **처음** 받은 직후, 이 카드의 변경이 하나도 없을 때의 HEAD SHA다. run 단계는 그 값을 §E.2 첫 줄에 한 번 적고 다시 기록하지 않는다. `BASE`는 기준선 캡처(M0)와 AC-DFR-016의 "기존 값 동일" 비교에만 쓴다. (2) "이 카드가 파일을 바꿨는가"(범위 점검, RED 선행 확인, 무변경 확인, 승인된 테스트 diff)는 `main...HEAD`로 잰다. `main`은 이 브랜치가 마지막으로 받은 main이며, 세 점 diff는 그 병합 지점부터의 이 카드 변경만 보여 주므로 run 도중 main을 다시 받아도 t38이나 다른 카드의 변경을 세지 않는다.

## AC 목록 (16개, Tier M 상한 16)

### AC-DFR-001 — 성공 종결이 전용 신호를 정확히 한 번 낸다 (REQ-DFR-001)

- 근거 결정: 없음.
- 렌더 대상: 앱 루트(`App` 공급자 트리 전체). 차트 그리드 탭 → `FilterBar` → `DbUpdateButton`을 누른다.
- **Given** `EventSource`를 가짜로 바꿔 진행 프레임 `{phase:"weekly", progress:10}`, `{phase:"daily", progress:60}`, 이어서 성공 종결 프레임을 보낸다. 성공 종결 프레임은 **두 번** 보낸다(중복 프레임 상황). 모든 조회 함수(AC-DFR-003 표의 함수 전부와 테마 조회 함수)를 감시 함수로 바꾼다.
- **When** 스트림이 끝난다.
- **Then** 관측 지점은 **전용 데이터 갱신 신호**(M1이 만든 카운터 또는 이벤트, 예: `dataVersion`)이며 그 증가량이 정확히 1이다. 기존 `refreshTick` 값으로 판정하지 않는다.
- **M1 단계 단언(M1 커밋에서 판정, HEAD SHA를 §E.2에 기록)**: M2 연결 전 상태에서 위 상황의 `refreshTick` 값이 전후로 같고, `DbUpdateButton`의 기존 기준일 재조회(`fetchLastUpdated` 1회)를 뺀 모든 감시 조회 함수의 추가 호출이 0이다. 이 단언은 M2 이후에는 AC-DFR-003·006이 대신한다.
- 백엔드 쪽: 업데이트를 가짜 성공으로 끝낸 뒤 `/api/db/status` 스트림의 마지막 프레임이 성공 종결 상태를 담는다.
- 검증: `npm --prefix frontend run test -- DataFreshnessApp`, `.venv/bin/pytest backend/tests/test_data_freshness_api.py -q -k "terminal_success"`
- 대조 단언: ① 완료 판정을 진행률 100% 추정으로 되돌리고 성공 종결 프레임의 진행률을 100 미만으로 둔 경우 신호 0으로 RED. ② 중복 방지를 제거한 경우 신호 2로 RED. ③ M1을 `refreshTick` 증가(또는 `refreshAll` 호출)로 구현하는 되돌림에서 M1 단계 단언이 RED(`refreshTick` 변화, 마운트된 `useQuery` 패널과 섹터 순위·RRG·Bump의 추가 호출 발생 — `DataLoadContext.tsx:32-33,357`, `SectorAnalysis.tsx:100-110`, `BumpChart.tsx:83-86`, `RRGChart.tsx:151-185`). 세 되돌림 모두 run 단계 관측.

### AC-DFR-002 — 실패와 상태 확인 불가 (REQ-DFR-002)

- 근거 결정: 없음.
- 렌더 대상: 앱 루트(차트 그리드 탭 → `FilterBar` → `DbUpdateButton`).
- 프로브(현재 결함의 근거): `grep -n "class UpdateProgress" -A 8 backend/schemas/db.py` → 필드가 `phase`, `progress`, `current_stock`, `total`, `eta_seconds`뿐이다(plan 단계 관측).
- **Given** (a) 백엔드 업데이트 함수가 `RuntimeError("weekly fetch failed")`를 던진다. (b) 프론트 가짜 스트림이 진행 프레임 뒤 종결 없이 오류로 닫힌다.
- **When** (a) 스트림이 끝난다. (b) 스트림이 닫힌다.
- **Then** (a) 마지막 프레임이 실패 종결과 문구 `weekly fetch failed`를 담고, 화면의 DB 업데이트 버튼 근처에 그 문구가 보이며, 데이터 갱신 신호는 0이다. (b) "상태 확인 불가" 문구가 보이고 신호는 0이다. 기존 필드 5개는 두 경우 모두 그대로 있다.
- 검증: `.venv/bin/pytest backend/tests/test_data_freshness_api.py -q -k "terminal_failure"`, `npm --prefix frontend run test -- DataFreshnessApp`
- 대조 단언: 실패 프레임에서 문구 필드를 빼는 되돌림에서 RED(run 단계 관측).

### AC-DFR-003 — 재조회 범위, 화면·호출 지점별 계수 (REQ-DFR-003)

- 근거 결정: D5=A, D5-셀=(a), D6(테마 탭의 업데이트 시각 재조회).
- 렌더 대상: 앱 루트. 모든 탭이 탑재된 상태(기본 동작, `AppContent.tsx:65-93`). 준비 조작: 스크린 필터를 한 번 적용하고, 섹터 분석 탭에서 섹터 하나를 골라 상세 패널을 열고, Bubble·RRG·Bump 하위 탭을 한 번씩 연 뒤 Table 하위 탭으로 돌아온다. 시장 개요는 기본 뷰(Mini)로 둔다. 신호 시점의 활성 탭은 섹터 분석이다.
- **Given** 아래 조회 함수를 감시 함수로 바꾸고, 첫 응답은 기준일 `2026-11-27`·Stage 2 수 282, 갱신 뒤 응답은 `2026-12-01`·348을 돌려준다. 준비 조작이 끝난 뒤 각 감시 함수의 호출 수를 0으로 맞춘다.
- **When** 성공 종결로 데이터 갱신 신호가 난다.
- **Then** 각 조회 함수의 **추가 호출 수가 표의 기대값과 같다**. 기대값은 호출 지점(그 함수를 부르는 컴포넌트·컨텍스트)별 합이다. 화면의 기준일 문구가 `2026-12-01`, 시장 개요 Stage 2 수가 348이다. 페이지 재탑재는 없다.

| 조회 함수 | 호출 지점 | 기대 추가 호출 |
|-----------|-----------|----------------|
| `fetchMarketOverview` | `MarketContext` | 1 (섹터 분석의 `refreshTick`→`refreshRanking` 다리와 겹쳐 2가 되면 실패) |
| `fetchSectorRanking` | `MarketContext` | 1 (같은 이유) |
| `fetchStageOverview` | `MarketOverview`, `StockExplorer`, `ChartGrid` 각 1 | 3 |
| `fetchTreemap` | `TreemapHeatmap` | 0 (기본 Mini 뷰라 탑재 안 됨). 보조 상황: Treemap 뷰로 바꾼 뒤 신호 → 1 |
| `fetchSectorDetail` | `SectorDetailPanel` | 1 |
| `fetchSectorBubble` | `BubbleChart` | 0 또는 1 (숨은 하위 탭은 0, 다음 활성화 때 1) |
| `fetchStockBubble` | `BubbleChart`(섹터 클릭 뒤 종목 버블) | 0 (조회는 `view === 'stock'`일 때만 켜지고(`BubbleChart.tsx:52-58`), 뷰는 버블 차트의 섹터 클릭으로만 `'stock'`이 된다(`:68`). 준비 조작에 그 클릭이 없다). 보조 상황: 섹터를 클릭해 종목 버블을 연 채 신호 → 1 |
| `fetchRRGData` | `RRGChart` | 0 또는 1 (위와 같음) |
| `fetchSectorHistory` | `BumpChart` | 0 또는 1 (위와 같음) |
| `fetchLastUpdated` | `StatusBar`, `DbUpdateButton`, `ThemeAnalysis` 각 1 | 3. 재조회 범위(REQ-003)에 드는 것은 `StatusBar` 1회뿐이다. `DbUpdateButton` 1회는 기존 동작이고, `ThemeAnalysis` 1회는 숨은 테마 탭의 오래됨 재판정(REQ-008)을 위한 메타데이터 읽기다 |
| `screenStocks` | `ScreenContext` | 1, 인자는 마지막 적용 필터 |
| `fetchStockMaster` | `useStockMaster`(`StockSearchBox`) | 1 (모듈 캐시 초기화 후 재조회) |
| `fetchChartData` | `ChartCell` | 0 (신호 시점 활성 탭이 섹터 분석이라 보이는 셀이 없다. 셀 계수는 AC-DFR-006이 판정) |
| 테마 조회 함수 | `ThemeAnalysis` | 0 |

- 숨은 하위 탭 행(0 또는 1)의 판정: 신호 뒤 그 하위 탭을 열었을 때 그 함수의 누계가 정확히 1이다(신호 시점 1 + 활성화 시점 1 = 2는 실패).
- 검증: `npm --prefix frontend run test -- DataFreshnessApp`
- 대조 단언: ① `MarketOverview`의 신호 구독을 제거하는 되돌림에서 Stage 2 수가 282에 머물러 RED(관측 증상 재현). ② 신호에 `MarketContext.refresh()`와 `refreshAll()`을 둘 다 잇되 섹터 분석 다리를 그대로 두는 구현에서 `fetchMarketOverview`가 2가 되어 RED. 두 관측 모두 run 단계.

### AC-DFR-004 — 재조회하지 않는 경우 (REQ-DFR-004)

- 근거 결정: D5=A.
- 렌더 대상: 앱 루트.
- **Given** 세 상황: (a) 실패 종결, (b) 진행 중 프레임만 도착, (c) 스크린 필터를 한 번도 적용하지 않은 상태에서 성공 종결.
- **When** 각 상황이 끝난다.
- **Then** (a)(b)에서 모든 감시 조회 함수의 추가 호출이 0이다. (c)에서 `screenStocks` 호출이 0이고 나머지는 AC-DFR-003의 기대값을 따른다. 필터를 적용한 상태라면 재실행 요청의 필터 인자가 마지막 적용 값과 같다(AC-DFR-003).
- 검증: `npm --prefix frontend run test -- DataFreshnessApp`
- 대조 단언: 스크린 재실행 조건(적용 이력 확인)을 제거하는 되돌림에서 (c) RED(run 단계).

### AC-DFR-005 — 백엔드 분석 캐시 비움 (REQ-DFR-005)

- 근거 결정: D5=A.
- 프로브: `grep -n "TTLCache" backend/services/analysis_service.py` → `TTLCache(maxsize=100, ttl=300)`(plan 단계 관측, 4·11·18행).
- **Given** 픽스처 DB로 종목 분석을 한 번 조회해 캐시를 채운다. 이어서 픽스처 DB 사본의 해당 종목 종가를 바꾼다.
- **When** 가짜 업데이트가 성공으로 끝난 뒤 같은 종목을 다시 조회한다.
- **Then** 두 번째 응답이 바뀐 종가를 반영한다. 성공 종결 프레임이 나가기 전에 캐시가 비워져 있다.
- 검증: `.venv/bin/pytest backend/tests/test_data_freshness_api.py -q -k "analysis_cache"`
- 대조 단언: 캐시 비움 호출을 제거하면 두 번째 응답이 옛 종가로 RED(run 단계).

### AC-DFR-006 — 차트 셀은 보이는 셀만 (REQ-DFR-016)

- 근거 결정: D5-셀=(a).
- 렌더 대상: 앱 루트(차트 그리드 탭 → `ChartGrid` → `ChartCell`).
- 프로브(plan 단계 관측): `sed -n 21p frontend/src/hooks/useChartGrid.ts` → `flatStocks.slice(start, start + gridSize)`(현재 페이지 셀만 탑재). `sed -n '213p;281p' frontend/src/components/ChartGrid/ChartCell.tsx` → `fetchChartData(stock.code, timeframe)`, `}, [stock.code, timeframe])`(탑재마다 조회). `grep -n "display: activeTab" frontend/src/AppContent.tsx` → 탭은 `display`만 바꾼다(탭 전환으로 셀이 내려가지 않음).
- 계수 방법: `fetchChartData`를 감시 함수로 바꾸고, 첫 인자(종목 코드)별 호출 누계를 센다. 준비(첫 탑재) 뒤 누계를 0으로 맞춘다. 탑재·재탑재 때의 기존 조회도 누계에 들어가므로, 아래 기대값은 "신호 때문에 생긴 조회 + 기존 탑재 조회"의 합이다. 신호 때문에 생긴 조회는 셀마다 최대 1회다(REQ-016).
- **Given** 스크린 결과 종목 6개(A~F), 그리드 크기 4(2×2, `useChartGrid.ts:7`)로 1페이지 A~D·2페이지 E·F. 두 상황: (a) 차트 그리드 탭이 활성이고 1페이지를 보는 중. (b) 차트 그리드 탭을 한 번 연 뒤 섹터 분석 탭으로 옮겨 차트 그리드가 숨은(탑재는 유지된) 상태.
- **When** 성공 종결로 데이터 갱신 신호가 난다. 이어서 (a)는 2페이지로 넘긴 뒤 1페이지로 돌아온다. (b)는 차트 그리드 탭으로 돌아온 뒤, 다시 섹터 분석 탭으로 갔다가 차트 그리드 탭으로 한 번 더 돌아온다.
- **Then** (a) 종목별 누계: 신호 직후 A~D 각 1(신호 조회), E·F 각 0. 2페이지로 넘긴 뒤 A~D 각 1, E·F 각 1(탑재 조회). 1페이지로 돌아온 뒤 A~D 각 2(신호 조회 1 + 재탑재 조회 1), E·F 각 1. 총 호출 10. (b) 종목별 누계: 신호 직후 A~F 모두 0. 차트 그리드 탭으로 처음 돌아온 뒤 A~D 각 1, E·F 각 0. 두 번째로 돌아온 뒤에도 A~D 각 1, E·F 각 0(추가 호출 0).
- 검증: `npm --prefix frontend run test -- DataFreshnessApp`
- 대조 단언: ① 보임 판정을 빼고 탑재된 셀 전부를 신호 때 다시 조회하는 되돌림에서 (b) 신호 직후 A~D가 1이 되어 RED. ② 숨어 탑재된 셀의 "다시 보일 때 1회"를 빼는 되돌림에서 (b) 첫 복귀 뒤 A~D가 0이 되어 RED. ③ 보일 때마다 다시 조회하는 되돌림에서 (b) 두 번째 복귀 뒤 A~D가 2가 되어 RED. ④ 신호 조회 의무를 셀 탑재마다 다시 이행하는 되돌림(탑재 때 "신호 뒤 미조회" 표시를 새로 세움)에서 (a) 1페이지 복귀 뒤 A~D가 3, E·F가 2가 되어 RED. ⑤ 신호를 셀에 잇지 않는 되돌림에서 (a) 신호 직후 A~D가 0이 되어 RED. 다섯 관측 모두 run 단계. 탑재 간 캐시를 더해 재탑재 조회를 없애는 구현은 (a) 1페이지 복귀 뒤 A~D가 1이 되어 이 AC에서 실패한다 — REQ-016이 기존 탑재 조회를 막지 않도록 정했기 때문이다.

### AC-DFR-007 — 테마 수동 갱신 모델 유지 (REQ-DFR-006)

- 근거 결정: 없음.
- 렌더 대상: 앱 루트에서 테마 탭 진입.
- 프로브: `grep -n "CACHE_VERSION\|saved_at\|theme-refresh-button" frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` → 19, 25~29, 49, 220행 근처(plan 단계 관측).
- **Given** localStorage에 테마 캐시가 있다.
- **When** 데이터 갱신 신호가 난다.
- **Then** 테마 조회 함수 호출이 0이고, localStorage의 테마 캐시 문자열이 신호 전후 바이트 단위로 같다. 기존 테마 테스트(`frontend/src/components/ThemeAnalysis/__tests__/`)가 수정 없이 통과한다.
- 검증: `npm --prefix frontend run test -- ThemeFreshness ThemeAnalysis`
- 대조 단언: 신호에 테마 캐시 삭제를 연결하는 되돌림에서 RED(run 단계).

### AC-DFR-008 — 테마 기준 시각·출처 표시 (REQ-DFR-007)

- 근거 결정: 없음.
- 렌더 대상: 앱 루트에서 테마 탭 진입(기본 진입 상태, 토글 조작 없음 — 교훈 #3).
- 프로브(현재 상태): `sed -n 238,243p frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` → `{data.metadata.collected_at} | 테마 … | …초`(수집 시각을 원문 그대로 출력, plan 단계 관측). `grep -n "collected_at" backend/services/naver_theme_v2/service.py` → `datetime.now(timezone.utc).isoformat()`(136·152·199행).
- **Given** 테스트 시간대를 `Asia/Seoul`로 고정한다(`TZ=Asia/Seoul`). (a) 캐시에서 읽음: 캐시 항목의 `saved_at=2026-12-02T02:40:00+00:00`, `metadata.collected_at=2026-12-02T02:39:30+00:00`. (b) 캐시 없음, 네트워크 응답의 `metadata.collected_at=2026-12-02T03:00:00+00:00`.
- **When** 테마 탭이 데이터를 보인다.
- **Then** (a) 툴바에 `11:40`(저장 시각, 지역 시간)과 `11:39`(수집 시각, 지역 시간)가 보이고, 캐시에서 왔다는 표시가 보인다. 원문 문자열 `2026-12-02T02:39:30+00:00`은 화면에 없다. (b) `12:00`이 보이고, 캐시 표시와 저장 시각은 없다. 원문 `2026-12-02T03:00:00+00:00`은 화면에 없다.
- 판정 조건(RED 선행): 이 테스트를 처음 추가한 커밋에서 `ThemeAnalysis.tsx`가 기준 상태일 때 테스트가 RED여야 한다. 그 커밋에서 `git diff --quiet main...HEAD -- frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx && echo UNMODIFIED` 출력과 실패 출력 원문을 §E.2에 적는다. 이미 보이는 수집 시각 원문만으로 통과하는 테스트는 판정에 쓰지 않는다.
- 검증: `npm --prefix frontend run test -- ThemeFreshness`
- 대조 단언: ① 지역 시간 형식을 원문 출력으로 되돌리면 "원문 없음" 단언이 RED. ② 출처 전달을 빼면 (a)의 캐시 표시 단언이 RED. 두 관측 모두 run 단계.

### AC-DFR-009 — 테마 경과 시간과 오래됨 배지 (REQ-DFR-008)

- 근거 결정: D6=경과 시간 문구 + 조건부 배지, 규칙 (i). D5=A((e)의 신호 경로).
- 렌더 대상: 앱 루트에서 테마 탭 진입.
- 시각 형식은 운영 값을 따른다. `last_updated`는 시간대 없는 서버 지역 시각(운영 `stock_meta` `MAX(last_updated)` = `2026-12-01T16:05:02.746149`, research.md §3.5), 테마 수집 시각은 UTC 오프셋이 붙은 ISO 문자열이다. 테스트는 시간대를 `Asia/Seoul`로 고정해 돈다.
- 비교와 경과 시간에 쓰는 테마 시각은 테마 응답의 `metadata.collected_at`이다(REQ-008). 아래 "기준 시각"은 모두 이 필드에 넣는 값이고, 캐시 저장 시각 `saved_at`은 (g)(i)를 빼고 기준 시각과 같은 값으로 둔다.
- **Given** 테마 데이터의 `metadata.collected_at`(기준 시각)과 `/api/db/last-updated`의 `last_updated`가 아래와 같다.
  - (a) 기준 시각 `2026-11-28T08:00:00+00:00`(KST 11-28 17:00), `last_updated` `2026-12-01T16:05:02.746149`(KST 12-01 16:05).
  - (b) 기준 시각 같음, `last_updated` `2026-11-27T16:00:00.000000`(KST 11-27 16:00).
  - (c) 기준 시각 같음, `last_updated` 조회 실패.
  - (d) 문자열 비교 대조: 기준 시각 `2026-12-01T08:00:00+00:00`(KST 12-01 17:00), `last_updated` `2026-12-01T16:05:02.746149`(KST 12-01 16:05). 시점으로는 테마가 업데이트보다 늦으므로 오래됨이 아니다. 문자열로 비교하면 `"2026-12-01T16:05…" > "2026-12-01T08:00…"`이 되어 오래됨으로 잘못 나온다.
  - (e) 신호 뒤 전환: 시작 상태는 (b)와 같다(배지 없음). 앱 루트에서 테마 탭을 한 번 연 뒤 다른 탭으로 옮겨, 테마 탭이 숨은 채 탑재된 상태로 둔다. 다음 `fetchLastUpdated` 응답은 `2026-12-01T16:05:02.746149`로 바꿔 둔다.
  - (f) 파싱 불가: 기준 시각은 (a)와 같고, `last_updated`가 `not-a-time`인 경우와 빈 문자열인 경우 두 가지.
  - (g) 캐시 데이터: 캐시에서 읽은 데이터로, `metadata.collected_at` `2026-11-28T08:00:00+00:00`(KST 11-28 17:00), `saved_at` `2026-12-01T09:00:00.000Z`(KST 12-01 18:00), `last_updated` `2026-12-01T16:05:02.746149`(KST 12-01 16:05). 업데이트 전에 수집됐고 업데이트 뒤에 캐시에 저장된 경우다.
  - (h) 소수 자릿수 정규화: 기준 시각 `2026-12-01T07:05:02.746+00:00`(KST 12-01 16:05:02.746), `last_updated` `2026-12-01T16:05:02.746149`(KST 12-01 16:05:02.746149). 밀리초 아래를 버리면 두 시각이 같아 오래됨이 아니다.
  - (i) 경과 시간: 현재 시각을 `2026-12-02T03:00:00Z`(KST 12-02 12:00)로 고정한다. 캐시에서 읽은 데이터로 `metadata.collected_at` `2026-12-02T00:00:00+00:00`(KST 12-02 09:00), `saved_at` `2026-12-02T02:30:00.000Z`(KST 12-02 11:30), `last_updated` `2026-12-01T16:05:02.746149`(KST 12-01 16:05).
  - (j) 경과 시간 경계: 현재 시각은 (i)와 같고 `last_updated`는 (b)와 같은 `2026-11-27T16:00:00.000000`(KST 11-27 16:00)이다(다섯 수집 시각이 모두 이보다 늦어 배지 없음). 네트워크 응답의 `metadata.collected_at`을 다섯 값으로 바꿔 각각 렌더한다. (j1) `2026-12-02T02:01:00+00:00`(59분 전). (j2) `2026-12-02T02:00:00+00:00`(60분 전). (j3) `2026-12-01T03:00:01+00:00`(23시간 59분 59초 전). (j4) `2026-12-01T03:00:00+00:00`(24시간 전). (j5) `2026-12-02T03:05:00+00:00`(현재보다 5분 늦음, 기기 시계 차이).
- **When** (a)~(d), (f)~(j)는 테마 탭이 보인다. (e)는 성공 종결로 데이터 갱신 신호가 난 뒤 테마 탭으로 돌아온다.
- **Then** (a)(g) 오래됨 배지가 보인다. (b)(c)(d)(f)(h)(i) 보이지 않는다. (c)(f)는 배지 없이 기준 시각과 경과 시간 문구만 보이고 오류 경계 화면·처리되지 않은 예외가 없다. (e) 배지가 보이고, 신호 이후 `ThemeAnalysis` 호출 지점의 `fetchLastUpdated` 누계는 1이다. (i) `3시간 전`이 보이고 `30분 전`은 없다. (j) 배지는 없고 경과 문구가 (j1) `59분 전`, (j2) `1시간 전`, (j3) `23시간 전`, (j4) `1일 전`, (j5) `방금`이다. (j5)에는 `-` 부호나 `0분 전`이 없다. 모든 경우 테마 조회 함수 호출은 0이다.
- 검증: `TZ=Asia/Seoul npm --prefix frontend run test -- ThemeFreshness`
- 대조 단언: ① 비교 방향을 뒤집는 되돌림에서 (a)(b) RED. ② 두 시각을 문자열로 비교하는 구현에서 (d) RED. ③ 테마 탭의 신호 구독을 빼는 되돌림에서 (e) RED(배지가 켜지지 않음). ④ 비교에 `saved_at`을 쓰는 되돌림에서 (g) RED(배지가 켜지지 않음). ⑤ 파싱 실패를 "오래됨"으로 접는 되돌림에서 (f) RED. ⑥ 경과 시간을 `saved_at`에서 재는 되돌림에서 (i) RED(`30분 전`이 보임). ⑦ 단위 경계를 `<`에서 `<=`로 바꾸는 되돌림에서 (j2) RED(`60분 전`). ⑧ 내림 대신 반올림하는 되돌림에서 (j3) RED(`24시간 전`). ⑨ 음수 경과를 막지 않는 되돌림에서 (j5) RED(`-5분 전`). 아홉 관측 모두 run 단계. (h)는 대조 없는 회귀 고정 사례다. V8(Node·jsdom)은 소수 6자리 문자열도 지역 시각으로 읽으므로 정규화를 빼도 (h)가 RED가 되지 않을 수 있다 — 엔진 의존 해석은 미검증으로 남긴다. ⑨는 구현 모양에 의존한다: "방금" 판정을 `경과 < 60초` 하나로 하면 음수 경과도 별도 가드 없이 "방금"에 들어가 되돌릴 코드가 없으므로 RED가 나지 않을 수 있다 — 그 경우 ⑨는 관측 불가로 기록하고 (j5) 단언만 회귀 고정으로 남긴다.

### AC-DFR-010 — 1W 정의와 구간 노출 (REQ-DFR-009)

- 근거 결정: D1=A(종목 단위 식별자 `trading_days_5`), D2=label(섹터 단위 식별자 `anchor_7d`와 별도 라벨).
- 렌더 대상(컨테이너 경로, 자식만 렌더한 테스트는 판정에 쓰지 않음):

| 표면 | 렌더하는 컨테이너 경로 | 기대 |
|------|------------------------|------|
| 종목 표 1W% | `StockExplorer` → `StockTable` | 정의 + 구간 |
| 지수 카드 등락률 | `MarketOverview` → `MarketPhaseCard` | 정의 + 구간 |
| 미니 히트맵 | `MarketOverview` 기본 Mini 뷰 → `MiniHeatmap` | 섹터 정의 + 구간, 섹터 라벨 |
| 트리맵 | `MarketOverview` → Treemap 뷰 전환 → `TreemapHeatmap` | 정의 + 구간 |
| 섹터 순위·상세 | `SectorAnalysis` → `SectorRankingTable` / 섹터 선택 → `SectorDetailPanel` | 섹터 정의 + 구간, 섹터 라벨 |
| 섹터 버블 | `SectorAnalysis` → Bubble 하위 탭 → `BubbleChart` → `SectorBubbleChart` | 섹터 정의 + 구간, 섹터 라벨 |
| 종목 버블 | `SectorAnalysis` → Bubble 하위 탭 → 섹터 클릭 → `BubbleChart` → `StockBubbleChart` | 정의 + 구간 |
| Bump 툴팁 | `SectorAnalysis` → Bump 하위 탭 → `BumpChart`(기간 1W) | 섹터 정의 + 구간, 섹터 라벨 |
| 필터 바 1W 입력 | 앱 루트 → 차트 그리드 탭 → `FilterBar` → `ReturnFilter` | 정의 식별자만(임계값 입력이라 구간 없음) |

- **Given** 픽스처 DB(`tests/fixtures/frozen/aggregation-2026-08-11/`)로 만든 응답, 또는 그 응답을 흉내 낸 가짜 조회 결과.
- **When** 각 컨테이너 경로를 렌더하고 1W 값에 마우스를 올린다(또는 접근성 속성·툴팁 텍스트를 읽는다).
- **Then** 표의 각 표면에서 기대 열의 내용(정의 식별자 이름, 시작·종료 날짜)이 보인다. 종목 단위 표면(종목 표·지수 카드·트리맵·종목 버블·필터 바)의 식별자는 `trading_days_5`, 섹터 단위 표면의 식별자는 `anchor_7d`다. 백엔드 응답에는 1W 값을 담는 모든 객체(또는 그 응답의 루트)에 정의 식별자와 구간 날짜가 추가 필드로 있다.
- 검증: `npm --prefix frontend run test -- StockExplorer1WDefinition MarketOverview1W Sector1WLabel DataFreshnessApp`, `.venv/bin/pytest backend/tests/test_data_freshness_api.py -q -k "w1_definition_fields"`
- 대조 단언: 컨테이너(`StockExplorer`·`MarketOverview`·`BubbleChart`·`FilterBar` 중 하나)에서 새 필드를 자식에게 넘기지 않는 되돌림에서 해당 행이 RED(컨테이너 렌더 규칙의 존재 이유, run 단계 관측).

### AC-DFR-011 — 종목 단위 1W 통일과 월요일 (REQ-DFR-010, 011)

- 근거 결정: D1=A, D3b=(i).
- 렌더 대상(화면 부분): `StockExplorer`, 지수 결측은 `MarketOverview` → `MarketPhaseCard`.
- **Given** 임시 합성 픽스처. 일봉 DB 날짜는 `11-20, 11-23, 11-24, 11-25, 11-26, 11-27, 11-30`이고 종목은 X·Y·Z 셋이다(시장 거래일 달력은 이 7개 날짜 모두 — 각 날짜 행 수 ≥ 중앙값 3의 50%).
  - X 종가: `11-20=95, 11-23=100, 11-24=100, 11-25=100, 11-26=100, 11-27=100, 11-30=110`.
  - Y 종가: `11-20=100, 11-23=100, 11-24=120, 11-25=120, 11-26=120, 11-27=120, 11-30=120`.
  - Z 종가: `11-20=100`, `11-23` 행 없음, `11-24~11-30=100`.
  - 주봉 DB의 최신 바는 `11-30`(부분 주, 월요일), 그 전 바는 `11-27`. 저장 `CHG_1W`는 X 0.10, Y 0.00, Z 0.00.
- **When** 기준일 `11-30`으로 종목 표·스크린·트리맵·종목 버블 응답을 만든다.
- **Then** t−5 세션은 `11-23`이다. X의 1W는 `110/100−1 = 10.0%`, Y는 `120/100−1 = 20.0%`(Y의 1D와 저장 `CHG_1W`는 0.0%이므로 1W≠1D). Z는 `11-23` 행이 없으므로 결측이며 0이 아니고, `11-20`이나 `11-24` 행으로 대신 계산되지 않는다. 같은 정의 식별자와 같은 구간(`2026-11-23`→`2026-11-30`)이 네 표면에 같다. `chg_1w_min=15`로 스크린하면 결과 집합이 종목 표에서 1W≥15인 집합({Y})과 같고, Z는 스크린 결과에 없다.
- 지수 결측: 같은 일봉 픽스처에 지수 일봉 테이블(`index_prices`)이 없을 때 시장 개요 응답의 KOSPI·KOSDAQ 1W가 결측(null)이고, `MarketOverview`를 렌더하면 `MarketPhaseCard`의 KOSPI·KOSDAQ 등락률 자리에 `—`가 보이고, 그 요소의 툴팁(`title`)에 `지수 일봉 데이터 없음`이 들어 있으며, 양·음 색이 없고, 현재 0 표기인 `+0.0%`(`MarketPhaseCard.tsx:23-26` `formatChange`, 소수 1자리)는 없다. 지수 일봉 행을 넣은 보조 상황에서는 지수 1W가 종목과 같은 t−5 세션 구간으로 계산된다.
- 검증: `.venv/bin/pytest tests/test_period_returns.py -q`, `npm --prefix frontend run test -- StockExplorer1WDefinition MarketOverview1W`
- 대조 단언: ① 표면 하나를 저장 `CHG_1W`로 되돌리면 Y가 `0.0%`가 되어 RED. ② 기준 세션을 t−4(`11-24`)로 한 칸 당기는 되돌림에서 Y가 `0.0%`가 되어 RED. ③ 종목 자신의 이전 행으로 대신 계산하는 되돌림에서 Z가 값을 가져 RED. ④ 스크린 필터만 되돌리면 집합 동일성이 RED. ⑤ 지수 결측을 0으로 채우는 되돌림에서 `+0.0%`가 보여 지수 결측 단언이 RED. 다섯 관측 모두 run 단계.
- 기준일: 위 픽스처에서 일봉 시장 거래일 달력의 마지막 날짜가 `11-30`이므로 기준일은 `11-30`이다(`spec.md` §1.4). 보조 상황: 일봉 픽스처에 `12-01` 행을 더하고 주봉 최신 바는 `11-30`으로 두면, 1W 구간 종료일은 `12-01`이 되고 화면 구간 날짜도 `12-01`로 보여야 한다(응답 `as_of_date`와 달라도 구간 날짜가 실제 종료일을 말한다).
- D3b=(i) 연결: `tests/test_screen_service.py:114`의 SQL 문자열 단언이 새 열 이름으로 바뀌고, `backend/tests/test_minervini_template.py`의 픽스처 함수 `_create_full_meta_db`에 새 열이 더해진다(없으면 `test_existing_chg_filters_unchanged`가 `OperationalError`로 실패, research.md §3.7 3회차 판독). 두 변경은 `git diff main...HEAD -- tests/test_screen_service.py backend/tests/test_minervini_template.py`로 §E.2에 원문 기록한다. 그 밖의 기존 테스트 변경은 0이다.

### AC-DFR-012 — 섹터 1W는 값 그대로, 라벨과 구간만 (REQ-DFR-012)

- 근거 결정: D2=label.
- 렌더 대상: `MarketOverview`(Mini 뷰 → `MiniHeatmap`)와 `SectorAnalysis`(순위·상세·Bubble·Bump).
- **Given** 섹터 골든 픽스처(`tests/fixtures/frozen/aggregation-2026-08-11/`).
- **When** 섹터 순위(미니 히트맵 공용)·상세·버블·Bump 응답을 만들고 두 컨테이너를 렌더한다.
- **Then** 섹터 1W 값이 M0 기준선과 바이트 단위로 같다. 섹터 1W의 라벨이 종목 단위 1W 라벨과 다르다(예: "섹터 1W(7일 기준)"). 섹터 1W 구간의 시작일이 `anchor(t,7)` 규칙의 앵커 날짜와 같고(테스트가 격자에서 앵커 날짜를 독립으로 구해 비교), 종료일이 기준일과 같다. `my_chart/analysis/sector_metrics.py`는 바뀌지 않는다.
- 검증: `.venv/bin/pytest tests/test_period_returns.py -q -k sector`, `npm --prefix frontend run test -- Sector1WLabel MarketOverview1W`, `git diff --quiet main...HEAD -- my_chart/analysis/sector_metrics.py && echo UNMODIFIED`
- 대조 단언: ① 섹터 라벨을 종목 라벨과 같게 되돌리면 RED. ② 섹터 구간 시작일을 기준일의 t−5 세션으로 바꾸는 되돌림에서 앵커 날짜 단언이 RED. 두 관측 모두 run 단계.

### AC-DFR-013 — 이전 정의는 보이지 않음 (REQ-DFR-013)

- 근거 결정: D3=drop.
- 렌더 대상: `StockExplorer`.
- **Given** AC-DFR-011의 픽스처.
- **When** 종목 표를 렌더하고 Y 행의 1W 칸과 툴팁을 읽는다.
- **Then** 1W 칸의 Y 값이 `20.0%`다. 표 전체(칸·툴팁·접근성 속성)에 Y의 이전 값 `0.0%`가 1W 값으로 보이지 않고, `weekly_bar` 식별자도 없다. 응답에 이전 값용 필드가 없다.
- 검증: `npm --prefix frontend run test -- StockExplorer1WDefinition`, `.venv/bin/pytest tests/test_period_returns.py -q -k drop`
- 대조 단언: 이전 값을 1W 칸이나 툴팁에 되살리면 RED(run 단계).

### AC-DFR-014 — 잔존 행 탐지, 읽기 전용 (REQ-DFR-014)

- 근거 결정: 없음.
- 프로브(조건 변별력, plan 단계 관측): `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -I .moai/specs/SPEC-DATA-FRESHNESS-001/evidence/f12_criterion_ablation.py` → 운영 DB에서는 네 조건 중 어느 것을 빼도 19행으로 같고, 합성 DB에서는 ②를 빼면 `C2`, ④를 빼면 `C4`가 더 잡히며 ①·③을 빼면 그대로다(`evidence/f12_criterion_ablation.txt`). 운영 데이터로는 조건을 변별할 수 없으므로 판정은 합성 대조군으로 한다.
- **Given** 테스트가 임시 디렉터리에 합성 주봉 DB를 만든다(구성은 위 증거 스크립트 (나)에 원장 대조용 R2를 더한 것이다). 전 종목 20개가 금요일 대표 날짜 4개(`11-06, 11-13, 11-20, 11-27`)에 행을 가진다. 여기에 다음을 넣는다.
  - 잔존 R1(원장에 없음): `11-06, 11-13, 11-17` 행. `11-17`이 마지막 행이고 비대표·희소 날짜다.
  - 잔존 R2(원장에 있음): R1과 같은 모양으로 날짜만 `11-18`.
  - 대조 C4: `11-06, 11-10, 11-13` 행. `11-10`은 비대표·희소 날짜지만 C4의 마지막 행이 아니다(조건 ④ 대조).
  - 대조 C2: `11-20, 11-25` 행. `11-25`는 비대표 날짜지만 전 종목 15개가 같은 날 행을 가져 행 수가 임계 이상이다(조건 ② 대조).
  - 원장 픽스처는 R2만 포함하고 R1·C4·C2는 포함하지 않는다.
- **When** `scripts/weekly_sparse_rows.py detect --db <합성 DB> --registry <합성 원장>`을 실행한다.
- **Then** 잔존 행 R1(`11-17`)과 R2(`11-18`)만 나열되고 원장 존재 여부가 R1 없음, R2 있음으로 붙는다. C4·C2 행은 나오지 않는다. 실행 전후 DB 파일의 sha256이 같다. 스크립트가 DB를 읽기 전용 URI로 연다.
- 검증: `.venv/bin/pytest tests/test_weekly_sparse_rows.py -q -k detect`
- 프로브(읽기 전용 열기): `grep -n "mode=ro" scripts/weekly_sparse_rows.py`
- 대조 단언: ① 조건 ④(그 종목의 마지막 행)를 빼는 되돌림에서 C4가 나열되어 RED. ② 조건 ②(행 수 임계)를 빼는 되돌림에서 C2가 나열되어 RED. 두 관측 모두 run 단계. 조건 ③은 ①④에서 따라 나오므로 대조 대상이 아니다(`spec.md` §1.4).

### AC-DFR-015 — 잔존 행 정리 절차 (REQ-DFR-015)

- 근거 결정: D4a=스크립트만. 운영 DB 실행은 이 SPEC 밖이다.
- **Given** AC-DFR-014와 같은 합성 DB.
- **When** ① `cleanup --db <합성 DB>`(옵션 없음). ② `cleanup --db <합성 DB> --apply`. ③ 다시 `cleanup --db <합성 DB> --apply`.
- **Then** ① 지울 행 2개(R1·R2)를 보고하고 sha256이 바뀌지 않는다. ② 삭제 전에 같은 폴더에 백업 파일이 생기고(백업의 sha256 = ①의 sha256), 정확히 2행이 지워지며 C4·C2 행은 남는다. ③ 0행 삭제, 새 백업은 생기지 않거나 생겨도 내용이 ② 결과와 같다(멱등).
- 금지 확인: run 단계의 모든 검증 명령에 운영 경로(`/Users/byunjungwon/Dev/my-project-01/my_chart/Output/`)가 `cleanup`의 인자로 나오지 않는다 — `grep -n "Output/" <§E.2에 기록된 cleanup 명령들>` 출력이 비어 있다.
- 검증: `.venv/bin/pytest tests/test_weekly_sparse_rows.py -q -k cleanup`
- 대조 단언: 백업 단계를 삭제 뒤로 옮기는 되돌림(예외 주입 시 백업 없이 삭제)에서 RED(run 단계).

### AC-DFR-016 — 기존 동작 보존과 실데이터 읽기 전용 확인 (전체)

- 근거 결정: D1=A, D2=label, D3b=(i)(무엇이 "기존과 같아야 하는가"를 정함).
- **기준선(HARD)**: M0에서 애플리케이션 파일이 `BASE`와 같은 상태일 때 `scripts/spec_checks/capture_data_freshness_baseline.py`로 캡처한다. 캡처 직전 `git rev-parse HEAD`와 다음 출력이 §E.2에 있어야 한다:
  - `git diff --quiet BASE -- backend my_chart frontend/src && echo UNMODIFIED` → `UNMODIFIED`
  - 기준선은 이 한 번만 캡처하고 다시 잡지 않는다. run 도중 main을 다시 받아도 첫 기준선과 비교한다. 다시 받은 main이 기준선의 기존 키를 바꾸면(다른 카드의 변경) 그 키와 원인 커밋을 §E.2에 적고 리더에게 보고한다. 기준선을 새로 잡아 차이를 지우지 않는다.
- **Given** 기준선이 저장돼 있다.
- **When** 변경 후 같은 픽스처로 같은 응답을 만든다.
- **Then** 기준선의 기존 키 값이 바이트 단위로 같다. 예외는 D1=A로 바뀌는 종목 단위 1W 값(종목 표·스크린·트리맵·종목 버블·지수 카드. 응답의 1W 키는 이름을 유지하고 값만 바뀐다)뿐이며, 예외 키 목록을 §E.2에 적는다. 섹터 1W 값은 예외가 아니다(D2=label). 기존 테스트는 수정 0으로 통과한다. 예외는 D3b=(i)로 승인된 두 파일 — `tests/test_screen_service.py`의 단언 1건과 `backend/tests/test_minervini_template.py`의 픽스처 함수 1개 — 뿐이며 그 diff를 §E.2에 적는다. t38이 더한 테스트(`frontend/src/components/StockExplorer/__tests__/StockExplorerThemeTags.test.tsx` 포함)도 기존 테스트로 센다.
- 실데이터: `.venv/bin/python scripts/spec_checks/check_data_freshness_live.py`가 운영 DB를 `mode=ro`로 열어 다음을 출력하고 종료 코드 0으로 끝난다.
  - 최신 대표 날짜, 일봉 최신 날짜, 잔존 행 탐지 수(현재 관측 19).
  - **월요일 기준일 `2026-11-30`**에 대해: t−5 세션(`2026-11-23`), 그 정의의 1W≥10% 종목 수, 1D≥10% 종목 수, 두 집합이 같은지. 불변식은 "두 집합이 같지 않다"이다. 참고값(plan 단계 측정, `evidence/f01_1w_window_t5.txt`): 1W 967, 1D 139, 차집합 848. 수치는 다음 DB 업데이트 뒤 바뀔 수 있으나 `2026-11-30` 행이 남아 있는 한 같아야 한다.
  - 실행 전후 두 DB의 sha256이 같다.
- 검증: `DFR_BASELINE_DIR=.moai/state/verify/<session>/data-freshness-baseline .venv/bin/pytest backend/tests/test_data_freshness_api.py -q -rs -k "existing_fields_unchanged"`, `.venv/bin/pytest backend/tests tests -q`(출력은 파일로, 마지막 몇 줄만 인용), `npm --prefix frontend run test -- StockExplorer StockTable`(t38 컨테이너 테스트 포함, `plan.md` §F2 ④), 위 live 스크립트
- 판정: 비교 테스트의 건너뜀 0, 통과 ≥1. `DFR_BASELINE_DIR` 미설정이면 이유를 적은 건너뜀이며 증거가 아니다. 전체 스위트의 건너뜀 중 `backend/tests/test_goose_screenshot_live.py`(환경 변수 `AI_REPORT_GOOSE_REAL_BROWSER_TESTS=1`과 실제 브라우저가 있을 때만 실행, 파일 45~46행)는 이 SPEC과 무관한 기존 건너뜀이므로 건너뜀 목록에 그대로 적고 실패로 세지 않는다. 그 테스트가 다루는 경로는 이 SPEC으로 검증되지 않은 채 남는다.
- 대조 단언: 기존 키 하나를 바꾸는 되돌림에서 비교 테스트가 RED(run 단계).

## 범위 점검 (변경 허용 목록)

`plan.md` §E "예상 변경 파일"의 확정 파일 표와 새 테스트 표(`CHANGELOG.md` 포함), 이 SPEC 디렉터리가 허용 목록이다. 같은 절의 "v0.1.3에서 지운 행" 표는 허용 목록이 아니다. 아래 표·정규식은 허용 목록과 양방향으로 같아야 한다(한쪽에만 있는 파일이 없어야 한다). 실제로 바뀌지 않은 파일(예: `frontend/src/api/themes.ts`)은 목록에 있어도 문제없다. 목록 밖 파일이 바뀌면 범위 위반이다. 기준은 `main...HEAD`다(마지막으로 받은 main과의 병합 지점부터 이 카드의 변경만 센다. t38이나 다른 카드의 변경은 세지 않는다).

| 묶음 | 경로 |
|------|------|
| SPEC | `.moai/specs/SPEC-DATA-FRESHNESS-001/` |
| 문서 | `CHANGELOG.md` |
| 백엔드 | `backend/schemas/{db,stage,market,sector,sector_advanced}.py`, `backend/routers/db.py`, `backend/services/{stage_service,market_service,meta_service,screen_service,sector_ranking_service,sector_advanced_service,analysis_service,db_service}.py` |
| 분석 | `my_chart/analysis/{period_returns,sector_advanced}.py` |
| 프론트 | `frontend/src/types/*.ts`, `frontend/src/hooks/{useDbUpdate,useStockMaster}.ts`, `frontend/src/api/{themes,history}.ts`, `frontend/src/contexts/{DataLoadContext,MarketContext,ScreenContext}.tsx`, `frontend/src/components/FilterBar/{DbUpdateButton,ReturnFilter,FilterBar}.tsx`, `frontend/src/components/MarketOverview/{MarketOverview,TreemapHeatmap,MarketPhaseCard,MiniHeatmap}.tsx`, `frontend/src/components/ChartGrid/{ChartGrid,ChartCell}.tsx`, `frontend/src/components/StatusBar/StatusBar.tsx`, `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx`, `frontend/src/components/StockExplorer/{StockTable,StockExplorer}.tsx`, `frontend/src/components/SectorAnalysis/{SectorAnalysis,SectorRankingTable,SectorDetailPanel,StockBubbleChart,SectorBubbleChart,BubbleChart,BumpChart}.tsx`, `frontend/src/styles/global.css` |
| 스크립트 | `scripts/weekly_sparse_rows.py`, `scripts/spec_checks/{capture_data_freshness_baseline,check_data_freshness_live}.py` |
| 새 테스트 | `backend/tests/test_data_freshness_api.py`, `tests/test_period_returns.py`, `tests/test_weekly_sparse_rows.py`, `frontend/src/__tests__/DataFreshnessApp.test.tsx`, `frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx`, `frontend/src/components/StockExplorer/__tests__/StockExplorer1WDefinition.test.tsx`, `frontend/src/components/SectorAnalysis/__tests__/Sector1WLabel.test.tsx`, `frontend/src/components/MarketOverview/__tests__/MarketOverview1W.test.tsx` |
| 기존 테스트(D3b=(i) 승인) | `tests/test_screen_service.py`, `backend/tests/test_minervini_template.py` |
| 기존 테스트(리더 승인 2026-12-03) | `tests/test_consumer_dates.py`, `tests/test_market_regime_api.py`, `tests/test_rsr_m4_stock_meta_rs1m.py`, `frontend/src/components/__tests__/AppContent.test.tsx`, `frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx` |

```bash
git diff --name-only main...HEAD | grep -v -E '^(\.moai/specs/SPEC-DATA-FRESHNESS-001/|CHANGELOG\.md$|backend/schemas/(db|stage|market|sector|sector_advanced)\.py$|backend/routers/db\.py$|backend/services/(stage_service|market_service|meta_service|screen_service|sector_ranking_service|sector_advanced_service|analysis_service|db_service)\.py$|my_chart/analysis/(period_returns|sector_advanced)\.py$|frontend/src/types/[A-Za-z]+\.ts$|frontend/src/hooks/(useDbUpdate|useStockMaster)\.ts$|frontend/src/api/(themes|history)\.ts$|frontend/src/contexts/(DataLoadContext|MarketContext|ScreenContext)\.tsx$|frontend/src/components/FilterBar/(DbUpdateButton|ReturnFilter|FilterBar)\.tsx$|frontend/src/components/MarketOverview/(MarketOverview|TreemapHeatmap|MarketPhaseCard|MiniHeatmap)\.tsx$|frontend/src/components/ChartGrid/(ChartGrid|ChartCell)\.tsx$|frontend/src/components/StatusBar/StatusBar\.tsx$|frontend/src/components/ThemeAnalysis/ThemeAnalysis\.tsx$|frontend/src/components/StockExplorer/(StockTable|StockExplorer)\.tsx$|frontend/src/components/SectorAnalysis/(SectorAnalysis|SectorRankingTable|SectorDetailPanel|StockBubbleChart|SectorBubbleChart|BubbleChart|BumpChart)\.tsx$|frontend/src/styles/global\.css$|scripts/weekly_sparse_rows\.py$|scripts/spec_checks/(capture_data_freshness_baseline|check_data_freshness_live)\.py$|backend/tests/test_(data_freshness_api|minervini_template)\.py$|tests/test_(period_returns|weekly_sparse_rows|screen_service|consumer_dates|market_regime_api|rsr_m4_stock_meta_rs1m)\.py$|(frontend/src/__tests__/DataFreshnessApp|frontend/src/components/__tests__/AppContent)\.test\.tsx$|frontend/src/components/(ThemeAnalysis/__tests__/(ThemeFreshness|ThemeAnalysis)|StockExplorer/__tests__/StockExplorer1WDefinition|SectorAnalysis/__tests__/Sector1WLabel|MarketOverview/__tests__/MarketOverview1W)\.test\.tsx$)'
```

출력이 비어 있어야 한다. 비어 있지 않으면 해당 파일을 보고하고 SPEC 개정 없이 병합하지 않는다. 추가 확인: 고르지 않은 선택지의 파일(`plan.md` §E "v0.1.3에서 지운 행")은 바뀌지 않아야 한다 — `git diff --name-only main...HEAD | grep -E "AppContent\.tsx$|DataUpdatedNotice\.tsx$|test_consumer_dates\.py$|sector_metrics\.py$"` 출력이 비어 있다.

## 엣지 케이스

- 업데이트 도중 브라우저 새로고침: 스트림이 다시 연결되면 이미 끝난 업데이트의 종결 상태를 받을 수 있다. 같은 업데이트에 신호를 다시 내지 않는다(AC-DFR-001의 중복 단언과 같은 장치).
- 섹터 분석의 기준일 따라잡기 경로(`SectorAnalysis.tsx:89-98`, 표 기준일이 더 새 기준일보다 낮으면 `refreshRanking` 1회): 갱신 신호와 겹쳐 같은 화면이 두 번 조회할 수 있다. AC-DFR-003의 `fetchMarketOverview` 기대값 1이 이를 잡는다.
- 업데이트가 두 탭에서 동시에 시작됨: 이 SPEC 범위 밖(`spec.md` §4). 백엔드는 이미 실행 중이면 새 시작을 막는지 run 단계 M0에서 확인만 한다.
- 테마 캐시가 없는 첫 진입: 기준 시각은 응답의 `collected_at`만, 오래됨은 판정하지 않는다(AC-DFR-009 (c)와 같은 원칙).
- 일봉 DB가 없는 합성 픽스처: 종목 단위 1W가 결측으로 나오고 0이 아니다.
- 시장 거래일 달력에 희소 날짜가 섞인 경우: 행 수가 최근 120개 날짜 중앙값의 50% 미만인 날짜는 세션으로 세지 않는다(`spec.md` §1.4). 운영 일봉 DB의 최근 120개 날짜에는 이런 날짜가 없다(관측, `evidence/f01_1w_window_t5.txt`).
- 지수 일봉 행이 없는 운영 DB(관측: `index_prices` 테이블 없음): 지수 1W는 결측(AC-DFR-011 지수 결측).
- 테마 수집 시각이 파싱되지 않는 데이터: 경과 시간 문구와 오래됨 배지를 모두 내지 않고 예외가 없다(REQ-008).
- 차트 그리드 크기를 9로 바꾼 상태에서 신호: 보이는 셀(현재 페이지 최대 9개)만 조회한다(AC-DFR-006과 같은 규칙).
- 잔존 행 날짜가 앞으로 대표 날짜가 되는 경우(그 주에 다른 종목 행이 생기지 않는 한 불가능하나): 정리 조건 ①이 대표 날짜를 제외하므로 지우지 않는다.
- 주 전체가 잔존 행 하나뿐인 경우: 그 행의 날짜는 그 주의 CG-1 대표 후보(`MAX(Date)`)가 되고, 격자에서는 CG-3로 배제된다(정규 격자 날짜가 되지 않음). 조건 ①은 CG-1 후보 전체(격자 날짜 + CG-3 배제 날짜)를 대표 날짜로 보므로 이 행은 잔존 행으로 탐지되지 않고 지워지지 않는다. 합성 확인: `evidence/o1_sparse_only_week.txt`(①만 거짓, ②③④ 참). 운영 DB에는 이런 주가 없다(15개 잔존 날짜 모두 같은 주에 정상 대표 날짜가 있음, research.md §2.3). 이 경우를 정리 대상에 넣을지는 이 SPEC 범위 밖이다.

## 품질 게이트와 완료 정의 (Definition of Done)

| 항목 | 기준 | 명령 |
|------|------|------|
| 결정 | 확정(2026-12-02), `plan.md` §G 기록 | — |
| 선행 조건 | t38이 병합된 main을 처음 받은 직후 `BASE`를 §E.2 첫 줄에 한 번 기록(재기록 없음), t38 컨테이너 테스트 포함 재실행 | `plan.md` §C·§F2 |
| 기준선 선행 | M0 캡처, HEAD SHA와 `UNMODIFIED` 출력이 §E.2에 있음 | AC-DFR-016 |
| 백엔드 | 새 테스트 통과, 기존 테스트 새 실패 0, 수정은 D3b=(i)로 승인된 기존 테스트 두 파일뿐 | `.venv/bin/pytest backend/tests tests -q` |
| 프론트 | 새 테스트 통과, 새 실패 0 | `npm --prefix frontend run test` |
| 타입 | 오류 0 | `npm --prefix frontend run typecheck` |
| 린트 | 새 오류 0(기준선 대비) | `npm --prefix frontend run lint` |
| 컨테이너 렌더 | AC-DFR-001~004, 006, 008~011, 013의 판정 테스트가 각 "렌더 대상" 컨테이너 경로를 렌더함 | 테스트 파일 확인: `grep -n "render(" <각 테스트 파일>` |
| 범위 | 범위 점검 명령 출력 비어 있음 | 위 `git diff` 명령 |
| 운영 DB 무쓰기 | AC-DFR-016 live 전후 sha256 동일, `cleanup`에 운영 경로 인자 없음 | AC-DFR-015·016 |
| 대조 단언 | 각 AC의 되돌림 RED 관측 원문을 §E.2에 기록 | run 단계 |
| 문서 | `CHANGELOG.md` `[Unreleased]` 항목, §E.2에 AC별 명령·출력·HEAD SHA | — |
| 화면 확인 | 병합 후 리더가 ego-browser로 확인(개발 서버는 재시작 뒤, 프로젝트 교훈: Fast Refresh가 낡은 effect를 남김) | run 단계 밖 |

미검증으로 남기는 것: `npm run lint` 스크립트의 기준선 오류 수, 가짜 `EventSource`를 쓰는 기존 테스트 도우미의 유무, 차트 셀 재조회 비용과 셀이 종목 코드 키로 재탑재되지 않는지, 숨은 하위 탭(`BubbleChart`·`RRGChart`·`BumpChart`)이 신호 시점에 조회하는지, `price_daily_db`가 `index_prices`를 채우는지, D3b=(i)의 실제 구현(새 열 이름, `meta_service`의 표 생성·이전 방식)에서 `backend/tests/test_minervini_template.py`의 레거시 표 이전 테스트(`:469-520`)와 `tests/test_meta_service.py`가 새 열과 어떻게 맞물리는지(필터 경로 실패만 흉내 실행으로 관측함).
