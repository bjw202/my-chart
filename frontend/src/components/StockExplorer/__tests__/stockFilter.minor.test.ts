// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M3) — AC-SMG-020의 술어 절 시험.
// stockFilter.filterCandidates 가 sectorLevel='minor' 일 때 sector_minor 로 거르는지,
// 기본(major)은 종전과 같은 sector_major 비교인지 단언한다(REQ-SMG-016 — REQ-SUX-054
// 철회 번복). 되돌림 RED: sectorLevel 분기를 지우면 minor 케이스가 RED다.
import { describe, it, expect } from 'vitest'
import type { Stage2Candidate } from '../../../types/stage'
import { filterCandidates } from '../stockFilter'

function cand(code: string, major: string, minor: string): Stage2Candidate {
  return {
    code,
    name: `종목${code}`,
    market: 'KOSPI',
    sector_major: major,
    sector_minor: minor,
    stage: 2,
    stage_detail: 'Stage 2',
    rs_12m: 80,
    chg_1m: 3,
    volume_ratio: 1.5,
    close: 10000,
    sma50: 9000,
    sma200: 8000,
  }
}

const base = { stageFilter: null, sectorFilter: null, marketFilter: 'all' as const }

describe('AC-SMG-020 — stockFilter sectorLevel 분기', () => {
  const rows = [
    cand('1', '조선', '조선'),
    cand('2', '조선', '엔진'),
    cand('3', '육상', '조선'), // 대분류 육상의 중분류 조선 — 동명 사례
  ]

  it("minor 는 sector_minor 로 거른다('조선' → 1·3행)", () => {
    const got = filterCandidates(rows, { ...base, sectorLevel: 'minor', sectorFilter: '조선' })
    expect(got.map((r) => r.code)).toEqual(['1', '3'])
  })

  it("기본(major)은 sector_major 로 거른다('조선' → 1·2행, 기존 시험 불변)", () => {
    const got = filterCandidates(rows, { ...base, sectorFilter: '조선' })
    expect(got.map((r) => r.code)).toEqual(['1', '2'])
    const explicit = filterCandidates(rows, { ...base, sectorLevel: 'major', sectorFilter: '육상' })
    expect(explicit.map((r) => r.code)).toEqual(['3'])
  })
})
