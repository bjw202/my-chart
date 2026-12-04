// t60 — '순위 대상 제외' 영역 가독성: 사유 코드는 한글 이름으로 보이고 원문 코드는
// title 에 남는다. 칩마다 짧은 뜻(title)이 있다. 응답 값·타입은 바꾸지 않는다.
// 부모 렌더: SectorRankingTable 에 실제 excluded 배열을 직접 넘긴다(공통 규칙 3항).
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

// 서버(my_chart/analysis/sector_metrics.py 624·932·937행)가 내는 3종 사유 + 그 밖의 코드 1건.
const EXCLUDED_FIXTURE: ExcludedSector[] = [
  { sector: '생명보험', reason: 'insufficient_members', count: 3 },
  { sector: '없는_그룹', reason: 'no_members', count: 0 },
  { sector: '패션', reason: 'excess_return_missing', count: 5 },
  { sector: '미지의_그룹', reason: 'mystery_reason', count: 2 },
]

// tv 키가 얹힌 insufficient_members 항목(SPEC-SECTOR-SMALL-GROUPS-001 §5.1 계약) — 칩 title 검사용.
const LIFE_INSURANCE: ExcludedSector = {
  sector: '생명보험', reason: 'insufficient_members', count: 3,
  tv_leader_name: { value: '삼성생명', reason: null },
  tv_top1_share: { value: 70.63, reason: null },
  tv_concentrated: false,
  tv_single_member: false,
  tv_breadth_5d: { value: 100.0, reason: null },
  tv_multiple_5d_60d: { value: 1.45, reason: null },
  group_action: true,
  tv_share_change_1w: { value: 0.2, reason: null },
}

describe('t60 — 제외 사유 한글 표시', () => {
  it('세 종류 사유가 모두 한글 이름으로 보인다', () => {
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={EXCLUDED_FIXTURE} />)
    const area = screen.getByTestId('excluded-sectors')
    expect(within(area).getByText(/구성 종목 부족/)).toBeInTheDocument()   // insufficient_members
    expect(within(area).getByText(/구성 종목 없음/)).toBeInTheDocument()   // no_members
    expect(within(area).getByText(/초과수익률 없음/)).toBeInTheDocument()  // excess_return_missing
  })

  it('모르는 사유 코드는 원문 그대로 보인다', () => {
    render(<SectorRankingTable {...baseProps} sectors={[]} excluded={EXCLUDED_FIXTURE} />)
    expect(screen.getByText(/mystery_reason/)).toBeInTheDocument()
  })

  it('원문 사유 코드는 본문 텍스트가 아니라 meta span 의 title 에 남는다', () => {
    const { container } = render(
      <SectorRankingTable {...baseProps} sectors={[]} excluded={EXCLUDED_FIXTURE} />,
    )
    const metas = container.querySelectorAll<HTMLElement>('.excluded-sector-meta')
    expect(metas.length).toBe(4)
    const titleOf = (name: string) =>
      Array.from(metas).find(m => m.closest('li')?.textContent?.includes(name))?.getAttribute('title')
    expect(titleOf('생명보험')).toBe('insufficient_members')
    expect(titleOf('없는_그룹')).toBe('no_members')
    expect(titleOf('패션')).toBe('excess_return_missing')
    expect(titleOf('미지의_그룹')).toBe('mystery_reason')
    // 사유 코드 원문은 화면 텍스트로는 보이지 않는다(모르는 코드 제외).
    const area = screen.getByTestId('excluded-sectors')
    expect(area.textContent).not.toContain('insufficient_members')
    expect(area.textContent).not.toContain('no_members')
    expect(area.textContent).not.toContain('excess_return_missing')
  })
})

describe('t60 — 칩 title (짧은 뜻)', () => {
  it('칩 6종마다 비어 있지 않은 title 이 있다', () => {
    const { container } = render(
      <SectorRankingTable {...baseProps} sectors={[makeSector({ name: 'A', rank: 1 })]}
        excluded={[LIFE_INSURANCE]} />,
    )
    const chips = container.querySelectorAll<HTMLElement>('.excluded-tv-chip')
    // 생명보험 픽스처: 배수·대장·동반·액션·표본 5칩(단일 아님).
    expect(chips.length).toBe(5)
    for (const chip of chips) {
      expect(chip.getAttribute('title'), `chip ${chip.className}`).toBeTruthy()
    }
    // 배수·동반 칩의 title 은 SPEC §5.1 정의(5일 평균 거래대금 ÷ 60일 평균 /
    // 최근 5일 수익률 +5% 이상 구성 종목 비율)를 말한다.
    expect(container.querySelector('.excluded-tv-multiple')!.getAttribute('title'))
      .toContain('5일 평균 거래대금')
    expect(container.querySelector('.excluded-tv-breadth')!.getAttribute('title'))
      .toContain('+5%')
  })
})
