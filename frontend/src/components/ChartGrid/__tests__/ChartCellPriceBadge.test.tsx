// SPEC-PRICE-BADGES-001 M2 — AC-PBG-013(차트 셀 머리글 배지) + AC-PBG-013의
// "셀마다 추가 요청 없다"(fetchStageOverview 호출 1회 불변 — ChartGrid mount 기준).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { StockItem } from '../../../types/stock'

// ── ChartCell 의 무거운 의존성 모킹(ChartCellRsBadge.test.tsx 와 같은 방식) ──
// SPEC-STAGE-MA-001 (acceptance §2.3 예외 행) — 컴포넌트가 전역 stageMa 를 직접 읽게
// 되어 Provider 밖 렌더는 useAnalysisParams 모의로 대체한다(기본 40주).
vi.mock('../../../contexts/AnalysisParamsContext', () => ({
  useAnalysisParams: vi.fn(() => ({ stageMa: 40, setStageMa: vi.fn() })),
}))

vi.mock('lightweight-charts', () => ({
  createChart: vi.fn(() => ({
    addCandlestickSeries: vi.fn(() => ({ setData: vi.fn(), applyOptions: vi.fn() })),
    addHistogramSeries: vi.fn(() => ({ setData: vi.fn(), applyOptions: vi.fn() })),
    addLineSeries: vi.fn(() => ({ setData: vi.fn(), applyOptions: vi.fn() })),
    priceScale: vi.fn(() => ({ applyOptions: vi.fn() })),
    timeScale: vi.fn(() => ({ setVisibleRange: vi.fn(), fitContent: vi.fn(), applyOptions: vi.fn() })),
    applyOptions: vi.fn(),
    remove: vi.fn(),
  })),
}))

vi.mock('../../../api/chart', () => ({
  fetchChartData: vi.fn(() => new Promise(() => {})), // never resolves in test
}))

// ChartGrid 페치 카운트용 — 호출 횟수를 관측한다.
vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(() => Promise.resolve({ all_stocks: [] })),
}))

vi.mock('../../../contexts/WatchlistContext', () => ({
  useWatchlist: () => ({
    isChecked: vi.fn(() => false),
    toggleStock: vi.fn(),
  }),
}))

vi.mock('../../../hooks/usePriceRangeMeasure', () => ({
  usePriceRangeMeasure: () => ({
    phase: 'idle',
    result: null,
    toggleMeasure: vi.fn(),
    reset: vi.fn(),
  }),
}))

vi.mock('../../../hooks/useAnalysis', () => ({
  useAnalysis: () => ({
    state: { status: 'idle' },
    load: vi.fn(),
    reset: vi.fn(),
  }),
}))

vi.mock('../../../hooks/useAiReport', () => ({
  useAiReport: () => ({
    status: 'idle', markdown: '', errorMessage: '', goose: null, history: [],
    reset: vi.fn(), abort: vi.fn(), resumeGoose: vi.fn(), startGoose: vi.fn(),
    startStream: vi.fn(), loadHistory: vi.fn(), loadSavedReport: vi.fn(),
    cancelGoose: vi.fn(),
  }),
}))

vi.mock('../../../hooks/useGooseActive', () => ({
  useGooseActive: () => false,
}))

vi.mock('../AnalysisModal', () => ({ AnalysisModal: () => null }))
vi.mock('../AiReportModal', () => ({ AiReportModal: () => null }))

// ── ChartGrid 경로 모킹(fetch 카운트 테스트에서 실제 ChartGrid을 렌더링한다) ──
vi.mock('../../../hooks/useChartGrid', () => ({
  useChartGrid: vi.fn((stocks: StockItem[]) => ({
    currentPage: 0,
    gridSize: 4,
    totalPages: 1,
    visibleStocks: stocks.slice(0, 4),
    goToPage: vi.fn(),
    toggleGridSize: vi.fn(),
  })),
}))

vi.mock('../../../hooks/useScrollSync', () => ({
  useScrollSync: () => ({ onPageChange: vi.fn() }),
}))

vi.mock('../../../contexts/NavigationContext', () => ({
  useNavigation: () => ({ selectedIndex: -1 }),
}))

vi.mock('../../../contexts/TabContext', () => ({
  useTab: () => ({ activeTab: 'chart-grid' }),
  useNavIntent: () => ({ intent: null }),
}))

vi.mock('../ChartPagination', () => ({
  ChartPagination: () => <div data-testid="chart-pagination-stub" />,
}))

vi.mock('../StockSearchBox', () => ({
  StockSearchBox: () => <div data-testid="stock-search-box-stub" />,
}))

import { ChartCell } from '../ChartCell'
import { ChartGrid } from '../ChartGrid'
import { fetchStageOverview } from '../../../api/stage'

const META = { from_sma50_pct: 30, dev_from_sma10_pct: 15, chg_3m_pct: 50 }

const makeStock = (overrides: Partial<StockItem> = {}): StockItem => ({
  code: '005930',
  name: '삼성전자',
  market: 'KOSPI',
  market_cap: 100000,
  sector_major: 'IT',
  sector_minor: '반도체',
  product: null,
  close: 75000,
  change_1d: 1.5,
  rs_12m: 75.5,
  ema10: null,
  ema20: null,
  sma50: 72000,
  sma100: null,
  sma200: 68000,
  stage: 2,
  ...overrides,
})

function renderCell(stock: StockItem) {
  return render(
    <ChartCell stock={stock} isSelected={false} onClick={vi.fn()} timeframe="daily" pbgThresholds={META} />,
  )
}

describe('ChartCell — 머리글 가격 구조 배지 (AC-PBG-013)', () => {
  it('배지가 있으면 stage-badge 옆에 과열 배지와 30주 표지가 나오고 기존 요소는 남는다', () => {
    const { container } = renderCell(makeStock({
      price_badge: { level: 'overheated', position: 'below', slope: 'falling' },
    }))
    expect(screen.getByTestId('chart-pbg-badge').textContent).toBe('과열')
    expect(screen.getByTestId('chart-pbg-weekly30').textContent).toBe('30↓')
    // 기존 머리글 요소 — 이름·코드·그룹·등락·RS·Stage·시총·버튼.
    expect(screen.getByText('삼성전자')).toBeInTheDocument()
    expect(screen.getByText('005930')).toBeInTheDocument()
    expect(screen.getByText(/IT > 반도체/)).toBeInTheDocument()
    expect(screen.getByText(/\+1\.50%/)).toBeInTheDocument()
    expect(screen.getByText(/RS등급 76/)).toBeInTheDocument()
    expect(screen.getByText('S2')).toBeInTheDocument()
    expect(screen.getByText('10만')).toBeInTheDocument()
    expect(container.querySelector('.chart-cell-measure-btn')).toBeTruthy()
    // 배지 title 은 메타 문구(AC-PBG-011 — 메타 따름).
    expect(screen.getByTestId('chart-pbg-badge').getAttribute('title') ?? '')
      .toContain('30')
  })

  it('연장 배지와 30주 위 표지', () => {
    renderCell(makeStock({
      price_badge: { level: 'extended', position: 'above', slope: 'rising' },
    }))
    expect(screen.getByTestId('chart-pbg-badge').textContent).toBe('연장')
    expect(screen.getByTestId('chart-pbg-weekly30').textContent).toBe('30↑')
  })

  it('none 배지는 없고 위치 표지만 있다', () => {
    renderCell(makeStock({
      price_badge: { level: 'none', position: 'equal', slope: 'flat' },
    }))
    expect(screen.queryByTestId('chart-pbg-badge')).toBeNull()
    expect(screen.getByTestId('chart-pbg-weekly30').textContent).toBe('30=')
  })

  it('결측(level null)은 "—" 배지다', () => {
    renderCell(makeStock({
      price_badge: { level: null, position: null, slope: null },
    }))
    expect(screen.getByTestId('chart-pbg-badge').textContent).toBe('—')
    expect(screen.queryByTestId('chart-pbg-weekly30')).toBeNull()
  })

  it('배지 데이터가 없으면 기존 머리글과 같다(pbg 요소 0건)', () => {
    const { container } = renderCell(makeStock())
    expect(container.querySelector('[data-testid="chart-pbg-badge"]')).toBeNull()
    expect(container.querySelector('[data-testid="chart-pbg-weekly30"]')).toBeNull()
    expect(screen.getByText(/RS등급 76/)).toBeInTheDocument()
  })
})

describe('ChartGrid — 배지 페치는 mount 당 1회다 (AC-PBG-013 대조 단언)', () => {
  beforeEach(() => {
    vi.mocked(fetchStageOverview).mockClear()
  })

  it('종목 4개를 렌더링해도 fetchStageOverview 는 1회다(셀마다 추가 요청 없음)', async () => {
    const stocks = [1, 2, 3, 4].map((i) =>
      makeStock({ code: `00000${i}`, name: `종목${i}`,
        price_badge: { level: 'overheated', position: 'above', slope: 'rising' } }))
    const { container } = render(
      <ChartGrid filterResults={stocks} onSelectStock={vi.fn()} />,
    )
    // 비동기 페치 완료 대기.
    await Promise.resolve()
    await Promise.resolve()
    // 셀 4개가 실제로 그려졌는지 확인 — 같은 응답 한 번으로 배지를 받는다.
    expect(container.querySelectorAll('.chart-cell').length).toBe(4)
    expect(vi.mocked(fetchStageOverview).mock.calls.length).toBe(1)
  })
})
