# SPEC-RS-READABILITY-001 research (t39, plan 단계 사전 확인)

작성: 2026-12-03, 워크트리 `t39`(브랜치 `WT-rs-readability`, main `eb55199`). 전부 읽기 전용 조사이며 코드·DB는 바꾸지 않았다.

## R1. 서버 응답에 이미 있는 RS 값

| 응답 | 필드 | 의미 | 증거 |
|---|---|---|---|
| `GET /api/chart/{code}?timeframe=daily` | `rs_line[]` (`{time,value}`) | RS Line = 종가 ÷ KOSPI 종가, 일봉 최대 504개 | `backend/services/chart_service.py:33-40` (`LIMIT 504`은 `:40`, 구버전 폴백 `:54`·`:67`, `RS_Line` 열은 `:36`), `:79` (최신순 행을 시간순으로 뒤집음), `:118-119` (`rs is not None`일 때만 `rs_line_series.append`), `backend/schemas/chart.py:58` (`rs_line: list[MAPoint] = []`) |
| `GET /api/chart/{code}?timeframe=weekly` | `rs_line[]` | 주봉 RS Line, 최대 200개(약 4년) | `chart_service.py:162-168` (`LIMIT 200`은 `:168`, 구버전 폴백 `:180`), `:190` (시간순으로 뒤집음), `:218-219` (`rs_w is not None`일 때만 append) |
| `POST /api/screen` | `stocks[].rs_12m` | RS 12개월 등급(0~100, 퍼센타일 등급) | `backend/schemas/screen.py:63`, `screen_service.py:189,237`. `rs_1m`은 이 응답에 없다 |
| `GET /api/stage/overview` | `data[].rs_12m`, `rs_1m`, `near_52w_high` | `rs_1m`은 주봉 `RS_1M_Rating`(0~100 등급)이지 RS **Line**의 1개월 변화율이 아니다 | `backend/schemas/stage.py:98-103`, `stage_service.py:188-194,368,413` |

실제 응답(읽기 전용 GET 3회, 사용자가 띄워 둔 서버 `localhost:8000`, 서버는 내가 띄우지 않음):

```
GET /api/chart/005930?timeframe=daily
  keys = [timeframe, candles, volume, ma, rs_line]
  candles 504 (2024-11-06 ~ 2026-12-01), rs_line 504
  rs_line 첫값 22.352 / 끝값 36.483 / 504개 중 최고 40.959 (380번째), 끝값은 최고가 아님
GET /api/chart/005930?timeframe=weekly
  candles 200 (2023-02-10 ~ 2026-12-01), rs_line 200, 최고 40.721(184번째), 끝값 36.502
GET /api/stage/overview  → 005930: rs_12m 92.08, rs_1m 40.4, near_52w_high false, chg_1m -0.31, chg_1w 5.41
```

결론: (1) RS Line 시계열은 서버가 이미 준다. (2) **RS Line의 1개월 변화율·RS 신고가 여부는 어느 응답에도 없다.** 가장 가까운 `rs_1m`은 등급이라 의미가 다르다(삼성전자 rs_1m 40.4는 "등급 40"이지 "RS Line +40%"가 아님 — 이름 혼동 위험을 SPEC에서 막아야 한다). (3) 일봉 504개가 이미 내려오므로 52주(약 252거래일) 계산에 추가 조회가 필요 없다.

## R2. AI가 차트 셀을 읽는 실제 경로

읽은 파일(수정 안 함): `~/.aside/u/0/skills/user/mychart/SKILL.md`, `~/.aside/u/0/skills/user/swing-scan/SKILL.md`, `.../swing-scan/references/judgment-rules.md`, `.../swing-scan/scripts/scan.py`.

- **모양**은 화면 캡처로 읽는다: mychart SKILL "차트 캡처" 절 — 전체 `page.screenshot()` 후 `.chart-cell-canvas-wrap` 좌표로 잘라 이미지로 판독. 차트는 canvas라 값은 API/DB로, 모양은 스크린샷으로 본다(SKILL "읽는 방법").
- **숫자**는 DB를 직접 읽는다: `scan.py:35` `select ... RS_Line ... from stock_prices where Name=? order by Date desc limit 260`, `scan.py:55` `rs1m=round((rs[-1]/rs[-22]-1)*100,1)`, `rs3m=...rs[-64]`, `rs_vs_max=round(rs[-1]/rsmax,3)`, `hi52`는 가격 최대 대비. 즉 AI는 이미 RS 1개월 변화·RS 신고가 근접도를 **자기가 DB에서 계산**한다.
- `judgment-rules.md:13`: "RS 1M 방향 … **DB 숫자만.** 9개월 일봉에서 최근 1주는 폭의 2%라 그림으로 안 보인다(그림 판독 RS 1M 7/12)". 장부 F04/I06은 이 계산을 앱 쪽에 요구하는 항목이다.
- SKILL의 "로컬 API" 표는 `GET /api/chart/{code}`를 "종목 차트 데이터"로 안내한다 → 앱이 숫자를 내려준다면 가장 자연스러운 위치는 이 응답(AI 스킬이 이미 아는 경로)이다.

결론: AI 판독용 숫자의 소비자는 (a) 화면 캡처를 보는 AI(셀 텍스트가 이미지에 찍혀야 함), (b) API를 읽는 AI(`/api/chart/{code}` 응답 필드). 두 경로 모두 현재는 RS 변화량을 제공하지 않아 AI가 DB를 따로 계산한다. 어느 경로까지 지원할지는 사용자 결정 후보(plan.md Q2).

## R3. 차트 셀의 RS Line 코드(`frontend/src/components/ChartGrid/ChartCell.tsx`, 540줄)

| 줄 | 내용 |
|---|---|
| 59 | `const [showRsLine, setShowRsLine] = useState(true)` — 기본 표시 |
| 195-201 | 캔들: `upColor '#ef5350'`, `downColor '#1565ef'` |
| 215-224 | 이평선: `lineWidth: 1`. 색은 `maColors.ts` (일봉 `ema10 #ff6b6b / ema20 #ffd166 / sma50 #06d6a0 / sma100 #118ab2 / sma150 #9ca3af / sma200 #e879f9`) |
| 226-234 | RS Line 시리즈: `color: 'rgba(108, 92, 231, 0.5)'`(보라, 투명도 0.5), `lineWidth: 2`, `priceScaleId: 'rs-line'`, `priceLineVisible/lastValueVisible/crosshairMarkerVisible: false` |
| 235-238 | `priceScale('rs-line')`: `scaleMargins {top 0.1, bottom 0.3}`, `visible: false` — **축 눈금이 숨겨져 값을 읽을 수 없다** |
| 243-267 | `fetchChartData` 후 `rs_line.setData(data.rs_line)` (`:265-267`) |
| 269-287 | `visibleBars = 200` — 일봉도 주봉도 200개. 일봉 200개 ≈ 9~10개월, 주봉 200개 ≈ 4년. 일봉 252(1년) 미만이라 52주 고점이 화면에 안 들어올 수 있다 |
| 315-320 | `showRsLine` 토글 → `applyOptions({visible})` |
| 439-446 | RS 버튼 (`chart-cell-rs-line-btn`, title "RS Line 표시/숨김") |
| 348-349, 376-381 | 머리글 `RS등급 {rs_12m}` — `rs_12m` 등급만 표시. RS 변화량은 없음 |

가독성 문제의 근거: RS 시리즈가 가격과 **같은 시간축·별도 숨은 가격축**에 자동 스케일로 겹쳐 그려지고(자동 스케일은 보이는 구간 200봉 전체의 최소~최대에 맞춤), 색이 `#e879f9`(sma200 분홍)·`#118ab2`(sma100)와 같은 계열이라 투명도 0.5에서는 구분이 어렵다. 최근 1개월은 200봉의 약 10%(21/200)라 선 끝부분의 기울기가 작게 보인다(장부 F04: 12건 중 7건 방향 정답).

**52주 고점 가로선은 이미 있는가?** 없다. 확인: `grep -n "createPriceLine\|high52\|52" ChartCell.tsx` 결과에 가로선 코드가 없고, `52`는 줄 번호 외 매치 없음. `near_52w_high`는 stage 응답에만 있고(`stage_service.py:188-194`) 차트 셀은 쓰지 않는다. 저장소의 `createPriceLine` 소스 사용은 `MarketOverview/BreadthChart.tsx:66,74,103,111`뿐이고(`PriceRangeOverlay.tsx`에는 `createPriceLine`·`setMarkers`가 없다), 시험 모의에는 `DataFreshnessApp.test.tsx:92`·`ThemeFreshness.test.tsx:62`·`BreadthChart.test.tsx:11,40`에만 보인다. ChartCell에서는 호출하지 않는다.

## R4. 기존 시험이 이 카드의 변경에 닿는 방식(요약 — 전수는 acceptance.md)

- `lightweight-charts` 모의에서 시리즈 객체가 `{setData, applyOptions}`뿐인 파일: `ChartCellGoose`, `ChartCellPriceBadge`, `ChartCellRsBadge`(각 `addLineSeries: vi.fn(() => ({ setData, applyOptions }))`). 새 코드가 `createPriceLine`/`setMarkers`를 **fetch 응답 이후(.then)**에서만 호출하면 이 시험은 fetch가 영원히 대기(`new Promise(() => {})`)라 영향 없음. 차트 생성 시점(effect 본문)에서 호출하면 깨진다.
- `DataFreshnessApp.test.tsx`, `ThemeFreshness.test.tsx`: `fetchChartData` 모의가 `{candles: [], volume: [], ma: {}}`로 **해결**된다 → `.then` 안의 새 코드가 `rs_line`·`rs_summary` 없음, `candles` 빈 배열을 견뎌야 한다.
- `tests/test_chart_service.py`, `tests/test_rs_line.py`, `tests/test_api.py`: `ChartResponse`를 직접 단언. 필드를 **추가**(기본값 있음)하면 기존 단언은 안 깨지나, `rs_line == []` 하위호환 시험(구버전 DB)은 새 필드도 같은 방식으로 견뎌야 한다.

## R5. 기존 시험 영향 전수 조사 (grep 원문)

조사일 2026-12-03, 워크트리 `t39`(HEAD `eb55199`), 읽기 전용. **시험은 실행하지 않았다** — 이 워크트리에는 `frontend/node_modules`와 `.venv`가 없어 tsc·vitest·pytest를 돌릴 수 없었다. 아래는 grep으로 본 정적 분석이며, "깨진다/안 깨진다"는 판정은 run 단계 첫 실행(AC-RSRD-015)에서 확정한다.

```
$ grep -rln "lightweight-charts" frontend/src --include='*.ts' --include='*.tsx'
frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx
frontend/src/components/MarketOverview/BreadthChart.tsx
frontend/src/components/MarketOverview/__tests__/BreadthChart.test.tsx
frontend/src/components/__tests__/AppContent.test.tsx
frontend/src/components/ChartGrid/ChartCell.tsx
frontend/src/components/ChartGrid/PriceRangeOverlay.tsx
frontend/src/components/ChartGrid/__tests__/ChartCellRsBadge.test.tsx
frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx
frontend/src/components/ChartGrid/__tests__/ChartGrid.integration.test.tsx
frontend/src/components/ChartGrid/__tests__/ChartCellGoose.test.tsx
frontend/src/components/ChartGrid/ChartGrid.tsx
frontend/src/__tests__/DataFreshnessApp.test.tsx
frontend/src/hooks/usePriceRangeMeasure.ts
```

참고(재확인 2026-12-03): 위 목록의 `AppContent.test.tsx`는 `lightweight-charts` 문자열이 `:55` 주석에만 있고(`vi.mock('lightweight-charts')` 없음) `ChartGrid`를 `:21`에서 통째로 모의한다. 모의가 `LineStyle`을 내보내는 파일은 `DataFreshnessApp.test.tsx:85`(전체 `Solid/Dotted/Dashed/...`)와 `ThemeFreshness.test.tsx:59`(`{ Solid: 0 }`뿐)이고, `ChartCellRsBadge/PriceBadge/Goose`의 모의는 `createChart`만 내보낸다 — 새 코드가 import 시점에 `LineStyle`을 읽으면 안 되는 근거(REQ-RSRD-015).

```
$ grep -rn "vi.mock(['\"]lightweight-charts" frontend/src
frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx:58:vi.mock('lightweight-charts', () => ({
frontend/src/components/MarketOverview/__tests__/BreadthChart.test.tsx:7:vi.mock('lightweight-charts', () => {
frontend/src/components/ChartGrid/__tests__/ChartCellRsBadge.test.tsx:8:vi.mock('lightweight-charts', () => ({
frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx:8:vi.mock('lightweight-charts', () => ({
frontend/src/components/ChartGrid/__tests__/ChartCellGoose.test.tsx:15:vi.mock('lightweight-charts', () => ({
frontend/src/__tests__/DataFreshnessApp.test.tsx:84:vi.mock('lightweight-charts', () => ({
```

```
$ grep -rn "vi.mock(.*api/chart" frontend/src
frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx:49:vi.mock('../../../api/chart', () => ({ fetchChartData: vi.fn().mockResolvedValue({ candles: [], volume: [], ma: {} }) }))
frontend/src/components/ChartGrid/__tests__/ChartCellRsBadge.test.tsx:20:vi.mock('../../../api/chart', () => ({
frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx:20:vi.mock('../../../api/chart', () => ({
frontend/src/components/ChartGrid/__tests__/ChartCellGoose.test.tsx:27:vi.mock('../../../api/chart', () => ({
frontend/src/__tests__/DataFreshnessApp.test.tsx:69:vi.mock('../api/chart', () => ({
```

```
$ grep -rn "fetchChartData" frontend/src --include='*.ts' --include='*.tsx'
frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx:49:vi.mock('../../../api/chart', () => ({ fetchChartData: vi.fn().mockResolvedValue({ candles: [], volume: [], ma: {} }) }))
frontend/src/components/ChartGrid/ChartCell.tsx:4:import { fetchChartData } from '../../api/chart'
frontend/src/components/ChartGrid/ChartCell.tsx:243:    fetchChartData(stock.code, timeframe)
frontend/src/components/ChartGrid/__tests__/ChartCellRsBadge.test.tsx:21:  fetchChartData: vi.fn(() => new Promise(() => {})), // never resolves in test
frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx:21:  fetchChartData: vi.fn(() => new Promise(() => {})), // never resolves in test
frontend/src/components/ChartGrid/__tests__/ChartCellGoose.test.tsx:28:  fetchChartData: vi.fn(() => new Promise(() => {})),
frontend/src/__tests__/DataFreshnessApp.test.tsx:70:  fetchChartData: (...a: unknown[]) => mockFetchChartData(...a),
frontend/src/api/chart.ts:4:export async function fetchChartData(code: string, timeframe: string = 'daily'): Promise<ChartResponse> {
```

```
$ grep -rn "vi.mock(.*ChartCell" frontend/src
frontend/src/components/ChartGrid/__tests__/ChartGrid.test.tsx:43:vi.mock('../ChartCell', () => ({
frontend/src/components/ChartGrid/__tests__/ChartGrid.perf.test.tsx:32:vi.mock('../ChartCell', () => ({
frontend/src/components/ChartGrid/__tests__/ChartGrid.integration.test.tsx:29:vi.mock('../ChartCell', () => ({
```

```
$ grep -rln "from '.*ChartCell'" frontend/src
frontend/src/components/ChartGrid/__tests__/ChartCellRsBadge.test.tsx
frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx
frontend/src/components/ChartGrid/__tests__/ChartCellGoose.test.tsx
frontend/src/components/ChartGrid/ChartGrid.tsx
```

```
$ grep -rn "setMarkers\|createPriceLine" frontend/src
frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx:62:      setData: vi.fn(), applyOptions: vi.fn(), createPriceLine: () => ({}), removePriceLine: vi.fn(),
frontend/src/components/MarketOverview/BreadthChart.tsx:66:    pctSeries.createPriceLine({
frontend/src/components/MarketOverview/BreadthChart.tsx:74:    pctSeries.createPriceLine({
frontend/src/components/MarketOverview/BreadthChart.tsx:103:    nhNlSeries.createPriceLine({
frontend/src/components/MarketOverview/BreadthChart.tsx:111:    nhNlSeries.createPriceLine({
frontend/src/components/MarketOverview/__tests__/BreadthChart.test.tsx:11:    createPriceLine: mockCreatePriceLine,
frontend/src/components/MarketOverview/__tests__/BreadthChart.test.tsx:40:      createPriceLine: mockCreatePriceLine,
frontend/src/__tests__/DataFreshnessApp.test.tsx:92:      createPriceLine: () => ({}),
```

```
$ grep -rn "ChartCell\|readFileSync" frontend/src/utils/__tests__/rsMetrics.test.ts frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx
frontend/src/utils/__tests__/rsMetrics.test.ts:10:import { readFileSync } from 'node:fs'
frontend/src/utils/__tests__/rsMetrics.test.ts:40:  const src = readFileSync(path, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:108:    const src = fs.readFileSync(typesPath, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:116:    const src = fs.readFileSync(typesPath, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:550:    const src = fs.readFileSync(typesPath, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:557:    const src = fs.readFileSync(typesPath, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:564:    const src = fs.readFileSync(typesPath, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:886:    const src = fs.readFileSync(componentPath, 'utf-8')
frontend/src/components/SectorAnalysis/__tests__/StockBubbleChart.test.tsx:897:    const src = fs.readFileSync(componentPath, 'utf-8')
```

```
$ grep -rn "ChartResponse" backend tests frontend/src --include='*.py' --include='*.ts' --include='*.tsx'
backend/routers/chart.py:10:from backend.schemas.chart import ChartResponse
backend/routers/chart.py:18:@router.get("/chart/{code}", response_model=ChartResponse)
backend/routers/chart.py:22:) -> ChartResponse:
backend/schemas/__init__.py:5:    ChartResponse,
backend/schemas/__init__.py:39:    "ChartResponse",
backend/schemas/chart.py:51:class ChartResponse(BaseModel):
backend/services/chart_service.py:8:from backend.schemas.chart import CandleBar, ChartResponse, MAOverlays, MAPoint, VolumeBar
backend/services/chart_service.py:11:def get_chart_data(code: str, daily_db_path: str) -> ChartResponse:
backend/services/chart_service.py:121:    return ChartResponse(
backend/services/chart_service.py:137:def get_weekly_chart_data(code: str, daily_db_path: str, weekly_db_path: str) -> ChartResponse:
backend/services/chart_service.py:221:    return ChartResponse(
tests/test_rs_line.py:313:        from backend.schemas.chart import ChartResponse, MAOverlays
tests/test_rs_line.py:315:        response = ChartResponse(
frontend/src/types/chart.ts:36:export interface ChartResponse {
frontend/src/components/ChartGrid/ChartCell.tsx:5:import type { ChartResponse } from '../../types/chart'
frontend/src/components/ChartGrid/ChartCell.tsx:244:      .then((data: ChartResponse) => {
frontend/src/api/chart.ts:2:import type { ChartResponse } from '../types/chart'
frontend/src/api/chart.ts:4:export async function fetchChartData(code: string, timeframe: string = 'daily'): Promise<ChartResponse> {
frontend/src/api/chart.ts:5:  const response = await client.get<ChartResponse>(
```

```
$ grep -rln "rs_line\|RS_Line" tests backend frontend/src --include='*.py' --include='*.ts' --include='*.tsx'
tests/test_market_breadth.py
tests/test_sector_history_consistency.py
tests/test_rs_line.py
tests/test_chart_service.py
tests/test_stage_classifier.py
tests/test_daily.py
tests/test_meta_service.py
tests/test_index_prices.py
tests/rsr_fixtures.py
tests/test_market_api.py
backend/tests/test_sector_detail_service.py
backend/tests/test_minervini_template.py
backend/tests/test_stage_service.py
backend/schemas/chart.py
backend/services/chart_service.py
frontend/src/types/chart.ts
frontend/src/components/ChartGrid/ChartCell.tsx
```

```
$ grep -c "rs_line" tests/test_chart_service.py tests/test_rs_line.py tests/test_api.py tests/test_index_prices.py
tests/test_chart_service.py:9
tests/test_rs_line.py:32
tests/test_api.py:0
tests/test_index_prices.py:2
```

```
$ grep -rln "chart_service" backend tests --include='*.py'
backend/routers/chart.py
backend/tests/test_codex_cli_runner.py
backend/services/__init__.py
tests/test_rs_line.py
tests/test_chart_service.py
tests/test_consumer_dates.py
```

```
$ grep -n "api/chart" tests/test_api.py
210:# /api/chart/{code} tests
216:        resp = client.get("/api/chart/005930")
224:        resp = client.get("/api/chart/005930")
233:        resp = client.get("/api/chart/005930")
239:        resp = client.get("/api/chart/999999")
243:        resp = client.get("/api/chart/999999")
```

```
$ grep -rn "rgba(108\|6c5ce7\|chart-cell-rs-line-btn\|rs-line" frontend/src frontend/e2e --include='*.ts' --include='*.tsx'
frontend/src/components/ChartGrid/ChartCell.tsx:226:    // RS Line 시리즈: 별도 가격 스케일(rs-line)에 표시
frontend/src/components/ChartGrid/ChartCell.tsx:228:      color: 'rgba(108, 92, 231, 0.5)',
frontend/src/components/ChartGrid/ChartCell.tsx:230:      priceScaleId: 'rs-line',
frontend/src/components/ChartGrid/ChartCell.tsx:235:    chart.priceScale('rs-line').applyOptions({
frontend/src/components/ChartGrid/ChartCell.tsx:439:          className={`chart-cell-rs-line-btn${showRsLine ? ' chart-cell-rs-line-btn--on' : ''}`}
```

## R6. 형제 SPEC과의 파일 겹침 근거 (읽기 전용, 2026-12-03)

읽은 곳: `../t40/.moai/specs/SPEC-SECTOR-EXPLORE-001/{spec,plan}.md`, `../t41/.moai/specs/SPEC-NEW-LISTING-GAP-001/{spec,plan}.md`, `../t42/.moai/specs/SPEC-WEAK-BASE-LISTS-001/{spec,plan}.md`. 세 SPEC은 각자의 worktree에만 있고 이 worktree(`t39`)에는 없다(미병합 초안이라 줄 번호는 읽은 시점 기준).

| 파일 | 형제 plan이 말한 것 | t39에 주는 뜻 |
|---|---|---|
| `ChartCell.tsx` | t40 `plan.md:46`("t39·t41과 충돌, 경계는 그리드 층 띠로 그린다"), `:158`(건드리지 않는 파일 목록에 `ChartCell.tsx`), `spec.md:169`("바꾸지 않는다"). t41 `plan.md:53-55`는 차트 셀 변경이 없는 (a)안을 권장 | 형제 plan 기준 `ChartCell.tsx`를 고치는 카드는 t39뿐 |
| `ChartGrid.tsx` | t40 `plan.md:61,146,164-165`가 "t39가 같은 파일을 고친다"고 가정(v0.1.x 시점). 2026-12-03 재확인: t40 `plan.md:66`(B2)·`:187`이 "`ChartGrid.tsx`를 고치는 형제 카드는 없다"로 정정, t41 `plan.md:26`·t42 `plan.md:121`도 "t39는 stage 파일과 `ChartGrid.tsx`를 고치지 않는다"로 정정 | **틀린 가정이었고 형제 plan이 정정됨** — t39는 `ChartGrid.tsx`를 고치지 않는다(새 값은 fetch 응답으로 `ChartCell`에 들어옴) |
| `global.css` | t40 `plan.md:146,167`: 새 클래스 묶음을 **파일 끝**에 `sector-explore-` 접두로 추가(기존 `.chart-grid-toolbar`·`.chart-grid-cells` 규칙은 바꾸지 않음). t41·t42는 목록에 올리지 않음 | 결정 확정 전에는 t39가 `:857-858` 인접(`.chart-cell-rs`)에 넣는 안이었으나, **2026-12-03 확정으로 t39도 파일 끝에 `/* SPEC-RS-READABILITY-001 */` 묶음을 추가만 한다**(`.chart-cell-rs-summary*` 선택자). 파일은 2958줄이고 마지막 바이트가 줄바꿈(`0a`)이며 마지막 줄은 `.def-tooltip {…}`다(`wc -l`, `tail -c 1`). 두 카드의 끝 묶음이 병합에서 같은 위치에 맞닿아 텍스트 충돌이 나면 양쪽 묶음을 모두 남긴다(선택자가 겹치지 않음) |
| `CHANGELOG.md` | t40 `plan.md:148,173`·t41 `plan.md:40`·t42 `plan.md:64`: sync 단계가 `[Unreleased]` 블록 끝에 항목만 추가 | 같은 규칙을 따른다: 추가만. `## [Unreleased]`는 `:8`, 다음 제목 `## [1.1.0]`은 `:638`(`grep -n '^## \['`) |
| `schemas/stage.py`, `stage_service.py`, `types/stage.ts`, `StockTable.tsx` | t40 `plan.md:142-144`, t41 `plan.md:76-79,110`, t42 `plan.md:50-51,56,61-62`가 t39를 충돌 후보(★)로 적음. t42 `plan.md:121`은 stage 파일 쪽은 정정했지만 "`StockTable.tsx`(RS 열)"에는 겹침이 남는다고 적었다 | **틀린 가정** — t39는 `StockTable.tsx`를 포함해 이 파일들을 하나도 고치지 않는다(acceptance.md §C). t42 `plan.md:61`의 "★ t39 (RS 열)"도 같은 이유로 무시해도 된다(`ls frontend/src/components/StockExplorer/StockTable.tsx`로 파일 존재는 확인함) |
| `ChartCell.tsx` (t40 쪽) | t40 `plan.md:51`: "카드 t39·t41과 충돌. 경계는 그리드 층 띠로 그린다. 바꿀 정당한 이유가 나오면 SPEC 개정 후 허용" — 수정 금지 파일 표에 있음 | t40은 `ChartCell.tsx`를 고치지 않는다. 웨이브 A에서 이 파일을 고치는 카드는 t39뿐 |
| `schemas/chart.py`, `chart_service.py`, `types/chart.ts` | 세 형제 plan 모두 목록에 없음 | 겹침 없음 |

## R7. 라이브러리 버전과 `scan.py`의 신고가 정의 (읽기 전용, 2026-12-03)

- `frontend/package.json:20`: `"lightweight-charts": "^4.2.0"` — v4 계열은 시리즈에 `setMarkers`가 있다(v5에서 마커 API가 바뀌므로 메이저 업그레이드가 생기면 REQ-RSRD-010을 다시 봐야 한다).
- `~/.aside/u/0/skills/user/swing-scan/scripts/scan.py`: 종목별로 `select ... RS_Line ... order by Date desc limit 260`을 읽고 오름차순으로 뒤집은 뒤 `if not all(rs[-64:]): continue`(최근 64행에 RS가 null이면 종목을 건너뜀), `rs1m=round((rs[-1]/rs[-22]-1)*100,1)`, `rs_vs_max=round(rs[-1]/rsmax,3)`(`rsmax=max(rs)`는 260행 전체), `rs_newhigh=rs[-1]>=rsmax*0.999`를 계산한다. 이 SPEC의 `rs_new_high_52w`는 250점·정확 비교라 `scan.py`와 다를 수 있다(spec.md §1.3 F8).

## R8. STRIP_KEYS 기준선 시험이 차트 응답을 건드리는가 (읽기 전용, 2026-12-03)

리더 요청의 "R7" 항목이다. 이 파일에 R7이 이미 있어(라이브러리 버전과 `scan.py` 신고가 정의, spec.md F7·F8이 인용) 새 절은 R8로 붙였다.

질문: 응답 키 기준선을 비교하는 기존 시험 `PBG_STRIP_KEYS`(`backend/tests/test_price_badges_api.py:46`)와 `TV_STRIP_KEYS`(`backend/tests/test_value_leaders_api.py:56`)에 새 키 `rs_summary`를 더해야 하는가. 이 시험들은 신규 필드를 기준선 비교에서 빼는 목록을 가지므로, 차트 응답이 비교 대상이면 새 키 줄이 필요하다.

시험은 실행하지 않았다(`.venv` 없음). 두 시험 파일과 그것이 부르는 캡처 스크립트의 요청 목록을 grep으로 읽었다.

```
$ grep -n -i "api/chart\|get_chart_data\|get_weekly_chart_data\|ChartResponse\|rs_summary\|chart_service" backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py
(출력 없음)  exit=1  (1 = 일치 없음)

$ grep -n -i "api/\|chart" scripts/spec_checks/capture_price_badges_baseline.py
5:``/api/stage/overview`` 3건(시장 all·kospi·kosdaq)을 호출해 응답 JSON 을 ``--out``
48:    return [(f"stage-overview-{m}.json", "GET", f"/api/stage/overview?market={m}", None)
(그 밖의 일치는 my_chart.* 모듈 경로 문자열뿐)

$ grep -n -i "api/\|chart" scripts/spec_checks/capture_value_leaders_baseline.py
50:                        f"/api/sectors/ranking?market={m}&period={p}", None))
52:        out.append((f"stage-overview-{m}.json", "GET", f"/api/stage/overview?market={m}", None))
53:    out.append(("screen-default.json", "POST", "/api/screen", {}))
(그 밖의 일치는 my_chart.* 모듈 경로 문자열뿐)

$ grep -rln "api/chart" scripts backend/tests tests
tests/test_api.py
```

두 시험의 기준선 비교(`test_existing_fields_unchanged`)는 `cap.run_requests(...)`가 돌려준 응답만 `manifest["status_codes"]`·저장된 JSON과 맞춘다. 요청 목록은 위 캡처 스크립트의 것이 전부다.

| 시험 | 기준선 요청 | `/api/chart` 포함? |
|---|---|---|
| `test_price_badges_api.py` (`PBG_STRIP_KEYS`) | `/api/stage/overview?market=all\|kospi\|kosdaq` 3건 | 아니오 |
| `test_value_leaders_api.py` (`TV_STRIP_KEYS`) | `/api/sectors/ranking` (시장·기간 조합), `/api/stage/overview` 3건, `POST /api/screen` 1건 | 아니오 |

결론: **키 줄이 필요 없다(no key line needed).** 새 필드 `rs_summary`는 `/api/chart/{code}` 응답에만 생기고, 두 기준선 시험은 그 경로를 요청하지 않는다. 저장소에서 `api/chart` 문자열을 요청으로 쓰는 시험은 `tests/test_api.py`(키 존재만 확인, acceptance.md §C 예외 행)뿐이다. 그래서 acceptance.md §C의 예외 행에 두 시험을 "아니오 — 키 줄 불필요"로 올렸다.

한계(Gaps): 두 시험을 실제로 돌려 보지는 않았다. 위 결론은 요청 목록의 정적 읽기이며, `fixed_paths` 등 `my_chart.*` 모듈 경로 문자열이 차트 서비스를 간접 호출하는지는 확인하지 않았다(캡처 스크립트는 FastAPI `TestClient`로 위 URL만 호출한다). 새 키가 어떤 기준선에 걸리면 run 단계 첫 실행에서 드러나며, 그 경우 §C 예외 행으로 올리고 SPEC을 갱신한다.
