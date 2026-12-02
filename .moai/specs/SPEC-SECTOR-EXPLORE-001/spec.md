---
id: SPEC-SECTOR-EXPLORE-001
title: "섹터 단위 탐색 — 차트 그리드에 섹터 경계 띠·섹터 바로가기·섹터만 보기와 같은 섹터 종목 비교 표를 더한다"
version: "0.2.1"
status: in-progress
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v0.6.0 target"
module: "frontend/src/components/ChartGrid, frontend/src/AppContent.tsx, backend/schemas/stage.py, backend/services/stage_service.py"
lifecycle: spec-anchored
tags: "sector-explore, chart-grid, sector-strip, sector-jump, sector-filter, compare, drawdown, rs-change, swing-scan, F03, F17"
tier: M
related_specs: [SPEC-VALUE-LEADERS-001, SPEC-PRICE-BADGES-001, SPEC-DATA-FRESHNESS-001, SPEC-SECTOR-UX-001]
---

# SPEC-SECTOR-EXPLORE-001 — 섹터 단위 탐색

> 이 SPEC은 칸반 카드 t40 `[S6] 섹터 단위 탐색`의 plan 산출물이다. **코드는 변경하지 않았다.** 정해야 했던 항목 9건(Q1~Q9)은 2026-12-03에 리더가 모두 A안으로 확정했다(근거: 작업자 권장안, 사용자 위임). 확정 내용은 §2와 `plan.md` §G에 있고, 아래 요구사항은 확정된 결정을 그대로 적었다. 조사 근거는 `research.md`, 검증은 `acceptance.md`.

## HISTORY

| 버전 | 날짜 | 작성 | 내용 |
|------|------|------|------|
| 0.1.0 | 2026-12-03 | manager-spec | 최초 작성(draft). 카드 t40, 근거 장부 `swing-scan-feedback-2026-12-01` v3 §3 S6(F03, F17). 결정 Q1~Q9 미결, 요구사항은 권장안 기준. |
| 0.1.1 | 2026-12-03 | manager-spec | plan-audit iter-1(`.moai/reports/plan-audit/SPEC-SECTOR-EXPLORE-001-iter-1.md`) 반영: REQ-002 칩 형식 고정, REQ-003 이유 문구 출처, REQ-004 시장 정규화 규칙, REQ-011 `MAX52` 정의를 52주 최고 종가로 정정, REQ-013 검색 주입 종목(섹터 미상) 재작성, Q6·Q8 문구 정정. 결정 Q1~Q9는 의도적으로 열어 둠(감사 D1). |
| 0.1.2 | 2026-12-03 | manager-spec | plan-audit iter-2 D13 반영: 구간 위치의 기준을 하나로 통일 — 구간은 주입 종목을 뺀 목록에서 계산하고 위치는 밀리지 않으며, 오프셋은 점프 도착 쪽 계산에서만 더한다(REQ-SEX-006·013, AC-SEX-001(e)·006). 결정 Q1~Q9는 의도적으로 열어 둠. |
| 0.2.0 | 2026-12-03 | manager-spec | 2026-12-03 리더 확정 Q1~Q9 = 모두 A안, 근거=작업자 권장안, 사용자 위임. §2를 "확정된 결정"으로 바꾸고 조건부 표현을 지웠다. REQ-SEX-010의 비교 표 열을 최소 집합(종목명·낙폭·RS 변화·1W·3M·Stage)으로 줄였다(1개월 RS 열 제거, REQ·AC 수 불변). §4에 섹터 순위 표(`SectorRankingTable.tsx`, 카드 t42)와 공유 파일 덧붙이기 전용 규칙을 제외 항목으로 더했다. |
| 0.2.1 | 2026-12-03 | manager-spec | plan-audit iter-3(PASS 0.92) 반영: plan.md·research.md의 형제 plan 줄 번호 인용을 지우고 개정 뒤 형제 plan 사실(STRIP_KEYS 예외 행, 병합 순서 무관, `ChartGrid.tsx`·`AppContent.tsx` 비겹침)로 바꿨다(D14). AC-SEX-016(f)의 덧붙임 확인을 `git diff --numstat` 삭제 열 합계로 바꿨다(D16). SPEC 폴더의 중첩 상태 폴더를 지웠다(D17). REQ·AC 수 불변. |

## 1. 환경과 문제

### 1.1 문제

차트 그리드는 화면에 보이는 종목 목록을 섹터와 상관없이 4개 또는 9개씩 잘라 쪽으로 보여 준다. 그래서 두 가지가 안 된다.

1. **지금 어느 섹터를 보고 있는지, 섹터가 어디서 바뀌는지 알 수 없다**(장부 F03). 셀 머리글에 "대 > 중" 글자가 있을 뿐 이웃 셀과 섹터가 바뀌는 지점이 표시되지 않고, 특정 섹터로 건너뛸 방법이 없다.
2. **한 섹터의 종목을 나란히 비교할 수 없다**(장부 F17). 2단계 시험에서 로봇·조선 비교를 위해 8쪽을 캡처해 직접 이어 붙였다고 한다. 조정기 낙폭과 RS 변화 같은 비교 열도 없다.

### 1.2 조사 결론 요약 (상세와 원문은 research.md)

- 백엔드 스크린은 이미 섹터별로 묶인 배열을 주고, `AppContent`가 `flatMap`으로 평탄화하면서 섹터 경계 정보가 사라진다(`frontend/src/AppContent.tsx:50-52`). 그리드는 평탄 배열을 크기만큼 자른다(research.md §R1).
- 운영 DB 실측(읽기 전용, research.md §R1): 종목 2,537개, 대분류 29개, "대 > 중" 묶음 161개, 묶음 크기 중앙값 11, 4개 이하 묶음 12개. 필터 없이 2×2로 보면 635쪽이다. 따라서 필요한 것은 쪽 번호 점프가 아니라 **섹터 이름으로 점프**하는 수단이다.
- API의 섹터 필터는 대분류(29개)만 받는다. 화면에는 섹터 선택 UI가 없다(research.md §R2).
- 섹터 지표(S1, SPEC-VALUE-LEADERS-001 완료분)는 대분류 단위로 `MarketContext`가 이미 받는다. 그리드는 쓰지 않는다. 조정기 낙폭은 응답에 수치가 없고(`near_52w_high` 불리언만, `backend/schemas/stage.py:115`), RS 변화는 두 RS 값(`rs_1m`, `rs_12m`, `stage.py:101-103`)에서 파생할 수 있다(research.md §R3·R4).
- 주봉 DB에는 `MAX52`(52주 최고 종가)와 `MAX10`(10주 최고 종가) 열이 있다(`my_chart/db/weekly.py:41,105`). 값은 `price["MAX 52W"] = price["Close"].rolling(window=52).max()`처럼 **종가의 이동 최댓값**이다(`my_chart/price.py:149`, 같은 사실을 적은 주석 `my_chart/analysis/sector_metrics.py:301`). 백엔드가 지금 `Close`와 `MAX52`를 읽어 불리언만 만든다(`backend/services/stage_service.py:153-196`).

### 1.3 사용 패턴 가정 (교훈 #5)

- 사용자는 필터를 건 결과(수십~수백 종목)나 전체 목록을 섹터 단위로 훑는다. 필터 없이 635쪽을 넘기는 사용은 현실적이지 않다고 본다(research.md §R1 해석). **미관측 가정**: 실제 사용에서 점프와 비교가 얼마나 자주 쓰이는지는 모른다.
- 한 번에 한 섹터를 비교한다고 가정한다(여러 섹터를 한 표에 올리는 사용은 범위 밖).

### 1.4 용어

| 용어 | 뜻 |
|------|----|
| 구간(segment) | 화면에 보이는 종목 목록에서 같은 대분류가 연속하는 묶음. 대분류가 비어 있으면 "기타" |
| 현재 쪽 | 그리드가 지금 보여 주는 쪽의 종목들 |
| 섹터 띠(strip) | 도구줄과 셀 사이에 놓이는 한 줄. 현재 쪽에 있는 섹터들을 이름·개수·섹터 지표와 함께 보여 준다 |
| 점프 | 섹터 이름을 골라 그 섹터의 첫 종목이 있는 쪽으로 가는 동작 |
| 섹터만 보기 | 지금 적용된 필터는 그대로 두고 섹터 조건만 한 섹터로 좁혀 스크린을 다시 실행하는 동작 |
| 비교 모드 | 그리드 안에서 켜고 끄는 표시 모드. 켜면 한 섹터의 종목을 열로 비교하는 표가 셀 위에 나온다 |
| 낙폭(조정기 낙폭) | 주봉 종가가 52주 최고 종가에서 얼마나 내려와 있는지(%) — 정의는 REQ-SEX-011, 결정 Q6 |
| RS 변화 | 단기 RS(`rs_1m`)에서 장기 RS(`rs_12m`)를 뺀 값 — 정의는 REQ-SEX-012, 결정 Q7 |

## 2. 확정된 결정과 요구사항의 의존

2026-12-03 리더가 Q1~Q9를 모두 A안으로 확정했다(근거: 작업자 권장안, 사용자 위임). 권장안은 같은 종류의 사용자 선택을 관측한 기록이 없는 정적 기본값이었다. 아래 표는 확정 내용과 그 결정에 기대는 요구사항을 보여 준다. 선택지 전체와 채택하지 않은 안은 `plan.md` §G에 있다.

| 결정 | 주제 | 확정 내용 | 기대는 요구사항 |
|------|------|-----------|----------------|
| Q1 | 경계 표시의 모양·위치 | 도구줄과 셀 사이의 섹터 띠 | REQ-SEX-002 |
| Q2 | 바로가기·필터의 진입점 | 그리드 도구줄 점프 선택 + 띠의 "이 섹터만 보기"(필터 변경은 콜백) | REQ-SEX-005, 007, 008 |
| Q3 | 비교 보기 | 그리드 모드(새 탭 아님). 표 열은 최소 집합 | REQ-SEX-009, 010 |
| Q4 | 구간·머리글 단위 | 대분류(29개) | REQ-SEX-001, 003, 005, 009 |
| Q5 | 머리글 지표의 시장·기간 기준 | `MarketContext` 값을 그대로 쓰고 기준을 라벨로 밝힘 | REQ-SEX-003, 004 |
| Q6 | 낙폭 정의 | 52주 최고 종가 대비(`dd_52w_pct`) | REQ-SEX-011 |
| Q7 | RS 변화 정의 | `rs_1m − rs_12m` | REQ-SEX-012 |
| Q8 | 검색 주입 종목의 취급 | 구간·칩·점프 개수·비교에서 제외하고 점프 쪽 계산에만 오프셋 반영(섹터를 알 수 없어 칩 없음) | REQ-SEX-013, 006 |
| Q9 | 종목이 적은 구간의 점프 | 구간 첫 종목이 있는 쪽으로 이동, 한 쪽의 모든 섹터를 띠에 표시, 섹터가 2개 미만이면 선택 비활성 | REQ-SEX-005, 006 |

결정과 직접 묶이지 않는 요구사항은 REQ-SEX-014(요청 수·셀 무변경)와 REQ-SEX-015(기본 동작 보존)다.

## 3. 요구사항 (GEARS)

> 표기: 요구사항은 GEARS(영문 한 문장) + 한국어 보충. "(참고)"는 판정에 쓰지 않는 설명이다. 구현 세부(함수명·prop 이름)는 plan.md에 둔다.

### 3.1 구간과 섹터 띠 (Q1=A, Q4=A)

- **REQ-SEX-001** — The chart grid shall derive an ordered list of sector segments from the stock list it displays, where a segment is a maximal run of consecutive stocks sharing the same major sector (an empty major sector is "기타"), each segment carrying its sector name, the position of its first and last stock in the list, and its stock count; the derivation shall not issue any request, shall not reorder or filter the list, and shall not depend on the "대 > 중" minor sector.
  - (참고) 결정 Q4=A. 목록은 백엔드가 "대 > 중" 순으로 정렬해 주므로 같은 대분류는 보통 연속한다. 연속하지 않으면 같은 대분류가 구간을 둘 이상 갖고, 점프는 첫 구간으로 간다.
- **REQ-SEX-002** — While the grid shows a page that holds at least one stock, the grid shall show a sector strip between the toolbar and the cells that names every sector present on the page, in page order, each chip showing the sector name and two counts in the form `n/N` (n = that sector's stocks on this page, N = that sector's stocks in the whole displayed list, a search-injected stock excluded per REQ-SEX-013); the strip shall not be drawn for an empty list.
  - A page holding stocks of more than one sector shall show one chip per sector, so a sector boundary inside a page is visible as two adjacent chips.
  - (참고) 결정 Q1=A. 경계는 셀 안이 아니라 그리드 층의 띠로 그린다. 셀을 감싸는 래퍼는 `display: contents`라 시각 경계를 가질 수 없다(`frontend/src/components/ChartGrid/ChartGrid.tsx:360-370`).
- **REQ-SEX-003** — Where the screen supplies sector metrics, the strip shall show for each sector it names the sector's rank, RS median, new-high share, Stage 2 share and trading-value leader exactly as received from the existing sector ranking (SPEC-VALUE-LEADERS-001), shall show "—" with a tooltip for any value that is missing, and shall not recompute or redefine any of these metrics.
  - The tooltip reason shall come from exactly two sources: the `reason` the ranking response itself carries for a `{value, reason}` metric (the trading-value leader), and otherwise a fixed phrase owned by the strip — `값 없음` when a plain-number metric (rank, RS median, new-high share, Stage 2 share) is null or absent on the sector's row, `섹터 순위에 없음` when the ranking has no row for the sector (every metric of that chip), and `순위를 불러오는 중` while the sector ranking has not arrived (it is null).
  - (참고) 지표 정의의 SSOT는 SPEC-VALUE-LEADERS-001 spec.md다. 값 모양은 지표마다 다르다: `rs_med?`·`nh_pct`·`stage2_pct`·`rank`는 평범한 숫자이고 `{value, reason}`는 `tv_*` 계열뿐이다(`frontend/src/types/market.ts:124-149`). 순위 응답은 도착 전에 `null`이다(`frontend/src/contexts/MarketContext.tsx:13,34`).
- **REQ-SEX-004** — The strip shall state the market and period on which its sector metrics are based, and while that market differs from the market the current screen filter selects, the strip shall say so next to the basis label.
  - The two markets shall be compared after normalising the screen filter: an applied `markets` that is empty or lists both KOSPI and KOSDAQ means `all`, a single entry means `kospi` or `kosdaq`; the sector metrics' market is the analysis-parameter market (`all`, `kospi` or `kosdaq`).
  - (참고) 결정 Q5=A. 섹터 지표는 `AnalysisParamsContext`의 시장·기간을 따르고, 그리드의 시장 필터와 값이 다를 수 있다(research.md §R3). 정규화 근거: 빈 `markets`는 필터 없음(`backend/services/screen_service.py:119-122`), 화면 쪽 타입은 `MarketName = 'KOSPI' | 'KOSDAQ'`, 기본 `[]`(`frontend/src/types/filter.ts:17,35,87`), 분석 쪽은 `'all' | 'kospi' | 'kosdaq'`(`frontend/src/contexts/AnalysisParamsContext.tsx:10`).

### 3.2 바로가기와 섹터만 보기 (Q2=A, Q9=A)

- **REQ-SEX-005** — The grid toolbar shall provide a sector jump selector that lists each major sector of the displayed list once, in list order, with its stock count, and shall be disabled while the displayed list holds fewer than two sectors.
- **REQ-SEX-006** — When the user selects a sector in the jump selector, the grid shall go to the page that holds the first stock of that sector's first segment, and the strip on arrival shall name the selected sector; where the sector has fewer stocks than a page holds, the page may also hold neighbouring sectors and the strip shall name all of them.
  - (참고) 결정 Q9=A. 쪽 경계에 구간을 맞추지 않는다(쪽 수를 늘리지 않는다). 도착 쪽 번호는 floor((구간 첫 위치 + 오프셋) / 격자 크기)이고, 구간 첫 위치는 주입 종목을 뺀 목록 기준이며(밀리지 않는다) 오프셋은 이 계산에서만 더한다. 오프셋은 REQ-SEX-013이 정한다(검색 주입 종목이 목록에 없어 맨 앞에 끼워졌을 때 1, 그 외 0).
- **REQ-SEX-007** — Where the screen provides a way to re-run the stock screen, the strip shall offer, for each sector it names, a control that re-runs the screen exactly once with the currently applied filter conditions unchanged except that the sector condition becomes only that sector, and the grid shall show its first page when the result arrives.
  - (참고) 결정 Q2=A. API의 `sectors` 필터는 대분류만 받는다(research.md §R2-1).
- **REQ-SEX-008** — While the applied sector condition is exactly one sector, the strip shall show that this single-sector view is active together with a control that re-runs the screen exactly once with the sector condition the user had before the single-sector view was entered (empty when the single-sector view was not entered from this control), and the grid shall show its first page when the result arrives.

### 3.3 비교 모드 (Q3=A, Q6=A, Q7=A)

- **REQ-SEX-009** — The grid shall provide a compare toggle that is off by default; while it is on, the grid shall show between the strip and the cells a compare table of every stock of the sector of the first (non-injected) stock on the current page, in list order, and while it is off, the grid shall draw no compare table.
  - (참고) 결정 Q3=A는 "새 화면이 아니라 그리드의 모드"다. 비교 대상 섹터는 구간 단위가 아니라 **대분류 전체**다(결정 Q4=A). 표 안의 종목 수는 대분류별 최대치를 측정하지 않았다(plan.md §B).
- **REQ-SEX-010** — The compare table shall show for each stock its name, drawdown, RS change, 1-week change, 3-month change and Stage taken from the stage overview the grid already holds, shall show "—" for a missing value rather than zero, and shall state the definition of RS change and of drawdown in the header tooltip of its column.
  - (참고) 확정 Q3=A. 열을 이 여섯 개로 한정한다(Tier M 상한을 지키기 위한 최소 집합 — 1개월 RS 열은 두지 않는다. RS 변화 계산에는 같은 응답의 `rs_1m`·`rs_12m`을 쓴다).
- **REQ-SEX-011** — The stage overview response shall carry for each stock a drawdown value defined as (weekly close ÷ the stored 52-week highest weekly close `MAX52` − 1) × 100, rounded to two decimals, computed from the same weekly row the classification reads, and shall carry no value (missing) when the close or `MAX52` is missing (fewer than 52 weekly bars) or `MAX52` is not positive; the response shall otherwise remain unchanged except for this one added key.
  - (참고) 결정 Q6=A. 필드 이름은 `dd_52w_pct`다. `MAX52`는 주봉 종가의 52봉 이동 최댓값(`my_chart/price.py:149`)이라 현재 봉을 포함하므로 값은 0 이하이고, 종가가 52주 최고 종가에 있으면 0이다.
- **REQ-SEX-012** — The RS change shown in the compare table shall be the stock's 1-month RS minus its 12-month RS in the same stage overview response, shall carry an explicit sign, and shall be missing when either RS is missing.
  - (참고) 결정 Q7=A. "이전 주 대비 변화"는 응답에 이전 주 값이 없어 이 정의에 들지 않는다(research.md §R4).

### 3.4 검색 주입 종목과 요청 수 (Q8=A)

- **REQ-SEX-013** — While a search-injected stock that is absent from the screen results is shown at the head of the displayed list, the grid shall exclude that stock from sector segments, from the chip counts, from the jump selector counts and from the compare table, shall draw no chip for it, and shall add one to the page arithmetic of every jump so that a jump lands on the page that really holds the sector's first stock; where the injected stock is already part of the screen results it shall be an ordinary member of its sector and no offset shall apply.
  - (참고) 결정 Q8=A. 주입 종목이 목록에 없으면 `masterToStockItem`이 만든 항목이 맨 앞에 붙는다(`frontend/src/components/ChartGrid/ChartGrid.tsx:141-146`). 이 항목은 `sector_major`·`sector_minor`가 null이라(`:54`) 그리드는 섹터를 알 수 없다 — 그래서 칩을 만들지 않고 집계에서 뺀다. 오프셋은 `displayedStocks.length − enrichedFilterResults.length`(0 또는 1)이다. 종목이 목록에 이미 있으면(`alreadyPresent`, `:143`) 목록 그대로라 오프셋은 0이고 그 종목은 평범한 구성원이다(AC-SEX-001, 006).
- **REQ-SEX-014** — The strip, the jump selector, the single-sector controls and the compare table shall not add any network request beyond the single stage overview request and the single screen request each action already implies, and shall not change the chart cell component, the chart cell data requests, or the values returned by the page-slicing hook.
  - (참고) 차트 셀은 지금도 셀마다 추가 요청이 없다(`ChartCellPriceBadge.test.tsx`가 `fetchStageOverview` 호출 1회로 고정, research.md §R8).

### 3.5 기본 동작 보존

- **REQ-SEX-015** — Where a sector-metric source, a screen re-run control or a drawdown value is absent (the grid is rendered without them, or the backend is older and returns no drawdown), the grid shall still render its strip names, counts and jump selector, shall render each absent value as "—", shall draw no single-sector control, and shall leave every existing toolbar control, page navigation and chart cell behaviour as it was.

### 3.6 REQ → AC 대응

| REQ | AC |
|-----|----|
| 001, 013(오프셋) | AC-SEX-001 |
| 002 | AC-SEX-002 |
| 003 | AC-SEX-003 |
| 004 | AC-SEX-004 |
| 005, 006 | AC-SEX-005 |
| 006(적은 구간), 013 | AC-SEX-006 |
| 007 | AC-SEX-007 |
| 008 | AC-SEX-008 |
| 009 | AC-SEX-009 |
| 010, 012 | AC-SEX-010 |
| 011 | AC-SEX-011 |
| 014 | AC-SEX-012 |
| 015 | AC-SEX-013 |
| 전체(타입 검사) | AC-SEX-014 |
| 전체(기존 테스트 보존) | AC-SEX-015 |
| 전체(범위·실행 제약) | AC-SEX-016 |

### 3.7 이 SPEC으로 바뀌는 화면 요소 (교훈 #7 UI 매핑)

| 화면 요소 | 위치 (컨테이너 경로) | 변경 | 조건 |
|-----------|---------------------|------|------|
| 섹터 띠 | 차트 그리드 탭 → `ChartGrid`, 도구줄과 셀 영역 사이 | 새로 생김 | 현재 쪽에 종목이 있을 때 |
| 띠의 섹터 지표 칸 | 같은 띠 | 새로 생김 | 섹터 지표 원천이 있을 때 값, 없으면 "—" |
| 띠의 기준 라벨·시장 불일치 안내 | 같은 띠 | 새로 생김 | 항상(라벨), 불일치일 때만 안내 |
| 섹터 점프 선택 | 차트 그리드 탭 → `ChartGrid` 도구줄 | 새로 생김 | 섹터가 둘 이상일 때 활성 |
| "이 섹터만 보기"·"전체 보기" | 같은 띠 | 새로 생김 | 스크린 재실행 수단이 있을 때 |
| 비교 토글과 비교 표 | 도구줄(토글), 띠와 셀 사이(표) | 새로 생김 | 토글이 켜졌을 때만 표 |
| 종목 표 응답의 낙폭 값 | `/api/stage/overview`의 `all_stocks[]` | 키 1개 추가 | 항상(없으면 결측) |
| 차트 셀, 종목 목록(우측), 필터 바, 종목 탐색 탭, 섹터 순위 표 | — | **바뀌지 않음** | — |

## 4. 제외 항목

### Out of Scope — 섹터 지표의 정의와 계산

- SPEC-VALUE-LEADERS-001이 정한 섹터 지표(REQ-VLD-005~010, 016)의 정의·계산·응답 모양은 바꾸지 않는다. 이 SPEC은 받은 값을 표시만 한다.
- 중분류(대 > 중, 161개) 단위의 섹터 지표는 새로 만들지 않는다. 대분류 단위 지표만 쓴다.

### Out of Scope — 차트 셀과 다른 화면

- 차트 셀 컴포넌트(`ChartCell.tsx`)와 셀의 차트·배지·헤더 표시는 바꾸지 않는다. RS 판독성은 카드 t39, 신규 상장 결측 표시는 카드 t41의 일이다.
- 필터 바(`FilterBar`)와 프리셋은 바꾸지 않는다(카드 t42 영역). 이 SPEC은 필터 바에 섹터 선택기를 더하지 않는다(확정 Q2=A).
- 종목 탐색 탭(`frontend/src/components/StockExplorer/**`), 우측 종목 목록, 테마·표 관련 코드는 바꾸지 않는다.

### Out of Scope — 비교 표의 확장

- 비교 표의 가상 스크롤, 열 정렬·열 선택, 행 클릭으로 쪽 이동, 여러 섹터를 한 표에 올리는 비교는 만들지 않는다.
- 이전 주 대비 RS 변화(백엔드에서 이전 주 값을 따로 읽는 방식)와 최근 N주 고점·구간 최대 낙폭 같은 다른 낙폭 정의는 이 SPEC의 요구사항에 들지 않는다(확정 Q6=A·Q7=A에 들지 않는 정의).

### Out of Scope — 채택하지 않은 방식과 다른 카드의 파일

- 셀 안(머리글) 경계 표시, 섹터 경계에 빈 셀을 끼워 쪽을 맞추는 방식, 필터 바 섹터 선택기, `SelectionContext.selectedSector` 추종, 새 탭 또는 종목 탐색 탭 재사용, 중분류 단위 구간, 화면 시장 필터에 맞춘 별도 섹터 순위 요청, 주입 종목을 구성원으로 세는 방식, 4종목 미만 구간을 쪽 시작에 맞추거나 점프에서 숨기는 방식은 만들지 않는다(확정 Q1~Q9=A).
- 섹터 순위 표(`frontend/src/components/SectorAnalysis/SectorRankingTable.tsx`)는 바꾸지 않는다. 카드 t42가 섹터 RS 1개월 방향 열을 더하는 파일이고, t42는 이 카드가 속한 웨이브 A가 main에 병합된 뒤 시작한다.
- 다른 카드와 함께 고치는 공유 파일(`backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/types/stage.ts`, `frontend/src/styles/global.css`, `CHANGELOG.md`, 기존 테스트의 `PBG_STRIP_KEYS`·`TV_STRIP_KEYS`)의 기존 줄 내용은 바꾸지 않는다. 이 카드는 블록·목록의 끝에 덧붙이기만 하며, 두 STRIP_KEYS는 선언 줄의 집합 끝에 키 하나를 붙인다. 병합 충돌은 리더가 푼다.

### Out of Scope — 기타

- 쪽 번호 단위 이동 개선(Next 10칸 건너뛰기 등), 장부 F03 "Next 27번"의 재현은 하지 않는다(재현되지 않은 관찰, research.md §R1).
- 운영 DB 쓰기, 테마 캐시 쓰기, 개발 서버 기동은 이 SPEC에 들지 않는다.

## 5. 참고

- 카드 t40 원문, 근거 장부 `swing-scan-feedback-2026-12-01.md` v3 §3 S6과 장부 행 F03·F17.
- 조사 근거: `research.md`. 결정 선택지·계획: `plan.md`. 검증: `acceptance.md`.
- 관련 설계: SPEC-VALUE-LEADERS-001(섹터 지표 정의), SPEC-PRICE-BADGES-001(`StageStock` 가격 구조 필드), SPEC-DATA-FRESHNESS-001(차트 그리드의 `dataVersion` 재조회 경로), SPEC-SECTOR-UX-001(`SelectionContext`).
