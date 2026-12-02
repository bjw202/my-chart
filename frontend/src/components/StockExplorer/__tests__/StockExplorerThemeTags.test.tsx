// SPEC-THEME-TAGS-001 컨테이너 렌더 시험 — AC-TTG-010·011·012·013의 판정(acceptance.md §A-4).
// 웨이브 3 전례(StockExplorer가 pbg_thresholds를 StockTable에 넘기지 않은 결함)처럼
// 배선 누락은 자식 단위 시험이 잡지 못하므로, 값을 실제로 넘기는 컨테이너를 그린다.
// 대역으로 바꾸는 것은 API 모듈(api/stage, api/themes)과 컨텍스트(TabContext, SelectionContext)뿐이다.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, within, act, fireEvent, waitFor } from '@testing-library/react'
import type { StageOverviewResponse, Stage2Candidate } from '../../../types/stage'
import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'

vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(),
}))
vi.mock('../../../api/themes', () => ({
  fetchStockThemeTags: vi.fn(),
  startStockThemeTagsCollect: vi.fn(),
  fetchStockThemeTagsStatus: vi.fn(),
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
import {
  fetchStockThemeTags,
  startStockThemeTagsCollect,
  fetchStockThemeTagsStatus,
} from '../../../api/themes'
import { StockExplorer } from '../StockExplorer'
import { STATUS_POLL_MS } from '../useThemeTags'

function makeStock(code: string, name: string): Stage2Candidate {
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
    overheat: null,
  } as unknown as Stage2Candidate
}

const stageData: StageOverviewResponse = {
  distribution: { stage1: 0, stage2: 2, stage3: 0, stage4: 0, total: 2 },
  by_sector: [{ sector: 'P', stage1: 0, stage2: 2, stage3: 0, stage4: 0 }],
  stage2_candidates: [],
  all_stocks: [makeStock('005930', '삼성전자'), makeStock('311690', '에프비테크')],
}

const DONE_STATUS = {
  state: 'done' as const,
  started_at: '2026-12-02T15:00:00',
  finished_at: '2026-12-02T15:30:00',
  themes_read: 265,
  link_count: 3,
  error_count: 0,
  failure_reason: null,
}

const IDLE_STATUS = {
  state: 'idle' as const,
  started_at: null,
  finished_at: null,
  themes_read: 0,
  link_count: 0,
  error_count: 0,
  failure_reason: null,
}

function mockTagsResponse(
  tags: Record<string, { theme_id: number; theme_name: string; members: number }[]>,
  completedAt: string | null = '2026-12-02T15:30:00',
) {
  vi.mocked(fetchStockThemeTags).mockResolvedValue({
    status: DONE_STATUS,
    completed_at: completedAt,
    tags,
  })
}

async function renderExplorer() {
  render(
    <AnalysisParamsProvider>
      <DataLoadProvider>
        <StockExplorer />
      </DataLoadProvider>
    </AnalysisParamsProvider>,
  )
  await waitFor(() => expect(screen.getByText('에프비테크')).toBeInTheDocument())
}

function rowOf(name: string): HTMLElement {
  return screen.getByText(name).closest('tr') as HTMLTableRowElement
}

describe('StockExplorer — 종목→테마 태그 컨테이너 배선 (AC-TTG-010)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData)
    vi.mocked(fetchStockThemeTagsStatus).mockResolvedValue({ status: DONE_STATUS })
  })

  it('311690 행에 나테마·가테마가 순서대로 보이고 +1이 보인다(다테마는 본문에 없다)', async () => {
    // members: 가30·나12·다90 — 소속 종목 수 오름차순으로 나테마, 가테마만 보인다
    mockTagsResponse({
      '311690': [
        { theme_id: 178, theme_name: '가테마', members: 30 },
        { theme_id: 200, theme_name: '나테마', members: 12 },
        { theme_id: 301, theme_name: '다테마', members: 90 },
      ],
    })
    await renderExplorer()

    const row = rowOf('에프비테크')
    const tagsEl = within(row).getByTestId('stock-theme-tags')
    const tagTexts = Array.from(tagsEl.querySelectorAll('.stock-theme-tag')).map((e) => e.textContent)
    expect(tagTexts).toEqual(['나테마', '가테마'])
    expect(within(row).getByText('+1')).toBeInTheDocument()
    // 다테마는 툴팁(title)에만 있고 행 본문에는 없다
    expect(within(row).queryByText('다테마')).toBeNull()

    // 005930 행의 태그 자리는 결측 표기다(저장은 있으나 연결 없음)
    const otherRow = rowOf('삼성전자')
    const missing = within(otherRow).getByTestId('stock-theme-tags')
    expect(missing.textContent).toBe('–')
    expect(missing.getAttribute('title')).toContain('속한 테마')
  })

  it('전달 줄을 지우면 태그가 사라진다 — 컨테이너 배선 대조 [대조]', async () => {
    // 대조: StockExplorer.tsx의 themeTags={themeTags} 전달 줄만 지우면
    // StockTable이 태그 자리를 아예 그리지 않아 아래 단언이 모두 RED다(plan.md §6.2).
    mockTagsResponse({
      '311690': [{ theme_id: 178, theme_name: '가테마', members: 30 }],
    })
    await renderExplorer()

    const row = rowOf('에프비테크')
    expect(within(row).getByTestId('stock-theme-tags').textContent).toContain('가테마')
    const otherRow = rowOf('삼성전자')
    expect(within(otherRow).getByTestId('stock-theme-tags').textContent).toBe('–')
  })
})

describe('StockExplorer — 개수·순서·생략 표기·툴팁 (AC-TTG-011)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData)
    vi.mocked(fetchStockThemeTagsStatus).mockResolvedValue({ status: DONE_STATUS })
  })

  it('소속 종목 수 오름차순 2개, 같으면 이름순, 나머지 +2, 툴팁에 전체 목록과 수집 시각', async () => {
    mockTagsResponse({
      '311690': [
        { theme_id: 1, theme_name: '가테마D', members: 145 },
        { theme_id: 2, theme_name: 'B테마', members: 18 },
        { theme_id: 3, theme_name: '가테마C', members: 40 },
        { theme_id: 4, theme_name: 'A테마', members: 18 },
      ],
    })
    await renderExplorer()

    const row = rowOf('에프비테크')
    const tagsEl = within(row).getByTestId('stock-theme-tags')
    const tagTexts = Array.from(tagsEl.querySelectorAll('.stock-theme-tag')).map((e) => e.textContent)
    expect(tagTexts).toEqual(['A테마', 'B테마'])
    expect(within(row).getByText('+2')).toBeInTheDocument()
    const title = tagsEl.getAttribute('title') ?? ''
    for (const name of ['가테마D', 'B테마', '가테마C', 'A테마']) {
      expect(title).toContain(name)
    }
    expect(title).toContain('2026-12-02T15:30:00')
  })
})

describe('StockExplorer — 결측의 세 경우와 조회 실패 격리 (AC-TTG-012)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData)
    vi.mocked(fetchStockThemeTagsStatus).mockResolvedValue({ status: DONE_STATUS })
  })

  it('(가) 저장이 없으면 수집 전 결측이다', async () => {
    mockTagsResponse({}, null)
    await renderExplorer()

    for (const name of ['삼성전자', '에프비테크']) {
      const missing = within(rowOf(name)).getByTestId('stock-theme-tags')
      expect(missing.textContent).toBe('–')
      expect(missing.getAttribute('title')).toContain('수집하기 전')
    }
  })

  it('(나) 저장은 있으나 연결이 없으면 속한 테마 없음 결측이다', async () => {
    mockTagsResponse({
      '005930': [{ theme_id: 178, theme_name: '가테마', members: 30 }],
    })
    await renderExplorer()

    const missing = within(rowOf('에프비테크')).getByTestId('stock-theme-tags')
    expect(missing.textContent).toBe('–')
    expect(missing.getAttribute('title')).toContain('속한 테마')
    // 저장이 있는 종목은 정상 표시다
    expect(within(rowOf('삼성전자')).getByTestId('stock-theme-tags').textContent).toContain('가테마')
  })

  it('(다) 태그 읽기 실패는 나머지 화면을 막지 않는다', async () => {
    vi.mocked(fetchStockThemeTags).mockRejectedValue(new Error('network down'))
    render(
      <AnalysisParamsProvider>
        <DataLoadProvider>
          <StockExplorer />
        </DataLoadProvider>
      </AnalysisParamsProvider>,
    )
    await waitFor(() => expect(screen.getByText('에프비테크')).toBeInTheDocument())
    await waitFor(() =>
      expect(within(rowOf('에프비테크')).getByTestId('stock-theme-tags').getAttribute('title')).toContain('불러오지 못했다'),
    )

    // 종목 이름·코드 등 나머지 칸과 수집 막대가 그려진다
    expect(screen.getByText('삼성전자')).toBeInTheDocument()
    expect(screen.getByText('005930')).toBeInTheDocument()
    expect(screen.getByTestId('theme-tags-collect-bar')).toBeInTheDocument()
    expect(screen.getByTestId('stock-table')).toBeInTheDocument()
  })
})

describe('StockExplorer — 버튼을 누를 때만 수집 (AC-TTG-013)', () => {
  const RUNNING_STATUS = { ...IDLE_STATUS, state: 'running' as const, started_at: '2026-12-02T16:00:00' }
  const NEW_DONE_STATUS = { ...DONE_STATUS, finished_at: '2026-12-02T16:40:00' }

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(stageData)
    mockTagsResponse({
      '311690': [{ theme_id: 178, theme_name: '가테마', members: 30 }],
    })
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  async function settle() {
    for (let i = 0; i < 5; i++) {
      await act(async () => {
        await Promise.resolve()
      })
    }
  }

  async function advancePolls(count: number) {
    for (let i = 0; i < count; i++) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(STATUS_POLL_MS)
      })
      await settle()
    }
  }

  it('(가)마운트 때 수집을 시작하지 않는다 (나)버튼으로 시작한다 (다)수집 중 버튼은 비활성 (라)완료 뒤 다시 읽고 조회가 멈춘다', async () => {
    vi.useFakeTimers()
    // 상태 조회 대역: 처음 두 번 running, 세 번째 done(새 완료 시각)
    let statusCalls = 0
    vi.mocked(fetchStockThemeTagsStatus).mockImplementation(async () => {
      statusCalls += 1
      const seq = [RUNNING_STATUS, RUNNING_STATUS, NEW_DONE_STATUS]
      return { status: seq[Math.min(statusCalls - 1, 2)] }
    })
    vi.mocked(startStockThemeTagsCollect).mockResolvedValue({ status: RUNNING_STATUS })
    // 태그 읽기 대역: 첫 읽기는 옛 완료 시각, 완료 뒤 다시 읽기는 새 완료 시각을 돌려준다
    let tagsCalls = 0
    const OLD_TAGS = {
      status: DONE_STATUS,
      completed_at: '2026-12-02T15:30:00',
      tags: { '311690': [{ theme_id: 178, theme_name: '가테마', members: 30 }] },
    }
    const NEW_TAGS = {
      status: NEW_DONE_STATUS,
      completed_at: '2026-12-02T16:40:00',
      tags: { '311690': [{ theme_id: 178, theme_name: '가테마', members: 30 }] },
    }
    vi.mocked(fetchStockThemeTags).mockImplementation(async () => {
      tagsCalls += 1
      return tagsCalls === 1 ? OLD_TAGS : NEW_TAGS
    })

    render(
      <AnalysisParamsProvider>
        <DataLoadProvider>
          <StockExplorer />
        </DataLoadProvider>
      </AnalysisParamsProvider>,
    )
    await settle()
    await settle()

    // (가) 마운트만으로는 수집 시작 호출 0회
    expect(startStockThemeTagsCollect).not.toHaveBeenCalled()
    expect(tagsCalls).toBe(1) // 태그 읽기는 1회

    // (나) 버튼을 누른다 — 시작 호출 1회, 진행 표시가 보인다
    fireEvent.click(screen.getByTestId('theme-tags-collect-btn'))
    await settle()
    expect(startStockThemeTagsCollect).toHaveBeenCalledTimes(1)
    expect(screen.getByTestId('theme-tags-collect-progress')).toBeInTheDocument()

    // (다) 수집 중 버튼은 비활성이고 시작 호출이 늘지 않는다
    const button = screen.getByTestId('theme-tags-collect-btn') as HTMLButtonElement
    expect(button.disabled).toBe(true)
    fireEvent.click(button)
    await settle()
    expect(startStockThemeTagsCollect).toHaveBeenCalledTimes(1)

    // (라) 상태가 done으로 바뀐다 — 새 완료 시각이 보이고 태그 읽기가 1회 늘며 조회가 멈춘다
    await advancePolls(3)
    expect(statusCalls).toBe(3)
    const timeEl = screen.getByTestId('theme-tags-collect-time')
    expect(timeEl.textContent).toContain('2026-12-02T16:40:00')
    expect(tagsCalls).toBe(2) // 완료 뒤 다시 읽기

    await advancePolls(5)
    expect(statusCalls).toBe(3) // 완료 뒤에는 상태 조회를 더 하지 않는다
    expect(tagsCalls).toBe(2)

    // R7 — 409 문구 변환이 어디에도 보이지 않는다
    expect(screen.queryByText('DB update already in progress')).toBeNull()
  })
})
