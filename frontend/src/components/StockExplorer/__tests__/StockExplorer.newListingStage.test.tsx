// SPEC-NEW-LISTING-STAGE-001 — 컨테이너 렌더 시험(AC-NLS-005·006·007).
// stage: null 행이 서버 응답 all_stocks 에 들어온다(t49 — 신규 상장 22종목).
// StockTable 단위 시험만으로는 부모 배선·푸터 게시를 잡지 못하므로(웨이브 3 전례 —
// pbg_thresholds 미전달) StockExplorer 를 그린다. 대역은 api/stage 와 컨텍스트뿐이다
// (StockExplorerPbgThresholds.test.tsx 선례).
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
// 푸터 종목 수 계약 — 부모가 publish 하는 수가 표 행 수와 같은지 spy 로 관찰
// (StockExplorerWeakBase.test.tsx 선례).
const publishVisibleCount = vi.fn()
vi.mock('../../../contexts/ScreenContext', () => ({
  usePublishVisibleCount: () => publishVisibleCount,
}))

import { fetchStageOverview } from '../../../api/stage'
import { StockExplorer } from '../StockExplorer'

function normal(
  code: string, name: string, stage: number, rs: number, chg1m: number,
): Stage2Candidate {
  return {
    code,
    name,
    market: 'KOSPI',
    sector_major: 'P',
    sector_minor: 'P',
    stage,
    stage_detail: stage === 2 ? 'Stage 2 Entry' : `Stage ${stage}`,
    rs_12m: rs,
    chg_1m: chg1m,
    volume_ratio: 1,
    close: 120,
    sma50: 110,
    sma200: 100,
  }
}

function newListing(code: string, name: string): Stage2Candidate {
  return {
    code,
    name,
    market: 'KOSDAQ',
    sector_major: 'P',
    sector_minor: 'P',
    stage: null,
    stage_detail: null,
    stage_missing_reason: 'insufficient_history',
    rs_12m: 0,
    chg_1m: null,
    volume_ratio: 1,
    close: 50,
    sma50: null,
    sma200: null,
  }
}

/** AC-NLS-005 픽스처 — 정상 1행(S2·★) + 분류 불가 1행. */
function ac5Data(): StageOverviewResponse {
  return {
    distribution: { stage1: 0, stage2: 1, stage3: 0, stage4: 0, unclassified_count: 1, total: 2 },
    by_sector: [{ sector: 'P', stage1: 0, stage2: 1, stage3: 0, stage4: 0, unclassified_count: 1, total: 2 }],
    stage2_candidates: [],
    all_stocks: [
      normal('000001', '정상종목', 2, 85, 3.5),
      newListing('000002', '신규상장A'),
    ],
  }
}

/** AC-NLS-006 픽스처 — 정상 3행(S1·S2·S4) + 분류 불가 2행. */
function ac6Data(): StageOverviewResponse {
  return {
    distribution: { stage1: 1, stage2: 1, stage3: 0, stage4: 1, unclassified_count: 2, total: 5 },
    by_sector: [{ sector: 'P', stage1: 1, stage2: 1, stage3: 0, stage4: 1, unclassified_count: 2, total: 5 }],
    stage2_candidates: [],
    all_stocks: [
      normal('000001', '정상S1', 1, 50, 1.0),
      normal('000002', '정상S2', 2, 90, 5.0),
      normal('000003', '정상S4', 4, 70, -2.0),
      newListing('000004', '신규B'),
      newListing('000005', '신규C'),
    ],
  }
}

async function renderExplorer(data: StageOverviewResponse, firstName = '신규상장A') {
  vi.mocked(fetchStageOverview).mockResolvedValue(data)
  render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
  await waitFor(() => expect(screen.getByTestId('stock-table')).toBeInTheDocument())
  await waitFor(() => expect(screen.getByText(firstName, { exact: false })).toBeInTheDocument())
}

/** 표 행 순서를 name 칸 텍스트로 읽는다. */
function rowNames(): string[] {
  const tbody = screen.getByTestId('stock-table').querySelector('tbody') as HTMLTableSectionElement
  return Array.from(tbody.rows).map((r) =>
    (r.querySelector('[data-col-key="name"] .stock-name') as HTMLElement)?.textContent?.trim() ?? '')
}

/** 행의 Stage 칸 배지 span. */
function stageBadgeOf(name: string): HTMLElement {
  const row = screen.getByText(name).closest('tr') as HTMLTableRowElement
  return row.querySelector('[data-col-key="stage"] .stage-badge') as HTMLElement
}

describe('StockExplorer — 신규 상장주(stage null) 컨테이너 렌더', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('AC-NLS-005 — null 행이 "—" 배지로 나오고 Snull·TypeError 가 없다', async () => {
    await renderExplorer(ac5Data())

    const badge = stageBadgeOf('신규상장A')
    expect(badge.textContent).toBe('—')
    expect(badge.className).toContain('stage-badge--unclassified')
    expect(badge.getAttribute('title')).toContain('주봉 이력')
    // "Snull" 이 DOM 어디에도 없다
    expect(document.body.textContent).not.toContain('Snull')
    // TypeError 없이 stage_detail 접근을 견딘다(예외 없이 렌더되면 통과)
    // 정상 행은 S2·★ 그대로다
    const normalBadge = stageBadgeOf('정상종목')
    expect(normalBadge.textContent).toBe('S2')
    const row = screen.getByText('정상종목').closest('tr') as HTMLTableRowElement
    expect(row.querySelector('.entry-star')).not.toBeNull()
  })

  it('AC-NLS-005 — 푸터 게시 값 == 표 행 수 == 2', async () => {
    await renderExplorer(ac5Data())
    await waitFor(() => expect(publishVisibleCount).toHaveBeenLastCalledWith(2))
    const tbody = screen.getByTestId('stock-table').querySelector('tbody') as HTMLTableSectionElement
    expect(tbody.rows.length).toBe(2)
  })

  it('AC-NLS-006 — Stage 열 오름·내림 어느 쪽에서도 null 행이 맨 뒤다', async () => {
    await renderExplorer(ac6Data(), '신규B')
    const user = userEvent.setup()
    const stageHeader = screen.getByText('Stage').closest('th') as HTMLElement

    // 첫 클릭 — 내림차순: stage 값 기준 4 > 2 > 1, null 은 맨 뒤
    await user.click(stageHeader)
    expect(rowNames()).toEqual(['정상S4', '정상S2', '정상S1', '신규B', '신규C'])
    // 두 번째 클릭 — 오름차순: S1 < S2 < S4 < null > null (null 은 여전히 맨 뒤)
    await user.click(stageHeader)
    expect(rowNames()).toEqual(['정상S1', '정상S2', '정상S4', '신규B', '신규C'])
  })

  it('AC-NLS-006 — 1M% 열 정렬에서도 null 행이 맨 뒤다', async () => {
    await renderExplorer(ac6Data(), '신규B')
    const user = userEvent.setup()
    const chgHeader = screen.getByText('1M%').closest('th') as HTMLElement

    // 내림: 5.0 > 1.0 > -2.0 > null null
    await user.click(chgHeader)
    expect(rowNames()).toEqual(['정상S2', '정상S1', '정상S4', '신규B', '신규C'])
    // 오름: -2.0 < 1.0 < 5.0 < null null
    await user.click(chgHeader)
    expect(rowNames()).toEqual(['정상S4', '정상S1', '정상S2', '신규B', '신규C'])
  })

  it('AC-NLS-006 — 기본 정렬(rs_12m 내림)에서 rs_12m=0 신규 행은 맨 뒤다(null 규칙 대상 아님)', async () => {
    await renderExplorer(ac6Data(), '신규B')
    expect(rowNames()).toEqual(['정상S2', '정상S4', '정상S1', '신규B', '신규C'])
  })

  it('AC-NLS-007 — "미분류" 막대 → null 행만, Stage 2 막대 → S2 행만, 해제 → 전체', async () => {
    await renderExplorer(ac6Data(), '신규B')
    const user = userEvent.setup()

    // 미분류 막대
    await user.click(screen.getByRole('button', { name: /미분류/ }))
    expect(rowNames()).toEqual(['신규B', '신규C'])
    await waitFor(() => expect(publishVisibleCount).toHaveBeenLastCalledWith(2))

    // 미분류 재클릭으로 해제 → 다시 Stage 2 막대
    await user.click(screen.getByRole('button', { name: /미분류/ }))
    await user.click(screen.getByRole('button', { name: /stage 2/i }))
    expect(rowNames()).toEqual(['정상S2'])
    await waitFor(() => expect(publishVisibleCount).toHaveBeenLastCalledWith(1))

    // Stage 2 재클릭으로 해제 → 전체 5행(기본 정렬 rs_12m 내림: 90 > 70 > 50 > 0 > 0)
    await user.click(screen.getByRole('button', { name: /stage 2/i }))
    expect(rowNames()).toEqual(['정상S2', '정상S4', '정상S1', '신규B', '신규C'])
    await waitFor(() => expect(publishVisibleCount).toHaveBeenLastCalledWith(5))
  })
})
