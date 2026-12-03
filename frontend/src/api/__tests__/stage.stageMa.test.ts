// AC-S30-010 (REQ-S30-012) — API는 stageMa=30일 때만 stage_ma 쿼리를 싣는다.
// 시그니처는 t48 계약을 보존한다: fetchStageOverview(groupBy?, stageMa?) —
// stageMa는 두 번째 인자(M0 계약 확정, progress §E.2).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import type { StageOverviewResponse } from '../../types/stage'

vi.mock('../client', () => ({
  default: {
    get: vi.fn(),
  },
}))

import client from '../client'
import { fetchStageOverview } from '../stage'

const mockResponse: StageOverviewResponse = {
  distribution: { stage1: 0, stage2: 0, stage3: 0, stage4: 0, total: 0 },
  by_sector: [],
  stage2_candidates: [],
  all_stocks: [],
}

describe('fetchStageOverview — stageMa 인자 (AC-S30-010)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(client.get).mockResolvedValue({ data: mockResponse })
  })

  it('인자 없음 → 쿼리 매개변수 없이 호출한다', async () => {
    await fetchStageOverview()
    expect(client.get).toHaveBeenCalledWith('/stage/overview')
  })

  it('stageMa=40 → 쿼리 매개변수 없이 호출한다', async () => {
    await fetchStageOverview(undefined, 40)
    expect(client.get).toHaveBeenCalledWith('/stage/overview')
  })

  it('stageMa=30 → stage_ma=30 쿼리를 싣는다', async () => {
    await fetchStageOverview(undefined, 30)
    expect(client.get).toHaveBeenCalledWith('/stage/overview', {
      params: { stage_ma: 30 },
    })
  })

  it('groupBy=minor + stageMa=30 → 두 쿼리를 함께 싣는다', async () => {
    await fetchStageOverview('minor', 30)
    expect(client.get).toHaveBeenCalledWith('/stage/overview', {
      params: { group_by: 'minor', stage_ma: 30 },
    })
  })

  it('groupBy=minor만 → group_by 쿼리만 싣는다(t48 계약 보존)', async () => {
    await fetchStageOverview('minor')
    expect(client.get).toHaveBeenCalledWith('/stage/overview', {
      params: { group_by: 'minor' },
    })
  })

  it('groupBy=major + stageMa=30 → stage_ma 쿼리만 싣는다', async () => {
    await fetchStageOverview('major', 30)
    expect(client.get).toHaveBeenCalledWith('/stage/overview', {
      params: { stage_ma: 30 },
    })
  })
})
