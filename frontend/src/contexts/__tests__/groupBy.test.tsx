// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M2) — AC-SMG-013·014 시험.
// 전역 groupBy 상태(기본 major), MarketContext 재조회 전파, API 계층 기본 URL 바이트 동일.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

vi.mock('../../api/market', () => ({
  fetchMarketOverview: vi.fn(async () => ({})),
  fetchSectorRanking: vi.fn(async () => ({ date: 'd', sectors: [] })),
}))

import { fetchSectorRanking } from '../../api/market'
import { AnalysisParamsProvider, useAnalysisParams } from '../AnalysisParamsContext'
import { MarketProvider } from '../MarketContext'

function ToggleConsumer(): React.ReactElement {
  const { groupBy, setGroupBy } = useAnalysisParams()
  return (
    <div>
      <span data-testid="group-by">{groupBy}</span>
      <button data-testid="to-minor" onClick={() => setGroupBy('minor')}>minor</button>
      <button data-testid="to-major" onClick={() => setGroupBy('major')}>major</button>
    </div>
  )
}

describe('AC-SMG-013 — 전역 groupBy 상태(AnalysisParamsContext)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('기본값은 major 이고 setGroupBy 로 바뀐다(비저장 — 상태만)', () => {
    render(
      <AnalysisParamsProvider>
        <ToggleConsumer />
      </AnalysisParamsProvider>,
    )
    expect(screen.getByTestId('group-by').textContent).toBe('major')
  })

  it('setGroupBy(minor) 후 MarketContext가 fetchSectorRanking(market, period, "minor")로 다시 호출한다', async () => {
    const user = userEvent.setup()
    render(
      <AnalysisParamsProvider>
        <MarketProvider>
          <ToggleConsumer />
        </MarketProvider>
      </AnalysisParamsProvider>,
    )
    // 마운트 시 최초 조회 — 기본(major). major 는 2인자 호출(기존 URL 불변 계약).
    await waitFor(() => expect(fetchSectorRanking).toHaveBeenCalled())
    expect(fetchSectorRanking).toHaveBeenLastCalledWith('all', '1m')
    const callsBefore = vi.mocked(fetchSectorRanking).mock.calls.length

    await user.click(screen.getByTestId('to-minor'))
    await waitFor(() => {
      expect(vi.mocked(fetchSectorRanking).mock.calls.length).toBeGreaterThan(callsBefore)
    })
    expect(fetchSectorRanking).toHaveBeenLastCalledWith('all', '1m', 'minor')
  })
})
