// aside 리뷰 F23 — 시장 판단 카드 라벨. `분산일 N개`와 팔로스루 값이 구분 없이 붙고
// 지수 이름·팔로스루 라벨이 없으며, 국면 배지가 KOSPI 주간 기준인데 표시가 없던 결함의
// 재현 시험이다. 응답의 distribution_dates는 화면 값으로 쓰지 않고 툴팁으로만 보인다.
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

describe('F23 — 시장 판단 카드 라벨', () => {
  it('판단 묶음에 지수 이름이 제목으로 보인다', () => {
    const regime: RegimeData = { kospi: fullItem(), kosdaq: fullItem({ distribution_count: 1 }) }
    render(<MarketPhaseCard {...baseProps} regime={regime} />)
    const titles = document.querySelectorAll('.regime-title')
    expect(Array.from(titles).map(t => t.textContent)).toEqual(['KOSPI', 'KOSDAQ'])
  })

  it('분산일과 팔로스루가 라벨과 함께 줄로 나뉜다', () => {
    const regime: RegimeData = { kospi: fullItem(), kosdaq: null }
    render(<MarketPhaseCard {...baseProps} regime={regime} />)
    const dist = screen.getByTestId('regime-distribution-kospi')
    const ftd = screen.getByTestId('regime-ftd-kospi')
    expect(dist.textContent).toContain('분산일:')
    expect(dist.textContent).toContain('3개')
    expect(ftd.textContent).toContain('팔로스루:')
    expect(ftd.textContent).toContain('2026-11-20')
    // 두 값이 한 줄에 붙어 있지 않다 — 별도 요소(별도 줄)다.
    expect(dist).not.toBe(ftd)
  })

  it('분산일 날짜 목록은 툴팁으로 보인다', () => {
    const regime: RegimeData = { kospi: fullItem(), kosdaq: null }
    render(<MarketPhaseCard {...baseProps} regime={regime} />)
    const dist = screen.getByTestId('regime-distribution-kospi')
    const tip = dist.getAttribute('title') ?? ''
    expect(tip).toContain('2026-11-18')
    expect(tip).toContain('2026-11-20')
    // 날짜 목록은 화면 텍스트로 쓰지 않는다(툴팁만).
    expect(dist.textContent).not.toContain('2026-11-18')
  })

  it('팔로스루가 없으면 라벨과 함께 없음을 보인다', () => {
    const regime: RegimeData = { kospi: fullItem({ follow_through_date: null }), kosdaq: null }
    render(<MarketPhaseCard {...baseProps} regime={regime} />)
    expect(screen.getByTestId('regime-ftd-kospi').textContent).toContain('팔로스루: 없음')
  })

  it('국면 배지 옆에 KOSPI 기준 표시가 있다', () => {
    const regime: RegimeData = { kospi: fullItem(), kosdaq: null }
    render(<MarketPhaseCard {...baseProps} regime={regime} />)
    const note = screen.getByText('KOSPI 기준')
    expect(note.getAttribute('title')).toContain('KOSPI')
    expect(note.className).toBe('phase-basis-note')
  })
})
