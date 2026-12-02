// SPEC-RS-READABILITY-001 (카드 t39): AC-RSRD-008(RS 선 색 대비·불투명도·색상각·굵기)와
// AC-RSRD-014(d)(lightweight-charts 런타임 export 없이 import) 시험.
import { describe, expect, it, vi } from 'vitest'
import { MA_COLORS_DAILY, MA_COLORS_WEEKLY } from '../maColors'
import {
  HIGH_52W_LINE_STYLE,
  RS_LINE_COLOR,
  RS_LINE_WIDTH,
} from '../rsLineStyle'

// 차트 배경색은 ChartCell.tsx의 createChart layout.background와 같은 값.
const CHART_BG = '#1a1a2e'
const CANDLE_UP = '#ef5350'
const CANDLE_DOWN = '#1565ef'

function parseHex(hex: string): [number, number, number] {
  expect(hex, `색 형식은 소문자 #rrggbb 여야 한다: ${hex}`).toMatch(/^#[0-9a-f]{6}$/)
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number]
}

// WCAG 상대 휘도와 대비비 — ChartCellMaColors.test.ts와 같은 계산.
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

// HSL 색상각(0~360)과 원형 거리(0~180).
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

function hueDiff(a: number, b: number): number {
  const x = Math.abs(a - b)
  return Math.min(x, 360 - x)
}

// AC-RSRD-008의 불투명도 읽기 규칙: rgba(r, g, b, a)면 a, 알파 없는 #rrggbb면 1.0.
function readOpacity(color: string): number {
  const rgba = color.match(/^rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*([\d.]+)\s*\)$/)
  if (rgba) return Number(rgba[1])
  parseHex(color) // #rrggbb 형식 검증을 통과해야 한다
  return 1.0
}

describe('불투명도 읽기 함수 자체 검증 (AC-RSRD-008)', () => {
  it('rgba 문자열에서는 알파 값을 읽는다', () => {
    expect(readOpacity('rgba(108, 92, 231, 0.5)')).toBe(0.5)
  })
  it('알파 없는 #rrggbb는 1.0으로 읽는다', () => {
    expect(readOpacity('#7be635')).toBe(1.0)
  })
})

describe('RS 선 색 대비·불투명도·색상각 (REQ-RSRD-009)', () => {
  const otherColors = [
    ...Object.values(MA_COLORS_DAILY),
    ...Object.values(MA_COLORS_WEEKLY),
    CANDLE_UP,
    CANDLE_DOWN,
  ]

  it('RS 선 색 대비·불투명도·색상각: 배경 대비 ≥ 4.5, 불투명도 ≥ 0.9, 모든 이평선·양음봉 색과 40도 이상', () => {
    expect(contrast(RS_LINE_COLOR, CHART_BG)).toBeGreaterThanOrEqual(4.5)
    expect(readOpacity(RS_LINE_COLOR)).toBeGreaterThanOrEqual(0.9)
    for (const other of otherColors) {
      expect(
        hueDiff(hue(RS_LINE_COLOR), hue(other)),
        `RS 선 색과 ${other}의 색상각 차이는 40도 이상이어야 한다`,
      ).toBeGreaterThanOrEqual(40)
    }
  })

  it('RS 선 굵기 2 유지: lineWidth 상수는 2다', () => {
    expect(RS_LINE_WIDTH).toBe(2)
  })
})

describe('52주 가로선 상수 (AC-RSRD-009가 다루는 대시선 값)', () => {
  it('대시선 상수는 숫자 2다(점선 1이 아니다)', () => {
    expect(HIGH_52W_LINE_STYLE).toBe(2)
    expect(typeof HIGH_52W_LINE_STYLE).toBe('number')
  })
})

// AC-RSRD-014(d): lightweight-charts의 런타임 export를 하나도 내보내지 않는 모의에서도
// rsLineStyle 모듈 불러오기가 성공해야 한다(REQ-RSRD-015 — import 시점 라이브러리 참조 금지).
vi.mock('lightweight-charts', () => ({}))

describe('rsLineStyle imports without lightweight-charts runtime exports (AC-RSRD-014 d)', () => {
  it('createChart조차 없는 모의 상태에서 import가 성공하고 대시선 상수가 숫자 2다', async () => {
    const mod = await import('../rsLineStyle')
    expect(mod.HIGH_52W_LINE_STYLE).toBe(2)
    expect(typeof mod.formatRsChange1m).toBe('function')
  })
})
