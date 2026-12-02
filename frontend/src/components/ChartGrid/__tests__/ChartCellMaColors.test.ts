import { describe, expect, it } from 'vitest'
import { MA_COLORS_DAILY, MA_COLORS_WEEKLY } from '../maColors'

// SPEC-CHART-SMA-COLOR-001 (카드 t33): SMA200(일봉)·SMA40(주봉) 선 가시성·구분 검증.
// 차트 배경색은 ChartCell.tsx 의 createChart layout.background 와 같은 값을 복제한 것이다.
const CHART_BG = '#1a1a2e'

function parseHex(hex: string): [number, number, number] {
  expect(hex, `색 형식은 소문자 #rrggbb 여야 한다: ${hex}`).toMatch(/^#[0-9a-f]{6}$/)
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number]
}

// WCAG 상대 휘도
function luminance(hex: string): number {
  const [r, g, b] = parseHex(hex).map((v) => {
    const c = v / 255
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a: string, b: string): number {
  const la = luminance(a)
  const lb = luminance(b)
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

// HSL 색상각(0~360)
function hue(hex: string): number {
  const [r, g, b] = parseHex(hex).map((v) => v / 255)
  const max = Math.max(r, g, b)
  const min = Math.min(r, g, b)
  const d = max - min
  if (d === 0) return 0
  let h: number
  if (max === r) h = ((g - b) / d) % 6
  else if (max === g) h = (b - r) / d + 2
  else h = (r - g) / d + 4
  return (h * 60 + 360) % 360
}

// 원형 거리 (0~180)
function hueDiff(a: number, b: number): number {
  const x = Math.abs(a - b)
  return Math.min(x, 360 - x)
}

describe('보조 함수 자체 검증 (E1)', () => {
  it('흰색 대 검정 대비비는 21:1이다', () => {
    expect(contrast('#ffffff', '#000000')).toBeCloseTo(21, 5)
  })
  it('색상각 차이는 경계를 넘어 원형으로 계산한다 (E2)', () => {
    expect(hueDiff(350, 10)).toBe(20)
    expect(hueDiff(hue('#ff6b6b'), 292)).toBeCloseTo(68, 0)
  })
})

describe('장기선 가시성 (REQ-SMACOL-001/002)', () => {
  it('AC-1: 일봉 sma200 대비비가 4.5 이상이다', () => {
    expect(contrast(MA_COLORS_DAILY.sma200, CHART_BG)).toBeGreaterThanOrEqual(4.5)
  })
  it('AC-2: 주봉 sma40 대비비가 4.5 이상이다', () => {
    expect(contrast(MA_COLORS_WEEKLY.sma40, CHART_BG)).toBeGreaterThanOrEqual(4.5)
  })
})

describe('이평선 간 구분 (REQ-SMACOL-003)', () => {
  function minDiff(map: Record<string, string>, longKey: string): number {
    const longHue = hue(map[longKey])
    return Math.min(
      ...Object.entries(map)
        .filter(([k]) => k !== longKey)
        .map(([, v]) => hueDiff(longHue, hue(v))),
    )
  }
  it('AC-3: 일봉 sma200 색상각이 나머지 키와 45도 이상 다르다', () => {
    expect(minDiff(MA_COLORS_DAILY, 'sma200')).toBeGreaterThanOrEqual(45)
  })
  it('AC-3: 주봉 sma40 색상각이 나머지 키와 45도 이상 다르다', () => {
    expect(minDiff(MA_COLORS_WEEKLY, 'sma40')).toBeGreaterThanOrEqual(45)
  })
})

describe('범위 보존 (REQ-SMACOL-004)', () => {
  it('AC-4: 장기선 외 색과 키 집합이 변경 전과 같다', () => {
    const dailyBase = {
      ema10: '#ff6b6b',
      ema20: '#ffd166',
      sma50: '#06d6a0',
      sma100: '#118ab2',
      sma150: '#9ca3af',
    }
    const weeklyBase = { sma10: '#06d6a0', sma20: '#118ab2', sma30: '#9ca3af' }
    for (const [k, v] of Object.entries(dailyBase)) expect(MA_COLORS_DAILY[k]).toBe(v)
    for (const [k, v] of Object.entries(weeklyBase)) expect(MA_COLORS_WEEKLY[k]).toBe(v)
    expect(Object.keys(MA_COLORS_DAILY).sort()).toEqual([...Object.keys(dailyBase), 'sma200'].sort())
    expect(Object.keys(MA_COLORS_WEEKLY).sort()).toEqual([...Object.keys(weeklyBase), 'sma40'].sort())
  })
})
