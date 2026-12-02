// SPEC-NEW-LISTING-GAP-001 — 결측 사유 칸 시험 (AC-NLG-005·007·008)
// RS 칸과 52W고 칸이 rs_missing_reason·near_52w_high === null 을 사유로 그린다.
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { Stage2Candidate } from '../../../types/stage'
import { StockTable } from '../StockTable'

const baseCandidate = (over: Partial<Stage2Candidate>): Stage2Candidate => ({
  code: '005930',
  name: '삼성전자',
  market: 'KOSPI',
  sector_major: 'IT',
  sector_minor: '반도체',
  stage: 2,
  stage_detail: 'Stage 2 Strong',
  rs_12m: 0,
  chg_1m: 3.2,
  volume_ratio: 1.5,
  close: 75000,
  sma50: 72000,
  sma200: 68000,
  ...over,
})

const tableProps = {
  stageFilter: null,
  sectorFilter: null,
  onStockSelect: () => {},
  selectedStocks: new Set<string>(),
}

const rowOf = (name: string): HTMLElement => {
  const el = screen.getByText(name).closest('tr')
  expect(el).not.toBeNull()
  return el as HTMLElement
}

describe('AC-NLG-005 — RS 칸이 사유별로 그려진다', () => {
  it('insufficient_history → "계산 불가" + 53주 미만 툴팁', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[baseCandidate({
          code: '000001', name: '이력부족종목',
          rs_missing_reason: 'insufficient_history',
        })]}
      />,
    )
    const cell = screen.getByTestId('rs-reason-cell')
    expect(cell.getAttribute('data-reason')).toBe('insufficient_history')
    expect(cell.textContent).toBe('계산 불가')
    expect(cell.getAttribute('title')).toContain('53주 미만')
    // RS 칸 안에 metric-cell 이 없다(값을 그리지 않는다)
    const td = cell.closest('td[data-col-key="rs_12m"]')
    expect(td).not.toBeNull()
    expect(td?.querySelectorAll('.metric-cell')).toHaveLength(0)
  })

  it('halted → "–" + 거래정지 툴팁', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[baseCandidate({
          code: '000002', name: '거래정지종목',
          rs_missing_reason: 'halted',
        })]}
      />,
    )
    const cell = screen.getByTestId('rs-reason-cell')
    expect(cell.getAttribute('data-reason')).toBe('halted')
    expect(cell.textContent).toBe('–')
    expect(cell.getAttribute('title')).toContain('거래정지')
    const td = cell.closest('td[data-col-key="rs_12m"]')
    expect(td?.querySelectorAll('.metric-cell')).toHaveLength(0)
  })

  it('excluded → "–" + 순위 계산 대상 제외 툴팁', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[baseCandidate({
          code: '000003', name: '집계제외종목',
          rs_missing_reason: 'excluded',
        })]}
      />,
    )
    const cell = screen.getByTestId('rs-reason-cell')
    expect(cell.getAttribute('data-reason')).toBe('excluded')
    expect(cell.textContent).toBe('–')
    expect(cell.getAttribute('title')).toContain('순위 계산 대상에서 제외')
    const td = cell.closest('td[data-col-key="rs_12m"]')
    expect(td?.querySelectorAll('.metric-cell')).toHaveLength(0)
  })

  it('사유 없는 행은 지금처럼 metric-cell 로 값을 그린다(불변)', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[baseCandidate({ code: '000004', name: '정상종목', rs_12m: 75 })]}
      />,
    )
    const td = rowOf('정상종목').querySelector('td[data-col-key="rs_12m"]')
    expect(td?.querySelector('.metric-cell')).not.toBeNull()
    expect(screen.queryByTestId('rs-reason-cell')).toBeNull()
  })
})

describe('AC-NLG-007 — 52W고 칸: null 만 계산 불가, 나머지 불변', () => {
  it('null → high52-reason-cell "계산 불가" + 툴팁', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[baseCandidate({ code: '100001', name: '널종목', near_52w_high: null })]}
      />,
    )
    const cell = screen.getByTestId('high52-reason-cell')
    expect(cell.textContent).toBe('계산 불가')
    expect(cell.getAttribute('title')).toBe('52주 이력이 부족합니다')
    const td = cell.closest('td[data-col-key="near_52w_high"]')
    expect(td).not.toBeNull()
  })

  it('false → "–", true → "●", 필드 없음 → "–" (불변)', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[
          baseCandidate({ code: '100002', name: '거짓종목', near_52w_high: false }),
          baseCandidate({ code: '100003', name: '참종목', near_52w_high: true }),
          baseCandidate({ code: '100004', name: '무필드종목' }),
        ]}
      />,
    )
    expect(rowOf('거짓종목').querySelector('td[data-col-key="near_52w_high"]')?.textContent).toBe('–')
    expect(rowOf('참종목').querySelector('td[data-col-key="near_52w_high"]')?.textContent).toBe('●')
    expect(rowOf('무필드종목').querySelector('td[data-col-key="near_52w_high"]')?.textContent).toBe('–')
    expect(screen.queryByTestId('high52-reason-cell')).toBeNull()
  })
})

describe('AC-NLG-008 — 열기 배지는 rs_1m 로만 정해진다(사유 필드 무관)', () => {
  it('rs_missing_reason 이 있어도 rs_1m 이 임계 이상이면 배지가 나온다', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[baseCandidate({
          code: '200001', name: '배지종목',
          rs_12m: 0, rs_1m: 90, rs_missing_reason: 'halted',
        })]}
      />,
    )
    expect(screen.getByTestId('rs-heat-badge')).not.toBeNull()
  })
})
