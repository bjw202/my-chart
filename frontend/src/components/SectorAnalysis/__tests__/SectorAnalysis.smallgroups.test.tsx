// SPEC-SECTOR-SMALL-GROUPS-001 — AC-SSG-012 시험(부모 컨테이너 렌더 — 웨이브 3 교훈).
// SectorAnalysis 가 minor ranking 응답(tv 키 포함 excluded[])으로 렌더되면 표의 제외
// 블록에 칩이 나타난다. 이 시험은 배선 회귀 감시자다: SectorAnalysis.tsx 의
// excluded prop 전달이 끊기면(예: [] 로 바뀌면) 실패한다.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactElement } from 'react'
import type { SectorRankItem, SectorRankingResponse, ExcludedSector } from '../../../types/market'

const mockFetchSectorRanking = vi.fn()
const mockFetchMarketOverview = vi.fn()
vi.mock('../../../api/market', () => ({
  fetchSectorRanking: (...args: unknown[]) => mockFetchSectorRanking(...(args as [])),
  fetchMarketOverview: (...args: unknown[]) => mockFetchMarketOverview(...(args as [])),
}))

vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: vi.fn(), intent: null }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({
    selectedSector: null,
    selectSector: vi.fn(),
    clearSector: vi.fn(),
    sectorScopeFollow: true,
    setSectorScopeFollow: vi.fn(),
  }),
}))

const mockFetchSectorDetail = vi.fn()
vi.mock('../../../api/sectors', () => ({
  fetchSectorDetail: (...args: unknown[]) => mockFetchSectorDetail(...(args as [])),
  fetchSectors: vi.fn(async () => []),
}))

// 차트 컴포넌트는 목으로 — 이 시험의 대상은 제외 블록 배선이다.
vi.mock('../BubbleChart', () => ({
  BubbleChart: vi.fn((): ReactElement => <div data-testid="bubble-chart-mock" />),
}))
vi.mock('../RRGChart', () => ({
  RRGChart: vi.fn((): ReactElement => <div data-testid="rrg-chart-mock" />),
}))
vi.mock('../BumpChart', () => ({
  BumpChart: vi.fn((): ReactElement => <div data-testid="bump-chart-mock" />),
}))

import { SectorAnalysis } from '../SectorAnalysis'
import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'
import { MarketProvider } from '../../../contexts/MarketContext'

function sector(name: string, rank: number, parentMajor?: string): SectorRankItem {
  return {
    name,
    stock_count: 10,
    returns: { w1: 1, m1: 2, m3: 3 },
    excess_returns: { w1: 0.5, m1: 1.5, m3: 2.5 },
    rs_avg: 50,
    rs_top_pct: 20,
    nh_pct: 10,
    stage2_pct: 30,
    composite_score: 60,
    rank,
    rank_change: 0,
    ...(parentMajor !== undefined ? { parent_major: parentMajor } : {}),
  }
}

// AC-SSG-012 — tv 키를 가진 excluded 항목(생명보험: 배수 1.45·대장 삼성생명).
const lifeInsurance: ExcludedSector = {
  sector: '생명보험', reason: 'insufficient_members', count: 3,
  tv_leader_name: { value: '삼성생명', reason: null },
  tv_top1_share: { value: 70.63, reason: null },
  tv_concentrated: false,
  tv_single_member: false,
  tv_breadth_5d: { value: 100.0, reason: null },
  tv_multiple_5d_60d: { value: 1.45, reason: null },
  group_action: true,
  tv_share_change_1w: { value: 0.2, reason: null },
}

const MAJOR_RANKING: SectorRankingResponse = {
  date: '2026-08-11',
  sectors: [sector('Auto', 1), sector('반도체', 2)],
  excluded: [{ sector: '패션', reason: 'excess_return_missing', count: 5 }],
}

const MINOR_RANKING: SectorRankingResponse = {
  date: '2026-08-11',
  group_by: 'minor',
  sectors: [sector('자동차부품', 1, 'Auto'), sector('메모리반도체', 2, '반도체')],
  excluded: [lifeInsurance],
}

describe('AC-SSG-012 — SectorAnalysis 배선: excluded tv 칩이 표 제외 블록에 나타난다', () => {
  beforeEach(() => {
    mockFetchSectorRanking.mockReset()
    mockFetchMarketOverview.mockReset()
    // 같은 목이 두 단위 요청을 모두 답한다 — 토글 후 재조회도 이 목이 답는다.
    mockFetchSectorRanking.mockImplementation(async () => MINOR_RANKING)
    mockFetchSectorRanking.mockResolvedValueOnce(MAJOR_RANKING)
    mockFetchMarketOverview.mockResolvedValue({})
  })

  it('minor 응답으로 렌더하면 제외 블록에 excluded-tv-multiple 칩이 나타난다', async () => {
    const user = userEvent.setup()
    render(
      <AnalysisParamsProvider><DataLoadProvider>
        <MarketProvider>
          <SectorAnalysis />
        </MarketProvider>
      </DataLoadProvider></AnalysisParamsProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('group-toggle')).toBeInTheDocument())
    // minor 로 전환 — t51 단위 게이트를 지나 재조회된 응답이 표·제외 블록을 그린다.
    await user.click(screen.getByTestId('group-toggle-minor'))
    await waitFor(() => {
      expect(screen.getByTestId('excluded-sector-tv-chips')).toBeInTheDocument()
    })
    const chips = screen.getByTestId('excluded-sector-tv-chips')
    expect(chips.textContent).toContain('1.45배')
    expect(chips.textContent).toContain('삼성생명')
    expect(chips.textContent).toContain('n=3')
  })
})
