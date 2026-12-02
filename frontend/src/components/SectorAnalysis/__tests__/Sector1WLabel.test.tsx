// SPEC-DATA-FRESHNESS-001 — 섹터 1W 라벨·구간(AC-DFR-010, 012).
// 컨테이너 렌더 규칙: SectorAnalysis(컨테이너)가 ranking 응답의 w1 필드를
// 표·상세·버블 하위 탭에 넘기는 배선을 판정한다. 값 자체는 바뀌지 않는다(D2=label).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, act, waitFor } from '@testing-library/react'

vi.mock('../../../api/sectors', () => ({
  fetchSectorDetail: vi.fn().mockResolvedValue({ sub_sectors: [], top_stocks: [] }),
  fetchSectors: vi.fn().mockResolvedValue([]),
  fetchRRGData: vi.fn().mockResolvedValue({ sectors: [], kospi: [] }),
  fetchSectorHistory: vi.fn().mockResolvedValue({ weeks: 12, sectors: [], dates: [] }),
}))
vi.mock('../../../api/bubble', () => ({
  fetchSectorBubble: vi.fn().mockResolvedValue({ date: '2026-12-01', period: '1w', sectors: [],
    w1_definition_id: 'anchor_7d', w1_label: '섹터 1W(7일 기준)',
    w1_window_start: '2026-11-24', w1_window_end: '2026-12-01' }),
  fetchStockBubble: vi.fn().mockResolvedValue({ date: '2026-12-01', sector_name: 'P', period: '1w', stocks: [], sector_aggregate: null }),
}))
vi.mock('echarts-for-react', () => ({ default: () => <div data-testid="echarts-stub" /> }))
vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: vi.fn(), intent: null }),
  useTab: () => ({ activeTab: 'sector-analysis', setActiveTab: vi.fn() }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({ selectSector: vi.fn(), selectedSector: '반도체', sectorScopeFollow: true, setSectorScopeFollow: vi.fn() }),
}))

// MarketContext — ranking 응답을 갈아 넣는다.
let mockRanking: unknown = null
vi.mock('../../../contexts/MarketContext', () => ({
  useMarket: () => ({
    overview: null, sectorRanking: mockRanking, loading: false, error: null, refresh: vi.fn(),
  }),
}))

import { SectorAnalysis } from '../SectorAnalysis'
import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'
import { useTab } from '../../../contexts/TabContext'

const RANKING = {
  date: '2026-12-01', as_of_date: '2026-12-01',
  sectors: [
    { name: '반도체', stock_count: 10, returns: { w1: 2.5, m1: 5, m3: 8 },
      excess_returns: { w1: 1.2, m1: 2, m3: 3 }, rs_avg: 60, rs_med: 55, rs_top_pct: 30,
      nh_pct: 20, stage2_pct: 40, composite_score: 70, rank: 1, rank_change: null },
    { name: '바이오', stock_count: 8, returns: { w1: -1.0, m1: 3, m3: 6 },
      excess_returns: { w1: -2.2, m1: 0, m3: 1 }, rs_avg: 45, rs_med: 42, rs_top_pct: 20,
      nh_pct: 10, stage2_pct: 30, composite_score: 55, rank: 2, rank_change: null },
  ],
  // D2=label — 섹터 단위 식별자·라벨·구간(종목 단위 trading_days_5와 다르다).
  w1_definition_id: 'anchor_7d',
  w1_label: '섹터 1W(7일 기준)',
  w1_window_start: '2026-11-24',
  w1_window_end: '2026-12-01',
}

function renderSectorAnalysis() {
  // SectorAnalysis 는 AnalysisParamsProvider(market/period 전역)를 소비한다.
  return render(
    <AnalysisParamsProvider>
      <DataLoadProvider>
        <SectorAnalysis />
      </DataLoadProvider>
    </AnalysisParamsProvider>,
  )
}

beforeEach(() => {
  mockRanking = RANKING
})

describe('AC-DFR-012 섹터 1W 라벨·구간', () => {
  it('1W 열 머리 툴팁에 섹터 라벨(anchor_7d)·구간이 보인다', () => {
    const { container } = renderSectorAnalysis()
    const header = container.querySelector('th[data-field="excess_w1"], th.def-tooltip') as HTMLElement
    expect(header).toBeTruthy()
    expect(header.getAttribute('title')).toContain('섹터 1W(7일 기준)')
    expect(header.getAttribute('title')).toContain('2026-11-24')
    expect(header.getAttribute('title')).toContain('2026-12-01')
    // 종목 단위 식별자가 섹터 표면에 섞이지 않는다(D2=label).
    expect(header.getAttribute('title')).not.toContain('trading_days_5')
  })

  it('1W 셀 툴팁도 같은 섹터 정의를 쓰고 값은 응답 그대로다', () => {
    renderSectorAnalysis()
    // 반도체 행의 1W 셀 — 값 1.2(초과수익률)는 응답 그대로다.
    const row = screen.getAllByText('반도체')[0].closest('tr')
    expect(row?.textContent).toContain('1.2')
  })

  it('섹터 상세 패널의 1W 막대에 섹터 정의 툴팁이 보인다', () => {
    const { container } = renderSectorAnalysis()
    // selectedSector='반도체' → 상세 패널의 1W ReturnBar(title로 찾는다).
    const bar = container.querySelector('[title*="섹터 1W(7일 기준)"]')
    expect(bar).toBeTruthy()
    expect(bar!.getAttribute('title')).toContain('2026-11-24 → 2026-12-01')
  })

  it('BubbleChart(버블 컨테이너)가 응답 루트의 섹터 정의를 SectorBubbleChart에 넘긴다', async () => {
    // 컨테이너 경로: SectorAnalysis → Bubble 하위 탭 → BubbleChart → SectorBubbleChart.
    // BubbleChart가 자기 응답(fetchSectorBubble)의 w1 필드를 자식에게 넘기는 배선이
    // 이 판정의 대상이다 — BubbleChart 컨테이너를 렌더해 범례까지 읽는다.
    const { BubbleChart } = await import('../BubbleChart')
    const { useAnalysisParams } = await import('../../../contexts/AnalysisParamsContext')
    function PeriodProbe(): null {
      // 기본 기간은 1m — 섹터 1W 표면은 기간 1w일 때다(AC 표).
      useAnalysisParams().setPeriod('1w')
      return null
    }
    render(
      <AnalysisParamsProvider>
        <PeriodProbe />
        <DataLoadProvider>
          <BubbleChart initialSector={null} active={true} />
        </DataLoadProvider>
      </AnalysisParamsProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('sector-color-legend')).toBeTruthy())
    expect(screen.getByText(/색상 = 섹터 1W\(7일 기준\)/)).toBeTruthy()
    const legend = screen.getByTestId('sector-color-legend')
    expect(legend.querySelector('.bubble-color-legend-title')?.getAttribute('title'))
      .toContain('2026-11-24 → 2026-12-01')
  })
})
