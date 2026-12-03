import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactElement } from 'react'
import { useTab } from './contexts/TabContext'
import { useNavIntent } from './contexts/TabContext'
import { useScreen } from './contexts/ScreenContext'
import { useMarket } from './contexts/MarketContext'
import { useAnalysisParams } from './contexts/AnalysisParamsContext'
import type { GroupLevel } from './contexts/AnalysisParamsContext'
import { useSelection } from './contexts/SelectionContext'
import { DEFAULT_SCREEN_REQUEST } from './types/filter'
import type { StockItem } from './types/stock'
import type { StockMasterItem } from './api/stocks'
import type { SectorMetricBasis } from './components/ChartGrid/SectorStrip'
import { TabNavigation } from './components/TabNavigation/TabNavigation'
import { ContextBar } from './components/ContextBar/ContextBar'
import { FilterBar } from './components/FilterBar/FilterBar'
import { ChartGrid } from './components/ChartGrid/ChartGrid'
import { StockList } from './components/StockList/StockList'
import { StatusBar } from './components/StatusBar/StatusBar'
import { MarketOverview } from './components/MarketOverview/MarketOverview'
import { SectorAnalysis } from './components/SectorAnalysis/SectorAnalysis'
import { StockExplorer } from './components/StockExplorer/StockExplorer'
import { ThemeAnalysis } from './components/ThemeAnalysis/ThemeAnalysis'

// @MX:NOTE: [AUTO] AppContent는 TabContext 소비를 위해 App에서 분리됨.
//   searchedStock state lift: StockSearchBox → AppContent → ChartGrid prop drilling.
//   REQ-PERF-001: useScreen().results를 filterResults로 flatten하여 prop 전달.
//   → React.memo(ChartGrid) shallow equal로 ScreenContext cascade 차단 가능.

export function AppContent(): ReactElement {
  const { activeTab } = useTab()
  const { intent } = useNavIntent()
  const { applyFilters, filters, results } = useScreen()

  // searchedStock: StockSearchBox onSelect 결과 — ChartGrid injectedStock으로 전달
  const [searchedStock, setSearchedStock] = useState<StockMasterItem | null>(null)

  // NavIntent consumer (chart-grid target) — StockExplorer "View Charts" 버튼이 보낸 stockCodes 적용.
  // 3-condition guard (target / activeTab / lastHandledId); 전역 clear 호출 없음 (AC-SUX-005, REQ-SUX-004).
  const lastHandled = useRef<number | null>(null)
  useEffect(() => {
    if (!intent) return
    if (intent.target !== 'chart-grid') return
    if (activeTab !== 'chart-grid') return
    if (lastHandled.current === intent.id) return
    lastHandled.current = intent.id
    const codes = intent.payload.stockCodes
    if (codes && codes.length) {
      void applyFilters({ ...DEFAULT_SCREEN_REQUEST, codes })
    }
  }, [intent, activeTab, applyFilters])

  // REQ-PERF-001: useScreen().results를 flat StockItem[]으로 변환
  // useMemo: results reference가 바뀔 때만 재계산
  const filterResults: StockItem[] = useMemo(
    () => results?.sectors.flatMap((s) => s.stocks) ?? [],
    [results],
  )

  // onSelectStock: ChartGrid → AppContent searchedStock state 업데이트
  const handleSelectStock = useCallback((stock: StockMasterItem) => {
    setSearchedStock(stock)
  }, [])

  // ── SPEC-SECTOR-EXPLORE-001 — ChartGrid에 내릴 섹터 지표·기준·필터 콜백 ──
  // ChartGrid는 useMarket()/useAnalysisParams()/useScreen()을 호출하지 않는다
  // (plan §A.3 — 공급자 없이 ChartGrid을 렌더하는 기존 테스트 4개가 throw하지 않게).

  // 지표 기준 라벨 + 화면 시장 필터 불일치(REQ-SEX-004, 확정 Q5=A).
  // 정규화: markets가 비었거나 KOSPI·KOSDAQ 둘 다면 all, 하나면 소문자.
  const { sectorRanking } = useMarket()
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, D3=A) — 전역 단위 상태를 읽어
  // ChartGrid에 props로 내려준다(ChartGrid는 컨텍스트 훅을 호출하지 않는다 — 아래 주석 계약).
  const { market, period, groupBy, setGroupBy } = useAnalysisParams()
  const sectorMetricBasis = useMemo<SectorMetricBasis>(() => {
    const markets = filters.markets ?? []
    const both = markets.includes('KOSPI') && markets.includes('KOSDAQ')
    const screenMarket = markets.length === 0 || both
      ? 'all'
      : (markets[0] === 'KOSPI' ? 'kospi' : 'kosdaq')
    return { market, period, screenMarket, mismatch: screenMarket !== market }
  }, [filters.markets, market, period])

  // 현재 적용된 단일 섹터 조건(REQ-SEX-008) — 원시값이라 ChartGrid memo를 깨지 않는다(B3).
  // sectors는 타입상 필수지만 일부 호출자가 부분 객체를 넘기므로(null 병합) 방어한다.
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-016) — 중분류 모드의 단일 조건은
  // sector_minors 하나를 읽는다(두 키가 동시에 1개일 일은 없다 — 아래 콜백이 단위별로만 쓴다).
  const sectorsFilter = filters.sectors ?? []
  const minorsFilter = filters.sector_minors ?? []
  const activeSectorFilter = sectorsFilter.length === 1
    ? sectorsFilter[0]
    : minorsFilter.length === 1 ? minorsFilter[0] : null

  // "이 섹터만 보기"/"전체 보기"(REQ-SEX-007·008) — applyFilters 외 의존이 없는
  // 안정 콜백(plan §B3). 현재 필터와 이전 섹터 조건은 ref로 읽는다. 복원 섹터는
  // 단일 섹터 보기로 들어가기 직전의 조건이고, 이 컨트롤을 거치지 않았으면 빈 배열.
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-016, D2=A) — 중분류 모드는 sector_minors 로
  // 걸고 복원한다(REQ-SUX-054 철회 번복 — 클라이언트 술어는 stockFilter가, 서버 조건은
  // /api/screen의 sector_minors가 받는다).
  const filtersRef = useRef(filters)
  const prevSectorsRef = useRef<string[]>([])
  const onSectorFilter = useCallback((sector: string | null) => {
    const current = filtersRef.current
    if (groupBy === 'minor') {
      if (sector != null) {
        const now = current.sector_minors ?? []
        if (now.length === 1 && now[0] === sector) return
        prevSectorsRef.current = now
        void applyFilters({ ...current, sector_minors: [sector] })
      } else {
        void applyFilters({ ...current, sector_minors: prevSectorsRef.current })
      }
      return
    }
    if (sector != null) {
      // 이미 그 섹터만 보는 중이면 직전 조건을 덮어쓰지 않는다 — 덮으면 전체 보기가
      // 같은 섹터를 복원해 무반응이 된다(2026-12-03 화면 확인에서 재현).
      const now = current.sectors ?? []
      if (now.length === 1 && now[0] === sector) return
      prevSectorsRef.current = now
      void applyFilters({ ...current, sectors: [sector] })
    } else {
      void applyFilters({ ...current, sectors: prevSectorsRef.current })
    }
  }, [applyFilters, groupBy])
  useEffect(() => {
    filtersRef.current = filters
  }, [filters])

  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-014, AC-SMG-017) — 단위 전환 시 선택 상태를
  // 초기화한다: 전역 selectedSector(이름만 저장하는 단일 슬롯 — 이름 공간이 단위마다
  // 다르다), ChartGrid의 점프 기억은 ChartGrid 내부 effect가 지우고, 활성 섹터 필터는
  // 여기서 해제한다. 두 키를 모두 비워 대분류·중분류 잔여 조건을 남기지 않는다.
  const { clearSector } = useSelection()
  const handleGroupByChange = useCallback((level: GroupLevel) => {
    setGroupBy(level)
    clearSector()
    const current = filtersRef.current
    const hadFilter = (current.sectors?.length ?? 0) > 0 || (current.sector_minors?.length ?? 0) > 0
    if (hadFilter) {
      prevSectorsRef.current = []
      void applyFilters({ ...current, sectors: [], sector_minors: [] })
    }
  }, [setGroupBy, clearSector, applyFilters])

  return (
    <div className="app">
      <TabNavigation />
      <ContextBar />

      {/* Tab content panels - all mounted, visibility toggled via CSS */}
      <div className="tab-content" style={{ display: activeTab === 'market-overview' ? 'flex' : 'none' }}>
        <MarketOverview />
      </div>

      <div className="tab-content" style={{ display: activeTab === 'sector-analysis' ? 'flex' : 'none' }}>
        <SectorAnalysis />
      </div>

      <div className="tab-content" style={{ display: activeTab === 'stock-explorer' ? 'flex' : 'none' }}>
        <StockExplorer />
      </div>

      {/* Chart Grid tab - default active; preserves existing FilterBar + ChartGrid + StockList layout */}
      <div className="tab-content" style={{ display: activeTab === 'chart-grid' ? 'flex' : 'none' }}>
        <FilterBar onReset={() => setSearchedStock(null)} />
        <main className="app-main">
          <ChartGrid
            filterResults={filterResults}
            injectedStock={searchedStock}
            onSelectStock={handleSelectStock}
            sectorRanking={sectorRanking}
            sectorMetricBasis={sectorMetricBasis}
            onSectorFilter={onSectorFilter}
            activeSectorFilter={activeSectorFilter}
            groupBy={groupBy}
            onGroupByChange={handleGroupByChange}
          />
          <StockList />
        </main>
      </div>

      <div className="tab-content" style={{ display: activeTab === 'theme-analysis' ? 'flex' : 'none' }}>
        <ThemeAnalysis />
      </div>

      <StatusBar />
    </div>
  )
}
