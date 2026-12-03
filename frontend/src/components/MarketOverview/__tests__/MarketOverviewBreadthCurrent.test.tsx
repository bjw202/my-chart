// aside 리뷰 F22 — Breadth 차트 상단 숫자는 현재 값(breadth.kospi)을 보인다.
// 상단 숫자가 breadth_history 마지막 점(완료된 주)을 읽어 진행 중인 주의 현재 값과
// 달랐던 결함의 재현 시험이다. 이력 마지막 점과 현재 값이 다른 응답으로 부모
// (MarketOverview)를 렌더해 상단 숫자가 현재 값인지 단언한다. 차트 선(canvas 시리즈)
// 은 완료 주 그대로 두므로, 여기서는 상단 범례 숫자·기준일·설명 툴팁만 본다.
// lightweight-charts는 jsdom에 Canvas가 없어 모의한다(BreadthChart.test.tsx와 같은 처리).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'

// SPEC-STAGE-MA-001 (acceptance §2.3 예외 행) — 컴포넌트가 전역 stageMa 를 직접 읽게
// 되어 Provider 밖 렌더는 useAnalysisParams 모의로 대체한다(기본 40주).
vi.mock('../../../contexts/AnalysisParamsContext', () => ({
  useAnalysisParams: vi.fn(() => ({ stageMa: 40, setStageMa: vi.fn() })),
}))

vi.mock('lightweight-charts', () => {
  const mockLineSeries = { setData: vi.fn(), createPriceLine: vi.fn() }
  const mockChart = {
    addLineSeries: vi.fn().mockReturnValue(mockLineSeries),
    remove: vi.fn(),
    applyOptions: vi.fn(),
    timeScale: vi.fn().mockReturnValue({ fitContent: vi.fn() }),
  }
  return { createChart: vi.fn().mockReturnValue(mockChart), LineStyle: { Dashed: 1 } }
})

vi.mock('../MarketPhaseCard', () => ({
  MarketPhaseCard: () => <div data-testid="market-phase-card">MarketPhaseCard</div>,
}))
vi.mock('../MiniHeatmap', () => ({ MiniHeatmap: () => <div data-testid="mini-heatmap" /> }))
vi.mock('../TreemapHeatmap', () => ({ TreemapHeatmap: () => <div data-testid="treemap-heatmap" /> }))
vi.mock('../WeeklyHighlights', () => ({
  WeeklyHighlights: () => <div data-testid="weekly-highlights" />,
}))

vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: vi.fn() }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({ selectSector: vi.fn() }),
}))

// MarketContext 모의 — 변수로 넣어 시험마다 바꾼다(MarketOverview.test.tsx와 같은 방식).
let mockMarketState: {
  overview: unknown
  sectorRanking: unknown
  loading: boolean
  error: string | null
} = { overview: null, sectorRanking: null, loading: false, error: null }

vi.mock('../../../contexts/MarketContext', () => ({
  useMarket: () => mockMarketState,
}))

// 이력 마지막 점(완료된 주 2026-11-27)과 현재 값(진행 중인 주, breadth.kospi)이
// 다른 응답 — 결함 재현의 핵심 조건이다.
const mockOverview = {
  kospi: { close: 2700, chg_1w: 1.5, sma50: 2650, sma200: 2600, sma50_slope: 0.1, sma200_slope: 0.05 },
  kosdaq: null,
  breadth: {
    kospi: {
      pct_above_sma50: 65.5, pct_above_sma200: 70.2, nh_nl_ratio: 1.15,
      nh_nl_diff: 120, ad_ratio: 1.4, breadth_score: 72.4,
    },
    kosdaq: null,
  },
  cycle: { phase: 'bull' as const, choppy: false, criteria: [], confidence: 0.8 },
  breadth_history: [
    { date: '2026-11-20', pct_above_sma50: 44.0, nh_nl_ratio: 0.52, breadth_score: 50.0 },
    { date: '2026-11-27', pct_above_sma50: 40.5, nh_nl_ratio: 0.38, breadth_score: 46.0 },
  ],
  // 응답 루트에 있는 날짜 필드 — 상단 현재 값의 기준일 후보(일봉 t−5 창 마지막 거래일).
  w1_definition_id: 'trading_days_5',
  w1_label: '최근 5거래일',
  w1_window_start: '2026-11-25',
  w1_window_end: '2026-12-01',
}

import { MarketOverview } from '../MarketOverview'

describe('F22 — Breadth 상단 숫자는 현재 값(breadth.kospi)이다', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockMarketState = { overview: mockOverview, sectorRanking: null, loading: false, error: null }
  })

  it('범례 숫자가 이력 마지막 점(40.5%)이 아니라 현재 값(65.5%)이다', () => {
    render(<MarketOverview />)
    const legend = screen.getByTestId('breadth-legend')
    expect(legend.textContent).toContain('65.5%')
    expect(legend.textContent).not.toContain('40.5%')
  })

  it('Breadth Score·NH-NL Ratio도 현재 값(72.4·1.15)이다', () => {
    render(<MarketOverview />)
    const legend = screen.getByTestId('breadth-legend')
    expect(legend.textContent).toContain('72.4')
    expect(legend.textContent).toContain('1.15')
    expect(legend.textContent).not.toContain('46.0')
    expect(legend.textContent).not.toContain('0.38')
  })

  it('현재 값의 기준일(w1_window_end)을 함께 보인다', () => {
    render(<MarketOverview />)
    expect(document.querySelector('.breadth-chart-title')?.textContent).toContain('2026-12-01')
  })

  it('상단 숫자와 차트 마지막 점이 다를 수 있다는 설명 툴팁이 있다', () => {
    render(<MarketOverview />)
    const legend = screen.getByTestId('breadth-legend')
    const tip = legend.getAttribute('title') ?? ''
    expect(tip).toContain('현재 값')
    expect(tip).toContain('다를 수')
  })
})
