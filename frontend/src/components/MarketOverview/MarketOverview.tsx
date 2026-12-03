import { useEffect, useState } from 'react'
import type { ReactElement } from 'react'
import { useMarket } from '../../contexts/MarketContext'
import { useDataVersion } from '../../contexts/DataLoadContext'
import { useNavIntent } from '../../contexts/TabContext'
import { useSelection } from '../../contexts/SelectionContext'
// SPEC-STAGE-MA-001 (REQ-S30-014, AC-S30-013) — MarketOverview도 전역 stageMa 를 읽는다.
import { useAnalysisParams } from '../../contexts/AnalysisParamsContext'
import { fetchStageOverview } from '../../api/stage'
import { MarketPhaseCard } from './MarketPhaseCard'
import { BreadthChart } from './BreadthChart'
import { MiniHeatmap } from './MiniHeatmap'
import { TreemapHeatmap } from './TreemapHeatmap'
import { WeeklyHighlights } from './WeeklyHighlights'

// @MX:ANCHOR: [AUTO] MarketOverview is the top-level container for the Market Overview tab
// @MX:REASON: Consumes MarketContext and TabContext; composed of 4 child components; high fan_in expected from AppContent

type HeatmapView = 'mini' | 'treemap'

export function MarketOverview(): ReactElement {
  const { overview, sectorRanking, loading, error } = useMarket()
  const { navigate } = useNavIntent()
  const { selectSector } = useSelection()

  // R7: Fetch Stage 2 count for WeeklyHighlights
  const [stage2Count, setStage2Count] = useState<number | null>(null)

  // 히트맵 뷰 전환 상태 (mini: 기존 그리드, treemap: 전체 트리맵)
  const [heatmapView, setHeatmapView] = useState<HeatmapView>('mini')

  // REQ-DFR-003 — 데이터 갱신 신호(dataVersion)에 이 탑재 시 1회 조회를 다시 맺는다.
  // 첫 값 0은 마운트 조회와 겹치고, 신호 때 정확히 1회 더 조회한다(AC-DFR-003).
  const dataVersion = useDataVersion()
  // SPEC-STAGE-MA-001 (REQ-S30-014) — 시장 요약의 Stage 2 숫자도 전역 기준을 따른다.
  const { stageMa } = useAnalysisParams()

  useEffect(() => {
    // stageMa 가 30 일 때만 stage_ma 쿼리를 싣는다(REQ-S30-012).
    fetchStageOverview(undefined, stageMa)
      .then((data) => setStage2Count(data.distribution.stage2))
      .catch(() => { /* non-critical: leave as null */ })
  }, [dataVersion, stageMa])

  if (loading) {
    return <div className="market-overview-loading">Loading market data...</div>
  }

  if (error || !overview) {
    return <div className="market-overview-error">Failed to load market data</div>
  }

  // TR-3 / SM-4: heatmap sector click → sector selection writes to SelectionContext
  // (sectorName is NOT carried in NavIntent payload — REQ-SUX-005), then switch tab.
  const handleSectorClick = (sectorName: string): void => {
    selectSector(sectorName)
    navigate({ target: 'sector-analysis' })
  }

  // ST-7 / TR-2: treemap stock click → chart-grid focusStock consumer (REQ-SUX-012).
  // (Formerly passed a write-only `{ stockName }` → TS2353; focusStock is now a typed payload field.)
  const handleStockClick = (stockName: string): void => {
    navigate({ target: 'chart-grid', payload: { focusStock: stockName } })
  }

  return (
    <div className="market-overview">
      <MarketPhaseCard
        kospiClose={overview.kospi.close}
        kospiChg1w={overview.kospi.chg_1w}
        kosdaqClose={overview.kosdaq?.close ?? null}
        kosdaqChg1w={overview.kosdaq?.chg_1w ?? null}
        phase={overview.cycle.phase}
        choppy={overview.cycle.choppy}
        confidence={overview.cycle.confidence}
        regime={overview.regime ?? null}
        // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/011) — 응답 루트의 지수 1W 정의·구간.
        w1Definition={overview}
      />
      {/* F22 — 범례(상단 숫자)는 진행 중인 주 현재 값(breadth.kospi)을 읽고, 기준일은
          응답 루트의 w1_window_end(일봉 t−5 창 마지막 거래일)를 넘긴다. 차트 선은
          완료된 주 이력(history) 그대로다. */}
      <BreadthChart
        history={overview.breadth_history}
        current={overview.breadth.kospi}
        basisDate={overview.w1_window_end ?? null}
      />
      <div className="market-overview-bottom">
        <div className="heatmap-container">
          <div className="heatmap-toggle">
            <button
              className={heatmapView === 'mini' ? 'active' : undefined}
              onClick={() => setHeatmapView('mini')}
            >
              Mini
            </button>
            <button
              className={heatmapView === 'treemap' ? 'active' : undefined}
              onClick={() => setHeatmapView('treemap')}
            >
              Treemap
            </button>
          </div>
          {heatmapView === 'mini' ? (
            <MiniHeatmap
              sectors={sectorRanking?.sectors ?? []}
              onSectorClick={handleSectorClick}
              // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012) — ranking 응답 루트의 섹터 1W 정의·구간.
              w1Definition={sectorRanking}
            />
          ) : (
            <TreemapHeatmap
              period="1w"
              onStockClick={handleStockClick}
            />
          )}
        </div>
        <WeeklyHighlights
          phase={overview.cycle.phase}
          choppy={overview.cycle.choppy}
          sectors={sectorRanking?.sectors ?? []}
          stage2Count={stage2Count}
          sectorAlerts={overview.sector_alerts}
        />
      </div>
    </div>
  )
}
