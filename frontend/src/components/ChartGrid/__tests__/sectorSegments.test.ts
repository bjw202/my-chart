/**
 * sectorSegments 단위 시험 — SPEC-SECTOR-EXPLORE-001 AC-SEX-001.
 *
 * REQ-SEX-001(확정 Q4=A) — 연속 같은 대분류 구간 계산. REQ-SEX-013(확정 Q8=A) —
 * 입력은 주입 종목을 뺀 목록이고 위치는 밀리지 않으며 오프셋은 도착 쪽 계산에서만
 * 더해진다(AC-SEX-001(e)).
 */
import { describe, it, expect } from 'vitest'
import type { StockItem } from '../../../types/stock'
import {
  deriveSectorSegments,
  deriveSectorJumpOptions,
  jumpPageOf,
  sectorKeyOf,
} from '../sectorSegments'

function stock(name: string, sector: string): StockItem {
  return {
    code: name,
    name,
    market: 'KOSPI',
    market_cap: null,
    sector_major: sector,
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

function list(sector: string, n: number): StockItem[] {
  return Array.from({ length: n }, (_, i) => stock(`${sector}-${i}`, sector))
}

describe('AC-SEX-001 구간 계산', () => {
  it('(a) 연속 목록 [반도체5, 로봇3, 조선2]는 3개 구간 (0,4,5)(5,7,3)(8,9,2)', () => {
    const stocks = [...list('반도체', 5), ...list('로봇', 3), ...list('조선', 2)]
    const segments = deriveSectorSegments(stocks)
    expect(segments.map((s) => [s.sector, s.first, s.last, s.count])).toEqual([
      ['반도체', 0, 4, 5],
      ['로봇', 5, 7, 3],
      ['조선', 8, 9, 2],
    ])
  })

  it('(b) 비연속 목록은 반도체 구간 2개·로봇 1개이고 점프 집계는 반도체 한 번·합 4', () => {
    const stocks = [...list('반도체', 2), ...list('로봇', 1), ...list('반도체', 2)]
    const segments = deriveSectorSegments(stocks)
    expect(segments.map((s) => s.sector)).toEqual(['반도체', '로봇', '반도체'])

    const options = deriveSectorJumpOptions(stocks)
    expect(options).toEqual([
      { sector: '반도체', firstIndex: 0, total: 4 },
      { sector: '로봇', firstIndex: 2, total: 1 },
    ])
  })

  it('(c) 빈 대분류는 "기타" 구간이다', () => {
    const stocks = [...list('반도체', 1), ...list('', 2).map((s) => ({ ...s, sector_major: null }))]
    const segments = deriveSectorSegments(stocks)
    expect(segments.map((s) => s.sector)).toEqual(['반도체', '기타'])
    expect(sectorKeyOf(stocks[1])).toBe('기타')
  })

  it('(d) 빈 목록은 구간 0개', () => {
    expect(deriveSectorSegments([])).toEqual([])
    expect(deriveSectorJumpOptions([])).toEqual([])
  })

  it('(e) 주입 종목을 뺀 8종목 목록 — 위치는 (0,2,3)(3,5,3)(6,7,2)로 밀리지 않고 오프셋은 도착 쪽 계산에서만 더해진다', () => {
    const stocks = [...list('반도체', 3), ...list('로봇', 3), ...list('조선', 2)]
    const segments = deriveSectorSegments(stocks)
    expect(segments.map((s) => [s.first, s.last, s.count])).toEqual([
      [0, 2, 3],
      [3, 5, 3],
      [6, 7, 2],
    ])

    // 오프셋 1 + 격자 4 → 반도체 0, 로봇 1, 조선 1(AC-SEX-006 (a)(b)의 숫자와 같다).
    expect(segments.map((s) => jumpPageOf(s.first, 1, 4))).toEqual([0, 1, 1])
    // 오프셋 0이면 반도체 0, 로봇 0, 조선 1.
    expect(segments.map((s) => jumpPageOf(s.first, 0, 4))).toEqual([0, 0, 1])
  })

  it('(f) 입력 배열은 변경되지 않는다(원본 순서·길이 동일)', () => {
    const stocks = [...list('반도체', 2), ...list('로봇', 2)]
    const snapshot = stocks.map((s) => s.name)
    deriveSectorSegments(stocks)
    deriveSectorJumpOptions(stocks)
    expect(stocks.map((s) => s.name)).toEqual(snapshot)
    expect(stocks).toHaveLength(4)
  })
})
