// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M2) — AC-SMG-014 시험.
// 'major'/미지정은 요청 URL·쿼리가 이 SPEC 이전과 같고(기존 시험과 동일 단정),
// 'minor' 일 때만 group_by=minor 가 붙는다. ScreenRequest 는 sector_minors 빈 목록을
// 본문에서 생략한다.
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('../client', () => ({
  default: {
    get: vi.fn(async () => ({ data: {} })),
    post: vi.fn(async () => ({ data: {} })),
  },
}))

import client from '../client'
import { fetchSectorRanking } from '../market'
import { fetchStageOverview } from '../stage'
import { fetchSectorDetail } from '../sectors'
import { screenStocks } from '../screen'
import type { ScreenRequest } from '../../types/filter'

const baseFilters = (): ScreenRequest => ({
  market_cap_min: null,
  chg_1d_min: null,
  chg_1w_min: null,
  chg_1m_min: null,
  chg_3m_min: null,
  patterns: [],
  pattern_logic: 'AND',
  rs_min: null,
  markets: [],
  sectors: [],
  codes: [],
})

describe('AC-SMG-014 — API 계층: 기본 요청 URL은 바이트 동일', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('fetchSectorRanking: major/미지정은 group_by 없음, minor만 붙는다', async () => {
    await fetchSectorRanking('kospi', '1w')
    expect(client.get).toHaveBeenLastCalledWith('/sectors/ranking', { params: { market: 'kospi', period: '1w' } })
    await fetchSectorRanking('kospi', '1w', 'major')
    expect(client.get).toHaveBeenLastCalledWith('/sectors/ranking', { params: { market: 'kospi', period: '1w' } })
    await fetchSectorRanking('kospi', '1w', 'minor')
    expect(client.get).toHaveBeenLastCalledWith('/sectors/ranking', { params: { market: 'kospi', period: '1w', group_by: 'minor' } })
  })

  it('fetchStageOverview: 미지정은 두 번째 인자 없이, minor만 쿼리를 싣는다', async () => {
    await fetchStageOverview()
    expect(client.get).toHaveBeenLastCalledWith('/stage/overview')
    await fetchStageOverview('major')
    expect(client.get).toHaveBeenLastCalledWith('/stage/overview')
    await fetchStageOverview('minor')
    expect(client.get).toHaveBeenLastCalledWith('/stage/overview', { params: { group_by: 'minor' } })
  })

  it('fetchSectorDetail: 미지정은 두 번째 인자 없이, minor만 쿼리를 싣는다', async () => {
    await fetchSectorDetail('조선')
    expect(client.get).toHaveBeenLastCalledWith('/sectors/%EC%A1%B0%EC%84%A0/detail')
    await fetchSectorDetail('조선', 'minor')
    expect(client.get).toHaveBeenLastCalledWith('/sectors/%EC%A1%B0%EC%84%A0/detail', { params: { group_by: 'minor' } })
  })

  it('screenStocks: sector_minors 빈 목록은 본문에서 생략, 값이 있으면 전송', async () => {
    await screenStocks(baseFilters())
    const emptyBody = vi.mocked(client.post).mock.calls[0][1] as Record<string, unknown>
    expect('sector_minors' in emptyBody ? emptyBody.sector_minors : undefined).toBeUndefined()

    await screenStocks({ ...baseFilters(), sector_minors: ['조선'] })
    const minorBody = vi.mocked(client.post).mock.calls[1][1] as Record<string, unknown>
    expect(minorBody.sector_minors).toEqual(['조선'])
  })
})
