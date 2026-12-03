// SPEC-PRICE-BADGES-001 — 가격 구조 배지 라벨·툴팁 문구 한 곳 (plan M2).
// 배지 "판정"은 백엔드가 내린 단계 값을 그대로 보여줄 뿐이다. 프론트는 과열 경계를
// 스스로 판정하지 않으며, 임계값은 응답 메타(pbg_thresholds)를 인자로 받아 문구에
// 나타낼 뿐이다(REQ-PBG-012 — 프론트 자체 임계값 리터럴 금지).
// 문구·클래스가 여기 한 곳에 모이므로 종목 표와 차트 셀이 같은 말을 한다.
import type { Stage2Candidate } from '../types/stage'
import type { StockItem } from '../types/stock'

// D8 — 단계 2종(연장·과열). 'none'은 배지가 없고, 결측(null)은 "—"이다.
export function overheatBadgeLabel(level: string | null | undefined): string | null {
  if (level === 'extended') return '연장'
  if (level === 'overheated') return '과열'
  return null
}

// AC-PBG-011 — 배지 경계 문구는 메타를 따른다. thresholds 는 응답의
// pbg_thresholds 이며 호출부가 반드시 넘긴다(모듈에 임계값 상수를 두지 않는다).
// level 을 넘기면 끝 문구가 단계에 맞는다(연장=1개 도달, 과열=2개 이상 도달 — D8).
export function overheatBadgeTitle(
  thresholds: Record<string, number> | null | undefined,
  level?: string | null,
): string {
  const f = thresholds?.from_sma50_pct
  const d = thresholds?.dev_from_sma10_pct
  const c = thresholds?.chg_3m_pct
  const reach = level === 'extended' ? '1개 도달' : '2개 이상 도달'
  return `과열 성분 — 일봉 50일선 대비 ${f ?? '?'}%·주봉 10주선 이격 ${d ?? '?'}%·3개월 ${c ?? '?'}% 이상 중 ${reach}`
}

// 결측 이유 코드의 화면 문구(REQ-PBG-007 — "—"와 이유 툴팁).
export const PBG_REASON_TITLE: Record<string, string> = {
  insufficient_history: '이력이 부족하다 (주봉 값 없음)',
  missing_reference_bar: '4주 전 주봉 막대가 없다 (결주·신규)',
  missing_4bar_value: '4주 전 막대의 값이 없다',
  weekly_sma30_unavailable: 'DB에 30주선 열이 없다',
  daily_db_unavailable: '일봉 DB가 없다',
  daily_row_missing: '기준일 일봉 행이 없다',
  from_sma50_null: '일봉 50일선 대비 값이 없다',
  no_evaluable_components: '평가 가능한 성분이 없다',
  calc_unavailable: '계산 오류 — 이번 응답에서 생략됐다',
}

export function reasonText(reason: string | null | undefined): string {
  if (!reason) return ''
  return PBG_REASON_TITLE[reason] ?? reason
}

interface MetricLike {
  value: number | null
  reason: string | null
}

interface StrMetricLike {
  value: string | null
  reason: string | null
}

function fmtNum(m: MetricLike | undefined): string {
  if (!m) return '—'
  if (m.value === null || m.value === undefined) return `— (${reasonText(m.reason)})`
  const sign = m.value > 0 ? '+' : ''
  return `${sign}${m.value.toFixed(2)}%`
}

function fmtPrice(m: MetricLike | undefined): string {
  if (!m) return '—'
  if (m.value === null || m.value === undefined) return `— (${reasonText(m.reason)})`
  return m.value.toFixed(2)
}

const POSITION_KO: Record<string, string> = {
  above: '위',
  equal: '같음',
  below: '아래',
}

const SLOPE_KO: Record<string, string> = {
  rising: '상승',
  flat: '보합',
  falling: '하락',
}

function strMetric(m: StrMetricLike | undefined, ko: Record<string, string>): string {
  if (!m) return '—'
  if (m.value === null || m.value === undefined) return `— (${reasonText(m.reason)})`
  return ko[m.value] ?? m.value
}

// 종목 표 Stage 칸 툴팁 — 판정 근거·30주 성분·과열 단계를 한 문단으로(REQ-PBG-006·013).
// thresholds 는 표시에만 쓰인다(판정은 백엔드 단계 값).
export function stageCellTitle(
  stock: Pick<Stage2Candidate, 'stage_basis' | 'weekly30' | 'overheat'>,
  thresholds: Record<string, number> | null | undefined,
): string | undefined {
  const lines: string[] = []
  const b = stock.stage_basis
  if (b) {
    // SPEC-STAGE-MA-001 (REQ-S30-009·015, D6) — 근거 문구의 장기선 라벨은 응답의
    // ma_weeks 를 따른다(30주 응답은 "30주선"). 부재(구 백엔드 undefined)는 40주선.
    const basisLabel = b.ma_weeks === 30 ? '30주선' : '40주선'
    lines.push(
      `판정 근거 — 종가 ${fmtPrice(b.close)} · 10주선 ${fmtPrice(b.sma10)}`
      + ` (${fmtNum(b.dist_from_sma10_pct)}) · ${basisLabel} ${fmtPrice(b.sma40)}`
      + ` (${fmtNum(b.dist_from_sma40_pct)}) · 기울기 ${fmtNum(b.sma40_slope_pct)}`,
    )
  }
  const w = stock.weekly30
  if (w) {
    lines.push(
      `30주 — ${strMetric(w.position, POSITION_KO)}(${fmtNum(w.dist_from_sma30_pct)})`
      + ` · 기울기 ${strMetric(w.slope_state, SLOPE_KO)}(${fmtNum(w.sma30_slope_4w_pct)})`,
    )
  }
  const o = stock.overheat
  if (o) {
    const level = o.level?.value
    const label = overheatBadgeLabel(level)
    lines.push(
      `과열 — ${label ?? `— (${reasonText(o.level?.reason)})`}`
      + ` · 일봉 50일선 대비 ${fmtNum(o.from_sma50_pct)}`
      + ` · 10주선 이격 ${fmtNum(o.dev_from_sma10_pct)}`
      + ` · 3개월 ${fmtNum(o.chg_3m_pct)}`
      + (o.evaluated != null ? ` · 평가 ${o.evaluated}/3` : '')
      + (thresholds ? ` · 기준 ${thresholds.from_sma50_pct ?? '?'}/${thresholds.dev_from_sma10_pct ?? '?'}/${thresholds.chg_3m_pct ?? '?'}` : ''),
    )
  }
  return lines.length > 0 ? lines.join('\n') : undefined
}

// 차트 셀 머리글의 30주 표지 — 위↑·같음=·아래↓ (기울기 상태는 title 로).
export function weekly30Marker(
  position: string | null | undefined,
  _slope?: string | null | undefined, // 표지는 위치만 쓴다. 기울기는 weekly30MarkerTitle 이 보여 주므로 호출부 시그니처만 맞춘다.
): string | null {
  if (!position) return null
  const glyph = position === 'above' ? '↑' : position === 'below' ? '↓' : '='
  return `30${glyph}`
}

export function weekly30MarkerTitle(
  position: string | null | undefined,
  slope: string | null | undefined,
): string {
  const pos = position ? POSITION_KO[position] ?? position : '— (결측)'
  const sl = slope ? SLOPE_KO[slope] ?? slope : '— (결측)'
  return `30주 성분 — 30주선 ${pos} · 4주 기울기 ${sl}`
}

// 차트 셀 과열 배지 title — 표와 같은 문구(overheatBadgeTitle)를 쓴다.
export function chartOverheatTitle(thresholds: Record<string, number> | null | undefined): string {
  return overheatBadgeTitle(thresholds)
}

// ChartGrid 이 stageMap 확장으로 채우는 차트 셀용 배지 묶음.
export interface ChartPriceBadge {
  level: string | null
  position: string | null
  slope: string | null
}

export function chartBadgeFromStock(s: Stage2Candidate): ChartPriceBadge {
  return {
    level: s.overheat?.level?.value ?? null,
    position: s.weekly30?.position?.value ?? null,
    slope: s.weekly30?.slope_state?.value ?? null,
  }
}

export function chartBadgeOfStockItem(stock: StockItem): ChartPriceBadge | null {
  return stock.price_badge ?? null
}
