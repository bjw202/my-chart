// SPEC-RS-READABILITY-001 (카드 t39): 차트 셀 RS Line 판독성 상수와 머리글 글자 도우미.
// lightweight-charts의 런타임 export(LineStyle 등)는 import 시점에 읽지 않는다(REQ-RSRD-015).
// 기존 시험의 lightweight-charts 모의가 createChart만 내보내므로 이 모듈은 값 숫자 리터럴만
// 쓴다. 형식 import(import type)만 허용된다.

// REQ-RSRD-009: RS 선 색 — 차트 배경 #1a1a2e 대비 4.5 이상, 일봉·주봉 모든 이평선 색과
// 양봉(#ef5350)·음봉(#1565ef) 색과 색상각 40도 이상, 불투명도 0.9 이상(알파 없는 #rrggbb는 1.0).
// 이전 값 rgba(108, 92, 231, 0.5)는 이동평균선과 같은 보라 계열이라 헷갈렸다.
export const RS_LINE_COLOR = '#7be635'
export const RS_LINE_WIDTH = 2

// REQ-RSRD-011: 52주 고점 가로선 — 대시선. 숫자 2는 lightweight-charts LineStyle.Dashed와
// 같은 값이며 점선(Dotted) 1이 아니다. 이름표는 '52주 고가'.
export const HIGH_52W_LINE_STYLE = 2
export const HIGH_52W_LINE_TITLE = '52주 고가'
export const HIGH_52W_LINE_COLOR = '#9ca3af'
export const HIGH_52W_LINE_WIDTH = 1

// REQ-RSRD-012: 기본 보이는 봉 수 — 일봉 252(약 1년), 주봉 200(현행 유지).
export const DAILY_VISIBLE_BARS = 252
export const WEEKLY_VISIBLE_BARS = 200

// REQ-RSRD-010: RS 신고가 표지 — RS 시리즈 자체의 setMarkers로 마지막 점 하나에 붙인다.
// RS 선을 숨기면 시리즈와 함께 표지도 숨는다(라이브러리 동작).
export const RS_NEW_HIGH_MARKER = {
  position: 'belowBar',
  shape: 'circle',
  color: RS_LINE_COLOR,
  size: 1,
} as const

// REQ-RSRD-014 (D19): 머리글 RS 1개월 변화 글자. 양수는 +5.6%, 음수는 부호를 그대로 둔
// -3.2%, 0은 부호 없는 0.0%(change_1d의 >= 0 부호 규칙을 복사하지 않는다 — 0에 부호 없음).
// null이면 글자를 만들지 않는다(0으로 대체하지 않는다).
export function formatRsChange1m(value: number | null | undefined): string | null {
  if (value === null || value === undefined) return null
  const sign = value > 0 ? '+' : ''
  return `${sign}${value.toFixed(1)}%`
}
