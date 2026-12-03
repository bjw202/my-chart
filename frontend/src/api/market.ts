import client from './client'
import type { MarketOverviewResponse, SectorRankingResponse } from '../types/market'

// @MX:ANCHOR: [AUTO] External API integration point - market data endpoints
// @MX:REASON: Called by MarketContext on mount and refresh, high fan_in from context layer

export async function fetchMarketOverview(): Promise<MarketOverviewResponse> {
  const { data } = await client.get<MarketOverviewResponse>('/market/overview')
  return data
}

export async function fetchSectorRanking(
  market?: string | null,
  period?: string | null,
  groupBy?: string | null,
): Promise<SectorRankingResponse> {
  // market 전송 필터 (01-data-contract.md §8) — 'all' 은 파라미터 미전송, kospi/kosdaq 은 전송
  const params: Record<string, string> = {}
  if (market && market !== 'all') {
    params.market = market
  }
  // M7 (REQ-SDU-006): 기간별 rank/rank_change 는 봉투 data[] 에만 실린다 — period 를
  // 전송해야 기간 순위가 내려온다(미전송 시 data[].rank 는 composite 기준).
  if (period) {
    params.period = period
  }
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-013, D4=A) — 'minor' 일 때만 group_by 를
  // 싣는다. 'major'/미지정은 쿼리 없음(기존 URL 바이트 동일 — AC-SMG-014).
  if (groupBy === 'minor') {
    params.group_by = groupBy
  }
  const { data } = await client.get<SectorRankingResponse>('/sectors/ranking', { params })
  return data
}
