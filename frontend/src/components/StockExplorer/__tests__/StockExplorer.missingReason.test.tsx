// SPEC-NEW-LISTING-GAP-001 — 컨테이너 렌더 시험 (AC-NLG-006, [HARD §A.4])
// 응답의 rs_missing_reason·near_52w_high === null 이 StockExplorer(부모)를 거쳐
// StockTable 칸까지 도달하는지 확인한다. 자식 단위 시험만으로는 배선 누락을
// 못 잡는다(StockExplorerPbgThresholds.test.tsx 선례).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import type { StageOverviewResponse, Stage2Candidate } from '../../../types/stage'
import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'

vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(),
}))
vi.mock('../../../contexts/TabContext', () => ({
  useTab: () => ({ activeTab: 'stock-explorer', setActiveTab: vi.fn() }),
  useNavIntent: () => ({ intent: null, navigate: vi.fn() }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({
    selectedSector: null,
    sectorScopeFollow: true,
    setSectorScopeFollow: vi.fn(),
  }),
}))

import { fetchStageOverview } from '../../../api/stage'
import { StockExplorer } from '../StockExplorer'

function makeStock(over: Partial<Stage2Candidate>): Stage2Candidate {
  return {
    code: '000000',
    name: '종목',
    market: 'KOSPI',
    sector_major: 'P',
    sector_minor: 'P',
    stage: 4,
    stage_detail: 'Stage 4',
    rs_12m: 0,
    chg_1m: 0,
    volume_ratio: 0.5,
    close: 100,
    sma50: 110,
    sma200: 120,
    ...over,
  } as Stage2Candidate
}

const data: StageOverviewResponse = {
  distribution: { stage1: 0, stage2: 0, stage3: 0, stage4: 3, total: 3 },
  by_sector: [{ sector: 'P', stage1: 0, stage2: 0, stage3: 0, stage4: 3, total: 3 }],
  stage2_candidates: [],
  all_stocks: [
    makeStock({ code: '000001', name: '이력부족종목', rs_missing_reason: 'insufficient_history' }),
    makeStock({ code: '000002', name: '거래정지종목', rs_missing_reason: 'halted' }),
    makeStock({ code: '000003', name: '고점널종목', near_52w_high: null }),
  ],
}

describe('AC-NLG-006 — 응답의 사유가 StockExplorer 를 거쳐 칸까지 간다', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(data)
  })

  it('이력 부족 행의 RS 칸에 "계산 불가"가 나온다', async () => {
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('이력부족종목')).toBeInTheDocument())

    const cells = screen.getAllByTestId('rs-reason-cell')
    const insufficient = cells.find((c) => c.getAttribute('data-reason') === 'insufficient_history')
    expect(insufficient).toBeDefined()
    expect(insufficient?.textContent).toBe('계산 불가')
  })

  it('거래정지 행의 RS 칸에 "–"와 거래정지 툴팁이 나온다', async () => {
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('거래정지종목')).toBeInTheDocument())

    const cells = screen.getAllByTestId('rs-reason-cell')
    const halted = cells.find((c) => c.getAttribute('data-reason') === 'halted')
    expect(halted).toBeDefined()
    expect(halted?.textContent).toBe('–')
    expect(halted?.getAttribute('title')).toContain('거래정지')
  })

  it('near_52w_high === null 행에 high52-reason-cell 이 나온다', async () => {
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('고점널종목')).toBeInTheDocument())

    const cell = screen.getByTestId('high52-reason-cell')
    expect(cell.textContent).toBe('계산 불가')
    expect(cell.getAttribute('title')).toBe('52주 이력이 부족합니다')
  })
})
