// 트리맵 히트맵에 사용되는 타입 정의

export interface TreemapStockNode {
  name: string
  market_cap: number
  // SPEC-DATA-FRESHNESS-001 (D1=A) — 기간 1w 때 trading_days_5 값. t−5 행이 없는
  // 종목은 null(결측 — 색 중립, REQ-DFR-011)이다.
  price_change: number | null
  rs_12m: number
  stage: number | null
}

export interface TreemapSectorNode {
  name: string
  market_cap: number
  // 결측 종목 제외 가중평균 — 전 종목 결측이면 null이다.
  price_change: number | null
  stocks: TreemapStockNode[]
}

export interface TreemapResponse {
  date: string
  period: string
  total_market_cap: number
  sectors: TreemapSectorNode[]
  // REQ-DFR-009 — 1W 정의·구간(D1=A, 추가 필드).
  w1_definition_id?: string | null
  w1_label?: string | null
  w1_window_start?: string | null
  w1_window_end?: string | null
}
