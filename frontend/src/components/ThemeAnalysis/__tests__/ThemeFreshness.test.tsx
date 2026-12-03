// SPEC-DATA-FRESHNESS-001 — 테마 기준 시각·출처·경과 시간·오래됨 배지(AC-DFR-007~009).
// 앱 루트 공급자 트리에서 테마 탭을 진입해 판정한다(컨테이너 렌더 규칙).
// 이 파일은 TZ=Asia/Seoul 로 실행한다(AC-DFR-009 검증 명령 — accept 문서 참조).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, act, waitFor, screen } from '@testing-library/react'

const mockFetchThemesSnapshot = vi.fn()
const mockFetchThemesQuick = vi.fn()
const mockFetchLastUpdated = vi.fn()
const mockFetchMarketOverview = vi.fn()
const mockFetchSectorRanking = vi.fn()
const mockFetchStageOverview = vi.fn()
const mockScreenStocks = vi.fn()
const mockFetchStockMaster = vi.fn()
const mockFetchSectorDetail = vi.fn()

vi.mock('../../../api/themes', () => ({
  fetchThemesSnapshot: (...a: unknown[]) => mockFetchThemesSnapshot(...a),
  fetchThemesQuick: (...a: unknown[]) => mockFetchThemesQuick(...a),
}))
vi.mock('../../../api/db', () => {
  const dbSources: { onmessage: ((e: { data: string }) => void) | null }[] = []
  return {
    __dbSources: dbSources,
    fetchLastUpdated: (...a: unknown[]) => mockFetchLastUpdated(...a),
    startDbUpdate: vi.fn().mockResolvedValue({ status: 'started' }),
    // 실제 구현과 같은 구독 로직 — 생성된 EventSource를 레지스트리에 남긴다.
    subscribeDbStatus: (onProgress: (p: unknown) => void, onError?: (e: unknown) => void) => {
      const source = new EventSource('/api/db/status') as {
        onmessage: ((e: { data: string }) => void) | null
        onerror: ((e: unknown) => void) | null
      }
      dbSources.push(source)
      source.onmessage = (event: { data: string }) => {
        try { onProgress(JSON.parse(event.data as string)) } catch { /* ignore */ }
      }
      if (onError) source.onerror = onError
      return () => { source.onmessage = null }
    },
  }
})
vi.mock('../../../api/market', () => ({
  fetchMarketOverview: (...a: unknown[]) => mockFetchMarketOverview(...a),
  fetchSectorRanking: (...a: unknown[]) => mockFetchSectorRanking(...a),
}))
vi.mock('../../../api/stage', () => ({ fetchStageOverview: (...a: unknown[]) => mockFetchStageOverview(...a) }))
vi.mock('../../../api/screen', () => ({ screenStocks: (...a: unknown[]) => mockScreenStocks(...a) }))
vi.mock('../../../api/stocks', () => ({ fetchStockMaster: (...a: unknown[]) => mockFetchStockMaster(...a) }))
vi.mock('../../../api/chart', () => ({ fetchChartData: vi.fn().mockResolvedValue({ candles: [], volume: [], ma: {} }) }))
vi.mock('../../../api/sectors', () => ({
  fetchSectorDetail: (...a: unknown[]) => mockFetchSectorDetail(...a),
  fetchSectors: vi.fn().mockResolvedValue([]),
}))
vi.mock('../../../api/bubble', () => ({
  fetchSectorBubble: vi.fn().mockResolvedValue({ date: '', period: '1w', sectors: [] }),
  fetchStockBubble: vi.fn().mockResolvedValue({ date: '', sector_name: '', period: '1w', stocks: [], sector_aggregate: null }),
}))
vi.mock('lightweight-charts', () => ({
  LineStyle: { Solid: 0 },
  createChart: () => {
    const series = () => ({
      setData: vi.fn(), applyOptions: vi.fn(), createPriceLine: () => ({}), removePriceLine: vi.fn(),
    })
    return {
      addCandlestickSeries: series, addHistogramSeries: series, addLineSeries: series,
      priceScale: () => ({ applyOptions: vi.fn() }),
      timeScale: () => ({ setVisibleRange: vi.fn(), applyOptions: vi.fn(), fitContent: vi.fn() }),
      subscribeClick: vi.fn(), unsubscribeClick: vi.fn(),
      subscribeCrosshairMove: vi.fn(), unsubscribeCrosshairMove: vi.fn(),
      applyOptions: vi.fn(), remove: vi.fn(),
    }
  },
}))
vi.mock('echarts-for-react', () => ({ default: () => <div data-testid="echarts-stub" /> }))

// jsdom에는 EventSource가 없다 — subscribeDbStatus가 스트림을 열 수 있게 최소 스텁.
class StubEventSource {
  onmessage: ((e: { data: string }) => void) | null = null
  onerror: (() => void) | null = null
  close(): void {}
}
vi.stubGlobal('EventSource', StubEventSource)

import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'
import { SelectionProvider } from '../../../contexts/SelectionContext'
import { MarketProvider } from '../../../contexts/MarketContext'
import { TabProvider, useTab } from '../../../contexts/TabContext'
import { ScreenProvider } from '../../../contexts/ScreenContext'
import { NavigationProvider } from '../../../contexts/NavigationContext'
import { WatchlistProvider } from '../../../contexts/WatchlistContext'
import { AppContent } from '../../../AppContent'
import * as dbApi from '../../../api/db'

// vi.mock 이 api/db 에 덧붙이는 시험 전용 export — 실제 모듈 타입에는 없다.
const __dbSources = (dbApi as unknown as {
  __dbSources: Array<{ onmessage: ((e: { data: string }) => void) | null }>
}).__dbSources

function Probes({ capture }: { capture: Record<string, unknown> }) {
  const { setActiveTab } = useTab()
  capture.setActiveTab = setActiveTab
  return null
}

async function renderThemeTab(capture: Record<string, unknown>) {
  // 앱 루트 공급자 트리(App.tsx와 동일 구성) 안에서 테마 탭을 연다.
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
  const setActiveTab = capture.setActiveTab as (t: string) => void
  await waitFor(() => expect(document.querySelector('.theme-time-info')).toBeTruthy())
  act(() => { setActiveTab('theme-analysis') })
  await waitFor(() => expect(document.querySelector('.theme-time-info')).toBeTruthy())
}

const THEME_DATA = (collectedAt: string) => ({
  metadata: { collected_at: collectedAt, theme_count: 2, elapsed_sec: 5, source: 'naver' },
  themes: [
    { theme_id: 1, theme_name: '테마1', change_pct: 1.0, change_pct_3d: 0.5, momentum_score: 1, breadth_ratio: 0.6 },
    { theme_id: 2, theme_name: '테마2', change_pct: 2.0, change_pct_3d: 1.0, momentum_score: 2, breadth_ratio: 0.7 },
  ],
  strong_themes: [
    { theme_id: 1, theme_name: '테마1', change_pct: 1.0, change_pct_3d: 0.5, momentum_score: 1, breadth_ratio: 0.6 },
    { theme_id: 2, theme_name: '테마2', change_pct: 2.0, change_pct_3d: 1.0, momentum_score: 2, breadth_ratio: 0.7 },
  ],
  stocks: [], leaders: [], multi_theme_stocks: [],
})

const LAST_UPDATED = '2026-12-01T16:05:02.746149'

beforeEach(() => {
  vi.clearAllMocks()
  localStorage.clear()
  mockFetchThemesSnapshot.mockImplementation(() =>
    Promise.resolve(THEME_DATA('2026-11-28T08:00:00+00:00')))
  mockFetchThemesQuick.mockImplementation(() =>
    Promise.resolve(THEME_DATA('2026-11-28T08:00:00+00:00')))
  mockFetchLastUpdated.mockResolvedValue({
    last_updated: LAST_UPDATED, latest_data_date: '2026-12-01', daily_db_size: 1, weekly_db_size: 1,
  })
  mockFetchMarketOverview.mockResolvedValue({
    kospi: { close: 1, chg_1w: null, sma50: 1, sma200: 1, sma50_slope: 0, sma200_slope: 0 },
    kosdaq: null,
    breadth: { kospi: { pct_above_sma50: 1, pct_above_sma200: 1, nh_nl_ratio: 1, nh_nl_diff: 1, ad_ratio: 1, breadth_score: 1 }, kosdaq: null },
    cycle: { phase: 'bull', choppy: false, criteria: [], confidence: 1 },
    breadth_history: [],
  })
  mockFetchSectorRanking.mockResolvedValue({ date: '2026-11-27', sectors: [] })
  mockFetchStageOverview.mockResolvedValue({
    distribution: { stage1: 0, stage2: 0, stage3: 0, stage4: 0, unclassified_count: 0, total: 0 },
    by_sector: [], stage2_candidates: [], all_stocks: [], as_of_date: '2026-11-27',
  })
  mockScreenStocks.mockResolvedValue({ total: 0, sectors: [] })
  mockFetchStockMaster.mockResolvedValue({ stocks: [], sectors: [] })
  mockFetchSectorDetail.mockResolvedValue({ sub_sectors: [], top_stocks: [] })
})

// ── AC-DFR-008 — 기준 시각·출처 표시 ──
describe('AC-DFR-008 수집 시각 지역 표기·출처', () => {
  it('(a) 캐시에서 읽으면 저장 시각·수집 시각이 지역 시각으로 보이고 캐시 표시가 있다', async () => {
    // 캐시에 심는다: saved 02:40Z(=KST 11:40), collected 02:39:30Z(=KST 11:39).
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify({
      cache_version: 'v2',
      saved_at: '2026-12-02T02:40:00+00:00',
      data: THEME_DATA('2026-12-02T02:39:30+00:00'),
    }))
    const capture: Record<string, unknown> = {}
    await renderThemeTab(capture)
    expect(screen.getByText('12-02 11:39')).toBeTruthy()   // 수집 시각(한국 시간, I20)
    expect(screen.getByText(/저장 11:40/)).toBeTruthy()      // 저장 시각(지역)
    expect(screen.getByTestId('theme-cache-indicator')).toBeTruthy()
    expect(screen.queryByText(/2026-12-02T02:39:30\+00:00/)).toBeNull()  // 원문 없음
  })

  it('(b) 네트워크 응답은 지역 시각만 보이고 캐시 표시·저장 시각이 없다', async () => {
    mockFetchThemesSnapshot.mockResolvedValue(THEME_DATA('2026-12-02T03:00:00+00:00'))
    const capture: Record<string, unknown> = {}
    await renderThemeTab(capture)
    expect(screen.getByText('12-02 12:00')).toBeTruthy()  // KST 12-02 12:00 (I20)
    expect(screen.queryByTestId('theme-cache-indicator')).toBeNull()
    expect(screen.queryByText(/저장 /)).toBeNull()
    expect(screen.queryByText(/2026-12-02T03:00:00\+00:00/)).toBeNull()
  })
})

// ── AC-DFR-009 — 경과 시간과 오래됨 배지 ──
describe('AC-DFR-009 경과 시간·오래됨 배지', () => {
  async function renderCase(collectedAt: string, lastUpdated: string | null) {
    mockFetchThemesSnapshot.mockResolvedValue(THEME_DATA(collectedAt))
    if (lastUpdated === null) {
      mockFetchLastUpdated.mockRejectedValue(new Error('read failed'))
    } else {
      mockFetchLastUpdated.mockResolvedValue({
        last_updated: lastUpdated, latest_data_date: '2026-12-01', daily_db_size: 1, weekly_db_size: 1,
      })
    }
    const capture: Record<string, unknown> = {}
    await renderThemeTab(capture)
    return capture
  }

  it('(a) DB 업데이트가 수집보다 늦으면 배지가 보인다', async () => {
    await renderCase('2026-11-28T08:00:00+00:00', LAST_UPDATED)
    expect(screen.getByTestId('theme-stale-badge')).toBeTruthy()
  })

  it('(b) 수집이 더 새우면 배지가 없다', async () => {
    await renderCase('2026-11-28T08:00:00+00:00', '2026-11-27T16:00:00.000000')
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
  })

  it('(c) 업데이트 시각 읽기 실패 — 배지 없음·오류 화면 없음', async () => {
    await renderCase('2026-11-28T08:00:00+00:00', null)
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
    expect(screen.queryByText('테마 데이터를 가져오지 못했습니다')).toBeNull()
  })

  it('(d) 문자열 비교라면 오래됨으로 잘못 나올 사례 — 시점 비교로 배지 없음', async () => {
    // KST 17:00 수집 vs KST 16:05 업데이트 — 문자열로는 "16:05…" > "08:00"이지만
    // 시점으로는 수집이 늦다. 배지가 없어야 한다.
    await renderCase('2026-12-01T08:00:00+00:00', '2026-12-01T16:05:02.746149')
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
  })

  it('(f) 파싱 불가 last_updated — 배지 없음·예외 없음', async () => {
    await renderCase('2026-11-28T08:00:00+00:00', 'not-a-time')
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
    await renderCase('2026-11-28T08:00:00+00:00', '')
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
  })

  it('(g) 캐시 데이터는 saved_at이 아니라 collected_at으로 판정한다', async () => {
    // 업데이트 전 수집(11-28), 업데이트 뒤 저장(saved 12-01T09:00Z) — 배지가 켜진다.
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify({
      cache_version: 'v2',
      saved_at: '2026-12-01T09:00:00.000Z',
      data: THEME_DATA('2026-11-28T08:00:00+00:00'),
    }))
    const capture: Record<string, unknown> = {}
    await renderThemeTab(capture)
    expect(screen.getByTestId('theme-stale-badge')).toBeTruthy()
  })

  it('(h) 밀리초 아래 절단 — 746 vs 746149 는 같은 시점(배지 없음)', async () => {
    await renderCase('2026-12-01T07:05:02.746+00:00', '2026-12-01T16:05:02.746149')
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
  })

  it('(i) 경과 시간은 collected_at에서 잰다 — 3시간 전(30분 전 아님)', async () => {
    vi.useFakeTimers({ now: new Date('2026-12-02T03:00:00Z'), shouldAdvanceTime: true })
    try {
      localStorage.setItem('theme-analysis-cache-full', JSON.stringify({
        cache_version: 'v2',
        saved_at: '2026-12-02T02:30:00.000Z',  // saved로 재면 30분 전 — 금지.
        data: THEME_DATA('2026-12-02T00:00:00+00:00'),
      }))
      const capture: Record<string, unknown> = {}
      await renderThemeTab(capture)
      expect(screen.getByText(/3시간 전/)).toBeTruthy()
      expect(screen.queryByText(/30분 전/)).toBeNull()
    } finally {
      vi.useRealTimers()
    }
  })

  describe('(j) 경과 시간 경계', () => {
    const NOW = new Date('2026-12-02T03:00:00Z')
    const CASES: [string, string, string][] = [
      ['j1 59분 전', '2026-12-02T02:01:00+00:00', '59분 전'],
      ['j2 60분 → 1시간 전', '2026-12-02T02:00:00+00:00', '1시간 전'],
      ['j3 24시간 미만 → 23시간 전', '2026-12-01T03:00:01+00:00', '23시간 전'],
      ['j4 24시간 → 1일 전', '2026-12-01T03:00:00+00:00', '1일 전'],
      ['j5 기기 시계 차이 → 방금', '2026-12-02T03:05:00+00:00', '방금'],
    ]
    for (const [name, collected, expected] of CASES) {
      it(name, async () => {
        vi.useFakeTimers({ now: NOW, shouldAdvanceTime: true })
        try {
          await renderCase(collected, '2026-11-27T16:00:00.000000')  // 배지 없음 상황
          expect(screen.getByText(new RegExp(expected))).toBeTruthy()
          expect(screen.queryByTestId('theme-stale-badge')).toBeNull()
          if (name.startsWith('j5')) {
            expect(screen.queryByText(/-5분 전/)).toBeNull()
            expect(screen.queryByText(/0분 전/)).toBeNull()
          }
        } finally {
          vi.useRealTimers()
        }
      })
    }
  })

  it('(e) 신호 뒤 배지가 켜진다 — 숨은 탭도 fetchLastUpdated를 다시 읽는다', async () => {
    const capture = await renderCase('2026-11-28T08:00:00+00:00', '2026-11-27T16:00:00.000000')  // 시작: 배지 없음
    expect(screen.queryByTestId('theme-stale-badge')).toBeNull()

    // 다른 탭으로 옮긴다(테마 탭 숨김 유지).
    const setActiveTab = capture.setActiveTab as (t: string) => void
    act(() => { setActiveTab('chart-grid') })

    // fetchLastUpdated 응답이 바뀐 뒤 성공 종결 → 신호 → 재판정.
    mockFetchLastUpdated.mockResolvedValue({
      last_updated: LAST_UPDATED, latest_data_date: '2026-12-01', daily_db_size: 1, weekly_db_size: 1,
    })
    // 신호는 DataLoadContext.dataVersion 을 올려야 한다 — DbUpdateButton 대신
    // Provider 차원에서 이벤트를 흉내 내기 어려우므로 실제 버튼 경로를 쓴다.
    act(() => { (screen.getByText('DB 업데이트').closest('button') as HTMLButtonElement).click() })
    // DbUpdateButton이 연 스트림(mock 레지스트리)에 성공 종결 프레임을 넣는다.
    await waitFor(() => expect(__dbSources.length).toBeGreaterThan(0))
    act(() => {
      __dbSources[__dbSources.length - 1].onmessage?.({ data: JSON.stringify({ phase: 'complete', progress: 100, current_stock: null, total: 10, eta_seconds: null, status: 'success', error_message: null }) })
    })
    await waitFor(() => expect(screen.getByTestId('theme-stale-badge')).toBeTruthy())
    // ThemeAnalysis는 이 신호에서 fetchLastUpdated 1회를 더 부른다(테마 조회 0).
    const callsAfter = mockFetchThemesSnapshot.mock.calls.length
    expect(screen.getByTestId('theme-stale-badge')).toBeTruthy()
    expect(mockFetchThemesSnapshot.mock.calls.length).toBe(callsAfter)  // 테마 재조회 없음
  })
})
