// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M3) — AC-SMG-017·019·013(도구줄)·AC-SMG-013(AppContent 전파) 시험.
// ChartGrid 부모 컨테이너를 실제로 렌더해 관측한다(웨이브 3 교훈 — 자식 단독 렌더는 인정하지 않는다).
// 되돌림 RED:
//   AC-017 → useEffect([groupBy]) 초기화 제거 / AC-019 → derive* 에 groupBy 미전달 /
//   AC-013(도구줄) → 토글의 onGroupByChange 호출 제거 / AC-013(전파) → AppContent handleGroupByChange 미배선.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { StockItem } from '../../../types/stock'
import type { SectorRankingResponse } from '../../../types/market'

// SPEC-STAGE-MA-001 (acceptance §2.3 예외 행) — 컴포넌트가 전역 stageMa 를 직접 읽게
// 되어 Provider 밖 렌더는 useAnalysisParams 모의로 대체한다(기본 40주).
vi.mock('../../../contexts/AnalysisParamsContext', () => ({
  useAnalysisParams: vi.fn(() => ({ stageMa: 40, setStageMa: vi.fn() })),
}))

vi.mock('../../../api/stage', () => ({
  fetchStageOverview: vi.fn(() => Promise.resolve({ all_stocks: [] })),
}))
vi.mock('../ChartCell', () => ({
  ChartCell: ({ stock, 'data-testid': testId }: { stock: StockItem; 'data-testid'?: string }) => (
    <div data-testid={testId ?? `chart-cell-${stock.code}`} data-code={stock.code} />
  ),
}))
vi.mock('../ChartPagination', () => ({
  ChartPagination: ({ currentPage, totalPages }: { currentPage: number; totalPages: number }) => (
    <div data-testid="chart-pagination">
      <span data-testid="current-page">{currentPage}</span>
      <span data-testid="total-pages">{totalPages}</span>
    </div>
  ),
}))
vi.mock('../StockSearchBox', () => ({
  StockSearchBox: vi.fn(() => <div data-testid="stock-search-box" />),
}))
// ChartGrid 이 소비하는 컨텍스트 — 공급자 없이 직접 렌더하는 이 파일 전용 목
// (AppContent 전파 시험은 components/__tests__/AppContent.groupBy.test.tsx 가 실물 공급자로 관측한다).
vi.mock('../../../contexts/TabContext', () => ({
  useTab: () => ({ activeTab: 'chart-grid', setActiveTab: vi.fn() }),
  useNavIntent: () => ({ intent: null, navigate: vi.fn() }),
}))
vi.mock('../../../contexts/NavigationContext', () => ({
  useNavigation: () => ({ selectedIndex: null }),
}))

import { fetchStageOverview } from '../../../api/stage'
import { ChartGrid } from '../ChartGrid'
import type { GroupLevel } from '../../../contexts/AnalysisParamsContext'

function row(code: string, major: string, minor: string): StockItem {
  return {
    code,
    name: `종목${code}`,
    market: 'KOSPI',
    market_cap: null,
    sector_major: major,
    sector_minor: minor,
    product: null,
    close: null,
    change_1d: null,
    rs_12m: null,
    ema10: null,
    ema20: null,
    sma50: null,
    sma100: null,
    sma200: null,
    stage: null,
  }
}

// 같은 대분류(조선)에 두 중분류 — 단위에 따라 칩·점프가 갈린다.
const ROWS: StockItem[] = [
  row('1', '조선', '조선'),
  row('2', '조선', '조선'),
  row('3', '조선', '엔진'),
  row('4', '조선', '엔진'),
  row('5', '육상', '육상운송'),
]

const MAJOR_RANKING: SectorRankingResponse = {
  date: '2026-08-11',
  sectors: [
    { name: '조선', rank: 1, stock_count: 4, returns: { w1: 1, m1: 2, m3: 3 }, excess_returns: { w1: 0, m1: 0, m3: 0 }, rs_avg: 50, rs_top_pct: 20, nh_pct: 10, stage2_pct: 30, composite_score: 60, rank_change: 0, rs_med: 55 },
  ],
}

const MINOR_RANKING: SectorRankingResponse = {
  date: '2026-08-11',
  group_by: 'minor',
  sectors: [
    // 조선(중분류)만 랭킹에 있다 — 엔진(중분류)은 5개 미만 제외를 흉내낸다.
    { name: '조선', rank: 1, stock_count: 2, returns: { w1: 1, m1: 2, m3: 3 }, excess_returns: { w1: 0, m1: 0, m3: 0 }, rs_avg: 50, rs_top_pct: 20, nh_pct: 10, stage2_pct: 30, composite_score: 60, rank_change: 0, rs_med: 60 },
  ],
}

// useChartGrid 를 목킹해 한 쪽에 전부 보이게 한다(페이지 계산과 무관한 단언).
vi.mock('../../../hooks/useChartGrid', () => ({
  useChartGrid: vi.fn((stocks: StockItem[]) => ({
    currentPage: 0,
    gridSize: 4,
    totalPages: Math.max(1, Math.ceil(stocks.length / 4)),
    visibleStocks: stocks.slice(0, 4),
    goToPage: vi.fn(),
    toggleGridSize: vi.fn(),
  })),
}))

function renderGrid(opts: {
  ranking?: SectorRankingResponse | null
  groupBy?: GroupLevel
  onGroupByChange?: (g: GroupLevel) => void
} = {}): void {
  render(
    <ChartGrid
      filterResults={ROWS}
      onSelectStock={vi.fn()}
      sectorRanking={'ranking' in opts ? opts.ranking : MAJOR_RANKING}
      groupBy={opts.groupBy}
      onGroupByChange={opts.onGroupByChange}
    />,
  )
}

describe('AC-SMG-019 — Chart Grid 중분류 띠·점프·비교', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('groupBy=minor 에서 띠 칩·점프 드롭다운이 중분류 키다', async () => {
    renderGrid({ ranking: MINOR_RANKING, groupBy: 'minor' })
    // 이 쪽(0페이지·4칸) 칩은 중분류(조선·엔진) — 대분류 단위 칩 배치가 아니다.
    // (5번째 종목의 육상운송은 2페이지 종목이라 이 쪽 칩에 없다 — 점프 옵션에는 있다.)
    expect(screen.getByTestId('sector-strip-chip-조선')).toBeInTheDocument()
    expect(screen.getByTestId('sector-strip-chip-엔진')).toBeInTheDocument()
    expect(screen.queryByTestId('sector-strip-chip-육상운송')).toBeNull()
    // 점프 옵션은 목록 전체 기준 — 중분류 3개가 모두 나온다.
    expect(screen.getByRole('option', { name: '엔진 (2)' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '조선 (2)' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '육상운송 (1)' })).toBeInTheDocument()
  })

  it('랭킹에 없는 중분류(제외) 칩은 "—"에 툴팁 "구성종목 5개 미만"을 보인다', async () => {
    // 엔진(중분류)이 이 쪽에 오게 같은 페이지 배치를 쓴다 — MINOR_RANKING 에 엔진이
    // 없어(5개 미만 제외 흉내) "—"과 사유 툴팁을 본다.
    renderGrid({ ranking: MINOR_RANKING, groupBy: 'minor' })
    const chip = screen.getByTestId('sector-strip-chip-엔진')
    const rankMetric = within(chip).getByTestId('sector-metric-rank')
    expect(rankMetric.textContent).toContain('—')
    expect(rankMetric.getAttribute('title')).toBe('구성종목 5개 미만')
    // 랭킹에 있는 중분류(조선)는 값을 조인해 보인다.
    const okChip = screen.getByTestId('sector-strip-chip-조선')
    expect(within(okChip).getByTestId('sector-metric-rank').textContent).toContain('1')
  })

  it('major(기본)에서는 기존 문구·대분류 키를 유지한다(t43 보존 — REQ-SMG-017)', () => {
    renderGrid({ ranking: MAJOR_RANKING, groupBy: 'major' })
    // 이 쪽 칩은 대분류 조선 하나(엔진·육상운송은 대분류 키에서 조선에 합쳐진다).
    expect(screen.getByTestId('sector-strip-chip-조선')).toBeInTheDocument()
    expect(screen.queryByTestId('sector-strip-chip-엔진')).toBeNull()
    // 랭킹에 있는 조선은 값을 조인한다(기존 문구 경로는 AC-019 단독 시험(sectorStrip)에 있다).
    expect(within(screen.getByTestId('sector-strip-chip-조선')).getByTestId('sector-metric-rank').textContent).toContain('1')
  })
})

describe('AC-SMG-017 — 단위 전환 시 점프 기억 초기화', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('jumpedSector 를 만든 뒤 groupBy 를 바꾸면 기억과 페이지 ref 가 지워진다', async () => {
    const user = userEvent.setup()
    const { rerender } = render(
      <ChartGrid
        filterResults={ROWS}
        onSelectStock={vi.fn()}
        sectorRanking={MAJOR_RANKING}
        groupBy="major"
        onGroupByChange={vi.fn()}
      />,
    )
    // 점프로 기억을 만든다 — 대분류 '조선' 칩이 이 쪽에 있어 focus 강조를 관측할 수 있다.
    await user.selectOptions(screen.getByTestId('sector-jump-select'), '조선')
    expect(screen.getByTestId('sector-strip-chip-조선').className).toContain('focus')

    // 단위 전환 — rerender 로 같은 인스턴스에 groupBy prop 을 바꿔 넣는다.
    // 중분류 단위에도 같은 이름 '조선' 이 있다(7개 동명 — REQ-SMG-014의 핵심 사례).
    // 기억이 지워지지 않으면 대분류 기억이 중분류 조선 칩을 잘못 강조한다.
    rerender(
      <ChartGrid
        filterResults={ROWS}
        onSelectStock={vi.fn()}
        sectorRanking={MINOR_RANKING}
        groupBy="minor"
        onGroupByChange={vi.fn()}
      />,
    )
    await waitFor(() => {
      expect(screen.getByTestId('sector-strip-chip-조선').className).not.toContain('focus')
    })
  })
})

describe('AC-SMG-013(도구줄) — Chart Grid 도구줄 토글이 같은 전역 상태를 바꾼다', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('도구줄 토글이 onGroupByChange 로 단위를 올린다(props 전용 — 컨텍스트 훅 없음)', async () => {
    const user = userEvent.setup()
    const onGroupByChange = vi.fn()
    renderGrid({ onGroupByChange })
    expect(screen.getByTestId('chart-grid-group-toggle-major').className).toContain('active')
    await user.click(screen.getByTestId('chart-grid-group-toggle-minor'))
    expect(onGroupByChange).toHaveBeenCalledWith('minor')
  })

  it('조회 effect 가 groupBy 에 따라 stage overview 를 다시 호출한다(minor에만 group_by 쿼리)', async () => {
    const { rerender } = render(
      <ChartGrid filterResults={ROWS} onSelectStock={vi.fn()} groupBy="major" />,
    )
    await waitFor(() => expect(fetchStageOverview).toHaveBeenCalled())
    expect(fetchStageOverview).toHaveBeenLastCalledWith(undefined, 40)
    rerender(<ChartGrid filterResults={ROWS} onSelectStock={vi.fn()} groupBy="minor" />)
    await waitFor(() => expect(fetchStageOverview).toHaveBeenLastCalledWith('minor', 40))
  })
})
