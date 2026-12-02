// SPEC-DAILY-INDEX-001 — 시장 국면 카드의 시장 판단 표시 시험 (AC-DIX-014, AC-DIX-021)
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MarketPhaseCard } from '../MarketPhaseCard'
import type { RegimeData, RegimeIndexData } from '../../../types/market'

const baseProps = {
  kospiClose: 2700.5,
  kospiChg1w: 1.5,
  kosdaqClose: 850.25,
  kosdaqChg1w: -0.5,
  phase: 'bull' as const,
  choppy: false,
  confidence: 0.8,
}

function fullItem(overrides: Partial<RegimeIndexData> = {}): RegimeIndexData {
  return {
    distribution_count: 3,
    distribution_dates: ['2026-11-18', '2026-11-19', '2026-11-20'],
    follow_through_date: '2026-11-20',
    pressure: false,
    reason: null,
    skipped_days: 0,
    correction: {
      peak_date: '2026-11-01',
      trough_date: '2026-11-14',
      drawdown: -0.08,
      in_correction: true,
    },
    ...overrides,
  }
}

function insufficientItem(): RegimeIndexData {
  return {
    distribution_count: null,
    distribution_dates: null,
    follow_through_date: null,
    pressure: null,
    reason: 'insufficient_history',
    skipped_days: null,
    correction: {
      peak_date: null,
      trough_date: null,
      drawdown: null,
      in_correction: false,
    },
  }
}

function expectNoBrokenText(container: HTMLElement): void {
  const text = container.textContent ?? ''
  expect(text).not.toContain('undefined')
  expect(text).not.toContain('NaN')
  expect(text).not.toContain('null')
}

describe('MarketPhaseCard regime', () => {
  it('AC-DIX-014: 판단이 있으면 분산일 개수와 팔로스루 날짜(없으면 없음)를 그린다', () => {
    const regime: RegimeData = {
      kospi: fullItem({ distribution_count: 3, follow_through_date: '2026-11-20' }),
      kosdaq: fullItem({ distribution_count: 1, follow_through_date: null }),
    }
    const { container } = render(<MarketPhaseCard {...baseProps} regime={regime} />)

    expect(screen.getByTestId('regime-distribution-kospi').textContent).toContain('3')
    expect(screen.getByTestId('regime-distribution-kosdaq').textContent).toContain('1')
    expect(screen.getByTestId('regime-ftd-kospi').textContent).toContain('2026-11-20')
    expect(screen.getByTestId('regime-ftd-kosdaq').textContent).toContain('없음')

    // 기존 배지·종가 표시 유지
    expect(screen.getByText(/bull/i)).toBeInTheDocument()
    expect(screen.getByText(/2,700/)).toBeInTheDocument()
    expectNoBrokenText(container)
  })

  it('AC-DIX-014: 판단이 null이면 네 요소가 모두 없고 기존 표시는 유지된다', () => {
    const { container } = render(<MarketPhaseCard {...baseProps} regime={null} />)

    expect(screen.queryByTestId('regime-distribution-kospi')).not.toBeInTheDocument()
    expect(screen.queryByTestId('regime-distribution-kosdaq')).not.toBeInTheDocument()
    expect(screen.queryByTestId('regime-ftd-kospi')).not.toBeInTheDocument()
    expect(screen.queryByTestId('regime-ftd-kosdaq')).not.toBeInTheDocument()

    expect(screen.getByText(/bull/i)).toBeInTheDocument()
    expect(screen.getByText(/850/)).toBeInTheDocument()
    expectNoBrokenText(container)
  })

  it('AC-DIX-014: 속성을 아예 넘기지 않아도(선택 필드) 네 요소가 없다', () => {
    render(<MarketPhaseCard {...baseProps} />)

    expect(screen.queryByTestId('regime-distribution-kospi')).not.toBeInTheDocument()
    expect(screen.queryByTestId('regime-ftd-kosdaq')).not.toBeInTheDocument()
  })

  it('AC-DIX-021 (a): 한 지수 항목이 null이면 그 지수만 그리지 않는다', () => {
    const regime: RegimeData = { kospi: fullItem(), kosdaq: null }
    const { container } = render(<MarketPhaseCard {...baseProps} regime={regime} />)

    expect(screen.getByTestId('regime-distribution-kospi').textContent).toContain('3')
    expect(screen.getByTestId('regime-ftd-kospi').textContent).toContain('2026-11-20')
    expect(screen.queryByTestId('regime-distribution-kosdaq')).not.toBeInTheDocument()
    expect(screen.queryByTestId('regime-ftd-kosdaq')).not.toBeInTheDocument()
    expectNoBrokenText(container)
  })

  it('AC-DIX-021 (b): 이력 부족 항목은 이력 부족을 그리고 없음을 그리지 않는다', () => {
    const regime: RegimeData = {
      kospi: insufficientItem(),
      kosdaq: fullItem({ distribution_count: 1, follow_through_date: null }),
    }
    const { container } = render(<MarketPhaseCard {...baseProps} regime={regime} />)

    const kospiDist = screen.getByTestId('regime-distribution-kospi')
    const kospiFtd = screen.getByTestId('regime-ftd-kospi')
    expect(kospiDist.textContent).toContain('이력 부족')
    expect(kospiDist.textContent).not.toContain('없음')
    expect(kospiFtd.textContent).toContain('이력 부족')
    expect(kospiFtd.textContent).not.toContain('없음')

    expect(screen.getByTestId('regime-distribution-kosdaq').textContent).toContain('1')
    expect(screen.getByTestId('regime-ftd-kosdaq').textContent).toContain('없음')
    expectNoBrokenText(container)
  })

  it('AC-DIX-021 (c): 두 지수 모두 이력 부족이면 네 요소 모두 이력 부족이다', () => {
    const regime: RegimeData = { kospi: insufficientItem(), kosdaq: insufficientItem() }
    const { container } = render(<MarketPhaseCard {...baseProps} regime={regime} />)

    for (const id of [
      'regime-distribution-kospi',
      'regime-distribution-kosdaq',
      'regime-ftd-kospi',
      'regime-ftd-kosdaq',
    ]) {
      expect(screen.getByTestId(id).textContent).toContain('이력 부족')
    }
    expectNoBrokenText(container)
  })
})
