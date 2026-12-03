import { useCallback, useEffect, useRef, useState } from 'react'
import type { ReactElement } from 'react'
import { useTab, useNavIntent } from '../../contexts/TabContext'
import { useSelection } from '../../contexts/SelectionContext'
import { useAnalysisParams } from '../../contexts/AnalysisParamsContext'
import { fetchStageOverview } from '../../api/stage'
import type { StageOverviewResponse, StageDistribution } from '../../types/stage'
import { StageDistributionBar } from './StageDistributionBar'
import { StockTable } from './StockTable'
import { useCollapseLevel } from './useCollapseLevel'
import { buildQueryKey, useQuery } from '../../contexts/DataLoadContext'
import { DataStatusBar } from '../common/DataStatusBar'
import { EmptyStateWithCause } from '../common/EmptyStateWithCause'
import { filterCandidates } from './stockFilter'
import { WeakBaseListBar } from './WeakBaseListBar'
import type { WeakBaseListId } from './WeakBaseListBar'
import { usePublishVisibleCount } from '../../contexts/ScreenContext'
import { useThemeTags } from './useThemeTags'
import { ThemeTagsCollectBar } from './ThemeTagsCollectBar'

// 백엔드 미응답 시 재시도 설정 (2초, 4초, 8초) — §1.2 보존 8. M6 부터 실제 백오프는
// DataLoadContext.RETRY_DELAYS_MS 가 수행하며, 이 상수는 같은 값을 유지한다(계약 공유).
export const RETRY_DELAYS_MS = [2000, 4000, 8000]

// 봉투 → 조회 메타 (AC-SUX-037).
const stageMeta = (d: StageOverviewResponse) => ({
  asOfDate: d.as_of_date ?? null,
  asOfIsPartialWeek: d.as_of_is_partial_week ?? false,
  gridVersion: d.grid_version ?? null,
})

// @MX:NOTE: [AUTO] StockExplorer is the container for SPEC-TOPDOWN-001E Stock Explorer tab
// Fetches /api/stage/overview, manages stage/sector filters, and handles cross-tab navigation

export function StockExplorer(): ReactElement {
  const { activeTab } = useTab()
  const { intent, navigate } = useNavIntent()
  // SM-5/SM-6: selectedSector·sectorScopeFollow 는 전역 SelectionContext 소유 (02 §3.3).
  const { selectedSector, sectorScopeFollow, setSectorScopeFollow } = useSelection()
  // AC-SUX-018: 시장은 헤더 단일 인스턴스(AnalysisParamsContext) 소유. 종목 표 모집단에 실제로 적용된다.
  const { market, setMarket, groupBy, stageMa, setStageMa } = useAnalysisParams()
  const publishVisibleCount = usePublishVisibleCount()
  // AC-SUX-033/034/035/036: 공용 조회 계층(TTL + 2/4/8초 백오프 + stale-but-showing).
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-013, AC-SMG-025) — 질의 키에 groupBy 를 넣어
  // 단위 전환 시 재조회·캐시 분리(같은 이름의 대분류/중분류가 캐시를 공유하지 않게).
  // SPEC-STAGE-MA-001 (REQ-S30-014, AC-S30-012) — 질의 키·호출 인자에 stageMa 를 넣어
  // 40주/30주 전환 시 재조회한다(세 화면이 같은 전역 값을 쓴다).
  const query = useQuery<StageOverviewResponse>(
    buildQueryKey('stage-overview', { groupBy, stageMa }),
    useCallback(() => fetchStageOverview(groupBy, stageMa), [groupBy, stageMa]),
    // §1.2 보존 8: 백오프 간격은 이 모듈의 RETRY_DELAYS_MS(2/4/8초)를 그대로 쓴다.
    { enabled: activeTab === 'stock-explorer', panel: '종목 탐색', meta: stageMeta, retryDelays: RETRY_DELAYS_MS },
  )
  const data = query.data
  const loading = query.loading
  const error = query.error
  // AC-SUX-030: 'unclassified' 세그먼트 클릭 지원을 위해 stageFilter 타입 확장.
  const [stageFilter, setStageFilter] = useState<number | 'unclassified' | null>(null)
  // sectorFilter 는 지역 상태가 아니다 — 스코프 추종 토글이 true 일 때만 전역 selectedSector 로 필터 (AC-SUX-007).
  const sectorFilter = sectorScopeFollow ? selectedSector : null
  // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-012 (D1=A) — 목록 칩 상태. 기본은 꺼짐(null)이고
  // 꺼진 상태의 표·열·푸터는 이 SPEC 이전과 같다(REQ-WBL-016).
  const [weakBaseList, setWeakBaseList] = useState<WeakBaseListId | null>(null)
  const [selectedStocks, setSelectedStocks] = useState<Set<string>>(new Set())
  // @MX:NOTE: 행이 아니라 컨테이너가 태그를 넘긴다 — 웨이브 3 전례(pbg_thresholds 미전달), AC-TTG-010
  const themeTags = useThemeTags(activeTab === 'stock-explorer')

  // TR-16 (REQ-SUX-013 / AC-SUX-015): 모집단(selectedSector) 변경 시 selectedStocks 초기화.
  //   render-time adjustment 패턴(React 권장) — effect 내 setState lint 회피.
  //   Stage 필터 변경(TR-10/11)은 별도 state 이므로 여기서 건드리지 않는다.
  const [prevSector, setPrevSector] = useState<string | null>(selectedSector)
  if (selectedSector !== prevSector) {
    setPrevSector(selectedSector)
    setSelectedStocks(new Set())
  }

  // NavIntent consumer (stock-explorer target) — TR-4/TR-9 진입 시 selectedStocks 초기화.
  //   3-condition guard (target / activeTab / lastHandledId); 전역 clear 없음 (AC-SUX-005).
  const navLastHandled = useRef<number | null>(null)
  useEffect(() => {
    if (!intent) return
    if (intent.target !== 'stock-explorer') return
    if (activeTab !== 'stock-explorer') return
    if (navLastHandled.current === intent.id) return
    navLastHandled.current = intent.id
    // TR-16: 인구 변동 진입(TR-4 상세패널 버튼 / TR-9 종목버블) → selectedStocks 초기화.
    setSelectedStocks(new Set())
  }, [intent, activeTab])

  const handleStockSelect = (code: string) => {
    setSelectedStocks((prev) => {
      const next = new Set(prev)
      if (next.has(code)) {
        next.delete(code)
      } else {
        next.add(code)
      }
      return next
    })
  }

  const handleSelectAll = (codes: string[]) => {
    if (codes.length === 0) {
      // 전체 해제
      setSelectedStocks(new Set())
    } else {
      // 전체 선택
      setSelectedStocks(new Set(codes))
    }
  }

  const handleViewCharts = () => {
    navigate({ target: 'chart-grid', payload: { stockCodes: [...selectedStocks] } })
  }

  const handleStageClick = (stage: string | null) => {
    // Map segment key (stage1/stage2/.../unclassified) to stageFilter value
    if (stage === null) {
      setStageFilter(null)
      return
    }
    // AC-SUX-030: 미분류 세그먼트 → 'unclassified'
    if (stage === 'unclassified') {
      setStageFilter('unclassified')
      return
    }
    // Map distribution bar keys to API stage integer values
    const stageMap: Record<string, number> = {
      stage1: 1,
      stage2: 2,
      stage3: 3,
      stage4: 4,
    }
    setStageFilter(stageMap[stage] ?? null)
  }

  // Derive activeStage key from current stageFilter
  const activeStageKey = stageFilter === 'unclassified'
    ? 'unclassified'
    : stageFilter !== null
      ? Object.entries({
          stage1: 1,
          stage2: 2,
          stage3: 3,
          stage4: 4,
        } as Record<string, number>).find(([, v]) => v === stageFilter)?.[0] ?? null
      : null

  // AC-SUX-029 (REQ-SUX-027): sectorScopeFollow 시 선택 섹터의 by_sector 분포를 사용 —
  // 헤더에 섹터명·종목수 표기, 세그먼트 합 = 표 행 수(모집단 일치).
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-016, R6) — 중분류 모드에서는 by_sector(대분류
  // 단위로 남는다 — 범위 밖)에서 중분류 이름을 찾지 않고, 같은 모집단의 행을 직접 세서
  // 분포를 만든다. 대분류 모드는 기존 조회 그대로다.
  const sectorDistribution: StageDistribution | null = (() => {
    if (!data || !sectorFilter) return null
    if (groupBy === 'minor') {
      const rows = (data.all_stocks?.length ? data.all_stocks : data.stage2_candidates)
        .filter((c) => (c.sector_minor ?? '') === sectorFilter)
        .filter((c) => market === 'all' ? true : (c.market ?? '').toLowerCase() === market)
      const dist = {
        stage1: 0, stage2: 0, stage3: 0, stage4: 0,
        unclassified_count: 0, total: rows.length,
      }
      for (const r of rows) {
        if (r.stage === 1) dist.stage1 += 1
        else if (r.stage === 2) dist.stage2 += 1
        else if (r.stage === 3) dist.stage3 += 1
        else if (r.stage === 4) dist.stage4 += 1
        else dist.unclassified_count += 1
      }
      return dist
    }
    const entry = data.by_sector?.find((s) => s.sector === sectorFilter)
    if (!entry) return null
    return {
      stage1: entry.stage1,
      stage2: entry.stage2,
      stage3: entry.stage3,
      stage4: entry.stage4,
      unclassified_count: entry.unclassified_count,
      total: entry.total ?? entry.stage1 + entry.stage2 + entry.stage3 + entry.stage4 + (entry.unclassified_count ?? 0),
    }
  })()

  // AC-SUX-061 (REQ-SUX-058): 종목 표 폭 측정 → 열 접기 단계.
  const tableWrapperRef = useRef<HTMLDivElement>(null)
  const collapseLevel = useCollapseLevel(tableWrapperRef)

  // 표에 실제로 보이는 행 — 표(StockTable)와 같은 술어(stockFilter.ts)를 통과한 집합이다.
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-016) — 중분류 모드는 sector_minor 로 거른다.
  const visibleRows = data
    ? filterCandidates(
        data.all_stocks?.length ? data.all_stocks : data.stage2_candidates,
        { stageFilter, sectorFilter, sectorLevel: groupBy, marketFilter: market, weakBaseList },
      )
    : null

  // 푸터(StatusBar)가 읽을 수 있도록 보이는 모집단 수를 게시한다. 이 탭이 활성이 아니거나
  // 데이터가 없으면 null 을 게시해 푸터가 스크리닝 전체 수로 되돌아가게 한다.
  const explorerActive = activeTab === 'stock-explorer'
  const publishedCount = explorerActive && visibleRows ? visibleRows.length : null
  useEffect(() => {
    publishVisibleCount(publishedCount)
  }, [publishedCount, publishVisibleCount])
  useEffect(() => () => publishVisibleCount(null), [publishVisibleCount])

  // AC-SUX-035: 표시할 데이터가 아예 없을 때만 자리 표시자를 렌더한다.
  // 재조회(refetching) 중에는 아래 본문이 그대로 유지된다 — 표가 사라지지 않는다.
  if (!data) {
    return (
      <div className="stock-explorer">
        <DataStatusBar
          screen="stock-explorer"
          asOfDate={query.asOfDate}
          asOfIsPartialWeek={query.asOfIsPartialWeek}
          refetching={query.refetching}
          error={error}
          staleAsOf={query.staleAsOf}
          onRetry={query.retry}
        />
        {loading
          ? <div className="stock-explorer-loading">Loading...</div>
          : <div className="stock-explorer-empty">No data available</div>}
      </div>
    )
  }

  return (
    <div className="stock-explorer">
      {/* SN-4: 기준일 배지 + ⟳ 새로고침 상설 (AC-SUX-037) */}
      <DataStatusBar
        screen="stock-explorer"
        asOfDate={query.asOfDate}
        asOfIsPartialWeek={query.asOfIsPartialWeek}
        refetching={query.refetching}
        error={error}
        staleAsOf={query.staleAsOf}
        onRetry={query.retry}
      />

      {/* Toolbar */}
      <div className="stock-explorer-toolbar">
        <div className="stock-explorer-toolbar-left">
          {sectorFilter && (
            <span className="sector-filter-chip">
              {sectorFilter}
              <button
                type="button"
                // AC-SUX-007 (TR-12): 칩 × → sectorScopeFollow=false (selectedSector는 유지).
                //   TR-16: 모집단 변경(전체)이므로 selectedStocks 초기화.
                onClick={() => {
                  setSectorScopeFollow(false)
                  setSelectedStocks(new Set())
                }}
                aria-label={`Remove sector filter ${sectorFilter}`}
              >
                ×
              </button>
            </span>
          )}
        </div>
        <div className="stock-explorer-toolbar-right">
          <span className="selected-count">
            {selectedStocks.size > 0 && `${selectedStocks.size} selected`}
          </span>
          <button
            type="button"
            className="view-charts-btn"
            disabled={selectedStocks.size === 0}
            onClick={handleViewCharts}
            aria-label="View Charts"
          >
            View Charts
          </button>
        </div>
      </div>

      <ThemeTagsCollectBar themeTags={themeTags} />

      {/* SPEC-WEAK-BASE-LISTS-001 REQ-WBL-012 (D1=A) — 목록 선택 칩. 응답 메타가
          없으면 칩 바는 렌더되지 않는다(선택 필드). 컨테이너가 응답의 메타를 실제로
          넘긴다 — 웨이브 3 전례(pbg_thresholds 미전달) 재발 방지(AC-WBL-013). */}
      <WeakBaseListBar
        weakBaseThresholds={data.weak_base_thresholds ?? null}
        activeList={weakBaseList}
        onListChange={setWeakBaseList}
      />


      {/* Stage distribution bar — AC-SUX-029: sectorScopeFollow 시 선택 섹터 분포(by_sector) 사용 */}
      {/* SPEC-STAGE-MA-001 (REQ-S30-014) — 토글(40주/30주)을 헤더에 배선한다. 컨테이너가
          전역 stageMa·setStageMa 를 실제로 넘긴다(부모 배선 규칙 — AC-S30-012). */}
      <StageDistributionBar
        distribution={sectorDistribution ?? data.distribution}
        activeStage={activeStageKey}
        onStageClick={handleStageClick}
        headerLabel={
          sectorDistribution
            ? `${sectorFilter} · ${sectorDistribution.total}종목`
            : undefined
        }
        stageMa={stageMa}
        onStageMaChange={setStageMa}
      />

      {/* AC-SUX-054 (ER-3): 결과 0건이면 원인(활성 필터 3개)과 해제 액션을 함께 보여준다 */}
      {(visibleRows?.length ?? 0) === 0 && (
        <EmptyStateWithCause
          filters={[
            stageFilter !== null
              ? { label: `Stage ${stageFilter === 'unclassified' ? '미분류' : stageFilter}`, actionLabel: '[Stage 필터 해제]', onClear: () => setStageFilter(null) }
              : null,
            market !== 'all'
              ? { label: `시장 ${market.toUpperCase()}`, actionLabel: '[시장 전체로]', onClear: () => setMarket('all') }
              : null,
            sectorFilter
              ? { label: `섹터 ${sectorFilter}`, actionLabel: '[섹터 스코프 해제]', onClear: () => setSectorScopeFollow(false) }
              : null,
            // SPEC-WEAK-BASE-LISTS-001 (REQ-WBL-012) — 목록 칩이 막은 조건도 이름으로 보인다.
            weakBaseList
              ? { label: weakBaseList === 'collapsed' ? '무너진 옛 주도주' : '베이스 후보', actionLabel: '[목록 칩 해제]', onClear: () => setWeakBaseList(null) }
              : null,
          ]}
        />
      )}

      {/* Stock table — use all_stocks for full stage coverage, fallback to stage2_candidates */}
      {/* 표 래퍼는 flex 열의 잔여 높이를 차지해야 한다 — 이 div 가 블록으로 남으면
          안쪽 .stock-table-wrapper 의 flex:1 이 무효가 되어 표가 전체 높이로 펼쳐지고
          .stock-explorer 의 overflow:hidden 에 잘려 스크롤이 사라진다. */}
      <div ref={tableWrapperRef} className="stock-table-fill">
        <StockTable
          candidates={data.all_stocks?.length ? data.all_stocks : data.stage2_candidates}
          stageFilter={stageFilter}
          sectorFilter={sectorFilter}
          sectorLevel={groupBy}
          marketFilter={market}
          onStockSelect={handleStockSelect}
          onSelectAll={handleSelectAll}
          selectedStocks={selectedStocks}
          collapseLevel={collapseLevel}
          pbgThresholds={data.pbg_thresholds ?? null}
          themeTags={themeTags}
          // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-012/013 — 목록 칩 상태와 임계값 메타를
          // 표에 실제로 넘긴다(컨테이너 렌더 규칙). weak_base 값은 candidates 안에
          // 실려 같이 온다.
          weakBaseList={weakBaseList}
          weakBaseThresholds={data.weak_base_thresholds ?? null}
          // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/010) — stage 응답 루트의 1W 정의·구간을
          // 표에 넘긴다(컨테이너 렌더 규칙 — 응답 필드는 컨테이너가 자식에게 전달).
          w1Definition={data}
        />
      </div>
    </div>
  )
}
