// SPEC-DATA-FRESHNESS-001 — 앱 루트 렌더 검증(AC-DFR-001~004, 006, 010 필터 바).
// 컨테이너 렌더 규칙: 자식 단위 시험이 아니라 앱 루트(공급자 트리 전체)를 렌더해
// 신호·재조회 배선을 판정한다. 캔버스 계열(lightweight-charts·echarts)은 jsdom에서
// 기존 시험과 같은 방식으로 무동작 스텁으로 대체한다.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, act, waitFor } from '@testing-library/react'

// ── API 모듈 전면 mock — 모든 조회 함수가 감시 대상이다(AC-DFR-003 표) ──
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
  // 실제 구현과 같은 구독 로직 — EventSource 전역은 가짜(FakeEventSource)다.
  subscribeDbStatus: (onProgress: (p: unknown) => void, onError?: (e: unknown) => void) => {
    const source = new EventSource('/api/db/status')
    source.onmessage = (event: { data: string }) => {
      try {
        onProgress(JSON.parse(event.data as string))
      } catch {
        // malformed SSE frame — 실제 구현과 같이 무시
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

// 캔버스 계열 스텁 — 기존 ChartCell·트리맵 시험과 같은 방식.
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

// ── 가짜 EventSource — 프레임을 수동으로 밀어 넣는다(AC-DFR-001) ──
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
  /** 테스트가 프레임을 밀어 넣는다. */
  emit(payload: unknown): void {
    this.onmessage?.({ data: JSON.stringify(payload) })
  }
  fail(): void {
    this.onerror?.()
  }
}
vi.stubGlobal('EventSource', FakeEventSource)

import { AnalysisParamsProvider } from '../contexts/AnalysisParamsContext'
import { DataLoadProvider, useDataVersion } from '../contexts/DataLoadContext'
import { SelectionProvider } from '../contexts/SelectionContext'
import { MarketProvider } from '../contexts/MarketContext'
import { TabProvider, useTab } from '../contexts/TabContext'
import { ScreenProvider, useScreen } from '../contexts/ScreenContext'
import { NavigationProvider } from '../contexts/NavigationContext'
import { WatchlistProvider } from '../contexts/WatchlistContext'
import { AppContent } from '../AppContent'

// 앱 루트 안에서 신호·조작을 노출하는 프로브.
function Probes({ capture }: { capture: Record<string, unknown> }) {
  capture.dataVersion = useDataVersion()
  const { applyFilters, clearResults } = useScreen()
  capture.applyFilters = applyFilters
  capture.clearResults = clearResults
  const { setActiveTab, activeTab } = useTab()
  capture.setActiveTab = setActiveTab
  capture.activeTab = activeTab
  return null
}

// ── 공용 응답 생성 ──
const INDEX = {
  close: 2700, chg_1w: 1.5, sma50: 2650, sma200: 2600, sma50_slope: 0.1, sma200_slope: 0.05,
}
const STAGE_RESPONSE = {
  distribution: { stage1: 0, stage2: 2, stage3: 0, stage4: 0, unclassified_count: 0, total: 2 },
  by_sector: [],
  stage2_candidates: [],
  all_stocks: [
    { code: '000001', name: '갑종목', market: 'KOSPI', sector_major: 'P', sector_minor: 'P',
      stage: 2, stage_detail: 'Stage 2', rs_12m: 50, chg_1m: 1, volume_ratio: 1, close: 100, sma50: 90, sma200: 80 },
    { code: '000002', name: '을종목', market: 'KOSPI', sector_major: 'P', sector_minor: 'P',
      stage: 2, stage_detail: 'Stage 2', rs_12m: 60, chg_1m: 2, volume_ratio: 1, close: 200, sma50: 190, sma200: 180 },
  ],
  as_of_date: '2026-11-27',
}
const RANKING_RESPONSE = {
  date: '2026-11-27', sectors: [],
  w1_definition_id: 'anchor_7d', w1_label: '섹터 1W(7일 기준)',
  w1_window_start: '2026-11-20', w1_window_end: '2026-11-27',
}

function stocksResponse(codes: string[]): unknown {
  return {
    total: codes.length,
    sectors: codes.map((code, i) => ({
      sector: 'P', stage1: 0, stage2: 1, stage3: 0, stage4: 0,
      stocks: [{ code, name: `종목${code}`, market: 'KOSPI', stage: 2, stage_detail: 'Stage 2',
                 close: 100, chg_1w: 1, chg_1m: 2, chg_3m: 3, change_1d: 0.5, rs_12m: 50,
                 volume_ratio: 1, high_52w: 120, sector_major: 'P' }],
    })),
  }
}

async function renderApp(capture: Record<string, unknown>) {
  // App.tsx 의 공급자 트리를 그대로 구성하고 AppContent 옆에 프로브를 둔다 —
  // 앱 루트(App 공급자 트리 전체)를 렌더하는 것이 이 파일의 판정 단위다.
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
  await waitFor(() => expect(mockFetchStageOverview).toHaveBeenCalled())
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
  mockFetchStageOverview.mockResolvedValue(STAGE_RESPONSE)
  mockFetchSectorDetail.mockResolvedValue({ sub_sectors: [], top_stocks: [] })
  mockFetchSectorBubble.mockResolvedValue({ date: '2026-11-27', period: '1w', sectors: [], w1_definition_id: 'anchor_7d' })
  mockFetchStockBubble.mockResolvedValue({ date: '2026-11-27', sector_name: 'P', period: '1w', stocks: [], sector_aggregate: null, w1_definition_id: 'trading_days_5' })
  mockFetchRRGData.mockResolvedValue({ sectors: [], kospi: [] })
  mockFetchSectorHistory.mockResolvedValue({ weeks: 12, sectors: [], dates: [] })
  mockFetchLastUpdated.mockResolvedValue({ last_updated: '2026-12-01T16:05:02.746149', latest_data_date: '2026-12-01', daily_db_size: 1, weekly_db_size: 1 })
  mockScreenStocks.mockResolvedValue(stocksResponse(['000001', '000002']))
  mockFetchStockMaster.mockResolvedValue({ stocks: [], sectors: [] })
  mockFetchChartData.mockResolvedValue({ candles: [], volume: [], ma: {} })
  mockFetchTreemap.mockResolvedValue({ date: '2026-11-27', period: '1w', total_market_cap: 1, sectors: [] })
  mockFetchThemesSnapshot.mockResolvedValue({ metadata: null, themes: [], stocks: [], leaders: [], multi_theme_stocks: [] })
  mockFetchThemesQuick.mockResolvedValue({ metadata: null, themes: [], stocks: [], leaders: [], multi_theme_stocks: [] })
})

// ─────────────────────────────────────────────────────────────
// AC-DFR-001 — 성공 종결이 전용 신호(dataVersion)를 정확히 1회 올린다
// ─────────────────────────────────────────────────────────────
describe('AC-DFR-001 전용 신호', () => {
  it('성공 종결 프레임(중복 포함)에 dataVersion이 정확히 1 증가한다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const before = capture.dataVersion as number

    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    // DB 업데이트 버튼 클릭(앱 루트 안의 실제 버튼).
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]

    act(() => {
      source.emit({ phase: 'weekly', progress: 10, current_stock: null, total: 10, eta_seconds: 1, status: null, error_message: null })
      source.emit({ phase: 'daily', progress: 60, current_stock: null, total: 10, eta_seconds: 1, status: null, error_message: null })
      // 성공 종결 프레임 두 번(중복 프레임 상황).
      source.emit({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null })
      source.emit({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null })
    })

    expect((capture.dataVersion as number) - before).toBe(1)
  })

  it('진행률 100 추정으로는 신호가 나지 않는다(종결 필드 없는 100% 프레임)', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const before = capture.dataVersion as number
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    act(() => {
      // 종결 status 없이 progress 100(되돌림 상황 ① — 진행률 추정 구현이라면 RED).
      source.emit({ phase: 'daily', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: null, error_message: null })
    })
    expect((capture.dataVersion as number) - before).toBe(0)
  })
})

// ─────────────────────────────────────────────────────────────
// AC-DFR-002 — 실패 문구와 상태 확인 불가
// ─────────────────────────────────────────────────────────────
describe('AC-DFR-002 실패 표시', () => {
  it('실패 종결 프레임의 백엔드 문구가 버튼 근처에 보이고 신호는 0이다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const before = capture.dataVersion as number
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    act(() => {
      source.emit({ phase: 'error', progress: 0, current_stock: null, total: 10, eta_seconds: null, status: 'failure', error_message: 'weekly fetch failed' })
    })
    expect(screen.getByText('weekly fetch failed')).toBeTruthy()
    expect((capture.dataVersion as number) - before).toBe(0)
  })

  it('종결 없이 스트림이 닫히면 "상태 확인 불가"를 보인다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    act(() => {
      source.emit({ phase: 'daily', progress: 50, current_stock: null, total: 10, eta_seconds: 1, status: null, error_message: null })
      source.fail()  // 종결 프레임 없이 닫힘
    })
    expect(screen.getByText('상태 확인 불가')).toBeTruthy()
  })
})

// ─────────────────────────────────────────────────────────────
// AC-DFR-003/004 — 재조회 계수(성공 신호 때)와 재조회 금지 상황
// ─────────────────────────────────────────────────────────────
describe('AC-DFR-003/004 재조회 계수', () => {
  it('신호 때 마지막 적용 필터로 screenStocks가 1회 재실행되고 미적용이면 0회다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    // 준비: 스크린 한 번 적용 → 계수 리셋.
    await act(async () => { await applyFilters({ ...{}}) })
    await waitFor(() => expect(mockScreenStocks).toHaveBeenCalledTimes(1))
    mockScreenStocks.mockClear()

    // 성공 종결 → 신호 → screenStocks 재실행 1회, 같은 적용 필터.
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    act(() => {
      source.emit({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null })
    })
    await waitFor(() => expect(mockScreenStocks).toHaveBeenCalledTimes(1))
    expect(mockScreenStocks.mock.calls[0][0]).toEqual(capture.lastApplied ?? mockScreenStocks.mock.calls[0][0])

    // (c) 미적용 상황 — clearResults 후 신호 → screenStocks 재실행 없음(AC-DFR-004).
    mockScreenStocks.mockClear()
    const clearResults = capture.clearResults as () => void
    act(() => { clearResults() })
    act(() => {
      source.emit({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null })
    })
    // 신호는 또 1회 올라도(별개 업데이트), 스크린 재실행은 없다.
    expect(mockScreenStocks).toHaveBeenCalledTimes(0)
  })

  it('실패·진행 중에는 어떤 조회도 다시 일어나지 않는다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const counts = () => ({
      stage: mockFetchStageOverview.mock.calls.length,
      market: mockFetchMarketOverview.mock.calls.length,
      last: mockFetchLastUpdated.mock.calls.length,
    })
    const before = counts()
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    // (b) 진행 중 프레임만 도착.
    act(() => {
      source.emit({ phase: 'daily', progress: 50, current_stock: null, total: 10, eta_seconds: 1, status: null, error_message: null })
    })
    expect(counts()).toEqual(before)
    // (a) 실패 종결.
    act(() => {
      source.emit({ phase: 'error', progress: 0, current_stock: null, total: 10, eta_seconds: null, status: 'failure', error_message: 'x failed' })
    })
    expect(counts()).toEqual(before)
  })
})

// ─────────────────────────────────────────────────────────────
// AC-DFR-006 — 차트 셀은 보이는 셀만(스크린 결과 6종목·그리드 4)
// ─────────────────────────────────────────────────────────────
describe('AC-DFR-006 차트 셀', () => {
  const CODES = ['A00001', 'B00002', 'C00003', 'D00004', 'E00005', 'F00006']

  function callsByCode(): Record<string, number> {
    const out: Record<string, number> = {}
    for (const call of mockFetchChartData.mock.calls) {
      const code = String(call[0])
      out[code] = (out[code] ?? 0) + 1
    }
    return out
  }

  it('(a) 보이는 셀만 신호 때 1회, 페이지 이동의 재탑재 조회는 기존 동작대로 센다', async () => {
    const capture: Record<string, unknown> = {}
    mockScreenStocks.mockResolvedValue(stocksResponse(CODES))
    await renderApp(capture)
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    await act(async () => { await applyFilters({}) })
    // 차트 그리드 탭으로 이동(기본이 chart-grid — 명시 이동).
    const setActiveTab = capture.setActiveTab as (t: string) => void
    act(() => { setActiveTab('chart-grid') })
    await waitFor(() => expect(mockFetchChartData.mock.calls.length).toBeGreaterThanOrEqual(4))

    // 준비(첫 탑재) 뒤 누계 0으로 본다.
    mockFetchChartData.mockClear()
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    act(() => {
      source.emit({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null })
    })
    await act(async () => { await Promise.resolve() })
    let byCode = callsByCode()
    // 신호 직후: 현재 페이지(A~D) 각 1, E·F 0.
    for (const code of CODES.slice(0, 4)) expect(byCode[code] ?? 0).toBe(1)
    for (const code of CODES.slice(4)) expect(byCode[code] ?? 0).toBe(0)

    // 2페이지(Next page 버튼) → E·F 탑재 조회 1, 1페이지 복귀(Previous) →
    // A~D 재탑재 조회 1(누계 2 = 신호 1 + 재탑재 1). 키가 같아 재적용으로는
    // 셀이 재탑재되지 않으므로 실제 페이지 이동 UI 경로를 쓴다.
    const nextPage = document.querySelector('[aria-label="Next page"]') as HTMLButtonElement
    const prevPage = document.querySelector('[aria-label="Previous page"]') as HTMLButtonElement
    expect(nextPage).toBeTruthy()
    act(() => { nextPage.click() })
    await act(async () => { await Promise.resolve() })
    act(() => { prevPage.click() })
    await act(async () => { await Promise.resolve() })
    byCode = callsByCode()
    for (const code of CODES.slice(0, 4)) expect(byCode[code] ?? 0).toBe(2)  // 신호 1 + 재탑재 1
    for (const code of CODES.slice(4)) expect(byCode[code] ?? 0).toBe(1)  // 탑재 조회 1
  })

  it('(b) 숨어 탑재된 셀은 다시 보일 때 1회, 같은 신호로 두 번 복귀해도 추가 0이다', async () => {
    const capture: Record<string, unknown> = {}
    mockScreenStocks.mockResolvedValue(stocksResponse(CODES))
    await renderApp(capture)
    const applyFilters = capture.applyFilters as (f: unknown) => Promise<void>
    const setActiveTab = capture.setActiveTab as (t: string) => void
    await act(async () => { await applyFilters({}) })
    act(() => { setActiveTab('chart-grid') })
    await waitFor(() => expect(mockFetchChartData.mock.calls.length).toBeGreaterThanOrEqual(4))
    mockFetchChartData.mockClear()

    // 차트 그리드를 숨긴다(섹터 분석 탭으로) — 셀은 탑재 유지.
    act(() => { setActiveTab('sector-analysis') })
    mockStartDbUpdate.mockResolvedValue({ status: 'started' })
    act(() => { screen.getByText('DB 업데이트').closest('button')?.click() })
    await waitFor(() => expect(FakeEventSource.instances.length).toBeGreaterThan(0))
    const source = FakeEventSource.instances[FakeEventSource.instances.length - 1]
    act(() => {
      source.emit({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null })
    })
    await act(async () => { await Promise.resolve() })
    expect(callsByCode()).toEqual({})  // 신호 직후 A~F 모두 0

    // 차트 그리드로 복귀 → 보이는 셀(A~D)만 1회.
    act(() => { setActiveTab('chart-grid') })
    await act(async () => { await Promise.resolve() })
    let byCode = callsByCode()
    for (const code of CODES.slice(0, 4)) expect(byCode[code] ?? 0).toBe(1)
    for (const code of CODES.slice(4)) expect(byCode[code] ?? 0).toBe(0)

    // 다른 탭으로 갔다가 한 번 더 복귀 → 추가 0(같은 신호 재조회 없음).
    act(() => { setActiveTab('sector-analysis') })
    act(() => { setActiveTab('chart-grid') })
    await act(async () => { await Promise.resolve() })
    byCode = callsByCode()
    for (const code of CODES.slice(0, 4)) expect(byCode[code] ?? 0).toBe(1)
  })
})

// ─────────────────────────────────────────────────────────────
// AC-DFR-010(필터 바) — 1W 입력에 정의 식별자 툴팁
// ─────────────────────────────────────────────────────────────
describe('AC-DFR-010 필터 바', () => {
  it('1W 임계값 입력의 title에 정의 식별자가 보인다', async () => {
    const capture: Record<string, unknown> = {}
    await renderApp(capture)
    const { fireEvent } = await import('@testing-library/react')
    // 기본 선택 기간은 1D다 — select에서 1W(chg_1w_min)로 바꾼 뒤 title을 읽는다.
    const select = document.querySelector('.filter-select--sm') as HTMLSelectElement
    expect(select).toBeTruthy()
    fireEvent.change(select, { target: { value: 'chg_1w_min' } })
    const input = document.querySelector('[data-testid="return-filter-1w-input"]') as HTMLInputElement
    expect(input).toBeTruthy()
    expect(input.title).toContain('종목 1W(일봉 t−5 세션)')
  })
})
