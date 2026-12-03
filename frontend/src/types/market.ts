// Tab navigation types for SPEC-TOPDOWN-001B
export type TabId = 'market-overview' | 'sector-analysis' | 'stock-explorer' | 'chart-grid' | 'theme-analysis'

// @MX:ANCHOR: [AUTO] NavIntent — cross-tab navigation single source of truth (SPEC-SECTOR-UX-001 M3, REQ-SUX-003)
// @MX:REASON: Replaces the legacy cross-tab navigation type. Consumer fan_in >= 3 (ChartGrid/StockExplorer/AppContent guard).
//   3-condition consumer guard: target === MY_TAB_ID && activeTab === MY_TAB_ID && id !== lastHandledId.
//   payload intentionally omits sectorName (REQ-SUX-005/SM-4) — sector selection writes to SelectionContext.

// NavIntent payload — subTab / stockCodes / focusStock only (AC-SUX-004 (b), AC-SUX-006).
// sectorName MUST NOT appear here (REQ-SUX-005).
export interface NavIntentPayload {
  subTab?: string
  stockCodes?: string[]
  focusStock?: string
}

// Addressed navigation intent. `id` is monotonic per navigate() call so consumers
// can distinguish a re-send (same payload, new id) from a re-render (same id).
export interface NavIntent {
  id: number
  target: TabId
  payload: NavIntentPayload
}

// Market overview API response types (matching GET /api/market/overview)
export interface MarketIndexData {
  close: number
  // SPEC-DATA-FRESHNESS-001 (D1=A) — 일봉 t−5 세션 정의. index_prices 일봉 행이
  // 없으면 null(결측 — "—" 표기, REQ-DFR-011)이고 0이 아니다.
  chg_1w: number | null
  sma50: number
  sma200: number
  sma50_slope: number
  sma200_slope: number
}

export interface BreadthData {
  pct_above_sma50: number
  pct_above_sma200: number
  nh_nl_ratio: number
  nh_nl_diff: number
  ad_ratio: number
  breadth_score: number
}

export interface MarketCycleCriterion {
  name: string
  value: string
  signal: string
}

export interface BreadthHistoryEntry {
  date: string
  pct_above_sma50: number
  nh_nl_ratio: number
  breadth_score: number
}

// 시장 판단 타입 (SPEC-DAILY-INDEX-001, backend/schemas/market.py RegimeData 대응)
export interface RegimeCorrection {
  peak_date: string | null
  trough_date: string | null
  drawdown: number | null
  in_correction: boolean
}

export interface RegimeIndexData {
  distribution_count: number | null
  distribution_dates: string[] | null
  follow_through_date: string | null
  pressure: boolean | null
  reason: string | null
  skipped_days: number | null
  correction: RegimeCorrection
}

export interface RegimeData {
  kospi: RegimeIndexData | null
  kosdaq: RegimeIndexData | null
}

export interface MarketOverviewResponse {
  kospi: MarketIndexData
  // API returns null when KOSDAQ data is unavailable
  kosdaq: MarketIndexData | null
  // SPEC-DATA-FRESHNESS-001 REQ-DFR-009/011 — 지수 등락률(1W)의 정의·구간(D1=A).
  // index_prices 일봉 행이 없으면 지수 1W는 null이고 카드는 "—"와 이유 툴팁으로 보인다.
  w1_definition_id?: string | null
  w1_label?: string | null
  w1_window_start?: string | null
  w1_window_end?: string | null
  breadth: {
    kospi: BreadthData
    kosdaq: BreadthData | null
  }
  cycle: {
    phase: 'bull' | 'sideways' | 'bear'
    choppy: boolean
    criteria: MarketCycleCriterion[]
    confidence: number
  }
  breadth_history: BreadthHistoryEntry[]
  sector_alerts?: SectorAlertsData | null
  // SPEC-DAILY-INDEX-001 (감사 D31): 구 응답 호환을 위해 선택 필드로 둔다.
  // 백엔드가 값을 주지 않으면 undefined로 우아하게 결손 처리한다.
  regime?: RegimeData | null
}

export interface SectorAlertItem {
  name: string
  signals: string[]
}

export interface SectorAlertsData {
  emerging_leaders: SectorAlertItem[]
  weakening_sectors: SectorAlertItem[]
}

// Sector ranking API response types (matching GET /api/sectors/ranking).
// backend/schemas/sector.py 의 SectorRankingResponse(EnvelopeMixin) 가 제공하는
// 봉투 필드(excluded / baseline_date / as_of_date 등)를 추가로 선언한다 — 기존
// {date, sectors} 에 더해 ② SPEC-SECTOR-AGGREGATION-001 봉투가 내려주는 값들.
// 전부 optional: 백엔드가 값을 주지 않으면 undefined 로 우아하게 결손 처리한다.
export interface SectorRankItem {
  name: string
  stock_count: number
  returns: { w1: number; m1: number; m3: number }
  excess_returns: { w1: number; m1: number; m3: number }
  rs_avg: number
  // SPEC-RS-REBALANCE-001 REQ-RSR-013/017: 섹터 RS 중앙값 — 백엔드 float | None(기본 None).
  // rs_avg 와 달리 결측 가능·구 응답 호환이라 선택 필드로 둔다.
  rs_med?: number | null
  rs_top_pct: number
  nh_pct: number
  stage2_pct: number
  composite_score: number
  rank: number
  rank_change: number | null   // AC-SUX-025: null = 신규 진입. 기존 number 호환
  // SPEC-VALUE-LEADERS-001 (design.md §3·D-8): 그룹 거래대금 지표. 값 필드는
  // {value, reason} 결측 3상태, 플래그는 true/false/null(판정 불가). 결측 칸은
  // "—"이고 툴팁에 이유 문장이 들어간다. 전부 optional — 구 응답 호환.
  tv_leader_name?: { value: string | null; reason: string | null }
  tv_top1_share?: { value: number | null; reason: string | null }
  tv_concentrated?: boolean | null
  tv_single_member?: boolean | null
  tv_breadth_5d?: { value: number | null; reason: string | null }
  tv_multiple_5d_60d?: { value: number | null; reason: string | null }
  group_action?: boolean | null
  tv_share_change_1w?: { value: number | null; reason: string | null }
  // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-011 — 섹터 RS 1개월(선택 필드). 소속 종목
  // RS_1M_Rating 중앙값(결측 제외)의 이번·직전 격자 날짜 값과 방향. 유효 종목이
  // 없으면 세 값 null + rs_1m_reason 이유. 구 응답 호환(구 응답에는 키 자체가 없다).
  rs_1m_med?: number | null
  rs_1m_med_prev?: number | null
  rs_1m_dir?: 'up' | 'flat' | 'down' | null
  rs_1m_reason?: string | null
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-004, D4=A) — minor 응답 전용 키. 라우터가
  // group_by=minor 일 때만 JSON에 얹는다(기본 응답에는 키 자체가 없다 — optional).
  parent_major?: string | null
}

// 순위 대상 제외 섹터 (② 봉투 ExcludedSectorModel: sector/reason/count).
// SPEC-SECTOR-SMALL-GROUPS-001 (REQ-SSG-001) — minor 응답 전용 선택 필드. 라우터가
// group_by=minor 일 때 사유 insufficient_members 항목에만 JSON에 얹는다(기본 응답에는
// 키 자체가 없다 — optional). 각 {value, reason} 필드의 의미는 data[] 항목과 같다.
// 표본 크기는 count 로 읽는다(REQ-SSG-005 — 새 표본 키는 없다).
export interface ExcludedSector {
  sector: string
  reason: string
  count: number
  tv_leader_name?: { value: string | null; reason: string | null }
  tv_top1_share?: { value: number | null; reason: string | null }
  tv_concentrated?: boolean | null
  tv_single_member?: boolean | null
  tv_breadth_5d?: { value: number | null; reason: string | null }
  tv_multiple_5d_60d?: { value: number | null; reason: string | null }
  group_action?: boolean | null
  tv_share_change_1w?: { value: number | null; reason: string | null }
}

export interface SectorRankingResponse {
  date: string
  sectors: SectorRankItem[]
  // ② 봉투(EnvelopeMixin) 선택 필드 — M4 AC-SUX-019/025/058 소비.
  excluded?: ExcludedSector[]
  baseline_date?: string | null   // AC-SUX-025: rank_change 기준일 헤더
  as_of_date?: string | null      // AC-SUX-037 기준일 배지 (M6 정식 소비)
  as_of_is_partial_week?: boolean | null
  grid_version?: string | null   // SN-5: 격자 규칙 버전 — 변경 시 전 캐시 무효화
  // M7 (REQ-SDU-006 / DEC-F5): 봉투 data[] 최소 형태 — 프론트가 읽는 필드만 선언한다.
  // 백엔드 SectorAggregate 전체 스키마를 복제하면 백엔드 변경마다 드리프트하므로 하지 않는다.
  data?: SectorAggregateItem[]
  // SPEC-DATA-FRESHNESS-001 REQ-DFR-009/012 — 섹터 1W(anchor_7d, D2=label)의
  // 정의·구간. 미니 히트맵·섹터 순위·섹터 상세 패널이 공유한다.
  w1_definition_id?: string | null
  w1_label?: string | null
  w1_window_start?: string | null
  w1_window_end?: string | null
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-004, D4=A) — minor 응답 echo. 기본(major)
  // 응답에는 키 자체가 없다(optional).
  group_by?: 'major' | 'minor'
}

// M7: 봉투 data[] 항목의 프론트 최소 형태 — 기간별 순위 덮어쓰기에 필요한 3필드.
export interface SectorAggregateItem {
  name: string
  rank: number | null   // 기간 초과수익률 기준 순위 (period 전송 시)
  rank_change: number | null
}
