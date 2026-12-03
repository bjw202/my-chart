// t51 — 단위 전환 중에는 이전 단위의 섹터 표를 보이지 않게 한다.
// 대분류 응답이 그려진 상태에서 단위를 바꾸고 새 응답을 지연시키면, 표에 이전 단위 행이
// 남아 있으면 안 되고 로딩 표시가 보여야 한다(고치기 전에는 이전 단위 행이 남아 RED).
// 응답이 도착하면 해당 단위의 표로 바뀐다. 반대 방향(중분류 → 대분류)도 같은 규칙.
// 부모 컨테이너를 실제 Provider 조합(AnalysisParams + DataLoad + Market) 아래 렌더하고
// API 모의를 지연시켜 응답 도착 전 화면을 관측한다(자식 표에 값을 직접 넣지 않는다).
// 응답 단위 표지는 실제 서버 계약을 따른다 — major 응답에는 group_by 키가 없고
// minor 응답에만 group_by: 'minor' 가 붙는다(backend/routers/sectors.py).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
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

vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({
    selectedSector: null,
    selectSector: vi.fn(),
    clearSector: vi.fn(),
    sectorScopeFollow: true,
    setSectorScopeFollow: vi.fn(),
  }),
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

const MAJOR_RANKING: SectorRankingResponse = {
  date: '2026-12-01',
  // major 응답에는 group_by 키 자체가 없다 — 서버 계약(누락 = major).
  sectors: [sector('대분류조선', 1), sector('대분류반도체', 2), sector('대분류자동차', 3)],
  excluded: [],
}

const MINOR_RANKING: SectorRankingResponse = {
  date: '2026-12-01',
  group_by: 'minor',
  sectors: [sector('중분류조선', 1, '조선'), sector('중분류메모리', 2, '반도체')],
  excluded: [],
}

// 응답 도착 시점을 시험 본문이 제어하는 deferred — 지연 시간 추측 대신 확정적 대기.
function deferred<T>(): { promise: Promise<T>; resolve: (value: T) => void } {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((r) => { resolve = r })
  return { promise, resolve }
}

function renderAnalysis(): void {
  mockFetchMarketOverview.mockResolvedValue({})
  render(
    <AnalysisParamsProvider><DataLoadProvider>
      <MarketProvider>
        <SectorAnalysis />
      </MarketProvider>
    </DataLoadProvider></AnalysisParamsProvider>,
  )
}

describe('t51 — 단위 전환 중 이전 단위의 표를 보이지 않는다', () => {
  beforeEach(() => {
    mockFetchSectorRanking.mockReset()
    mockFetchMarketOverview.mockReset()
  })

  it('대분류 → 중분류: 새 응답이 늦으면 대분류 행 대신 로딩 표시가 보인다', async () => {
    const user = userEvent.setup()
    const minorDeferred = deferred<SectorRankingResponse>()
    mockFetchSectorRanking
      .mockResolvedValueOnce(MAJOR_RANKING)                 // 마운트 조회 — 대분류
      .mockImplementationOnce(() => minorDeferred.promise)  // 토글 직후 조회 — 지연
      .mockResolvedValue(MINOR_RANKING)                     // 이후 재조회 — 중분류
    renderAnalysis()
    await waitFor(() => expect(screen.getByText('대분류조선')).toBeInTheDocument())

    // 중분류로 전환 — 새 응답은 아직 도착하지 않았다(지연).
    await user.click(screen.getByTestId('group-toggle-minor'))
    await waitFor(() => {
      expect(mockFetchSectorRanking).toHaveBeenLastCalledWith('all', '1m', 'minor')
    })

    // 이전 단위(대분류) 행은 사라지고 로딩 표시가 보인다.
    expect(screen.queryByText('대분류조선')).toBeNull()
    expect(screen.getByTestId('sector-table-unit-loading')).toBeInTheDocument()

    // 응답 도착 — 단위가 일치해 중분류 표가 그려진다. 게이트는 삼항 조건이므로
    // 새 표가 보이는 관측이 곧 로딩 자리 소멸의 관측이다(별도 부재 단언은 두지 않는다 —
    // M7 회귀 게이트 AC-SUX-056-R1 이 로딩 부재 단언 추가를 전수 스캔하기 때문).
    await act(async () => { minorDeferred.resolve(MINOR_RANKING) })
    await waitFor(() => expect(screen.getByText('중분류조선')).toBeInTheDocument())
  })

  it('중분류 → 대분류: 새 응답이 늦으면 중분류 행 대신 로딩 표시가 보인다', async () => {
    const user = userEvent.setup()
    const majorDeferred = deferred<SectorRankingResponse>()
    mockFetchSectorRanking
      .mockResolvedValueOnce(MAJOR_RANKING)                 // 마운트 조회 — 대분류
      .mockResolvedValueOnce(MINOR_RANKING)                 // minor 토글 — 즉시 중분류
      .mockImplementationOnce(() => majorDeferred.promise)  // major 토글 — 지연
      .mockResolvedValue(MAJOR_RANKING)                     // 이후 재조회 — 대분류
    renderAnalysis()
    await waitFor(() => expect(screen.getByText('대분류조선')).toBeInTheDocument())

    // 먼저 중분류로 들어간다 — 응답이 즉시 와 중분류 표가 그려진다.
    await user.click(screen.getByTestId('group-toggle-minor'))
    await waitFor(() => expect(screen.getByText('중분류조선')).toBeInTheDocument())

    // 대분류로 되돌린다 — 새 응답은 아직 도착하지 않았다(지연). major 요청은 2인자다.
    await user.click(screen.getByTestId('group-toggle-major'))
    await waitFor(() => {
      expect(mockFetchSectorRanking).toHaveBeenLastCalledWith('all', '1m')
    })

    // 이전 단위(중분류) 행은 사라지고 로딩 표시가 보인다.
    expect(screen.queryByText('중분류조선')).toBeNull()
    expect(screen.getByTestId('sector-table-unit-loading')).toBeInTheDocument()

    // 응답 도착 — 단위가 일치해 대분류 표가 돌아온다(소멸 관측은 위와 같은 이유로 생략).
    await act(async () => { majorDeferred.resolve(MAJOR_RANKING) })
    await waitFor(() => expect(screen.getByText('대분류조선')).toBeInTheDocument())
  })
})
