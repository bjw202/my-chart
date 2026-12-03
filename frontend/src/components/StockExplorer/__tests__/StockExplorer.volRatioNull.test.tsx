// t52 — volume_ratio 결측(null) 행의 컨테이너 렌더 시험.
// StockTable 단위 시험만으로는 부모 배선을 잡지 못하므로(웨이브 3 전례)
// StockExplorer 를 그린다. 대역은 api/stage 와 컨텍스트뿐이다
// (StockExplorer.newListingStage.test.tsx 선례).
// 계약: volume_ratio 가 null 이면 (1) Vol배 칸은 '–'(결측) + 사유 툴팁,
// (2) Vol배 열 정렬 오름·내림 어느 쪽에서도 맨 뒤, (3) vol 체크 점은 미충족.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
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
vi.mock('../../../contexts/ScreenContext', () => ({
  usePublishVisibleCount: () => vi.fn(),
}))

import { fetchStageOverview } from '../../../api/stage'
import { StockExplorer } from '../StockExplorer'

function withRatio(
  code: string, name: string, volume_ratio: number | null,
  volume_ratio_missing_reason: 'insufficient_history' | null = null,
): Stage2Candidate {
  return {
    code,
    name,
    market: 'KOSPI',
    sector_major: 'P',
    sector_minor: 'P',
    stage: 2,
    stage_detail: 'Stage 2',
    rs_12m: 80,
    chg_1m: 3.0,
    volume_ratio,
    volume_ratio_missing_reason,
    close: 120,
    sma50: 110,
    sma200: 100,
  }
}

/** 정상 2행(배수 2.0·1.2) + 결측 1행(신규 상장 모사). */
function data(): StageOverviewResponse {
  return {
    distribution: { stage1: 0, stage2: 3, stage3: 0, stage4: 0, unclassified_count: 0, total: 3 },
    by_sector: [{ sector: 'P', stage1: 0, stage2: 3, stage3: 0, stage4: 0, unclassified_count: 0, total: 3 }],
    stage2_candidates: [],
    all_stocks: [
      withRatio('000001', '배수높은종목', 2.0),
      withRatio('000002', '배수낮은종목', 1.2),
      withRatio('000003', '신규상장X', null, 'insufficient_history'),
    ],
  }
}

async function renderExplorer() {
  vi.mocked(fetchStageOverview).mockResolvedValue(data())
  render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
  await waitFor(() => expect(screen.getByTestId('stock-table')).toBeInTheDocument())
  await waitFor(() => expect(screen.getByText('신규상장X', { exact: false })).toBeInTheDocument())
}

function rowNames(): string[] {
  const tbody = screen.getByTestId('stock-table').querySelector('tbody') as HTMLTableSectionElement
  return Array.from(tbody.rows).map((r) =>
    (r.querySelector('[data-col-key="name"] .stock-name') as HTMLElement)?.textContent?.trim() ?? '')
}

function volCellOf(name: string): HTMLElement {
  const row = screen.getByText(name).closest('tr') as HTMLTableRowElement
  return row.querySelector('[data-col-key="volume_ratio"] [data-testid="metric-cell"]') as HTMLElement
}

function volTdOf(name: string): HTMLElement {
  const row = screen.getByText(name).closest('tr') as HTMLTableRowElement
  return row.querySelector('[data-col-key="volume_ratio"]') as HTMLElement
}

describe('StockExplorer — volume_ratio 결측(null) 행', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('null 행의 Vol배 칸은 "–"(결측)이고 사유 툴팁이 있다', async () => {
    await renderExplorer()

    const cell = volCellOf('신규상장X')
    expect(cell.textContent).toBe('–')
    expect(cell.getAttribute('data-state')).toBe('missing')
    // 사유 툴팁은 열(td)에 있다 — 거래대금 3열(tvCellTitle) 선례와 같다
    expect(volTdOf('신규상장X').getAttribute('title')).toContain('평균 거래량')
    // 정상 행에는 사유 툴팁이 없다
    expect(volTdOf('배수높은종목').getAttribute('title')).toBeNull()
  })

  it('정상 행의 Vol배는 기존 값 그대로다', async () => {
    await renderExplorer()

    expect(volCellOf('배수높은종목').textContent).toBe('2.00')
    expect(volCellOf('배수낮은종목').textContent).toBe('1.20')
  })

  it('Vol배 열 정렬 오름·내림 어느 쪽에서도 null 행이 맨 뒤다', async () => {
    await renderExplorer()
    const user = userEvent.setup()
    const volHeader = screen.getByText('Vol배').closest('th') as HTMLElement

    // 첫 클릭 — 내림차순: 2.0 > 1.2, null 은 맨 뒤
    await user.click(volHeader)
    expect(rowNames()).toEqual(['배수높은종목', '배수낮은종목', '신규상장X'])
    // 두 번째 클릭 — 오름차순: 1.2 < 2.0, null 은 여전히 맨 뒤
    await user.click(volHeader)
    expect(rowNames()).toEqual(['배수낮은종목', '배수높은종목', '신규상장X'])
  })

  it('null 행의 vol 체크 점은 미충족(○)이다 — 거래량 급증 조건 미충족 반영', async () => {
    await renderExplorer()

    const nullRow = screen.getByText('신규상장X').closest('tr') as HTMLTableRowElement
    const volDot = nullRow.querySelector('[data-check="vol"]') as HTMLElement
    expect(volDot.className).toContain('check-fail')

    // 배수 2.0 정상 행은 여전히 통과(●)다
    const okRow = screen.getByText('배수높은종목').closest('tr') as HTMLTableRowElement
    expect((okRow.querySelector('[data-check="vol"]') as HTMLElement).className).toContain('check-pass')
  })
})
