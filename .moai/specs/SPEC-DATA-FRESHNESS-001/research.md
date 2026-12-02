# SPEC-DATA-FRESHNESS-001 조사 기록

> 기준: 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t37`, HEAD `96fedf0`, 2026-12-02. 운영 DB는 주 체크아웃 `Output/stock_data_{weekly,daily}.db`를 SQLite 읽기 전용 URI(`mode=ro`)로만 열었다. 쓰기는 하지 않았다. 측정 스크립트와 출력 원문은 `evidence/`에 있다. 코드 위치는 HEAD `96fedf0` 기준 줄 번호다.
>
> **결정 상태(0.2.0)**: 이 기록이 근거를 댄 결정 D1~D6과 하위 결정은 2026-12-02 사용자가 모두 작업자 권장안대로 확정했다(`plan.md` §G). 아래 본문의 "권장"은 조사 당시의 판단 기록이며 남은 미결 결정은 없다.

## 1. 조사 범위와 방법

- 카드 지시대로 F12(주봉 잔존 행)의 원인을 먼저 조사하고, 그 결과를 보고 1W 정의(F01=F08)를 판단했다. F02(재조회)와 테마 캐시는 코드 읽기로 조사했다.
- 데이터 프로브는 `python -I`로 실행했다(현재 디렉터리 모듈이 끼어들지 않게).
- 확정 사실과 추정을 나눠 적었다. 추정은 "추정"이라고 쓴다.

## 2. F12 — 주봉 DB의 종목 1개짜리 날짜

### 2.1 관측 (`evidence/f12_sparse_dates.txt`)

- 주봉 `stock_prices`: 832,847행, 서로 다른 날짜 377개, 2020-01-03 ~ 2026-12-01.
- 행 수 5 이하인 날짜는 15개: `2026-06-29`(2행), `06-30`(4행), 나머지 13개는 각 1행. 합계 19행. 모두 2026-06-29 이후다.
- 최신 세 날짜(`12-01`, `11-27`, `11-20`)는 각 2,539행.
- 19행 모두: 그 행의 날짜가 그 종목의 마지막 주봉 날짜(`maxd`)와 같다. 일봉의 마지막 날짜도 같다. `stock_meta`에 그 종목이 없다. `RS_Line`이 없다(None). 에코마케팅·더존비즈온·신세계푸드·에코볼트는 거래량이 0이다.

### 2.2 원인

- 이 행들은 더 이상 적재되지 않는 종목(상장폐지·거래정지로 추정)의 **마지막 주봉**이다. 네이버 주봉이 마지막 거래일을 그 주의 날짜로 쓰는 것으로 보인다 — **추정**(데이터에서 추론, 코드나 문서로 확인하지 않음).
- 같은 ISO 주의 이전 날짜 행을 지우는 supersede(REQ-SGR-010)는 **이번 실행에서 쓴 종목의 주만** 지운다(`my_chart/db/weekly.py:216-300`, `@MX:WARN` 주석). 원장에서 빠진 종목은 다시 쓰이지 않으므로 그 마지막 행이 남는다.
- 원장 대조(`evidence/f12_registry_probe.txt`, 원장은 `pandas.read_excel(..., header=8)`로 읽어야 함 — `my_chart/registry.py:48`과 같은 방식):
  - 19종목 중 원장(`sectormap-original.xlsx`, 2,539행)에 남은 것은 **코람코더원리츠 1종목**. 18종목은 원장에 없다.
  - 주봉 DB의 종목 2,566개 중 원장에 없는 것 28개, 모두 마지막 행이 12-01보다 이르다. 그중 18개는 마지막 행이 잔존 날짜, 10개는 정상(전 종목) 날짜다.
- 결론: 결함 있는 적재 경로가 만드는 것이 아니라, 적재가 멈춘 종목의 마지막 행이 남는 정상 동작의 부산물이다. 적재 코드 변경은 필요하지 않다(D4b 권장 (a)).

### 2.3 화면 영향 (`evidence/f12_grid_leak.txt`)

- 정규 격자의 대표 바 362개, 대표 바 행 수 중앙값 2294.0, CG-3 배제 0개.
- 15개 잔존 날짜 중 ISO 주 대표 날짜인 것은 **0개**. 각 날짜가 속한 주의 대표는 같은 주의 전 종목 날짜다(예: `11-19` → `11-20`).
- 격자(`my_chart/analysis/weekly_grid.py:118-149`)가 대표를 그 주의 `MAX(Date)`로 고르므로, 같은 주에 전 종목 날짜가 있는 한 잔존 날짜는 대표가 될 수 없다.
- 반대로 주 전체에 잔존 행 하나만 있으면 그 날짜가 그 주의 CG-1 대표 후보가 된다. 후보 행 수가 임계 미만이라 CG-3가 격자에서 배제하고 `exclusions`에 적는다(`weekly_grid.py:125-134`). 그래서 정규 격자 날짜는 되지 않는다(합성 확인 `evidence/o1_sparse_only_week.txt`: `grid dates`에 `2026-10-28` 없음, `exclusions`에 `('2026-10-28', 1)`). 운영 DB에는 이런 주가 없다. 15개 잔존 날짜가 모두 대표가 아니고(위) CG-3 배제가 0개이므로, 각 잔존 날짜의 주에는 대표가 되는 정상 날짜가 따로 있다.
- 종목별 `CHG_1W`는 종목 안에서만 계산된다(`my_chart/price.py:154-156`). 잔존 행은 다른 종목의 1W에 영향이 없다.
- 순진한 `SELECT DISTINCT Date ORDER BY Date DESC`의 넷째 값은 `11-19`다. 격자를 쓰지 않고 날짜를 세는 코드는 잔존 날짜를 포함한다. 그런 곳 하나: `compute_rrg_data`의 `weeks<=0` 분기 `COUNT(DISTINCT Date)`(`my_chart/analysis/sector_advanced.py:450-452`). 화면 결함으로는 확인하지 않았다(관측만).

### 2.4 정리 조건 (`evidence/f12_cleanup_criterion.txt`)

네 조건을 모두 만족하는 행:

1. 그 날짜가 자기 ISO 주의 대표 날짜가 아니다.
2. 그 날짜의 종목 행 수가 대표 바 행 수 중앙값 × 0.5(현재 1147.0) 미만이다.
3. 그 종목이 최신 대표 날짜(`2026-12-01`)에 행이 없다.
4. 그 행이 그 종목의 마지막 행이다.

결과: 19행, 19종목. ③④를 빼도 19행이다. 임계 이상인 비대표 날짜는 없다.

조건별 변별력(`evidence/f12_criterion_ablation.txt`, 1회차 감사 D-7 대응): 운영 DB에서는 ①~④ 중 어느 하나를 빼도 19행으로 같다. 운영 데이터로는 어떤 조건도 변별되지 않는다. 메모리 안 합성 DB(쓰기 없음)에서는 ②를 빼면 대조 `C2`(임계 이상 비대표 날짜의 마지막 행)가, ④를 빼면 대조 `C4`(희소 날짜 행이지만 마지막 행이 아님)가 더 잡히고, ①·③을 빼면 결과가 같다. ③은 ①④에서 따라 나온다: 마지막 행이 대표 날짜가 아니면 그 날짜는 최신 대표 날짜보다 이르고, 그러면 그 종목은 최신 대표 날짜에 행이 없다. ①이 같은 결과를 내는 것은 이 합성 구성에서 대표 날짜 행이 모두 행 수 임계 이상이라 ②가 ①을 덮기 때문이다(구성 의존, 일반 성질 아님). 그래서 AC-DFR-014의 대조 단언은 ②와 ④를 겨눈다. "원장에 없음"을 조건으로 쓰면 코람코더원리츠가 빠져 18행이 되고, "`stock_meta`에 없음"으로 쓰면 19행이다. 데이터만으로 판정하는 ①~④를 SPEC의 판정 기준으로 택했다(원장 파일 상태와 무관하게 재현).

조건 ①의 대표 날짜 범위(2회차 감사 O-1 대응, `evidence/o1_sparse_only_week.py`, `.txt`): 탐지 스크립트들(`f12_cleanup_criterion.py`, `f12_criterion_ablation.py`)은 ①의 대표 날짜를 CG-1 후보(`reps = {max(v)}`, CG-3 적용 전)로 계산한다. 이 방식에서 주 전체가 잔존 행 하나뿐인 주의 그 행은 ①이 거짓이라 탐지되지 않는다(합성 결과 `{'①': False, '②': True, '③': True, '④': True}`). 같은 행을 ①을 "정규 격자 날짜(`grid.dates`)가 아님"으로 바꿔 판정하면 탐지된다(`alternative ①: True`). 운영 DB에서는 CG-3 배제가 0개라 두 방식의 결과가 같다(19행). SPEC은 CG-1 후보 방식을 택한다: 지우지 않는 쪽으로 틀리고, 그런 주는 현재 없다. 이 경우를 정리 대상에 넣는 일은 범위 밖으로 남긴다(`acceptance.md` 엣지 케이스).

열린 질문: 왜 2026-06-29 이전에는 잔존 날짜가 없는가. 조사하지 않았다(§9).

## 3. F01=F08 — 1W 정의

### 3.1 공존하는 정의

| 이름 | 계산 위치 | 쓰는 곳 |
|------|-----------|---------|
| 저장 `CHG_1W` | `my_chart/price.py:154-156` `Close.pct_change(1)` on weekly bars | 종목 표(`backend/services/stage_service.py:164,186,358,403`), `stock_meta.chg_1w`(`backend/services/meta_service.py:209-222,338`) → 스크린 필터(`backend/services/screen_service.py:100-102`), 트리맵·종목 버블(`my_chart/analysis/sector_advanced.py:537-548` `_get_chg_by_period`, 사용 664/733/795/840), 시장 개요 지수(`backend/services/market_service.py:42-70` → `MarketPhaseCard`), 시장 폭 상승·하락 수(`my_chart/analysis/market_breadth.py:88,185-209`, 화면에는 안 보임 — §3.2) |
| 섹터 `anchor(t,7)` | `my_chart/analysis/sector_metrics.py:73` `_PERIOD_LABEL_DAYS`, `_anchor_returns` 262-290(828에서 호출), `weekly_grid.anchor` 162-172 | 섹터 순위 w1·excess w1(`backend/services/sector_ranking_service.py:90-92`), 섹터 상세·버블·이력(`backend/services/sector_advanced_service.py:42,89,202,314`) |
| 5거래일 | 없음(후보) | 없음 |

참고: 종목 표의 거래대금 1W는 `anchor(grid,date,7)`을 쓴다(`stage_service.py:171-176`). 1W 라벨로 보이지 않으므로 범위 밖.

정정(1회차 감사 D-13): 초판은 `sector_advanced.py`의 596·615행을 화면 경로로 적었으나, 그 줄은 `compute_sector_bubble`(552-641) 안에 있다. 이 함수는 테스트(`tests/test_sector_transition_tv_baseline.py:175`, `backend/tests/test_sector_advanced.py:289-298`)만 부르는 옛 경로이고, 실제 섹터 버블 응답은 `compute_sector_aggregates`로 만든다(`backend/services/sector_advanced_service.py:42-60,89`). 프로브: `grep -rn "compute_sector_bubble\b" --include='*.py' . | grep -v .moai`.

### 3.2 1W 표면 전수 조사 (`evidence/w1_surface_inventory.sh`, `.txt`)

초판은 라벨 문자열 한 축만 훑어 미니 히트맵과 섹터 버블을 놓쳤다(1회차 감사 D-1). 다시 다섯 축으로 훑었다. 명령은 저장소 루트에서 `bash .moai/specs/SPEC-DATA-FRESHNESS-001/evidence/w1_surface_inventory.sh`, 출력 첫 줄 `# HEAD 96fedf0`.

- P1 라벨: `1W|1주|'1w'|"1w"` (프론트, 테스트 제외)
- P2 필드 소비처: `chg_1w|Chg1w|\bw1\b|excess_w1|period_return` (프론트)
- P3 백엔드 생산자: `CHG_1W|chg_1w|\bw1\b|excess_w1|"1w"|period_return` (backend, my_chart)
- P4 기간 탭 소비처: `useAnalysisParams`
- P5 시장 폭 소비처: `ad_ratio|advanc|declin` (프론트)

결과 — 1W 값을 보이는 화면 요소(라벨 유무와 무관):

| 표면 | 단위 | 렌더 경로 | 근거 |
|------|------|-----------|------|
| 종목 표 1W% | 종목 | `StockExplorer` → `StockTable` | `StockTable.tsx:215,332`, `types/stage.ts:40` |
| 트리맵(1W 기간) | 종목 | `MarketOverview` → Treemap 뷰 → `TreemapHeatmap` | `TreemapHeatmap.tsx:18`, `MarketOverview.tsx:91-94`, `sector_advanced.py:840` |
| 종목 버블(1W 기간) | 종목 | `SectorAnalysis` → Bubble 하위 탭 → `BubbleChart` → `StockBubbleChart` | `StockBubbleChart.tsx:128`(`price_change`), `BubbleChart.tsx:137-141`, `sector_advanced.py:733` |
| 지수 카드 등락률 | 종목(지수) | `MarketOverview` → `MarketPhaseCard` | `MarketOverview.tsx:60,62`, `MarketPhaseCard.tsx:72-74,85-87` — 화면 라벨 없이 `formatChange(kospiChg1w)`로 표시. 값은 저장 `CHG_1W` |
| **미니 히트맵** | 섹터 | `MarketOverview` 기본 Mini 뷰(`useState<HeatmapView>('mini')`, 27행) → `MiniHeatmap` | `MiniHeatmap.tsx:5,47`("Sector Performance (1W)"), `55,59`(`sector.returns.w1`), `MarketOverview.tsx:85-88`(`sectorRanking.sectors` 전달) |
| 섹터 순위 1W | 섹터 | `SectorAnalysis` → `SectorRankingTable` | `SectorRankingTable.tsx:47,122-123` |
| 섹터 상세 1W 막대 | 섹터 | `SectorAnalysis` → `SectorDetailPanel` | `SectorDetailPanel.tsx:96`, `SectorAnalysis.tsx:341` |
| **섹터 버블 색** | 섹터 | `SectorAnalysis` → Bubble 하위 탭(`SectorAnalysis.tsx:350-351`) → `BubbleChart` → `SectorBubbleChart` | `SectorBubbleChart.tsx:63`(`period`), `134`(`sectorReturnColor(s.period_return)`), `141`, `BubbleChart.tsx:41-58,124-127`, 생산자 `sector_advanced_service.py:44-112` |
| Bump 툴팁 | 섹터 | `SectorAnalysis` → Bump 하위 탭 → `BumpChart` | `BumpChart.tsx:37,258`(`rank_basis_excess_return`, 기간 1W일 때). `sector_return_1w`·`sector_excess_return_1w`는 API 타입에만 있고 렌더되지 않는다 |
| 필터 바 1W 입력 | 임계값(종목) | 앱 루트 → 차트 그리드 탭 → `FilterBar`(131-134) → `ReturnFilter` | `ReturnFilter.tsx:13`. 값이 아니라 임계값 입력 |

표면이 아닌 것(제외 근거):

- 시장 폭: `market_breadth.py:199-203`이 저장 `CHG_1W`로 상승·하락 수를 세고, `:209` `ad_ratio`가 `:237-246` `breadth_score`의 한 성분(25%)이 된다. 프론트에서 `ad_ratio`는 `types/market.ts:40` 타입 선언뿐이다(P5). `BreadthChart`는 "Market Breadth (1-year)" 제목(156)과 `breadth_score` 값(171)만 보인다. 1W라는 이름으로 보이는 시장 폭 수는 없다 — 초판 §9의 미검증 항목을 이 조사로 닫았다.
- 프리셋 문구 `presets/utils.ts:50`("1주 수익률 ≥ N%"), `presets/filter-presets.ts:29`: 임계값 설명 문구.
- 기간 토글 버튼(`SectorAnalysis.tsx:31`, `BumpChart.tsx:37`, `TreemapHeatmap.tsx:18`)의 "1W": 조작부.
- `WeeklyHighlights`(순위 변동 `rank_change`), `DataStatusBar`(기간 없음): 1W 값 없음.

백엔드 생산자 보충(P3): 라우터 `backend/routers/market.py:35`, `backend/routers/sectors.py:73,173`(`period` 기본값 `"1w"`), `sector_advanced_service.py:44-112`(`period_return`), `:185`(`chg_1w`), `:368-369`(Bump `sector_return_1w`), `sector_metrics.py:73,567-572`(벤치마크 대조가 `CHG_1W`를 읽음).

### 3.3 측정 (`evidence/f01_1w_definitions.txt`)

- 일봉 `Change`는 퍼센트 단위.
- **2회차 감사 N-3 정정**: 아래 두 수치(139, 244)는 주봉 DB의 저장 값을 센 것이 아니다. 저장 정의(최신 주봉 종가 ÷ 직전 주봉 종가 − 1, `my_chart/price.py:154-156` `pct_change(1)`)를 **일봉 종가로 재구성**해 센 값이다. 재측정(`evidence/n3_stored_chg1w.py`, `.txt`, 읽기 전용):
  - 주봉 DB의 최근 날짜는 `11-19, 11-20, 11-27, 12-01`이고 11-30 행은 0개다. 11-30 행은 같은 ISO 주의 12-01 행으로 대체됐다. 월요일의 저장 값은 지금 관측할 수 없다.
  - 12-01의 **실제 저장 `CHG_1W` ≥10%: 230종목**(2537행 중).
  - 일봉 재구성 12-01/11-27 ≥10%: 244. 저장 값과 다른 종목 476개(저장 값에서만 ≥10% 4, 재구성에서만 18). 차이의 원인은 §3.4.
  - 일봉 재구성 11-30/11-27 ≥10%: 139, 일봉 `Change(11-30)` ≥10: 139, 집합 동일. 11-27이 11-30 직전 거래일이므로 이 재구성은 1D 계산과 같은 식이다. 집합이 같은 것은 **구성상 당연**하며 관측된 저장 값의 성질이 아니다.
  - 결론 "월요일 1W = 1D"는 유지한다. 근거는 이 재구성 수치가 아니라 정의다: 최신 주봉 행이 월요일 하루뿐인 부분 주이면 `pct_change(1)`은 그 월요일 종가를 직전 주 마지막 거래일 종가와 비교하고, 그것이 곧 1D다.
- 월요일 11-30(재구성): 1W≥10% 139종목, 1D≥10% 139종목, 집합 동일(위 설명대로 정의상 같음).
- 12-01(화, n=2537): 저장 1W(11-27 대비, 2거래일) ≥10% **230**(일봉 재구성 244) / `anchor(t,7)`(11-20 대비) 813.
- **A안 창 재측정 (`evidence/f01_1w_window_t5.py`, `.txt`, 1회차 감사 D-2 대응)**: 초판은 화요일을 기준일 5세션 전(11-24) 대비로, 월요일을 4세션 전(11-24) 대비로 재어 창이 서로 달랐다(월요일 791은 t−4 값). A안을 "시장 거래일 달력에서 t−5 세션 종가 대비"(수익 구간 5개) 하나로 고정하고 다시 쟀다. 시장 거래일 달력 = 일봉 날짜 중 행 수가 최근 120개 날짜 중앙값(2542.5)의 50% 이상인 날짜. 최근 120개 날짜에 희소 날짜는 없다. 기준일 행이 없는 종목은 결측(자기 이전 행으로 대신하지 않음).
  - 기준일 11-30(월): t−5 = 11-23, n=2537, 기준 행 없음 0, ≥10% **967**. 1D ≥10% 139와 다른 집합(1W 집합에만 있는 종목 848).
  - 기준일 12-01(화): t−5 = 11-24, n=2537, 기준 행 없음 0, ≥10% **839**(초판 화요일 값과 같음).
  - 초판 월요일 791(t−4, 기준 11-24)은 정정 기록으로 남긴다. 옛 증거 파일 `f01_1w_definitions.*`는 지우지 않았다.
- 저장 `CHG_1W`가 왜 부분 주를 포함하는지: 최신 주봉 행이 진행 중인 주의 바이고 `pct_change(1)`은 직전 행과 비교한다. 격자의 CG-2(부분 주는 history에서 제외)는 저장 열에 적용되지 않는다.

### 3.4 주봉과 일봉 종가의 불일치 (관측만)

- 저장 1W와 "일봉 2일 비율"이 다른 종목 476개. 그러나 주봉 종가와 일봉 종가가 같은 2,049종목에서는 차이 0개. 즉 차이는 정의가 아니라 **주봉 종가 자체**가 일봉과 달라서 생긴다.
- 주봉 12-01 종가 ≠ 일봉 12-01 종가: 487종목(예: AP위성 9610 vs 9630). 11-27은 14종목.
- 원인은 조사하지 않았다(§9). 1W를 일봉으로 계산하는 A안은 이 불일치의 영향을 받지 않는다.

### 3.5 지수 일봉 행 (`evidence/index_prices_probe.txt`)

- 운영 일봉 DB 테이블: `['stock_meta', 'stock_prices']`. `index_prices` 없음.
- 코드에는 DDL과 저장 함수가 있다(`my_chart/db/daily.py:102-160`, SPEC-DAILY-INDEX-001). 현재 운영 DB는 그 코드 이전의 업데이트로 만들어진 것으로 보인다 — 추정. 다음 업데이트에서 채워지는지는 미검증.
- `stock_meta` 최신 `last_updated`: `2026-12-01T16:05:02.746149`, 일봉 최신 날짜 `2026-12-01`.

### 3.6 판단

- F12는 1W에 영향이 없으므로 1W 정의는 F12와 독립적으로 정할 수 있다(카드가 요구한 "원인부터 조사, 그 결과를 보고 정의" 순서의 결과).
- 월요일=1D는 저장 `CHG_1W`의 정의에서 직접 나온다(§3.3의 2회차 정정: 근거는 정의이며 139 동일 집합은 그 정의의 재구성일 뿐이다). 정의를 바꾸지 않으면 사라지지 않는다. 이것이 D1 권장 A의 근거다.

### 3.7 D1·D3b의 기존 테스트 비용 (`evidence/d1_test_impact.py`, `.txt`, 1회차 감사 D-9 대응)

- 방법: Python 테스트는 AST로 `assert` 문을, TypeScript 테스트는 정규식으로 `expect(` 줄을 훑어 키 `chg_1w|CHG_1W|Chg1w|price_change`를 언급하는 단언만 골랐다. 실행: `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -I .moai/specs/SPEC-DATA-FRESHNESS-001/evidence/d1_test_impact.py`(저장소 루트에서).
- Python: 키를 참조하는 테스트 파일 26개, 키를 언급하는 단언 8개.
  - `tests/test_consumer_dates.py:534` `assert chg_1w == pytest.approx(CHG_1W_ON_FULL)` — `stock_meta.chg_1w`가 주봉 정규 대표 바 값과 같다는 **값 단언**. `stock_meta.chg_1w`의 출처를 바꾸면(D3b=(ii)) 기대값이 바뀔 단언은 이것 1건이다.
  - `tests/test_consumer_dates.py:506` 픽스처 전제(두 판별값이 다름).
  - `backend/tests/test_sector_advanced.py:365,450,454,458` `hasattr(..., "price_change")` 구조 단언.
  - `tests/test_market_api.py:166` `"chg_1w" in kospi` 키 존재.
  - `tests/test_screen_service.py:114` `"chg_1w >= ?" in where` — 필터 SQL 문자열. 필터 열을 새 열로 바꾸면(D3b=(i)) 바뀔 단언이다.
  - `tests/test_market_breadth.py:90`은 픽스처 입력만 넣는다(단언 아님).
- TypeScript: 키를 참조하는 테스트 파일 22개, 단언 1개(`stockTableColumns.test.ts:22` `expect(inv.has('chg_1w')).toBe(true)`, 구조).
- 1회차 결론(아래 2회차 판독으로 정정): 필드 교체(D3b=(ii))는 값 단언 1건, 새 필드(D3b=(i))는 SQL 문자열 단언 1건을 바꾼다. 다만 (i)에서는 `stock_meta` 표를 직접 만드는 테스트(`tests/test_screen_codes_filter.py:34`, `tests/test_api.py:73`)에 새 열이 없어 깨질 수 있다 — **추정**, 실행 확인 안 함(3회차에서 관측으로 정정: 아래 3회차 판독). 위 수치는 "키를 언급하는 단언" 기준이며, 키를 언급하지 않고 계산 결과를 비교하는 단언(예: 골든 파일 비교)은 이 방법으로 잡히지 않는다(§9).
- **2회차 판독(감사 N-4 대응)**: `tests/test_consumer_dates.py:534`는 완료된 SPEC-SECTOR-GRID-001의 AC-SGR-006-A 가드다(파일 머리말 `:1-11`, 테스트 함수 `:474`). 이 가드는 `meta_service`가 주봉 기준일을 순진한 `MAX(Date)`(부분 주 행)가 아니라 정규 대표 바로 잡는지를 `chg_1w`의 값으로 판별한다.
  - 일봉 픽스처 `_build_daily_db_for_meta`(`:104-122`)는 종목마다 `DAILY_DATE` 한 행만 넣는다(`:50`, `:118`). D3b=(ii)로 `stock_meta.chg_1w`가 A안(t−5 세션)을 따르면 이 픽스처에는 t−5 세션이 없어 값이 결측(None)이 된다(REQ-011). 기대값을 결측으로 바꾸면 부분 주를 읽든 정규 대표 바를 읽든 같은 결측이 나오므로 가드가 판별력을 잃는다.
  - 가드의 의도를 지키려면 (ii)에서 두 가지가 바뀌어야 한다. ① 일봉 픽스처 함수가 시장 거래일 달력 날짜 6개 이상을 서로 다른 종가로 만들고, `:534`는 "`chg_1w`가 그 t−5 구간 값과 같고 주봉 두 판별값 어느 쪽과도 다르다"로 바뀐다. ② 주봉 기준일 판별은 다른 주봉 출처 열로 옮긴다. 주봉 픽스처 행 함수 `_row`(`:80`)는 `CHG_1M`을 두 날짜 모두 0.05로 넣으므로(`meta_service.py:339`가 `chg_1m`을 주봉에서 읽음), 날짜별로 다른 `CHG_1M`을 넣고 `stock_meta.chg_1m`을 단언해야 한다.
  - D3b=(i)는 `stock_meta.chg_1w`를 주봉 정규 대표 바 값으로 남기므로 AC-SGR-006-A 가드가 그대로 유효하다. 바뀌는 것은 `tests/test_screen_service.py:114`의 SQL 문자열 단언과, 아래 3회차 판독의 픽스처 함수 1개다. 스크린 SELECT는 `chg_1w`를 고르지 않으므로(`backend/services/screen_service.py:184-188`, 필터는 `:100-102`) `stock_meta` 표를 직접 만드는 테스트는 `chg_1w_min`을 쓸 때만 새 열이 필요하다.
  - 그래서 D3b 권장을 (ii)에서 (i)로 바꿨다(`plan.md` §G D3b).
- **3회차 판독(감사 N3-1 대응)**: (i)의 비용은 단언 1건이 아니라 두 파일이다.
  - `chg_1w_min`을 쓰는 테스트 파일은 `tests/test_screen_service.py`, `backend/tests/test_minervini_template.py`, `backend/tests/test_screen_patterns_limit.py` 세 개다(`grep -rln chg_1w_min tests backend/tests`). 마지막 파일은 요청 스키마 검증뿐이고 값이 `None`이다(`:49`). `tests/test_screen_codes_filter.py`, `tests/test_api.py`는 `chg_1w_min`을 쓰지 않는다.
  - `backend/tests/test_minervini_template.py`의 `test_existing_chg_filters_unchanged`(`:668-682`)는 `ScreenRequest(chg_1w_min=1.0)`으로 `screen_stocks`를 실제로 돌린다. 그 픽스처 `_create_full_meta_db`(`:72-196`)가 만드는 `stock_meta`에는 `chg_1w`만 있고 새 열이 없다.
  - 필터 열만 `chg_1w_t5`로 바꾼 흉내 실행(코드 변경 없이 프로세스 안에서 `_build_where` 결과만 치환, 임시 디렉터리 DB): 현재 코드 10건 반환, 흉내 경로는 `OperationalError no such column: chg_1w_t5`(`evidence/n3_1_option_i_fixture.txt`). 비-Minervini 경로는 이 예외를 다시 던진다(`screen_service.py:194-200`).
  - 따라서 (i)은 이 픽스처 함수에 새 열 하나를 더해야 한다(단언 변경 없음). 두 선택지의 비용을 나란히 놓은 표와 권장 재판단은 `plan.md` §G D3b에 있다(권장 (i) 유지).

## 4. F02 — 업데이트 뒤 옛 데이터

### 4.1 업데이트 파이프라인

- `backend/services/db_service.py`: `start_update`(26)가 진행 상태를 초기화하고 `_run_update`(64)를 돌린다. 순서: 주봉(0~20%) → `generate_rs_db`(20~40) → `price_daily_db`(40~75) → `rebuild_stock_meta`(75) → `phase="complete", progress=100.0, done=True, running=False`. 예외 시 `phase="error", progress=0.0, done=True, error=str(exc)`.
- `backend/routers/db.py`: `POST /db/update`(20-33), `GET /db/status` SSE(36-60)는 `UpdateProgress(phase, progress, current_stock, total, eta_seconds)`를 보내고 done 또는 error면 멈춘다. `/db/last-updated`(63~)는 `stock_meta`의 `MAX(last_updated)`와 일봉 `MAX(Date)`.
- `backend/schemas/db.py:8-15` `UpdateProgress`에는 `done`·`error`가 **없다**. 상태 저장소(`backend/services/progress_store.py`)에는 있다. 그래서 실패 문구가 브라우저에 오지 않는다.
- `frontend/src/hooks/useDbUpdate.ts`: `p.progress >= 100`이면 실행 종료로 보고 구독을 끊는다. 실패 프레임은 진행률 0이라 완료로도 실패로도 인식되지 않고, SSE `onerror`가 나면 `'DB status stream error'`를 표시한다.

### 4.2 프론트 캐시 계층

| 계층 | 위치 | 동작 |
|------|------|------|
| QueryCache | `frontend/src/contexts/DataLoadContext.tsx`(`refreshAll` 66-69, `useRefreshTick` 158-160, `useQuery` 227), TTL 1시간 `queryCache.ts:6` | `refreshAll()`이 캐시를 비우고 `refreshTick` 증가 |
| MarketContext | `frontend/src/contexts/MarketContext.tsx` TTL 1시간(7), `fetchAll` 40-88, `refresh` 99-101 | 시장·기간 변경 시 조회 |
| 탑재 시 1회 조회 | `MarketOverview.tsx:29-33`, `ChartGrid.tsx:100-112`, `StatusBar.tsx:11-15`, `ChartCell.tsx:213` | 다시 부르지 않음 |
| 기간 변경 시만 | `TreemapHeatmap.tsx:169-182` | — |
| 모듈 캐시 | `useStockMaster.ts:8,17` `cachedPromise` | 세션 동안 고정. 주석에 "향후 DbUpdateButton 연동(Q-6) 시 reset 분기 위치" |
| 적용 시만 | `ScreenContext.tsx` `applyFilters` | 재실행 없음 |
| 이미 연결 | `RRGChart.tsx:149-185`, `BumpChart.tsx:81-86`(`useRefreshTick`), `SectorAnalysis.tsx:100-110`(`refreshTick`→`refreshRanking`) | ⟳ 새로고침에 반응 |

- `DataStatusBar.tsx`의 ⟳ 버튼(35, 65, 102)이 `refreshAll`을 부른다. SectorAnalysis·BubbleChart·StockExplorer에 있다.
- 업데이트 완료 뒤 다시 조회하는 곳은 `DbUpdateButton.tsx:16-22`의 기준일 하나뿐이다.
- 백엔드: `backend/services/analysis_service.py:4,11,18` `TTLCache(maxsize=100, ttl=300)`.
- 탭은 모두 탑재된 채 CSS로 전환된다(`AppContent.tsx:65-93`). 상태 표시줄은 전역이다.

### 4.3 관측 증상과의 대응

- "Stage 2 수 새로고침 전 282·후 348": 이 수는 `MarketOverview.tsx:29-33`의 `fetchStageOverview()` 1회 조회에서 온다. MarketContext의 `refresh()`나 `refreshAll()`로는 바뀌지 않는다. 그래서 D5=B로는 이 증상이 남는다.
- "기준일이 11-27에 머묾": QueryCache 1시간 TTL 안이면 섹터·종목 탐색이 옛 응답을 보인다.

### 4.4 화면별 조회 함수 지도 (AC-DFR-003 계수의 근거, 1회차 감사 D-5 대응)

| 호출 지점 | 조회 함수 | 근거 |
|-----------|-----------|------|
| `MarketContext` | `fetchMarketOverview` + `fetchSectorRanking` | `MarketContext.tsx` `fetchAll` 40-56 |
| `TreemapHeatmap` | `fetchTreemap` | 169-182 |
| `SectorDetailPanel` | `fetchSectorDetail` | `useQuery` |
| `BubbleChart` | `fetchSectorBubble` / `fetchStockBubble` | 41-58 |
| `BumpChart` | `fetchSectorHistory` | 81-86 |
| `RRGChart` | `fetchRRGData` | 149-185 |
| `StockExplorer` | `fetchStageOverview` | `useQuery` 42 |
| `ChartGrid` | `fetchStageOverview` | 101 |
| `MarketOverview` | `fetchStageOverview` | 29-33 |
| `ChartCell` | `fetchChartData` | 213, 셀 키는 종목 코드(`ChartGrid.tsx:366,374`) |
| `StatusBar`, `DbUpdateButton` | `fetchLastUpdated` | `StatusBar.tsx:11-15`, `DbUpdateButton.tsx:16-22` |
| `ScreenContext` | `screenStocks` | 39 |
| `useStockMaster`(소비처 `StockSearchBox`) | `fetchStockMaster` | 모듈 캐시 8·17 |

- 같은 함수를 여러 곳이 부르므로(`fetchStageOverview` 3곳, `fetchLastUpdated` 2곳) "함수당 정확히 1회"는 성립할 수 없다. AC는 호출 지점별로 센다.
- 섹터 분석의 `refreshTick`→`refreshRanking` 다리(`SectorAnalysis.tsx:100-110`)는 `MarketContext.refresh()`를 부른다. 신호에 `refreshAll()`과 `MarketContext.refresh()`를 함께 이으면 시장 개요·섹터 순위가 두 번 조회된다. 기준일 따라잡기 경로(`SectorAnalysis.tsx:89-98`)도 같은 함수를 부른다.
- `refreshTick` 확산 범위: `DataLoadContext.tsx:32-33`(주석 "refreshTick 이 바뀌면 마운트된 모든 useQuery 가 재조회"), 357(의존성 배열), `BumpChart.tsx:83-86`, `RRGChart.tsx:151-185`. 그래서 M1의 신호를 `refreshTick`으로 내면 D5 결정 전에 자동 재조회가 생긴다(1회차 감사 D-3). M1은 이와 별개인 전용 신호를 만든다.

## 5. 테마 캐시

- `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx`: `CACHE_VERSION='v2'`(19), `CacheEntry{cache_version, saved_at, data}`(25-29), `readCache`(31, 97에서 호출)는 `saved_at`을 보지 않는다, `writeCache`가 `saved_at`을 쓴다(49), 툴바 202, `data-testid="theme-refresh-button"` 220.
- `frontend/src/api/themes.ts:44-69`: Snapshot·Quick 응답 모두 `metadata.collected_at`이 있다.
- REQ-NT3-015/016: `.moai/specs/SPEC-NAVER-THEME-003/spec.md:221,238`(TTL 없음, 수동 갱신). AC는 같은 디렉터리 `acceptance.md:742,781,835`.
- 툴바 시각 문구(`ThemeAnalysis.tsx:238-242`): `{data?.metadata && (<span …>{data.metadata.collected_at} | 테마 {data.metadata.theme_count}개 | {data.metadata.elapsed_sec}초</span>)}`. 수집 시각은 **이미 화면에 보인다**. 다만 원문 그대로라 `2026-…T…+00:00` 같은 UTC ISO 문자열이다. 생성: `backend/services/naver_theme_v2/service.py:136,152,199` `datetime.now(timezone.utc).isoformat()`.
- 캐시 읽기 경로(`ThemeAnalysis.tsx:96-108`): `readCache(mode)` → `setData(cached)`. 출처(캐시인지 네트워크인지) 표시가 없고 `saved_at`은 화면 상태로 넘어가지 않는다.
- 기존 테마 테스트는 툴바 시각 문구를 단언하지 않는다(`grep -rn "2026-05-06\|collected_at" frontend/src/components/ThemeAnalysis/__tests__/` → 픽스처 값 선언뿐). 문구 형식을 바꿔도 기존 테스트 수정이 필요 없다.
- 결론(1회차 감사 D-4로 정정): 초판의 "표시만 없다"는 틀렸다. 실제 차이는 ① 저장 시각(`saved_at`)이 안 보임 ② 캐시에서 왔는지 안 보임 ③ 수집 시각이 지역 시간이 아니라 UTC ISO 원문이라는 세 가지다. REQ-DFR-007은 이 세 가지만 다룬다. DB보다 오래됐는지의 판정은 REQ-DFR-008(D6)이다.
- 오래됨 비교에 쓰는 두 시각의 형식이 다르다(2회차 감사 N-2 대응). DB 마지막 업데이트 시각은 `stock_meta.last_updated`의 최댓값이고 `backend/services/meta_service.py:292` `datetime.datetime.now().isoformat()`으로 쓰여 **시간대 없는 서버 지역 시각**이다(운영 값 `2026-12-01T16:05:02.746149`, §3.5). 테마 수집 시각은 `+00:00`이 붙은 UTC다. 문자열로 비교하면 같은 날 KST 16:05 업데이트와 KST 17:00(UTC 08:00) 수집을 거꾸로 판정한다(`"…T16:05…" > "…T08:00…"`). 그래서 REQ-DFR-008은 시점 비교를 요구하고 AC-DFR-009 (d)가 이를 잡는다. 개발 서버가 `127.0.0.1`에 떠 브라우저와 같은 기기라는 전제에서 서버 지역 시각을 브라우저 지역 시각으로 읽는다.
- 테마 탭은 앱 시작 때 모든 탭과 함께 한 번 탑재되고 CSS로 숨겨진다(`frontend/src/AppContent.tsx:65-93`). 탭 진입 때 다시 탑재되지 않으므로, 오래됨을 탑재 시점에만 판정하면 업데이트 직후 옛 테마 데이터에 표시가 켜지지 않는다. REQ-DFR-008은 데이터 갱신 신호에 맞춰 DB 업데이트 시각을 다시 읽고 재판정하도록 요구하며, 이 재조회 1회가 AC-DFR-003의 `fetchLastUpdated` 계수에 들어간다.

## 6. 카드 t38과의 겹침

- t38 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t38`, 브랜치 `WT-stock-theme-tags`, 기준 `96fedf0`. SPEC 디렉터리 없음(관측 시점).
- 카드 내용: 종목 → 테마 태그. 저장·시점·표시 미정.
- 보고서상 `ChartCell.tsx`와 `naver_theme_v2/*`는 S9가 만진다. 겹칠 수 있는 파일 목록은 `plan.md` §F2.

## 7. 프로브 명령 (교훈 #10)

| 주장 | 프로브 |
|------|--------|
| 잔존 날짜 15개·19행 | `evidence/q.py`로 `select Date, count(*) n from stock_prices group by Date having n<=5` (원문 `evidence/f12_sparse_dates.txt`) |
| 잔존 날짜는 대표가 아님 | `python -I evidence/f12_grid_leak.py` |
| 정리 조건 19행 | `python -I evidence/f12_cleanup_criterion.py` |
| 조건별 변별력 | `python -I evidence/f12_criterion_ablation.py` (운영 DB 읽기 전용 + 메모리 합성 DB) |
| 원장 대조 | `python -I evidence/f12_registry_probe.py` |
| 1W 정의별 수(초판) | `python -I evidence/f01_1w_definitions.py` |
| A안 t−5 세션 월·화 | `python -I evidence/f01_1w_window_t5.py` |
| 1W 표면 전수 | `bash evidence/w1_surface_inventory.sh` (저장소 루트) |
| 기존 테스트 영향 | `python -I evidence/d1_test_impact.py` (저장소 루트) |
| `index_prices` 없음 | `python -I evidence/index_prices_probe.py` |
| `UpdateProgress` 필드 | `grep -n "class UpdateProgress" -A 8 backend/schemas/db.py` |
| 진행률 100 판정 | `grep -n "progress >= 100" frontend/src/hooks/useDbUpdate.ts` |
| Stage 2 1회 조회 | `grep -n "fetchStageOverview" frontend/src/components/MarketOverview/MarketOverview.tsx` |
| `refreshTick` 확산 | `grep -n "refreshTick" frontend/src/contexts/DataLoadContext.tsx frontend/src/components/SectorAnalysis/{SectorAnalysis,BumpChart,RRGChart}.tsx` |
| TTL 캐시 | `grep -rn "CACHE_TTL_MS\|TTLCache" frontend/src backend/services` |
| supersede 범위 | `grep -n "_supersede_same_iso_week_rows" -A 20 my_chart/db/weekly.py` |
| 테마 캐시·툴바 문구 | `grep -n "saved_at\|CACHE_VERSION\|collected_at" frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx frontend/src/api/themes.ts`, `sed -n 238,243p frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` |
| 미니 히트맵 1W | `grep -n "w1\|1W" frontend/src/components/MarketOverview/MiniHeatmap.tsx` |
| 섹터 버블 기간 수익률 | `grep -n "period_return\|period" frontend/src/components/SectorAnalysis/SectorBubbleChart.tsx` |
| 시장 폭 화면 노출 없음 | `grep -rn "ad_ratio\|advanc\|declin" frontend/src --include='*.ts' --include='*.tsx' \| grep -v __tests__` |
| 옛 섹터 버블 경로 | `grep -rn "compute_sector_bubble\b" --include='*.py' . \| grep -v .moai` |
| 원장 읽기 방식 | `grep -n "header=8" my_chart/registry.py` |
| 저장 `CHG_1W` 230 vs 재구성 139·244, 11-30 주봉 행 0 | `python -I evidence/n3_stored_chg1w.py` (운영 DB `mode=ro`) |
| 저장 `CHG_1W` 정의 | `sed -n 150,158p my_chart/price.py` |
| 희소 날짜만 있는 주의 격자·판정 | `python -I evidence/o1_sparse_only_week.py` (임시 합성 DB, 운영 DB 무접촉) |
| CG-1·CG-3 구현 | `sed -n 118,134p my_chart/analysis/weekly_grid.py` |
| AC-SGR-006-A 가드와 픽스처 | `sed -n 1,11p tests/test_consumer_dates.py`, `sed -n 45,122p tests/test_consumer_dates.py`, `sed -n 474,535p tests/test_consumer_dates.py` |
| `chg_1w`·`chg_1m` 출처, `last_updated` 형식 | `grep -n "chg_1w\|chg_1m\|isoformat" backend/services/meta_service.py` |
| 스크린 필터·SELECT | `sed -n 98,104p backend/services/screen_service.py`, `sed -n 184,188p backend/services/screen_service.py` |
| D3b=(i) 픽스처 영향(3회차) | `grep -rln chg_1w_min tests backend/tests`, `sed -n 72,100p backend/tests/test_minervini_template.py`, `sed -n 668,682p backend/tests/test_minervini_template.py`, `sed -n 192,200p backend/services/screen_service.py`, 흉내 실행 `evidence/n3_1_option_i_fixture.py`(출력 `.txt`) |
| 업데이트 시각 소비처(3회차) | `grep -n last_updated frontend/src/components/StatusBar/StatusBar.tsx`, `sed -n 63,77p backend/routers/db.py` |
| 탭 일괄 탑재 | `sed -n 65,93p frontend/src/AppContent.tsx` |
| Bump 타입 출처 | `sed -n 1,10p frontend/src/components/SectorAnalysis/BumpChart.tsx`, `sed -n 1,37p frontend/src/api/history.ts` |

## 8. 조사 중 정정한 사항

- 원장 프로브 첫 실행이 `IndexError`로 실패했다. 원장 머리글이 8행에 있어서였고 `header=8`로 고쳐 다시 실행했다(`evidence/f12_registry_probe.py`).
- `index_prices` 조회가 `no such table`로 실패했다. 버그가 아니라 사실(운영 일봉 DB에 테이블 없음)로 기록했다.
- 초안에서 정리 조건을 "원장에 없음"으로 잡으면 18행만 잡힌다는 것을 확인하고 데이터만 쓰는 조건 ①~④로 바꿨다.
- 1회차 감사(`plan-audit.md`, FAIL 0.68) 뒤 정정:
  - 1W 표면 목록에 미니 히트맵·섹터 버블이 빠져 있었다(§3.2, D-1).
  - A안 월요일 수치 791은 t−4 창이었다. t−5로 고정해 967로 다시 쟀다(§3.3, D-2).
  - 테마 수집 시각은 이미 원문으로 보이고 있었다(§5, D-4).
  - 원장 읽기 줄 번호 `registry.py:108` → `:48`, `sector_advanced.py` 596·615는 테스트 전용 옛 경로(§2.2, §3.1, D-13).
  - 정리 조건 ③은 ①④에서 따라 나와 변별력이 없다(§2.4, D-7).
- 2회차 감사(`plan-audit.md`, FAIL 0.84) 뒤 정정:
  - "저장 `CHG_1W`" 수치 139·244는 저장 값이 아니라 일봉 재구성이었다. 실제 저장 값은 12-01 ≥10% 230이고, 11-30 주봉 행은 DB에 남아 있지 않다(§3.3, N-3).
  - D3b=(ii)의 비용을 "단언 1건"으로 적었으나, 일봉 픽스처가 한 날짜뿐이라 A안에서 가드가 무력해진다. 픽스처 함수 두 개 변경이 함께 필요하며 권장을 (i)로 바꿨다(§3.7, N-4).
  - 테마 오래됨 비교의 두 시각 형식이 다르고(시간대 없는 지역 시각 대 UTC), 테마 탭이 숨은 채 탑재돼 있다는 점을 빠뜨렸다(§5, N-2).
  - Bump 응답 타입은 `frontend/src/types/`가 아니라 `frontend/src/api/history.ts`에 있다(N-1).
  - 정리 조건 ①의 "대표 날짜"가 CG-1 후보인지 격자 날짜인지 정하지 않았다(§2.4, O-1).
- 3회차 감사(`plan-audit.md`, FAIL 0.86 — 머스트패스 실패는 결정 게이트 하나) 뒤 정정:
  - D3b=(i)의 비용을 "SQL 문자열 단언 1건"으로 적었으나 `backend/tests/test_minervini_template.py`의 픽스처 함수도 바뀌어야 한다. 흉내 실행으로 관측했고 권장은 (i)을 유지하되 비용을 두 파일로 고쳤다(§3.7 3회차 판독, N3-1).
  - D5=C에서 테마 탭의 업데이트 시각 재조회가 허용되는지 정하지 않았다. 재조회 범위 밖의 메타데이터 읽기로 정했다(N3-2).
  - 테마 오래됨 비교에 쓰는 시각을 정하지 않았다. 수집 시각 `metadata.collected_at`으로 정했다(N3-3).
  - 같은 SELECT의 인용 범위가 `:183-188`과 `:184-188`로 갈렸다. `query = f"""` 줄(184)부터 `FROM stock_meta`(188)까지인 `:184-188`로 맞췄다(O3-1).
  - 소수 6자리 시간대 없는 업데이트 시각의 파싱과 파싱 실패 처리를 정하지 않았다(O3-2).

## 9. 미검증

- 네이버 주봉이 마지막 거래일을 그 주의 날짜로 쓰는지(데이터에서 추론).
- 2026-06-29 이전에 잔존 날짜가 없는 이유.
- 주봉·일봉 종가 불일치 487종목의 원인.
- B안(완성 주봉)의 운영 DB 수치(D1=A 확정으로 판단에 더는 필요 없음).
- D2=align의 기존 테스트 비용(D2=label 확정으로 판단에 더는 필요 없음).
- 다음 DB 업데이트가 `index_prices`를 채우는지.
- 스크린 재실행 때 차트 셀이 다시 탑재되는지(셀 키가 종목 코드라 재탑재되지 않을 것으로 추정), 재조회 폭주의 비용. D5-셀=(a)는 이 추정과 무관하게 셀 재조회를 신호에 명시적으로 잇는다(REQ-016).
- 카드 t38 병합 뒤의 `StockExplorer.tsx`·`StockTable.tsx` 실제 줄 위치와 충돌 모양(t38 plan §6의 `305fa9d` 기준 위치만 읽음, `plan.md` §F2).
- 숨은 하위 탭(`BubbleChart`·`RRGChart`·`BumpChart`)이 신호 시점에 조회하는지.
- D3b=(i)의 실제 구현(새 열 이름, `meta_service`의 표 생성·레거시 표 이전)에서 `backend/tests/test_minervini_template.py:469-520`과 `tests/test_meta_service.py`가 새 열과 어떻게 맞물리는지(필터 경로의 실패만 흉내 실행으로 관측). 키를 언급하지 않는 계산 결과 비교 단언(골든 파일 등)의 영향.
- 소수 6자리 시간대 없는 문자열을 브라우저 엔진마다 어떻게 읽는지(Node·jsdom의 V8만 관측 대상, Safari 등은 미관측. 그래서 REQ-008이 정규화를 요구한다).
- 월요일 하루뿐인 주봉 행의 저장 `CHG_1W`를 직접 관측하지 못했다(11-30 행이 이미 대체됨). "월요일 1W = 1D"는 정의에서 나온 결론이다. 다음 월요일 업데이트 직후 읽기 전용으로 다시 세면 직접 관측된다.
- 브라우저와 서버가 다른 시간대에 있는 경우의 오래됨 판정(이 SPEC은 같은 기기를 전제).
- 테스트·린트·타입 검사는 실행하지 않았다(코드 변경 없음).
- 닫힌 항목: 시장 폭이 화면에 1W라는 이름으로 보이는지 → 보이지 않음(§3.2).
