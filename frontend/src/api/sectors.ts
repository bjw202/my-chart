import client from './client'
import type { SectorInfo } from '../types/stock'
import type { SectorDetailResponse } from '../types/sector'

export async function fetchSectors(): Promise<SectorInfo[]> {
  const response = await client.get<SectorInfo[]>('/sectors')
  return response.data
}

export async function fetchSectorDetail(
  sectorName: string,
  groupBy?: string | null,
): Promise<SectorDetailResponse> {
  const encoded = encodeURIComponent(sectorName)
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-013) — 'minor' 일 때만 group_by 쿼리를 싣는다
  // (대·중 동명 7개 — 캐시 키도 호출부에서 groupBy 를 포함해야 한다). 'major'/미지정은
  // 두 번째 인자 없이 호출한다 — 기존 URL·쿼리 바이트 동일(AC-SMG-014).
  if (groupBy === 'minor') {
    const response = await client.get<SectorDetailResponse>(`/sectors/${encoded}/detail`, {
      params: { group_by: groupBy },
    })
    return response.data
  }
  const response = await client.get<SectorDetailResponse>(`/sectors/${encoded}/detail`)
  return response.data
}
