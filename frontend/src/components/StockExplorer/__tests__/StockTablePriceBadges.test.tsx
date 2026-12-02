// SPEC-PRICE-BADGES-001 M2 — AC-PBG-006(병기·구분)·011(메타 경계)·012(표 표시·접기).
// 대조 단언 기반: 30주 성분은 Stage 배지와 다른 텍스트·반달(툴팁)에 있고, 배지 경계
// 문구는 응답 메타(pbg_thresholds)를 따른다.
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { Stage2Candidate } from '../../../types/stage'
import { StockTable } from '../StockTable'

const META = { from_sma50_pct: 30, dev_from_sma10_pct: 15, chg_3m_pct: 50 }

function makeCandidate(
  code: string,
  name: string,
  overrides: Partial<Stage2Candidate> = {},
): Stage2Candidate {
  return {
    code,
    name,
    market: 'KOSPI',
    sector_major: 'P',
    sector_minor: 'P',
    stage: 2,
    stage_detail: 'Stage 2',
    rs_12m: 50,
    chg_1m: 1,
    volume_ratio: 1,
    close: 120,
    sma50: 110,
    sma200: 100,
    ...overrides,
  }
}

const WEEKLY30_FALLING = {
  sma30: { value: 100, reason: null },
  position: { value: 'above', reason: null },
  dist_from_sma30_pct: { value: 5, reason: null },
  sma30_slope_4w_pct: { value: -1.5, reason: null },
  slope_state: { value: 'falling', reason: null },
}

const HEAT_BASE = {
  from_sma50_pct: { value: 81.78, reason: null },
  dev_from_sma10_pct: { value: 9.09, reason: null },
  chg_3m_pct: { value: 55.0, reason: null },
}

function renderTable(
  candidates: Stage2Candidate[],
  opts: { collapseLevel?: number; thresholds?: Record<string, number> | null } = {},
) {
  return render(
    <StockTable
      candidates={candidates}
      stageFilter={null}
      sectorFilter={null}
      onStockSelect={vi.fn()}
      selectedStocks={new Set()}
      collapseLevel={opts.collapseLevel ?? 0}
      pbgThresholds={opts.thresholds === undefined ? META : opts.thresholds}
    />,
  )
}

function badgeOf(name: string): HTMLElement | null {
  const row = screen.getByText(name).closest('tr') as HTMLTableRowElement
  return row.querySelector('[data-testid="pbg-overheat-badge"]')
}

function stageCellOf(name: string): HTMLElement | null {
  const row = screen.getByText(name).closest('tr') as HTMLTableRowElement
  return row.querySelector('td[data-col-key="stage"]')
}

describe('StockTable — 가격 구조 배지 (AC-PBG-006·012)', () => {
  it('AC-PBG-006 — Stage 배지는 S2 그대로, 30주 성분은 별도("30주"·"하락") 툴팁에 뜬다', () => {
    renderTable([
      makeCandidate('000001', '병기종목', {
        weekly30: WEEKLY30_FALLING,
        overheat: { ...HEAT_BASE, level: { value: 'none', reason: null }, evaluated: 3 },
      }),
    ])
    // Stage 배지 — 텍스트·클래스 불변.
    const badge = screen.getByText('S2')
    expect(badge).toBeInTheDocument()
    expect(badge.className).toContain('stage-badge--s2')
    // 30주 성분 — 다른 반달(td title)에 "30주"·"하락" 라벨로 함께 보인다.
    const title = stageCellOf('병기종목')?.getAttribute('title') ?? ''
    expect(title).toContain('30주')
    expect(title).toContain('하락')
  })

  it('연장·과열은 배지가 있고 없음(none)에는 배지가 없다 (D8)', () => {
    renderTable([
      makeCandidate('000001', '연장종목', {
        overheat: { ...HEAT_BASE, level: { value: 'extended', reason: null }, evaluated: 3 },
      }),
      makeCandidate('000002', '과열종목', {
        overheat: { ...HEAT_BASE, level: { value: 'overheated', reason: null }, evaluated: 3 },
      }),
      makeCandidate('000003', '없음종목', {
        overheat: { ...HEAT_BASE, level: { value: 'none', reason: null }, evaluated: 3 },
      }),
    ])
    expect(badgeOf('연장종목')?.textContent).toBe('연장')
    expect(badgeOf('과열종목')?.textContent).toBe('과열')
    expect(badgeOf('없음종목')).toBeNull()
    expect(badgeOf('과열종목')?.className).toContain('pbg-badge--overheated')
    expect(badgeOf('연장종목')?.className).toContain('pbg-badge--extended')
  })

  it('AC-PBG-012 — 결측은 "—"와 이유 툴팁이다', () => {
    renderTable([
      makeCandidate('000001', '결측종목', {
        overheat: {
          ...HEAT_BASE,
          from_sma50_pct: { value: null, reason: 'daily_db_unavailable' },
          level: { value: null, reason: 'no_evaluable_components' },
          evaluated: 0,
        },
      }),
    ])
    const badge = badgeOf('결측종목')
    expect(badge?.textContent).toBe('—')
    expect(badge?.getAttribute('title') ?? '').toContain('평가 가능한 성분이 없다')
  })

  it('AC-PBG-012 — 접기 단계 3에서도 Stage 칸과 배지는 남는다(교훈 #3)', () => {
    renderTable([
      makeCandidate('000001', '접기종목', {
        avg_tv_5d: { value: 12.3, reason: null },
        overheat: { ...HEAT_BASE, level: { value: 'overheated', reason: null }, evaluated: 3 },
      }),
    ], { collapseLevel: 3 })
    expect(screen.getByText('S2')).toBeInTheDocument()
    expect(badgeOf('접기종목')?.textContent).toBe('과열')
    // 다른 열의 기존 행 제목 접힘 요약 동작은 바뀌지 않는다(5일대금 요약 유지).
    const row = screen.getByText('접기종목').closest('tr') as HTMLTableRowElement
    expect(row.getAttribute('title') ?? '').toContain('5일대금')
  })

  it('overheat 필드가 없는 기존 응답 모양은 배지·"—" 없이 그대로다 (AC-PBG-016)', () => {
    renderTable([makeCandidate('000001', '구형종목')])
    expect(badgeOf('구형종목')).toBeNull()
    expect(screen.getByText('S2')).toBeInTheDocument()
  })
})

describe('StockTable — 배지 경계는 응답 메타를 따른다 (AC-PBG-011)', () => {
  it('메타가 바뀌면 배지 title 문구가 따라 바뀐다(자체 상수면 RED)', () => {
    const cases = [makeCandidate('000001', '과열종목', {
      overheat: { ...HEAT_BASE, level: { value: 'overheated', reason: null }, evaluated: 3 },
    })]
    const { unmount } = renderTable(cases)
    expect(badgeOf('과열종목')?.getAttribute('title') ?? '').toContain('30')
    unmount()
    const { unmount: unmount2 } = renderTable(cases, {
      thresholds: { from_sma50_pct: 40, dev_from_sma10_pct: 20, chg_3m_pct: 70 },
    })
    const title2 = badgeOf('과열종목')?.getAttribute('title') ?? ''
    expect(title2).toContain('40')
    expect(title2).toContain('70')
    unmount2()
  })
})
