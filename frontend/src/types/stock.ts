// TypeScript types mirroring backend schemas/screen.py (response models)

export interface StockItem {
  code: string
  name: string
  market: string
  market_cap: number | null
  sector_major: string | null
  sector_minor: string | null
  product: string | null
  close: number | null
  change_1d: number | null
  rs_12m: number | null
  ema10: number | null
  ema20: number | null
  sma50: number | null
  sma100: number | null
  sma200: number | null
  stage: number | null // Weinstein stage (1-4), enriched from /api/stage/overview
  // SPEC-PRICE-BADGES-001 — 차트 셀 머리글 배지용. ChartGrid 이 stageMap 확장으로
  // 같은 응답 한 번에서 채운다(셀마다 추가 요청 없음). absent 면 기존 머리글과 같다.
  price_badge?: {
    level: string | null   // 'none' | 'extended' | 'overheated' | null(결측)
    position: string | null // 'above' | 'equal' | 'below' | null
    slope: string | null   // 'rising' | 'flat' | 'falling' | null
  }
}

export interface SectorGroup {
  sector_name: string
  stock_count: number
  stocks: StockItem[]
}

export interface ScreenResponse {
  total: number
  sectors: SectorGroup[]
}

export interface SectorInfo {
  sector_name: string
  stock_count: number
}
