/**
 * SectorStrip — 차트 그리드의 섹터 띠 (SPEC-SECTOR-EXPLORE-001)
 *
 * REQ-SEX-002(확정 Q1=A) — 도구줄과 셀 영역 사이에서 현재 쪽의 섹터를
 * 이름·개수(`n/N`) 칩으로 보인다. 한 쪽에 여러 섹터가 있으면 칩 여러 개.
 * REQ-SEX-003(확정 Q5=A·Q4=A) — S1(SPEC-VALUE-LEADERS-001)이 만든 섹터 지표를
 * 받은 값 그대로 표시하고 결측은 "—"과 이유 툴팁(고정 문구 세 종)으로 처리한다.
 * REQ-SEX-004 — 지표의 시장·기간 기준을 라벨로 밝히고 화면 시장 필터와 다르면 안내한다.
 * REQ-SEX-007/008(확정 Q2=A) — 칩마다 "이 섹터만 보기", 활성 때 "전체 보기".
 * 필터 변경은 상위(AppContent)가 내려준 콜백으로만 한다 — 이 컴포넌트는
 * useScreen()을 호출하지 않는다.
 */

import type { ReactElement } from 'react'
import type { SectorRankItem, SectorRankingResponse } from '../../types/market'

/** 지표 기준(시장·기간) — AppContent가 AnalysisParams와 화면 시장 필터로 만들어 내린다. */
export interface SectorMetricBasis {
  market: string
  period: string
  /** 화면 시장 필터를 정규화한 값(all|kospi|kosdaq) — REQ-SEX-004. */
  screenMarket: string
  /** 지표 시장 ≠ 화면 시장 필터. */
  mismatch: boolean
}

export interface SectorStripChip {
  sector: string
  /** 이 쪽(현재 페이지)에 있는 그 섹터 종목 수. */
  onPage: number
  /** 표시 목록 전체에서의 그 섹터 종목 수(주입 종목 제외 — REQ-SEX-013). */
  total: number
}

interface SectorStripProps {
  chips: SectorStripChip[]
  /** 섹터 순위 응답. null = 도착 전(로딩), undefined = 원천 자체가 없음(구 호출자 — REQ-SEX-015). */
  ranking?: SectorRankingResponse | null
  basis?: SectorMetricBasis | null
  onSectorFilter?: (sector: string | null) => void
  activeSectorFilter?: string | null
  /** aside 리뷰 F20(t43) — 점프로 고른 섹터. 같은 이름의 칩을 강조한다. null = 기억 없음. */
  focusSector?: string | null
  /** SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-015, D1=A) — 랭킹에 없는 칩의 툴팁 사유.
   * 미지정은 기존 문구('섹터 순위에 없음') 그대로다 — 기존 시험 불변. */
  notInRankingReason?: string
}

/** 고정 이유 문구 — REQ-SEX-003의 세 종. 이 컴포넌트가 소유한다. */
const REASON_LOADING = '순위를 불러오는 중'
const REASON_NOT_IN_RANKING = '섹터 순위에 없음'
const REASON_VALUE_MISSING = '값 없음'

interface MetricCell {
  text: string
  /** 결측일 때의 이유 툴팁. 값이 있으면 null. */
  missingReason: string | null
}

function plainNumberMetric(
  ranking: SectorRankingResponse | null | undefined,
  row: SectorRankItem | null,
  pick: (row: SectorRankItem) => number | null | undefined,
  format: (v: number) => string = (v) => String(v),
  notInReason: string = REASON_NOT_IN_RANKING,
): MetricCell {
  if (ranking === null) return { text: '—', missingReason: REASON_LOADING }
  if (ranking === undefined) return { text: '—', missingReason: REASON_VALUE_MISSING }
  if (row === null) return { text: '—', missingReason: notInReason }
  const value = pick(row)
  if (value == null) return { text: '—', missingReason: REASON_VALUE_MISSING }
  return { text: format(value), missingReason: null }
}

function tvLeaderMetric(
  ranking: SectorRankingResponse | null | undefined,
  row: SectorRankItem | null,
  notInReason: string = REASON_NOT_IN_RANKING,
): MetricCell {
  if (ranking === null) return { text: '—', missingReason: REASON_LOADING }
  if (ranking === undefined) return { text: '—', missingReason: REASON_VALUE_MISSING }
  if (row === null) return { text: '—', missingReason: notInReason }
  const leader = row.tv_leader_name
  if (leader?.value) return { text: leader.value, missingReason: null }
  // 응답이 준 이유가 이유 문구의 유일한 다른 출처이다(REQ-SEX-003).
  return { text: '—', missingReason: leader?.reason ?? REASON_VALUE_MISSING }
}

function percentFormatter(v: number): string {
  return `${v}%`
}

export function SectorStrip({
  chips,
  ranking,
  basis,
  onSectorFilter,
  activeSectorFilter = null,
  focusSector = null,
  notInRankingReason,
}: SectorStripProps): ReactElement {
  const hasFilterControl = typeof onSectorFilter === 'function'
  const notInReason = notInRankingReason ?? REASON_NOT_IN_RANKING

  return (
    <div className="sector-explore-strip" data-testid="sector-strip">
      {activeSectorFilter != null && (
        <span className="sector-explore-active" data-testid="sector-active-state">
          <span className="sector-explore-active-text">{`${activeSectorFilter}만 보는 중`}</span>
          {hasFilterControl && (
            <button
              type="button"
              className="sector-explore-reset-btn"
              onClick={() => onSectorFilter(null)}
            >
              전체 보기
            </button>
          )}
        </span>
      )}
      {chips.map((chip) => {
        const row = ranking ? (ranking.sectors.find((s) => s.name === chip.sector) ?? null) : null
        return (
          <div
            key={chip.sector}
            className={`sector-explore-chip${chip.sector === focusSector ? ' sector-explore-chip--focus' : ''}`}
            data-testid={`sector-strip-chip-${chip.sector}`}
          >
            {/* 칩 글자는 하나의 텍스트 노드로 둔다 — 셀 머리글("대 > 중")과 겹쳐
                getByText 중복을 피한다(plan §B10). */}
            <span className="sector-explore-chip-name">
              {`섹터 ${chip.sector} · ${chip.onPage}/${chip.total}종목`}
            </span>
            <span className="sector-explore-metrics">
              <MetricSpan
                testId="sector-metric-rank"
                label="순위"
                cell={plainNumberMetric(ranking, row, (r) => r.rank, (v) => String(v), notInReason)}
              />
              <MetricSpan
                testId="sector-metric-rs-med"
                label="RS중앙"
                cell={plainNumberMetric(ranking, row, (r) => r.rs_med, (v) => String(v), notInReason)}
              />
              <MetricSpan
                testId="sector-metric-nh"
                label="신고가"
                cell={plainNumberMetric(ranking, row, (r) => r.nh_pct, percentFormatter, notInReason)}
              />
              <MetricSpan
                testId="sector-metric-stage2"
                label="Stage 2"
                cell={plainNumberMetric(ranking, row, (r) => r.stage2_pct, percentFormatter, notInReason)}
              />
              <MetricSpan
                testId="sector-metric-tv-leader"
                label="대장"
                cell={tvLeaderMetric(ranking, row, notInReason)}
              />
            </span>
            {hasFilterControl && (
              <button
                type="button"
                className="sector-explore-only-btn"
                onClick={() => onSectorFilter(chip.sector)}
              >
                이 섹터만 보기
              </button>
            )}
          </div>
        )
      })}
      {basis != null && (
        <span className="sector-explore-basis" data-testid="sector-basis-label">
          {`섹터 지표 기준: 시장 ${basis.market} · 기간 ${basis.period}`}
          {basis.mismatch && (
            <span className="sector-explore-basis-mismatch" data-testid="sector-basis-mismatch">
              {`화면 시장 필터(${basis.screenMarket})와 다릅니다`}
            </span>
          )}
        </span>
      )}
    </div>
  )
}

function MetricSpan({
  label,
  cell,
  testId,
}: {
  label: string
  cell: MetricCell
  testId: string
}): ReactElement {
  return (
    <span
      className="sector-explore-metric"
      data-testid={testId}
      title={cell.missingReason ?? undefined}
    >
      {`${label} ${cell.text}`}
    </span>
  )
}
