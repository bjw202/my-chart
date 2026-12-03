import client from './client'
import type { StageOverviewResponse } from '../types/stage'

// @MX:ANCHOR: [AUTO] fetchStageOverview is the primary data access point for stage analysis
// @MX:REASON: Called by StockExplorer container on mount; primary API integration point for SPEC-TOPDOWN-001E

// 분류 기준 이동평균 기간(주) — SPEC-STAGE-MA-001 REQ-S30-012. 40주(기본)는 쿼리를
// 싣지 않는다(이 SPEC 이전 URL·쿼리 불변), 30주만 stage_ma=30 을 싣는다.
export type StageMaWeeks = 30 | 40

export async function fetchStageOverview(
  groupBy?: string | null,
  stageMa?: StageMaWeeks | null,
): Promise<StageOverviewResponse> {
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-013) — 'minor' 일 때만 group_by 쿼리를 싣는다.
  // 'major'/미지정은 기존 시험 단언(`toHaveBeenCalledWith('/stage/overview')`)대로
  // 두 번째 인자 없이 호출한다 — URL·쿼리가 이 SPEC 이전과 바이트 동일(AC-SMG-014).
  // SPEC-STAGE-MA-001 (REQ-S30-012) — stageMa 가 30 일 때만 stage_ma 쿼리를 싣는다.
  // 40 이거나 미지정이면 쿼리 매개변수 없다(기본 응답 불변 — REQ-S30-003).
  const params: Record<string, string | number> = {}
  if (groupBy === 'minor') {
    params.group_by = groupBy
  }
  if (stageMa === 30) {
    params.stage_ma = stageMa
  }
  const hasParams = Object.keys(params).length > 0
  if (hasParams) {
    const { data } = await client.get<StageOverviewResponse>('/stage/overview', {
      params,
    })
    return data
  }
  const { data } = await client.get<StageOverviewResponse>('/stage/overview')
  return data
}
