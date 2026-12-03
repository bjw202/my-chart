import client from './client'
import type { StageOverviewResponse } from '../types/stage'

// @MX:ANCHOR: [AUTO] fetchStageOverview is the primary data access point for stage analysis
// @MX:REASON: Called by StockExplorer container on mount; primary API integration point for SPEC-TOPDOWN-001E

export async function fetchStageOverview(groupBy?: string | null): Promise<StageOverviewResponse> {
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-013) — 'minor' 일 때만 group_by 쿼리를 싣는다.
  // 'major'/미지정은 기존 시험 단언(`toHaveBeenCalledWith('/stage/overview')`)대로
  // 두 번째 인자 없이 호출한다 — URL·쿼리가 이 SPEC 이전과 바이트 동일(AC-SMG-014).
  if (groupBy === 'minor') {
    const { data } = await client.get<StageOverviewResponse>('/stage/overview', {
      params: { group_by: groupBy },
    })
    return data
  }
  const { data } = await client.get<StageOverviewResponse>('/stage/overview')
  return data
}
