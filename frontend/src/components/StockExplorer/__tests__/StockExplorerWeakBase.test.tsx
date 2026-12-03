// SPEC-WEAK-BASE-LISTS-001 — 부모 컨테이너 렌더 시험 (AC-WBL-010·011·012·013·014).
// 자식(StockTable·WeakBaseListBar) 단위 시험만으로는 부모 배선 누락을 잡지 못한다
// (웨이브 3 전례 — pbg_thresholds 미전달). 그래서 StockExplorer 를 렌더한다.
// fetchStageOverview 만 모의한다 — 새 API 함수 없음(plan §A.3).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { StageOverviewResponse, Stage2Candidate, WeakBase } from '../../../types/stage'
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
// 푸터 종목 수 계약(AC-WBL-010) — 부모가 publish 하는 수가 표 행 수와 같은지 spy 로 관찰.
const publishVisibleCount = vi.fn()
vi.mock('../../../contexts/ScreenContext', () => ({
  usePublishVisibleCount: () => publishVisibleCount,
}))

import { fetchStageOverview } from '../../../api/stage'
import { StockExplorer } from '../StockExplorer'
import { WEAK_BASE_EXTRA_COLUMN_KEYS } from '../stockTableColumns'
import { COLLAPSE_ORDER, hiddenColumnKeys } from '../stockTableColumns'

function wb(
  collapsed: boolean | null, base: boolean | null, extra: Partial<WeakBase> = {},
): WeakBase {
  return {
    collapsed_leader: { value: collapsed, reason: null },
    base_candidate: { value: base, reason: null },
    rs_12m_13w_ago: { value: null, reason: 'missing_rs_13w' },
    drawdown_52w_pct: { value: null, reason: 'missing_drawdown' },
    box_width_13w_pct: { value: null, reason: 'missing_box_width' },
    rs_3m_change: { value: null, reason: 'missing_rs_3m_change' },
    ...extra,
  }
}

function makeStock(
  code: string, name: string, overrides: Partial<Stage2Candidate> = {},
): Stage2Candidate {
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
    close: 100,
    sma50: 90,
    sma200: 80,
    ...overrides,
  } as Stage2Candidate
}

// 4종목 — W1 무너진 true, B1 베이스 true, NN 판정 null(결측), X 둘 다 false.
const THRESHOLDS = {
  rs_12m_strong_min: 85,
  rs_12m_weak_max: 60,
  drawdown_max_pct: -20,
  box_width_max_pct: 30,
  rs_3m_change_min: 5,
  sector_dir_flat_band: 1,
  leader_floor: 50,
  base_tv_floor: 10,  // t45 — 베이스 후보 5일 평균 거래대금 하한
}

function makeData(overrides: Partial<StageOverviewResponse> = {}): StageOverviewResponse {
  return {
    distribution: { stage1: 0, stage2: 5, stage3: 0, stage4: 0, total: 5 },
    by_sector: [{ sector: 'P', stage1: 0, stage2: 5, stage3: 0, stage4: 0 }],
    stage2_candidates: [],
    all_stocks: [
      makeStock('000001', '무너진종목', {
        weak_base: wb(true, false, {
          rs_12m_13w_ago: { value: 90, reason: null },
          drawdown_52w_pct: { value: -25.0, reason: null },
        }),
      }),
      // 무너진 판정은 true지만 낙폭 근거가 결측인 종목 — 결측 칸("—" + 사유 title) 관찰용.
      makeStock('000005', '근거결측종목', {
        weak_base: wb(true, null, {
          rs_12m_13w_ago: { value: 88, reason: null },
          drawdown_52w_pct: { value: null, reason: 'missing_drawdown' },
        }),
      }),
      makeStock('000002', '베이스종목', {
        stage: 3, stage_detail: 'Stage 3',
        weak_base: wb(false, true, {
          drawdown_52w_pct: { value: -22.0, reason: null },
          box_width_13w_pct: { value: 25.0, reason: null },
          rs_3m_change: { value: 6.0, reason: null },
        }),
        weekly30: {
          sma30: { value: 100, reason: null },
          position: { value: 'above', reason: null },
          dist_from_sma30_pct: { value: 2.0, reason: null },
          sma30_slope_4w_pct: { value: 1.2, reason: null },
          slope_state: { value: 'flat', reason: null },
        },
      }),
      makeStock('000003', '결측종목', {
        weak_base: wb(null, null),  // 판정 null — 목록에서 제외된다(AC-WBL-010)
      }),
      makeStock('000004', '미달종목', {
        weak_base: wb(false, false),
      }),
    ],
    weak_base_thresholds: { ...THRESHOLDS },
    ...overrides,
  } as StageOverviewResponse
}

const rowNames = (): string[] =>
  (screen.getByTestId('stock-table').querySelectorAll('tbody tr .stock-name'))
    ? Array.from(screen.getByTestId('stock-table').querySelectorAll('tbody tr .stock-name'))
        .map(el => el.textContent ?? '')
    : []

describe('StockExplorer — 약세·베이스 목록 칩 배선 (부모 렌더)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(fetchStageOverview).mockResolvedValue(makeData())
  })

  // AC-WBL-010 — 칩 → 표 행 → 푸터(게시 수)가 같은 술어를 통과한 같은 집합.
  it('무너진 칩 클릭 시 value===true 종목만 남고 판정 null 종목은 제외된다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    expect(rowNames()).toHaveLength(5)

    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(rowNames()).toEqual(['무너진종목', '근거결측종목'])  // 판정 null·false 제외
    await waitFor(() => expect(publishVisibleCount).toHaveBeenCalledWith(2))
    expect(publishVisibleCount).toHaveBeenLastCalledWith(rowNames().length)
  })

  it('칩을 끄면 원래 행 수로 돌아온다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(rowNames()).toHaveLength(2)
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))  // 토글 해제
    expect(rowNames()).toHaveLength(5)
  })

  // AC-WBL-011 — 기존 필터(Stage)와 목록 칩의 교집합 + 빈 상태가 막은 조건을 이름으로.
  it('Stage 필터와 목록 칩을 겹치면 교집합만 남는다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    // Stage 2 세그먼트 클릭
    await user.click(screen.getByRole('button', { name: /Stage 2/i }))
    expect(rowNames()).toHaveLength(4)  // stage 2 = 무너진·근거결측·결측·미달 (베이스종목은 stage 3)
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(rowNames()).toEqual(['무너진종목', '근거결측종목'])  // 교집합
  })

  it('빈 결과면 빈 상태 문구가 막은 조건(Stage·목록 칩)을 이름으로 보인다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    // Stage 1 세그먼트 + 무너진 칩 — 교집합이 빈다
    await user.click(screen.getByRole('button', { name: /Stage 1/i }))
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(rowNames()).toHaveLength(0)
    const labels = screen.getAllByTestId('empty-state-filter-label').map(e => e.textContent)
    expect(labels).toContain('Stage 1')
    expect(labels).toContain('무너진 옛 주도주')
  })

  // AC-WBL-012 — 목록별 새 근거 열. 무너진 2개·베이스 4개, 기존 열 재사용.
  it('무너진 목록은 RS 13주 전·낙폭 열을 더한다(기존 열은 그대로)', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    const headersBefore = () =>
      Array.from(screen.getByTestId('stock-table').querySelectorAll('thead th'))
        .map(th => th.getAttribute('data-col-key'))
    expect(headersBefore()).not.toContain('wb_rs_12m_13w_ago')

    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    const keys = headersBefore()
    expect(keys).toContain('wb_rs_12m_13w_ago')  // RS 13주 전
    expect(keys).toContain('wb_drawdown')        // 낙폭
    expect(keys).not.toContain('wb_slope')       // 베이스 전용 열은 없다
    expect(keys).toContain('rs_12m')             // 기존 RS 열 재사용
    expect(keys).toContain('avg_tv_5d')          // 기존 5일대금 열 재사용
    expect(keys).toContain('stage')              // 기존 Stage 열 재사용
    // 기존 열 뒤에 새 열이 온다 — 마지막 데이터 열(상승/하락 대금비) 다음, Check 앞.
    const idx = (k: string) => keys.indexOf(k)
    expect(idx('wb_rs_12m_13w_ago')).toBeGreaterThan(idx('ud_tv_ratio'))

    // 근거값: 무너진종목의 RS 13주 전 90, 낙폭 −25.0%
    const row = screen.getByText('무너진종목').closest('tr') as HTMLTableRowElement
    const cells = Array.from(row.querySelectorAll('td'))
    const byKey = (k: string) => cells.find(td => td.getAttribute('data-col-key') === k)
    expect(byKey('wb_rs_12m_13w_ago')?.textContent).toContain('90')
    expect(byKey('wb_drawdown')?.textContent).toContain('-25.0%')
  })

  it('베이스 목록은 30주선 기울기·박스 폭·RS3M 변화·낙폭 열을 더한다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    await user.click(screen.getByTestId('weak-base-chip-base'))
    expect(rowNames()).toEqual(['베이스종목'])
    const keys = Array.from(screen.getByTestId('stock-table').querySelectorAll('thead th'))
      .map(th => th.getAttribute('data-col-key'))
    expect(keys).toContain('wb_slope')
    expect(keys).toContain('wb_box_width')
    expect(keys).toContain('wb_rs_3m_change')
    expect(keys).toContain('wb_drawdown')
    expect(keys).not.toContain('wb_rs_12m_13w_ago')

    const row = screen.getByText('베이스종목').closest('tr') as HTMLTableRowElement
    const byKey = (k: string) =>
      Array.from(row.querySelectorAll('td')).find(td => td.getAttribute('data-col-key') === k)
    expect(byKey('wb_slope')?.textContent).toContain('1.20%')  // sma30_slope_4w_pct 값
    expect(byKey('wb_slope')?.textContent).toContain('평평')   // slope_state 라벨
    expect(byKey('wb_box_width')?.textContent).toContain('25.0%')
    expect(byKey('wb_rs_3m_change')?.textContent).toContain('+6.0')
  })

  it('결측 근거값 칸은 —이고 title에 이유 코드 설명이 있다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    // 근거결측종목 — 무너진 판정은 true지만 낙폭 근거가 결측이다.
    const row = screen.getByText('근거결측종목').closest('tr') as HTMLTableRowElement
    const byKey = (k: string) =>
      Array.from(row.querySelectorAll('td')).find(td => td.getAttribute('data-col-key') === k)
    const missing = byKey('wb_drawdown')
    expect(missing?.textContent).toBe('—')
    // 사유 title 은 칸 안 span 에 걸린다(결측 표기 —/값 표기 span 과 같은 요소).
    expect(missing?.querySelector('span')?.getAttribute('title')).toContain('52주 고점')
    // 값이 있는 종목의 같은 열은 값으로 나온다.
    const ok = (screen.getByText('무너진종목').closest('tr') as HTMLTableRowElement)
    const okDd = Array.from(ok.querySelectorAll('td'))
      .find(td => td.getAttribute('data-col-key') === 'wb_drawdown')
    expect(okDd?.textContent).toContain('-25.0%')
  })

  it('칩이 꺼지면 열은 기존 구성 그대로다', async () => {
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    const headers = () =>
      Array.from(screen.getByTestId('stock-table').querySelectorAll('thead th'))
        .map(th => th.getAttribute('data-col-key'))
    const before = headers()
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    await user.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(headers()).toEqual(before)
  })

  // AC-WBL-013 — 임계값은 응답 메타에서만 온다(−25로 바꾸면 표시가 따라 간다).
  it('weak_base_thresholds를 −25로 바꾸면 칩 설명·낙폭 열 툴팁이 따라 간다', async () => {
    vi.mocked(fetchStageOverview).mockResolvedValue(makeData({
      weak_base_thresholds: { ...THRESHOLDS, drawdown_max_pct: -25 },
    }))
    const user = userEvent.setup()
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    expect(screen.getByTestId('weak-base-chip-base').getAttribute('title')).toContain('-25')
    await user.click(screen.getByTestId('weak-base-chip-base'))
    const th = screen.getByTestId('stock-table').querySelector('[data-col-key="wb_drawdown"]')
    expect(th?.getAttribute('title')).toContain('-25')
  })

  // t45 — 베이스 칩 설명도 대금 하한을 메타(base_tv_floor)에서만 안다.
  it('베이스 칩 설명은 메타의 base_tv_floor로 대금 하한을 보인다(t45)', async () => {
    vi.mocked(fetchStageOverview).mockResolvedValue(makeData({
      weak_base_thresholds: { ...THRESHOLDS, base_tv_floor: 12 },
    }))
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    const title = screen.getByTestId('weak-base-chip-base').getAttribute('title') ?? ''
    expect(title).toContain('5일 평균 거래대금 ≥ 12억')
  })

  // t45 — 이전 응답(키 없음)에서는 대금 조건을 붙이지 않는다(undefined 노출 금지).
  it('base_tv_floor가 없는 메타면 베이스 칩 설명에 대금 조건을 붙이지 않는다(t45)', async () => {
    const rest: Record<string, number> = { ...THRESHOLDS }
    delete rest.base_tv_floor
    vi.mocked(fetchStageOverview).mockResolvedValue(makeData({
      weak_base_thresholds: rest,
    }))
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    const title = screen.getByTestId('weak-base-chip-base').getAttribute('title') ?? ''
    expect(title).not.toContain('거래대금')
    expect(title).not.toContain('undefined')
  })

  // 예외 행 7(acceptance §2.3) — 메타가 없는 응답에서 칩 바가 안전하게 숨는다.
  it('weak_base_thresholds가 없는 응답이면 칩 바를 렌더하지 않는다', async () => {
    vi.mocked(fetchStageOverview).mockResolvedValue(makeData({ weak_base_thresholds: null }))
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    expect(screen.queryByTestId('weak-base-list-bar')).not.toBeInTheDocument()
    expect(screen.queryByTestId('weak-base-chip-collapsed')).not.toBeInTheDocument()
    expect(rowNames()).toHaveLength(5)
  })

  // AC-WBL-014(접기) — jsdom 레이아웃이 아니라 열 결정 함수에 접기 단계를 직접 준다.
  it('hiddenColumnKeys(n)에 새 근거 열 키는 하나도 나오지 않는다', () => {
    for (let n = 0; n <= 6; n++) {
      const hidden = hiddenColumnKeys(n)
      expect([...hidden]).toEqual([...COLLAPSE_ORDER.slice(0, n)])
      for (const key of WEAK_BASE_EXTRA_COLUMN_KEYS) {
        expect(hidden.has(key)).toBe(false)
      }
    }
  })

  // AC-WBL-016 — 칩을 하나도 켜지 않은 상태의 표·열·푸터는 이 SPEC 이전과 같다.
  it('칩을 켜지 않은 상태에서 표·푸터는 기존과 같다(기준선과 동일 렌더)', async () => {
    render(<AnalysisParamsProvider><DataLoadProvider><StockExplorer /></DataLoadProvider></AnalysisParamsProvider>)
    await waitFor(() => expect(screen.getByText('무너진종목')).toBeInTheDocument())
    expect(rowNames()).toHaveLength(5)
    await waitFor(() => expect(publishVisibleCount).toHaveBeenLastCalledWith(5))
    const keys = Array.from(screen.getByTestId('stock-table').querySelectorAll('thead th'))
      .map(th => th.getAttribute('data-col-key'))
    for (const key of WEAK_BASE_EXTRA_COLUMN_KEYS) {
      expect(keys).not.toContain(key)
    }
  })
})
