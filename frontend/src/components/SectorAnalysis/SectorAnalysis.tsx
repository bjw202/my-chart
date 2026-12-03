// @MX:ANCHOR: [AUTO] SectorAnalysis is the container for sector ranking tab, consumes MarketContext and TabContext
// @MX:REASON: Called from AppContent for sector-analysis tab; orchestrates SectorRankingTable + SectorDetailPanel + BubbleChart + BumpChart
// @MX:SPEC: SPEC-TOPDOWN-001D, SPEC-TOPDOWN-002F, SPEC-TOPDOWN-002D, SPEC-SECTOR-UX-001 M4
import { useState, useMemo, useEffect, useRef } from 'react'
import type { ReactElement } from 'react'
import type { SectorRankItem } from '../../types/market'
import { useMarket } from '../../contexts/MarketContext'
import { useNavIntent } from '../../contexts/TabContext'
import { useSelection } from '../../contexts/SelectionContext'
import { useAnalysisParams } from '../../contexts/AnalysisParamsContext'
import { useAsOfCoherence, useAsOfRegistration, useRefreshTick, useRegisteredAsOf } from '../../contexts/DataLoadContext'
import type { Period, Market } from '../../contexts/AnalysisParamsContext'
import { compareNumericNullsLast } from '../../utils/sort'
import { SectorRankingTable } from './SectorRankingTable'
import { SectorDetailPanel } from './SectorDetailPanel'
import { BubbleChart } from './BubbleChart'
import { BumpChart } from './BumpChart'
import { RRGChart } from './RRGChart'
import { DataStatusBar } from '../common/DataStatusBar'

// 서브 탭 타입 정의
type SubTab = 'table' | 'bubble' | 'rrg' | 'bump'
const SUB_TAB_LABELS: Record<SubTab, string> = {
  table: 'Table',
  bubble: 'Bubble',
  rrg: 'RRG',
  bump: 'Bump',
}

// 기간 값 단일화 (D5 / AC-SUX-009) — 상태는 '1w'|'1m'|'3m' 만 사용.
const PERIOD_LABELS: Record<Period, string> = { '1w': '1W', '1m': '1M', '3m': '3M' }
const PERIOD_VALUES: Period[] = ['1w', '1m', '3m']

// RRG 서브탭 — 기간 토글 비활성 대상 (AC-SUX-027). 자체 시간 파라미터(lookback)를 가진다.
// Bump 는 2026-10-21 사용자 결정으로 제외 — 표와 같은 기간·시장 기준으로 순위를 그린다.
const PERIOD_DISABLED_SUBTABS: SubTab[] = ['rrg']

// 시장 값 (all/kospi/kosdaq) — 백엔드 전송 필터 소문자 (01 §8). 표시 라벨은 All/KOSPI/KOSDAQ.
const MARKET_VALUES: Market[] = ['all', 'kospi', 'kosdaq']
const MARKET_LABELS: Record<Market, string> = { all: 'All', kospi: 'KOSPI', kosdaq: 'KOSDAQ' }

// Map sort field names to sector property accessors
function getSortValue(sector: SectorRankItem, field: string): number | null {
  switch (field) {
    case 'rank': return sector.rank
    case 'name': return 0 // handled separately for string sort
    case 'excess_w1': return sector.excess_returns.w1
    case 'excess_m1': return sector.excess_returns.m1
    case 'excess_m3': return sector.excess_returns.m3
    case 'rs_avg': return sector.rs_avg
    // SPEC-RS-REBALANCE-001 REQ-RSR-017: RS Med 열 정렬 — 누락 시 default(composite)로 조용히 정렬됨
    case 'rs_med': return sector.rs_med ?? null
    case 'rs_top_pct': return sector.rs_top_pct
    case 'nh_pct': return sector.nh_pct
    case 'stage2_pct': return sector.stage2_pct
    case 'composite_score': return sector.composite_score
    default: return sector.composite_score
  }
}

// AC-SUX-027: 비활성 서브탭에서 기간 토글에 붙이는 툴팁 문구.
function periodDisabledTooltip(subTab: SubTab): string {
  if (subTab === 'rrg') return 'RRG는 자체 lookback(주) 시간 파라미터를 사용합니다 — 기간 토글은 Table/Bubble/Bump에서만 동작합니다'
  return ''
}

export function SectorAnalysis(): ReactElement {
  const { sectorRanking, loading: rankingLoading, error: rankingError, refresh: refreshRanking } = useMarket()
  // SM-4: selectedSector 는 SelectionContext 전역 단일 슬롯 (02 §3.3 소유권 표).
  const { selectedSector, selectSector, clearSector } = useSelection()
  const { navigate } = useNavIntent()
  // AC-SUX-008/018: period·market 는 AnalysisParamsContext 전역 단일 인스턴스 (헤더 토글이 소유)
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, D3=A): groupBy 도 같은 전역 인스턴스 —
  //   컨트롤 줄의 단위 토글이 이 상태를 쓰고 Chart Grid 도구줄 토글과 같은 상태다.
  const { market, period, setMarket, setPeriod, groupBy, setGroupBy } = useAnalysisParams()

  // AC-SUX-037 / SN-3: 표의 기준일도 레지스트리에 싣는다 — RRG·Bump·버블과 어긋나면 합치 경고가 뜬다.
  const tableAsOf = sectorRanking?.as_of_date ?? sectorRanking?.date ?? null
  useAsOfRegistration('섹터 표', tableAsOf)

  // 기준일 따라잡기: 표는 MarketContext 소스라 마운트·기간·시장 변경 때만 조회한다. 열어 둔 탭에서
  // DB 가 갱신되면 다른 패널은 새 기준일을 받는데 표만 옛 기준일에 머문다(2026-10-25 관측).
  // 레지스트리에 표보다 엄격히 새로운 날짜가 있으면 refresh() 로 한 번 재조회한다
  // (MarketContext 는 건드리지 않는다 — §1.2 보존 6).
  // @MX:NOTE: [AUTO] 시도한 날짜 Set 은 비우지 않는다 — DataLoadContext.invalidatedVersionsRef 와 같은 판단.
  //   재조회 후에도 서버가 옛 날짜를 주면(두 패널이 정당하게 다른 날짜를 말하는 경우) 같은 날짜로
  //   다시 시도하지 않는다. 매번 시도하면 불일치가 남는 한 무한 재조회가 된다. 불일치는 숨기지 않고
  //   합치 경고 띠로 남기며, 더 새로운 다른 날짜가 오면 그 날짜에 대해서만 한 번 더 시도한다.
  const { conflict: asOfConflict } = useAsOfCoherence()
  const catchUpAttemptedRef = useRef<Set<string>>(new Set())
  useEffect(() => {
    // 진행 중인 조회가 있으면 기다린다 — 그 응답이 이미 새 날짜일 수 있다. 이 대기는 진행 중 조회와 겹친
    // 중복 조회만 막는다(루프 방지는 아래 시도 Set 이 맡는다).
    if (!asOfConflict || tableAsOf == null || rankingLoading) return
    const newest = asOfConflict.dates.reduce((a, b) => (b > a ? b : a))
    // YYYY-MM-DD 문자열은 사전순 비교가 날짜 비교와 같다.
    if (newest <= tableAsOf || catchUpAttemptedRef.current.has(newest)) return
    catchUpAttemptedRef.current.add(newest)
    refreshRanking()
  }, [asOfConflict, tableAsOf, rankingLoading, refreshRanking])

  // 수동 새로고침(⟳ 새로고침 · 합치 경고 [새로고침] → refreshAll) 이 표까지 닿게 한다 (감사 F1).
  // refreshAll 은 useQuery 소비자만 재조회시키는데 표는 MarketContext 소스라 신호를 받지 못했다.
  // MarketContext 를 고치지 않고(§1.2 보존 6) 여기서 refreshTick 변화를 refresh() 로 잇는다.
  // 첫 값은 건너뛴다 — 마운트 시 조회는 MarketContext 가 이미 하므로 중복 조회가 된다.
  const refreshTick = useRefreshTick()
  const seenRefreshTickRef = useRef(refreshTick)
  useEffect(() => {
    if (seenRefreshTickRef.current === refreshTick) return
    seenRefreshTickRef.current = refreshTick
    refreshRanking()
  }, [refreshTick, refreshRanking])

  // RRG·Bump 배지 — 각 차트가 등록한 자기 응답 기준일. 등록 전에는 undefined 로 전역 기록값 폴백.
  const rrgAsOf = useRegisteredAsOf('RRG')
  const bumpAsOf = useRegisteredAsOf('Bump')

  // 서브 탭 상태 (로컬 상태 — context 불필요)
  const [subTab, setSubTab] = useState<SubTab>('table')
  // AC-SUX-017 (keep-mounted): 한 번 방문한 서브탭은 언마운트하지 않는다(display:none).
  // RRG(visibleSectors/windowEnd)·Bump(topFilter)·Bubble 로컬 state 가 탭 전환에 보존된다.
  // 미방문 탭은 마운트 자체를 안 해 AC-SUX-033(M6 lazy fetch)과 양립 — 최초 방문 시에만 fetch.
  const [mountedTabs, setMountedTabs] = useState<Set<SubTab>>(new Set(['table']))
  const handleSubTabClick = (tab: SubTab): void => {
    setSubTab(tab)
    setMountedTabs(prev => {
      if (prev.has(tab)) return prev
      const next = new Set(prev)
      next.add(tab)
      return next
    })
  }

  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-012, D5=A) — 중분류 모드에서 RRG·섹터 버블·
  // Bump 는 대분류 전용(비활성 + "대분류 전용" 안내). 트리맵은 MarketOverview 소속
  // (M0 확인 — group_by 전환 경로 자체가 없어 별도 비활성 대상이 아니다). 대분류
  // 데이터를 중분류 라벨 아래에 그리지 않게, 비활성 탭에 머물러 있으면 table 로 되돌린다.
  const minorOnly = groupBy === 'minor'
  const subTabDisabled = (tab: SubTab): boolean => minorOnly && tab !== 'table'
  useEffect(() => {
    if (groupBy === 'minor' && subTab !== 'table') setSubTab('table')
  }, [groupBy, subTab])

  const [sortField, setSortField] = useState('rank')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc')

  // M7 (REQ-SDU-006): 봉투 data[] 의 기간별 rank/rank_change 를 섹터명 조인으로 덮어쓴다.
  // data[] 부재·빈 배열(EF-3)·이름 조인 실패 섹터(EF-2)·rank null 항목은 sectors[] 의
  // composite 순위를 유지한다 — 조용한 폴백이 아니라 표 캡션/부분 표기로 노출된다.
  // t7: 조인 결과와 조인 성공 수를 한 순회에서 함께 낸다 — joinedSectors 와
  // periodJoinCount 가 서로 다른 말을 하는 상태가 구조적으로 표현 불가능하다.
  const { joinedSectors, periodJoinCount } = useMemo((): {
    joinedSectors: SectorRankItem[]
    periodJoinCount: number
  } => {
    const base = sectorRanking?.sectors
    const data = sectorRanking?.data
    if (!base) return { joinedSectors: [], periodJoinCount: 0 }
    if (!data || data.length === 0) return { joinedSectors: base, periodJoinCount: 0 }
    const byName = new Map(data.map(d => [d.name, d]))
    const joined: SectorRankItem[] = []
    let joinedCount = 0
    for (const s of base) {
      const d = byName.get(s.name)
      // 리뷰 F2: rank null 항목은 rank·rank_change 모두 폴백 — rank 만 composite 를
      // 쓰고 rank_change 는 기간값을 쓰는 혼합 행을 만들지 않는다. 조인 성공의 정의도
      // '이름 일치'가 아니라 '기간 rank 존재'다 — 마커가 거짓을 말하는 조용한 폴백 방지.
      if (d && d.rank != null) {
        joinedCount++
        joined.push({ ...s, rank: d.rank, rank_change: d.rank_change })
      } else {
        joined.push(s)
      }
    }
    return { joinedSectors: joined, periodJoinCount: joinedCount }
  }, [sectorRanking])

  const periodRankingActive = periodJoinCount > 0
  const partialFallbackCount = periodRankingActive
    ? (sectorRanking?.sectors?.length ?? 0) - periodJoinCount
    : 0

  // Sort sectors based on current sort field/direction
  // AC-SUX-024 (REQ-SUX-022): null/NaN 을 항상 마지막에 둔다 (방향 무관) — compareNumericNullsLast.
  const sortedSectors = useMemo((): SectorRankItem[] => {
    if (!joinedSectors.length) return []
    const sectors = [...joinedSectors]

    sectors.sort((a, b) => {
      // String sort for sector name
      if (sortField === 'name') {
        const cmp = a.name.localeCompare(b.name)
        return sortDirection === 'asc' ? cmp : -cmp
      }

      const aVal = getSortValue(a, sortField)
      const bVal = getSortValue(b, sortField)
      return compareNumericNullsLast(aVal, bVal, sortDirection)
    })

    return sectors
  }, [joinedSectors, sortField, sortDirection])

  // AC-SUX-023 (REQ-SUX-021): period 또는 market 이 바뀌면 정렬을 rank/asc 로 리셋한다.
  // (period 토글이 정렬 키를 excess 필드로 바꾸던 기존 동작은 AC-SUX-023 이 폐기 — rank/asc 복귀.)
  useEffect(() => {
    setSortField('rank')
    setSortDirection('asc')
  }, [period, market])

  const handlePeriodChange = (newPeriod: Period): void => {
    setPeriod(newPeriod)
  }

  const handleSort = (field: string): void => {
    if (field === sortField) {
      setSortDirection(d => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDirection(field === 'rank' ? 'asc' : 'desc')
    }
  }

  // AC-SUX-022 (REQ-SUX-020): 비-rank 정렬 시 [순위순으로] 복귀.
  const resetToRankSort = (): void => {
    setSortField('rank')
    setSortDirection('asc')
  }

  const isRankSorted = sortField === 'rank' && sortDirection === 'asc'

  // ② 봉투 필드 (AC-SUX-019 제외 목록 / AC-SUX-025 기준일)
  const excluded = sectorRanking?.excluded ?? []
  const baselineDate = sectorRanking?.baseline_date ?? null

  // t51 — 단위 전환 중에는 이전 단위 데이터로 그린 순위 표를 보이지 않는다. 응답 단위
  // (group_by 키가 없으면 major — 서버는 minor 응답에만 group_by 를 얹는다)와 현재 단위가
  // 다르면 조회가 도는 중이므로 표를 로딩 표시로 바꾼다(반대 방향도 같다). 응답이 오면
  // 단위가 일치해 표가 돌아오고, 조회 실패 시에는 DataStatusBar 의 기존 오류 경로가 보이는
  // 동안 게이트가 유지되어 잘못된 단위의 표가 되돌아오지 않는다.
  // 표만 가리는 이유: 상세 패널은 질의 키가 {sector, groupBy} 라 단위 전환 시 스스로 해당
  // 단위를 재조회하고(AC-SMG-025), 기준일 배지·오류 띠(DataStatusBar)는 단위와 무관하다.
  // 컨텍스트(MarketContext)에서 걸러지 않고 화면에서 비교하는 이유: sectorRanking 을
  // ContextBar·MarketOverview·ChartGrid 도 같이 소비하므로 컨텍스트 게이트는 이 화면 밖까지 바꾼다.
  const responseGroupBy = sectorRanking?.group_by ?? 'major'
  const unitMismatch = responseGroupBy !== groupBy

  const selectedSectorData = selectedSector
    ? sortedSectors.find(s => s.name === selectedSector)
    : null
  // AC-SUX-020 (REQ-SUX-018): 선택 섹터가 제외 대상이 되어도 선택을 유지 — 상세 패널 자리에 안내.
  const selectedSectorExcluded = selectedSector
    ? excluded.find(e => e.sector === selectedSector)
    : undefined

  return (
    <div className="sector-analysis">
      {/* AC-SUX-008: 헤더 단일 인스턴스 토글 — 기간·시장 각각 화면당 1개. 서브탭 전체에 걸쳐 공유. */}
      <div className="sector-analysis-header-toggle">
        <div
          className="period-toggle"
          data-testid="period-toggle"
          title={PERIOD_DISABLED_SUBTABS.includes(subTab) ? periodDisabledTooltip(subTab) : undefined}
        >
          {PERIOD_VALUES.map(p => (
            <button
              key={p}
              className={period === p ? 'active' : undefined}
              // AC-SUX-027 (REQ-SUX-025): RRG 서브탭에서는 자체 시간 파라미터를 쓰므로 기간 토글을 비활성(숨김 아님) + 툴팁.
              disabled={PERIOD_DISABLED_SUBTABS.includes(subTab)}
              onClick={() => handlePeriodChange(p)}
            >
              {PERIOD_LABELS[p]}
            </button>
          ))}
        </div>
        <div className="market-toggle" data-testid="market-toggle">
          {MARKET_VALUES.map(m => (
            <button
              key={m}
              className={market === m ? 'active' : undefined}
              onClick={() => setMarket(m)}
            >
              {MARKET_LABELS[m]}
            </button>
          ))}
        </div>
        {/* SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, D3=A) — 그룹 단위 토글. 시장·기간
            옆 같은 줄, AnalysisParamsContext 전역 하나(Chart Grid 도구줄 토글과 같은 상태). */}
        <div className="group-toggle" data-testid="group-toggle">
          {(['major', 'minor'] as const).map(g => (
            <button
              key={g}
              className={groupBy === g ? 'active' : undefined}
              data-testid={`group-toggle-${g}`}
              onClick={() => setGroupBy(g)}
            >
              {g === 'major' ? '대분류' : '중분류'}
            </button>
          ))}
        </div>
      </div>

      {/* 서브 탭 내비게이션 */}
      <div className="sector-sub-nav">
        {(['table', 'bubble', 'rrg', 'bump'] as SubTab[]).map(tab => (
          <button
            key={tab}
            className={`sector-sub-nav-btn${subTab === tab ? ' active' : ''}`}
            onClick={() => handleSubTabClick(tab)}
            disabled={subTabDisabled(tab)}
            title={subTabDisabled(tab) ? '대분류 전용 — 중분류 모드에서는 순위 표만 제공합니다' : undefined}
            data-testid={`subtab-${tab}`}
          >
            {SUB_TAB_LABELS[tab]}
          </button>
        ))}
        {/* SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-012, D5=A) — 중분류 모드 전용 안내.
            숨기지 않고 비활성으로 남겨 전환 이유가 보이게 한다(design §3.3). */}
        {minorOnly && (
          <span className="major-only-notice" data-testid="major-only-notice">
            대분류 전용 — RRG·버블·Bump는 대분류 모드에서만 동작합니다
          </span>
        )}
      </div>

      {/* Table 뷰: 기존 섹터 랭킹 테이블 + 상세 패널 (keep-mounted: display 토글) */}
      {mountedTabs.has('table') && (
      <div style={{ display: subTab === 'table' ? 'block' : 'none' }}>
          {/* SN-4 (AC-SUX-037): 기준일 배지 + ⟳ 새로고침 상설. Table 은 MarketContext 소스이므로
              해당 Provider 의 refresh() 를 재시도 액션으로 연결한다 (§1.2 보존 6 — MarketContext 미수정). */}
          <DataStatusBar
            screen="sector-table"
            asOfDate={sectorRanking?.as_of_date ?? sectorRanking?.date ?? null}
            asOfIsPartialWeek={sectorRanking?.as_of_is_partial_week ?? false}
            refetching={rankingLoading && sectorRanking !== null}
            error={rankingError}
            staleAsOf={rankingError !== null && sectorRanking !== null ? (sectorRanking.as_of_date ?? sectorRanking.date ?? null) : null}
            onRetry={refreshRanking}
          />

          {/* AC-SUX-022 (REQ-SUX-020): 비-rank 정렬 고지 띠 — 현재 정렬 기준·period·market 표기 + [순위순으로] 복귀 */}
          {!isRankSorted && (
            <div className="sort-notice" data-testid="sort-notice">
              <span className="sort-notice-text">
                {/* REQ-SDU-010 (M7): 원시 상태값('기간 1m')이 아니라 표시 라벨(:30/:38 유래)을 쓴다 */}
                {sortField} {sortDirection === 'asc' ? '↑' : '↓'} 기준 정렬 · 기간 {PERIOD_LABELS[period]} · 시장 {MARKET_LABELS[market]} — 순위와 다릅니다.
              </span>
              <button
                type="button"
                className="sort-notice-reset"
                onClick={resetToRankSort}
              >
                [순위순으로]
              </button>
            </div>
          )}

          {/* t51 — 단위 불일치(전환 중 응답 대기)에는 이전 단위 데이터로 그린 순위 표를
              보이지 않고 로딩 표시로 바꾼다. 제외 목록은 표 하단 영역이라 함께 가려진다.
              기준일 배지·오류 띠(DataStatusBar)는 단위와 무관하므로 그대로 보인다. */}
          {unitMismatch ? (
            <div className="sector-table-unit-loading" data-testid="sector-table-unit-loading">
              단위 전환 중 — 섹터 데이터 로딩 중...
            </div>
          ) : (
          <SectorRankingTable
            sectors={sortedSectors}
            sortField={sortField}
            sortDirection={sortDirection}
            onSort={handleSort}
            onSectorClick={(name) => {
              // TR-3/TR-3b: row click sets sector + opens detail panel WITHOUT navigate (REQ-SUX-009).
              //   재클릭 시 clearSector → selectedSector=null + 패널 닫힘.
              if (name === selectedSector) clearSector()
              else selectSector(name)
            }}
            selectedSector={selectedSector}
            excluded={excluded}
            baselineDate={baselineDate}
            /* M7: 기간 랭킹 활성 시에만 activePeriod 를 줘 (순위 기준) 마커가 참을 말하게 한다 */
            activePeriod={periodRankingActive ? period : undefined}
            /* M7 (REQ-SDU-007): data[] 부재·전량 조인 실패 → composite 폴백 + 캡션 */
            compositeFallback={!periodRankingActive}
            /* M7 (EF-2): 부분 조인 실패 섹터 수 — 캡션이 그 사실을 말한다 */
            partialFallbackCount={partialFallbackCount}
            w1Definition={sectorRanking}
          />
          )}

          {/* AC-SUX-020: 선택 섹터가 제외되면 선택을 유지하고 상세 패널 자리에 안내 (조용한 해제 금지). */}
          {selectedSector && selectedSectorExcluded && (
            <div className="sector-excluded-notice" data-testid="sector-excluded-notice">
              이 시장 필터에서는 표본 부족(n={selectedSectorExcluded.count})으로 순위 대상에서 제외되었습니다.
            </div>
          )}

          {selectedSector && !selectedSectorExcluded && selectedSectorData && (
            <SectorDetailPanel
              sector={selectedSectorData}
              onViewStocks={() => navigate({ target: 'stock-explorer' })}
              // SPEC-DATA-FRESHNESS-001 (REQ-DFR-009/012) — ranking 응답 루트의 섹터 1W 정의·구간.
              w1Definition={sectorRanking}
            />
          )}
      </div>
      )}

      {/* Bubble 뷰: 섹터/종목 버블 차트 (keep-mounted) */}
      {mountedTabs.has('bubble') && (
        <div style={{ display: subTab === 'bubble' ? 'block' : 'none' }}>
          {/* AC-SUX-033: 활성 서브탭일 때만 조회한다 */}
          <BubbleChart initialSector={null} active={subTab === 'bubble'} />
        </div>
      )}

      {/* RRG 뷰: Relative Rotation Graph (keep-mounted — visibleSectors/windowEnd 보존, AC-SUX-017) */}
      {mountedTabs.has('rrg') && (
        <div style={{ display: subTab === 'rrg' ? 'block' : 'none' }}>
          {/* SN-4: RRG 는 자체 조회를 소유한다 — 배지는 RRG 가 등록한 응답 기준일, 등록 전에는 전역 기록값 폴백 */}
          <DataStatusBar screen="sector-rrg" asOfDate={rrgAsOf} />
          <RRGChart
            onSectorClick={(name) => {
              // TR-7: RRG trail click → selectSector + table. keep-mounted 로 visibleSectors/windowEnd 보존.
              selectSector(name)
              setSubTab('table')
            }}
          />
        </div>
      )}

      {/* Bump 뷰: 섹터 순위 변동 bump chart (keep-mounted — topFilter 보존, AC-SUX-017) */}
      {mountedTabs.has('bump') && (
        <div style={{ display: subTab === 'bump' ? 'block' : 'none' }}>
          <DataStatusBar screen="sector-bump" asOfDate={bumpAsOf} />
          <BumpChart
            period={period}
            market={market}
            onSectorClick={(name) => {
              // TR-8: Bump line click → selectSector + table. keep-mounted 로 topFilter 보존.
              selectSector(name)
              setSubTab('table')
            }}
          />
        </div>
      )}
    </div>
  )
}
