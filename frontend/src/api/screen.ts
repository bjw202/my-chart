import client from './client'
import type { ScreenRequest } from '../types/filter'
import type { ScreenResponse } from '../types/stock'

export async function screenStocks(filters: ScreenRequest): Promise<ScreenResponse> {
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-013, AC-SMG-014) — sector_minors 가 빈
  // 목록(또는 미지정)이면 본문에서 생략한다. 기존 필터 본문은 그대로다.
  const { sector_minors, ...rest } = filters
  const body: ScreenRequest = sector_minors && sector_minors.length > 0
    ? filters
    : { ...rest, sector_minors: undefined }
  const response = await client.post<ScreenResponse>('/screen', body)
  return response.data
}
