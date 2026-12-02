// @MX:ANCHOR: [AUTO] BumpChart는 섹터 순위 변동을 가변 구간(8/12/26주, 기본 12주) bump chart(ranked line chart)로 시각화
// @MX:REASON: SectorAnalysis에서 bump 서브탭 활성화 시 마운트; onSectorClick 통해 Table 탭 연동
// @MX:SPEC: SPEC-TOPDOWN-002D
import { useState, useEffect, useCallback, useMemo, useRef } from 'react'
import type { ReactElement } from 'react'
import ReactECharts from 'echarts-for-react'
import { fetchSectorHistory } from '../../api/history'
// SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012) — 섹터 1W(anchor_7d) 정의·구간 툴팁.
import { w1TooltipTitle } from '../../types/stage'
import type { W1DefinitionFields } from '../../types/stage'
import type { SectorHistoryItem } from '../../api/history'
import { formatWeeksSpan } from './bumpFormat'
import { metricText } from '../common/MetricCell'
import { useAsOfRegistration, useRefreshTick } from '../../contexts/DataLoadContext'

// 섹터별 구분색 팔레트 (12색)
const SECTOR_COLORS = [
  '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4',
  '#FFEAA7', '#DDA0DD', '#98D8C8', '#F7DC6F',
  '#BB8FCE', '#85C1E9', '#F0B27A', '#82E0AA',
]

// Top-N 필터 옵션
type TopFilter = 5 | 10 | 'all'
const TOP_FILTER_LABELS: Record<string, string> = {
  '5': 'Top 5',
  '10': 'Top 10',
  'all': '전체',
}

interface Props {
  // 섹터 클릭 시 Table 탭으로 이동하며 해당 섹터 선택
  onSectorClick?: (sectorName: string) => void
  // 순위 기준 — 표의 기간·시장 토글 값. 넘기면 Bump 순위가 표 순위와 같은 기준이 된다.
  period?: string
  market?: string
}

// 순위 기준 캡션·툴팁 라벨 (표 헤더 토글 라벨과 동일)
const PERIOD_LABELS: Record<string, string> = { '1w': '1W', '1m': '1M', '3m': '3M' }
const MARKET_LABELS: Record<string, string> = { all: 'All', kospi: 'KOSPI', kosdaq: 'KOSDAQ' }

// AC-SUX-028 (REQ-SUX-026): Bump 구간 컨트롤 옵션. 기본 12주.
const WEEKS_OPTIONS = [8, 12, 26] as const
const DEFAULT_WEEKS = 12

export function BumpChart({ onSectorClick, period, market }: Props): ReactElement {
  const [sectors, setSectors] = useState<SectorHistoryItem[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [topFilter, setTopFilter] = useState<TopFilter>('all')
  // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012) — 응답 루트의 섹터 1W(anchor_7d) 정의·구간.
  const [w1Definition, setW1Definition] = useState<W1DefinitionFields | null>(null)
  // AC-SUX-028: weeks 구간 + 응답의 weeks/span_days (프론트 계산 금지 — 응답 그대로 표기)
  const [weeks, setWeeks] = useState<number>(DEFAULT_WEEKS)
  const [respWeeks, setRespWeeks] = useState<number | null>(null)
  const [spanDays, setSpanDays] = useState<number | null>(null)
  // AC-SUX-037: 응답 기준일 — 레지스트리에 실어 표·RRG 와의 기준일 합치 경고 대상이 된다.
  const [asOfDate, setAsOfDate] = useState<string | null>(null)
  useAsOfRegistration('Bump', asOfDate)

  // 요청 순번 — 응답이 수 초 걸려 토글을 빠르게 바꾸면 이전 요청이 늦게 도착할 수 있다.
  // 가장 최근 요청의 응답만 반영해 캡션(현재 기간)과 선(이전 기간 응답)이 어긋나지 않게 한다.
  const requestSeq = useRef(0)

  // 히스토리 데이터 로드 (weeks 구간 + 표와 같은 기간·시장 기준)
  const loadData = useCallback(async () => {
    const seq = ++requestSeq.current
    setLoading(true)
    setError(null)
    try {
      const res = await fetchSectorHistory(weeks, { period, market })
      if (seq !== requestSeq.current) return
      setSectors(res.sectors)
      setRespWeeks(res.weeks)
      setSpanDays(res.span_days ?? null)
      setAsOfDate(res.as_of_date ?? null)
      setW1Definition(res)
    } catch (e) {
      if (seq !== requestSeq.current) return
      setError(e instanceof Error ? e.message : '데이터 로드 실패')
    } finally {
      if (seq === requestSeq.current) setLoading(false)
    }
  }, [weeks, period, market])

  // 수동 새로고침(refreshAll) 신호도 재조회 트리거다 (감사 F1). 마운트 시에는 effect 가 한 번만 돌므로
  // 최초 조회와 겹치지 않고, 늦게 도착한 이전 응답은 위의 요청 순번이 버린다.
  const refreshTick = useRefreshTick()
  useEffect(() => {
    void loadData()
  }, [loadData, refreshTick])

  // @MX:ANCHOR: [AUTO] Top-N 필터 기준선 — latestDate 는 반드시 원본 sectors 에서 도출한다.
  // @MX:REASON: filteredSectors 로 바꾸면 latestDate → filteredSectors → latestDate 순환 의존이 되고,
  //   Top-N 판정 기준일이 필터 결과에 따라 흔들려 라인 수가 비결정적으로 변한다.
  //   기준일 = 전체 섹터 history 중 가장 늦은 날짜(툴바 상단 "기준일" 표기와 동일 기준).
  // @MX:TEST: __tests__/BumpChart.topfilter.test.tsx
  const latestDate = useMemo((): string | null => {
    const allDates = sectors.flatMap(s => s.history.map(w => w.date))
    return allDates.length > 0 ? allDates.reduce((a, b) => (b > a ? b : a)) : null
  }, [sectors])

  // Top-N 필터 적용: 기준일(최신 날짜) 순위가 N위 이내인 섹터만 표시 → 정확히 N개 라인.
  // 종전의 `history.some(w => w.rank <= n)` 은 "기간 중 한 번이라도 Top-N 진입"이라
  // 순위 변동이 큰 29개 섹터에서 Top 5 가 20개 이상 통과해 필터가 사실상 무력화됐다.
  const filteredSectors = useMemo((): SectorHistoryItem[] => {
    if (topFilter === 'all') return sectors
    if (latestDate === null) return sectors

    const n = topFilter as number
    return sectors.filter(sector => {
      const rank = sector.history.find(w => w.date === latestDate)?.rank
      return rank !== undefined && rank <= n
    })
  }, [sectors, topFilter, latestDate])

  // X축 날짜 레이블: 모든 섹터 history 날짜의 합집합 (정렬·중복제거)
  // 단일 섹터 기반이 아닌 합집합을 쓰면 섹터별 history 차이가 있어도
  // 날짜 축이 항상 일관되게 정렬된다 (방어적 설계).
  const dates = useMemo((): string[] => {
    const dateSet = new Set<string>()
    filteredSectors.forEach(sector => {
      sector.history.forEach(w => dateSet.add(w.date))
    })
    return Array.from(dateSet).sort()
  }, [filteredSectors])

  // 전체 섹터 수 (Y축 max 계산용)
  const totalSectors = sectors.length

  // @MX:NOTE: [AUTO] 잠정점(2026-10-22) — 서버가 진행 중인 주의 순위를 history 끝에 `provisional: true`
  //   점으로 한 개 덧붙인다(표의 as_of_date 와 같은 날짜). 원본 sectors 에서 도출하므로 latestDate 가
  //   곧 잠정점 날짜가 되어 Top-N 필터·endLabel 이 잠정점 순위를 따른다(사용자 결정).
  const provisionalDate = useMemo((): string | null => (
    sectors.flatMap(s => s.history).find(w => w.provisional)?.date ?? null
  ), [sectors])

  // ECharts 시리즈 데이터 구성
  const seriesData = useMemo(() => {
    return filteredSectors.flatMap((sector, idx) => {
      const color = SECTOR_COLORS[idx % SECTOR_COLORS.length]
      const doneWeeks = sector.history.filter(w => !w.provisional)
      const provisionalWeek = sector.history.find(w => w.provisional)
      // 날짜 키 기반 매핑: dates 축의 각 날짜에 해당 섹터 순위를 매핑한다.
      // 해당 날짜 데이터가 없으면 null → ECharts가 선을 끊어 표시 (잘못된 인덱스
      // 매핑으로 인해 마지막 날 섹터가 누락되던 버그의 근본 방어).
      const rankByDate = new Map(doneWeeks.map(w => [w.date, w.rank]))
      // 실선·점선 공통 — 이름이 같아야 클릭(onSectorClick)·툴팁이 섹터 단위로 동작한다.
      const common = {
        name: sector.name,
        type: 'line' as const,
        // 호버 시 해당 시리즈 강조, 나머지 흐리게
        emphasis: {
          focus: 'series',
          blurScope: 'global',
          lineStyle: { width: 3 },
        },
        blur: {
          lineStyle: { opacity: 0.15 },
          itemStyle: { opacity: 0.15 },
        },
        itemStyle: { color },
        smooth: false,
        connectNulls: false,  // 누락 날짜는 선을 끊어 정확한 시각화 보장
      }
      // 마지막 순위값 endLabel로 섹터명 표시 — 잠정점이 있으면 점선 끝(잠정점)에 붙인다.
      const endLabel = (show: boolean) => ({ show, formatter: '{a}', color: '#e5e7eb', fontSize: 11 })
      const solid = {
        ...common,
        data: dates.map(d => {
          const rank = rankByDate.get(d)
          return rank === undefined ? null : rank
        }),
        endLabel: endLabel(!provisionalWeek),
        lineStyle: { width: 2, color },
        symbol: 'circle',
        symbolSize: 6,
      }
      if (!provisionalWeek) return [solid]

      // 잠정 구간: 마지막 끝난 점(기호 없음 — 실선이 이미 그림) → 잠정점(속 빈 기호)을 점선으로 잇는다.
      const lastDone = doneWeeks[doneWeeks.length - 1]
      const dashed = {
        ...common,
        data: dates.map(d => {
          if (d === provisionalWeek.date) {
            return { value: provisionalWeek.rank, symbol: 'emptyCircle', symbolSize: 8 }
          }
          if (lastDone && d === lastDone.date) return { value: lastDone.rank, symbol: 'none' }
          return null
        }),
        endLabel: endLabel(true),
        lineStyle: { width: 2, color, type: 'dashed' },
      }
      return [solid, dashed]
    })
  }, [filteredSectors, dates])

  // ECharts 옵션 구성
  const chartOption = useMemo(() => ({
    backgroundColor: 'transparent',
    animation: true,
    grid: {
      left: 60,
      right: 120,  // endLabel 공간 확보
      top: 20,
      bottom: 40,
    },
    xAxis: {
      type: 'category' as const,
      data: dates,
      axisLabel: {
        color: '#9ca3af',
        fontSize: 11,
        // 날짜가 많을 경우 일부만 표시
        interval: Math.max(0, Math.floor(dates.length / 6) - 1),
        // interval 로 건너뛰어도 마지막(잠정) 라벨은 항상 그린다 — 26주(날짜 27개)에서 '(잠정)'이 사라졌다
        showMaxLabel: true,
        formatter: (value: string) => (value === provisionalDate ? `${value} (잠정)` : value),
      },
      axisLine: { lineStyle: { color: '#2d2d44' } },
      splitLine: {
        show: true,
        lineStyle: { color: '#2d2d44', type: 'dashed' },
      },
    },
    yAxis: {
      type: 'value' as const,
      // rank 1을 맨 위에 배치하기 위해 역방향
      inverse: true,
      min: 1,
      max: totalSectors || 20,
      axisLabel: {
        color: '#9ca3af',
        fontSize: 11,
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        formatter: (value: any) => `${value}위`,
      },
      axisLine: { lineStyle: { color: '#2d2d44' } },
      splitLine: {
        lineStyle: { color: '#2d2d44', type: 'dashed' },
      },
    },
    tooltip: {
      trigger: 'item' as const,
      backgroundColor: '#1a1a2e',
      borderColor: '#2d2d44',
      textStyle: { color: '#e5e7eb', fontSize: 12 },
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      formatter: (params: any) => {
        const sectorName: string = params.seriesName
        const weekDate: string = params.name
        const rank: number = params.value

        // 해당 섹터·날짜의 순위 기준 값을 sectors에서 찾아 표시
        const sector = sectors.find(s => s.name === sectorName)
        const weekData = sector?.history.find(w => w.date === weekDate)
        // D2: 결측 표기는 표 셀(MetricCell)과 같은 metricText 로 생성한다.
        // 종전의 ASCII '-' 는 표의 '–'(MISSING_TEXT)와 달라 같은 결측이 화면마다 다르게 보였다.
        // 기간 기준이면 순위를 정한 그 기간의 초과수익률을(표 셀과 같은 소수 1자리 %), 아니면 종합점수를 보인다.
        const basisLine = period
          ? `${PERIOD_LABELS[period] ?? period} 초과수익률: ${metricText(
            weekData?.rank_basis_excess_return, n => `${n >= 0 ? '+' : ''}${n.toFixed(1)}%`)}`
          : `종합점수: ${metricText(weekData?.composite_score, n => n.toFixed(2))}`

        // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012) — 기간 1w 초과수익률의 정의·구간(섹터 단위).
        const w1Line = period === '1w' && w1Definition
          ? `정의: ${w1TooltipTitle(w1Definition)}`
          : null
        return [
          `<b>${sectorName}</b>`,
          `날짜: ${weekDate}`,
          `순위: ${rank}위`,
          basisLine,
          ...(w1Line ? [w1Line] : []),
          ...(weekData?.provisional ? ['잠정 — 주 진행 중'] : []),
        ].join('<br/>')
      },
    },
    series: seriesData,
  }), [dates, seriesData, sectors, totalSectors, period, provisionalDate])

  // 섹터 클릭 이벤트 핸들러 (라인 클릭 → Table 탭 이동)
  const handleChartClick = useCallback(
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (params: any) => {
      if (params.seriesName && onSectorClick) {
        onSectorClick(params.seriesName)
      }
    },
    [onSectorClick],
  )

  // 잠정점이 있는 섹터는 실선·점선 두 시리즈(같은 이름)라 한쪽을 호버하면 내장 강조가 다른 쪽을 흐린다.
  // 이름으로 highlight/downplay 를 다시 보내 두 조각을 함께 강조한다. ECharts 는 사용자 mouseover
  // 핸들러를 내장 강조 처리보다 먼저 부르므로(그 뒤 내장 blur 가 형제 시리즈를 다시 흐림) 마이크로태스크로 미룬다.
  const linkSeriesHover = useCallback(
    (type: 'highlight' | 'downplay') =>
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      (params: any, chart: any) => {
        if (!provisionalDate || params?.componentType !== 'series' || !params.seriesName) return
        queueMicrotask(() => {
          if (chart && !chart.isDisposed?.()) chart.dispatchAction({ type, seriesName: params.seriesName })
        })
      },
    [provisionalDate],
  )

  const onEvents = useMemo(() => ({
    click: handleChartClick,
    mouseover: linkSeriesHover('highlight'),
    mouseout: linkSeriesHover('downplay'),
  }), [handleChartClick, linkSeriesHover])

  return (
    <div className="bump-chart-container">
      {/* 툴바: Top-N 필터 + AC-SUX-028 weeks 구간 컨트롤 */}
      <div className="bump-chart-toolbar">
        <div className="bump-weeks-filter" data-testid="bump-weeks-filter">
          {WEEKS_OPTIONS.map(w => (
            <button
              key={w}
              className={weeks === w ? 'active' : undefined}
              onClick={() => setWeeks(w)}
              data-weeks={w}
            >
              {w}주
            </button>
          ))}
        </div>
        <div className="bump-top-filter">
          {(['5', '10', 'all'] as const).map(val => {
            const filterVal = val === 'all' ? 'all' : (Number(val) as 5 | 10)
            return (
              <button
                key={val}
                className={topFilter === filterVal ? 'active' : undefined}
                onClick={() => setTopFilter(filterVal)}
              >
                {TOP_FILTER_LABELS[val]}
              </button>
            )
          })}
        </div>
      </div>

      {period && (
        <div className="bump-span-caption" data-testid="bump-basis-caption">
          {/* 마지막 점이 잠정점이면 표와 같은 날짜(진행 중인 주), 아니면 끝난 주 — 어느 쪽이든 '같은 기준'이다.
              다만 표는 AG-5 로 5종목 미만 섹터를 빼고 Bump 는 포함하므로(AC-SUX-019) 순위 숫자는 다를 수 있다 */}
          {`순위 기준: ${PERIOD_LABELS[period] ?? period} 초과수익률 · ${MARKET_LABELS[market ?? 'all'] ?? market}`
            + (latestDate
              ? ` (표와 같은 기준 · 5종목 미만 섹터 포함 · 마지막 점 ${latestDate}${latestDate === provisionalDate ? ' 잠정(주 진행 중)' : ', 끝난 주'})`
              : ' (표와 같은 기준 · 5종목 미만 섹터 포함)')}
        </div>
      )}

      {/* 차트 본문 */}
      <div className="bump-chart-body">
        {loading && (
          <div className="bump-loading">데이터 로딩 중...</div>
        )}
        {!loading && error && (
          <div className="bump-error">{error}</div>
        )}
        {!loading && !error && filteredSectors.length > 0 && (
          <ReactECharts
            option={chartOption}
            style={{ width: '100%', height: '100%' }}
            onEvents={onEvents}
            notMerge={true}
            lazyUpdate={false}
          />
        )}
        {!loading && !error && filteredSectors.length === 0 && (
          <div className="bump-loading">표시할 데이터가 없습니다</div>
        )}
      </div>

      {/* AC-SUX-028 (REQ-SUX-026): 축 하단에 weeks 와 span_days 를 병기 — 응답 값 그대로 표기(프론트 계산 금지).
          잠정점은 weeks·span_days 에 들지 않으므로 있으면 꼬리표로만 밝힌다 */}
      {!loading && !error && (
        <div className="bump-span-caption" data-testid="bump-span-caption">
          {formatWeeksSpan(respWeeks ?? weeks, spanDays) + (provisionalDate ? ' + 잠정 1점' : '')}
        </div>
      )}
    </div>
  )
}
