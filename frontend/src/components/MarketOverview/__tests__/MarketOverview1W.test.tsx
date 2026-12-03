// SPEC-DATA-FRESHNESS-001 — 시장 개요 1W 표면(AC-DFR-010, 011 지수 결측, 012).
// 컨테이너 렌더 규칙: MarketOverview(컨테이너)를 렌더해 응답 필드가 자식에 닿는지 판정한다.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'

// SPEC-STAGE-MA-001 (acceptance §2.3 예외 행) — 컴포넌트가 전역 stageMa 를 직접 읽게
// 되어 Provider 밖 렌더는 useAnalysisParams 모의로 대체한다(기본 40주).
vi.mock('../../../contexts/AnalysisParamsContext', () => ({
  useAnalysisParams: vi.fn(() => ({ stageMa: 40, setStageMa: vi.fn() })),
}))

vi.mock('../BreadthChart', () => ({ BreadthChart: () => <div data-testid="breadth-chart" /> }))
vi.mock('../WeeklyHighlights', () => ({ WeeklyHighlights: () => <div data-testid="weekly-highlights" /> }))
// MiniHeatmap·TreemapHeatmap은 자식 단위가 아니라 컨테이너 배선 판정 대상이라 실제 컴포넌트를 렌더한다.
// MarketPhaseCard도 실제 컴포넌트(지수 결측 "—"와 툴팁을 화면에서 읽는다).
vi.mock('echarts-for-react', () => ({ default: () => <div data-testid="echarts-stub" /> }))
vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: vi.fn(), intent: null }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({ selectSector: vi.fn() }),
}))

let mockMarketState = {
  overview: null as unknown,
  sectorRanking: null as unknown,
  loading: false,
  error: null as string | null,
  refresh: vi.fn(),
}
vi.mock('../../../contexts/MarketContext', () => ({
  useMarket: () => mockMarketState,
}))

import { MarketOverview } from '../MarketOverview'
import type { MarketOverviewResponse } from '../../../types/market'

const OVERVIEW_BASE = {
  kospi: { close: 2700, chg_1w: null, sma50: 2650, sma200: 2600, sma50_slope: 0.1, sma200_slope: 0.05 },
  kosdaq: null,
  breadth: {
    kospi: { pct_above_sma50: 65, pct_above_sma200: 72, nh_nl_ratio: 1.5, nh_nl_diff: 50, ad_ratio: 0.6, breadth_score: 70 },
    kosdaq: null,
  },
  cycle: { phase: 'bull', choppy: false, criteria: [], confidence: 0.8 },
  breadth_history: [],
  // REQ-DFR-009/011 — 지수 카드 1W 정의·구간(D1=A).
  w1_definition_id: 'trading_days_5',
  w1_label: '종목 1W(일봉 t−5 세션)',
  w1_window_start: '2026-11-24',
  w1_window_end: '2026-12-01',
} as unknown as MarketOverviewResponse

const RANKING = {
  date: '2026-12-01',
  sectors: [
    { name: '반도체', stock_count: 10, returns: { w1: 2.5, m1: 5, m3: 8 }, excess_returns: { w1: 1, m1: 2, m3: 3 },
      rs_avg: 60, rs_top_pct: 30, nh_pct: 20, stage2_pct: 40, composite_score: 70, rank: 1, rank_change: null },
  ],
  w1_definition_id: 'anchor_7d',
  w1_label: '섹터 1W(7일 기준)',
  w1_window_start: '2026-11-24',
  w1_window_end: '2026-12-01',
}

beforeEach(() => {
  mockMarketState = { overview: OVERVIEW_BASE, sectorRanking: RANKING, loading: false, error: null, refresh: vi.fn() }
})

describe('AC-DFR-011 지수 카드 결측', () => {
  it('index_prices 부재(chg_1w null)면 "—"와 이유 툴팁이고 +0.0%가 없다', () => {
    render(<MarketOverview />)
    const kospi = screen.getByTestId('index-chg-kospi')
    expect(kospi.textContent).toBe('—')
    expect(kospi.getAttribute('title')).toBe('지수 일봉 데이터 없음')
    expect(kospi.getAttribute('data-missing')).toBe('true')
    expect(screen.queryByText(/\+0\.0%/)).toBeNull()
  })

  it('지수 1W 값이 있으면 정의·구간 툴팁이 붙는다', () => {
    mockMarketState = {
      ...mockMarketState,
      overview: {
        ...OVERVIEW_BASE,
        kospi: { ...OVERVIEW_BASE.kospi, chg_1w: 2.3 },
      } as unknown as MarketOverviewResponse,
    }
    render(<MarketOverview />)
    const kospi = screen.getByTestId('index-chg-kospi')
    expect(kospi.textContent).toContain('+2.3%')
    expect(kospi.getAttribute('title')).toContain('종목 1W(일봉 t−5 세션)')
    expect(kospi.getAttribute('title')).toContain('2026-11-24')
    expect(kospi.getAttribute('title')).toContain('2026-12-01')
  })
})

describe('AC-DFR-012 미니 히트맵 섹터 라벨', () => {
  it('Sector Performance (1W) 제목의 툴팁에 섹터 정의·구간이 보인다', () => {
    render(<MarketOverview />)
    const title = screen.getByText('Sector Performance (1W)')
    expect(title.getAttribute('title')).toContain('섹터 1W(7일 기준)')
    expect(title.getAttribute('title')).toContain('2026-11-24')
    expect(title.getAttribute('title')).toContain('2026-12-01')
  })
})
