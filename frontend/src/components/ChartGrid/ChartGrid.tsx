/**
 * ChartGrid — 종목 차트 그리드 컴포넌트
 *
 * REQ-PERF-001: filterResults prop 기반 → React.memo cascade 차단 가능
 * REQ-INTEGRATE-001~003: injectedStock prop으로 검색 종목 주입
 *
 * @MX:ANCHOR: [AUTO] ChartGrid — AppContent + StockList 등 다수 참조. fan_in >= 3
 * @MX:REASON: filterResults + injectedStock + onSelectStock props로 외부 컨트롤.
 *   AppContent가 useScreen() 결과를 prop으로 전달 → React.memo shallow equal로 cascade 차단.
 *   injectedStock 변경 시 +1 cascade 허용 (highlight/scroll 위해 필요).
 */

import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { VariableSizeList } from 'react-window'
import { useTab, useNavIntent } from '../../contexts/TabContext'
import { useDataVersion } from '../../contexts/DataLoadContext'
import { useNavigation } from '../../contexts/NavigationContext'
import { useChartGrid } from '../../hooks/useChartGrid'
import { useScrollSync } from '../../hooks/useScrollSync'
import type { StockItem } from '../../types/stock'
import type { StockMasterItem } from '../../api/stocks'
import { fetchStageOverview } from '../../api/stage'
// SPEC-PRICE-BADGES-001: stageMap 확장 — 같은 응답 한 번에서 배지 묶음·임계값 메타를
// 함께 꺼낸다. 셀마다 추가 요청은 없다(REQ-PBG-014·AC-PBG-013).
import { chartBadgeFromStock } from '../../utils/priceBadges'
import { ChartCell } from './ChartCell'
import { ChartPagination } from './ChartPagination'
import { StockSearchBox } from './StockSearchBox'
// SPEC-SECTOR-EXPLORE-001 — 섹터 띠·점프·비교 모드. 같은 stage overview 응답과
// 목록 배열에서만 계산한다(새 요청 없음 — REQ-SEX-014).
import { SectorStrip } from './SectorStrip'
import type { SectorMetricBasis } from './SectorStrip'
import { SectorComparePanel } from './SectorComparePanel'
import type { SectorCompareRow } from './SectorComparePanel'
import { deriveSectorSegments, deriveSectorJumpOptions, jumpPageOf, sectorKeyOf } from './sectorSegments'
import type { GroupLevel } from '../../contexts/AnalysisParamsContext'
// SPEC-STAGE-MA-001 (REQ-S30-014, AC-S30-013) — ChartGrid도 전역 stageMa 를 직접 읽는다
// (Provider 안에서 렌더되면 첫 stage 조회부터 같은 기준이다).
import { useAnalysisParams } from '../../contexts/AnalysisParamsContext'
import type { SectorRankingResponse } from '../../types/market'
import './cellHighlight.css'

// ────────────────────────────────────────────────────────────
// Props 인터페이스
// ────────────────────────────────────────────────────────────

export interface ChartGridProps {
  /** AppContent에서 useScreen() 결과를 flat StockItem[]으로 전달 (REQ-PERF-001 핵심) */
  filterResults: StockItem[]
  /** 검색으로 주입된 종목 — filterResults에 없으면 prepend, 있으면 scroll+highlight (REQ-INTEGRATE-001) */
  injectedStock?: StockMasterItem | null
  /** StockSearchBox onSelect 콜백 — AppContent searchedStock state 업데이트 */
  onSelectStock: (stock: StockMasterItem) => void
  // ── SPEC-SECTOR-EXPLORE-001 선택(optional) prop ──
  // 없이 렌더하면(구 호출자) REQ-SEX-015 기본 동작: 띠 이름·개수·점프는 나오고
  // 지표는 "—", "이 섹터만 보기" 컨트롤은 그려지지 않는다.
  /** S1 섹터 순위 응답 — AppContent가 useMarket()으로 내려준다. null = 도착 전. */
  sectorRanking?: SectorRankingResponse | null
  /** 지표 기준(시장·기간)과 화면 시장 필터 불일치 판정 — AppContent가 만들어 내린다. */
  sectorMetricBasis?: SectorMetricBasis | null
  /** "이 섹터만 보기"/"전체 보기" — AppContent의 applyFilters 콜백(REQ-SEX-007·008). */
  onSectorFilter?: (sector: string | null) => void
  /** 현재 적용된 단일 섹터 조건(filters.sectors가 정확히 하나일 때 그 값, 아니면 null). */
  activeSectorFilter?: string | null
  // ── SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, 감사 D5) — 단위 전환은 props 전용.
  // ChartGrid는 컨텍스트 훅을 호출하지 않는다(AppContent.tsx:63-66 계약 — 공급자 없이
  // 렌더하는 기존 시험 4개가 throw하지 않게). 기본 'major'/no-op이라 구 호출자 불변.
  /** 그룹 단위 — AppContent가 useAnalysisParams()로 읽어 내려준다. */
  groupBy?: GroupLevel
  /** 도구줄 단위 토글이 부르는 콜백 — AppContent가 setGroupBy와 선택 초기화를 잇는다. */
  onGroupByChange?: (level: GroupLevel) => void
}

// ────────────────────────────────────────────────────────────
// StockMasterItem → StockItem 변환 (필수 필드만 채우고 나머지 null)
// ────────────────────────────────────────────────────────────

function masterToStockItem(master: StockMasterItem): StockItem {
  return {
    code: master.code,
    name: master.name,
    market: master.market,
    market_cap: null,
    sector_major: null,
    sector_minor: null,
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

// ────────────────────────────────────────────────────────────
// ChartGrid 내부 구현 (React.memo로 감싸서 export)
// ────────────────────────────────────────────────────────────

function ChartGridInner({
  filterResults,
  injectedStock = null,
  onSelectStock,
  sectorRanking,
  sectorMetricBasis = null,
  onSectorFilter,
  activeSectorFilter = null,
  groupBy = 'major',
  onGroupByChange,
}: ChartGridProps): React.ReactElement {
  const { activeTab } = useTab()
  const { intent } = useNavIntent()
  const { selectedIndex } = useNavigation()
  const listRef = useRef<VariableSizeList | null>(null)
  const [timeframe, setTimeframe] = useState<'daily' | 'weekly'>('daily')
  // SPEC-NEW-LISTING-STAGE-001 (REQ-NLS-013) — 값은 number | null 이다(신규 상장주).
  const [stageMap, setStageMap] = useState<Map<string, number | null>>(new Map())
  // SPEC-PRICE-BADGES-001 — 차트 셀 머리글 배지(code → 묶음)와 임계값 메타.
  const [badgeMap, setBadgeMap] = useState<Map<string, NonNullable<StockItem['price_badge']>>>(new Map())
  const [pbgThresholds, setPbgThresholds] = useState<Record<string, number> | null>(null)
  // SPEC-SECTOR-EXPLORE-001 — 비교 모드(기본 꺼짐, REQ-SEX-009)와 비교 표 값 map.
  const [compareOn, setCompareOn] = useState(false)
  const [compareMap, setCompareMap] = useState<Map<string, Omit<SectorCompareRow, 'name' | 'code'>>>(new Map())
  // aside 리뷰 F20(t43) — 점프(드롭다운)로 고른 섹터 기억. null = 기억 없음.
  const [jumpedSector, setJumpedSector] = useState<string | null>(null)
  const jumpedSectorPageRef = useRef<number | null>(null)

  // highlight 관련 ref
  const highlightTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // SPEC-STAGE-MA-001 (REQ-S30-014) — 전역 Stage 분류 기준(40주/30주). 같은 stage
  // 조회 지점이 이 값으로 조회하고 값이 바뀌면 다시 조회한다(AC-S30-013).
  const { stageMa } = useAnalysisParams()

  // @MX:ANCHOR: [AUTO] NavIntent focusStock consumer guard — ST-7 / TR-2 (REQ-SUX-012)
  // @MX:REASON: MarketOverview treemap click → chart-grid focusStock. 3-condition guard (target/activeTab/id).
  //   O-U6 결정: 그리드에 이미 있으면 scroll+highlight(중복 추가 금지), 없으면(데이터 한정) 추가 생략.
  //   기존 그리드를 교체하지 않는다.
  const navLastHandled = useRef<number | null>(null)
  const [focusCode, setFocusCode] = useState<string | null>(null)
  void selectedIndex // 향후 selection 동기화 예비 (현재 미사용)

  // Stage 데이터 1회 페치 (useScreen과 독립적 — REQ-PERF-001 위반 없음).
  // SPEC-PRICE-BADGES-001: 같은 응답에서 배지·메타도 함께 꺼낸다(페치 1회 불변).
  // REQ-DFR-003 — 데이터 갱신 신호 때 이 호출 지점이 1회 더 조회한다(AC-DFR-003).
  const dataVersion = useDataVersion()
  useEffect(() => {
    // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, AC-SMG-025) — 단위 전환 시 같은
    // 조회 지점이 group_by 를 바꿔 다시 받아온다. major/미지정은 두 번째 인자 없이
    // 호출한다(기존 URL 불변 — AC-SMG-014).
    // SPEC-STAGE-MA-001 (REQ-S30-014) — stageMa 가 30 일 때만 stage_ma 쿼리를 싣는다.
    fetchStageOverview(groupBy === 'minor' ? groupBy : undefined, stageMa)
      .then((data) => {
        // SPEC-NEW-LISTING-STAGE-001 (REQ-NLS-013) — stage 가 null(신규 상장주)인
        // 행도 받는다. Map 값은 null 허용이고 읽는 곳은 `?? null` 경로로 통과한다.
        const map = new Map<string, number | null>()
        const badges = new Map<string, NonNullable<StockItem['price_badge']>>()
        // SPEC-SECTOR-EXPLORE-001 — 같은 응답에서 비교 표 map을 함께 만든다
        // (REQ-SEX-014: 새 요청 없음). 구 백엔드면 dd_52w_pct·거래대금·과열 키가
        // 없다(undefined → null). aside 리뷰 I18(t43): 묶음 키를 종목명에서 code로
        // 바꿔 동명 종목이 뒤섞이지 않게 하고, 새 열 3값({value, reason} 그대로)을 더한다.
        const compare = new Map<string, Omit<SectorCompareRow, 'name' | 'code'>>()
        for (const stock of data.all_stocks) {
          map.set(stock.code, stock.stage ?? null)
          compare.set(stock.code, {
            stage: stock.stage ?? null,
            chg1w: stock.chg_1w ?? null,
            chg3m: stock.chg_3m ?? null,
            rs1m: stock.rs_1m ?? null,
            rs12m: stock.rs_12m ?? null,
            dd52w: stock.dd_52w_pct ?? null,
            avgTv5d: stock.avg_tv_5d ?? null,
            tvShareInGroup: stock.tv_share_in_group ?? null,
            fromSma50Pct: stock.overheat?.from_sma50_pct ?? null,
          })
          if (stock.overheat != null || stock.weekly30 != null) {
            badges.set(stock.code, chartBadgeFromStock(stock))
          }
        }
        setStageMap(map)
        setBadgeMap(badges)
        setCompareMap(compare)
        setPbgThresholds(data.pbg_thresholds ?? null)
      })
      .catch(() => {
        // Stage data is optional; chart grid works without it
      })
  }, [dataVersion, groupBy, stageMa])

  // filterResults에 stage 데이터 enrich
  const enrichedFilterResults = useMemo<StockItem[]>(
    () =>
      filterResults.map((stock) => ({
        ...stock,
        stage: stageMap.get(stock.code) ?? stock.stage ?? null,
        price_badge: badgeMap.get(stock.code) ?? stock.price_badge,
      })),
    [filterResults, stageMap, badgeMap],
  )

  // ────────────────────────────────────────────────────────
  // displayedStocks union 계산 (REQ-INTEGRATE-001~003)
  //
  // @MX:NOTE: [AUTO] injectedStock이 filterResults에 없으면 prepend,
  //   있으면 기존 배열 그대로 (scroll + highlight는 useEffect에서 처리).
  //   useMemo → injectedStock.code 기반 비교 (전체 object compare 불필요).
  // ────────────────────────────────────────────────────────
  const displayedStocks = useMemo<StockItem[]>(() => {
    if (!injectedStock) return enrichedFilterResults
    const alreadyPresent = enrichedFilterResults.some((s) => s.code === injectedStock.code)
    if (alreadyPresent) return enrichedFilterResults
    return [masterToStockItem(injectedStock), ...enrichedFilterResults]
  }, [injectedStock, enrichedFilterResults])

  const { currentPage, gridSize, totalPages, visibleStocks, goToPage, toggleGridSize } =
    useChartGrid(displayedStocks)

  // ────────────────────────────────────────────────────────
  // SPEC-SECTOR-EXPLORE-001 — 구간·칩·점프·비교 계산
  //
  // 구간 입력은 검색 주입 종목을 뺀 enrichedFilterResults(REQ-SEX-013)이고
  // 구간 위치는 이 목록 기준이라 밀리지 않는다. 오프셋(0 또는 1)은 점프 도착
  // 쪽 계산에서만 더한다(REQ-SEX-006 참고). 모든 값은 이미 받은 배열과 응답에서
  // 나오고 새 요청은 없다(REQ-SEX-014).
  // ────────────────────────────────────────────────────────
  const offset = displayedStocks.length - enrichedFilterResults.length
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-015, D2=A) — 구간·점프·비교가 모두 같은
  // 단위 키 함수(sectorKeyOf)를 통과한다. major(기본)는 종전과 같다(t43 보존 — REQ-SMG-017).
  const segments = useMemo(() => deriveSectorSegments(enrichedFilterResults, groupBy), [enrichedFilterResults, groupBy])
  const jumpOptions = useMemo(() => deriveSectorJumpOptions(enrichedFilterResults, groupBy), [enrichedFilterResults, groupBy])

  const pageChips = useMemo(() => {
    const start = currentPage * gridSize
    const end = start + gridSize - 1
    const order: string[] = []
    const onPageBySector = new Map<string, number>()
    for (const seg of segments) {
      const lo = Math.max(seg.first + offset, start)
      const hi = Math.min(seg.last + offset, end)
      if (hi < lo) continue
      if (!onPageBySector.has(seg.sector)) {
        onPageBySector.set(seg.sector, 0)
        order.push(seg.sector)
      }
      onPageBySector.set(seg.sector, (onPageBySector.get(seg.sector) ?? 0) + (hi - lo + 1))
    }
    // F20 — 점프로 고른 섹터 칩이 이 쪽에 있으면 맨 앞으로 옮긴다(나머지는 첫 출현 순서 유지).
    if (jumpedSector != null) {
      const at = order.indexOf(jumpedSector)
      if (at > 0) {
        order.splice(at, 1)
        order.unshift(jumpedSector)
      }
    }
    const totalBySector = new Map(jumpOptions.map((o) => [o.sector, o.total]))
    return order.map((sector) => ({
      sector,
      onPage: onPageBySector.get(sector) ?? 0,
      total: totalBySector.get(sector) ?? 0,
    }))
  }, [segments, jumpOptions, currentPage, gridSize, offset, jumpedSector])

  const handleSectorJump = useCallback(
    (sector: string) => {
      const option = jumpOptions.find((o) => o.sector === sector)
      if (!option) return
      // aside 리뷰 F20(t43) — 드롭다운으로 고른 섹터를 기억한다. 띠는 이 칩을 맨 앞에
      // 두고 강조하며, 비교 보기 대상도 이 섹터가 된다. 페이지 계산(jumpPageOf)은 그대로다.
      const targetPage = Math.max(
        0,
        Math.min(jumpPageOf(option.firstIndex, offset, gridSize), totalPages - 1),
      )
      setJumpedSector(sector)
      jumpedSectorPageRef.current = targetPage
      goToPage(targetPage)
    },
    [jumpOptions, offset, gridSize, totalPages, goToPage],
  )

  // F20 기억 지우기 — 점프 착지 쪽이 아닌 다른 방법(이전/다음 페이지, 필터 리셋,
  // 검색 주입 이동 등)으로 쪽이 바뀌면(현재 쪽 ≠ 착지 쪽) 기억을 지운다.
  useEffect(() => {
    if (jumpedSector == null) return
    if (jumpedSectorPageRef.current !== currentPage) {
      setJumpedSector(null)
      jumpedSectorPageRef.current = null
    }
  }, [currentPage, jumpedSector])

  // 섹터만 보기 적용·복원 뒤 첫 쪽(REQ-SEX-007·008, plan §B11 — 0은 항상 유효).
  const lastSectorFilterRef = useRef(activeSectorFilter)
  useEffect(() => {
    if (lastSectorFilterRef.current === activeSectorFilter) return
    lastSectorFilterRef.current = activeSectorFilter
    goToPage(0)
  }, [activeSectorFilter, goToPage])

  // 비교 대상 섹터 — F20(t43): 점프로 고른 섹터가 이 쪽에 있으면 그 섹터를 따른다.
  // 기억이 없거나(다른 방법으로 쪽을 넘김) 칩이 이 쪽에 없으면 기존대로 첫 (주입 아님)
  // 종목의 대분류(REQ-SEX-009).
  const compareSector = useMemo(() => {
    if (jumpedSector != null && pageChips.some((c) => c.sector === jumpedSector)) {
      return jumpedSector
    }
    const start = currentPage * gridSize
    const end = start + gridSize - 1
    for (const seg of segments) {
      const lo = Math.max(seg.first + offset, start)
      const hi = Math.min(seg.last + offset, end)
      if (hi >= lo) return seg.sector
    }
    return null
  }, [jumpedSector, pageChips, segments, currentPage, gridSize, offset])

  const compareRows = useMemo<SectorCompareRow[]>(() => {
    if (!compareOn || compareSector == null) return []
    return enrichedFilterResults
      .filter((stock) => sectorKeyOf(stock, groupBy) === compareSector)
      .map((stock) => {
        const v = compareMap.get(stock.code)
        return {
          code: stock.code,
          name: stock.name,
          stage: v?.stage ?? null,
          chg1w: v?.chg1w ?? null,
          chg3m: v?.chg3m ?? null,
          rs1m: v?.rs1m ?? null,
          rs12m: v?.rs12m ?? null,
          dd52w: v?.dd52w ?? null,
          avgTv5d: v?.avgTv5d ?? null,
          tvShareInGroup: v?.tvShareInGroup ?? null,
          fromSma50Pct: v?.fromSma50Pct ?? null,
        }
      })
  }, [compareOn, compareSector, enrichedFilterResults, compareMap, groupBy])

  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-014, AC-SMG-017) — 단위 전환 시 점프 기억을
  // 지운다. 이름 공간이 단위마다 다르고(7개 동명) 낡은 기억은 다른 단위의 칩을 잘못
  // 강조·비교한다. 페이지 ref 도 함께 지운다. t43 점프 기억 자체는 대분류 모드에서
  // 그대로다(REQ-SMG-017).
  const prevGroupByRef = useRef(groupBy)
  useEffect(() => {
    if (prevGroupByRef.current !== groupBy) {
      prevGroupByRef.current = groupBy
      setJumpedSector(null)
      jumpedSectorPageRef.current = null
    }
  }, [groupBy])

  // NavIntent focusStock consumer — 3-condition guard (target / activeTab / lastHandledId).
  useEffect(() => {
    if (!intent) return
    if (intent.target !== 'chart-grid') return
    if (activeTab !== 'chart-grid') return
    if (navLastHandled.current === intent.id) return
    navLastHandled.current = intent.id
    const focus = intent.payload.focusStock
    if (!focus) return
    // O-U6 결정: 이미 그리드에 있으면 scroll+highlight(중복 추가 금지); 없으면(이름만 수신, 데이터 한정) 추가 생략.
    const match = displayedStocks.find((s) => s.name === focus)
    if (match) setFocusCode(match.code)
  }, [intent, activeTab, displayedStocks])

  const { onPageChange } = useScrollSync(listRef)

  const handlePageChange = useCallback(
    (page: number): void => {
      goToPage(page)
      onPageChange(page)
    },
    [goToPage, onPageChange],
  )

  const toggleTimeframe = (): void => {
    setTimeframe((prev) => (prev === 'daily' ? 'weekly' : 'daily'))
  }

  // 키보드 페이지 이동
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent): void => {
      const tag = (e.target as HTMLElement).tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA') return
      if (e.key === 'ArrowLeft') {
        e.preventDefault()
        if (currentPage > 0) handlePageChange(currentPage - 1)
      } else if (e.key === 'ArrowRight') {
        e.preventDefault()
        if (currentPage < totalPages - 1) handlePageChange(currentPage + 1)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [currentPage, totalPages, handlePageChange])

  // ────────────────────────────────────────────────────────
  // injectedStock 변경 시 자동 scroll + highlight (REQ-INTEGRATE-002/003)
  //
  // @MX:NOTE: [AUTO] injectedStock 변경 → (1) 해당 페이지로 이동 (2) highlight class 추가
  //   (3) 2500ms 후 class 제거. cleanup: clearTimeout + classList.remove.
  //   prepend 케이스 (없는 종목): displayedStocks[0] → page 0 이동.
  //   scroll 케이스 (있는 종목): Math.floor(idx / gridSize) 페이지로 이동.
  // ────────────────────────────────────────────────────────
  useEffect(() => {
    if (!injectedStock) return

    // cleanup 이전 highlight
    if (highlightTimeoutRef.current) {
      clearTimeout(highlightTimeoutRef.current)
      highlightTimeoutRef.current = null
    }

    const targetIndex = displayedStocks.findIndex((s) => s.code === injectedStock.code)
    if (targetIndex < 0) return

    const targetPage = Math.floor(targetIndex / Math.max(1, gridSize))

    // AC-INTEGRATE-001: currentPage > 0 && prepend (index 0) → page 0
    // AC-INTEGRATE-002: 기존 종목 → 해당 page로 이동
    goToPage(targetPage)

    // highlight: data-highlight-target wrapper의 자식 .chart-cell에 className 적용.
    // @MX:WARN [AUTO] wrapper는 display: contents이므로 box-shadow가 wrapper에 적용되면 표시 안 됨.
    // @MX:REASON wrapper(display:contents)는 layout-invisible → CSS box-shadow는 box 있는 element에만
    //   적용. 따라서 wrapper의 자식 .chart-cell(border + display:flex)에 className 부착해야
    //   border-flash keyframes의 box-shadow가 시각적으로 보임.
    // DOM 업데이트 후 highlight 적용
    // setTimeout(0) 사용: jsdom에서 requestAnimationFrame이 실행되지 않을 수 있음
    const applyId = setTimeout(() => {
      const wrapper = document.querySelector(`[data-highlight-target="${injectedStock.code}"]`)
      const cell = wrapper?.querySelector('.chart-cell') ?? wrapper
      if (cell) {
        cell.classList.remove('cell-search-highlight')
        // reflow 강제 (animation restart)
        void (cell as HTMLElement).offsetWidth
        cell.classList.add('cell-search-highlight')

        highlightTimeoutRef.current = setTimeout(() => {
          cell.classList.remove('cell-search-highlight')
          highlightTimeoutRef.current = null
        }, 2500)
      }
    }, 0)

    return () => {
      clearTimeout(applyId)
      if (highlightTimeoutRef.current) {
        clearTimeout(highlightTimeoutRef.current)
        highlightTimeoutRef.current = null
        const wrapper = document.querySelector(`[data-highlight-target="${injectedStock.code}"]`)
        const cell = wrapper?.querySelector('.chart-cell') ?? wrapper
        cell?.classList.remove('cell-search-highlight')
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [injectedStock?.code])
  // M-2: dep을 injectedStock?.code로 축소.
  //   displayedStocks / gridSize / goToPage를 dep에 포함하면 stageMap async fetch(~500ms) 완료 시
  //   enrichedFilterResults → displayedStocks 변경으로 highlight가 재실행됨(timing race).
  //   injectedStock?.code만 감시하면 검색 변경 시만 정확히 1회 fire됨.

  const cols = gridSize === 4 ? 2 : 3
  const rows = gridSize === 4 ? 2 : 3

  // focusStock(focusCode) 변경 시 scroll + highlight (ST-7 / TR-2).
  // injectedStock highlight effect 와 별도 분리 — 기존 M-2 timing race 튜닝을 건드리지 않는다.
  useEffect(() => {
    if (!focusCode) return
    if (highlightTimeoutRef.current) {
      clearTimeout(highlightTimeoutRef.current)
      highlightTimeoutRef.current = null
    }
    const targetIndex = displayedStocks.findIndex((s) => s.code === focusCode)
    if (targetIndex < 0) return
    goToPage(Math.floor(targetIndex / Math.max(1, gridSize)))
    const applyId = setTimeout(() => {
      const wrapper = document.querySelector(`[data-focus-target="${focusCode}"]`)
      const cell = wrapper?.querySelector('.chart-cell') ?? wrapper
      if (cell) {
        cell.classList.remove('cell-search-highlight')
        void (cell as HTMLElement).offsetWidth
        cell.classList.add('cell-search-highlight')
        highlightTimeoutRef.current = setTimeout(() => {
          cell.classList.remove('cell-search-highlight')
          highlightTimeoutRef.current = null
        }, 2500)
      }
    }, 0)
    return () => {
      clearTimeout(applyId)
      if (highlightTimeoutRef.current) {
        clearTimeout(highlightTimeoutRef.current)
        highlightTimeoutRef.current = null
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focusCode])

  if (displayedStocks.length === 0) {
    return (
      <div className="chart-grid chart-grid--empty">
        <p className="empty-message">필터를 적용하여 종목을 검색하세요.</p>
      </div>
    )
  }

  return (
    <div className="chart-grid">
      <div className="chart-grid-toolbar">
        {/* REQ-SEARCH-001: 검색 박스 chart-grid-toolbar 좌측 배치 */}
        <StockSearchBox onSelect={onSelectStock} />
        <button
          type="button"
          className="grid-toggle-btn"
          onClick={toggleGridSize}
          aria-label={`Switch to ${gridSize === 4 ? '3×3' : '2×2'} grid`}
        >
          {gridSize === 4 ? '3×3' : '2×2'}
        </button>
        <button
          type="button"
          className="timeframe-toggle-btn"
          onClick={toggleTimeframe}
          aria-label={`Switch to ${timeframe === 'daily' ? 'weekly' : 'daily'} charts`}
        >
          {timeframe === 'daily' ? 'W' : 'D'}
        </button>
        <ChartPagination
          currentPage={currentPage}
          totalPages={totalPages}
          onPageChange={handlePageChange}
        />
        {/* SPEC-SECTOR-EXPLORE-001 REQ-SEX-005(확정 Q2=A·Q9=A) — 도구줄 섹터 점프 선택.
            섹터가 2개 미만이면 비활성. 옵션은 목록 순서대로 "이름 (개수)". */}
        <select
          className="sector-explore-jump-select"
          data-testid="sector-jump-select"
          aria-label="섹터로 이동"
          disabled={jumpOptions.length < 2}
          defaultValue=""
          onChange={(e) => {
            const sector = e.target.value
            if (sector !== '') handleSectorJump(sector)
            // 선택 뒤 초기화 — 같은 섹터를 다시 골라도 change가 다시 발화한다.
            e.target.value = ''
          }}
        >
          {jumpOptions.map((option) => (
            <option key={option.sector} value={option.sector}>
              {`${option.sector} (${option.total})`}
            </option>
          ))}
        </select>
        {/* SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, D3=A) — 도구줄 단위 토글.
            Sector Analysis 컨트롤 줄 토글과 같은 전역 상태(props로 받은
            onGroupByChange — ChartGrid는 컨텍스트 훅을 호출하지 않는다). */}
        {typeof onGroupByChange === 'function' && (
          <span className="group-toggle" data-testid="chart-grid-group-toggle">
            {(['major', 'minor'] as const).map((g) => (
              <button
                key={g}
                type="button"
                className={groupBy === g ? 'active' : undefined}
                data-testid={`chart-grid-group-toggle-${g}`}
                onClick={() => onGroupByChange(g)}
              >
                {g === 'major' ? '대분류' : '중분류'}
              </button>
            ))}
          </span>
        )}
        {/* REQ-SEX-009(확정 Q3=A) — 비교 토글(기본 꺼짐). 새 탭이 아니라 그리드 모드다. */}
        <button
          type="button"
          className="sector-explore-compare-toggle"
          data-testid="sector-compare-toggle"
          aria-pressed={compareOn}
          onClick={() => setCompareOn((prev) => !prev)}
        >
          비교 보기
        </button>
      </div>

      {/* SPEC-SECTOR-EXPLORE-001 REQ-SEX-002(확정 Q1=A) — 도구줄과 셀 영역 사이의
          섹터 띠. 빈 목록은 위 early return에서 걸러 띠도 그려지지 않는다. */}
      <SectorStrip
        chips={pageChips}
        ranking={sectorRanking}
        basis={sectorMetricBasis}
        onSectorFilter={onSectorFilter}
        activeSectorFilter={activeSectorFilter}
        focusSector={jumpedSector}
        // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-015, D1=A) — 랭킹에 없는 중분류(5개 미만
        // 제외) 칩의 "—" 툴팁 사유. major는 기존 문구 그대로(SectorStrip 기본값).
        notInRankingReason={groupBy === 'minor' ? '구성종목 5개 미만' : undefined}
      />

      {/* REQ-SEX-009(확정 Q3=A) — 토글이 켜졌을 때만 띠와 셀 사이에 비교 표.
          대상은 현재 쪽 첫 (주입 아님) 종목의 대분류 전체(확정 Q4=A)다. */}
      {compareOn && compareSector != null && (
        <SectorComparePanel sector={compareSector} rows={compareRows} />
      )}

      <div
        className="chart-grid-cells"
        style={{
          gridTemplateColumns: `repeat(${cols}, 1fr)`,
          gridTemplateRows: `repeat(${rows}, 1fr)`,
        }}
      >
        {visibleStocks.map((stock, slotIndex) => {
          const stockIndex = currentPage * gridSize + slotIndex
          // injectedStock과 일치하는 모든 경우 testid 부여 (prepend + scroll 모두)
          // AC-INTEGRATE-002: scroll 케이스에서도 data-testid="chart-cell-injected-{code}" 필요
          const isInjectedTarget = injectedStock?.code === stock.code
          const isInjectedPrepend =
            isInjectedTarget &&
            displayedStocks[0]?.code === stock.code &&
            !enrichedFilterResults.some((s) => s.code === stock.code)
          void isInjectedPrepend // 향후 prepend 전용 스타일링에 활용 가능

          const testId = isInjectedTarget
            ? `chart-cell-injected-${stock.code}`
            : undefined

          return (
            // data-highlight-target: highlight useEffect가 DOM 요소를 찾기 위한 marker
            // data-testid: 테스트용 — injected prepend cell 식별
            // @MX:WARN [AUTO] wrapper div는 layout-invisible (display: contents)로 둔다.
            // @MX:REASON 첫 fix(height: 100% + minHeight: 0)는 wrapper 자체 stretch는 되었으나,
            //   wrapper가 default `display: block` container라 자식 `.chart-cell`에게 부모 height를
            //   전달하지 못해 chart-cell-canvas height = 0이 유지됨. lightweight-charts가 0 height
            //   chart 인스턴스 생성 → 캔들 미표시.
            //   `display: contents`로 wrapper의 box를 layout 트리에서 제거 → `.chart-cell`이 직접
            //   CSS Grid item이 되어 chore base와 동일한 grid stretch 경로가 복원된다.
            //   DOM 노드는 유지되므로 data-highlight-target querySelector와 data-testid 모두 정상 작동.
            <div
              key={stock.code}
              style={{ display: 'contents' }}
              data-highlight-target={
                injectedStock?.code === stock.code ? stock.code : undefined
              }
              data-focus-target={focusCode === stock.code ? stock.code : undefined}
              data-testid={testId}
            >
              <ChartCell
                stock={stock}
                isSelected={selectedIndex === stockIndex}
                onClick={() => {
                  /* StockList click navigates; chart click just highlights */
                }}
                timeframe={timeframe}
                pbgThresholds={pbgThresholds}
                // REQ-DFR-016 (D5-셀=(a)) — 보이는 셀 판정과 신호를 셀에 전달한다.
                visible={activeTab === 'chart-grid'}
                dataVersion={dataVersion}
              />
            </div>
          )
        })}
      </div>
    </div>
  )
}

// React.memo로 감싸서 shallow equal 기반 cascade 차단
// filterResults reference 변경 시 cascade (의도), injectedStock 변경 시 cascade 1회 (의도)
export const ChartGrid = memo(ChartGridInner)
