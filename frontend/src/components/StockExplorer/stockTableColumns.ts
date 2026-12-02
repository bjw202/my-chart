// REQ-SUX-058 / AC-SUX-061 (O-U7 결정): 종목 표 좁은 화면 열 접기 순서 — 단일 상수 배열.
// 컴포넌트마다 다시 적으면 발산하므로 이 한 곳에서 정의한다.
//
// 접기 순서: 5일대금 → 거래대금비중 → 상승/하락 대금비 (SPEC-VALUE-LEADERS-001 D-8
// "새 열부터 접는다") → 섹터비중 → Vol배 → 52W고.
// 기간 3열(1W%/1M%/3M%) · Stage · RS · Name 은 어떤 폭에서도 접지 않는다(Lesson #3 —
// default 진입 가시성 AC-SUX-032 의 취지).
//
// 값은 StockTable 의 column key 와 일치한다.
export const COLLAPSE_ORDER = [
  'avg_tv_5d',        // 5일대금(억) — 1순위 접기 (D-8)
  'tv_share_in_group', // 거래대금비중 — 2순위 (D-8)
  'ud_tv_ratio',      // 상승/하락 대금비 — 3순위 (D-8)
  'weight_in_sector', // 섹터비중 — 4순위
  'volume_ratio',     // Vol배 — 5순위
  'near_52w_high',    // 52W고 — 6순위
] as const

// 어떤 폭에서도 숨기지 않는 열(Lesson #3 게이트).
export const INVARIANT_COLUMN_KEYS = [
  'name',
  'stage',
  'rs_12m',
  'chg_1w',
  'chg_1m',
  'chg_3m',
] as const

// collapseLevel(0..3) 에서 숨겨야 할 column key 집합. COLLAPSE_ORDER 의 단일 소스에서 도출.
export function hiddenColumnKeys(collapseLevel: number): ReadonlySet<string> {
  const n = Math.max(0, Math.min(COLLAPSE_ORDER.length, collapseLevel))
  return new Set(COLLAPSE_ORDER.slice(0, n))
}

// SPEC-WEAK-BASE-LISTS-001 REQ-WBL-014 — 목록 모드의 새 근거 열 키(이 상수 한 곳).
// 목록이 켜졌을 때만 StockTable 이 이 열들을 기존 열 뒤에 더하고, 접기 단계
// (hiddenColumnKeys) 결과에는 절대 나오지 않는다 — 새 근거 열은 접히지 않는
// 열(목록 모드 한정)이다. COLLAPSE_ORDER·INVARIANT_COLUMN_KEYS 배열은 불변.
export const WEAK_BASE_EXTRA_COLUMN_KEYS = [
  'wb_rs_12m_13w_ago', // RS 13주 전 (무너진)
  'wb_drawdown',       // 낙폭 — 52주 고점 대비 (무너진·베이스 공용)
  'wb_slope',          // 30주선 기울기 (베이스)
  'wb_box_width',      // 박스 폭 (베이스)
  'wb_rs_3m_change',   // RS3M 변화 (베이스)
] as const

export type WeakBaseExtraColumnKey = (typeof WEAK_BASE_EXTRA_COLUMN_KEYS)[number]
