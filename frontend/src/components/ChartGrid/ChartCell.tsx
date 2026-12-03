import React, { useCallback, useEffect, useRef, useState } from 'react'
import { createChart } from 'lightweight-charts'
import type { IChartApi, ISeriesApi } from 'lightweight-charts'
import { fetchChartData } from '../../api/chart'
import type { ChartResponse, RsSummary } from '../../types/chart'
import type { StockItem } from '../../types/stock'
import { useWatchlist } from '../../contexts/WatchlistContext'
import { usePriceRangeMeasure } from '../../hooks/usePriceRangeMeasure'
import { PriceRangeOverlay } from './PriceRangeOverlay'
import { MA_COLORS_DAILY, MA_COLORS_WEEKLY } from './maColors'
import { useAnalysis } from '../../hooks/useAnalysis'
// REQ-SDU-001/003 (M6): RS 표시 반올림·임계값의 단일 출처.
import { rating0 } from '../common/MetricCell'
import { RS_TOP_THRESHOLD } from '../../utils/rsMetrics'
// SPEC-PRICE-BADGES-001: 머리글 과열 배지·30주 표지의 라벨·툴팁은 priceBadges 한 곳.
// 임계값은 ChartGrid 이 응답 메타에서 내려준다(REQ-PBG-012 — 자체 리터럴 금지).
import {
  overheatBadgeLabel,
  overheatBadgeTitle,
  weekly30Marker,
  weekly30MarkerTitle,
} from '../../utils/priceBadges'
// SPEC-RS-READABILITY-001 (REQ-RSRD-009~014): RS 선 색·굵기, 52주 가로선 옵션, 기본 보이는
// 봉 수, 머리글 RS1M 글자는 rsLineStyle 한 곳의 상수·도우미로 본다. 이 모듈은
// lightweight-charts 런타임 export를 import 시점에 읽지 않는다(REQ-RSRD-015).
import {
  DAILY_VISIBLE_BARS,
  HIGH_52W_LINE_COLOR,
  HIGH_52W_LINE_STYLE,
  HIGH_52W_LINE_TITLE,
  HIGH_52W_LINE_WIDTH,
  RS_LINE_COLOR,
  RS_LINE_WIDTH,
  RS_NEW_HIGH_MARKER,
  WEEKLY_VISIBLE_BARS,
  formatRsChange1m,
} from './rsLineStyle'
import { AnalysisModal } from '../AnalysisModal'
import { useAiReport } from '../../hooks/useAiReport'
import { useGooseActive } from '../../hooks/useGooseActive'
import { AiReportModal } from '../AiReportModal'

// 시가총액(원 단위)을 간결하게 포맷
function formatMarketCap(capWon: number): string {
  const cho = capWon / 1_000_000_000_000  // 조
  if (cho >= 1) return `${cho.toFixed(1)}조`
  const eok = capWon / 100_000_000        // 억
  if (eok >= 1) return `${Math.round(eok).toLocaleString('ko-KR')}억`
  const man = capWon / 10_000             // 만
  return `${Math.round(man).toLocaleString('ko-KR')}만`
}

interface ChartCellProps {
  stock: StockItem
  isSelected: boolean
  onClick: () => void
  timeframe: 'daily' | 'weekly'
  // SPEC-PRICE-BADGES-001 (REQ-PBG-012): 과열 임계값 메타 — 배지 title 표시용.
  pbgThresholds?: Record<string, number> | null
  // SPEC-DATA-FRESHNESS-001 (REQ-DFR-016, D5-셀=(a)): 차트 그리드 탭이 활성인지와
  // 전용 데이터 갱신 신호. 보이는 셀만 신호 때 1회, 숨어 탑재만 된 셀은 다시 보일 때 1회.
  visible?: boolean
  dataVersion?: number
}

export function ChartCell({ stock, isSelected, onClick, timeframe, pbgThresholds = null, visible = true, dataVersion = 0 }: ChartCellProps): React.ReactElement {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const rsLineSeriesRef = useRef<ISeriesApi<'Line'> | null>(null)
  const [chartApi, setChartApi] = useState<IChartApi | null>(null)
  const [candleSeriesApi, setCandleSeriesApi] = useState<ISeriesApi<'Candlestick'> | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showRsLine, setShowRsLine] = useState(true)
  // SPEC-RS-READABILITY-001 (REQ-RSRD-013, D24): 차트가 다시 만들어질 때 현재 숨김 상태를
  // 새 RS 시리즈 옵션에 다시 적용하기 위해 ref로 읽는다.
  const showRsLineRef = useRef(showRsLine)
  // SPEC-RS-READABILITY-001 (REQ-RSRD-014, D23): 늦게 도착한 응답은 이 키가 최근 키와
  // 같을 때만 반영하고 다르면 버린다.
  const latestRequestKeyRef = useRef('')
  // SPEC-RS-READABILITY-001 (REQ-RSRD-014): 머리글 RS1M 글자의 원천. 조회를 시작하는
  // 시점에 비우고, 응답이 최근 키와 일치할 때만 채운다.
  const [rsSummary, setRsSummary] = useState<RsSummary | null>(null)
  const { isChecked, toggleStock } = useWatchlist()
  const checked = isChecked(stock.code)
  const { state: analysisState, load: loadAnalysis, reset: resetAnalysis } = useAnalysis()
  const [modalOpen, setModalOpen] = useState(false)

  const handleOpenAnalysis = useCallback((e: React.MouseEvent) => {
    e.stopPropagation()
    setModalOpen(true)
    loadAnalysis(stock.code)
  }, [stock.code, loadAnalysis])

  const handleCloseAnalysis = useCallback(() => {
    setModalOpen(false)
    resetAnalysis()
  }, [resetAnalysis])

  const handleRetryAnalysis = useCallback(() => {
    loadAnalysis(stock.code)
  }, [stock.code, loadAnalysis])

  // AI 리포트
  const aiReport = useAiReport()
  const [aiModalOpen, setAiModalOpen] = useState(false)
  // SPEC-AI-REPORT-004 M6: 같은 탭에서 시작한 goose 작업이 서버에서 실행 중인지 (design §7.2)
  const gooseActive = useGooseActive(stock.code)

  // SPEC-AI-REPORT-002 v1.0.3: AI 버튼 클릭 시 즉시 분석 시작하지 않고
  // idle 상태로 모달만 열어 사용자가 모드(빠른/심층)를 명시적으로 선택 후 시작 버튼 누르도록 변경.
  // SPEC-AI-REPORT-004 M6: 같은 탭에 저장된 goose 작업이 있으면 다시 구독(처음부터 전체 재생).
  const handleOpenAiReport = useCallback((e: React.MouseEvent) => {
    e.stopPropagation()
    setAiModalOpen(true)
    aiReport.reset()  // 이전 결과 클리어 + status='idle'
    aiReport.resumeGoose(stock.code)
  }, [stock.code, aiReport])

  // @MX:NOTE: [AUTO] 닫기는 Fast 스트림을 끊고(abort) goose는 구독만 끊는다 — goose 작업은 서버에서
  //           계속되고 저장 키(goose_job:{code})도 남는다. 취소는 모달의 취소 버튼으로만 한다(REQ-020).
  const handleCloseAiReport = useCallback(() => {
    setAiModalOpen(false)
    aiReport.abort()
    aiReport.reset()
  }, [aiReport])

  const runAiReport = useCallback((mode: 'fast' | 'deep') => {
    if (mode === 'deep') {
      void aiReport.startGoose(stock.code)
    } else {
      aiReport.startStream(stock.code, 'fast')
    }
  }, [stock.code, aiReport])

  const handleStartAiReport = useCallback((mode: 'fast' | 'deep') => {
    runAiReport(mode)
  }, [runAiReport])

  const handleRetryAiReport = useCallback((mode?: 'fast' | 'deep') => {
    runAiReport(mode ?? 'fast')
  }, [runAiReport])

  const handleLoadAiHistory = useCallback(() => {
    aiReport.loadHistory(stock.code)
  }, [stock.code, aiReport])

  const handleSelectAiHistory = useCallback((filename: string) => {
    aiReport.loadSavedReport(stock.code, filename)
  }, [stock.code, aiReport])

  const { phase, result, toggleMeasure, reset: resetMeasure } = usePriceRangeMeasure(
    chartApi,
    candleSeriesApi
  )

  // REQ-DFR-016 — "신호 때문에 생긴 조회"만 이 가드들이 만든다. 탑재·재탑재 때의
  // 기존 조회(아래 차트 초기화 effect)는 그대로 두고 세지 않는다. signalSeenRef 는
  // 마운트 시점의 신호 값에서 출발하므로 마운트 조회는 신호와 무관하게 유지된다.
  // 신호가 숨어 있는 동안 오면 pending 으로 미뤄 다시 보일 때 정확히 1회 조회하고,
  // 같은 신호로 두 번째 복귀 때는 다시 조회하지 않는다. 탑재 간 캐시는 만들지 않는다.
  const signalSeenRef = useRef(dataVersion)
  const pendingSignalRef = useRef(false)
  const [reloadTick, setReloadTick] = useState(0)

  useEffect(() => {
    if (dataVersion === signalSeenRef.current) return
    signalSeenRef.current = dataVersion
    if (visible) {
      setReloadTick(t => t + 1)
    } else {
      pendingSignalRef.current = true
    }
  }, [dataVersion, visible])

  useEffect(() => {
    if (!visible) return
    if (!pendingSignalRef.current) return
    pendingSignalRef.current = false
    setReloadTick(t => t + 1)
  }, [visible])

  useEffect(() => {
    if (!containerRef.current) return
    setLoading(true)
    setError(null)
    // SPEC-RS-READABILITY-001 (REQ-RSRD-014): 새 조회를 시작하는 시점에 이전 종목·기간의
    // 머리글 값을 비우고 이번 조회의 요청 키를 기록한다(늦은 응답은 아래에서 버린다).
    setRsSummary(null)
    const requestKey = `${stock.code}|${timeframe}|${reloadTick}`
    latestRequestKeyRef.current = requestKey

    const container = containerRef.current
    const chart = createChart(container, {
      layout: {
        background: { color: '#1a1a2e' },
        textColor: '#9ca3af',
      },
      localization: {
        priceFormatter: (price: number) => Math.round(price).toLocaleString('ko-KR'),
      },
      grid: {
        vertLines: { color: '#2d2d44' },
        horzLines: { color: '#2d2d44' },
      },
      timeScale: {
        borderColor: '#374151',
        timeVisible: false,
        rightOffset: 5,
      },
      rightPriceScale: {
        borderColor: '#374151',
      },
      crosshair: {
        vertLine: { color: '#6b7280' },
        horzLine: { color: '#6b7280' },
      },
      width: container.clientWidth,
      height: container.clientHeight,
    })
    chartRef.current = chart
    setChartApi(chart)

    const candleSeries = chart.addCandlestickSeries({
      upColor: '#ef5350',
      downColor: '#1565ef',
      borderVisible: false,
      wickUpColor: '#ef5350',
      wickDownColor: '#1565ef',
    })

    const volumeSeries = chart.addHistogramSeries({
      color: '#ef5350',
      priceFormat: {
        type: 'custom',
        formatter: (val: number) => val < 1 ? val.toFixed(1) : Math.round(val).toLocaleString('ko-KR'),
      },
      priceScaleId: 'volume',
    })
    chart.priceScale('volume').applyOptions({
      scaleMargins: { top: 0.85, bottom: 0 },
    })

    const maColors = timeframe === 'daily' ? MA_COLORS_DAILY : MA_COLORS_WEEKLY
    const maSeries: Record<string, ReturnType<typeof chart.addLineSeries>> = {}
    for (const [key, color] of Object.entries(maColors)) {
      maSeries[key] = chart.addLineSeries({
        color,
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      })
    }

    // RS Line 시리즈: 별도 가격 스케일(rs-line)에 표시
    const rsLineSeries = chart.addLineSeries({
      color: RS_LINE_COLOR,
      lineWidth: RS_LINE_WIDTH,
      // REQ-RSRD-013 (D24): 다시 만들어진 RS 시리즈에도 현재 숨김 상태를 적용한다.
      visible: showRsLineRef.current,
      priceScaleId: 'rs-line',
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
    })
    chart.priceScale('rs-line').applyOptions({
      scaleMargins: { top: 0.1, bottom: 0.3 },
      visible: false,
    })
    rsLineSeriesRef.current = rsLineSeries

    setCandleSeriesApi(candleSeries)

    fetchChartData(stock.code, timeframe)
      .then((data: ChartResponse) => {
        // REQ-RSRD-014 (D23): 이 응답이 가장 최근 조회의 것이 아니면 전부 버린다 —
        // 머리글 글자·52주 선·표지·보이는 범위·오류 문구를 모두 이 한 줄이 막는다.
        if (latestRequestKeyRef.current !== requestKey) return
        // Load all data to support user zoom/scroll to full history
        candleSeries.setData(data.candles)
        volumeSeries.setData(
          data.volume.map((v) => ({
            time: v.time,
            value: v.value,
            color: (() => {
              const candle = data.candles.find((c) => c.time === v.time)
              return candle && candle.close >= candle.open ? '#ef535055' : '#1565ef55'
            })(),
          }))
        )
        for (const [key, series] of Object.entries(maSeries)) {
          const maData = data.ma[key as keyof typeof data.ma]
          if (maData && maData.length > 0) {
            series.setData(maData.filter((p) => p.value !== null))
          }
        }

        // RS Line 데이터 설정
        if (data.rs_line && data.rs_line.length > 0) {
          rsLineSeries.setData(data.rs_line)
        }

        // SPEC-RS-READABILITY-001: rs_summary — 머리글 글자·52주 가로선·신고가 표지.
        // 모의에 setMarkers·createPriceLine이 없는 시험 환경에서도 예외가 없어야 한다(REQ-RSRD-015).
        const summary = data.rs_summary ?? null
        if (summary) {
          setRsSummary(summary)
        }
        if (
          summary &&
          summary.high_52w_price !== null &&
          typeof candleSeries.createPriceLine === 'function'
        ) {
          // REQ-RSRD-011: 52주 고점 가로선(대시선) — null이면 긋지 않는다.
          candleSeries.createPriceLine({
            price: summary.high_52w_price,
            color: HIGH_52W_LINE_COLOR,
            lineWidth: HIGH_52W_LINE_WIDTH,
            lineStyle: HIGH_52W_LINE_STYLE,
            axisLabelVisible: true,
            title: HIGH_52W_LINE_TITLE,
          })
        }
        if (
          summary &&
          summary.rs_new_high_52w === true &&
          data.rs_line.length > 0 &&
          typeof rsLineSeries.setMarkers === 'function'
        ) {
          // REQ-RSRD-010: RS 신고가 표지 — RS 시리즈 자체에 붙인다(토글이 건드리지 않는다).
          rsLineSeries.setMarkers([
            {
              time: data.rs_line[data.rs_line.length - 1].time,
              ...RS_NEW_HIGH_MARKER,
            },
          ])
        }

        // Set initial visible range: 252 bars for daily (~1 year), 200 for weekly (~4 years)
        const visibleBars = timeframe === 'daily' ? DAILY_VISIBLE_BARS : WEEKLY_VISIBLE_BARS
        if (data.candles.length > visibleBars) {
          const recentCandles = data.candles.slice(-visibleBars)
          const fromTime = recentCandles[0].time
          const toTime = recentCandles[recentCandles.length - 1].time
          try {
            chart.timeScale().setVisibleRange({
              from: fromTime as any,
              to: toTime as any,
            })
            chart.timeScale().applyOptions({ rightOffset: 5 })
          } catch {
            // Fallback: if setVisibleRange fails, fit all content
            chart.timeScale().fitContent()
          }
        } else {
          chart.timeScale().fitContent()
        }

        setLoading(false)
      })
      .catch((err: Error) => {
        // REQ-RSRD-014 (D23): 이미 대체된 조회의 실패는 새 상태에 반영하지 않는다.
        if (latestRequestKeyRef.current !== requestKey) return
        setError(err.message)
        setLoading(false)
      })

    const resizeObserver = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect
      chart.applyOptions({ width, height })
    })
    resizeObserver.observe(container)

    // CRITICAL: cleanup must call chart.remove() to prevent memory leaks
    return () => {
      resizeObserver.disconnect()
      chart.remove()
      chartRef.current = null
      rsLineSeriesRef.current = null
      setChartApi(null)
      setCandleSeriesApi(null)
    }
    // reloadTick 은 REQ-DFR-016 신호 재조회다 — 이 effect 의 재실행은 기존 탑재·재탑재
    // 조회 경로와 같은 모양(timeframe 전환과 동일)을 유지한다.
  }, [stock.code, timeframe, reloadTick])

  // RS Line 표시/숨김 토글
  useEffect(() => {
    if (rsLineSeriesRef.current) {
      rsLineSeriesRef.current.applyOptions({ visible: showRsLine })
    }
  }, [showRsLine])

  // SPEC-RS-READABILITY-001 (REQ-RSRD-013, D24): 토글 상태를 ref에 옮겨 둔다 —
  // 종목·기간 전환으로 차트가 다시 만들어질 때 새 RS 시리즈 옵션이 이 값을 읽는다.
  useEffect(() => {
    showRsLineRef.current = showRsLine
  }, [showRsLine])

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Escape') {
      resetMeasure()
    } else if (e.key === 'm' || e.key === 'M') {
      e.stopPropagation()
      toggleMeasure()
    }
  }, [resetMeasure, toggleMeasure])

  const handleCellClick = useCallback(() => {
    if (phase !== 'idle') return
    onClick()
  }, [phase, onClick])

  const changeColor = stock.change_1d === null
    ? ''
    : stock.change_1d >= 0 ? 'positive' : 'negative'

  const changeDisplay = stock.change_1d === null
    ? '-'
    : `${stock.change_1d >= 0 ? '+' : ''}${stock.change_1d.toFixed(2)}%`

  // REQ-SDU-001/003 (M6) + 리뷰 F1: 반올림은 rating0 단일 출처, 강조 술어는 RS_TOP_THRESHOLD 상수.
  //   술어는 표시 문자열(rsDisplay)을 그대로 읽는다 — 표시 'RS등급 80' 인데 강조가 없는
  //   경계(원시값 79.5 이상 80 미만)가 구조적으로 불가능하다. 변경 전 양쪽 모두
  //   반올림값 기준이었던 일치를, Math.round 직접 호출 없이 rating0 경유로 복원한다.
  const rsDisplay = stock.rs_12m === null ? '-' : rating0(stock.rs_12m)
  const rsHighlight = stock.rs_12m !== null && Number(rsDisplay) >= RS_TOP_THRESHOLD

  const cellClassName = [
    'chart-cell',
    isSelected ? 'chart-cell--selected' : '',
    phase !== 'idle' ? 'chart-cell--measuring' : '',
  ].filter(Boolean).join(' ')

  return (
    <div
      className={cellClassName}
      onClick={handleCellClick}
      role="button"
      tabIndex={0}
      onKeyDown={handleKeyDown}
      aria-label={`Chart for ${stock.name}`}
    >
      <div className="chart-cell-header">
        {/* aside 리뷰 F21(t43) — 머리글 두 줄화. 위 줄(chart-cell-title)은 종목명·섹터,
            아래 줄(chart-cell-badges)은 코드·등락·RS·Stage·가격구조·시가총액 배지.
            배지와 버튼이 줄지 않아 종목명·섹터가 잘리던 기존 한 줄 구조를 나눠
            좁은 배치(2×2)에서도 종목명·섹터가 읽히게 한다. 요소·버튼은 하나도 빼지 않는다. */}
        <div className="chart-cell-info">
          <div className="chart-cell-title">
            <span className="chart-cell-name">{stock.name}</span>
            {stock.sector_major && (
              <span className="chart-cell-group">
                {stock.sector_minor ? `${stock.sector_major} > ${stock.sector_minor}` : stock.sector_major}
              </span>
            )}
          </div>
          <div className="chart-cell-badges">
            <span className="chart-cell-code">{stock.code}</span>
            <span className={`chart-cell-change ${changeColor}`}>{changeDisplay}</span>
            {/* REQ-SDU-004 (M6): 'RS' → 'RS등급' — 같은 셀의 RS Line 버튼과 지시 대상을 구분. */}
            {/* REQ-SDU-003: 강조 술어(≥RS_TOP_THRESHOLD)의 상수 유래 title. */}
            <span
              className={`chart-cell-rs${rsHighlight ? ' chart-cell-rs--high' : ''}`}
              title={`RS 등급(0-100) — ${RS_TOP_THRESHOLD} 이상 강조`}
            >RS등급 {rsDisplay}</span>
            {/* SPEC-RS-READABILITY-001 (REQ-RSRD-014): RS Line 1개월 변화 글자 — 응답의
                rs_summary.rs_line_change_1m_pct에서 온다. null이면 글자를 적지 않는다. */}
            {rsSummary && rsSummary.rs_line_change_1m_pct !== null && (
              <span
                className="chart-cell-rs-summary-change"
                data-testid="chart-cell-rs-change"
                title="RS Line 최근 1개월(일봉 21봉·주봉 4봉) 변화율"
              >{`RS1M ${formatRsChange1m(rsSummary.rs_line_change_1m_pct)}`}</span>
            )}
            {/* SPEC-RS-READABILITY-001 (REQ-RSRD-014): RS 52주 신고가 배지. */}
            {rsSummary?.rs_new_high_52w === true && (
              <span
                className="chart-cell-rs-summary-newhigh"
                data-testid="chart-cell-rs-newhigh"
                title="RS가 최근 52주(일봉 250점·주봉 52점) 최고치와 같거나 높음"
              >RS신고가</span>
            )}
            {stock.stage !== null && (
              <span className={`stage-badge stage-badge--s${stock.stage}`}>S{stock.stage}</span>
            )}
            {/* SPEC-PRICE-BADGES-001 (REQ-PBG-014): 머리글 과열 배지 + 30주 표지 —
                같은 응답 한 번에서 온다(ChartGrid stageMap 확장, 셀마다 추가 요청 없음).
                price_badge 가 없으면 기존 머리글과 같다. */}
            {stock.price_badge && (() => {
              const badge = stock.price_badge
              const label = overheatBadgeLabel(badge.level)
              const marker = weekly30Marker(badge.position, badge.slope)
              return (
                <>
                  {label && (
                    <span
                      className={`pbg-badge pbg-badge--${badge.level}`}
                      data-testid="chart-pbg-badge"
                      title={overheatBadgeTitle(pbgThresholds, badge.level)}
                    >
                      {label}
                    </span>
                  )}
                  {!label && badge.level === null && (
                    <span
                      className="pbg-badge pbg-badge--missing"
                      data-testid="chart-pbg-badge"
                      title="과열 단계 결측"
                    >
                      —
                    </span>
                  )}
                  {marker && (
                    <span
                      className="pbg-weekly30-marker"
                      data-testid="chart-pbg-weekly30"
                      title={weekly30MarkerTitle(badge.position, badge.slope)}
                    >
                      {marker}
                    </span>
                  )}
                </>
              )
            })()}
            {stock.market_cap != null && stock.market_cap > 0 && (
              <span className="chart-cell-mcap">{formatMarketCap(stock.market_cap)}</span>
            )}
          </div>
        </div>
        <button
          className={`chart-cell-measure-btn${phase !== 'idle' ? ' chart-cell-measure-btn--active' : ''}`}
          onClick={(e) => {
            e.stopPropagation()
            toggleMeasure()
          }}
          title="등락폭 측정 (M)"
        >
          %
        </button>
        <button
          className={`chart-cell-rs-line-btn${showRsLine ? ' chart-cell-rs-line-btn--on' : ''}`}
          onClick={(e) => {
            e.stopPropagation()
            setShowRsLine((prev) => !prev)
          }}
          title="RS Line 표시/숨김"
        >
          RS
        </button>
        <button
          className={`chart-cell-check-btn${checked ? ' chart-cell-check-btn--on' : ''}`}
          onClick={(e) => {
            e.stopPropagation()
            toggleStock(stock)
          }}
          title={checked ? '관심 해제' : '관심 등록'}
        >
          {checked ? '\u2713' : '+'}
        </button>
        <button
          className="chart-cell-fs-btn"
          onClick={handleOpenAnalysis}
          title="재무 분석"
        >
          FS
        </button>
        <button
          className="chart-cell-tr-btn"
          onClick={(e) => {
            e.stopPropagation()
            window.open(`https://kr.tradingview.com/chart/?symbol=KRX:${stock.code}`, '_blank')
          }}
          title="TradingView에서 열기"
        >
          TR
        </button>
        <button
          className={`chart-cell-ai-btn${aiReport.status === 'streaming' || gooseActive ? ' chart-cell-ai-btn--active' : ''}`}
          onClick={handleOpenAiReport}
          title="AI 기업 분석"
        >
          AI
        </button>
      </div>

      <div className="chart-cell-canvas-wrap">
        <div ref={containerRef} className="chart-cell-canvas" />
        {result && chartRef.current && candleSeriesApi && (
          <PriceRangeOverlay
            chart={chartRef.current}
            candleSeries={candleSeriesApi}
            result={result}
          />
        )}
      </div>

      {loading && (
        <div className="chart-cell-overlay">
          <span className="loading-spinner" />
        </div>
      )}
      {error && (
        <div className="chart-cell-overlay chart-cell-overlay--error">
          <span>{error}</span>
        </div>
      )}

      {modalOpen && analysisState.status !== 'idle' && (
        <AnalysisModal
          code={stock.code}
          companyName={stock.name}
          sectorMajor={stock.sector_major}
          sectorMinor={stock.sector_minor}
          product={stock.product}
          status={analysisState.status}
          data={analysisState.status === 'success' ? analysisState.data : null}
          errorMessage={analysisState.status === 'error' ? analysisState.message : ''}
          onClose={handleCloseAnalysis}
          onRetry={handleRetryAnalysis}
        />
      )}

      {aiModalOpen && (
        <AiReportModal
          code={stock.code}
          companyName={stock.name}
          status={aiReport.status}
          markdown={aiReport.markdown}
          errorMessage={aiReport.errorMessage}
          history={aiReport.history}
          goose={aiReport.goose}
          onCancelGoose={aiReport.cancelGoose}
          onClose={handleCloseAiReport}
          onStart={handleStartAiReport}
          onRetry={handleRetryAiReport}
          onLoadHistory={handleLoadAiHistory}
          onSelectHistory={handleSelectAiHistory}
        />
      )}
    </div>
  )
}
