// AC-S30-013 (REQ-S30-014) — ChartGrid도 전역 stageMa를 쓴다(부모 배선).
// AnalysisParamsProvider 안에서 렌더, localStorage 선주입(30) → 첫 호출부터 30이고
// Provider 값이 바뀌면 재조회한다. 셀 배지 S{n}은 30주 응답 값을 그린다.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { AnalysisParamsProvider, useAnalysisParams } from '../../../contexts/AnalysisParamsContext'

vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(() => Promise.resolve({ all_stocks: [] })),
}))
vi.mock('../../../api/screen', () => ({
  screenStocks: vi.fn(() => Promise.resolve({ sectors: [] })),
}))
vi.mock('../../../hooks/useChartGrid', () => ({
  // filterResults 를 그대로 visibleStocks 로 돌려준다 — 셀 배지 단언이 응답 값을
  // 보려면 종목이 그려져야 한다.
  useChartGrid: vi.fn((stocks: unknown[]) => ({
    currentPage: 0, gridSize: 4, totalPages: 1,
    visibleStocks: stocks, goToPage: vi.fn(), toggleGridSize: vi.fn(),
  })),
}))
vi.mock('../../../hooks/useScrollSync', () => ({
  useScrollSync: vi.fn(() => ({ onPageChange: vi.fn() })),
}))
vi.mock('../../../contexts/NavigationContext', () => ({
  useNavigation: () => ({ selectedIndex: -1 }),
}))
vi.mock('../ChartCell', () => ({
  ChartCell: ({ stock }: { stock: { code: string; stage?: number | null } }) => (
    <div data-testid={`chart-cell-${stock.code}`} data-stage={String(stock.stage)} />
  ),
}))
vi.mock('../StockSearchBox', () => ({
  StockSearchBox: vi.fn(() => <div data-testid="stock-search-box" />),
}))
vi.mock('../../../contexts/ScreenContext', () => ({
  useScreen: vi.fn(() => ({
    filters: {}, results: null, loading: false, error: null,
    applyFilters: vi.fn(() => Promise.resolve()), updateFilters: vi.fn(),
    clearResults: vi.fn(), visibleCount: null, publishVisibleCount: vi.fn(),
  })),
}))
vi.mock('../../../contexts/TabContext', () => ({
  useTab: vi.fn(() => ({ activeTab: 'chart-grid', setActiveTab: vi.fn() })),
  useNavIntent: vi.fn(() => ({ intent: null, navigate: vi.fn() })),
}))

import { fetchStageOverview } from '../../../api/stage'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { ChartGrid } from '../ChartGrid'
import type { StockItem } from '../../../types/stock'
import type { StageOverviewResponse } from '../../../types/stage'

const SAMPLE_STOCK: StockItem = {
  code: '005930',
  name: '삼성전자',
  market: 'KOSPI',
  sector: 'IT',
  price: 75000,
  change: 1.5,
} as unknown as StockItem

// Provider 값 변경 트리거 — 토글은 StockExplorer 헤더에 있으므로 이 시험은
// 전역 값 변경(같은 컨텍스트 경로)을 이 트리거로 시뮬레이션한다(REQ-S30-014).
function StageMaSetter({ value }: { value: 30 | 40 }): React.ReactElement {
  const { setStageMa } = useAnalysisParams()
  return (
    <button data-testid={`set-stage-ma-${value}`} onClick={() => setStageMa(value)}>
      set {value}
    </button>
  )
}

function stageData(stageMa: 30 | 40): StageOverviewResponse {
  return {
    distribution: { stage1: 0, stage2: 0, stage3: 0, stage4: 0, total: 0 },
    by_sector: [],
    stage2_candidates: [],
    all_stocks: [
      {
        code: '005930', name: '삼성전자', market: 'KOSPI', sector_major: 'IT',
        sector_minor: '반도체', stage: stageMa === 30 ? 2 : 4, stage_detail: 'Stage 2',
        rs_12m: 75, chg_1m: 1, volume_ratio: 1, close: 100,
        sma50: 90, sma200: 80,
      },
    ],
  }
}

function renderGridWith(stageMaInitial: 30 | 40): void {
  window.localStorage.setItem('mychart.stageMa', String(stageMaInitial))
  render(
    <AnalysisParamsProvider>
      <StageMaSetter value={30} />
      <StageMaSetter value={40} />
      <ChartGrid filterResults={[SAMPLE_STOCK]} injectedStock={null} onSelectStock={vi.fn()} />
    </AnalysisParamsProvider>,
  )
}

describe('AC-S30-013 — ChartGrid는 전역 stageMa를 쓴다(부모 배선)', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.clearAllMocks()
  })
  afterEach(() => {
    window.localStorage.clear()
  })

  it('저장값 30이면 첫 호출이자 유일한 호출이 fetchStageOverview(undefined, 30)이다', async () => {
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData(30))
    renderGridWith(30)
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenCalledTimes(1)
    })
    expect(fetchStageOverview).toHaveBeenNthCalledWith(1, undefined, 30)
  })

  it('셀 배지 S{n}은 30주 응답의 stage 값을 그린다', async () => {
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData(30))
    renderGridWith(30)
    await waitFor(() => {
      const cell = screen.queryByTestId('chart-cell-005930')
      expect(cell).not.toBeNull()
    })
    const cell = screen.getByTestId('chart-cell-005930')
    await waitFor(() => {
      expect(cell.getAttribute('data-stage')).toBe('2') // 30주 응답 값
    })
  })

  it('Provider 값이 40으로 바뀌면 재조회한다', async () => {
    window.localStorage.setItem('mychart.stageMa', '30') // 초기 30 → 클릭 뒤 40 전환
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData(30))
    render(
      <AnalysisParamsProvider>
        <StageMaSetter value={40} />
        <ChartGrid filterResults={[]} injectedStock={null} onSelectStock={vi.fn()} />
      </AnalysisParamsProvider>,
    )
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenCalledTimes(1)
    })
    // Provider 내부 값 변경 → ChartGrid effect 가 stageMa 를 의존해 재조회.
    fireEvent.click(screen.getByTestId('set-stage-ma-40'))
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(2, undefined, 40)
    })
  })
})
