// SPEC-SECTOR-MINOR-GROUPS-001 (t48 M3) — AC-SMG-018 시험.
// 대분류·중분류 이름이 같은 7개(PCB·방산·전문서비스·조선·지주사·철강·통신)에 대해
// sectorKeyOf 가 level 을 존중해 서로 다른 종목 집합을 내는지 전수 단언한다.
// 되돌림 RED: sectorKeyOf 가 level 을 무시하고 항상 대분류를 쓰게 하면 RED(acceptance 본문).
import { describe, it, expect } from 'vitest'
import type { StockItem } from '../../../types/stock'
import {
  sectorKeyOf,
  deriveSectorSegments,
  deriveSectorJumpOptions,
  ETC_SECTOR_LABEL,
} from '../sectorSegments'

// 같은 이름 7개 — research §1 실측(PCB·방산·전문서비스·조선·지주사·철강·통신).
const COLLISION_NAMES = ['PCB', '방산', '전문서비스', '조선', '지주사', '철강', '통신'] as const

function stock(code: string, major: string, minor: string): StockItem {
  return {
    code,
    name: `종목${code}`,
    market: 'KOSPI',
    market_cap: null,
    sector_major: major,
    sector_minor: minor,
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

describe('AC-SMG-018 — 이름 충돌 7개 전수(level 존중)', () => {
  it('7개 동명 각각에 대해 major 키와 minor 키가 다른 종목 집합을 낸다', () => {
    for (const name of COLLISION_NAMES) {
      // 동일 대분류 아래 동명 중분류 + 다른 중분류 — 단위에 따라 소속이 갈린다.
      const a = stock(`${name}-1`, name, name)              // major=name, minor=name
      const b = stock(`${name}-2`, name, `${name}_하위`)     // major=name, minor=다른 중분류
      const c = stock(`${name}-3`, `${name}_상위`, name)     // major=다른 대분류, minor=name
      const majorSet = [a, b, c].map((s) => sectorKeyOf(s, 'major'))
      const minorSet = [a, b, c].map((s) => sectorKeyOf(s, 'minor'))
      // 대분류 키: 전부 name(name 상위 종목 c는 name 상위로 갈린다)
      expect(majorSet).toEqual([name, name, `${name}_상위`])
      // 중분류 키: name 소속은 a·c, name 하위 소속은 b — 같은 종목이 단위에 따라 다른 키를 얻는다
      expect(minorSet).toEqual([name, `${name}_하위`, name])
      // 대조 단언 — 두 단위의 (종목 → 키) 사상이 7개 이름 모두에서 어긋난다
      expect(majorSet).not.toEqual(minorSet)
    }
  })

  it('중분류가 비면 "기타"로 정규화하고 대분류 기본 인자는 종전과 같다', () => {
    const empty = stock('X', '조선', '')
    const blank = stock('Y', '', null as unknown as string)
    expect(sectorKeyOf(empty, 'minor')).toBe(ETC_SECTOR_LABEL)
    expect(sectorKeyOf(blank)).toBe(ETC_SECTOR_LABEL)
    expect(sectorKeyOf(blank, 'major')).toBe(ETC_SECTOR_LABEL)
  })

  it('deriveSectorSegments·deriveSectorJumpOptions 도 level 을 따른다', () => {
    const rows = [
      stock('1', '조선', '조선'),
      stock('2', '조선', '조선'),
      stock('3', '조선', '엔진'),
    ]
    // major: 조선 3종 한 구간. minor: 조선 2종 + 엔진 1종 두 구간.
    expect(deriveSectorSegments(rows, 'major')).toHaveLength(1)
    const minorSegs = deriveSectorSegments(rows, 'minor')
    expect(minorSegs.map((s) => s.sector)).toEqual(['조선', '엔진'])
    expect(minorSegs[0].count).toBe(2)
    const jumpMajor = deriveSectorJumpOptions(rows, 'major')
    expect(jumpMajor).toHaveLength(1)
    const jumpMinor = deriveSectorJumpOptions(rows, 'minor')
    expect(jumpMinor.map((o) => o.sector)).toEqual(['조선', '엔진'])
    expect(jumpMinor[0].total).toBe(2)
  })
})
