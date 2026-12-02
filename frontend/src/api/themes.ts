// @MX:ANCHOR: [AUTO] themes.ts는 /themes/v2/snapshot, /themes/v2/quick API 클라이언트 함수를 노출
// @MX:REASON: ThemeAnalysis 컴포넌트에서 참조; SPEC-NAVER-THEME-003 V2 endpoint 채택 단일 진입점
// @MX:SPEC: SPEC-NAVER-THEME-001 REQ-NT-R-001, REQ-NT-R-002, SPEC-NAVER-THEME-003 REQ-NT3-001, REQ-NT3-002, REQ-NT3-003
import client from './client'

export interface ThemeItem {
  theme_id: number
  theme_name: string
  change_pct: number
  // 모바일 API가 3일 값을 주지 않아 결측(null)이 정상값이다 (REQ-TTF-001·005)
  change_pct_3d: number | null
  momentum_score?: number | null
  breadth_ratio?: number
  // 빈 topItems는 결측(null)으로 온다 — 빈 문자열이 아니다 (REQ-TTF-008·009)
  top_stocks_preview?: string | null
  theme_description?: string | null // V2 추가 (REQ-NT3-002): 테마 설명 — sectorDescription 매핑
}

export interface ThemeStockItem {
  theme_id: number
  theme_name: string
  stock_code: string
  stock_name: string
  inclusion_reason: string
  price: number
  change: number
  change_pct: number
  volume: number
  trade_value: number
  market_cap: number | null
  leader_score?: number
  rank?: number
  stock_description?: string | null // V2 forward-compat (REQ-NT3-003): 종목별 편입설명 — item.description 매핑
}

export interface MultiThemeStockItem {
  stock_code: string
  stock_name: string
  theme_names: string[]
  theme_count: number
  avg_change_pct: number
}

export interface ThemesSnapshotResponse {
  themes: ThemeItem[]
  stocks: ThemeStockItem[]
  strong_themes: ThemeItem[]
  leaders: ThemeStockItem[]
  multi_theme_stocks: MultiThemeStockItem[]
  metadata: {
    collected_at: string
    theme_count: number
    stock_count: number
    elapsed_sec: number
    errors: unknown[]
  }
}

export interface ThemesQuickResponse {
  themes: ThemeItem[]
  strong_themes: ThemeItem[]
  metadata: {
    collected_at: string
    theme_count: number
    stock_count: number
    elapsed_sec: number
    errors: unknown[]
  }
}

export async function fetchThemesSnapshot(topN?: number, leadersPerTheme?: number): Promise<ThemesSnapshotResponse> {
  // V2 endpoint URL swap (REQ-NT3-001): /themes/snapshot → /themes/v2/snapshot
  const response = await client.get('/themes/v2/snapshot', {
    params: { top_n: topN, leaders_per_theme: leadersPerTheme },
  })
  return response.data as ThemesSnapshotResponse
}

export async function fetchThemesQuick(topN?: number): Promise<ThemesQuickResponse> {
  // V2 endpoint URL swap (REQ-NT3-001): /themes/quick → /themes/v2/quick
  const response = await client.get('/themes/v2/quick', { params: { top_n: topN } })
  return response.data as ThemesQuickResponse
}

// ---------------------------------------------------------------------------
// 종목→테마 태그 (SPEC-THEME-TAGS-001 REQ-TTG-011·015)
// stage 응답과 합치지 않는 별도 엔드포인트다(사용자 결정 Q5).
// ---------------------------------------------------------------------------

// 하나의 연결 — 종목이 속한 테마 하나. members는 소속 종목 수(표시 순서를 정한다, Q4).
export interface ThemeTagEntry {
  theme_id: number
  theme_name: string
  members: number
}

// 수집 상태 — spec.md §3.0의 필드 그대로다.
export interface ThemeTagsStatus {
  state: 'idle' | 'running' | 'done' | 'failed'
  started_at: string | null
  finished_at: string | null
  themes_read: number
  link_count: number
  error_count: number
  failure_reason: string | null
}

export interface StockThemeTagsResponse {
  status: ThemeTagsStatus
  completed_at: string | null
  tags: Record<string, ThemeTagEntry[]>
}

export async function fetchStockThemeTags(): Promise<StockThemeTagsResponse> {
  const response = await client.get('/themes/v2/stock-tags')
  return response.data as StockThemeTagsResponse
}

export async function startStockThemeTagsCollect(): Promise<{ status: ThemeTagsStatus }> {
  // 202 — 이미 수집 중이어도 409가 아니라 202·running이 온다(R7: client.ts의 409 문구 변환 회피)
  const response = await client.post('/themes/v2/stock-tags/collect')
  return response.data as { status: ThemeTagsStatus }
}

export async function fetchStockThemeTagsStatus(): Promise<{ status: ThemeTagsStatus }> {
  const response = await client.get('/themes/v2/stock-tags/status')
  return response.data as { status: ThemeTagsStatus }
}
