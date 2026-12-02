// TypeScript types mirroring backend schemas/chart.py and db.py

export interface CandleBar {
  time: string // "YYYY-MM-DD"
  open: number
  high: number
  low: number
  close: number
}

export interface VolumeBar {
  time: string // "YYYY-MM-DD"
  value: number
}

export interface MAPoint {
  time: string // "YYYY-MM-DD"
  value: number
}

export interface MAOverlay {
  // Daily timeframe fields
  ema10?: MAPoint[]
  ema20?: MAPoint[]
  sma50?: MAPoint[]
  sma100?: MAPoint[]
  sma150?: MAPoint[]
  sma200?: MAPoint[]
  // Weekly timeframe fields
  sma10?: MAPoint[]
  sma20?: MAPoint[]
  sma30?: MAPoint[]
  sma40?: MAPoint[]
}

// SPEC-RS-READABILITY-001 (REQ-RSRD-001/008): 차트 응답에 더해진 RS 요약 숫자 묶음.
// 필드 이름은 backend RsSummary와 정확히 같아야 하며, 등급을 가리키는 rs_1m·rs_12m 같은
// 이름을 쓰지 않는다. 자료가 모자라면 0·false가 아니라 null이다(REQ-RSRD-006).
export interface RsSummary {
  rs_line_change_1m_pct: number | null
  rs_new_high_52w: boolean | null
  rs_vs_52w_max: number | null
  high_52w_price: number | null
}

export interface ChartResponse {
  timeframe: string
  candles: CandleBar[]
  volume: VolumeBar[]
  ma: MAOverlay
  rs_line: MAPoint[]
  // 구버전 백엔드 응답에는 없을 수 있다(REQ-RSRD-015 방어 대상).
  rs_summary?: RsSummary | null
}

// DB update types (mirroring backend schemas/db.py)
export interface UpdateProgress {
  phase: string
  progress: number // 0.0 - 100.0
  current_stock: string | null
  total: number
  eta_seconds: number | null
  // SPEC-DATA-FRESHNESS-001 REQ-DFR-001/002 — 종결 상태. 진행 중 null,
  // 성공 종결 'success', 실패 종결 'failure'. 기존 5개 필드는 그대로(추가만).
  status: 'success' | 'failure' | null
  // 실패 종결 때 백엔드 오류 문구. 그 외 null.
  error_message: string | null
}

export interface LastUpdated {
  last_updated: string | null
  latest_data_date: string | null // Latest date in stock_prices (YYYY-MM-DD)
  daily_db_size: number // bytes
  weekly_db_size: number // bytes
}

export interface UpdateResult {
  status: string // "completed" | "error"
  success_count: number
  skipped_count: number
  error_count: number
  skipped_codes: string[]
}
