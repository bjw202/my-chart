// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M2) — AC-SMG-013·015·016 시험.
// SectorAnalysis 컨트롤 줄의 단위 토글(전역 상태), 중분류 행(이름 + parent_major),
// 제외 중분류 안내, 중분류 모드에서 RRG·버블·Bump 탭 비활성 + "대분류 전용" 안내.
// AC 본문대로 부모 컨테이너(SectorAnalysis)를 실제로 렌더해 관측한다(웨이브 3 교훈).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactElement } from 'react'
import type { SectorRankItem, SectorRankingResponse } from '../../../types/market'

const mockFetchSectorRanking = vi.fn()
const mockFetchMarketOverview = vi.fn()
vi.mock('../../../api/market', () => ({
  fetchSectorRanking: (...args: unknown[]) => mockFetchSectorRanking(...(args as [])),
  fetchMarketOverview: (...args: unknown[]) => mockFetchMarketOverview(...(args as [])),
}))

vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: vi.fn(), intent: null }),
}))
// AC-SMG-025 — 가변 선택 상태: 기본은 null(기존 단언 불변), AC-025 시험에서만 값을 넣는다.
const selectionState: { selectedSector: string | null } = { selectedSector: null }
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({
    selectedSector: selectionState.selectedSector,
    selectSector: (name: string) => { selectionState.selectedSector = name },
    clearSector: () => { selectionState.selectedSector = null },
    sectorScopeFollow: true,
    setSectorScopeFollow: vi.fn(),
  }),
}))

// AC-SMG-025 — 상세 조회 목: 단위별로 다른 대장 종목을 돌려준다(대분류 조선 vs 중분류 조선).
const mockFetchSectorDetail = vi.fn()
vi.mock('../../../api/sectors', () => ({
  fetchSectorDetail: (...args: unknown[]) => mockFetchSectorDetail(...(args as [])),
  fetchSectors: vi.fn(async () => []),
}))

// AC-SMG-016 — 차트 컴포넌트가 호출되지 않음을 단언하기 위해 세 차트를 목 컴포넌트로 둔다.
vi.mock('../BubbleChart', () => ({
  BubbleChart: vi.fn((): ReactElement => <div data-testid="bubble-chart-mock" />),
}))
vi.mock('../RRGChart', () => ({
  RRGChart: vi.fn((): ReactElement => <div data-testid="rrg-chart-mock" />),
}))
vi.mock('../BumpChart', () => ({
  BumpChart: vi.fn((): ReactElement => <div data-testid="bump-chart-mock" />),
}))

import { BubbleChart } from '../BubbleChart'
import { RRGChart } from '../RRGChart'
import { BumpChart } from '../BumpChart'
import { SectorAnalysis } from '../SectorAnalysis'
import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'
import { MarketProvider } from '../../../contexts/MarketContext'
import type { SectorDetailResponse } from '../../../types/sector'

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
    // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-004) — minor 응답 전용 키.
    ...(parentMajor !== undefined ? { parent_major: parentMajor } : {}),
  }
}

const MAJOR_RANKING: SectorRankingResponse = {
  date: '2026-08-11',
  sectors: [sector('Auto', 1), sector('반도체', 2), sector('조선', 3)],
  excluded: [{ sector: '패션', reason: 'excess_return_missing', count: 5 }],
}

const MINOR_RANKING: SectorRankingResponse = {
  date: '2026-08-11',
  group_by: 'minor',
  sectors: [sector('자동차부품', 1, 'Auto'), sector('메모리반도체', 2, '반도체'), sector('조선', 3, 'Auto')],
  excluded: [
    { sector: '디스플레이_소재', reason: 'insufficient_members', count: 4 },
    { sector: '라면', reason: 'insufficient_members', count: 3 },
  ],
}

function renderAnalysis(): void {
  mockFetchSectorRanking.mockImplementation(async () => {
    // 같은 목이 두 단위 요청을 모두 답한다 — 토글 후 재조회도 이 목이 답는다.
    return MINOR_RANKING
  })
  mockFetchSectorRanking.mockResolvedValueOnce(MAJOR_RANKING)
  mockFetchMarketOverview.mockResolvedValue({})
  render(
    <AnalysisParamsProvider><DataLoadProvider>
      <MarketProvider>
        <SectorAnalysis />
      </MarketProvider>
    </DataLoadProvider></AnalysisParamsProvider>,
  )
}

describe('AC-SMG-013 — Sector Analysis 컨트롤 줄의 단위 토글(전역 상태)', () => {
  beforeEach(() => {
    mockFetchSectorRanking.mockReset()
    mockFetchMarketOverview.mockReset()
    vi.mocked(BubbleChart).mockClear()
    vi.mocked(RRGChart).mockClear()
    vi.mocked(BumpChart).mockClear()
  })

  it('기본은 대분류 활성이고 중분류를 누르면 전역 상태가 minor 로 바뀐다', async () => {
    const user = userEvent.setup()
    renderAnalysis()
    await waitFor(() => expect(screen.getByTestId('group-toggle')).toBeInTheDocument())
    expect(screen.getByTestId('group-toggle-major').className).toContain('active')

    await user.click(screen.getByTestId('group-toggle-minor'))
    expect(screen.getByTestId('group-toggle-minor').className).toContain('active')
    expect(screen.getByTestId('group-toggle-major').className).not.toContain('active')
    // 같은 상태를 MarketContext 가 읽어 minor 로 재조회한다(REQ-SMG-011 전파).
    await waitFor(() => {
      expect(mockFetchSectorRanking).toHaveBeenLastCalledWith('all', '1m', 'minor')
    })
  })
})

describe('AC-SMG-015 — 중분류 행(이름 + parent_major)과 제외 안내', () => {
  beforeEach(() => {
    mockFetchSectorRanking.mockReset()
    mockFetchMarketOverview.mockReset()
  })

  it('중분류 모드에서 행에 중분류 이름과 parent_major 가 보이고 제외 중분류가 안내에 나온다', async () => {
    const user = userEvent.setup()
    renderAnalysis()
    // minor 로 전환 — 재조회된 응답이 중분류 행을 가져온다.
    await user.click(screen.getByTestId('group-toggle-minor'))
    await waitFor(() => {
      expect(mockFetchSectorRanking).toHaveBeenLastCalledWith('all', '1m', 'minor')
    })
    await waitFor(() => {
      expect(screen.getByText('자동차부품')).toBeInTheDocument()
    })
    const parents = screen.getAllByTestId('sector-parent-major')
    const parentTexts = parents.map(p => p.textContent ?? '')
    expect(parentTexts.join(' ')).toContain('Auto')
    expect(parentTexts.join(' ')).toContain('반도체')
    // 제외된 중분류 — 기존 제외 안내 경로(excluded prop)로 나온다.
    expect(screen.getByText('디스플레이_소재')).toBeInTheDocument()
    expect(screen.getByText('라면')).toBeInTheDocument()
  })
})

describe('AC-SMG-016 — 대분류 전용 뷰 비활성', () => {
  beforeEach(() => {
    mockFetchSectorRanking.mockReset()
    mockFetchMarketOverview.mockReset()
    vi.mocked(BubbleChart).mockClear()
    vi.mocked(RRGChart).mockClear()
    vi.mocked(BumpChart).mockClear()
  })

  it('중분류 모드에서 bubble·rrg·bump 탭은 비활성이고 "대분류 전용" 안내가 보이며 차트가 호출되지 않는다', async () => {
    const user = userEvent.setup()
    renderAnalysis()
    await waitFor(() => expect(screen.getByTestId('group-toggle')).toBeInTheDocument())

    await user.click(screen.getByTestId('group-toggle-minor'))
    expect(screen.getByTestId('major-only-notice')).toBeInTheDocument()
    expect(screen.getByTestId('subtab-bubble')).toBeDisabled()
    expect(screen.getByTestId('subtab-rrg')).toBeDisabled()
    expect(screen.getByTestId('subtab-bump')).toBeDisabled()
    expect(screen.getByTestId('subtab-table')).toBeEnabled()
    // 대분류 데이터를 중분류 라벨로 그리지 않는다 — 차트 컴포넌트 호출 0회.
    expect(vi.mocked(BubbleChart)).not.toHaveBeenCalled()
    expect(vi.mocked(RRGChart)).not.toHaveBeenCalled()
    expect(vi.mocked(BumpChart)).not.toHaveBeenCalled()
  })

  it('대분류 모드에서는 안내가 없고 탭이 활성이다', async () => {
    renderAnalysis()
    await waitFor(() => expect(screen.getByTestId('group-toggle')).toBeInTheDocument())
    expect(screen.queryByTestId('major-only-notice')).toBeNull()
    expect(screen.getByTestId('subtab-bubble')).toBeEnabled()
    expect(screen.getByTestId('subtab-rrg')).toBeEnabled()
    expect(screen.getByTestId('subtab-bump')).toBeEnabled()
  })
})

// AC-SMG-025 — 단위 전환 시 같은 이름의 대분류·중분류 상세가 캐시를 공유하지 않는다.
// 질의 키가 {sector, groupBy} 라 전환 때마다 해당 단위의 상세가 보인다(group_by 쿼리는
// minor에만 붙는다). 되돌림 RED: SectorDetailPanel 질의 키에서 groupBy 를 빼면 전환 뒤
// 이전 단위 상세가 남아 RED다.
describe('AC-SMG-025 — 동명 대·중 상세 캐시 분리', () => {
  beforeEach(() => {
    mockFetchSectorRanking.mockReset()
    mockFetchMarketOverview.mockReset()
    mockFetchSectorDetail.mockReset()
    selectionState.selectedSector = null
  })

  it('major → minor → major 전환 때 매번 해당 단위의 상세가 보인다', async () => {
    const user = userEvent.setup()
    // 대분류 조선과 중분류 조선 — 같은 이름, 다른 대장 종목.
    const majorDetail: SectorDetailResponse = {
      sector_name: '조선',
      sub_sectors: [{ name: '조선하위', stock_count: 5, stage1_count: 1, stage2_count: 2, stage3_count: 1, stage4_count: 1, rs_avg: 50, stage2_pct: 20 }],
      top_stocks: [{ code: '1', name: '대분류대장', rs_12m: 80, stage: 2 }],
    }
    const minorDetail: SectorDetailResponse = {
      sector_name: '조선',
      sub_sectors: [],
      top_stocks: [{ code: '2', name: '중분류대장', rs_12m: 70, stage: 2 }],
    }
    mockFetchSectorDetail.mockImplementation(async (_name: string, groupBy?: string) => {
      // 같은 시각에 도착한 ranking 단위로 답한다 — 호출부가 넘긴 groupBy 를 그대로 기록한다.
      return groupBy === 'minor' ? minorDetail : majorDetail
    })
    selectionState.selectedSector = '조선'
    renderAnalysis()
    await waitFor(() => expect(screen.getByTestId('group-toggle')).toBeInTheDocument())
    // 초기(major) 상세 — 대분류 대장이 보인다.
    await waitFor(() => expect(screen.getByText('대분류대장')).toBeInTheDocument())

    // minor 로 전환 — group_by 쿼리가 붙는 호출이 새로 나가고 중분류 상세로 바뀐다.
    await user.click(screen.getByTestId('group-toggle-minor'))
    await waitFor(() => expect(screen.getByText('중분류대장')).toBeInTheDocument())
    expect(mockFetchSectorDetail).toHaveBeenCalledWith('조선', 'minor')

    // major 로 되돌림 — 이전(minor) 단위 상세가 남지 않는다(키가 달라 캐시 분리 —
    // 되돌아온 major 조회는 같은 키 캐시 적중으로 올바른 단위 내용이 보인다).
    await user.click(screen.getByTestId('group-toggle-major'))
    await waitFor(() => expect(screen.getByText('대분류대장')).toBeInTheDocument())
    expect(screen.queryByText('중분류대장')).toBeNull()
    // 첫 major 조회는 group_by 인자 없이(1인자), minor 만 인자를 얹는다(AC-SMG-014).
    const calls = mockFetchSectorDetail.mock.calls.map((c) => c[1])
    expect(calls.filter((g) => g === 'minor').length).toBe(1)
    expect(calls.filter((g) => g === undefined).length).toBeGreaterThanOrEqual(1)
  })
})
