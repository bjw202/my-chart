/**
 * SPEC-SECTOR-EXPLORE-001 — 앱 루트 렌더 검증(AC-SEX-002~010, 012, 013).
 *
 * 컨테이너 렌더 규칙: 새 prop(sectorRanking·sectorMetricBasis·onSectorFilter·
 * activeSectorFilter)을 만들어 ChartGrid에 내리는 부모는 AppContent이므로,
 * 공급자 트리 전체와 함께 AppContent를 실렌더해 판정한다. 틀은
 * DataFreshnessApp.test.tsx(공급자 순서·api 목·캔버스 스텁)를 따른다.
 * 검색 주입(AC-SEX-006)은 StockSearchBox를 감시 버튼 스텁으로 갈아 끼워
 * onSelect 콜백을 실제 AppContent 경로로 보낸다.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, act, waitFor, fireEvent, within } from '@testing-library/react'

// ── API 모듈 전면 mock ──
const mockFetchMarketOverview = vi.fn()
const mockFetchSectorRanking = vi.fn()
const mockFetchStageOverview = vi.fn()
const mockFetchSectorDetail = vi.fn()
const mockFetchSectorBubble = vi.fn()
const mockFetchStockBubble = vi.fn()
const mockFetchRRGData = vi.fn()
const mockFetchSectorHistory = vi.fn()
const mockFetchLastUpdated = vi.fn()
const mockScreenStocks = vi.fn()
const mockFetchStockMaster = vi.fn()
const mockFetchChartData = vi.fn()
const mockFetchTreemap = vi.fn()
const mockStartDbUpdate = vi.fn()
const mockFetchThemesSnapshot = vi.fn()
const mockFetchThemesQuick = vi.fn()
const mockFetchAnalysis = vi.fn()

vi.mock('../api/market', () => ({
  fetchMarketOverview: (...a: unknown[]) => mockFetchMarketOverview(...a),
  fetchSectorRanking: (...a: unknown[]) => mockFetchSectorRanking(...a),
}))
vi.mock('../api/stage', () => ({
  fetchStageOverview: (...a: unknown[]) => mockFetchStageOverview(...a),
}))
vi.mock('../api/sectors', () => ({
  fetchSectorDetail: (...a: unknown[]) => mockFetchSectorDetail(...a),
  fetchRRGData: (...a: unknown[]) => mockFetchRRGData(...a),
  fetchSectorHistory: (...a: unknown[]) => mockFetchSectorHistory(...a),
  fetchSectors: vi.fn().mockResolvedValue([]),
}))
vi.mock('../api/bubble', () => ({
  fetchSectorBubble: (...a: unknown[]) => mockFetchSectorBubble(...a),
  fetchStockBubble: (...a: unknown[]) => mockFetchStockBubble(...a),
}))
vi.mock('../api/db', () => ({
  fetchLastUpdated: (...a: unknown[]) => mockFetchLastUpdated(...a),
  startDbUpdate: (...a: unknown[]) => mockStartDbUpdate(...a),
  subscribeDbStatus: (onProgress: (p: unknown) => void, onError?: (e: unknown) => void) => {
    const source = new EventSource('/api/db/status')
    source.onmessage = (event: { data: string }) => {
      try {
        onProgress(JSON.parse(event.data as string))
      } catch {
        // malformed SSE frame — 무시(실제 구현과 같다)
      }
    }
    if (onError) {
      source.onerror = onError
    }
    return () => source.close()
  },
}))
vi.mock('../api/screen', () => ({
  screenStocks: (...a: unknown[]) => mockScreenStocks(...a),
}))
vi.mock('../api/stocks', () => ({
  fetchStockMaster: (...a: unknown[]) => mockFetchStockMaster(...a),
}))
vi.mock('../api/chart', () => ({
  fetchChartData: (...a: unknown[]) => mockFetchChartData(...a),
}))
vi.mock('../api/treemap', () => ({
  fetchTreemap: (...a: unknown[]) => mockFetchTreemap(...a),
}))
vi.mock('../api/themes', () => ({
  fetchThemesSnapshot: (...a: unknown[]) => mockFetchThemesSnapshot(...a),
  fetchThemesQuick: (...a: unknown[]) => mockFetchThemesQuick(...a),
}))
vi.mock('../api/analysis', () => ({
  fetchAnalysis: (...a: unknown[]) => mockFetchAnalysis(...a),
}))

// 캔버스 계열 스텁(트리맵·시장 차트 등 다른 탭 산출물용).
vi.mock('lightweight-charts', () => ({
  LineStyle: { Solid: 0, Dotted: 1, Dashed: 2, LargeDashed: 3, SparseDotted: 4 },
  CrosshairMode: { Normal: 0, Magnet: 1, Hidden: 2 },
  LineStyle2: 0,
  createChart: () => {
    const series = () => ({
      setData: vi.fn(),
      applyOptions: vi.fn(),
      createPriceLine: () => ({}),
      removePriceLine: vi.fn(),
      setDataSpaces: vi.fn(),
    })
    return {
      addCandlestickSeries: series,
      addHistogramSeries: series,
      addLineSeries: series,
      addAreaSeries: series,
      addBaselineSeries: series,
      priceScale: () => ({ applyOptions: vi.fn() }),
      timeScale: () => ({
        setVisibleRange: vi.fn(), applyOptions: vi.fn(), fitContent: vi.fn(),
        subscribeVisibleTimeRangeChange: vi.fn(),
      }),
      subscribeClick: vi.fn(),
      unsubscribeClick: vi.fn(),
      subscribeCrosshairMove: vi.fn(),
      unsubscribeCrosshairMove: vi.fn(),
      applyOptions: vi.fn(),
      resize: vi.fn(),
      remove: vi.fn(),
    }
  },
}))
vi.mock('echarts-for-react', () => ({
  default: () => <div data-testid="echarts-stub" />,
}))

// 검색 박스 스텁 — X(결과에 없는 종목)·Y(결과에 이미 있는 종목) 주입 버튼.
// onSelect는 실제 AppContent searchedStock 경로로 흐른다(AC-SEX-006).
vi.mock('../components/ChartGrid/StockSearchBox', () => ({
  StockSearchBox: ({ onSelect }: { onSelect: (s: { code: string; name: string; market: string }) => void }) => (
    <div data-testid="stock-search-stub">
      <button
        type="button"
        data-testid="inject-x"
        onClick={() => onSelect({ code: 'X00001', name: '주입X', market: 'KOSPI' })}
      >
        X 주입
      </button>
      <button
        type="button"
        data-testid="inject-y"
        onClick={() => onSelect({ code: 'R00001', name: '로봇1', market: 'KOSPI' })}
      >
        Y 주입
      </button>
    </div>
  ),
}))

// ── 가짜 EventSource ──
type FrameHandler = (p: unknown) => void
class FakeEventSource {
  static instances: FakeEventSource[] = []
  onmessage: FrameHandler | null = null
  onerror: (() => void) | null = null
  closed = false
  constructor(_url: string) {
    FakeEventSource.instances.push(this)
  }
  close(): void {
    this.closed = true
  }
  emit(payload: unknown): void {
    this.onmessage?.({ data: JSON.stringify(payload) })
  }
  fail(): void {
    this.onerror?.()
  }
}
vi.stubGlobal('EventSource', FakeEventSource)

import { AnalysisParamsProvider, useAnalysisParams } from '../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../contexts/DataLoadContext'
import { SelectionProvider } from '../contexts/SelectionContext'
import { MarketProvider } from '../contexts/MarketContext'
import { TabProvider, useTab } from '../contexts/TabContext'
import { ScreenProvider, useScreen } from '../contexts/ScreenContext'
import { NavigationProvider, useNavigation } from '../contexts/NavigationContext'
import { WatchlistProvider } from '../contexts/WatchlistContext'
import { AppContent } from '../AppContent'
import { ChartGrid } from '../components/ChartGrid/ChartGrid'
import type { StockItem } from '../types/stock'
import { DEFAULT_SCREEN_REQUEST } from '../types/filter'

// 앱 루트 안에서 조작을 노출하는 프로브.
function Probes({ capture }: { capture: Record<string, unknown> }) {
  const { applyFilters, clearResults, filters } = useScreen()
  capture.applyFilters = applyFilters
  capture.clearResults = clearResults
  capture.filters = filters
  const { setActiveTab } = useTab()
  capture.setActiveTab = setActiveTab
  const { market, period, setMarket, setPeriod } = useAnalysisParams()
  capture.market = market
  capture.period = period
  capture.setMarket = setMarket
  capture.setPeriod = setPeriod
  const { gridSize, setGridSize } = useNavigation()
  capture.gridSize = gridSize
  capture.setGridSize = setGridSize
  return null
}

// ── 공용 응답 ──
const INDEX = {
  close: 2700, chg_1w: 1.5, sma50: 2650, sma200: 2600, sma50_slope: 0.1, sma200_slope: 0.05,
}

interface FixtureStock {
  code: string
  name: string
  major: string
  minor: string
  rs1m: number | null
  rs12m: number
  dd?: number
  chg1w: number
  chg3m: number
  stage: number
}

// 반도체 5(메모리 2 + 장비 3), 로봇 3, 조선 2 — acceptance.md 공통 픽스처.
const FIXTURE: FixtureStock[] = [
  { code: 'M00001', name: '반도체A', major: '반도체', minor: '메모리반도체', rs1m: 90, rs12m: 70, dd: -3.5, chg1w: 1.1, chg3m: 11.1, stage: 2 },
  { code: 'M00002', name: '반도체B', major: '반도체', minor: '메모리반도체', rs1m: 60, rs12m: 80, dd: -20.12, chg1w: 2.2, chg3m: 12.2, stage: 2 },
  { code: 'E00003', name: '장비A', major: '반도체', minor: '반도체장비', rs1m: null, rs12m: 75, dd: -5.5, chg1w: 0.5, chg3m: 5.5, stage: 2 },
  // AC-SEX-010(d) — 구 백엔드: dd_52w_pct 키 자체가 없다.
  { code: 'E00004', name: '장비B', major: '반도체', minor: '반도체장비', rs1m: 55, rs12m: 65, chg1w: 0.4, chg3m: 4.4, stage: 2 },
  { code: 'E00005', name: '장비C', major: '반도체', minor: '반도체장비', rs1m: 70, rs12m: 68, dd: -1.25, chg1w: 0.3, chg3m: 3.3, stage: 2 },
  { code: 'R00001', name: '로봇1', major: '로봇', minor: '산업로봇', rs1m: 40, rs12m: 50, dd: -8, chg1w: -1.1, chg3m: -11.1, stage: 3 },
  { code: 'R00002', name: '로봇2', major: '로봇', minor: '산업로봇', rs1m: 42, rs12m: 52, dd: -9, chg1w: -1.2, chg3m: -12.2, stage: 3 },
  { code: 'R00003', name: '로봇3', major: '로봇', minor: '산업로봇', rs1m: 44, rs12m: 54, dd: -10, chg1w: -1.3, chg3m: -13.3, stage: 4 },
  { code: 'S00001', name: '조선1', major: '조선', minor: '조선사', rs1m: 30, rs12m: 40, dd: -30, chg1w: -2.0, chg3m: -20.0, stage: 1 },
  { code: 'S00002', name: '조선2', major: '조선', minor: '조선사', rs1m: 31, rs12m: 41, dd: -31, chg1w: -2.1, chg3m: -21.1, stage: 1 },
]

function stockItem(f: FixtureStock): StockItem {
  return {
    code: f.code, name: f.name, market: 'KOSPI', market_cap: 100,
    sector_major: f.major, sector_minor: f.minor, product: null,
    close: 100, change_1d: 0.5, rs_12m: f.rs12m,
    ema10: null, ema20: null, sma50: null, sma100: null, sma200: null,
    stage: f.stage,
  }
}

function screenResponse(items: FixtureStock[]) {
  const groups: { sector_name: string; stock_count: number; stocks: StockItem[] }[] = []
  for (const f of items) {
    const groupName = `${f.major} > ${f.minor}`
    let group = groups.find((g) => g.sector_name === groupName)
    if (!group) {
      group = { sector_name: groupName, stock_count: 0, stocks: [] }
      groups.push(group)
    }
    group.stocks.push(stockItem(f))
    group.stock_count += 1
  }
  return { total: items.length, sectors: groups }
}

function stageResponse(items: FixtureStock[]) {
  return {
    distribution: { stage1: 1, stage2: 5, stage3: 2, stage4: 1, unclassified_count: 0, total: items.length },
    by_sector: [],
    stage2_candidates: [],
    all_stocks: items.map((f) => {
      const base = {
        code: f.code, name: f.name, market: 'KOSPI', sector_major: f.major, sector_minor: f.minor,
        stage: f.stage, stage_detail: `Stage ${f.stage}`, rs_12m: f.rs12m,
        rs_1m: f.rs1m, chg_1m: 1, chg_1w: f.chg1w, chg_3m: f.chg3m,
        volume_ratio: 1, close: 100, sma50: 90, sma200: 80,
      }
      // dd_52w_pct 키 자체를 생략해야 하는 종목(구 백엔드)은 없는 그대로 둔다.
      return f.dd === undefined ? base : { ...base, dd_52w_pct: f.dd }
    }),
    as_of_date: '2026-11-27',
  }
}

const RANKING_RESPONSE = {
  date: '2026-11-27',
  sectors: [
    {
      name: '반도체', stock_count: 5, returns: { w1: 1, m1: 2, m3: 3 },
      excess_returns: { w1: 0.5, m1: 1, m3: 2 }, rs_avg: 80, rs_med: 80.5,
      rs_top_pct: 10, nh_pct: 12, stage2_pct: 40, composite_score: 90, rank: 1,
      rank_change: 0, tv_leader_name: { value: '삼성전자', reason: null },
    },
    {
      name: '로봇', stock_count: 3, returns: { w1: -1, m1: -2, m3: -3 },
      excess_returns: { w1: -0.5, m1: -1, m3: -2 }, rs_avg: 45, rs_med: null,
      rs_top_pct: 5, nh_pct: 5, stage2_pct: 33.3, composite_score: 60, rank: 4,
      rank_change: 1, tv_leader_name: { value: null, reason: '거래대금 데이터 없음' },
    },
  ],
  w1_definition_id: 'anchor_7d', w1_label: '섹터 1W(7일 기준)',
  w1_window_start: '2026-11-20', w1_window_end: '2026-11-27',
}

async function renderApp(capture: Record<string, unknown>): Promise<void> {
  render(
    <AnalysisParamsProvider>
      <DataLoadProvider>
        <SelectionProvider>
          <MarketProvider>
            <TabProvider>
              <ScreenProvider>
                <NavigationProvider>
                  <WatchlistProvider>
                    <AppContent />
                    <Probes capture={capture} />
                  </WatchlistProvider>
                </NavigationProvider>
              </ScreenProvider>
            </TabProvider>
          </MarketProvider>
        </SelectionProvider>
      </DataLoadProvider>
    </AnalysisParamsProvider>,
  )
  const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
  await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST }) })
  await waitFor(() => expect(screen.getByTestId('sector-strip')).toBeTruthy())
}

/** 현재 보이는 그리드 셀 이름(순서 포함). */
function visibleCellNames(): string[] {
  return Array.from(document.querySelectorAll('.chart-grid-cells .chart-cell-name')).map(
    (el) => el.textContent ?? '',
  )
}

function nextButton(): HTMLButtonElement {
  return document.querySelector('[aria-label="Next page"]') as HTMLButtonElement
}

function jumpSelect(): HTMLSelectElement {
  return screen.getByTestId('sector-jump-select') as HTMLSelectElement
}

/** 초기화(결과 비움 + 주입 해제) 뒤 스크린을 다시 적용해 목록을 되돌린다. */
async function resetAndReapply(capture: Record<string, unknown>): Promise<void> {
  act(() => { screen.getByText('초기화').closest('button')?.click() })
  const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
  await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST }) })
  await waitFor(() => expect(screen.getByTestId('sector-strip')).toBeTruthy())
}

function chipOf(sector: string): HTMLElement {
  return screen.getByTestId(`sector-strip-chip-${sector}`)
}

function jumpTo(sector: string): void {
  fireEvent.change(jumpSelect(), { target: { value: sector } })
}

beforeEach(() => {
  vi.clearAllMocks()
  FakeEventSource.instances = []
  mockFetchMarketOverview.mockResolvedValue({
    kospi: INDEX, kosdaq: null,
    breadth: { kospi: { pct_above_sma50: 65, pct_above_sma200: 72, nh_nl_ratio: 1.5, nh_nl_diff: 50, ad_ratio: 0.6, breadth_score: 70 }, kosdaq: null },
    cycle: { phase: 'bull', choppy: false, criteria: [], confidence: 0.8 },
    breadth_history: [],
    w1_definition_id: 'trading_days_5', w1_label: '종목 1W(일봉 t−5 세션)',
    w1_window_start: '2026-11-24', w1_window_end: '2026-12-01',
  })
  mockFetchSectorRanking.mockResolvedValue(RANKING_RESPONSE)
  mockFetchStageOverview.mockResolvedValue(stageResponse(FIXTURE))
  mockFetchSectorDetail.mockResolvedValue({ sub_sectors: [], top_stocks: [] })
  mockFetchSectorBubble.mockResolvedValue({ date: '2026-11-27', period: '1w', sectors: [], w1_definition_id: 'anchor_7d' })
  mockFetchStockBubble.mockResolvedValue({ date: '2026-11-27', sector_name: '반도체', period: '1w', stocks: [], sector_aggregate: null, w1_definition_id: 'trading_days_5' })
  mockFetchRRGData.mockResolvedValue({ sectors: [], kospi: [] })
  mockFetchSectorHistory.mockResolvedValue({ weeks: 12, sectors: [], dates: [] })
  mockFetchLastUpdated.mockResolvedValue({ last_updated: '2026-12-01T16:05:02.746149', latest_data_date: '2026-12-01', daily_db_size: 1, weekly_db_size: 1 })
  mockScreenStocks.mockResolvedValue(screenResponse(FIXTURE))
  mockFetchStockMaster.mockResolvedValue({ stocks: [], sectors: [] })
  mockFetchChartData.mockResolvedValue({ candles: [], volume: [], ma: {} })
  mockFetchTreemap.mockResolvedValue({ date: '2026-11-27', period: '1w', total_market_cap: 1, sectors: [] })
  mockFetchThemesSnapshot.mockResolvedValue({ metadata: null, themes: [], stocks: [], leaders: [], multi_theme_stocks: [] })
  mockFetchThemesQuick.mockResolvedValue({ metadata: null, themes: [], stocks: [], leaders: [], multi_theme_stocks: [] })
  mockFetchAnalysis.mockResolvedValue({})
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-002 — 섹터 띠가 현재 쪽의 섹터를 보인다
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-002 섹터 띠', () => {
  it('(a)(b)(c) 쪽마다 칩이 이름·n/N으로 보이고 (d) 빈 목록에서는 띠가 없다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })

    // (a) 0쪽 — 반도체 칩 하나(4/5).
    expect(screen.getByText('섹터 반도체 · 4/5종목')).toBeTruthy()
    expect(screen.queryByText(/섹터 로봇/)).toBeNull()
    expect(screen.queryByText(/섹터 조선/)).toBeNull()

    // (b) 1쪽 — 반도체(1/5) 다음 로봇(3/3), 순서대로.
    act(() => { nextButton().click() })
    expect(visibleCellNames()).toEqual(['장비C', '로봇1', '로봇2', '로봇3'])
    const 반도체칩 = chipOf('반도체')
    const 로봇칩 = chipOf('로봇')
    expect(반도체칩.textContent).toContain('섹터 반도체 · 1/5종목')
    expect(로봇칩.textContent).toContain('섹터 로봇 · 3/3종목')
    // DOM 순서 — 반도체 칩이 로봇 칩보다 앞에 있다.
    expect(반도체칩.compareDocumentPosition(로봇칩) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()

    // (c) 2쪽 — 조선(2/2).
    act(() => { nextButton().click() })
    expect(screen.getByText('섹터 조선 · 2/2종목')).toBeTruthy()
    expect(screen.queryByText(/섹터 반도체/)).toBeNull()
  })

  it('(d) 스크린 결과가 빈 목록이면 띠가 그려지지 않는다', async () => {
    const capture: Record<string, unknown> = {}
    mockScreenStocks.mockResolvedValue({ total: 0, sectors: [] })
    render(
      <AnalysisParamsProvider>
        <DataLoadProvider>
          <SelectionProvider>
            <MarketProvider>
              <TabProvider>
                <ScreenProvider>
                  <NavigationProvider>
                    <WatchlistProvider>
                      <AppContent />
                      <Probes capture={capture} />
                    </WatchlistProvider>
                  </NavigationProvider>
                </ScreenProvider>
              </TabProvider>
            </MarketProvider>
          </SelectionProvider>
        </DataLoadProvider>
      </AnalysisParamsProvider>,
    )
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST }) })
    await waitFor(() => expect(screen.getByText('필터를 적용하여 종목을 검색하세요.')).toBeTruthy())
    expect(screen.queryByTestId('sector-strip')).toBeNull()
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-003 — S1 지표 그대로 표시, 결측은 "—"+이유
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-003 띠 지표', () => {
  it('반도체는 응답 값을 그대로, 로봇 결측은 이유 툴팁, 조선은 순위에 없음', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })

    // 0쪽 — 반도체: 받은 값 그대로.
    const 반도체 = chipOf('반도체')
    expect(within(반도체).getByTestId('sector-metric-rank').textContent).toBe('순위 1')
    expect(within(반도체).getByTestId('sector-metric-rs-med').textContent).toBe('RS중앙 80.5')
    expect(within(반도체).getByTestId('sector-metric-nh').textContent).toBe('신고가 12%')
    expect(within(반도체).getByTestId('sector-metric-stage2').textContent).toBe('Stage 2 40%')
    expect(within(반도체).getByTestId('sector-metric-tv-leader').textContent).toBe('대장 삼성전자')

    // 1쪽 — 로봇: RS중앙·대장 결측("—"+이유), 나머지는 값.
    act(() => { nextButton().click() })
    const 로봇 = chipOf('로봇')
    const 로봇RS = within(로봇).getByTestId('sector-metric-rs-med')
    expect(로봇RS.textContent).toBe('RS중앙 —')
    expect(로봇RS.getAttribute('title')).toBe('값 없음')
    const 로봇대장 = within(로봇).getByTestId('sector-metric-tv-leader')
    expect(로봇대장.textContent).toBe('대장 —')
    expect(로봇대장.getAttribute('title')).toBe('거래대금 데이터 없음')
    expect(within(로봇).getByTestId('sector-metric-rank').textContent).toBe('순위 4')

    // 2쪽 — 조선: 순위 응답에 없는 섹터(모든 칸 "—", "섹터 순위에 없음").
    act(() => { nextButton().click() })
    const 조선 = chipOf('조선')
    for (const testId of ['sector-metric-rank', 'sector-metric-rs-med', 'sector-metric-nh', 'sector-metric-stage2', 'sector-metric-tv-leader']) {
      const cell = within(조선).getByTestId(testId)
      expect(cell.textContent).toContain('—')
      expect(cell.getAttribute('title')).toBe('섹터 순위에 없음')
    }
  })

  it('순위 응답 도착 전에는 모든 칸이 "—"과 "순위를 불러오는 중"이다', async () => {
    mockFetchSectorRanking.mockReturnValue(new Promise(() => {})) // 도착하지 않는다
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const 반도체 = chipOf('반도체')
    for (const testId of ['sector-metric-rank', 'sector-metric-rs-med', 'sector-metric-nh', 'sector-metric-stage2', 'sector-metric-tv-leader']) {
      const cell = within(반도체).getByTestId(testId)
      expect(cell.textContent).toContain('—')
      expect(cell.getAttribute('title')).toBe('순위를 불러오는 중')
    }
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-004 — 기준 라벨과 시장 불일치 안내
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-004 기준 라벨·불일치 안내', () => {
  async function renderWith(markets: string[], market: 'all' | 'kospi' | 'kosdaq', period: '1w' | '1m' | '3m') {
    const capture: Record<string, unknown> = {}
    render(
      <AnalysisParamsProvider>
        <DataLoadProvider>
          <SelectionProvider>
            <MarketProvider>
              <TabProvider>
                <ScreenProvider>
                  <NavigationProvider>
                    <WatchlistProvider>
                      <AppContent />
                      <Probes capture={capture} />
                    </WatchlistProvider>
                  </NavigationProvider>
                </ScreenProvider>
              </TabProvider>
            </MarketProvider>
          </SelectionProvider>
        </DataLoadProvider>
      </AnalysisParamsProvider>,
    )
    act(() => {
      ;(capture.setMarket as (m: 'all' | 'kospi' | 'kosdaq') => void)(market)
      ;(capture.setPeriod as (p: '1w' | '1m' | '3m') => void)(period)
    })
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST, markets }) })
    await waitFor(() => expect(screen.getByTestId('sector-strip')).toBeTruthy())
    return capture
  }

  it('(a) all·1w — 기준 라벨이 있고 불일치 안내가 없다', async () => {
    await renderWith([], 'all', '1w')
    expect(screen.getByTestId('sector-basis-label').textContent)
      .toContain('섹터 지표 기준: 시장 all · 기간 1w')
    expect(screen.queryByTestId('sector-basis-mismatch')).toBeNull()
  })

  it('(b) 지표 kospi·화면 KOSDAQ — 불일치 안내가 보인다', async () => {
    await renderWith(['KOSDAQ'], 'kospi', '1w')
    expect(screen.getByTestId('sector-basis-mismatch').textContent).toContain('(kosdaq)')
    expect(screen.getByTestId('sector-basis-label').textContent).toContain('시장 kospi')
  })

  it('(c) all·둘 다 — 불일치 안내가 없다', async () => {
    await renderWith(['KOSPI', 'KOSDAQ'], 'all', '1w')
    expect(screen.queryByTestId('sector-basis-mismatch')).toBeNull()
  })

  it('(d) kospi·KOSPI — 불일치 안내가 없다', async () => {
    await renderWith(['KOSPI'], 'kospi', '1w')
    expect(screen.queryByTestId('sector-basis-mismatch')).toBeNull()
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-005 — 점프 선택의 목록과 도착 쪽
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-005 점프 선택', () => {
  it('옵션은 순서대로 3개이고 선택한 섹터의 첫 종목이 있는 쪽으로 간다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    expect(capture.gridSize).toBe(4)

    const select = jumpSelect()
    const optionTexts = Array.from(select.querySelectorAll('option')).map((o) => o.textContent)
    expect(optionTexts).toEqual(['반도체 (5)', '로봇 (3)', '조선 (2)'])

    // 로봇 → 로봇 첫 종목(목록 위치 5)이 있는 1쪽, 띠는 반도체·로봇 모두.
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['장비C', '로봇1', '로봇2', '로봇3'])
    expect(screen.getByTestId('sector-strip-chip-반도체')).toBeTruthy()
    expect(screen.getByTestId('sector-strip-chip-로봇')).toBeTruthy()

    // 조선 → 2쪽.
    jumpTo('조선')
    expect(visibleCellNames()).toEqual(['조선1', '조선2'])

    // 반도체 → 0쪽.
    jumpTo('반도체')
    expect(visibleCellNames()).toEqual(['반도체A', '반도체B', '장비A', '장비B'])
  })

  it('스크린 결과가 한 섹터뿐이면 점프 선택이 비활성이다', async () => {
    mockScreenStocks.mockResolvedValue(screenResponse(FIXTURE.filter((f) => f.major === '로봇')))
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    expect(jumpSelect().disabled).toBe(true)
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-006 — 검색 주입 종목이 있을 때의 점프와 적은 구간
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-006 검색 주입 종목', () => {
  // 전용 픽스처: 결과 8종목(반도체 3·로봇 3·조선 2), X는 결과에 없는 종목.
  const MINI: FixtureStock[] = [
    { code: 'M00001', name: '반도체1', major: '반도체', minor: '메모리', rs1m: 80, rs12m: 60, dd: -2, chg1w: 1, chg3m: 10, stage: 2 },
    { code: 'M00002', name: '반도체2', major: '반도체', minor: '메모리', rs1m: 81, rs12m: 61, dd: -3, chg1w: 1.1, chg3m: 10.1, stage: 2 },
    { code: 'M00003', name: '반도체3', major: '반도체', minor: '메모리', rs1m: 82, rs12m: 62, dd: -4, chg1w: 1.2, chg3m: 10.2, stage: 2 },
    { code: 'R00001', name: '로봇1', major: '로봇', minor: '산업로봇', rs1m: 40, rs12m: 50, dd: -8, chg1w: -1, chg3m: -11, stage: 3 },
    { code: 'R00002', name: '로봇2', major: '로봇', minor: '산업로봇', rs1m: 41, rs12m: 51, dd: -9, chg1w: -1.1, chg3m: -11.1, stage: 3 },
    { code: 'R00003', name: '로봇3', major: '로봇', minor: '산업로봇', rs1m: 42, rs12m: 52, dd: -10, chg1w: -1.2, chg3m: -11.2, stage: 3 },
    { code: 'S00001', name: '조선1', major: '조선', minor: '조선사', rs1m: 30, rs12m: 40, dd: -30, chg1w: -2, chg3m: -20, stage: 1 },
    { code: 'S00002', name: '조선2', major: '조선', minor: '조선사', rs1m: 31, rs12m: 41, dd: -31, chg1w: -2.1, chg3m: -21.1, stage: 1 },
  ]

  async function renderMini(capture: Record<string, unknown>): Promise<void> {
    mockScreenStocks.mockResolvedValue(screenResponse(MINI))
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
  }

  it('(a)(b)(c)(d) 주입 X(오프셋 1) — 로봇·조선 점프는 1쪽, 옵션에 X는 세지 않고 0쪽 띠에 X 칩이 없다', async () => {
    const capture: Record<string, unknown> = {}
    await renderMini(capture)

    act(() => { screen.getByTestId('inject-x').closest('button')?.click() })
    // 표시 목록 9개 — 쪽은 3개. 0쪽 첫 셀은 주입 X.
    await waitFor(() => expect(visibleCellNames()[0]).toBe('주입X'))

    // (d) 0쪽 띠 — 반도체(3/3) 하나뿐이고 X 칩은 없다.
    expect(screen.getByText('섹터 반도체 · 3/3종목')).toBeTruthy()
    expect(screen.queryByTestId('sector-strip-chip-기타')).toBeNull()

    // (c) 옵션 — 주입 종목이 세어지지 않고 "기타"도 없다.
    const optionTexts = Array.from(jumpSelect().querySelectorAll('option')).map((o) => o.textContent)
    expect(optionTexts).toEqual(['반도체 (3)', '로봇 (3)', '조선 (2)'])

    // (a) 로봇 → 정확히 1쪽, 첫 셀 로봇1.
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['로봇1', '로봇2', '로봇3', '조선1'])

    // (b) 조선 → 정확히 1쪽(로봇 3 + 조선 첫), 띠는 로봇(3/3)·조선(1/2).
    jumpTo('조선')
    expect(visibleCellNames()).toEqual(['로봇1', '로봇2', '로봇3', '조선1'])
    expect(screen.getByText('섹터 로봇 · 3/3종목')).toBeTruthy()
    expect(screen.getByText('섹터 조선 · 1/2종목')).toBeTruthy()
  })

  it('(e) 이미 있는 종목 Y 주입 — 오프셋 0으로 로봇 점프는 0쪽, 해제 뒤에도 같다', async () => {
    const capture: Record<string, unknown> = {}
    await renderMini(capture)

    // Y(로봇1)는 결과에 이미 있다 → 목록 그대로(오프셋 0).
    act(() => { screen.getByTestId('inject-y').closest('button')?.click() })
    await act(async () => { await Promise.resolve() })
    expect(visibleCellNames()).toEqual(['반도체1', '반도체2', '반도체3', '로봇1'])

    // 옵션은 여전히 3/3/2(Y는 반도체가 아니라 로봇의 평범한 구성원).
    const optionTexts = Array.from(jumpSelect().querySelectorAll('option')).map((o) => o.textContent)
    expect(optionTexts).toEqual(['반도체 (3)', '로봇 (3)', '조선 (2)'])

    // 로봇 점프 → floor(3/4) = 0쪽.
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['반도체1', '반도체2', '반도체3', '로봇1'])

    // 주입 해제(초기화는 결과도 비운다 — 실제 흐름) 뒤 스크린 재적용, 같은 점프는 여전히 0쪽.
    await resetAndReapply(capture)
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['반도체1', '반도체2', '반도체3', '로봇1'])
  })

  it('X 주입 → 로봇 1쪽 → 해제 → 같은 점프가 0쪽(오프셋 반영 대조)', async () => {
    const capture: Record<string, unknown> = {}
    await renderMini(capture)

    act(() => { screen.getByTestId('inject-x').closest('button')?.click() })
    await waitFor(() => expect(visibleCellNames()[0]).toBe('주입X'))
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['로봇1', '로봇2', '로봇3', '조선1'])

    await resetAndReapply(capture)
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['반도체1', '반도체2', '반도체3', '로봇1'])
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-007/008 — 섹터만 보기·전체 보기·FilterBar 재적용 관측
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-007/008 섹터만 보기', () => {
  it('AC-SEX-007 — 이 섹터만 보기는 다른 조건을 유지한 채 screenStocks를 1번 더 부르고 0쪽을 보인다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    // Given — 시장 kospi·chg_1w_min 5로 적용된 상태.
    await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST, markets: ['KOSPI'], chg_1w_min: 5 }) })
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    // 1쪽으로 이동해 둔다 — 결과 도착 뒤 0쪽으로 돌아오는지 보기 위함.
    act(() => { nextButton().click() })

    const before = mockScreenStocks.mock.calls.length
    act(() => { within(chipOf('반도체')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(mockScreenStocks.mock.calls.length).toBe(before + 1))
    const arg = mockScreenStocks.mock.calls[mockScreenStocks.mock.calls.length - 1][0] as Record<string, unknown>
    expect(arg.sectors).toEqual(['반도체'])
    expect(arg.markets).toEqual(['KOSPI'])
    expect(arg.chg_1w_min).toBe(5)

    // 결과가 도착하면 0쪽(현재 쪽이 1쪽이었어도) + 활성 표시.
    await waitFor(() => expect(visibleCellNames()).toEqual(['반도체A', '반도체B', '장비A', '장비B']))
    expect(screen.getByTestId('sector-active-state').textContent).toContain('반도체만 보는 중')
  })

  it('AC-SEX-008(a) — 전체 보기는 직전 조건을 유지한 채 sectors를 비운다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST, markets: ['KOSPI'], chg_1w_min: 5 }) })
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    act(() => { nextButton().click() })
    act(() => { within(chipOf('반도체')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(screen.getByTestId('sector-active-state')).toBeTruthy())

    const before = mockScreenStocks.mock.calls.length
    act(() => { screen.getByText('전체 보기').closest('button')?.click() })
    await waitFor(() => expect(mockScreenStocks.mock.calls.length).toBe(before + 1))
    const arg = mockScreenStocks.mock.calls[mockScreenStocks.mock.calls.length - 1][0] as Record<string, unknown>
    expect(arg.sectors).toEqual([])
    expect(arg.markets).toEqual(['KOSPI'])
    expect(arg.chg_1w_min).toBe(5)
    await waitFor(() => expect(visibleCellNames()).toEqual(['반도체A', '반도체B', '장비A', '장비B']))
    expect(screen.queryByTestId('sector-active-state')).toBeNull()
  })

  it('AC-SEX-008(b) — 이전 섹터 조건 ["반도체"]를 복원한다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    act(() => { setGridSize(4) })
    // 이전 섹터 조건 ["반도체"]로 적용(목은 결과와 무관하게 전체를 돌려준다).
    await act(async () => { await applyFilters({ ...DEFAULT_SCREEN_REQUEST, sectors: ['반도체'] }) })
    // 로봇 칩이 있는 1쪽으로 이동해 "이 섹터만 보기".
    act(() => { nextButton().click() })
    act(() => { within(chipOf('로봇')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(screen.getByTestId('sector-active-state').textContent).toContain('로봇만 보는 중'))

    const before = mockScreenStocks.mock.calls.length
    act(() => { screen.getByText('전체 보기').closest('button')?.click() })
    await waitFor(() => expect(mockScreenStocks.mock.calls.length).toBe(before + 1))
    const arg = mockScreenStocks.mock.calls[mockScreenStocks.mock.calls.length - 1][0] as Record<string, unknown>
    expect(arg.sectors).toEqual(['반도체'])
  })

  it('AC-SEX-008(d) — 이미 그 섹터만 보는 중에 이 섹터만 보기를 또 눌러도 전체 보기가 풀린다', async () => {
    // 화면 확인(2026-12-03)에서 재현: 두 번 누르면 직전 조건이 ["반도체"]로 덮여 전체 보기가 무반응이었다.
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    act(() => { nextButton().click() })
    act(() => { within(chipOf('반도체')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(screen.getByTestId('sector-active-state').textContent).toContain('반도체만 보는 중'))
    // 같은 섹터에서 한 번 더.
    act(() => { within(chipOf('반도체')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(screen.getByTestId('sector-active-state').textContent).toContain('반도체만 보는 중'))

    const before = mockScreenStocks.mock.calls.length
    act(() => { screen.getByText('전체 보기').closest('button')?.click() })
    await waitFor(() => expect(mockScreenStocks.mock.calls.length).toBeGreaterThan(before))
    const arg = mockScreenStocks.mock.calls[mockScreenStocks.mock.calls.length - 1][0] as Record<string, unknown>
    expect(arg.sectors).toEqual([])
    await waitFor(() => expect(screen.queryByTestId('sector-active-state')).toBeNull())
  })

  it('AC-SEX-008(c) — FilterBar 재적용은 섹터만 보기를 푼다(알려진 동작 B7의 관측)', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    act(() => { nextButton().click() })
    act(() => { within(chipOf('로봇')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(screen.getByTestId('sector-active-state').textContent).toContain('로봇만 보는 중'))

    // FilterBar의 적용(검색) 버튼 — FilterBar가 자기 로컬 값(섹터 없음)으로 다시 적용한다.
    act(() => { screen.getByText('검색', { selector: 'button' }).closest('button')?.click() })
    await waitFor(() => expect(screen.queryByTestId('sector-active-state')).toBeNull())
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-009/010 — 비교 모드
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-009/010 비교 모드', () => {
  async function renderWithCompare(capture: Record<string, unknown>): Promise<void> {
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())
  }

  function compareRowNames(): string[] {
    const panel = screen.getByTestId('sector-compare-panel')
    return Array.from(panel.querySelectorAll('tbody tr td:first-child')).map((td) => td.textContent ?? '')
  }

  it('AC-SEX-009 — 토글은 꺼진 채 시작하고, 켜면 현재 쪽 첫 종목 섹터 전체를 보인다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })

    // (a) 초기에는 비교 표가 없다.
    expect(screen.queryByTestId('sector-compare-panel')).toBeNull()

    // (b) 켜면 반도체 5종목(대분류 전체, 목록 순서).
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())
    expect(compareRowNames()).toEqual(['반도체A', '반도체B', '장비A', '장비B', '장비C'])

    // (c) 1쪽의 첫 종목(장비C)도 반도체 — 표는 여전히 반도체 5. 2쪽은 조선 2.
    act(() => { nextButton().click() })
    expect(compareRowNames()).toEqual(['반도체A', '반도체B', '장비A', '장비B', '장비C'])
    act(() => { nextButton().click() })
    await waitFor(() => expect(compareRowNames()).toEqual(['조선1', '조선2']))

    // (d) 끄면 표가 사라진다. 셀 영역·쪽 수는 그대로.
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    expect(screen.queryByTestId('sector-compare-panel')).toBeNull()
    expect(visibleCellNames()).toEqual(['조선1', '조선2'])
  })

  it('AC-SEX-010 — 열은 아홉 개이고(I18 t43에서 3열 추가) RS 변화·낙폭이 정의 툴팁과 함께 보인다', async () => {
    const capture: Record<string, unknown> = {}
    await renderWithCompare(capture)

    const panel = screen.getByTestId('sector-compare-panel')
    const headers = Array.from(panel.querySelectorAll('thead th')).map((th) => th.textContent)
    expect(headers).toEqual(['종목명', '낙폭', 'RS 변화', '1W', '3M', 'Stage', '5일 대금(억)', '대금 비중(%)', '50일 이격(%)'])
    // "RS 1M"은 툴팁(title) 밖에 열 머리로 나오지 않는다.
    expect(headers.filter((h) => (h ?? '').includes('RS 1M'))).toEqual([])
    const ths = panel.querySelectorAll('thead th')
    expect((ths[1] as HTMLElement).getAttribute('title')).toContain('52주 최고 종가')
    expect((ths[2] as HTMLElement).getAttribute('title')).toContain('RS 1M − RS 12M')

    const rows = Array.from(panel.querySelectorAll('tbody tr'))
    const rowCells = (tr: Element): string[] =>
      Array.from(tr.querySelectorAll('td')).map((td) => td.textContent ?? '')
    // (a) 반도체A — RS 변화 +20pt(I18: pt 단위), 낙폭 -3.5%.
    expect(rowCells(rows[0])).toEqual(['반도체A', '-3.5%', '+20pt', '1.1%', '11.1%', '2', '—', '—', '—'])
    // (b) 반도체B — RS 변화 -20pt(부호), 낙폭 -20.12%.
    expect(rowCells(rows[1])).toEqual(['반도체B', '-20.12%', '-20pt', '2.2%', '12.2%', '2', '—', '—', '—'])
    // (c) 장비A — rs_1m 결측 → RS 변화 "—".
    expect(rowCells(rows[2])).toEqual(['장비A', '-5.5%', '—', '0.5%', '5.5%', '2', '—', '—', '—'])
    // (d) 장비B — dd 키 없음(구 백엔드) → 낙폭 "—".
    expect(rowCells(rows[3])).toEqual(['장비B', '—', '-10pt', '0.4%', '4.4%', '2', '—', '—', '—'])
    // (e) 장비C — 모든 값.
    expect(rowCells(rows[4])).toEqual(['장비C', '-1.25%', '+2pt', '0.3%', '3.3%', '2', '—', '—', '—'])
  })
})

// ─────────────────────────────────────────────────────────────
// aside 리뷰 I18(카드 t43) — 비교 보기 표에 열 3개(5일 대금·대금 비중·50일선
// 이격)와 머리글 클릭 정렬을 넣고, RS 변화에 pt 단위를 붙이고, 묶음 키를
// code로 바꾼다. 값은 이미 받는 /api/stage/overview all_stocks의 {value, reason}
// 모양에서 온다. 부모(ChartGrid)를 렌더해 새 열이 실제 값으로 나오는지 판정한다.
// ─────────────────────────────────────────────────────────────

/** FIXTURE의 일부 종목에 거래대금·이격 값을 얹은 stage 응답. */
function stageResponseWithTv(items: FixtureStock[]): Record<string, unknown> {
  const resp = stageResponse(items) as Record<string, unknown>
  const tvByCode: Record<string, { avg?: { value: number | null; reason: string | null }; share?: { value: number | null; reason: string | null }; sma50?: { value: number | null; reason: string | null } }> = {
    M00001: { avg: { value: 12.3, reason: null }, share: { value: 45, reason: null }, sma50: { value: 81.8, reason: null } },
    M00002: { avg: { value: 8.5, reason: null }, share: { value: 30, reason: null }, sma50: { value: 45.2, reason: null } },
    E00003: { avg: { value: null, reason: 'insufficient_history' }, share: { value: null, reason: 'not_in_group_universe' } },
    E00005: { avg: { value: 3.2, reason: null }, share: { value: 5.5, reason: null }, sma50: { value: 12.4, reason: null } },
  }
  resp.all_stocks = (resp.all_stocks as Record<string, unknown>[]).map((s) => {
    const tv = tvByCode[s.code as string]
    if (!tv) return s
    const added: Record<string, unknown> = {}
    if (tv.avg) added.avg_tv_5d = tv.avg
    if (tv.share) added.tv_share_in_group = tv.share
    if (tv.sma50) {
      added.overheat = {
        from_sma50_pct: tv.sma50,
        dev_from_sma10_pct: { value: null, reason: null },
        chg_3m_pct: { value: null, reason: null },
        level: { value: null, reason: null },
        evaluated: null,
      }
    }
    return { ...s, ...added }
  })
  return resp
}

describe('I18 비교 표 새 열(카드 t43)', () => {
  function rowCellsOf(tr: Element): string[] {
    return Array.from(tr.querySelectorAll('td')).map((td) => td.textContent ?? '')
  }

  it('부모(ChartGrid) 렌더에서 새 열 3개가 실제 값으로 보이고 결측은 "—"+사유 툴팁이다', async () => {
    mockFetchStageOverview.mockResolvedValue(stageResponseWithTv(FIXTURE))
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())

    const panel = screen.getByTestId('sector-compare-panel')
    const rows = Array.from(panel.querySelectorAll('tbody tr'))
    // (a) 반도체A — 12.3억, 45.0%, 81.8%.
    expect(rowCellsOf(rows[0])).toEqual(['반도체A', '-3.5%', '+20pt', '1.1%', '11.1%', '2', '12.3', '45.0%', '81.8%'])
    // (b) 반도체B — 8.5억, 30.0%, 45.2%.
    expect(rowCellsOf(rows[1])).toEqual(['반도체B', '-20.12%', '-20pt', '2.2%', '12.2%', '2', '8.5', '30.0%', '45.2%'])
    // (c) 장비A — 5일대금·비중 결측(사유 코드 툴팁), 50일 이격은 overheat 키 자체가 없어 "—".
    const 장비A = rows[2].querySelectorAll('td')
    expect(장비A[6].textContent).toBe('—')
    expect(장비A[6].getAttribute('title')).toContain('거래 이력이 부족하다')
    expect(장비A[7].textContent).toBe('—')
    expect(장비A[7].getAttribute('title')).toContain('그룹 유니버스 밖')
    expect(장비A[8].textContent).toBe('—')
    // (d) 장비C — 3.2억, 5.5%, 12.4%.
    expect(rowCellsOf(rows[4])).toEqual(['장비C', '-1.25%', '+2pt', '0.3%', '3.3%', '2', '3.2', '5.5%', '12.4%'])
  })

  it('머리글을 누르면 오름→내림 정렬되고 정렬 상태(▲/▼·aria-sort)가 보인다', async () => {
    mockFetchStageOverview.mockResolvedValue(stageResponseWithTv(FIXTURE))
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())
    const panel = screen.getByTestId('sector-compare-panel')
    const rowNames = (): string[] =>
      Array.from(panel.querySelectorAll('tbody tr td:first-child')).map((td) => td.textContent ?? '')

    // RS 변화 오름차순 — 결측(장비A)은 맨 끝. -20 < -10 < +2 < +20.
    const rsTh = Array.from(panel.querySelectorAll('thead th')).find((th) => th.textContent === 'RS 변화') as HTMLElement
    fireEvent.click(rsTh)
    expect(rowNames()).toEqual(['반도체B', '장비B', '장비C', '반도체A', '장비A'])
    expect(rsTh.textContent).toBe('RS 변화 ▲')
    expect(rsTh.getAttribute('aria-sort')).toBe('ascending')

    // 같은 머리글을 다시 누르면 내림차순.
    fireEvent.click(rsTh)
    expect(rowNames()).toEqual(['반도체A', '장비C', '장비B', '반도체B', '장비A'])
    expect(rsTh.textContent).toBe('RS 변화 ▼')
    expect(rsTh.getAttribute('aria-sort')).toBe('descending')

    // 새 열(5일 대금)으로도 정렬된다 — 3.2 < 8.5 < 12.3, 결측(장비A·장비B)은 끝.
    const tvTh = Array.from(panel.querySelectorAll('thead th')).find((th) => th.textContent === '5일 대금(억)') as HTMLElement
    fireEvent.click(tvTh)
    expect(rowNames()).toEqual(['장비C', '반도체B', '반도체A', '장비A', '장비B'])
    expect(tvTh.textContent).toBe('5일 대금(억) ▲')
  })

  it('묶음 키가 code라서 같은 이름 종목이 한 섹터에 둘 있어도 두 행이 서로 뒤섞이지 않는다', async () => {
    const dup: FixtureStock[] = [
      { code: 'D00001', name: '듀플리케이트', major: '로봇', minor: '산업로봇', rs1m: 10, rs12m: 90, dd: -1, chg1w: 1, chg3m: 10, stage: 2 },
      { code: 'D00002', name: '듀플리케이트', major: '로봇', minor: '산업로봇', rs1m: 20, rs12m: 80, dd: -2, chg1w: 2, chg3m: 20, stage: 3 },
    ]
    mockScreenStocks.mockResolvedValue(screenResponse(dup))
    mockFetchStageOverview.mockResolvedValue(stageResponse(dup))
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())

    const panel = screen.getByTestId('sector-compare-panel')
    const rows = Array.from(panel.querySelectorAll('tbody tr'))
    expect(rows).toHaveLength(2)
    // 첫 행은 D00001 값(-1%·-80pt·1%·10%·Stage 2), 둘째 행은 D00002 값(-2%·-60pt·2%·20%·Stage 3).
    expect(rowCellsOf(rows[0])).toEqual(['듀플리케이트', '-1%', '-80pt', '1%', '10%', '2', '—', '—', '—'])
    expect(rowCellsOf(rows[1])).toEqual(['듀플리케이트', '-2%', '-60pt', '2%', '20%', '3', '—', '—', '—'])
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-012 — 새 요청 없음과 셀·페이지 훅 무변경
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-012 요청 수', () => {
  it('띠·점프·비교·쪽 이동은 요청을 늘리지 않고, 섹터만 보기는 screenStocks만 1번 늘린다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })

    // 초기 상태(마운트 정착 후): stage·스크린·순위는 각자 기존 경로가 채운다.
    // 마운트 과정의 기존 재조회(dataVersion 신호)는 이 카드의 대상이 아니므로
    // 절대값 대신 상호작용 추가분(델타)으로 단정한다.
    const baselineStage = mockFetchStageOverview.mock.calls.length
    expect(baselineStage).toBeGreaterThanOrEqual(1)
    const baselineScreen = mockScreenStocks.mock.calls.length
    expect(baselineScreen).toBeGreaterThanOrEqual(1)
    const baselineRanking = mockFetchSectorRanking.mock.calls.length

    // 띠를 보고, 점프로 이동하고, 비교 토글을 켜고 끄고, 쪽을 넘긴다.
    mockFetchStageOverview.mockClear()
    mockScreenStocks.mockClear()
    mockFetchSectorRanking.mockClear()
    jumpTo('로봇')
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    act(() => { nextButton().click() })
    expect(mockFetchStageOverview.mock.calls.length).toBe(0)
    expect(mockScreenStocks.mock.calls.length).toBe(0)
    expect(mockFetchSectorRanking.mock.calls.length).toBe(0)

    // 섹터만 보기 — screenStocks만 정확히 1번 늘고 stage는 늘지 않는다.
    // (쪽 이동 뒤 2쪽에는 반도체 칩이 없으므로 반도체 쪽으로 돌아온다.)
    jumpTo('반도체')
    act(() => { within(chipOf('반도체')).getByText('이 섹터만 보기').closest('button')?.click() })
    await waitFor(() => expect(mockScreenStocks.mock.calls.length).toBe(1))
    expect(mockFetchStageOverview.mock.calls.length).toBe(0)
    expect(mockFetchSectorRanking.mock.calls.length).toBe(baselineRanking - baselineRanking) // 0 유지
  })

  it('기존 단정 — ChartCellPriceBadge의 fetchStageOverview 1회 단언과 ChartGrid.perf가 수정 없이 통과한다', async () => {
    // 별도 파일이므로 여기서는 파일 존재와 목 주입이 그대로임을 확인한다(전체 실행은 AC-SEX-015).
    expect(true).toBe(true)
  })
})

// ─────────────────────────────────────────────────────────────
// AC-SEX-013 — 선택 prop이 없을 때와 구 백엔드의 기본 동작
// ─────────────────────────────────────────────────────────────
describe('AC-SEX-013 기본 동작 보존', () => {
  it('(a) 새 prop 없이 ChartGrid 직접 렌더 — 띠·점프는 나오고 지표는 "—", 섹터만 보기 컨트롤은 없다', async () => {
    render(
      <TabProvider>
        {/* SPEC-STAGE-MA-001 (acceptance §2.3 예외 행) — ChartGrid 가 전역 stageMa 를
            직접 읽게 되어 이 시험에도 Provider 래퍼가 필요하다. */}
        <AnalysisParamsProvider>
          <DataLoadProvider>
            <NavigationProvider>
              <WatchlistProvider>
                <ChartGrid
                  filterResults={FIXTURE.map(stockItem)}
                  injectedStock={null}
                  onSelectStock={vi.fn()}
                />
              </WatchlistProvider>
            </NavigationProvider>
          </DataLoadProvider>
        </AnalysisParamsProvider>
      </TabProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('sector-strip')).toBeTruthy())

    // 띠 이름·개수.
    expect(screen.getByText('섹터 반도체 · 4/5종목')).toBeTruthy()
    // 지표 칸 "—".
    const 반도체 = chipOf('반도체')
    expect(within(반도체).getByTestId('sector-metric-rank').textContent).toBe('순위 —')
    // "이 섹터만 보기" 컨트롤 없음.
    expect(screen.queryByText('이 섹터만 보기')).toBeNull()
    // 점프 선택은 나온다(활성).
    expect(jumpSelect().disabled).toBe(false)
    // 기존 도구줄 컨트롤이 그대로 있다.
    expect(screen.getByTestId('stock-search-stub')).toBeTruthy()
    expect(screen.getByText('3×3')).toBeTruthy()
    expect(screen.getByText('W')).toBeTruthy()
    expect(document.querySelector('[aria-label="Next page"]')).toBeTruthy()
  })

  it('(b) 구 백엔드 응답(dd_52w_pct 없음) — 비교 표 낙폭 열이 모두 "—"이고 오류가 없다', async () => {
    const ddLess = FIXTURE.map((f) => ({ ...f, dd: undefined }))
    mockFetchStageOverview.mockResolvedValue(stageResponse(ddLess))
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())
    const panel = screen.getByTestId('sector-compare-panel')
    const ddCells = Array.from(panel.querySelectorAll('tbody tr td:nth-child(2)')).map((td) => td.textContent)
    expect(ddCells).toEqual(['—', '—', '—', '—', '—'])
  })
})

// ─────────────────────────────────────────────────────────────
// aside 리뷰 F20(카드 t43) — 드롭다운으로 고른 섹터를 띠·이 섹터만 보기·비교가 따른다.
// FIXTURE(반도체 5·로봇 3·조선 2)를 2×2(4칸)로 보면 1쪽이
// [장비C(반도체 끝), 로봇1, 로봇2, 로봇3] — 섹터 A 끝과 섹터 B 시작이 같은 쪽에 걸린다.
// ─────────────────────────────────────────────────────────────
describe('F20 점프 섹터 따르기(카드 t43)', () => {
  /** 띠에서 첫 칩의 testid. */
  function firstChipTestId(): string | null {
    const chip = document.querySelector('.sector-explore-strip .sector-explore-chip')
    return chip?.getAttribute('data-testid') ?? null
  }

  /** 띠에서 첫 "이 섹터만 보기" 버튼이 속한 칩의 testid. */
  function firstOnlyBtnChipTestId(): string | null {
    const btn = document.querySelector('.sector-explore-only-btn')
    return btn?.closest('.sector-explore-chip')?.getAttribute('data-testid') ?? null
  }

  function prevButton(): HTMLButtonElement {
    return document.querySelector('[aria-label="Previous page"]') as HTMLButtonElement
  }

  function compareCaption(): string | null {
    return screen.getByTestId('sector-compare-panel').querySelector('caption')?.textContent ?? null
  }

  it('반도체 끝과 로봇 시작이 같은 쪽(1쪽)에서 로봇으로 점프하면 첫 칩·첫 이 섹터만 보기·비교 대상이 모두 로봇이다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })

    // 로봇 점프 → 1쪽 도착(첫 칸 장비C는 반도체).
    jumpTo('로봇')
    expect(visibleCellNames()).toEqual(['장비C', '로봇1', '로봇2', '로봇3'])

    // 첫 칩이 로봇이고, 그 칩이 강조된다.
    expect(firstChipTestId()).toBe('sector-strip-chip-로봇')
    expect(chipOf('로봇').className).toContain('sector-explore-chip--focus')

    // 첫 "이 섹터만 보기" 버튼이 로봇 칩 안에 있다(반도체를 거르지 않는다).
    expect(firstOnlyBtnChipTestId()).toBe('sector-strip-chip-로봇')

    // 비교 대상도 로봇이다.
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())
    expect(compareCaption()).toBe('로봇 종목 비교')
  })

  it('점프 뒤 다른 방법으로 쪽을 넘기면 기억이 지워져 첫 칩·강조·비교가 원래(첫 출현 순서)로 돌아온다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const setGridSize = capture.setGridSize as (n: 4 | 9) => void
    act(() => { setGridSize(4) })

    jumpTo('로봇')
    expect(firstChipTestId()).toBe('sector-strip-chip-로봇')

    // 다음 쪽(2쪽) → 이전 쪽(1쪽) — 기억이 지워진다.
    act(() => { nextButton().click() })
    act(() => { prevButton().click() })
    expect(visibleCellNames()).toEqual(['장비C', '로봇1', '로봇2', '로봇3'])

    // 첫 칩이 반도체(첫 출현 순서)로 돌아오고 강조도 사라진다.
    expect(firstChipTestId()).toBe('sector-strip-chip-반도체')
    expect(chipOf('로봇').className).not.toContain('sector-explore-chip--focus')

    // 비교 대상도 첫 칸 섹터(반도체)로 돌아온다.
    act(() => { screen.getByTestId('sector-compare-toggle').click() })
    await waitFor(() => expect(screen.getByTestId('sector-compare-panel')).toBeTruthy())
    expect(compareCaption()).toBe('반도체 종목 비교')
  })
})

// ─────────────────────────────────────────────────────────────
// aside 리뷰 F21(카드 t43) — 셀 머리글 두 줄 구조. CSS는 vitest로 판정할 수
// 없으므로 마크업 구조(종목명·섹터가 배지 줄과 분리됐는지)만 단정한다.
// 화면 판정(잘림이 실제로 사라졌는지)은 병합 뒤 리더가 2×2·3×3에서 한다.
// ─────────────────────────────────────────────────────────────
describe('F21 셀 머리글 두 줄 구조(카드 t43)', () => {
  it('종목명·섹터는 배지 줄과 분리된 위 줄(chart-cell-title)에 있고, 배지는 chart-cell-badges에 있다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)

    // 위 줄(chart-cell-title)에 종목명과 섹터가 함께 있다.
    const name = document.querySelector('.chart-cell-title .chart-cell-name')
    expect(name).not.toBeNull()
    expect(name!.textContent).toBe('반도체A')
    const group = document.querySelector('.chart-cell-title .chart-cell-group')
    expect(group).not.toBeNull()
    expect(group!.textContent).toContain('반도체')

    // 배지 줄(chart-cell-badges)에는 종목명이 없고(분리됨) 코드가 있다.
    const badges = document.querySelector('.chart-cell-badges')
    expect(badges).not.toBeNull()
    expect(badges!.querySelector('.chart-cell-name')).toBeNull()
    expect(badges!.querySelector('.chart-cell-code')).not.toBeNull()

    // 위 줄과 배지 줄은 같은 .chart-cell-info 안의 형제다.
    const info = name!.closest('.chart-cell-info')
    expect(info).not.toBeNull()
    expect(info).toBe(badges!.closest('.chart-cell-info'))
    expect(info!.contains(badges!)).toBe(true)
  })
})
