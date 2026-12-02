// 이동평균선 색 상수. 순수 상수 모듈이라 테스트가 직접 import 할 수 있다.
// ChartCell.tsx는 react-refresh 규칙 때문에 객체를 export 할 수 없어 여기로 분리했다.

export const MA_COLORS_DAILY: Record<string, string> = {
  ema10: '#ff6b6b',
  ema20: '#ffd166',
  sma50: '#06d6a0',
  sma100: '#118ab2',
  sma150: '#9ca3af',
  sma200: '#e879f9',
}

export const MA_COLORS_WEEKLY: Record<string, string> = {
  sma10: '#06d6a0',
  sma20: '#118ab2',
  sma30: '#9ca3af',
  sma40: '#e879f9',
}
