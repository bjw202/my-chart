// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M3) — AC-SMG-013(전파) 시험.
// AppContent 를 실제로 렌더해 Chart Grid 도구줄 토글과 Sector Analysis 토글이 같은
// 전역 상태를 바꾸는지 관측한다(acceptance 본문: 자식만 단독 렌더하는 시험은 인정하지 않는다).
// ChartGrid·SectorAnalysis 는 실물(무거운 손자만 목), 화면 목록은 프로브로 채운다.
// 되돌림 RED: AppContent 가 groupBy/onGroupByChange 를 ChartGrid 에 배선하지 않으면 RED.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { useRef } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactElement } from 'react'
import type { StockItem } from '../../types/stock'

const ROWS: StockItem[] = [
  { code: '1', name: '종목1', market: 'KOSPI', market_cap: null, sector_major: '조선', sector_minor: '조선', product: null, close: null, change_1d: null, rs_12m: null, ema10: null, ema20: null, sma50: null, sma100: null, sma200: null, stage: null },
  { code: '2', name: '종목2', market: 'KOSPI', market_cap: null, sector_major: '조선', sector_minor: '엔진', product: null, close: null, change_1d: null, rs_12m: null, ema10: null, ema20: null, sma50: null, sma100: null, sma200: null, stage: null },
  { code: '3', name: '종목3', market: 'KOSPI', market_cap: null, sector_major: '조선', sector_minor: '엔진', product: null, close: null, change_1d: null, rs_12m: null, ema10: null, ema20: null, sma50: null, sma100: null, sma200: null, stage: null },
]

vi.mock('../../api/market', () => ({
  fetchMarketOverview: vi.fn(async () => ({
    kospi: { close: 2700, chg_1w: 1.5, sma50: 2650, sma200: 2600, sma50_slope: 0.1, sma200_slope: 0.05 },
    kosdaq: { close: 850, chg_1w: -0.5, sma50: 840, sma200: 820, sma50_slope: -0.02, sma200_slope: 0.01 },
    breadth: {
      kospi: { pct_above_sma50: 65, pct_above_sma200: 72, nh_nl_ratio: 1.5, nh_nl_diff: 50, ad_ratio: 0.6, breadth_score: 70 },
      kosdaq: { pct_above_sma50: 55, pct_above_sma200: 60, nh_nl_ratio: 1.2, nh_nl_diff: 30, ad_ratio: 0.55, breadth_score: 58 },
    },
    cycle: { phase: 'bull', choppy: false, criteria: [], confidence: 0.8 },
    breadth_history: [],
  })),
  fetchSectorRanking: vi.fn(async () => ({ date: '2026-08-11', sectors: [] })),
}))
vi.mock('../../api/stage', () => ({
  fetchStageOverview: vi.fn(async () => ({ all_stocks: [] })),
}))
vi.mock('../../api/screen', () => ({
  screenStocks: vi.fn(async () => ({
    total: ROWS.length,
    sectors: [{ sector_name: '조선 > 조선', stock_count: ROWS.length, stocks: ROWS }],
  })),
}))
vi.mock('../ChartGrid/ChartCell', () => ({
  ChartCell: ({ stock, 'data-testid': testId }: { stock: StockItem; 'data-testid'?: string }) => (
    <div data-testid={testId ?? `chart-cell-${stock.code}`} />
  ),
}))
vi.mock('../ChartGrid/StockSearchBox', () => ({
  StockSearchBox: (): ReactElement => <div data-testid="stock-search-box-mock" />,
}))
vi.mock('../MarketOverview/MarketOverview', () => ({
  MarketOverview: (): ReactElement => <div data-testid="market-overview-mock" />,
}))
vi.mock('../StockExplorer/StockExplorer', () => ({
  StockExplorer: (): ReactElement => <div data-testid="stock-explorer-mock" />,
}))
vi.mock('../StockList/StockList', () => ({
  StockList: (): ReactElement => <div data-testid="stock-list-mock" />,
}))
vi.mock('../FilterBar/FilterBar', () => ({
  FilterBar: (): ReactElement => <div data-testid="filter-bar-mock" />,
}))
vi.mock('../StatusBar/StatusBar', () => ({
  StatusBar: (): ReactElement => <div data-testid="status-bar-mock" />,
}))
vi.mock('../ThemeAnalysis/ThemeAnalysis', () => ({
  ThemeAnalysis: (): ReactElement => <div data-testid="theme-analysis-mock" />,
}))
vi.mock('../SectorAnalysis/BubbleChart', () => ({
  BubbleChart: (): ReactElement => <div data-testid="bubble-mock" />,
}))
vi.mock('../SectorAnalysis/RRGChart', () => ({
  RRGChart: (): ReactElement => <div data-testid="rrg-mock" />,
}))
vi.mock('../SectorAnalysis/BumpChart', () => ({
  BumpChart: (): ReactElement => <div data-testid="bump-mock" />,
}))

import { AnalysisParamsProvider } from '../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../contexts/DataLoadContext'
import { MarketProvider } from '../../contexts/MarketContext'
import { TabProvider } from '../../contexts/TabContext'
import { SelectionProvider } from '../../contexts/SelectionContext'
import { ScreenProvider, useScreen } from '../../contexts/ScreenContext'
import { NavigationProvider } from '../../contexts/NavigationContext'
import { WatchlistProvider } from '../../contexts/WatchlistContext'
import { DEFAULT_SCREEN_REQUEST } from '../../types/filter'
import { AppContent } from '../../AppContent'

// 화면 목록을 채우는 프로브 — ScreenProvider 는 마운트 시 자동 조회가 없다.
function ScreenProbe(): null {
  const { applyFilters } = useScreen()
  const doneRef = useRef(false)
  if (!doneRef.current) {
    doneRef.current = true
    void applyFilters(DEFAULT_SCREEN_REQUEST)
  }
  return null
}

function renderAppContent(): void {
  render(
    <AnalysisParamsProvider><DataLoadProvider>
      <MarketProvider>
        <TabProvider>
          <SelectionProvider>
            <ScreenProvider>
              <NavigationProvider>
                <WatchlistProvider>
                  <ScreenProbe />
                  <AppContent />
                </WatchlistProvider>
              </NavigationProvider>
            </ScreenProvider>
          </SelectionProvider>
        </TabProvider>
      </MarketProvider>
    </DataLoadProvider></AnalysisParamsProvider>,
  )
}

describe('AC-SMG-013(전파) — 도구줄 토글과 Sector Analysis 토글이 같은 상태', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('Chart Grid 도구줄 토글을 누르면 Sector Analysis 쪽 상태도 같이 바뀐다', async () => {
    const user = userEvent.setup()
    renderAppContent()
    await waitFor(() => expect(screen.getByTestId('chart-grid-group-toggle')).toBeInTheDocument(), { timeout: 5000 })
    await waitFor(() => expect(screen.getByTestId('group-toggle')).toBeInTheDocument())

    await user.click(screen.getByTestId('chart-grid-group-toggle-minor'))
    expect(screen.getByTestId('chart-grid-group-toggle-minor').className).toContain('active')
    expect(screen.getByTestId('group-toggle-minor').className).toContain('active')
    // 반대 방향도 같은 상태 — Sector Analysis 쪽에서 되돌린다.
    await user.click(screen.getByTestId('group-toggle-major'))
    expect(screen.getByTestId('group-toggle-major').className).toContain('active')
    expect(screen.getByTestId('chart-grid-group-toggle-major').className).toContain('active')
  })
})
