// SPEC-VALUE-LEADERS-001 M6 — 섹터 표 새 3열(그룹액션·쏠림·대금비중Δ) 표시 계약.
// AC-VLD-016 (3)(7)(9)(10) — 머리글·"—"+이유 툴팁·그룹액션 툴팁 내용·쏠림 ⚠·단일 종목 표지.
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { SectorRankItem } from '../../../types/market'
import { SectorRankingTable } from '../SectorRankingTable'

function sector(patch: Partial<SectorRankItem> = {}): SectorRankItem {
  return {
    name: '섹터P',
    stock_count: 5,
    returns: { w1: 0, m1: 0, m3: 0 },
    excess_returns: { w1: 0, m1: 0, m3: 0 },
    rs_avg: 50,
    rs_top_pct: 0,
    nh_pct: 0,
    stage2_pct: 0,
    composite_score: 0,
    rank: 1,
    rank_change: 0,
    ...patch,
  }
}

function renderTable(sectors: SectorRankItem[]) {
  render(
    <SectorRankingTable
      sectors={sectors}
      sortField="rank"
      sortDirection="asc"
      onSort={vi.fn()}
      onSectorClick={vi.fn()}
      selectedSector={null}
    />,
  )
}

function headerLabels(): string[] {
  return Array.from(document.querySelectorAll('thead th')).map(
    (th) => th.textContent?.trim() ?? '',
  )
}

function rowOf(name: string): HTMLTableRowElement {
  return screen.getByText(name).closest('tr') as HTMLTableRowElement
}

describe('SPEC-VALUE-LEADERS-001 — 섹터 표 거래대금 3열 (AC-VLD-016)', () => {
  it('머리글에 그룹액션·쏠림·대금비중Δ 열이 있다 (3)', () => {
    renderTable([sector()])
    const labels = headerLabels()
    expect(labels).toContain('그룹액션')
    expect(labels).toContain('쏠림')
    expect(labels).toContain('대금비중Δ')
  })

  it('그룹액션 참 행의 칸은 ✓이고 title에 동반 상승 60%와 배수 1.5×가 모두 있다 (9)', () => {
    renderTable([
      sector({
        group_action: true,
        tv_breadth_5d: { value: 60, reason: null },
        tv_multiple_5d_60d: { value: 1.5, reason: null },
      }),
    ])
    const cell = screen.getByTestId('tv-action-cell')
    expect(cell.textContent).toBe('✓')
    const title = cell.getAttribute('title') ?? ''
    expect(title).toContain('60')
    expect(title).toContain('%')
    expect(title).toContain('1.5')
    expect(title).toContain('×')
  })

  it('동반 상승이 결측(no_valid_members)인 행은 칸이 —이고 title에 이유가 있다 (9)', () => {
    renderTable([
      sector({
        group_action: null,
        tv_breadth_5d: { value: null, reason: 'no_valid_members' },
      }),
    ])
    const cell = screen.getByTestId('tv-action-cell')
    expect(cell.textContent).toBe('—')
    expect(cell.getAttribute('title') ?? '').toContain('유효 구성원')
  })

  it('tv_concentrated 참(1위 비중 85%) 행은 ⚠가 있고 거짓(40%) 행은 없다 (10)', () => {
    renderTable([
      sector({ name: '쏠림P', tv_concentrated: true,
        tv_leader_name: { value: '대장1', reason: null },
        tv_top1_share: { value: 85, reason: null } }),
      sector({ name: '보통Q', tv_concentrated: false,
        tv_leader_name: { value: '대장2', reason: null },
        tv_top1_share: { value: 40, reason: null } }),
    ])
    expect(screen.getByTestId('tv-concentration-warn').textContent).toBe('⚠')
    const qRow = rowOf('보통Q')
    expect(qRow.querySelector('[data-testid="tv-concentration-warn"]')).toBeNull()
  })

  it('tv_single_member 참 행은 ⚠ 없이 단일 종목 표지가 있다 (10)', () => {
    renderTable([
      sector({ tv_single_member: true, tv_concentrated: false,
        tv_leader_name: { value: '외톨이', reason: null },
        tv_top1_share: { value: 100, reason: null } }),
    ])
    const row = rowOf('섹터P')
    expect(row.querySelector('[data-testid="tv-single-member-marker"]')).not.toBeNull()
    expect(row.querySelector('[data-testid="tv-concentration-warn"]')).toBeNull()
  })

  it('대금비중Δ 값은 %p 단위로 보이고 결측은 —와 이유 툴팁이다 (3)(5)', () => {
    renderTable([
      sector({ name: '상승P', tv_share_change_1w: { value: 13.8552, reason: null } }),
      sector({ name: '결측Q', tv_share_change_1w: { value: null, reason: 'zero_denominator' } }),
    ])
    const pCell = rowOf('상승P').querySelector('[data-testid="tv-share-change-cell"]') as HTMLElement
    expect(pCell.textContent).toContain('+13.9%p')
    const qCell = rowOf('결측Q').querySelector('[data-testid="tv-share-change-cell"]') as HTMLElement
    expect(qCell.textContent).toContain('–')
    expect(qCell.getAttribute('title') ?? '').toContain('분모')
  })

  it('대금비중Δ 툴팁은 "5거래일 변화"를 쓰고 "주간"이라는 낱말이 없다 (7)', () => {
    renderTable([sector({ tv_share_change_1w: { value: 1, reason: null } })])
    const cell = screen.getByTestId('tv-share-change-cell')
    const title = cell.getAttribute('title') ?? ''
    expect(title).toContain('5거래일 변화')
    expect(title).not.toContain('주간')
    const header = Array.from(document.querySelectorAll('thead th'))
      .find((th) => th.textContent?.includes('대금비중Δ')) as HTMLElement
    expect((header.getAttribute('title') ?? '')).toContain('5거래일 변화')
    expect((header.getAttribute('title') ?? '')).not.toContain('주간')
  })
})
