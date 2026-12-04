// SPEC-SECTOR-SMALL-GROUPS-001 — AC-SSG-008·009·010·011 시험.
// 제외 블록 거래대금 칩: 배수·대장·동반 상승·액션·표본(n)·단일. tv 키가 없는 항목은
// 지금과 똑같이 그린다(REQ-SSG-009 — 메타 텍스트 유지).
import { describe, it, expect, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import type { SectorRankItem, ExcludedSector } from '../../../types/market'
import { SectorRankingTable } from '../SectorRankingTable'

function makeSector(over: Partial<SectorRankItem>): SectorRankItem {
  return {
    name: 'X',
    stock_count: 10,
    returns: { w1: 0, m1: 0, m3: 0 },
    excess_returns: { w1: 0, m1: 0, m3: 0 },
    rs_avg: 50,
    rs_med: 50,
    rs_top_pct: 20,
    nh_pct: 10,
    stage2_pct: 30,
    composite_score: 60,
    rank: 1,
    rank_change: 0,
    ...over,
  }
}

const baseProps = {
  sortField: 'rank',
  sortDirection: 'asc' as const,
  onSort: vi.fn(),
  onSectorClick: vi.fn(),
  selectedSector: null,
}

function item(over: Partial<ExcludedSector>): ExcludedSector {
  return { sector: '생명보험', reason: 'insufficient_members', count: 3, ...over }
}

// AC-SSG-008 의 생명보험 픽스처 — research §3 실측(배수 1.45·대장 삼성생명·동반 100%).
function lifeInsurance(): ExcludedSector {
  return item({
    tv_leader_name: { value: '삼성생명', reason: null },
    tv_top1_share: { value: 70.63, reason: null },
    tv_concentrated: false,
    tv_single_member: false,
    tv_breadth_5d: { value: 100.0, reason: null },
    tv_multiple_5d_60d: { value: 1.45, reason: null },
    group_action: true,
    tv_share_change_1w: { value: 0.2, reason: null },
  })
}

function hoverOnlyElements(container: HTMLElement): string[] {
  // M7.perf-mobile 방식 — title 은 있지만 본문 텍스트가 없는(hover 전용) 요소 수집.
  return Array.from(container.querySelectorAll('[title]'))
    .filter(el => (el.textContent ?? '').trim() === '')
    .map(el => `${el.tagName}[title="${el.getAttribute('title')}"]`)
}

// AC-SSG-008 (REQ-SSG-008) — 칩 6종 렌더
describe('AC-SSG-008 — 제외 항목 거래대금 칩', () => {
  it('생명보험 항목에 배수·대장·동반 상승·액션·표본 칩이 값으로 렌더된다', () => {
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={[lifeInsurance()]} />)
    const chips = screen.getByTestId('excluded-sector-tv-chips')
    expect(within(chips).getByTestId('excluded-tv-multiple').textContent).toBe('1.45배')
    expect(within(chips).getByTestId('excluded-tv-leader').textContent).toBe('삼성생명')
    expect(within(chips).getByTestId('excluded-tv-breadth').textContent).toBe('동반 100%')
    expect(within(chips).getByTestId('excluded-tv-action').textContent).toBe('액션')
    expect(within(chips).getByTestId('excluded-tv-sample').textContent).toBe('n=3')
  })

  it('액션 조건이 거짓이면 액션 칩이 렌더되지 않는다', () => {
    const notAction = lifeInsurance()
    notAction.group_action = false
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={[notAction]} />)
    const chips = screen.getByTestId('excluded-sector-tv-chips')
    expect(within(chips).getByTestId('excluded-tv-multiple').textContent).toBe('1.45배')
    expect(within(chips).queryByTestId('excluded-tv-action')).toBeNull()
  })
})

// AC-SSG-009 (REQ-SSG-008) — 단일 칩·사유 대장 문구·hover 전용 금지
describe('AC-SSG-009 — 단일 칩·대장 사유 문구·hover 전용 요소 없음', () => {
  it('1종목 항목에 "단일" 칩이 있고, 사유 대장 항목에 사유 문구가 본문으로 보인다', () => {
    const single = item({
      sector: '라면', count: 1,
      tv_leader_name: { value: '농심', reason: null },
      tv_top1_share: { value: 100, reason: null },
      tv_concentrated: false,
      tv_single_member: true,
      tv_breadth_5d: { value: 100.0, reason: null },
      tv_multiple_5d_60d: { value: 0.8, reason: null },
      group_action: false,
      tv_share_change_1w: { value: null, reason: null },
    })
    const floored = item({
      sector: '디스플레이_소재', count: 4,
      tv_leader_name: { value: null, reason: 'below_liquidity_floor' },
      tv_top1_share: { value: 40.0, reason: null },
      tv_concentrated: false,
      tv_single_member: false,
      tv_breadth_5d: { value: 0, reason: null },
      tv_multiple_5d_60d: { value: 1.1, reason: null },
      group_action: false,
      tv_share_change_1w: { value: -0.3, reason: null },
    })
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={[single, floored]} />)
    const items = screen.getAllByRole('listitem')
    const singleItem = items.find(li => li.textContent?.includes('라면'))
    const flooredItem = items.find(li => li.textContent?.includes('디스플레이_소재'))
    expect(singleItem).toBeDefined()
    expect(flooredItem).toBeDefined()
    expect(
      within(singleItem!).getByTestId('excluded-tv-single').textContent).toBe('단일')
    expect(
      within(flooredItem!).getByTestId('excluded-tv-leader').textContent,
    ).toBe('1위 종목이 유동성 하한 미달')
  })

  it('칩은 title 전용(hover 전용) 요소를 만들지 않는다 — 본문 텍스트로 보인다', () => {
    const { container } = render(
      <SectorRankingTable {...baseProps} sectors={[makeSector({ name: 'A', rank: 1 })]}
        excluded={[lifeInsurance()]} />,
    )
    expect(hoverOnlyElements(container)).toEqual([])
  })
})

// AC-SSG-010 / AC-SSG-011 (REQ-SSG-008·009) — 키 없는 항목 불변
describe('AC-SSG-010·011 — tv 키 없는 항목은 지금과 똑같다', () => {
  it('tv 키가 없는 excluded 항목은 칩 영역이 렌더되지 않는다', () => {
    const plain: ExcludedSector = { sector: '패션', reason: 'excess_return_missing', count: 5 }
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={[plain]} />)
    expect(screen.queryByTestId('excluded-sector-tv-chips')).toBeNull()
    expect(screen.queryByTestId('excluded-tv-multiple')).toBeNull()
  })

  it('기존 메타 텍스트 "— {사유} (n={count})" 형식이 유지된다 (사유는 한글 이름, t60)', () => {
    const plain: ExcludedSector = { sector: '패션', reason: 'excess_return_missing', count: 5 }
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={[plain]} />)
    const meta = document.querySelector('.excluded-sector-meta')!
    expect(meta.textContent).toContain('— 초과수익률 없음 (n=5)')
  })

  it('칩이 있는 항목에도 기존 메타 텍스트가 유지된다 (사유는 한글 이름, t60)', () => {
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={[lifeInsurance()]} />)
    const meta = document.querySelector('.excluded-sector-meta')!
    expect(meta.textContent).toContain('— 구성 종목 부족 (n=3)')
  })
})
