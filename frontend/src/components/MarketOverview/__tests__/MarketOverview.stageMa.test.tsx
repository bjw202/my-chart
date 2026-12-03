// AC-S30-013 (REQ-S30-014) — MarketOverview도 전역 stageMa를 쓴다(부모 배선).
// AnalysisParamsProvider 안에서 렌더, localStorage 선주입(30) → 첫 호출부터 30이고
// WeeklyHighlights의 Stage 2 숫자는 30주 응답 distribution.stage2다.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { AnalysisParamsProvider, useAnalysisParams } from '../../../contexts/AnalysisParamsContext'

vi.mock('../MarketPhaseCard', () => ({
  MarketPhaseCard: () => <div data-testid="market-phase-card">MarketPhaseCard</div>,
}))
vi.mock('../BreadthChart', () => ({
  BreadthChart: () => <div data-testid="breadth-chart">BreadthChart</div>,
}))
vi.mock('../MiniHeatmap', () => ({
  MiniHeatmap: () => <div data-testid="mini-heatmap">MiniHeatmap</div>,
}))
vi.mock('../TreemapHeatmap', () => ({
  TreemapHeatmap: () => <div data-testid="treemap-heatmap">TreemapHeatmap</div>,
}))
vi.mock('../WeeklyHighlights', () => ({
  WeeklyHighlights: ({ stage2Count }: { stage2Count: number | null }) => (
    <div data-testid="weekly-highlights">{String(stage2Count)}</div>
  ),
}))

const mockNavigate = vi.fn()
const mockSelectSector = vi.fn()

vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: mockNavigate }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({ selectSector: mockSelectSector }),
}))

const mockOverview = {
  kospi: { close: 2700, chg_1w: 1.5, sma50: 2650, sma200: 2600, sma50_slope: 0.1, sma200_slope: 0.05 },
  kosdaq: { close: 850, chg_1w: -0.5, sma50: 840, sma200: 820, sma50_slope: -0.02, sma200_slope: 0.01 },
  breadth: {
    kospi: { pct_above_sma50: 65, pct_above_sma200: 72, nh_nl_ratio: 1.5, nh_nl_diff: 50, ad_ratio: 0.6, breadth_score: 70 },
    kosdaq: { pct_above_sma50: 55, pct_above_sma200: 60, nh_nl_ratio: 1.2, nh_nl_diff: 30, ad_ratio: 0.55, breadth_score: 58 },
  },
  cycle: { phase: 'bull' as const, choppy: false, criteria: [], confidence: 0.8 },
  breadth_history: [],
  sector_alerts: [],
}

let mockMarketState = {
  overview: mockOverview as typeof mockOverview | null,
  sectorRanking: null,
  loading: false,
  error: null as string | null,
}

vi.mock('../../../contexts/MarketContext', () => ({
  useMarket: () => mockMarketState,
}))

vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(),
}))

import { fetchStageOverview } from '../../../api/stage'
import { MarketOverview } from '../MarketOverview'

// Provider 값 변경 트리거 — 전역 토글 경로 시뮬레이션(REQ-S30-014).
function StageMaSetter({ value }: { value: 30 | 40 }): React.ReactElement {
  const { setStageMa } = useAnalysisParams()
  return (
    <button data-testid={`set-stage-ma-${value}`} onClick={() => setStageMa(value)}>
      set {value}
    </button>
  )
}

const MO = () => (
  <AnalysisParamsProvider>
    <StageMaSetter value={40} />
    <MarketOverview />
  </AnalysisParamsProvider>
)

describe('AC-S30-013 — MarketOverview는 전역 stageMa를 쓴다(부모 배선)', () => {
  beforeEach(() => {
    window.localStorage.clear()
    mockMarketState = {
      overview: mockOverview as typeof mockOverview,
      sectorRanking: null,
      loading: false,
      error: null,
    }
    vi.clearAllMocks()
  })
  afterEach(() => {
    window.localStorage.clear()
  })

  it('저장값 30이면 첫 호출이자 유일한 호출이 fetchStageOverview(undefined, 30)이다', async () => {
    window.localStorage.setItem('mychart.stageMa', '30')
    vi.mocked(fetchStageOverview).mockResolvedValue({
      distribution: { stage1: 0, stage2: 432, stage3: 0, stage4: 0, total: 432 },
    } as Awaited<ReturnType<typeof fetchStageOverview>>)
    render(MO())
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenCalledTimes(1)
    })
    expect(fetchStageOverview).toHaveBeenNthCalledWith(1, undefined, 30)
    // WeeklyHighlights의 Stage 2 숫자 = 30주 응답 distribution.stage2.
    await waitFor(() => {
      expect(screen.getByTestId('weekly-highlights').textContent).toBe('432')
    })
  })

  it('Provider 값이 40으로 바뀌면 재조회한다', async () => {
    window.localStorage.setItem('mychart.stageMa', '30')
    vi.mocked(fetchStageOverview).mockResolvedValue({
      distribution: { stage1: 0, stage2: 85, stage3: 0, stage4: 0, total: 85 },
    } as Awaited<ReturnType<typeof fetchStageOverview>>)
    const { rerender } = render(
      <AnalysisParamsProvider>
        <StageMaSetter value={40} />
        <MarketOverview />
      </AnalysisParamsProvider>,
    )
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenCalledTimes(1)
    })
    rerender(
      <AnalysisParamsProvider>
        <StageMaSetter value={40} />
        <MarketOverview />
      </AnalysisParamsProvider>,
    )
    fireEvent.click(screen.getByTestId('set-stage-ma-40'))
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(2, undefined, 40)
    })
    await waitFor(() => {
      expect(screen.getByTestId('weekly-highlights').textContent).toBe('85')
    })
  })
})
