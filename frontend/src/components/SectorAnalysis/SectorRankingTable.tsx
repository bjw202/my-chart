// @MX:NOTE: [AUTO] SectorRankingTable renders sector ranking with sortable columns, color-coded cells,
//   rank-change 4-state (AC-SUX-025), rank total 병기 (AC-SUX-058), 가중 배지 (AC-SUX-026),
//   제외 섹터 영역 (AC-SUX-019). rank 는 응답 값을 그대로 표시 — 재계산하지 않는다 (AC-SUX-021).
// @MX:SPEC: SPEC-TOPDOWN-001D R1, SPEC-SECTOR-UX-001 M4
import type { ReactElement } from 'react'
import type { SectorRankItem, ExcludedSector } from '../../types/market'
// SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012) — 섹터 1W(anchor_7d) 정의·구간 툴팁.
import { w1TooltipTitle } from '../../types/stage'
import type { W1DefinitionFields } from '../../types/stage'
// D6 / AC-SUX-052: 셀 5상태는 공용 MetricCell 이 전담한다 (화면별 표기 발산 방지).
import { MetricCell, percent1, rating0, pct0 } from '../common/MetricCell'
// REQ-SDU-003: RS 임계값 상수 — 라벨 title 이 상수에서 나온다.
import { RS_TOP_THRESHOLD } from '../../utils/rsMetrics'

interface SectorRankingTableProps {
  sectors: SectorRankItem[]
  sortField: string
  sortDirection: 'asc' | 'desc'
  onSort: (field: string) => void
  onSectorClick: (sectorName: string) => void
  selectedSector: string | null
  // AC-SUX-019 (REQ-SUX-017): 순위 대상 제외 섹터 목록 — 표 하단 영역 렌더.
  excluded?: ExcludedSector[]
  // AC-SUX-025 (REQ-SUX-023): rank_change 기준일 — Rank 열 헤더에 표기.
  baselineDate?: string | null
  // M7 (REQ-SDU-009): 활성 기간 — 해당 기간 수익률 열 헤더에 (순위 기준) 마커.
  // 기간 랭킹이 실제 활성일 때만 부모가 넘긴다(마커가 거짓을 말하지 않게).
  activePeriod?: '1w' | '1m' | '3m'
  // M7 (REQ-SDU-007): data[] 부재/전량 조인 실패로 composite 폴백 중이면 캡션이 그 사실을 말한다.
  compositeFallback?: boolean
  // M7 (EF-2) / 리뷰 F6: 기간 랭킹 활성 중 이번 기간 순위가 없어(data[] 미포함 또는
  // rank 미산출 — 조인 실패와 rank null 모두) composite 순위를 유지한 섹터 수.
  partialFallbackCount?: number
  // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012): 섹터 1W(anchor_7d)의 정의·구간.
  // 컨테이너(SectorAnalysis)가 ranking 응답 루트에서 받아 넘긴다.
  w1Definition?: W1DefinitionFields | null
}

// 가중 방식 배지 (AC-SUX-026 / REQ-SUX-024): 초과수익률 3열 = ⓦ(시총가중, 상한10%),
// RS/신고가/Stage 계열 = ⓔ(등가중). 배지는 본문 상설(hover-only 아님, A5 모바일 대응).
type WeightBadge = 'W' | 'E' | undefined

interface ColumnDef {
  label: string
  field: string
  align: 'left' | 'right'
  badge: WeightBadge
}

const COLUMNS: ColumnDef[] = [
  { label: 'Rank', field: 'rank', align: 'right', badge: undefined },
  { label: 'Sector', field: 'name', align: 'left', badge: undefined },
  { label: '1W', field: 'excess_w1', align: 'right', badge: 'W' },
  { label: '1M', field: 'excess_m1', align: 'right', badge: 'W' },
  { label: '3M', field: 'excess_m3', align: 'right', badge: 'W' },
  { label: 'RS Avg', field: 'rs_avg', align: 'right', badge: 'E' },
  // SPEC-RS-REBALANCE-001 REQ-RSR-017: 중앙값 열 — 평균·중앙값·breadth(RS 80+ 비중) 셋을 인접 배치.
  // 소수 대형 강세주가 평균을 끌어올린 섹터는 평균과 중앙값이 벌어진다.
  { label: 'RS Med', field: 'rs_med', align: 'right', badge: 'E' },
  // REQ-SDU-004: 'RS Top %' → 'RS 80+ 비중' — RS 점수가 아니라 "RS≥80 종목 비율"임을 정확히 서술.
  { label: 'RS 80+ 비중', field: 'rs_top_pct', align: 'right', badge: 'E' },
  // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-015 — RS 1개월 중앙값·방향. RS 80+ 비중 바로
  // 오른쪽(RS Avg·RS Med·RS 80+ 비중 인접 관계 보존). ⓔ 배지 없다(REQ-WBL-011 —
  // 평범한 값과 방향 라벨뿐)이고 정렬 대상이 아니다.
  // aside 리뷰 F25 — 열 이름을 실제 계산 의미대로 고친다: 섹터 RS_1M 등급 중앙값의
  // 직전 주간 막대 대비 변화(진행 중인 주에는 직전 금요일과 비교). 계산은 그대로 둔다.
  { label: 'RS등급 변화(직전 주 대비)', field: 'rs_1m_med', align: 'right', badge: undefined },
  { label: '52W High %', field: 'nh_pct', align: 'right', badge: 'E' },
  { label: 'Stage 2 %', field: 'stage2_pct', align: 'right', badge: 'E' },
  { label: 'Composite', field: 'composite_score', align: 'right', badge: undefined },
]

const BADGE_GLYPH: Record<NonNullable<WeightBadge>, string> = { W: 'ⓦ', E: 'ⓔ' }
const BADGE_TITLE: Record<NonNullable<WeightBadge>, string> = {
  W: '시총가중 (상한 10%)',
  E: '등가중',
}

// SPEC-WEAK-BASE-LISTS-001 REQ-WBL-015 — RS 1M 방향 텍스트 라벨(색만으로 구분 금지).
const RS1M_DIR_LABEL: Record<string, string> = {
  up: '상승',
  flat: '보합',
  down: '하락',
}

// ---------------------------------------------------------------------------
// SPEC-VALUE-LEADERS-001 (D-8·D-11): 그룹 거래대금 3열 — 그룹액션 · 쏠림 · 대금비중Δ.
// 결측 칸은 "—"이고 td title 에 이유 문장이 들어간다(D-4). 대금비중Δ 의 툴팁·보조
// 라벨은 "5거래일 변화"이며 "주간"이라는 낱말을 쓰지 않는다(D-11).
// ---------------------------------------------------------------------------

const TV_CONCENTRATION_THRESHOLD = 80

const TV_REASON_TITLE: Record<string, string> = {
  insufficient_history: '거래 이력이 부족하다 (60거래일 미만 등)',
  zero_denominator: '분모가 0이다 (그룹 전체 거래정지 등)',
  no_valid_members: '유효 구성원이 없다 (전 종목 거래정지)',
  below_liquidity_floor: '1위 종목이 유동성 하한 미달',
  not_in_group_universe: '그룹 유니버스 밖 종목',
}

function tvReasonTitle(
  field: { reason: string | null } | undefined, prefix: string,
): string | undefined {
  if (field?.reason) {
    const known = TV_REASON_TITLE[field.reason]
    return `${prefix} — ${known ?? field.reason}`
  }
  return prefix
}

// t60 — 제외 사유 코드의 화면 표시용 한글 이름. 서버(my_chart/analysis/sector_metrics.py
// 624·932·937행)가 내는 제외 사유는 이 3종뿐이다(2026-12-04 grep 전수 확인). 모르는
// 코드는 원문 그대로 보이고, 원문 코드는 meta span 의 title 에 남긴다(응답 값 불변).
const EXCLUDED_REASON_LABEL: Record<string, string> = {
  insufficient_members: '구성 종목 부족',
  no_members: '구성 종목 없음',
  excess_return_missing: '초과수익률 없음',
}

// AC-VLD-016 (9): 그룹액션 칸의 title 에 동반 상승 비율(%)과 배수(×)가 모두 있다.
function groupActionTitle(sector: SectorRankItem): string | undefined {
  if (sector.group_action == null) {
    return tvReasonTitle(sector.tv_breadth_5d ?? sector.tv_multiple_5d_60d,
      '그룹액션 판정 불가')
  }
  const breadth = sector.tv_breadth_5d?.value
  const multiple = sector.tv_multiple_5d_60d?.value
  const parts: string[] = ['그룹액션 조건: 동반 상승']
  if (breadth != null) parts.push(`${breadth.toFixed(0)}%`)
  if (multiple != null) parts.push(`· 배수 ${multiple.toFixed(1)}×`)
  return parts.join(' ')
}

// ---------------------------------------------------------------------------
// SPEC-SECTOR-SMALL-GROUPS-001 (REQ-SSG-008): 제외 항목 거래대금 칩.
// tv 키가 있는 항목(minor 응답의 insufficient_members 항목)에만 칩 영역을 그린다.
// 키가 없는 항목(기본 응답·그 외 사유)은 지금과 똑같이 그린다(REQ-SSG-009 — 메타
// 텍스트는 칩 유무와 무관하게 유지). 정보는 칩 텍스트로 보인다 — title 속성은
// 부가 설명일 뿐이다(hover 전용 요소 금지, M7.perf-mobile 준수).
// ---------------------------------------------------------------------------

function excludedTvLeaderText(item: ExcludedSector): string {
  const leader = item.tv_leader_name
  if (leader?.value) return leader.value
  if (leader?.reason) return TV_REASON_TITLE[leader.reason] ?? leader.reason
  return '—'
}

function renderExcludedTvChips(item: ExcludedSector): ReactElement | null {
  // 키 존재 가드 — minor insufficient 항목에만 8키가 얹힌다(REQ-SSG-004).
  if (item.tv_multiple_5d_60d === undefined) return null
  const multiple = item.tv_multiple_5d_60d.value
  const breadth = item.tv_breadth_5d?.value
  return (
    <span
      className="excluded-sector-tv-chips"
      data-testid="excluded-sector-tv-chips"
    >
      <span
        className="excluded-tv-chip excluded-tv-multiple"
        data-testid="excluded-tv-multiple"
        title={tvReasonTitle(item.tv_multiple_5d_60d, '5일 평균 거래대금 ÷ 60일 평균 (배)')}
      >
        {multiple != null ? `${multiple.toFixed(2)}배` : '—'}
      </span>
      <span
        className="excluded-tv-chip excluded-tv-leader"
        data-testid="excluded-tv-leader"
        title={tvReasonTitle(item.tv_leader_name, '거래대금 1위 종목 (1위 5일 평균 50억 미만이면 사유 표시)')}
      >
        {excludedTvLeaderText(item)}
      </span>
      <span
        className="excluded-tv-chip excluded-tv-breadth"
        data-testid="excluded-tv-breadth"
        title={tvReasonTitle(item.tv_breadth_5d, '최근 5일 수익률 +5% 이상 구성 종목 비율 (%)')}
      >
        {breadth != null ? `동반 ${Math.round(breadth)}%` : '—'}
      </span>
      {item.group_action && (
        <span
          className="excluded-tv-chip excluded-tv-action"
          data-testid="excluded-tv-action"
          title="그룹액션 — 동반 상승 50% 이상·배수 1.3 이상"
        >
          액션
        </span>
      )}
      <span
        className="excluded-tv-chip excluded-tv-sample"
        data-testid="excluded-tv-sample"
        title="표본 크기 (구성 종목 수) — 작은 표본은 참고 신호로만 읽는다"
      >
        n={item.count}
      </span>
      {item.tv_single_member && (
        <span
          className="excluded-tv-chip excluded-tv-single"
          data-testid="excluded-tv-single"
          title="단일 종목 그룹 (5일 평균 거래대금이 있는 종목 1개) — 대장·비중·쏠림은 정보가 없다"
        >
          단일
        </span>
      )}
    </span>
  )
}

// AC-VLD-016 (10): 쏠림 칸 — 대장 이름 + 1위 비중 %, θc(80%) 이상 ⚠, 단일 종목 표지.
function concentrationTitle(sector: SectorRankItem): string | undefined {
  if (sector.tv_top1_share?.reason) {
    return tvReasonTitle(sector.tv_top1_share, '쏠림 결측')
  }
  if (sector.tv_single_member === true) return '단일 종목 그룹 — 쏠림 경고 대상 아님'
  return `1위 종목 거래대금 비중 (${TV_CONCENTRATION_THRESHOLD}% 이상이면 ⚠)`
}

// AC-VLD-016 (7): 대금비중Δ 툴팁은 "5거래일 변화"다("주간" 금지).
function shareChangeTitle(sector: SectorRankItem): string | undefined {
  return tvReasonTitle(sector.tv_share_change_1w, '섹터 거래대금 비중의 5거래일 변화(%p)')
}

// M7 (REQ-SDU-009): 활성 기간 → 수익률 열 필드 매핑. 세 열은 전부 유지된다(DEC-F4).
const PERIOD_COLUMN_FIELD: Record<'1w' | '1m' | '3m', string> = {
  '1w': 'excess_w1',
  '1m': 'excess_m1',
  '3m': 'excess_m3',
}

// AC-SUX-053 (ER-2): 결측은 배경색 채널에서도 0 으로 취급하지 않는다 — 색 없음.
// REQ-SDU-005 (M6): 세 번째 type 'rating' 추가 — 등급(rs_avg)과 비중(rs_top_pct)이
//   파란 램프를 공유하면 같은 값이 같은 색으로 보여 두 채널이 구분되지 않는다.
//   등급은 보라 채널, 비중은 기존 파란 채널을 쓴다(동일 값에서도 색이 다르다).
function getCellColor(value: number | null | undefined, type: 'return' | 'percentage' | 'rating'): string {
  if (value == null || Number.isNaN(value)) return 'transparent'
  if (type === 'return') {
    // Clamp to ±15 to handle large sector returns (API returns up to 16%+)
    if (value > 0) return `rgba(38, 166, 154, ${Math.min(Math.abs(value) / 15, 0.4)})`
    if (value < 0) return `rgba(239, 83, 80, ${Math.min(Math.abs(value) / 15, 0.4)})`
    return 'transparent'
  }
  if (type === 'rating') {
    // rating: RS 등급 0-100 — 보라 채널 (비중의 파란 채널과 구분)
    return `rgba(139, 92, 246, ${Math.min(value / 100, 0.3)})`
  }
  // percentage: 0-100 scale
  return `rgba(59, 130, 246, ${Math.min(value / 100, 0.3)})`
}

// AC-SUX-053 (ER-2): 무조건 toFixed(1) 경로는 제거되었다.
// 결측 처리는 MetricCell 이 담당하고, 이 포맷터는 유한 숫자만 받는다 (percent1 재export).
const formatReturn = percent1

// AC-SUX-025 (REQ-SUX-023): rank_change 4상태 — >0 ▲n / <0 ▼n / ==0 –(muted) / null 신규(muted+툴팁).
// 0(유지) 과 null(신규) 은 서로 다른 텍스트로 구분된다 (현행 둘 다 '-' 였던 결함 해소).
function RankChange({ change }: { change: number | null }): ReactElement {
  if (change == null) {
    return (
      <span
        className="rank-change rank-change--new"
        title="이번 기간에 신규로 순위 대상에 편입된 섹터 (기준일 대비 이전 순위 없음)"
      >
        신규
      </span>
    )
  }
  if (change > 0) {
    return <span className="rank-change rank-change--up">▲{change}</span>
  }
  if (change < 0) {
    return <span className="rank-change rank-change--down">▼{Math.abs(change)}</span>
  }
  return <span className="rank-change rank-change--flat">–</span>
}

export function SectorRankingTable({
  sectors,
  sortField,
  sortDirection,
  onSort,
  onSectorClick,
  selectedSector,
  excluded,
  baselineDate,
  activePeriod,
  compositeFallback,
  partialFallbackCount,
  w1Definition = null,
}: SectorRankingTableProps): ReactElement {
  // AC-SUX-058 (REQ-SUX-055): 분모 = 순위 대상 총수. data[] 중 rank !== null 인 개수에서 도출.
  // 총 섹터 수를 상수로 박지 않는다 — 시장 필터로 제외가 늘면 분모가 줄어든다.
  const totalRanked = sectors.filter(s => s.rank != null).length

  return (
    <div className="sector-ranking-table-wrapper">
      {/* M7 (REQ-SDU-007): composite 폴백 중임을 캡션이 말한다 — 조용한 폴백 금지 */}
      {compositeFallback && (
        <div className="ranking-basis-caption" data-testid="ranking-basis-caption">
          순위 기준: 종합점수(3기간 가중)
        </div>
      )}
      {/* M7 (EF-2) / 리뷰 F6: 부분 폴백 — 기간 순위가 없는 섹터의 순위 기준이 섞여 있음을 고지.
          원인은 이름 조인 실패와 rank 미산출 양쪽이 될 수 있어 단정하지 않는다. */}
      {!compositeFallback && (partialFallbackCount ?? 0) > 0 && (
        <div className="ranking-basis-caption" data-testid="ranking-basis-partial">
          일부 {partialFallbackCount}개 섹터는 이번 기간 순위가 없어 종합점수 순위 유지
        </div>
      )}
      <table className="sector-ranking-table" data-testid="sector-ranking-table">
        <thead>
          <tr>
            {COLUMNS.map(col => (
              <th
                key={col.field}
                style={{ textAlign: col.align }}
                onClick={col.field === 'rs_1m_med' ? undefined : () => onSort(col.field)}
                // REQ-SDU-003/004: 'RS 80+ 비중' 헤더 — 임계값이 상수에서 나온 title.
                title={
                  col.field === 'rs_top_pct'
                    ? `섹터 내 RS ${RS_TOP_THRESHOLD} 이상 종목의 비율`
                    : col.field === 'rs_med'
                      ? '섹터 내 종목 RS 중앙값 (RS 결측 종목 제외)'
                      // aside 리뷰 F25 — 열 이름이 뜻하는 계산을 머리글 툴팁으로도 보인다.
                      : col.field === 'rs_1m_med'
                        ? '섹터 소속 종목 RS 1개월 등급 중앙값이 직전 주간 막대보다 올랐는지/내렸는지 (진행 중인 주에는 직전 금요일과 비교)'
                        // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012): 1W 열 머리에 섹터 정의·구간.
                        : col.field === 'excess_w1' && w1Definition
                          ? w1TooltipTitle(w1Definition)
                          : undefined
                }
                className={col.field === 'excess_w1' && w1Definition ? 'def-tooltip' : undefined}
              >
                <span>{col.label}</span>
                {/* AC-SUX-025: Rank 열 헤더에 rank_change 기준일(baseline_date) 표기 */}
                {col.field === 'rank' && baselineDate && (
                  <span className="rank-baseline-date"> 기준 {baselineDate}</span>
                )}
                {/* AC-SUX-026: 가중 방식 배지 (본문 상설) */}
                {col.badge && (
                  <span
                    className="weight-badge"
                    title={BADGE_TITLE[col.badge]}
                    aria-label={BADGE_TITLE[col.badge]}
                  >
                    {BADGE_GLYPH[col.badge]}
                  </span>
                )}
                {/* M7 (REQ-SDU-009): 선택 기간 열에 (순위 기준) — 세 수익률 열은 모두 유지(DEC-F4) */}
                {activePeriod && col.field === PERIOD_COLUMN_FIELD[activePeriod] && (
                  <span className="rank-basis-marker"> (순위 기준)</span>
                )}
                {sortField === col.field && (
                  <span className="sort-arrow">{sortDirection === 'asc' ? ' ▲' : ' ▼'}</span>
                )}
              </th>
            ))}
            {/* SPEC-VALUE-LEADERS-001 (D-8): 그룹 거래대금 3열 — 기존 정렬 경로를
                건드리지 않게 COLUMNS 밖에서 정적 헤더로 붙인다(정렬 불가). */}
            <th style={{ textAlign: 'right' }} title="동반 상승·배수 조건 충족 여부">그룹액션</th>
            <th style={{ textAlign: 'left' }} title={`대장 종목과 1위 거래대금 비중 (${TV_CONCENTRATION_THRESHOLD}% 이상 ⚠)`}>쏠림</th>
            <th style={{ textAlign: 'right' }} title="섹터 거래대금 비중의 5거래일 변화(%p)">대금비중Δ</th>
          </tr>
        </thead>
        <tbody>
          {sectors.map(sector => (
            <tr
              key={sector.name}
              className={selectedSector === sector.name ? 'selected' : undefined}
              onClick={() => onSectorClick(sector.name)}
            >
              {/* AC-SUX-021: rank 열은 응답 값을 그대로 표시 (재계산 금지). AC-SUX-058: 분자/분모 병기 */}
              <td style={{ textAlign: 'right' }}>
                <span data-testid="rank-value">{sector.rank}</span>
                <span className="rank-total"> / {totalRanked}</span>
                {' '}<RankChange change={sector.rank_change} />
              </td>
              {/* Sector name */}
              <td style={{ textAlign: 'left' }}>
                {sector.name}
                {/* SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-012, AC-SMG-015) — 중분류 모드에서
                    이름 옆에 소속 대분류를 흐린 글씨로 표기. 대분류 모드 응답에는 이 키 자체가
                    없어(선택 필드) 기존 렌더링은 그대로다. */}
                {sector.parent_major != null && (
                  <span className="sector-parent-major" data-testid="sector-parent-major">
                    {' '}· {sector.parent_major}
                  </span>
                )}
              </td>
              {/* 1W excess return — REQ-DFR-009/012: 섹터 정의(anchor_7d)·구간 툴팁 */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.excess_returns.w1, 'return'),
                }}
              >
                <span
                  className={w1Definition ? 'def-tooltip' : undefined}
                  title={w1Definition ? w1TooltipTitle(w1Definition) : undefined}
                >
                  <MetricCell value={sector.excess_returns.w1} format={formatReturn} />
                </span>
              </td>
              {/* 1M excess return */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.excess_returns.m1, 'return'),
                }}
              >
                <MetricCell value={sector.excess_returns.m1} format={formatReturn} />
              </td>
              {/* 3M excess return */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.excess_returns.m3, 'return'),
                }}
              >
                <MetricCell value={sector.excess_returns.m3} format={formatReturn} />
              </td>
              {/* RS Avg — REQ-SDU-005 'rating' 채널(보라), REQ-SDU-001 rating0(3면 동일성) */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.rs_avg, 'rating'),
                }}
              >
                <MetricCell value={sector.rs_avg} format={rating0} />
              </td>
              {/* RS Med — REQ-RSR-017. 등급 값이므로 RS Avg 와 같은 'rating' 채널·rating0 포맷, 결측은 MetricCell 표기 */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.rs_med, 'rating'),
                }}
              >
                <MetricCell value={sector.rs_med} format={rating0} />
              </td>
              {/* RS 80+ 비중 — REQ-SDU-004 개명. 비중은 기존 파란 채널 유지 */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.rs_top_pct, 'percentage'),
                }}
              >
                <MetricCell value={sector.rs_top_pct} format={pct0} />
              </td>
              {/* SPEC-WEAK-BASE-LISTS-001 REQ-WBL-015 — RS 1M 중앙값·방향(텍스트 라벨,
                  색만으로 구분하지 않는다). 결측은 "—"+이유 title. ⓔ 배지 없다.
                  aside 리뷰 F25 — 툴팁도 실제 계산 의미(직전 주간 막대 대비 등급 변화)로 고친다. */}
              <td
                style={{ textAlign: 'right' }}
                title={sector.rs_1m_reason
                  ? `RS등급 변화 결측 — ${sector.rs_1m_reason}`
                  : '섹터 소속 종목 RS 1개월 등급 중앙값이 직전 주간 막대보다 올랐는지/내렸는지'}
              >
                {sector.rs_1m_med == null
                  ? '—'
                  : `${sector.rs_1m_med.toFixed(1)}${sector.rs_1m_dir ? ` ${RS1M_DIR_LABEL[sector.rs_1m_dir] ?? sector.rs_1m_dir}` : ''}`}
              </td>
              {/* 52W High % */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.nh_pct, 'percentage'),
                }}
              >
                <MetricCell value={sector.nh_pct} format={pct0} />
              </td>
              {/* Stage 2 % */}
              <td
                style={{
                  textAlign: 'right',
                  background: getCellColor(sector.stage2_pct, 'percentage'),
                }}
              >
                <MetricCell value={sector.stage2_pct} format={pct0} />
              </td>
              {/* Composite score (plan M4) */}
              <td style={{ textAlign: 'right' }}><MetricCell value={sector.composite_score} format={(n) => n.toFixed(2)} /></td>
              {/* SPEC-VALUE-LEADERS-001 (D-8): 그룹액션 — ✓/✗/—, 툴팁에 동반 상승 %·배수 × */}
              <td
                className="tv-action-cell"
                style={{ textAlign: 'right' }}
                data-testid="tv-action-cell"
                title={groupActionTitle(sector)}
              >
                {sector.group_action === true ? '✓' : sector.group_action === false ? '✗' : '—'}
              </td>
              {/* 쏠림 — 대장 이름 + 1위 비중 %, 80% 이상 ⚠, 단일 종목 표지 */}
              <td
                className="tv-concentration-cell"
                style={{ textAlign: 'left' }}
                data-testid="tv-concentration-cell"
                title={concentrationTitle(sector)}
              >
                {sector.tv_leader_name?.value ?? '—'}
                {sector.tv_top1_share?.value != null && (
                  <span className="tv-top1-share"> {sector.tv_top1_share.value.toFixed(1)}%</span>
                )}
                {sector.tv_concentrated === true && (
                  <span
                    className="tv-concentration-warn"
                    data-testid="tv-concentration-warn"
                    title={`1위 비중 ${TV_CONCENTRATION_THRESHOLD}% 이상`}
                  >
                    ⚠
                  </span>
                )}
                {sector.tv_single_member === true && (
                  <span className="tv-single-member-marker" data-testid="tv-single-member-marker">
                    단일
                  </span>
                )}
              </td>
              {/* 대금비중Δ — %p, 툴팁·보조 라벨 "5거래일 변화" (D-11) */}
              <td
                className="tv-share-change-cell"
                style={{ textAlign: 'right' }}
                data-testid="tv-share-change-cell"
                title={shareChangeTitle(sector)}
              >
                <MetricCell
                  value={sector.tv_share_change_1w?.value ?? null}
                  format={(n) => `${n >= 0 ? '+' : ''}${n.toFixed(1)}%p`}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* AC-SUX-026 (REQ-SUX-024): 가중 방식 범례 — 표 하단 한 줄 (본문 상설) */}
      <div className="weight-badge-legend">
        <span className="weight-badge">ⓦ</span> 시총가중(상한10%)
        {'  '}
        <span className="weight-badge">ⓔ</span> 등가중
      </div>

      {/* AC-SUX-019 (REQ-SUX-017): 순위 대상 제외 영역 — 표 하단. 빈 배열이면 렌더하지 않는다 (E2). */}
      {excluded && excluded.length > 0 && (
        <div className="excluded-sectors" data-testid="excluded-sectors">
          <div className="excluded-sectors-header">
            순위 대상 제외 ({excluded.length})
          </div>
          <ul className="excluded-sectors-list">
            {excluded.map(item => (
              <li key={item.sector} className="excluded-sector-item">
                <span className="excluded-sector-name">{item.sector}</span>
                {/* t60 — 사유는 한글 이름으로 보이고 원문 코드는 title 에 남긴다(응답 값 불변). */}
                <span className="excluded-sector-meta" title={item.reason}>
                  {' '}— {EXCLUDED_REASON_LABEL[item.reason] ?? item.reason} (n={item.count})
                </span>
                {renderExcludedTvChips(item)}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
