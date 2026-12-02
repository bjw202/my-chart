import React from 'react'
import type { RegimeData, RegimeIndexData } from '../../types/market'

// Phase display configuration mapping phase key to label and CSS modifier
const PHASE_CONFIG = {
  bull: { label: 'Bull', className: 'phase-badge--bull' },
  sideways: { label: 'Sideways', className: 'phase-badge--sideways' },
  bear: { label: 'Bear', className: 'phase-badge--bear' },
} as const

export interface MarketPhaseCardProps {
  kospiClose: number
  kospiChg1w: number
  kosdaqClose: number | null
  kosdaqChg1w: number | null
  phase: 'bull' | 'sideways' | 'bear'
  choppy: boolean
  confidence: number
  regime?: RegimeData | null
}

// Format a price change value as a signed percentage string
function formatChange(chg: number): string {
  const sign = chg >= 0 ? '+' : ''
  return `${sign}${chg.toFixed(1)}%`
}

// 시장 판단 한 지수의 표시 (SPEC-DAILY-INDEX-001 REQ-DIX-015).
// reason이 있으면 숫자나 "없음" 대신 이력 부족을 그린다(감사 D27).
function RegimeItems({ suffix, item }: { suffix: string; item: RegimeIndexData }): React.ReactElement {
  const distribution = item.reason
    ? '이력 부족'
    : `분산일 ${item.distribution_count ?? 0}개`
  const followThrough = item.reason
    ? '이력 부족'
    : (item.follow_through_date ?? '없음')
  return (
    <>
      <span data-testid={`regime-distribution-${suffix}`}>{distribution}</span>
      <span data-testid={`regime-ftd-${suffix}`}>{followThrough}</span>
    </>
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
}: MarketPhaseCardProps): React.ReactElement {
  const phaseConfig = PHASE_CONFIG[phase]
  const kospiChangeColor = kospiChg1w >= 0 ? 'var(--positive)' : 'var(--negative)'
  const kosdaqChangeColor =
    kosdaqChg1w !== null
      ? kosdaqChg1w >= 0
        ? 'var(--positive)'
        : 'var(--negative)'
      : undefined

  return (
    <div className="market-phase-card">
      {/* KOSPI card */}
      <div className="market-phase-card-item">
        <div className="market-phase-card-label">KOSPI</div>
        <div className="market-phase-card-price">
          {kospiClose.toLocaleString('ko-KR')}
        </div>
        <div className="market-phase-card-change" style={{ color: kospiChangeColor }}>
          {formatChange(kospiChg1w)}
        </div>
      </div>

      {/* KOSDAQ card - only renders when data is available */}
      {kosdaqClose !== null && (
        <div className="market-phase-card-item">
          <div className="market-phase-card-label">KOSDAQ</div>
          <div className="market-phase-card-price">
            {kosdaqClose.toLocaleString('ko-KR')}
          </div>
          {kosdaqChg1w !== null && (
            <div className="market-phase-card-change" style={{ color: kosdaqChangeColor }}>
              {formatChange(kosdaqChg1w)}
            </div>
          )}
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
      </div>

      {/* 시장 판단 (SPEC-DAILY-INDEX-001 REQ-DIX-015) — 판단이 있을 때만, 항목별로 그린다 */}
      {regime?.kospi && (
        <div className="market-phase-card-item">
          <RegimeItems suffix="kospi" item={regime.kospi} />
        </div>
      )}
      {regime?.kosdaq && (
        <div className="market-phase-card-item">
          <RegimeItems suffix="kosdaq" item={regime.kosdaq} />
        </div>
      )}
    </div>
  )
}
