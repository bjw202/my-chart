// aside 리뷰 I20 — 테마 분석 수집 시각 표기·장중 판정·데이터 기준일 경고 시험.
// 판정 함수는 순수 함수(judgeMarketSession·formatKstClock·kstDatePart)로 분리해
// 경계(08:59·09:00·15:30·15:31, 주말, 다른 시간대 표기)를 단위 시험한다. 공휴일은
// 판정하지 않는다(알려진 한계). 모든 입력은 UTC 오프셋을 명시한 ISO 문자열로 만들므로
// 이 시험은 실행 기기의 시간대와 무관하다(같은 시점 → 같은 판정).
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'

vi.mock('../../../api/client', () => ({
  default: { get: vi.fn() },
}))

import client from '../../../api/client'
import { ThemeAnalysis, judgeMarketSession, formatKstClock, kstDatePart } from '../ThemeAnalysis'

// ── 판정 함수 경계 단위 시험 ──────────────────────────────────────────────
// 2026-12-03은 목, 12-04는 금, 12-05는 토, 12-06은 일이다.
describe('I20 — judgeMarketSession 경계(한국 시간 기준)', () => {
  it('08:59 KST는 장마감 후다(UTC 전날 23:59 — 날짜선을 넘는 사례)', () => {
    expect(judgeMarketSession(new Date('2026-12-03T23:59:00Z'))).toBe('장마감 후')
  })

  it('09:00 KST는 장중이다', () => {
    expect(judgeMarketSession(new Date('2026-12-04T00:00:00Z'))).toBe('장중')
    // 같은 시점을 +09:00 오프셋 표기로 만들어도 같다 — 시간대 무관.
    expect(judgeMarketSession(new Date('2026-12-04T09:00:00+09:00'))).toBe('장중')
  })

  it('15:30 KST는 장중이다', () => {
    expect(judgeMarketSession(new Date('2026-12-04T06:30:00Z'))).toBe('장중')
  })

  it('15:31 KST는 장마감 후다', () => {
    expect(judgeMarketSession(new Date('2026-12-04T06:31:00Z'))).toBe('장마감 후')
  })

  it('주말(토·일)은 장중 시각대여도 장마감 후다', () => {
    expect(judgeMarketSession(new Date('2026-12-05T01:00:00Z'))).toBe('장마감 후')  // 토 10:00 KST
    expect(judgeMarketSession(new Date('2026-12-06T01:00:00Z'))).toBe('장마감 후')  // 일 10:00 KST
  })

  it('장중 경계를 +09:00 오프셋 표기로 만들어도 UTC 표기와 같은 판정이다', () => {
    // 다른 시간대의 브라우저에서도 같은 시점이면 같은 판정이라는 뜻의 동치 시험이다.
    expect(judgeMarketSession(new Date('2026-12-04T06:31:00Z')))
      .toBe(judgeMarketSession(new Date('2026-12-04T15:31:00+09:00')))
    expect(judgeMarketSession(new Date('2026-12-03T23:59:00Z')))
      .toBe(judgeMarketSession(new Date('2026-12-04T08:59:00+09:00')))
  })
})

describe('I20 — formatKstClock·kstDatePart(한국 시간 표기)', () => {
  it('MM-DD HH:mm 형식으로 보인다', () => {
    expect(formatKstClock(new Date('2026-12-04T00:30:00Z'))).toBe('12-04 09:30')
  })

  it('KST가 UTC 날짜선을 넘으면 한국 시간 날짜로 보인다', () => {
    expect(formatKstClock(new Date('2026-12-31T15:00:00Z'))).toBe('01-01 00:00')
    expect(kstDatePart(new Date('2026-12-03T15:00:00Z'))).toBe('2026-12-04')
  })

  it('한 자리 월·일·시·분은 0으로 채운다', () => {
    expect(formatKstClock(new Date('2026-11-09T15:00:00Z'))).toBe('11-10 00:00')
  })
})

// ── 부모(ThemeAnalysis) 렌더 — 표시 문구·경고가 실제로 나오는 시험 ─────────
// 날짜 고정은 응답 원문(collected_at·latest_data_date)으로 한다. 경과 시간은 여기서
// 단언하지 않는다(기존 AC-DFR-009가 vi.useFakeTimers로 이미 다룬다).
const themePayload = (collectedAt: string) => ({
  themes: [{
    theme_id: 1, theme_name: '테마A', change_pct: 1, change_pct_3d: 1,
    momentum_score: 1, breadth_ratio: 1,
  }],
  strong_themes: [{
    theme_id: 1, theme_name: '테마A', change_pct: 1, change_pct_3d: 1,
    momentum_score: 1, breadth_ratio: 1,
  }],
  stocks: [], leaders: [], multi_theme_stocks: [],
  metadata: { collected_at: collectedAt, theme_count: 1, stock_count: 0, elapsed_sec: 5, errors: [] },
})

function mockClient({ collectedAt, latestDataDate, dbReadFails = false }: {
  collectedAt: string
  latestDataDate: string | null
  dbReadFails?: boolean
}): void {
  vi.mocked(client.get).mockImplementation(async (url: string) => {
    if (url === '/db/last-updated') {
      if (dbReadFails) throw new Error('read failed')
      return { data: { last_updated: null, latest_data_date: latestDataDate, daily_db_size: 0, weekly_db_size: 0 } }
    }
    return { data: themePayload(collectedAt) }
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  localStorage.clear()
})

describe('I20 — ThemeAnalysis 수집 시각 표시(부모 렌더)', () => {
  it('수집 시각을 MM-DD HH:mm(한국 시간)으로 보이고 장중 배지를 붙인다', async () => {
    // KST 12-02(화) 11:39 수집 — 장중. 기준일도 같은 날.
    mockClient({ collectedAt: '2026-12-02T02:39:30+00:00', latestDataDate: '2026-12-02' })
    render(<ThemeAnalysis />)
    await waitFor(() => expect(screen.getByTestId('theme-session-badge')).toBeTruthy())
    expect(screen.getByText('12-02 11:39')).toBeTruthy()
    expect(screen.getByTestId('theme-session-badge').textContent).toContain('장중')
    // 수집일과 기준일이 같으면 경고가 없다.
    expect(screen.queryByTestId('theme-date-mismatch')).toBeNull()
  })

  it('주말 수집은 장마감 후 배지를 붙인다', async () => {
    // KST 12-05(토) 14:00 수집 — 장마감 후.
    mockClient({ collectedAt: '2026-12-05T05:00:00+00:00', latestDataDate: '2026-12-04' })
    render(<ThemeAnalysis />)
    await waitFor(() => expect(screen.getByTestId('theme-session-badge')).toBeTruthy())
    expect(screen.getByTestId('theme-session-badge').textContent).toContain('장마감 후')
    expect(screen.getByText('12-05 14:00')).toBeTruthy()
  })

  it('수집일과 latest_data_date가 다르면 경고(짧은 문구+툴팁)를 보인다', async () => {
    // KST 12-02 수집 vs 일봉 기준일 12-01 — 서로 다르다.
    mockClient({ collectedAt: '2026-12-02T02:39:30+00:00', latestDataDate: '2026-12-01' })
    render(<ThemeAnalysis />)
    await waitFor(() => expect(screen.getByTestId('theme-date-mismatch')).toBeTruthy())
    const warn = screen.getByTestId('theme-date-mismatch')
    expect(warn.textContent).toContain('2026-12-01')
    expect(warn.getAttribute('title')).toContain('2026-12-02')  // 수집일
    expect(warn.getAttribute('title')).toContain('2026-12-01')  // 기준일
  })

  it('last-updated 읽기 실패(또는 latest_data_date 없음)는 경고 없이 정상 렌더다', async () => {
    mockClient({ collectedAt: '2026-12-02T02:39:30+00:00', latestDataDate: null, dbReadFails: true })
    render(<ThemeAnalysis />)
    await waitFor(() => expect(screen.getByTestId('theme-session-badge')).toBeTruthy())
    expect(screen.queryByTestId('theme-date-mismatch')).toBeNull()
    expect(screen.getByText('12-02 11:39')).toBeTruthy()
  })
})
