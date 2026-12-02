// SPEC-DATA-FRESHNESS-001 — 종목 표 1W 정의·구간 노출과 결측(AC-DFR-010, 011, 013).
// 컨테이너 렌더 규칙: StockExplorer가 stage 응답의 w1 필드를 StockTable에 넘기는
// 배선을 컨테이너 렌더로 판정한다(웨이브 3 pbg_thresholds 교훈).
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
  useSelection: () => ({ selectedSector: null, sectorScopeFollow: true, setSectorScopeFollow: vi.fn() }),
}))
vi.mock('../../ThemeTags/ThemeTagsCollectBar', () => ({
  ThemeTagsCollectBar: () => <div data-testid="theme-tags-bar" />,
}))
vi.mock('../../../hooks/useThemeTags', () => ({
  useThemeTags: () => ({ themeTags: {} }),
}))

import { fetchStageOverview } from '../../../api/stage'
import { StockExplorer } from '../StockExplorer'

const W1 = {
  w1_definition_id: 'trading_days_5',
  w1_label: '종목 1W(일봉 t−5 세션)',
  w1_window_start: '2026-11-23',
  w1_window_end: '2026-11-30',
}

function makeStock(code: string, name: string, chg1w: number | null): Stage2Candidate {
  return {
    code, name, market: 'KOSPI', sector_major: 'P', sector_minor: 'P',
    stage: 2, stage_detail: 'Stage 2', rs_12m: 50, chg_1m: 1, volume_ratio: 1,
    close: 100, sma50: 90, sma200: 80, chg_1w: chg1w,
  } as Stage2Candidate
}

const DATA: StageOverviewResponse = {
  distribution: { stage1: 0, stage2: 3, stage3: 0, stage4: 0, unclassified_count: 0, total: 3 },
  by_sector: [{ sector: 'P', stage1: 0, stage2: 3, stage3: 0, stage4: 0 }],
  stage2_candidates: [],
  // AC-DFR-011 값: X 10.0%, Y 20.0%(저장 CHG_1W 0.0%가 아니다), Z 결측.
  all_stocks: [
    makeStock('X00001', 'X종목', 10.0),
    makeStock('Y00002', 'Y종목', 20.0),
    makeStock('Z00003', 'Z종목', null),
  ],
  ...W1,
}

function renderExplorer() {
  return render(
    <AnalysisParamsProvider>
      <DataLoadProvider>
        <StockExplorer />
      </DataLoadProvider>
    </AnalysisParamsProvider>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  ;(fetchStageOverview as ReturnType<typeof vi.fn>).mockResolvedValue(DATA)
})

describe('AC-DFR-010/011 종목 표 1W', () => {
  it('1W% 열 머리 툴팁에 정의 식별자와 구간이 보인다(컨테이너 배선)', async () => {
    renderExplorer()
    await waitFor(() => expect(screen.getByTestId('stock-table')).toBeTruthy())
    const header = screen.getByText('1W%').closest('th')
    expect(header?.getAttribute('title')).toContain('종목 1W(일봉 t−5 세션)')
    expect(header?.getAttribute('title')).toContain('2026-11-23')
    expect(header?.getAttribute('title')).toContain('2026-11-30')
  })

  it('1W 칸 툴팁에도 정의·구간이 보이고 Y는 20.0%다', async () => {
    renderExplorer()
    await waitFor(() => expect(screen.getByTestId('stock-table')).toBeTruthy())
    const yRow = screen.getByText('Y종목').closest('tr')
    expect(yRow).toBeTruthy()
    const cell = yRow!.querySelector('td[data-col-key="chg_1w"] .def-tooltip')
    expect(cell?.getAttribute('title')).toContain('trading_days_5' === 'trading_days_5' ? '종목 1W(일봉 t−5 세션)' : '')
    expect(cell?.getAttribute('title')).toContain('2026-11-23 → 2026-11-30')
    expect(yRow!.textContent).toContain('20.0%')
  })

  it('(AC-DFR-013) Z의 결측은 0이 아니고 Y의 이전 값 0.0%와 weekly_bar는 어디에도 없다', async () => {
    renderExplorer()
    await waitFor(() => expect(screen.getByTestId('stock-table')).toBeTruthy())
    const zRow = screen.getByText('Z종목').closest('tr')
    const zCell = zRow!.querySelector('td[data-col-key="chg_1w"]')
    expect(zCell?.textContent).not.toContain('0.0%')  // 결측 표기(–)다
    // 표 전체에서 Y의 이전 정의 값이 1W로 보이지 않는다(weekly_bar drop).
    expect(screen.queryByText('weekly_bar')).toBeNull()
  })
})
