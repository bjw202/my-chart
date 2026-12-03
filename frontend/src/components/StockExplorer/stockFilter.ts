import type { GroupLevel } from '../../contexts/AnalysisParamsContext'
import type { Stage2Candidate } from '../../types/stage'

// @MX:ANCHOR: [AUTO] 종목 표 모집단 판정의 단일 출처 — 표(StockTable)·빈 상태·푸터 종목 수가
// 모두 이 술어를 통과한 같은 집합을 센다.
// @MX:REASON: 같은 조건을 두 곳에서 각각 구현했을 때 푸터(52)와 표(44)가 서로 다른 모집단을
// 가리키는 결함이 발생했다. 술어를 복제하면 같은 종류의 불일치가 재발한다.

// 분류 불가(unclassified) 종목 판정 — stage 가 1~4 범위 밖이면 분류 불가 (AC-SUX-030).
export function isUnclassified(c: Stage2Candidate): boolean {
  return c.stage == null || ![1, 2, 3, 4].includes(c.stage)
}

export interface StockFilterState {
  // number = stage 1-4 필터 · 'unclassified' = 분류 불가만(AC-SUX-030) · null = 전체
  stageFilter: number | 'unclassified' | null
  // 그룹 단위에 따라 섹터 조건을 비교할 필드. 기본 'major'(sector_major) —
  // 'minor' 면 sector_minor 를 비교한다. SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-016이
  // 2026-08-12 REQ-SUX-054 철회를 번복해 중분류 비교를 되살린다(원래 이 자리의
  // "중분류 산업명 분기 추가 금지" 주석은 이 번복으로 해제됐다 — acceptance.md §3 예외 행).
  sectorLevel?: GroupLevel
  // sector_major(sectorLevel 기본) 또는 sector_minor(minor) 만 비교
  sectorFilter: string | null
  // AC-SUX-018/054: 헤더 시장 토글 — 'all' 이면 필터하지 않는다.
  marketFilter?: 'all' | 'kospi' | 'kosdaq'
  // SPEC-WEAK-BASE-LISTS-001 REQ-WBL-012 (D1=A) — 목록 칩. 'collapsed'=무너진 옛
  // 주도주, 'base'=베이스 후보, null=목록 필터 없음. 판정 value가 true인 종목만
  // 통과하고 결측(null)·false는 제외된다(판정 null 종목은 제외 — AC-WBL-010).
  weakBaseList?: 'collapsed' | 'base' | null
}

/** SPEC-WEAK-BASE-LISTS-001 — 목록 칩의 판정 읽기. value가 정확히 true인 종목만
 * 통과한다(결측 null·미완 false는 제외). weak_base 필드 자체가 없는 응답이면
 * 통과 종목이 없다(선택 필드 — 기존 응답 소비자는 기존과 같게 동작). */
export function weakBaseListPasses(
  c: Stage2Candidate,
  weakBaseList: 'collapsed' | 'base' | null,
): boolean {
  if (weakBaseList === null) return true
  const judgment = weakBaseList === 'collapsed'
    ? c.weak_base?.collapsed_leader
    : c.weak_base?.base_candidate
  return judgment?.value === true
}

export function filterCandidates(
  candidates: Stage2Candidate[],
  { stageFilter, sectorFilter, sectorLevel = 'major', marketFilter = 'all', weakBaseList = null }: StockFilterState,
): Stage2Candidate[] {
  return candidates.filter((c) => {
    if (stageFilter === 'unclassified') {
      if (!isUnclassified(c)) return false
    } else if (stageFilter !== null && c.stage !== stageFilter) {
      return false
    }
    // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-016) — 단위별 필드 비교. 기본(major)은
    // 종전과 같은 sector_major 비교라 기존 시험이 불변이다.
    if (sectorFilter) {
      const field = sectorLevel === 'minor' ? c.sector_minor : c.sector_major
      if (field !== sectorFilter) return false
    }
    if (marketFilter !== 'all' && (c.market ?? '').toLowerCase() !== marketFilter) return false
    if (!weakBaseListPasses(c, weakBaseList)) return false
    return true
  })
}
