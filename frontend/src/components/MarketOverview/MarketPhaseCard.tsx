import React from 'react'
import type { RegimeData, RegimeIndexData } from '../../types/market'
import { w1TooltipTitle } from '../../types/stage'
import type { W1DefinitionFields } from '../../types/stage'

// Phase display configuration mapping phase key to label and CSS modifier
const PHASE_CONFIG = {
  bull: { label: 'Bull', className: 'phase-badge--bull' },
  sideways: { label: 'Sideways', className: 'phase-badge--sideways' },
  bear: { label: 'Bear', className: 'phase-badge--bear' },
} as const

export interface MarketPhaseCardProps {
  kospiClose: number
  // SPEC-DATA-FRESHNESS-001 (D1=A) — 지수 등락률(1W)은 trading_days_5 정의이고
  // index_prices 일봉 행이 없으면 null(결측)이다. 결측은 "—"와 이유 툴팁(REQ-DFR-011).
  kospiChg1w: number | null
  kosdaqClose: number | null
  kosdaqChg1w: number | null
  phase: 'bull' | 'sideways' | 'bear'
  choppy: boolean
  confidence: number
  regime?: RegimeData | null
  // REQ-DFR-009 — 지수 카드 등락률의 정의·구간. 컨테이너(MarketOverview)가 응답에서 넘긴다.
  w1Definition?: W1DefinitionFields | null
}

// Format a price change value as a signed percentage string
function formatChange(chg: number): string {
  const sign = chg >= 0 ? '+' : ''
  return `${sign}${chg.toFixed(1)}%`
}

// 시장 판단 한 지수의 표시 (SPEC-DAILY-INDEX-001 REQ-DIX-015, aside 리뷰 F23).
// reason이 있으면 숫자나 "없음" 대신 이력 부족을 그린다(감사 D27).
// F23 — 지수 이름을 제목으로, `분산일: N개`와 `팔로스루: 날짜/없음`을 줄로 나눠 그린다.
// 분산일 날짜 목록(distribution_dates)은 화면 값으로 쓰지 않고 툴팁으로만 보인다.
function RegimeItems({ suffix, name, item }: { suffix: string; name: string; item: RegimeIndexData }): React.ReactElement {
  const distribution = item.reason
    ? '분산일: 이력 부족'
    : `분산일: ${item.distribution_count ?? 0}개`
  const dates = item.distribution_dates ?? []
  const distributionTip = item.reason || dates.length === 0
    ? undefined
    : `분산일: ${dates.join(', ')}`
  const followThrough = item.reason
    ? '이력 부족'
    : (item.follow_through_date ?? '없음')
  return (
    <>
      <div className="regime-title">{name}</div>
      <span className="regime-line" data-testid={`regime-distribution-${suffix}`} title={distributionTip}>
        {distribution}
      </span>
      <span className="regime-line" data-testid={`regime-ftd-${suffix}`}>
        {`팔로스루: ${followThrough}`}
      </span>
    </>
  )
}

// REQ-DFR-011 — 지수 등락률 칸. 값이 있으면 정의·구간 툴팁과 함께 부호 색으로,
// 결측이면 "—"와 이유 툴팁(지수 일봉 데이터 없음)으로 그린다. 0 표기로 채우지 않는다.
function IndexChange({
  chg,
  w1Definition,
  testid,
}: {
  chg: number | null
  w1Definition: W1DefinitionFields | null
  testid: string
}): React.ReactElement {
  if (chg === null || Number.isNaN(chg)) {
    return (
      <div
        className="market-phase-card-change"
        data-testid={testid}
        title="지수 일봉 데이터 없음"
        data-missing="true"
      >
        —
      </div>
    )
  }
  const color = chg >= 0 ? 'var(--positive)' : 'var(--negative)'
  return (
    <div
      className="market-phase-card-change def-tooltip"
      style={{ color }}
      data-testid={testid}
      title={w1Definition ? w1TooltipTitle(w1Definition) : undefined}
    >
      {formatChange(chg)}
    </div>
  )
}

// @MX:NOTE: [AUTO] MarketPhaseCard is a pure presentational component; all data from parent
export function MarketPhaseCard({
  kospiClose,
  kospiChg1w,
  kosdaqClose,
  kosdaqChg1w,
  phase,
  choppy,
  confidence: _confidence,
  regime,
  w1Definition = null,
}: MarketPhaseCardProps): React.ReactElement {
  const phaseConfig = PHASE_CONFIG[phase]

  return (
    <div className="market-phase-card">
      {/* KOSPI card */}
      <div className="market-phase-card-item">
        <div className="market-phase-card-label">KOSPI</div>
        <div className="market-phase-card-price">
          {kospiClose.toLocaleString('ko-KR')}
        </div>
        <IndexChange chg={kospiChg1w} w1Definition={w1Definition} testid="index-chg-kospi" />
      </div>

      {/* KOSDAQ card - only renders when data is available */}
      {kosdaqClose !== null && (
        <div className="market-phase-card-item">
          <div className="market-phase-card-label">KOSDAQ</div>
          <div className="market-phase-card-price">
            {kosdaqClose.toLocaleString('ko-KR')}
          </div>
          <IndexChange chg={kosdaqChg1w} w1Definition={w1Definition} testid="index-chg-kosdaq" />
        </div>
      )}

      {/* Phase badge and choppy indicator */}
      <div className="market-phase-card-item">
        <span className={`phase-badge ${phaseConfig.className}`}>
          {phaseConfig.label}
        </span>
        {choppy && (
          <span className="choppy-badge">Choppy</span>
        )}
        {/* F23 — 국면 배지는 KOSPI 주간 기준(market_service determine_cycle)이라 그 기준을 보인다. */}
        <span
          className="phase-basis-note"
          title="국면(Bull/Sideways/Bear)은 KOSPI 주간 데이터 기준으로 판정합니다."
        >
          KOSPI 기준
        </span>
      </div>

      {/* 시장 판단 (SPEC-DAILY-INDEX-001 REQ-DIX-015) — 판단이 있을 때만, 항목별로 그린다 */}
      {regime?.kospi && (
        <div className="market-phase-card-item">
          <RegimeItems suffix="kospi" name="KOSPI" item={regime.kospi} />
        </div>
      )}
      {regime?.kosdaq && (
        <div className="market-phase-card-item">
          <RegimeItems suffix="kosdaq" name="KOSDAQ" item={regime.kosdaq} />
        </div>
      )}
    </div>
  )
}
