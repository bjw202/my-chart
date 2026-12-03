import { useState } from 'react'
import type { ReactElement } from 'react'
import type { Stage2Candidate, W1DefinitionFields } from '../../types/stage'
// SPEC-DATA-FRESHNESS-001 REQ-DFR-009 — 1W 정의·구간 툴팁 문장은 types 의 한 곳.
import { w1TooltipTitle } from '../../types/stage'
import { COLLAPSE_ORDER, hiddenColumnKeys, INVARIANT_COLUMN_KEYS } from './stockTableColumns'
// SPEC-WEAK-BASE-LISTS-001 REQ-WBL-013/014 — 목록별 새 근거 열(data-col-key "wb_*").
// 접기 비대상 — 접기 단위 시험이 stockTableColumns.ts 의 WEAK_BASE_EXTRA_COLUMN_KEYS
// 상수로 hiddenColumnKeys 결과에 없음을 검증한다.
import type { WeakBaseListId } from './WeakBaseListBar'
import type { WeakBaseMetric } from '../../types/stage'
// D6 / AC-SUX-052: 셀 5상태는 공용 MetricCell 이 전담한다 (화면별 표기 발산 방지).
import { MetricCell, percent1, percent2, rating0 } from '../common/MetricCell'
// REQ-SDU-003: s2-strong 술어 임계값 상수 — 라벨 없던 술어에 상수 유래 title 을 붙인다.
// SPEC-RS-REBALANCE-001 REQ-RSR-019: RS 체크 술어·라벨도 RS_STRONG_THRESHOLD 단일 출처를 쓴다.
// SPEC-RS-REBALANCE-001 REQ-RSR-015·016: 열기 배지 술어·title 도 같은 모듈에서 온다.
import {
  RS_HEAT_LABEL,
  RS_S2_STRONG_THRESHOLD,
  RS_STRONG_THRESHOLD,
  RS_TOP_THRESHOLD,
  isRsHeat,
  rsHeatTitle,
} from '../../utils/rsMetrics'
import { filterCandidates } from './stockFilter'
// SPEC-PRICE-BADGES-001: 배지 라벨·툴팁 문구와 결측 이유 문구는 priceBadges 한 곳.
// 임계값은 응답 메타(pbg_thresholds)를 prop 으로 받는다 — 판정은 백엔드 단계 값.
import {
  overheatBadgeLabel,
  overheatBadgeTitle,
  reasonText,
  stageCellTitle,
} from '../../utils/priceBadges'
// SPEC-THEME-TAGS-001: 이름 칸 아래 테마 태그(REQ-TTG-012·013·014) — 상태 타입은 useThemeTags가 소유한다
import { ThemeTags } from '../common/ThemeTags'
import type { ThemeTagsState } from './useThemeTags'

interface StockTableProps {
  candidates: Stage2Candidate[]
  // number = stage 1-4 필터; 'unclassified' = 분류 불가 종목만(AC-SUX-030); null = 전체
  stageFilter: number | 'unclassified' | null
  sectorFilter: string | null
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-016) — 섹터 조건을 비교할 필드 단위.
  // 선택 prop, 기본 'major'(sector_major 비교 — 기존 시험 불변).
  sectorLevel?: 'major' | 'minor'
  // AC-SUX-018/054: 헤더 시장 토글(all/kospi/kosdaq) — 'all' 이면 필터하지 않는다.
  marketFilter?: 'all' | 'kospi' | 'kosdaq'
  onStockSelect: (code: string) => void
  onSelectAll?: (codes: string[]) => void
  selectedStocks: Set<string>
  // AC-SUX-061 (REQ-SUX-058): 좁은 화면 열 접기 단계(0..3). 기본 0(전체 표시 — AC-SUX-032 default 가시성).
  collapseLevel?: number
  // SPEC-PRICE-BADGES-001 (REQ-PBG-012): 과열 임계값 메타 — 응답의 pbg_thresholds.
  // 표시 문구에만 쓰인다(배지 판정은 백엔드 단계 값). 없으면 기준 줄을 생략한다.
  pbgThresholds?: Record<string, number> | null
  // SPEC-THEME-TAGS-001 (REQ-TTG-014): 컨테이너(StockExplorer)가 받아 넘기는 테마 태그 상태.
  // 선택 prop — 넘기지 않으면 태그 자리를 아예 그리지 않는다(plan.md §6.2).
  themeTags?: ThemeTagsState
  // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009, D1=A): 1W% 열의 정의·구간. 컨테이너가
  // stage 응답 루트에서 받아 넘긴다. 없으면 툴팁 없이 기존 표기만 유지한다.
  w1Definition?: W1DefinitionFields | null
  // SPEC-WEAK-BASE-LISTS-001 (REQ-WBL-012/013): 목록 칩 상태와 임계값 메타. 컨테이너
  // (StockExplorer)가 실제로 넘긴다 — 웨이브 3 배선 누락 전례 재발 방지.
  // weak_base 값 자체는 candidates 의 각 행에 실려 온다.
  weakBaseList?: WeakBaseListId | null
  weakBaseThresholds?: Record<string, number> | null
}

type SortKey = 'name' | 'market' | 'stage' | 'rs_12m' | 'chg_1m' | 'volume_ratio'
type SortDir = 'asc' | 'desc'

// R5: Key checklist — evaluate the three criteria for a stock
interface ChecklistResult {
  ma: boolean    // close > sma50 > sma200
  vol: boolean   // volume_ratio >= 1.5
  rs: boolean    // rs_12m >= RS_STRONG_THRESHOLD
}

function computeChecklist(c: Stage2Candidate): ChecklistResult {
  // REQ-NLS-004 — sma50·sma200 이 null(신규 상장주)이면 MA 조건은 미충족(false)이다.
  // 기존(거짓 0.0)에서도 false 였으므로 분류된 종목의 화면은 바뀌지 않는다.
  const ma = c.sma50 != null && c.sma200 != null && c.close > c.sma50 && c.sma50 > c.sma200
  return {
    ma,
    // t52 — volume_ratio 가 null(평균 거래량 없음)이면 거래량 급증 조건 미충족이다.
    // null 은 0 으로 강제되지 않는다(결측과 실제 0의 구분 — ER-2).
    vol: c.volume_ratio != null && c.volume_ratio >= 1.5,
    rs: c.rs_12m >= RS_STRONG_THRESHOLD,
  }
}

// Render a single check indicator dot
function CheckDot({ pass, label, checkKey }: { pass: boolean; label: string; checkKey: string }): ReactElement {
  return (
    <span
      className={`check-dot ${pass ? 'check-pass' : 'check-fail'}`}
      data-check={checkKey}
      title={label}
    >
      {pass ? '●' : '○'}
    </span>
  )
}

// Determine badge class based on stage (integer 1-4) and RS rating
// SPEC-NEW-LISTING-STAGE-001 (REQ-NLS-009) — stage 가 null(신규 상장주)이면
// 미분류 배지를 그린다. 정수 1~4 판정은 그 아래에서 그대로다.
function getStageBadgeClass(candidate: Stage2Candidate): string {
  const { stage, stage_detail, rs_12m } = candidate

  if (stage == null) return 'stage-badge--unclassified'
  if (stage === 2) {
    // REQ-SDU-003: 60 매직넘버 제거 — RS_S2_STRONG_THRESHOLD 상수 사용.
    if (rs_12m > RS_S2_STRONG_THRESHOLD) return 'stage-badge--s2-strong'
    if (stage_detail?.toLowerCase().includes('entry')) return 'stage-badge--s2-entry'
    return 'stage-badge--s2'
  }
  if (stage === 1) return 'stage-badge--s1'
  if (stage === 3) return 'stage-badge--s3'
  if (stage === 4) return 'stage-badge--s4'
  return 'stage-badge--s1'
}

// ---------------------------------------------------------------------------
// SPEC-VALUE-LEADERS-001 (D-8): 종목 표 거래대금 3열 — 5일대금(억) · 거래대금비중(★) ·
// 상승/하락 대금비. 결측 칸은 "—"이고 td title 에 이유 문장이 들어간다(D-4).
// ---------------------------------------------------------------------------

const TV_REASON_TITLE: Record<string, string> = {
  insufficient_history: '거래 이력이 부족하다 (60거래일 미만 등)',
  no_down_days: '하락일이 없다',
  no_trades: '거래가 없었다',
  not_in_group_universe: '그룹 유니버스 밖 종목 — 비중·순위 없음',
}

function tvCellTitle(
  field: { value: number | null; reason: string | null } | undefined, label: string,
): string | undefined {
  if (field?.reason) {
    const known = TV_REASON_TITLE[field.reason]
    return `${label} — ${known ?? field.reason}`
  }
  return undefined
}

// @MX:NOTE: [AUTO] StockTable renders filtered/sorted stage candidates with multi-select support.
// AC-SUX-031 (REQ-SUX-029/030): 1W%/1M%/3M%/섹터비중 4열 상설 + ⊤(weight_capped) 마커.
// AC-SUX-061 (REQ-SUX-058): 좁은 화면 열 접기 — 섹터비중→Vol배→52W고 단일 상수 순서.
// 필터는 stageFilter(정수·'unclassified') + sectorFilter(단위별 — sectorLevel 기본 major;
// minor는 sector_minor 비교 — SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-016이 REQ-SUX-054 철회를 번복).

// SPEC-NEW-LISTING-GAP-001 (REQ-NLG-008): RS 칸 결측 사유 문구 — 사유별 툴팁.
const RS_REASON_TITLE: Record<NonNullable<Stage2Candidate['rs_missing_reason']>, string> = {
  insufficient_history: '상장 후 주봉 이력이 53주 미만이라 RS 등급을 계산할 수 없습니다',
  halted: '거래정지 종목은 RS 순위에서 제외됩니다',
  excluded: 'RS 순위 계산 대상에서 제외됐습니다',
}

// SPEC-WEAK-BASE-LISTS-001 (REQ-WBL-013) — 새 근거 열 결측 칸의 사유 문장(칸 설명
// title). 이유 코드는 백엔드 weak_base.py 의 코드와 같다.
const WB_REASON_TITLE: Record<string, string> = {
  missing_rs_13w: '13주 전 RS 등급을 계산할 수 없다(이력 부족 등)',
  missing_rs_now: '기준일 RS 등급 행이 없다',
  missing_avg_tv: '5일 평균 거래대금이 결측이다',
  missing_drawdown: '52주 고점(MAX52)이 결측이라 낙폭을 계산할 수 없다',
  missing_slope_state: '30주선 기울기 상태가 결측이다',
  missing_box_width: '13주 박스 폭을 계산할 수 없다(이력 부족 등)',
  missing_rs_3m_change: 'RS 3개월 등급의 현재 또는 13주 전 값이 결측이다',
  calc_unavailable: '계산 예외로 판정을 건너뛰었다',
  no_valid_members: '유효한 구성 종목이 없다',
}

function wbReasonTitle(metric: WeakBaseMetric | undefined): string {
  const reason = metric?.reason
  return reason ? (WB_REASON_TITLE[reason] ?? reason) : '결측'
}

// 결측이 아니면 형식화된 값을, 결측이면 "—" + 사유 title 을 그린다(REQ-WBL-013).
function WbMetricCell({ metric, format }: {
  metric: WeakBaseMetric | undefined
  format: (n: number) => string
}): ReactElement {
  const v = metric?.value
  if (v == null || typeof v !== 'number') {
    return <span title={wbReasonTitle(metric)}>—</span>
  }
  return <span>{format(v)}</span>
}

// 30주선 기울기 칸 — 값(sma30_slope_4w_pct)과 상태 라벨을 함께 보인다(REQ-WBL-013).
const SLOPE_STATE_LABEL: Record<string, string> = {
  rising: '상승',
  flat: '평평',
  falling: '하락',
}

function WbSlopeCell({ candidate }: { candidate: Stage2Candidate }): ReactElement {
  const slope = candidate.weekly30?.sma30_slope_4w_pct
  const state = candidate.weekly30?.slope_state
  if (slope?.value == null || state?.value == null) {
    const reason = slope?.reason ?? state?.reason
    return <span title={reason ? (WB_REASON_TITLE[reason] ?? reason) : '결측'}>—</span>
  }
  const label = SLOPE_STATE_LABEL[state.value] ?? state.value
  return (
    <span title={`30주선 4주 기울기 — ${slope.value.toFixed(2)}% (${label})`}>
      {slope.value.toFixed(2)}% {label}
    </span>
  )
}

export function StockTable({
  candidates,
  stageFilter,
  sectorFilter,
  sectorLevel = 'major',
  marketFilter = 'all',
  onStockSelect,
  onSelectAll,
  selectedStocks,
  collapseLevel = 0,
  pbgThresholds = null,
  themeTags,
  w1Definition = null,
  weakBaseList = null,
  weakBaseThresholds = null,
}: StockTableProps): ReactElement {
  const [sortKey, setSortKey] = useState<SortKey>('rs_12m')
  const [sortDir, setSortDir] = useState<SortDir>('desc')

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir('desc')
    }
  }

  // 모집단 판정은 stockFilter.ts 단일 출처를 쓴다 — 푸터 종목 수도 같은 술어를 통과한다.
  const filtered = filterCandidates(candidates, { stageFilter, sectorFilter, sectorLevel, marketFilter, weakBaseList })

  // SPEC-WEAK-BASE-LISTS-001 (REQ-WBL-013): 목록이 켜졌을 때만 기존 열 뒤에 그 목록의
  // 새 근거 열을 더한다. 꺼진 상태(weakBaseList=null)의 표·열·순서는 이 SPEC 이전과
  // 같다(REQ-WBL-016).
  const showCollapsedColumns = weakBaseList === 'collapsed'
  const showBaseColumns = weakBaseList === 'base'
  const drawdownTitle = weakBaseThresholds != null && weakBaseThresholds.drawdown_max_pct != null
    ? `52주 고점 대비 낙폭 ${weakBaseThresholds.drawdown_max_pct}% 이하`
    : '52주 고점 대비 낙폭'
  const rs13wTitle = weakBaseThresholds != null && weakBaseThresholds.rs_12m_strong_min != null
    ? `13주 전 RS 등급 (목록 기준 ${weakBaseThresholds.rs_12m_strong_min} 이상)`
    : '13주 전 RS 등급'
  const boxTitle = weakBaseThresholds != null && weakBaseThresholds.box_width_max_pct != null
    ? `13주 박스 폭 ${weakBaseThresholds.box_width_max_pct}% 이내`
    : '13주 박스 폭'
  const rs3mTitle = weakBaseThresholds != null && weakBaseThresholds.rs_3m_change_min != null
    ? `RS 3개월 등급 변화 +${weakBaseThresholds.rs_3m_change_min}포인트 이상`
    : 'RS 3개월 등급 변화'

  // Apply sorting
  // SPEC-NEW-LISTING-STAGE-001 (REQ-NLS-010) — 정렬 키 값이 null(stage·chg_1m 결측)
  // 인 행은 오름·내림 어느 방향에서도 맨 뒤로 보낸다. 현행 `?? ''` 는 null 을 0 처럼
  // 비교해 신규 상장주가 정렬 중간에 섞였다.
  const sorted = [...filtered].sort((a, b) => {
    const aNull = a[sortKey] == null
    const bNull = b[sortKey] == null
    if (aNull && !bNull) return 1
    if (!aNull && bNull) return -1
    let aVal: string | number = a[sortKey] ?? ''
    let bVal: string | number = b[sortKey] ?? ''
    if (typeof aVal === 'string') aVal = aVal.toLowerCase()
    if (typeof bVal === 'string') bVal = bVal.toLowerCase()
    if (aVal < bVal) return sortDir === 'asc' ? -1 : 1
    if (aVal > bVal) return sortDir === 'asc' ? 1 : -1
    return 0
  })

  const renderSortIndicator = (key: SortKey) => {
    if (sortKey !== key) return null
    return sortDir === 'asc' ? ' ▲' : ' ▼'
  }

  // 전체선택 상태 계산
  const allSelected = sorted.length > 0 && sorted.every((c) => selectedStocks.has(c.code))
  const someSelected = sorted.some((c) => selectedStocks.has(c.code))

  const handleSelectAll = () => {
    if (onSelectAll) {
      if (allSelected) {
        onSelectAll([])  // 전체 해제
      } else {
        onSelectAll(sorted.map((c) => c.code))  // 전체 선택
      }
    }
  }

  // AC-SUX-061: 숨겨진 열 집합 + 가로 스크롤 한계 도달 여부
  const hidden = hiddenColumnKeys(collapseLevel)
  const allCollapsibleHidden = collapseLevel >= COLLAPSE_ORDER.length
  const colHidden = (key: string): boolean => hidden.has(key)
  // invariant 열은 어떤 collapseLevel 에서도 숨기지 않는다(Lesson #3).
  void INVARIANT_COLUMN_KEYS

  return (
    <div
      className="stock-table-wrapper"
      data-collapse-level={collapseLevel}
      data-overflow-scroll={allCollapsibleHidden ? 'true' : undefined}
    >
      <table className="stock-table" data-testid="stock-table">
        <thead>
          <tr>
            <th style={{ width: 32 }}>
              <input
                type="checkbox"
                checked={allSelected}
                ref={(el) => {
                  if (el) el.indeterminate = someSelected && !allSelected
                }}
                onChange={handleSelectAll}
                aria-label="Select all"
              />
            </th>
            <th data-col-key="name" onClick={() => handleSort('name')}>
              Name{renderSortIndicator('name')}
            </th>
            <th data-col-key="market" onClick={() => handleSort('market')}>
              Market{renderSortIndicator('market')}
            </th>
            <th data-col-key="stage" onClick={() => handleSort('stage')}>
              Stage{renderSortIndicator('stage')}
            </th>
            <th data-col-key="rs_12m" onClick={() => handleSort('rs_12m')}>
              RS{renderSortIndicator('rs_12m')}
            </th>
            {/* AC-SUX-031 (REQ-SUX-029): 기간 3열 상설 */}
            <th data-col-key="chg_1w" className={w1Definition ? 'def-tooltip' : undefined}
                title={w1Definition ? w1TooltipTitle(w1Definition) : undefined}>1W%</th>
            <th data-col-key="chg_1m" onClick={() => handleSort('chg_1m')}>
              1M%{renderSortIndicator('chg_1m')}
            </th>
            <th data-col-key="chg_3m">3M%</th>
            {/* t52 — SortKey 선언만 있고 헤더 클릭 배선이 없어 Vol배 정렬이
                도달할 수 없었다. 배선을 더하고, null 행은 공용 규칙(맨 뒤)을 따른다. */}
            <th data-col-key="volume_ratio" data-collapsed={colHidden('volume_ratio') || undefined}
                onClick={() => handleSort('volume_ratio')}>
              Vol배{renderSortIndicator('volume_ratio')}
            </th>
            <th data-col-key="near_52w_high" data-collapsed={colHidden('near_52w_high') || undefined}>
              52W고
            </th>
            <th data-col-key="weight_in_sector" data-collapsed={colHidden('weight_in_sector') || undefined}>
              섹터비중
            </th>
            {/* SPEC-VALUE-LEADERS-001 (D-8): 거래대금 3열 — 좁은 화면에서 새 열부터 접힌다 */}
            <th data-col-key="avg_tv_5d" data-collapsed={colHidden('avg_tv_5d') || undefined}>
              5일대금(억)
            </th>
            <th data-col-key="tv_share_in_group" data-collapsed={colHidden('tv_share_in_group') || undefined}>
              거래대금비중
            </th>
            <th data-col-key="ud_tv_ratio" data-collapsed={colHidden('ud_tv_ratio') || undefined}>
              상승/하락 대금비
            </th>
            {/* SPEC-WEAK-BASE-LISTS-001 (REQ-WBL-013): 목록이 켜졌을 때만 기존 열 뒤에
                새 근거 열을 더한다(D2=A). 새 열은 접기 비대상(REQ-WBL-014)이다. */}
            {showCollapsedColumns && (
              <>
                <th data-col-key="wb_rs_12m_13w_ago" title={rs13wTitle}>RS 13주 전</th>
                <th data-col-key="wb_drawdown" title={drawdownTitle}>낙폭</th>
              </>
            )}
            {showBaseColumns && (
              <>
                <th data-col-key="wb_slope" title="30주선 4주 기울기(%)와 상태">30주선 기울기</th>
                <th data-col-key="wb_box_width" title={boxTitle}>박스 폭</th>
                <th data-col-key="wb_rs_3m_change" title={rs3mTitle}>RS3M 변화</th>
                <th data-col-key="wb_drawdown" title={drawdownTitle}>낙폭</th>
              </>
            )}
            <th>Check</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((c) => {
            const badgeClass = getStageBadgeClass(c)
            // REQ-NLS-009 — stage_detail 이 null(신규 상장주)인 행도 TypeError 없이 렌더.
            const isEntry = c.stage_detail?.toLowerCase().includes('entry') === true
            // AC-SUX-053 (ER-2): 결측을 0 으로 대체하지 않는다 — 색·바 폭 채널도 결측이면 중립.
            // REQ-NLS-004 — chg_1m 이 null(신규 상장주)인 행도 같은 결측 경로로 그린다.
            const chg = c.chg_1m == null || Number.isNaN(c.chg_1m) ? null : c.chg_1m
            const chgColor = chg == null ? 'neutral' : chg >= 0 ? 'positive' : 'negative'
            // R4: Trend bar — width proportional to |chg_1m|, capped at 100% at 20%
            const trendBarWidth = chg == null ? 0 : Math.min(Math.abs(chg) / 20 * 100, 100)
            const trendBarClass = chg == null ? 'trend-bar--neutral' : chg >= 0 ? 'trend-bar--positive' : 'trend-bar--negative'

            const checklist = computeChecklist(c)


            // 접힌 열의 값을 행 툴팁으로 노출(AC-SUX-061 — 정보 소실 방지)
            const collapsedSummary: string[] = []
            if (colHidden('weight_in_sector') && c.weight_in_sector != null) {
              collapsedSummary.push(`섹터비중 ${(c.weight_in_sector * 100).toFixed(1)}%${c.weight_capped ? ' ⊤' : ''}`)
            }
            if (colHidden('avg_tv_5d') && c.avg_tv_5d?.value != null) collapsedSummary.push(`5일대금 ${c.avg_tv_5d.value.toFixed(1)}억`)
            if (colHidden('tv_share_in_group') && c.tv_share_in_group?.value != null) collapsedSummary.push(`거래대금비중 ${c.tv_share_in_group.value.toFixed(1)}%`)
            if (colHidden('ud_tv_ratio') && c.ud_tv_ratio?.value != null) collapsedSummary.push(`상승/하락 대금비 ${c.ud_tv_ratio.value.toFixed(2)}`)
            if (colHidden('volume_ratio') && c.volume_ratio != null) collapsedSummary.push(`Vol배 ${c.volume_ratio.toFixed(2)}`)
            if (colHidden('near_52w_high')) collapsedSummary.push(`52W고 ${c.near_52w_high ? '근접' : '–'}`)

            return (
              <tr key={c.code} title={collapsedSummary.length > 0 ? collapsedSummary.join(' / ') : undefined}>
                <td>
                  <input
                    type="checkbox"
                    checked={selectedStocks.has(c.code)}
                    onChange={() => onStockSelect(c.code)}
                    aria-label={`Select ${c.name}`}
                  />
                </td>
                <td data-col-key="name">
                  <span className="stock-name">{c.name}</span>
                  <span className="stock-code"> {c.code}</span>
                  {/* SPEC-THEME-TAGS-001 (REQ-TTG-012): 이름 칸 아래 테마 태그 — 새 열 없다(Q4).
                      prop이 없으면 태그 자리를 그리지 않아 컨테이너 배선 누락이 RED로 잡힌다(AC-TTG-010). */}
                  {themeTags && (
                    <ThemeTags
                      code={c.code}
                      tags={themeTags.tags}
                      completedAt={themeTags.completedAt}
                      loadFailed={themeTags.loadFailed}
                    />
                  )}
                </td>
                <td data-col-key="market">{c.market}</td>
                <td data-col-key="stage" title={stageCellTitle(c, pbgThresholds)}>
                  {/* SPEC-NEW-LISTING-STAGE-001 (REQ-NLS-009) — stage null(신규 상장주)
                      행은 "—" 배지 + 사유 툴팁이다. "Snull" 이 화면에 나오지 않는다. */}
                  {c.stage == null ? (
                    <span
                      className="stage-badge stage-badge--unclassified"
                      title="주봉 이력이 부족해 Stage를 분류할 수 없습니다"
                    >
                      —
                    </span>
                  ) : (
                    <span
                      className={`stage-badge ${badgeClass}`}
                      // REQ-SDU-003: s2-strong 은 RS>60 판정 — 상수 유래 title 로 근거 노출.
                      title={badgeClass === 'stage-badge--s2-strong' ? `RS ${RS_S2_STRONG_THRESHOLD} 초과 강세 판정` : undefined}
                    >
                      S{c.stage}
                    </span>
                  )}
                  {isEntry && <span className="entry-star">★</span>}
                  {/* SPEC-PRICE-BADGES-001 (D4·D8): Stage 칸 옆 과열 배지 — 새 열 없음.
                      없음(none)은 배지가 없고, 결측(null)은 "—"와 이유 툴팁이다(REQ-PBG-012·013).
                      Stage 칸 안에 있으므로 어떤 접기 단계에서도 사라지지 않는다(교훈 #3). */}
                  {(() => {
                    const levelValue = c.overheat?.level?.value
                    const label = overheatBadgeLabel(levelValue)
                    if (c.overheat == null) return null
                    if (label) {
                      return (
                        <span
                          className={`pbg-badge pbg-badge--${levelValue}`}
                          data-testid="pbg-overheat-badge"
                          title={overheatBadgeTitle(pbgThresholds, levelValue)}
                        >
                          {label}
                        </span>
                      )
                    }
                    if (levelValue === null) {
                      return (
                        <span
                          className="pbg-badge pbg-badge--missing"
                          data-testid="pbg-overheat-badge"
                          title={`과열 단계 결측 — ${reasonText(c.overheat.level?.reason)}`}
                        >
                          —
                        </span>
                      )
                    }
                    return null  // 'none' — 배지 없음
                  })()}
                </td>
                <td data-col-key="rs_12m">
                  {/* SPEC-NEW-LISTING-GAP-001 (REQ-NLG-008): RS 등급 행이 없는 종목은
                      값을 그리지 않고 사유를 그린다. 사유 없는 행은 지금처럼 metric-cell. */}
                  {c.rs_missing_reason ? (
                    <span
                      className="rs-reason-cell"
                      data-testid="rs-reason-cell"
                      data-reason={c.rs_missing_reason}
                      title={RS_REASON_TITLE[c.rs_missing_reason]}
                    >
                      {c.rs_missing_reason === 'insufficient_history' ? '계산 불가' : '–'}
                    </span>
                  ) : (
                    <MetricCell value={c.rs_12m} format={rating0} />
                  )}
                  {/* SPEC-RS-REBALANCE-001 REQ-RSR-015·016: 열기 배지 — 1개월 RS(rs_1m) ≥ RS_TOP_THRESHOLD, 상수 유래 title */}
                  {isRsHeat(c.rs_1m, RS_TOP_THRESHOLD) && (
                    <span className="rs-heat-badge" data-testid="rs-heat-badge" title={rsHeatTitle(RS_TOP_THRESHOLD)}>
                      {RS_HEAT_LABEL}
                    </span>
                  )}
                </td>
                <td data-col-key="chg_1w">
                  {/* REQ-DFR-009 — 1W 값 자체의 정의·구간 툴팁(종목 단위 trading_days_5). */}
                  <span className={w1Definition ? 'def-tooltip' : undefined}
                        title={w1Definition ? w1TooltipTitle(w1Definition) : undefined}>
                    <MetricCell value={c.chg_1w} format={percent1} />
                  </span>
                </td>
                <td data-col-key="chg_1m" className={`chg-cell ${chgColor}`}>
                  <div className="chg-cell-inner">
                    <MetricCell value={c.chg_1m} format={percent2} />
                    <div
                      className={`trend-bar ${trendBarClass}`}
                      style={{ width: `${trendBarWidth}%` }}
                      aria-hidden="true"
                    />
                  </div>
                </td>
                <td data-col-key="chg_3m"><MetricCell value={c.chg_3m} format={percent1} /></td>
                <td
                  data-col-key="volume_ratio"
                  data-collapsed={colHidden('volume_ratio') || undefined}
                  // t52 — 평균 거래량이 없는 종목(null)은 '–'(MetricCell 결측)이고
                  // 사유 툴팁을 싣는다. 정렬은 공용 null 규칙(맨 뒤)을 따른다.
                  title={c.volume_ratio_missing_reason
                    ? 'Vol배 — 상장 후 주봉 이력이 부족해 평균 거래량을 계산할 수 없습니다'
                    : undefined}
                >
                  <MetricCell value={c.volume_ratio} format={(n) => n.toFixed(2)} />
                </td>
                <td data-col-key="near_52w_high" data-collapsed={colHidden('near_52w_high') || undefined}>
                  {/* SPEC-NEW-LISTING-GAP-001 (REQ-NLG-009): null 만 "계산 불가".
                      undefined(구 픽스처)·false·true 는 지금처럼 – / – / ● 이다. */}
                  {c.near_52w_high === null ? (
                    <span
                      className="high52-reason-cell"
                      data-testid="high52-reason-cell"
                      title="52주 이력이 부족합니다"
                    >
                      계산 불가
                    </span>
                  ) : (
                    c.near_52w_high ? '●' : '–'
                  )}
                </td>
                <td data-col-key="weight_in_sector" data-collapsed={colHidden('weight_in_sector') || undefined}>
                  <MetricCell value={c.weight_in_sector} format={(n) => `${(n * 100).toFixed(1)}%`} />
                  {/* AC-SUX-031 (REQ-SUX-030): 상한 적용 종목 ⊤ 마커 (본문 상설) */}
                  {c.weight_capped && <span className="weight-cap-marker" aria-label="시총 상한 적용">⊤</span>}
                </td>
                {/* SPEC-VALUE-LEADERS-001 (D-8): 5일대금(억) */}
                <td
                  data-col-key="avg_tv_5d"
                  data-collapsed={colHidden('avg_tv_5d') || undefined}
                  title={tvCellTitle(c.avg_tv_5d, '5일 평균 거래대금')}
                >
                  <MetricCell value={c.avg_tv_5d?.value ?? null} format={(n) => n.toFixed(1)} />
                </td>
                {/* 거래대금비중 — 대장이면 ★ (AC-VLD-016 (4)) */}
                <td
                  data-col-key="tv_share_in_group"
                  data-collapsed={colHidden('tv_share_in_group') || undefined}
                  title={tvCellTitle(c.tv_share_in_group, '그룹 내 거래대금 비중')}
                >
                  <MetricCell value={c.tv_share_in_group?.value ?? null} format={(n) => `${n.toFixed(1)}%`} />
                  {c.is_tv_leader === true && (
                    <span className="tv-leader-star" data-testid="tv-leader-star" title="그룹 대장 — 1위이면서 5일 평균 거래대금 50억 이상">
                      ★
                    </span>
                  )}
                </td>
                {/* 상승/하락 대금비 */}
                <td
                  data-col-key="ud_tv_ratio"
                  data-collapsed={colHidden('ud_tv_ratio') || undefined}
                  title={tvCellTitle(c.ud_tv_ratio, '상승일/하락일 거래대금 비')}
                >
                  <MetricCell value={c.ud_tv_ratio?.value ?? null} format={(n) => n.toFixed(2)} />
                </td>
                {/* SPEC-WEAK-BASE-LISTS-001 (REQ-WBL-013): 목록별 근거 열 셀. 결측 칸은
                    "—"이고 칸 설명(title)에 이유 코드 설명이 있다. */}
                {showCollapsedColumns && (
                  <>
                    <td data-col-key="wb_rs_12m_13w_ago">
                      <WbMetricCell metric={c.weak_base?.rs_12m_13w_ago} format={(n) => n.toFixed(0)} />
                    </td>
                    <td data-col-key="wb_drawdown">
                      <WbMetricCell metric={c.weak_base?.drawdown_52w_pct} format={(n) => `${n.toFixed(1)}%`} />
                    </td>
                  </>
                )}
                {showBaseColumns && (
                  <>
                    <td data-col-key="wb_slope">
                      <WbSlopeCell candidate={c} />
                    </td>
                    <td data-col-key="wb_box_width">
                      <WbMetricCell metric={c.weak_base?.box_width_13w_pct} format={(n) => `${n.toFixed(1)}%`} />
                    </td>
                    <td data-col-key="wb_rs_3m_change">
                      <WbMetricCell metric={c.weak_base?.rs_3m_change} format={(n) => `${n >= 0 ? '+' : ''}${n.toFixed(1)}`} />
                    </td>
                    <td data-col-key="wb_drawdown">
                      <WbMetricCell metric={c.weak_base?.drawdown_52w_pct} format={(n) => `${n.toFixed(1)}%`} />
                    </td>
                  </>
                )}
                <td className="checklist-cell">
                  <CheckDot pass={checklist.ma} label="MA Aligned (close > SMA50 > SMA200)" checkKey="ma" />
                  <CheckDot pass={checklist.vol} label="Vol Surge (ratio ≥ 1.5)" checkKey="vol" />
                  <CheckDot pass={checklist.rs} label={`RS Strong (≥ ${RS_STRONG_THRESHOLD})`} checkKey="rs" />
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
