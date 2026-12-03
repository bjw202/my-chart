// AC-S30-012 (REQ-S30-014·015) — 종목 탐색기 토글이 조회·분포·근거 문구를 바꾼다(부모 배선).
// AC-S30-014 (REQ-S30-012·013) — 기본 상태(40주)는 이 SPEC 이전과 같이 조회한다.
// 부모 컨테이너(StockExplorer)를 실제 Provider 안에서 렌더해 배선을 단언한다 —
// 자식 단독 시험으로는 잡히지 않는 배선 결함(웨이브 3 전례)을 이 시험이 잡는다.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { StageOverviewResponse } from '../../../types/stage'
import { AnalysisParamsProvider, STAGE_MA_KEY } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'

vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(),
}))

const mockNavigate = vi.fn()
const mockSetSectorScopeFollow = vi.fn()
let mockSelectedSector: string | null = null
let mockSectorScopeFollow = true

vi.mock('../../../contexts/TabContext', () => ({
  useTab: () => ({ activeTab: 'stock-explorer', setActiveTab: vi.fn() }),
  useNavIntent: () => ({ intent: null, navigate: mockNavigate }),
}))
vi.mock('../../../contexts/SelectionContext', () => ({
  useSelection: () => ({
    selectedSector: mockSelectedSector,
    sectorScopeFollow: mockSectorScopeFollow,
    setSectorScopeFollow: mockSetSectorScopeFollow,
  }),
}))

import { fetchStageOverview } from '../../../api/stage'
import { StockExplorer } from '../StockExplorer'

const SE = () => (
  <AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>
)

function basisData(stageMa: 30 | 40): StageOverviewResponse {
  return {
    // 인자에 따라 S2 개수가 갈린다 — 토글이 분포를 실제로 바꿨음을 이 값으로 단언.
    distribution: {
      stage1: 10, stage2: stageMa === 30 ? 777 : 85, stage3: 5, stage4: 5,
      unclassified_count: 1, total: stageMa === 30 ? 798 : 106,
    },
    by_sector: [],
    stage2_candidates: [],
    all_stocks: [
      {
        code: '005930', name: '삼성전자', market: 'KOSPI', sector_major: 'IT',
        sector_minor: '반도체', stage: 2, stage_detail: 'Stage 2 Strong',
        rs_12m: 75.5, chg_1m: 3.2, volume_ratio: 1.5, close: 75000,
        sma50: 72000, sma200: stageMa === 30 ? 68000 : 69000,
        stage_basis: {
          close: { value: 75000, reason: null },
          sma10: { value: 72000, reason: null },
          sma40: { value: 68000, reason: null },
          sma40_slope_pct: { value: 2.5, reason: null },
          dist_from_sma10_pct: { value: 4.1, reason: null },
          dist_from_sma40_pct: { value: 10.3, reason: null },
          ma_weeks: stageMa,
        },
      },
    ],
  }
}

describe('AC-S30-014 — 기본 상태(40주)는 이 SPEC 이전과 같이 조회한다', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(basisData(40))
  })
  afterEach(() => {
    window.localStorage.clear()
  })

  it('첫 호출이자 유일한 호출이 fetchStageOverview(undefined, 40)이고 1회다', async () => {
    render(SE())
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenCalledTimes(1)
    })
    expect(fetchStageOverview).toHaveBeenNthCalledWith(1, 'major', 40)
  })
})

describe('AC-S30-012 — 토글이 조회·분포·근거 문구를 바꾼다(부모 배선)', () => {
  beforeEach(() => {
    window.localStorage.clear()
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockImplementation(
      (_groupBy: unknown, stageMa: unknown) =>
        Promise.resolve(basisData(stageMa === 30 ? 30 : 40)) as Promise<StageOverviewResponse>,
    )
  })
  afterEach(() => {
    window.localStorage.clear()
  })

  it('토글 "30주" 클릭 → fetchStageOverview(undefined, 30) 재호출·분포 S2 교체·30주선 라벨', async () => {
    const user = userEvent.setup()
    render(SE())
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(1, 'major', 40)
    })
    // 기존 분포 S2 = 85 (40주)
    expect(screen.getByText('S2 85')).toBeInTheDocument()

    const toggle30 = screen.getByTestId('stage-ma-toggle-30')
    await user.click(toggle30)

    // 재조회 — 30주 인자로.
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(2, 'major', 30)
    })
    // 분포 막대의 S2 개수가 30주 응답 값(777)으로 바뀐다.
    await waitFor(() => {
      expect(screen.getByText('S2 777')).toBeInTheDocument()
    })
    // 토글 상태 라벨에 30주선이 보인다(REQ-S30-015).
    expect(screen.getByTestId('stage-ma-basis-label').textContent).toContain('30주선')
    // localStorage 에 저장된다.
    expect(window.localStorage.getItem(STAGE_MA_KEY)).toBe('30')
  })

  it('30주에서 "40주"로 다시 전환하면 40으로 재호출·라벨이 40주선이 된다', async () => {
    // 같은 DataLoadProvider 내에서 40주 재전환은 TTL 캐시(AC-SUX-034) 적중으로
    // 재조회 없이 반영될 수 있어, 이 단언은 새 마운트(30주 저장값)에서 한다.
    const user = userEvent.setup()
    window.localStorage.setItem(STAGE_MA_KEY, '30')
    render(SE())
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(1, 'major', 30)
    })
    await user.click(screen.getByTestId('stage-ma-toggle-40'))
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(2, 'major', 40)
    })
    expect(screen.getByTestId('stage-ma-basis-label').textContent).toContain('40주선')
    expect(window.localStorage.getItem(STAGE_MA_KEY)).toBe('40')
  })

  it('종목 근거 문구(stageCellTitle)는 ma_weeks=30 응답에서 "30주선"을 쓴다', async () => {
    const user = userEvent.setup()
    render(SE())
    await waitFor(() => {
      expect(screen.getByText('S2 85')).toBeInTheDocument()
    })
    // 40주(ma_weeks=40) 근거 문구
    const cell40 = screen.getByTitle(/40주선/)
    expect(cell40.getAttribute('title')).toContain('40주선')

    await user.click(screen.getByTestId('stage-ma-toggle-30'))
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenNthCalledWith(2, 'major', 30)
    })
    // 30주(ma_weeks=30) 근거 문구로 바뀐다.
    await waitFor(() => {
      expect(screen.getByTitle(/30주선 68000/)).toBeInTheDocument()
    })
    const cell30 = screen.getByTitle(/30주선 68000/)
    expect(cell30.getAttribute('title')).toContain('30주선')
  })

  it('localStorage에 저장값 30이 있으면 첫 호출부터 30이다', async () => {
    window.localStorage.setItem(STAGE_MA_KEY, '30')
    render(SE())
    await waitFor(() => {
      expect(fetchStageOverview).toHaveBeenCalledTimes(1)
    })
    expect(fetchStageOverview).toHaveBeenNthCalledWith(1, 'major', 30)
    // 40으로 먼저 호출하지 않는다.
    expect(fetchStageOverview).not.toHaveBeenCalledWith('major', 40)
  })
})
