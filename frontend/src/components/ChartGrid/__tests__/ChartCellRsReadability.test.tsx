// SPEC-RS-READABILITY-001 (카드 t39): AC-RSRD-009~014와 016(3) — 차트 셀 화면 시험.
// 컨테이너 배선 규칙(acceptance §A.2): ChartCell을 실제 렌더하고 fetchChartData 모의가
// ChartResponse 타입 페이로드로 해결되게 한 뒤 효과를 단언한다(자식에 값 직접 주입 금지).
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ChartResponse, RsSummary } from '../../../types/chart'
import type { StockItem } from '../../../types/stock'

// 모의 차트 기록 저장소. vi.mock 팩토리가 참조하므로 vi.hoisted로 먼저 만든다.
const h = vi.hoisted(() => {
  return {
    charts: [] as Array<Record<string, any>>,
    // bareSeries=true면 setMarkers·createPriceLine이 없는 시리즈 모의를 만든다(AC-RSRD-014 a~c).
    bareSeries: false,
    makeSeries: (opts: unknown): Record<string, any> => {
      const series: Record<string, any> = {
        __options: opts,
        setData: vi.fn(),
        applyOptions: vi.fn(),
        setMarkers: vi.fn(),
        createPriceLine: vi.fn(),
        removePriceLine: vi.fn(),
      }
      if (h.bareSeries) {
        delete series.setMarkers
        delete series.createPriceLine
      }
      return series
    },
    fetchImpls: [] as Array<() => Promise<ChartResponse>>,
  }
})

vi.mock('lightweight-charts', () => ({
  createChart: vi.fn(() => {
    const bucket: Record<string, any> = {
      lines: [],
      candles: [],
      histograms: [],
      timeScale: {
        setVisibleRange: vi.fn(),
        fitContent: vi.fn(),
        applyOptions: vi.fn(),
      },
    }
    const chart = {
      addCandlestickSeries: vi.fn((opts: unknown) => {
        const s = h.makeSeries(opts)
        bucket.candles.push(s)
        return s
      }),
      addHistogramSeries: vi.fn((opts: unknown) => {
        const s = h.makeSeries(opts)
        bucket.histograms.push(s)
        return s
      }),
      addLineSeries: vi.fn((opts: unknown) => {
        const s = h.makeSeries(opts)
        bucket.lines.push(s)
        return s
      }),
      priceScale: vi.fn(() => ({ applyOptions: vi.fn() })),
      timeScale: vi.fn(() => bucket.timeScale),
      applyOptions: vi.fn(),
      remove: vi.fn(),
    }
    bucket.chart = chart
    h.charts.push(bucket)
    return chart
  }),
}))

vi.mock('../../../api/chart', () => ({
  fetchChartData: vi.fn(() => {
    const impl = h.fetchImpls.shift()
    if (!impl) return new Promise(() => {}) // 기존 시험과 같은 영원히 대기
    return impl()
  }),
}))

vi.mock('../../../contexts/WatchlistContext', () => ({
  useWatchlist: () => ({
    isChecked: vi.fn(() => false),
    toggleStock: vi.fn(),
  }),
}))

vi.mock('../../../hooks/usePriceRangeMeasure', () => ({
  usePriceRangeMeasure: () => ({
    phase: 'idle',
    result: null,
    toggleMeasure: vi.fn(),
    reset: vi.fn(),
  }),
}))

vi.mock('../../../hooks/useAnalysis', () => ({
  useAnalysis: () => ({
    state: { status: 'idle' },
    load: vi.fn(),
    reset: vi.fn(),
  }),
}))

import { ChartCell } from '../ChartCell'

const makeStock = (overrides: Partial<StockItem> = {}): StockItem => ({
  code: '005930',
  name: '삼성전자',
  market: 'KOSPI',
  market_cap: 100000,
  sector_major: 'IT',
  sector_minor: '반도체',
  product: null,
  close: 75000,
  change_1d: 1.5,
  rs_12m: 75.5,
  ema10: null,
  ema20: null,
  sma50: 72000,
  sma100: null,
  sma200: 68000,
  stage: null,
  ...overrides,
})

const makeCandles = (n: number): ChartResponse['candles'] =>
  Array.from({ length: n }, (_, i) => {
    const month = 1 + Math.floor(i / 28)
    const day = (i % 28) + 1
    return {
      time: `2026-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`,
      open: 1000,
      high: 1100,
      low: 900,
      close: 1000,
    }
  })

const makeSummary = (overrides: Partial<RsSummary> = {}): RsSummary => ({
  rs_line_change_1m_pct: 5.6,
  rs_new_high_52w: false,
  rs_vs_52w_max: 0.9,
  high_52w_price: null,
  ...overrides,
})

const makePayload = (overrides: Partial<ChartResponse> = {}): ChartResponse => ({
  timeframe: 'daily',
  candles: makeCandles(300),
  volume: [],
  ma: {},
  rs_line: [],
  rs_summary: makeSummary(),
  ...overrides,
})

function renderCell(props: { timeframe?: 'daily' | 'weekly' } = {}) {
  return render(
    <ChartCell
      stock={makeStock()}
      isSelected={false}
      onClick={vi.fn()}
      timeframe={props.timeframe ?? 'daily'}
    />
  )
}

function renderCellWithPayload(payload: ChartResponse, timeframe?: 'daily' | 'weekly') {
  h.fetchImpls.push(() => Promise.resolve(payload))
  return renderCell({ timeframe: timeframe ?? (payload.timeframe as 'daily' | 'weekly') })
}

function renderCellWithSummary(summaryOverrides: Partial<RsSummary>) {
  return renderCellWithPayload(makePayload({ rs_summary: makeSummary(summaryOverrides) }))
}

const lastBucket = () => h.charts[h.charts.length - 1]
const rsSeries = (bucket = lastBucket()) =>
  bucket.lines.filter((s: any) => s.__options?.priceScaleId === 'rs-line')
const nonEmptyMarkerCalls = (series: any) =>
  series.setMarkers.mock.calls.filter((c: any[]) => Array.isArray(c[0]) && c[0].length > 0)

// 첫 응답의 .then이 끝났는지 — 캔들 setData 호출로 판정한다.
const settle = async () => {
  await waitFor(() => {
    expect(lastBucket().candles[0].setData).toHaveBeenCalled()
  })
}

beforeEach(() => {
  h.charts.length = 0
  h.fetchImpls.length = 0
  h.bareSeries = false
})

describe('AC-RSRD-009 — 52주 고점 가로선 (REQ-RSRD-011)', () => {
  it('draws 52w price line from payload', async () => {
    const { container } = renderCellWithSummary({ high_52w_price: 123456 })
    await settle()
    const candle = lastBucket().candles[0]
    expect(candle.createPriceLine).toHaveBeenCalledTimes(1)
    const arg = candle.createPriceLine.mock.calls[0][0]
    expect(arg.price).toBe(123456)
    expect(arg.lineStyle).toBe(2) // 대시선(점선 1이 아니다)
    expect(arg.title).toBe('52주 고가')
    expect(container.querySelector('.chart-cell-overlay--error')).toBeNull()
  })

  it('skips 52w price line when high_52w_price is null', async () => {
    renderCellWithSummary({ high_52w_price: null })
    await settle()
    expect(lastBucket().candles[0].createPriceLine).not.toHaveBeenCalled()
  })
})

describe('AC-RSRD-010 — RS 신고가 표지 (REQ-RSRD-010)', () => {
  const rsLine = [
    { time: '2026-11-30', value: 99.0 },
    { time: '2026-12-01', value: 100.0 },
  ]

  it('marks RS new high only when true', async () => {
    renderCellWithPayload(
      makePayload({ rs_line: rsLine, rs_summary: makeSummary({ rs_new_high_52w: true }) })
    )
    await settle()
    const rs = rsSeries()[0]
    expect(nonEmptyMarkerCalls(rs)).toHaveLength(1)
    const markers = rs.setMarkers.mock.calls[0][0]
    expect(markers).toHaveLength(1)
    expect(markers[0].time).toBe('2026-12-01')
  })

  it('does not mark when rs_new_high_52w is false', async () => {
    renderCellWithPayload(
      makePayload({ rs_line: rsLine, rs_summary: makeSummary({ rs_new_high_52w: false }) })
    )
    await settle()
    expect(nonEmptyMarkerCalls(rsSeries()[0])).toHaveLength(0)
  })

  it('does not mark when rs_summary is null', async () => {
    renderCellWithPayload(makePayload({ rs_line: rsLine, rs_summary: null }))
    await settle()
    expect(nonEmptyMarkerCalls(rsSeries()[0])).toHaveLength(0)
  })

  it('does not mark when the response has no RS point', async () => {
    renderCellWithPayload(
      makePayload({ rs_line: [], rs_summary: makeSummary({ rs_new_high_52w: true }) })
    )
    await settle()
    expect(nonEmptyMarkerCalls(rsSeries()[0])).toHaveLength(0)
  })
})

describe('AC-RSRD-011 — RS 토글 독립·표지 소속·재생성 뒤 숨김 (REQ-RSRD-013)', () => {
  const fullPayload = () =>
    makePayload({
      rs_line: [{ time: '2026-12-01', value: 100.0 }],
      rs_summary: makeSummary({ rs_new_high_52w: true, high_52w_price: 123456 }),
    })

  const hideRs = () => fireEvent.click(screen.getByTitle('RS Line 표시/숨김'))

  it('RS toggle leaves 52w line', async () => {
    renderCellWithPayload(fullPayload())
    await settle()
    const rs = rsSeries()[0]
    const candle = lastBucket().candles[0]
    expect(candle.createPriceLine).toHaveBeenCalledTimes(1)

    hideRs()
    expect(rs.applyOptions).toHaveBeenCalledWith({ visible: false })
    // 52주 선은 그대로 — 제거 0회, 생성 누적 1회
    expect(candle.removePriceLine).not.toHaveBeenCalled()
    expect(candle.createPriceLine).toHaveBeenCalledTimes(1)

    hideRs()
    expect(rs.applyOptions).toHaveBeenCalledWith({ visible: true })
  })

  it('new-high marker lives on the RS series', async () => {
    renderCellWithPayload(fullPayload())
    await settle()
    hideRs()
    hideRs()
    const rs = rsSeries()[0]
    // 토글 전·중·후 합쳐 비어 있지 않은 setMarkers는 정확히 1회(토글이 표지를 건드리지 않는다)
    expect(nonEmptyMarkerCalls(rs)).toHaveLength(1)
    // 캔들·이평선 시리즈에는 표지를 붙이지 않는다
    for (const s of [...lastBucket().candles, ...lastBucket().lines.filter((l: any) => l !== rs)]) {
      expect(nonEmptyMarkerCalls(s)).toHaveLength(0)
    }
  })

  it('RS hidden state survives chart re-creation', async () => {
    const { rerender } = renderCellWithPayload(fullPayload())
    await settle()
    hideRs()
    expect(rsSeries()[0].applyOptions).toHaveBeenCalledWith({ visible: false })

    // 기간을 바꿔 차트를 다시 만든다 — 두 번째 조회도 같은 모양의 응답으로 해결
    h.fetchImpls.push(() => Promise.resolve(fullPayload()))
    rerender(
      <ChartCell stock={makeStock()} isSelected={false} onClick={vi.fn()} timeframe="weekly" />
    )
    await settle()
    const newBucket = lastBucket()
    expect(newBucket).not.toBe(h.charts[0])
    const newRs = rsSeries(newBucket)[0]
    const madeHidden =
      newRs.__options?.visible === false ||
      newRs.applyOptions.mock.calls.some((c: any[]) => c[0]?.visible === false)
    expect(madeHidden).toBe(true)

    // RS를 다시 켠다 — 새 RS 시리즈의 비어 있지 않은 setMarkers는 정확히 1회(부착은 표시와 무관)
    hideRs()
    expect(newRs.applyOptions).toHaveBeenCalledWith({ visible: true })
    expect(nonEmptyMarkerCalls(newRs)).toHaveLength(1)
  })

  it('control: switching timeframe with RS visible never creates the series hidden', async () => {
    const { rerender } = renderCellWithPayload(fullPayload())
    await settle()
    h.fetchImpls.push(() => Promise.resolve(fullPayload()))
    rerender(
      <ChartCell stock={makeStock()} isSelected={false} onClick={vi.fn()} timeframe="weekly" />
    )
    await settle()
    const rs = rsSeries()[0]
    const madeHidden =
      rs.__options?.visible === false ||
      rs.applyOptions.mock.calls.some((c: any[]) => c[0]?.visible === false)
    expect(madeHidden).toBe(false)
  })
})

describe('AC-RSRD-012 — 기본 보이는 범위 (REQ-RSRD-012)', () => {
  it('daily visible range is 252 bars', async () => {
    const candles = makeCandles(300)
    renderCellWithPayload(makePayload({ candles }))
    await waitFor(() => expect(lastBucket().timeScale.setVisibleRange).toHaveBeenCalledTimes(1))
    const arg = lastBucket().timeScale.setVisibleRange.mock.calls[0][0]
    expect(arg.from).toBe(candles[48].time) // 300 - 252
    expect(arg.to).toBe(candles[candles.length - 1].time)
  })

  it('weekly visible range stays 200 bars', async () => {
    const candles = makeCandles(300)
    renderCellWithPayload(makePayload({ timeframe: 'weekly', candles }), 'weekly')
    await waitFor(() => expect(lastBucket().timeScale.setVisibleRange).toHaveBeenCalledTimes(1))
    const arg = lastBucket().timeScale.setVisibleRange.mock.calls[0][0]
    expect(arg.from).toBe(candles[100].time) // 300 - 200
    expect(arg.to).toBe(candles[candles.length - 1].time)
  })
})

describe('AC-RSRD-013 — 머리글 RS1M 글자 (REQ-RSRD-014)', () => {
  it('header RS1M format signs', async () => {
    const cases: Array<[number | null, string | null]> = [
      [5.6, 'RS1M +5.6%'],
      [-3.2, 'RS1M -3.2%'],
      [0.0, 'RS1M 0.0%'],
    ]
    for (const [value, expected] of cases) {
      const { unmount } = renderCellWithSummary({
        rs_line_change_1m_pct: value,
        rs_new_high_52w: true,
      })
      await waitFor(() => {
        expect(screen.getByTestId('chart-cell-rs-change').textContent).toBe(expected)
      })
      expect(screen.getByTestId('chart-cell-rs-newhigh').textContent).toBe('RS신고가')
      unmount()
    }
  })

  it('header shows RS1M text; null renders nothing', async () => {
    const { container } = renderCellWithSummary({
      rs_line_change_1m_pct: null,
      rs_new_high_52w: null,
    })
    await settle()
    expect(screen.queryByTestId('chart-cell-rs-change')).toBeNull()
    expect(screen.queryByTestId('chart-cell-rs-newhigh')).toBeNull()
    expect(container.textContent).not.toContain('0.0%')
  })

  it('header clears RS text on switch and failed refetch', async () => {
    const { rerender, container } = renderCellWithSummary({ rs_line_change_1m_pct: 5.6 })
    await waitFor(() => {
      expect(screen.getByTestId('chart-cell-rs-change').textContent).toBe('RS1M +5.6%')
    })

    // (c) 전환 직후 — 두 번째 조회는 영원히 대기한다
    h.fetchImpls.push(() => new Promise(() => {}))
    rerender(
      <ChartCell stock={makeStock()} isSelected={false} onClick={vi.fn()} timeframe="weekly" />
    )
    expect(screen.queryByTestId('chart-cell-rs-change')).toBeNull()
    expect(screen.queryByTestId('chart-cell-rs-newhigh')).toBeNull()

    // (d) 두 번째 조회가 실패한 뒤에도 글자는 없다
    h.fetchImpls.push(() => Promise.reject(new Error('fail')))
    rerender(
      <ChartCell stock={makeStock()} isSelected={false} onClick={vi.fn()} timeframe="daily" />
    )
    await waitFor(() => {
      expect(container.querySelector('.chart-cell-overlay--error')).toBeTruthy()
    })
    expect(screen.queryByTestId('chart-cell-rs-change')).toBeNull()
    expect(screen.queryByTestId('chart-cell-rs-newhigh')).toBeNull()
  })

  it('discards late response for superseded request key', async () => {
    let resolveFirst: (v: ChartResponse) => void = () => {}
    h.fetchImpls.push(
      () =>
        new Promise<ChartResponse>((res) => {
          resolveFirst = res
        })
    )
    const { rerender, container } = renderCell()

    // 기간 전환 — 두 번째 조회는 즉시 해결(5.6 / 200)
    h.fetchImpls.push(() =>
      Promise.resolve(
        makePayload({
          timeframe: 'weekly',
          rs_summary: makeSummary({ rs_line_change_1m_pct: 5.6, high_52w_price: 200 }),
        })
      )
    )
    rerender(
      <ChartCell stock={makeStock()} isSelected={false} onClick={vi.fn()} timeframe="weekly" />
    )
    await waitFor(() => {
      expect(screen.getByTestId('chart-cell-rs-change').textContent).toBe('RS1M +5.6%')
      const prices = lastBucket().candles[0].createPriceLine.mock.calls.map(
        (c: any[]) => c[0].price
      )
      expect(prices).toEqual([200])
    })

    // (e)(f) 늦게 도착한 첫 응답(-3.2 / 300)은 전부 버려진다
    resolveFirst(
      makePayload({
        timeframe: 'daily',
        rs_summary: makeSummary({ rs_line_change_1m_pct: -3.2, high_52w_price: 300 }),
      })
    )
    await waitFor(() => {
      expect(screen.getByTestId('chart-cell-rs-change').textContent).toBe('RS1M +5.6%')
      const allPrices = h.charts.flatMap((b) =>
        b.candles.flatMap((s: any) => s.createPriceLine.mock.calls.map((c: any[]) => c[0].price))
      )
      expect(allPrices).toEqual([200])
      expect(container.querySelector('.chart-cell-overlay--error')).toBeNull()
    })
  })
})

describe('AC-RSRD-014 — 모의 방어 (REQ-RSRD-015)', () => {
  it('tolerates missing setMarkers and empty payload', async () => {
    h.bareSeries = true
    const withSummary = makePayload({
      candles: [],
      rs_line: [],
      rs_summary: makeSummary({
        rs_line_change_1m_pct: null,
        rs_vs_52w_max: null,
        rs_new_high_52w: true,
        high_52w_price: 100,
      }),
    })
    const noSummary: ChartResponse = { ...withSummary, rs_summary: undefined }
    const nullSummary = makePayload({ candles: [], rs_line: [], rs_summary: null })

    for (const payload of [withSummary, noSummary, nullSummary]) {
      const { container, unmount } = renderCellWithPayload(payload)
      await settle()
      expect(container.querySelector('.chart-cell-overlay--error')).toBeNull()
      unmount()
    }
  })
})

describe('AC-RSRD-016(3) — 겹침 보존 (REQ-RSRD-016)', () => {
  it('RS stays an overlay on the same chart', async () => {
    renderCellWithPayload(makePayload({ rs_line: [{ time: '2026-12-01', value: 100.0 }] }))
    await settle()
    // 셀당 createChart 1회
    expect(h.charts).toHaveLength(1)
    const bucket = lastBucket()
    // RS 시리즈는 같은 차트 객체에 만들어진 priceScaleId 'rs-line' 시리즈다
    const rs = rsSeries(bucket)
    expect(rs).toHaveLength(1)
    expect(bucket.lines).toContain(rs[0])
  })
})
