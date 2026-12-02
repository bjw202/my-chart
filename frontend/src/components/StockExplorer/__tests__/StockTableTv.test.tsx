// SPEC-VALUE-LEADERS-001 M6 — 종목 표 새 3열(5일대금·거래대금비중·상승/하락 대금비) 계약.
// AC-VLD-016 (3)(4) — 머리글·대장 ★·"—"+이유 툴팁·새 열 우선 접기(D-8).
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { Stage2Candidate } from '../../../types/stage'
import { StockTable } from '../StockTable'

function stock(patch: Partial<Stage2Candidate> = {}): Stage2Candidate {
  return {
    code: '005930',
    name: '삼성전자',
    market: 'KOSPI',
    sector_major: '반도체',
    sector_minor: '',
    stage: 2,
    stage_detail: 'Stage 2',
    rs_12m: 80,
    chg_1m: 5,
    volume_ratio: 1.2,
    close: 75000,
    sma50: 70000,
    sma200: 65000,
    ...patch,
  }
}

function renderTable(candidates: Stage2Candidate[], collapseLevel = 0) {
  render(
    <StockTable
      candidates={candidates}
      stageFilter={null}
      sectorFilter={null}
      onStockSelect={vi.fn()}
      selectedStocks={new Set()}
      collapseLevel={collapseLevel}
    />,
  )
}

function rowOf(name: string): HTMLTableRowElement {
  return screen.getByText(name).closest('tr') as HTMLTableRowElement
}

function headerLabels(): string[] {
  return Array.from(document.querySelectorAll('thead th')).map(
    (th) => th.textContent?.trim() ?? '',
  )
}

describe('SPEC-VALUE-LEADERS-001 — 종목 표 거래대금 3열 (AC-VLD-016)', () => {
  it('머리글에 5일대금(억)·거래대금비중·상승/하락 대금비 열이 있다 (3)', () => {
    renderTable([stock()])
    const labels = headerLabels()
    expect(labels).toContain('5일대금(억)')
    expect(labels).toContain('거래대금비중')
    expect(labels).toContain('상승/하락 대금비')
  })

  it('대장 종목의 거래대금비중 칸에 ★ 표시가 있고 일반 종목은 없다 (4)', () => {
    renderTable([
      stock({ code: '1', name: '대장주', is_tv_leader: true,
        tv_share_in_group: { value: 54.9451, reason: null } }),
      stock({ code: '2', name: '일반주', is_tv_leader: false,
        tv_share_in_group: { value: 21.978, reason: null } }),
    ])
    const leaderRow = rowOf('대장주')
    expect(leaderRow.querySelector('[data-testid="tv-leader-star"]')).not.toBeNull()
    const plainRow = rowOf('일반주')
    expect(plainRow.querySelector('[data-testid="tv-leader-star"]')).toBeNull()
  })

  it('결측 값 칸은 MetricCell 결측 글리프("–")이고 td title에 이유 문장이 있다 (3)', () => {
    renderTable([
      stock({ avg_tv_5d: { value: null, reason: 'insufficient_history' },
        ud_tv_ratio: { value: null, reason: 'no_trades' } }),
    ])
    const row = rowOf('삼성전자')
    const avgCell = row.querySelector('[data-col-key="avg_tv_5d"]') as HTMLElement
    expect(avgCell.textContent).toContain('–')
    expect(avgCell.getAttribute('title') ?? '').toContain('이력')
    const udCell = row.querySelector('[data-col-key="ud_tv_ratio"]') as HTMLElement
    expect(udCell.getAttribute('title') ?? '').toContain('거래')
  })

  it('값 칸은 단위대로 보인다 — 5일대금 억 1자리, 비중 %, 비(2자리) (5)', () => {
    renderTable([
      stock({ avg_tv_5d: { value: 100, reason: null },
        tv_share_in_group: { value: 54.9451, reason: null },
        ud_tv_ratio: { value: 3.0, reason: null } }),
    ])
    const row = rowOf('삼성전자')
    expect(row.querySelector('[data-col-key="avg_tv_5d"]')?.textContent).toContain('100.0')
    expect(row.querySelector('[data-col-key="tv_share_in_group"]')?.textContent).toContain('54.9%')
    expect(row.querySelector('[data-col-key="ud_tv_ratio"]')?.textContent).toContain('3.00')
  })

  it('좁은 화면에서 새 열부터 접는다 — collapseLevel 1은 5일대금부터 숨긴다 (D-8)', () => {
    renderTable([stock()], 1)
    const row = rowOf('삼성전자')
    const avgCell = row.querySelector('[data-col-key="avg_tv_5d"]') as HTMLElement
    expect(avgCell.getAttribute('data-collapsed')).toBe('true')
    const shareCell = row.querySelector('[data-col-key="tv_share_in_group"]') as HTMLElement
    expect(shareCell.getAttribute('data-collapsed')).toBeNull()
  })
})
