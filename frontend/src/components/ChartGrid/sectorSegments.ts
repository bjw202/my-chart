/**
 * sectorSegments — 차트 그리드의 섹터 구간 계산 (SPEC-SECTOR-EXPLORE-001)
 *
 * REQ-SEX-001(확정 Q4=A) — 화면에 보이는 종목 목록에서 같은 대분류가 연속하는
 * 묶음(구간)을 순서대로 나눈다. 대분류가 비어 있으면 "기타". 어떤 요청도
 * 발생하지 않고, 목록을 재정렬·필터링하지 않으며, 입력 배열을 변경하지 않는다.
 * "대 > 중" 중분류에는 의존하지 않는다(대분류 단위).
 *
 * REQ-SEX-013(확정 Q8=A) — 입력은 검색 주입 종목을 뺀 목록
 * (ChartGrid의 enrichedFilterResults)이다. 구간 위치는 이 목록 기준이며
 * 밀리지 않는다. 오프셋은 점프 도착 쪽 계산에서만 더한다(ChartGrid 소관).
 */

import type { StockItem } from '../../types/stock'

/** 대분류가 비어 있는 종목의 구간 이름. */
export const ETC_SECTOR_LABEL = '기타'

/** 대분류 구간 — first/last는 입력 목록 기준 0부터 센 위치(last는 포함). */
export interface SectorSegment {
  sector: string
  first: number
  last: number
  count: number
}

/** 점프 선택 옵션 — 같은 대분류가 비연속이면 첫 구간의 위치를 쓰고 개수는 합산한다(REQ-SEX-001 참고). */
export interface SectorJumpOption {
  sector: string
  firstIndex: number
  total: number
}

/** 대분류 구간 키 — 빈 대분류는 "기타"로 정규화한다(REQ-SEX-001). */
export function sectorKeyOf(stock: Pick<StockItem, 'sector_major'>): string {
  const major = stock.sector_major
  return major != null && major.trim() !== '' ? major : ETC_SECTOR_LABEL
}

/** 연속 같은 대분류 묶음으로 나눈다. 입력 순서·길이는 보존된다(AC-SEX-001(f)). */
export function deriveSectorSegments(stocks: readonly StockItem[]): SectorSegment[] {
  const segments: SectorSegment[] = []
  let prevKey: string | null = null
  for (let i = 0; i < stocks.length; i += 1) {
    const key = sectorKeyOf(stocks[i])
    const tail = segments[segments.length - 1]
    if (tail != null && prevKey === key) {
      tail.last = i
      tail.count += 1
    } else {
      segments.push({ sector: key, first: i, last: i, count: 1 })
    }
    prevKey = key
  }
  return segments
}

/** 점프 선택 목록 — 대분류별 첫 구간 위치와 전체 개수(합산). 목록 순서대로. */
export function deriveSectorJumpOptions(stocks: readonly StockItem[]): SectorJumpOption[] {
  const order: string[] = []
  const byKey = new Map<string, SectorJumpOption>()
  for (let i = 0; i < stocks.length; i += 1) {
    const key = sectorKeyOf(stocks[i])
    const found = byKey.get(key)
    if (found) {
      found.total += 1
    } else {
      byKey.set(key, { sector: key, firstIndex: i, total: 1 })
      order.push(key)
    }
  }
  return order.map((key) => byKey.get(key) as SectorJumpOption)
}

/** 점프 도착 쪽 번호 — floor((구간 첫 위치 + 오프셋) / 격자 크기)(REQ-SEX-006 참고). */
export function jumpPageOf(firstIndex: number, offset: number, gridSize: number): number {
  return Math.floor((firstIndex + offset) / Math.max(1, gridSize))
}
