// SPEC-PRICE-BADGES-001 병합 뒤 화면 확인에서 찾은 결함의 재현 시험(2026-12-02).
// 종목 표를 그리는 곳(StockExplorer)이 응답의 pbg_thresholds 를 StockTable 에 넘기지
// 않아 배지 툴팁의 기준값이 '?%'로 나왔다. StockTable 단위 시험은 prop 을 직접 넘겨
// 이 배선 누락을 잡지 못했으므로, 컨테이너에서 응답 → 툴팁까지를 확인한다.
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

const HEAT_BASE = {
  from_sma50_pct: { value: 81.78, reason: null },
  dev_from_sma10_pct: { value: 9.09, reason: null },
  chg_3m_pct: { value: 55.0, reason: null },
}

function makeStock(code: string, name: string, level: 'extended' | 'overheated'): Stage2Candidate {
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
    overheat: { ...HEAT_BASE, level: { value: level, reason: null }, evaluated: 3 },
  } as Stage2Candidate
}

const data: StageOverviewResponse = {
  distribution: { stage1: 0, stage2: 2, stage3: 0, stage4: 0, total: 2 },
  by_sector: [{ sector: 'P', stage1: 0, stage2: 2, stage3: 0, stage4: 0 }],
  stage2_candidates: [],
  all_stocks: [makeStock('000001', '연장종목', 'extended'), makeStock('000002', '과열종목', 'overheated')],
  pbg_thresholds: { from_sma50_pct: 30, dev_from_sma10_pct: 15, chg_3m_pct: 50 },
}

function badgeOf(name: string): HTMLElement | null {
  const row = screen.getByText(name).closest('tr') as HTMLTableRowElement
  return row.querySelector('[data-testid="pbg-overheat-badge"]')
}

describe('StockExplorer — 배지 툴팁 기준값 배선', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(data)
  })

  it('응답의 pbg_thresholds 가 종목 표 배지 툴팁에 들어간다', async () => {
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('과열종목')).toBeInTheDocument())

    for (const name of ['연장종목', '과열종목']) {
      const title = badgeOf(name)?.getAttribute('title') ?? ''
      expect(title).toContain('50일선 대비 30%')
      expect(title).toContain('10주선 이격 15%')
      expect(title).toContain('3개월 50%')
      expect(title).not.toContain('?')
    }
  })

  it('연장 배지는 1개 도달, 과열 배지는 2개 이상 도달로 설명한다', async () => {
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('과열종목')).toBeInTheDocument())

    expect(badgeOf('연장종목')?.getAttribute('title')).toMatch(/1개 도달$/)
    expect(badgeOf('과열종목')?.getAttribute('title')).toMatch(/2개 이상 도달$/)
  })
})
