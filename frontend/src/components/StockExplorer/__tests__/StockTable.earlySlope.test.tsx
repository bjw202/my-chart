// SPEC-STAGE-EARLY-SLOPE-001 — Rebound 배지 시험 (AC-ESL-011)
// 프런트 코드는 바꾸지 않는다(REQ-ESL-011). 검증 내용:
//  1) Stage 4 Rebound(stage=4)는 stage-badge--s4 로 그려진다.
//  2) Stage 2 Early(stage=2)의 배지는 이 SPEC 전후로 변하지 않는다 —
//     현재 렌더링은 stage-badge--s2 이다(stage_detail 'Stage 2 Early' 에는
//     "entry" 문자열이 없어 s2-entry 가지는 히트하지 않는다. s2-entry 는
//     옛 세부명 'Stage 2 entry' 등 "entry" 포함 문자열의 레거시 가지다 —
//     StockTable.test.tsx 의 SK하이닉스 fixture 참조).
//  3) includes('entry') 판별은 'Stage 4 Rebound' 를 오분류하지 않는다
//     (s2-entry 배지·★ 없음).
import { describe, it, expect, vi } from 'vitest'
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

describe('AC-ESL-011 — Rebound 는 s4 배지, Early 배지는 불변', () => {
  it('Stage 4 Rebound 행은 stage-badge--s4 이고 s2-entry 가 아니다', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[
          baseCandidate({
            code: '000001', name: '리바운드종목',
            stage: 4, stage_detail: 'Stage 4 Rebound', rs_12m: 50,
          }),
        ]}
      />,
    )
    const row = rowOf('리바운드종목')
    const badge = row.querySelector('[class*="stage-badge"]')
    expect(badge).not.toBeNull()
    expect(badge!.className).toContain('stage-badge--s4')
    expect(badge!.className).not.toContain('stage-badge--s2-entry')
    expect(badge!.className).not.toContain('stage-badge--s2')
  })

  it('Stage 2 Early 행의 배지는 이 SPEC 전후 같다(RS 50 → s2)', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[
          baseCandidate({
            code: '000002', name: '얼리종목',
            stage: 2, stage_detail: 'Stage 2 Early', rs_12m: 50,
          }),
        ]}
      />,
    )
    const row = rowOf('얼리종목')
    const badge = row.querySelector('[class*="stage-badge"]')
    expect(badge).not.toBeNull()
    // 'Stage 2 Early' 는 "entry" 를 포함하지 않아 s2-entry 가 아닌 s2 다 —
    // 이 SPEC 이 프런트를 안 건드렸으므로 이 렌더링은 변경 전과 같다.
    expect(badge!.className).toContain('stage-badge--s2')
    expect(badge!.className).not.toContain('stage-badge--s2-entry')
    expect(badge!.className).not.toContain('stage-badge--s2-strong')
  })

  it('RS 높은 Stage 2 Early 행도 기존과 같다(RS 75 → s2-strong)', () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[
          baseCandidate({
            code: '000003', name: '얼리고강한종목',
            stage: 2, stage_detail: 'Stage 2 Early', rs_12m: 75,
          }),
        ]}
      />,
    )
    const row = rowOf('얼리고강한종목')
    const badge = row.querySelector('[class*="stage-badge"]')
    expect(badge).not.toBeNull()
    // rs > 60 분기가 detail 검사보다 앞선다 — 기존 동작 불변.
    expect(badge!.className).toContain('stage-badge--s2-strong')
    expect(badge!.className).not.toContain('stage-badge--s2-entry')
  })

  it("includes('entry') 판별이 Rebound 를 오분류하지 않는다(★ 없음)", () => {
    render(
      <StockTable
        {...tableProps}
        candidates={[
          baseCandidate({
            code: '000001', name: '리바운드종목',
            stage: 4, stage_detail: 'Stage 4 Rebound', rs_12m: 50,
          }),
        ]}
      />,
    )
    // 'stage 4 rebound' 은 "entry" 를 포함하지 않는다 — 진입(★) 표시가 없다.
    expect(screen.queryByText('★')).not.toBeInTheDocument()
  })
})
