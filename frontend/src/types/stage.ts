// Stage analysis types - mirrors backend /api/stage/overview response

export interface StageDistribution {
  stage1: number
  stage2: number
  stage3: number
  stage4: number
  // AC-SUX-030 (REQ-SUX-028): SMA40/10 결측 분류 불가 종목 수 (② unclassified_count).
  unclassified_count?: number
  total: number
}

export interface StageBySector {
  sector: string
  stage1: number
  stage2: number
  stage3: number
  stage4: number
  // AC-SUX-029 (REQ-SUX-027): by_sector 항목도 분포와 동일 불변식. ② unclassified_count.
  unclassified_count?: number
  total?: number
}

export interface Stage2Candidate {
  code: string
  name: string
  market: string
  sector_major: string
  sector_minor: string
  // SPEC-NEW-LISTING-STAGE-001 (REQ-NLS-008) — 신규 상장주(40주선 없음)는 stage·
  // stage_detail 이 null 로 내려온다. 정수를 가정한 코드는 null 처리가 필요하다.
  stage: number | null
  stage_detail: string | null
  rs_12m: number
  chg_1m: number | null
  // t52 — 평균 거래량(10주선)이 없는 신규 상장주는 null 이다(백엔드
  // StageStock.volume_ratio 짝). 표시는 '–'(MetricCell 결측), 정렬은 맨 뒤.
  volume_ratio: number | null
  close: number
  // REQ-NLS-004 — 값이 없으면 null 이다(거짓 0 금지). sma50 은 10주선 값.
  sma50: number | null
  sma200: number | null
  // M4 (AC-SUX-031, REQ-SUX-029/030): 종목 표 3열 확장 + 섹터비중. ② StageStock 추가 필드.
  chg_1w?: number | null        // 1W% 열
  chg_3m?: number | null        // 3M% 열
  weight_in_sector?: number | null  // 섹터비중 열
  // ⊤ 마커 — 상한 적용(capped) 종목. ② 가 별도 플래그를 내리지 않으므로, weight_in_sector 가
  // 상한선(WEIGHT_CAP=0.1)에 근접해 clipped 된 경우를 표현. 백엔드 확장 전까지 optional.
  weight_capped?: boolean
  // 52W고 열 — ② StageStock.near_52w_high. 52주 고가 근접 여부.
  near_52w_high?: boolean | null
  // SPEC-RS-REBALANCE-001 REQ-RSR-012/015: 주간 RS_1M_Rating — 열기 배지의 값 출처. 결측 가능.
  rs_1m?: number | null
  // SPEC-VALUE-LEADERS-001 (design.md §3): 종목 거래대금 지표. 값 필드는 {value, reason}
  // 결측 3상태(결측 칸 "—" + 툴팁 이유), is_tv_leader는 U(m) 밖이면 null.
  avg_tv_5d?: { value: number | null; reason: string | null }
  avg_tv_60d?: { value: number | null; reason: string | null }
  tv_share_in_group?: { value: number | null; reason: string | null }
  tv_rank_in_group?: number | null
  is_tv_leader?: boolean | null
  ud_tv_ratio?: { value: number | null; reason: string | null }
  // SPEC-PRICE-BADGES-001 — 가격 구조 배지. 전부 optional(REQ-PBG-016).
  stage_basis?: StageBasis
  weekly30?: Weekly30
  overheat?: Overheat
  // SPEC-SECTOR-EXPLORE-001 REQ-SEX-011 — 52주 최고 종가(MAX52) 대비 낙폭(%).
  // 결측(52봉 미만·MAX52 비양수)은 null. 구 백엔드는 키 자체가 없다(undefined).
  dd_52w_pct?: number | null
  // SPEC-NEW-LISTING-GAP-001 REQ-NLG-012 — RS 등급 행이 없는 종목의 결측 사유
  // (백엔드 StageStock.rs_missing_reason 짝). 등급이 있으면 null/undefined.
  // rs_12m 은 0.0 유지다(REQ-NLG-006) — 사유는 이 필드로만 전달한다.
  rs_missing_reason?: 'halted' | 'insufficient_history' | 'excluded' | null
  // SPEC-NEW-LISTING-STAGE-001 REQ-NLS-003 — Stage 미분류 사유. 분류 불가(주봉 이력
  // 부족) 종목은 'insufficient_history', 분류된 종목은 null(기본값).
  stage_missing_reason?: 'insufficient_history' | null
  // t52 — volume_ratio 결측 사유(백엔드 StageStock.volume_ratio_missing_reason 짝).
  // 평균 거래량을 산출할 수 없는 종목(상장 후 10주 미만 등)은 'insufficient_history'.
  volume_ratio_missing_reason?: 'insufficient_history' | null
  // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-001 — 약세·베이스 판정·근거(3상태). 선택 필드
  // 로, 없는 응답(undefined)을 받아도 기존 클라이언트는 기존과 같게 동작한다.
  weak_base?: WeakBase | null
}

// SPEC-WEAK-BASE-LISTS-001 REQ-WBL-001 — 약세·베이스 값의 3상태({value, reason}).
// value 는 수(근거값) 또는 불리언(판정) 또는 null(결측). 결측이면 value: null + 이유
// 코드이고 0·빈 문자열·false 로 채우지 않는다(REQ-WBL-010).
export interface WeakBaseMetric {
  value: number | boolean | null
  reason: string | null
}

// 종목별 약세·베이스 판정과 근거값 — 백엔드 StageStock.weak_base 짝. 모두 선택 필드.
export interface WeakBase {
  rs_12m_13w_ago?: WeakBaseMetric
  box_width_13w_pct?: WeakBaseMetric
  drawdown_52w_pct?: WeakBaseMetric
  rs_3m_change?: WeakBaseMetric
  collapsed_leader?: WeakBaseMetric
  base_candidate?: WeakBaseMetric
}

// SPEC-PRICE-BADGES-001 — 가격 구조 배지 결측 3상태({value, reason}).
export interface PriceBadgeMetric {
  value: number | null
  reason: string | null
}

export interface PriceBadgeStrMetric {
  value: string | null
  reason: string | null
}

// REQ-PBG-001 — 판정 근거(stage basis). sma10/sma40 은 주봉 10주·40주선이다
// (기존 sma50/sma200 필드와 같은 값, 실제 창을 이름에 넣은 것).
// SPEC-STAGE-MA-001 REQ-S30-009 (D6) — stage_ma=30 응답에서는 sma40 이 SMA30 값,
// sma40_slope_pct 가 16칸 기울기(%)다. ma_weeks 가 실제 기간을 알리고, 부재
// (구 백엔드 undefined)는 40으로 취급한다.
export interface StageBasis {
  close: PriceBadgeMetric
  sma10: PriceBadgeMetric
  sma40: PriceBadgeMetric
  sma40_slope_pct: PriceBadgeMetric
  dist_from_sma10_pct: PriceBadgeMetric
  dist_from_sma40_pct: PriceBadgeMetric
  ma_weeks?: 30 | 40
}

// REQ-PBG-003·004 — 30주 성분: 위·같음·아래 3상태와 4주 기울기 3상태.
export interface Weekly30 {
  sma30: PriceBadgeMetric
  position: PriceBadgeStrMetric
  dist_from_sma30_pct: PriceBadgeMetric
  sma30_slope_4w_pct: PriceBadgeMetric
  slope_state: PriceBadgeStrMetric
}

// REQ-PBG-008~011 — 과열 성분 3개와 단계(연장=정확히 1개 도달, 과열=2개 이상).
export interface Overheat {
  from_sma50_pct: PriceBadgeMetric
  dev_from_sma10_pct: PriceBadgeMetric
  chg_3m_pct: PriceBadgeMetric
  level: PriceBadgeStrMetric
  evaluated: number | null
}

export interface StageOverviewResponse {
  distribution: StageDistribution
  by_sector: StageBySector[]
  stage2_candidates: Stage2Candidate[]
  all_stocks: Stage2Candidate[]
  // ② 봉투(EnvelopeMixin) 선택 필드 — M6 AC-SUX-037 기준일 배지 / SN-5.
  as_of_date?: string | null
  as_of_is_partial_week?: boolean | null
  grid_version?: string | null
  // SPEC-VALUE-LEADERS-001 — 거래대금 임계값 메타.
  tv_thresholds?: Record<string, number> | null
  tv_windows?: Record<string, unknown> | null
  // SPEC-PRICE-BADGES-001 REQ-PBG-012 — 과열 임계값 메타. 배지 경계는 이 값으로만.
  pbg_thresholds?: Record<string, number> | null
  // SPEC-DATA-FRESHNESS-001 REQ-DFR-009 — 1W 정의·구간(추가 필드, D1=A).
  w1_definition_id?: string | null
  w1_label?: string | null
  w1_window_start?: string | null
  w1_window_end?: string | null
  // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-008 — 약세·베이스 임계값 메타(85·60·−20·30·5·
  // 섹터 방향 경계 1.0 + leader_floor 복사). 프론트는 이 메타로만 임계값을 안다.
  weak_base_thresholds?: Record<string, number> | null
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-006, D2·D4=A) — minor 응답 echo. 기본
  // 응답에는 키 자체가 없다(optional).
  group_by?: 'major' | 'minor'
  // SPEC-STAGE-MA-001 (REQ-S30-002) — 응답이 사용한 분류 기준 이동평균 기간(30|40).
  // 구 백엔드는 키 자체가 없다(undefined → 40 취급 — REQ-S30-003 기본 불변).
  stage_ma?: 30 | 40
}

// SPEC-DATA-FRESHNESS-001 REQ-DFR-009 — 1W 정의 메타(응답 루트 추가 필드의 프런트형).
// 종목 단위 trading_days_5(D1=A), 섹터 단위 anchor_7d(D2=label) — 백엔드 W1DefinitionMixin 과 같은 모양.
export interface W1DefinitionFields {
  w1_definition_id?: string | null
  w1_label?: string | null
  w1_window_start?: string | null
  w1_window_end?: string | null
}

/** 1W 값의 툴팁 문장(정의 + 구간). 구간이 없으면 정의만. helper 는 types 파일에 둔다 —
 * run 허용 목록에 새 util 파일이 없다(plan §E 확정 표). */
export function w1TooltipTitle(def: W1DefinitionFields): string {
  const label = def.w1_label ?? '1W'
  if (def.w1_window_start && def.w1_window_end) {
    return `${label} — 구간 ${def.w1_window_start} → ${def.w1_window_end}`
  }
  return label
}
