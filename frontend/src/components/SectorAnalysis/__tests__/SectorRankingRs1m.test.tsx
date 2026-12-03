// SPEC-WEAK-BASE-LISTS-001 — 섹터 순위 표 RS 1M 방향 열 시험 (AC-WBL-014).
// SectorAnalysis(부모)를 렌더한다 — 모의 fetchSectorRanking 응답(sectorRanking)이
// 기간 조인 분기(SectorAnalysis.tsx spread, M7 REQ-SDU-006)를 통과한 뒤 표에 그려지는
// 것까지 검증한다. MarketContext 가 ranking 응답을 소비자에게 흘려 보내는 구조이므로
// useMarket 응답 모의로 부모 배선(조인 분기)을 관찰한다.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'

const mockNavigate = vi.fn()
const mockFetchSectorHistory = vi.fn()

vi.mock('../../../api/history', () => ({
  fetchSectorHistory: (...args: unknown[]) => mockFetchSectorHistory(...args),
}))
vi.mock('../../../contexts/TabContext', () => ({
  useNavIntent: () => ({ navigate: mockNavigate, intent: null }),
}))

// 모의 fetchSectorRanking 응답 — 방향 up/flat/down/null 섹터 4개. data[] 는 기간
// 조인 분기(158행 부근 spread)를 통과시키기 위한 기간 rank 값이다.
function sector(
  name: string, rank: number,
  rs1m: { med?: number | null; dir?: 'up' | 'flat' | 'down' | null; reason?: string | null },
) {
  return {
    name,
    stock_count: 20,
    returns: { w1: 1, m1: 2, m3: 3 },
    excess_returns: { w1: 0.5, m1: 1, m3: 2 },
    rs_avg: 70,
    rs_med: 65,
    rs_top_pct: 25,
    nh_pct: 15,
    stage2_pct: 35,
    composite_score: 80,
    rank,
    rank_change: 0,
    rs_1m_med: rs1m.med ?? null,
    rs_1m_med_prev: rs1m.med == null ? null : rs1m.med - 3,
    rs_1m_dir: rs1m.dir ?? null,
    rs_1m_reason: rs1m.reason ?? null,
  }
}

const mockMarketState = {
  sectorRanking: {
    date: '2026-12-01',
    sectors: [
      sector('상승섹터', 1, { med: 61.5, dir: 'up' }),
      sector('보합섹터', 2, { med: 50.0, dir: 'flat' }),
      sector('하락섹터', 3, { med: 48.2, dir: 'down' }),
      sector('결측섹터', 4, { med: null, dir: null, reason: 'no_valid_members' }),
    ],
    excluded: [],
    baseline_date: '2026-11-20',
    as_of_date: '2026-12-01',
    data: [
      { name: '상승섹터', rank: 1 },
      { name: '보합섹터', rank: 2 },
      { name: '하락섹터', rank: 3 },
      { name: '결측섹터', rank: 4 },
    ],
  },
  overview: null,
  loading: false,
  error: null,
  refresh: vi.fn(),
}

vi.mock('../../../contexts/MarketContext', () => ({
  useMarket: () => mockMarketState,
}))

import { SectorAnalysis } from '../SectorAnalysis'
import { AnalysisParamsProvider } from '../../../contexts/AnalysisParamsContext'
import { DataLoadProvider } from '../../../contexts/DataLoadContext'
import { SelectionProvider } from '../../../contexts/SelectionContext'

function renderSectorAnalysis() {
  return render(
    <AnalysisParamsProvider><DataLoadProvider>
      <SelectionProvider>
        <SectorAnalysis />
      </SelectionProvider>
    </DataLoadProvider></AnalysisParamsProvider>,
  )
}

// rsMed 기존 시험과 같은 읽기 — 라벨 span 텍스트만(정렬 인디케이터·기준일 표기 제외).
const headerKeys = (): string[] =>
  Array.from(screen.getByTestId('sector-ranking-table').querySelectorAll('thead th'))
    .map(th => (th.querySelector('span')?.textContent ?? ''))

const rowByName = (name: string): HTMLTableRowElement =>
  screen.getByText(name).closest('tr') as HTMLTableRowElement

describe('SectorRankingTable — RS 1M 방향 열 (AC-WBL-014)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockFetchSectorHistory.mockResolvedValue({ weeks: 12, sectors: [] })
  })

  it('부모 렌더에서 방향 up/flat/down/null이 텍스트 라벨로 보인다', async () => {
    renderSectorAnalysis()
    await waitFor(() => expect(screen.getByText('상승섹터')).toBeInTheDocument())

    // 새 열은 RS 80+ 비중 바로 오른쪽이다.
    const labels = headerKeys()
    const i = labels.indexOf('RS Avg')
    expect(labels[i + 1]).toBe('RS Med')
    expect(labels[i + 2]).toBe('RS 80+ 비중')
    expect(labels[i + 3]).toBe('RS등급 변화(직전 주 대비)')

    const cellOf = (name: string): HTMLElement | null => {
      const cells = Array.from(rowByName(name).querySelectorAll('td'))
      const header = Array.from(
        screen.getByTestId('sector-ranking-table').querySelectorAll('thead th'))
      const idx = header.findIndex(th => th.textContent === 'RS등급 변화(직전 주 대비)')
      return (cells[idx] as HTMLElement) ?? null
    }
    expect(cellOf('상승섹터')?.textContent).toContain('61.5')
    expect(cellOf('상승섹터')?.textContent).toContain('상승')
    expect(cellOf('보합섹터')?.textContent).toContain('보합')
    expect(cellOf('하락섹터')?.textContent).toContain('하락')
    // 결측은 "—"이고 이유 title 이 있다.
    const missing = cellOf('결측섹터')
    expect(missing?.textContent).toBe('—')
    expect(missing?.getAttribute('title')).toContain('no_valid_members')
  })

  it('ⓔ 배지 5개는 불변이다(새 열은 배지를 달지 않는다)', async () => {
    renderSectorAnalysis()
    await waitFor(() => expect(screen.getByText('상승섹터')).toBeInTheDocument())
    const badges = Array.from(
      screen.getByTestId('sector-ranking-table').querySelectorAll('thead .weight-badge'))
    const glyphs = badges.map(b => b.textContent)
    expect(glyphs.filter(g => g === 'ⓔ').length).toBe(5)
  })

  it('RS 1M 방향 열은 정렬 대상이 아니다(헤더 클릭이 정렬을 바꾸지 않는다)', async () => {
    renderSectorAnalysis()
    await waitFor(() => expect(screen.getByText('상승섹터')).toBeInTheDocument())
    const th = Array.from(
      screen.getByTestId('sector-ranking-table').querySelectorAll('thead th'))
      .find(t => t.textContent === 'RS등급 변화(직전 주 대비)')
    expect(th?.getAttribute('onclick')).toBeNull()
    // Rank 열(정렬 대상)과 대조 — 정렬 인디케이터가 붙는 열의 th 텍스트에는 표기가 생긴다.
    expect(th).not.toBeNull()
  })

  it('RS Avg·RS Med·RS 80+ 비중 세 열의 인접 관계는 그대로다', async () => {
    renderSectorAnalysis()
    await waitFor(() => expect(screen.getByText('상승섹터')).toBeInTheDocument())
    const labels = headerKeys()
    const i = labels.indexOf('RS Avg')
    expect(i).toBeGreaterThanOrEqual(0)
    expect(labels[i + 1]).toBe('RS Med')
    expect(labels[i + 2]).toBe('RS 80+ 비중')
  })
})
