// ThemeAnalysis vitest
// AC-11: V2 503 에러 메시지 + retry 버튼 (REQ-NT3-007)
// AC-12: retry 버튼 V2 재호출 (REQ-NT3-007)
// AC-19: default mode 'full' (REQ-NT3-012, v1.0.3 amendment)
// AC-20: quick 모드 advisory 노출 (REQ-NT3-013, v1.0.3 amendment)
// AC-22: localStorage cache hit on mount → no fetch (REQ-NT3-015, v1.0.5)
// AC-23: refresh button → cache invalidate + fetch + cache rewrite (REQ-NT3-016, v1.0.5)
// AC-24: quick/full mode별 캐시 key 분리 (REQ-NT3-015, v1.0.5)
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { ThemeAnalysis } from '../ThemeAnalysis'

// axios client mock — api client 모듈 경로 기준 (컴포넌트에서는 ../../api/client 참조)
vi.mock('../../../api/client', () => ({
  default: {
    get: vi.fn(),
  },
}))

import client from '../../../api/client'

// 정상 응답 mock 데이터 (retry 성공 시나리오용)
const mockOkResponse = {
  data: {
    themes: [],
    strong_themes: [],
    metadata: {
      collected_at: '2026-05-06T00:00:00+00:00',
      theme_count: 0,
      stock_count: 0,
      elapsed_sec: 0.5,
      errors: [],
    },
  },
}

// 503 에러 mock
const mock503Error = { response: { status: 503 }, message: 'Service Unavailable' }

describe('ThemeAnalysis — V2 503 에러 처리 (AC-11)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('shows error message + retry button on V2 503', async () => {
    // 503으로 계속 실패하도록 mock
    vi.mocked(client.get).mockRejectedValue(mock503Error)

    render(<ThemeAnalysis />)

    await waitFor(() => {
      // 에러 메시지 텍스트 존재 (AC-11)
      expect(screen.getByText(/테마 데이터를 가져오지 못했습니다/i)).toBeTruthy()
      // retry 버튼 존재
      const retryBtn = screen.getByRole('button', { name: /다시 시도|retry/i })
      expect(retryBtn).toBeTruthy()
    })

    // V1 endpoint 자동 폴백 호출 부재 검증 (REQ-NT3-C-006)
    const calls = vi.mocked(client.get).mock.calls
    const v1Calls = calls.filter(([url]) => url === '/themes/snapshot' || url === '/themes/quick')
    expect(v1Calls.length).toBe(0)
  })
})

describe('ThemeAnalysis — default mode full (AC-19, REQ-NT3-012 v1.0.3)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('default mode is full — calls /themes/v2/snapshot on initial render (not /themes/v2/quick)', async () => {
    vi.mocked(client.get).mockResolvedValue({
      data: {
        themes: [],
        strong_themes: [],
        stocks: [],
        leaders: [],
        multi_theme_stocks: [],
        metadata: {
          collected_at: '2026-05-06T00:00:00+00:00',
          theme_count: 0,
          stock_count: 0,
          elapsed_sec: 0.5,
          errors: [],
        },
      },
    })

    render(<ThemeAnalysis />)

    await waitFor(() => {
      const calls = vi.mocked(client.get).mock.calls
      const snapshotCalls = calls.filter(([url]) => url === '/themes/v2/snapshot')
      expect(snapshotCalls.length).toBeGreaterThanOrEqual(1)

      // quick endpoint는 default 진입 시 호출되지 않아야 함
      const quickCalls = calls.filter(([url]) => url === '/themes/v2/quick')
      expect(quickCalls.length).toBe(0)
    })
  })
})

describe('ThemeAnalysis — quick 모드 advisory (AC-20, REQ-NT3-013 v1.0.3)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('shows advisory when mode is toggled to quick (default full has no advisory)', async () => {
    vi.mocked(client.get).mockResolvedValue({
      data: {
        themes: [],
        strong_themes: [],
        stocks: [],
        leaders: [],
        multi_theme_stocks: [],
        metadata: {
          collected_at: '2026-05-06T00:00:00+00:00',
          theme_count: 0,
          stock_count: 0,
          elapsed_sec: 0.5,
          errors: [],
        },
      },
    })

    render(<ThemeAnalysis />)

    // default full → advisory 미노출
    await waitFor(() => {
      expect(screen.queryByTestId('theme-quick-advisory')).toBeNull()
    })

    // "빠른 조회" 토글 클릭
    fireEvent.click(screen.getByRole('button', { name: /빠른 조회/i }))

    // advisory 노출 검증
    await waitFor(() => {
      const advisory = screen.queryByTestId('theme-quick-advisory')
      expect(advisory).not.toBeNull()
      expect(advisory?.textContent).toContain('빠른 조회 모드')
    })
  })
})

describe('ThemeAnalysis — retry 버튼 V2 재호출 (AC-12)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('retry button triggers V2 endpoint re-fetch', async () => {
    // REQ-DFR-008: 마운트 때 client.get의 첫 호출은 /db/last-updated다. Once 큐를 테마
    // 호출과 공유하면 503이 이 조회에 잘못 소비되므로, DB 업데이트 시각 조회를 성공으로
    // 먼저 큐에 넣어 503이 테마 엔드포인트에 가도록 한다(리더 승인 2026-12-03 최소 보강).
    vi.mocked(client.get).mockResolvedValueOnce({ data: { last_updated: null, latest_data_date: null, daily_db_size: 0, weekly_db_size: 0 } })
    // 첫 번째 호출: 503 실패
    vi.mocked(client.get).mockRejectedValueOnce(mock503Error)

    render(<ThemeAnalysis />)

    // 에러 상태 + retry 버튼 대기
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /다시 시도|retry/i })).toBeTruthy()
    })

    // 두 번째 호출(retry): 200 성공으로 mock 교체
    vi.mocked(client.get).mockResolvedValueOnce(mockOkResponse)

    // retry 버튼 클릭
    fireEvent.click(screen.getByRole('button', { name: /다시 시도|retry/i }))

    await waitFor(() => {
      // V2 endpoint 추가 호출 검증 (총 2회 이상 — 첫 503 + retry)
      const calls = vi.mocked(client.get).mock.calls
      const v2Calls = calls.filter(([url]) => typeof url === 'string' && url.startsWith('/themes/v2/'))
      expect(v2Calls.length).toBeGreaterThanOrEqual(2)
    })
  })
})

// localStorage 캐시 fixture 빌더
const buildCacheEntry = (themeName: string, savedAt = '2026-05-06T10:00:00+00:00') => ({
  // SPEC-THEME-TABLE-FIX-001 (AC-TTF-012): CACHE_VERSION이 'v2'로 올라 현재 버전 항목은 'v2'다.
  cache_version: 'v2',
  saved_at: savedAt,
  data: {
    themes: [{
      theme_id: 1,
      theme_name: themeName,
      change_pct: 5,
      change_pct_3d: 7,
      momentum_score: null,
      breadth_ratio: null,
      theme_description: '캐시된 테마 설명',
    }],
    strong_themes: [{
      theme_id: 1,
      theme_name: themeName,
      change_pct: 5,
      change_pct_3d: 7,
      momentum_score: null,
      breadth_ratio: null,
      theme_description: '캐시된 테마 설명',
    }],
    stocks: [],
    leaders: [],
    multi_theme_stocks: [],
    metadata: {
      collected_at: '2026-05-06T10:00:00+00:00',
      theme_count: 1,
      stock_count: 0,
      elapsed_sec: 30,
      errors: [],
    },
  },
})

// 캐시 히트 단언은 "테마 조회가 없다"로 좁힌다 — REQ-DFR-008의 /db/last-updated 1회는
// 마운트 때 항상 불리므로 제외한다(리더 승인 2026-12-03, 약화 없음: 캐시 히트인데 테마
// 엔드포인트가 불리면 이 단언은 여전히 RED다).
const themeCallCount = (): number =>
  vi.mocked(client.get).mock.calls.filter(([url]) => typeof url === 'string' && url.startsWith('/themes')).length

describe('ThemeAnalysis — localStorage cache hit on mount (AC-22, REQ-NT3-015 v1.0.5)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('skips fetch and renders cached data when full cache exists at mount', async () => {
    const cached = buildCacheEntry('CachedTheme')
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify(cached))

    // network mock도 준비하되 호출되어선 안 됨
    vi.mocked(client.get).mockResolvedValue(mockOkResponse)

    render(<ThemeAnalysis />)

    // 캐시 데이터가 즉시 렌더링됨 (랭킹 테이블 + detail panel 양쪽에 등장 가능)
    await waitFor(() => {
      expect(screen.getAllByText('CachedTheme').length).toBeGreaterThan(0)
    })

    // network fetch는 호출되지 않음 (cache hit)
    expect(themeCallCount()).toBe(0)
  })

  it('treats cache as missing when cache_version mismatches and fetches', async () => {
    // v0 (오래된 schema) → 무효화되어야 함
    const stale = { ...buildCacheEntry('Stale'), cache_version: 'v0' }
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify(stale))

    vi.mocked(client.get).mockResolvedValue(mockOkResponse)

    render(<ThemeAnalysis />)

    await waitFor(() => {
      // schema mismatch → fetch 발생
      const calls = vi.mocked(client.get).mock.calls
      expect(calls.some(([url]) => url === '/themes/v2/snapshot')).toBe(true)
    })
  })
})

describe('ThemeAnalysis — refresh button invalidates cache + new fetch (AC-23, REQ-NT3-016 v1.0.5)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('refresh button removes cache, triggers fetch, and rewrites cache with new response', async () => {
    // 사전 cache (이전 데이터)
    const oldCache = buildCacheEntry('OldData')
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify(oldCache))

    // 새 응답 (refresh 후 받게 될 데이터)
    vi.mocked(client.get).mockResolvedValue({
      data: {
        themes: [{
          theme_id: 99,
          theme_name: 'RefreshedData',
          change_pct: 10,
          change_pct_3d: 12,
          momentum_score: null,
          breadth_ratio: null,
          theme_description: '새로 받아온 설명',
        }],
        strong_themes: [{
          theme_id: 99,
          theme_name: 'RefreshedData',
          change_pct: 10,
          change_pct_3d: 12,
          momentum_score: null,
          breadth_ratio: null,
          theme_description: '새로 받아온 설명',
        }],
        stocks: [],
        leaders: [],
        multi_theme_stocks: [],
        metadata: {
          collected_at: '2026-05-06T11:00:00+00:00',
          theme_count: 1,
          stock_count: 0,
          elapsed_sec: 31,
          errors: [],
        },
      },
    })

    render(<ThemeAnalysis />)

    // 처음에는 cache hit으로 fetch 안 함, OldData 표시
    await waitFor(() => {
      expect(screen.getAllByText('OldData').length).toBeGreaterThan(0)
    })
    expect(themeCallCount()).toBe(0)

    // 🔄 갱신 버튼 클릭
    const refreshBtn = screen.getByTestId('theme-refresh-button')
    fireEvent.click(refreshBtn)

    // V2 endpoint 호출 발생 + 새 데이터 표시
    await waitFor(() => {
      const calls = vi.mocked(client.get).mock.calls
      expect(calls.some(([url]) => url === '/themes/v2/snapshot')).toBe(true)
    })
    await waitFor(() => {
      expect(screen.getAllByText('RefreshedData').length).toBeGreaterThan(0)
    })

    // localStorage가 새 응답으로 덮어쓰여짐
    const updated = JSON.parse(localStorage.getItem('theme-analysis-cache-full')!)
    expect(updated.cache_version).toBe('v2')
    expect(updated.data.themes[0].theme_name).toBe('RefreshedData')
  })
})

describe('ThemeAnalysis — quick/full 모드별 캐시 key 분리 (AC-24, REQ-NT3-015 v1.0.5)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('quick cache is not used when default mode is full', async () => {
    // quick mode cache만 저장 (full 부재)
    localStorage.setItem('theme-analysis-cache-quick', JSON.stringify(buildCacheEntry('QuickOnly')))

    vi.mocked(client.get).mockResolvedValue(mockOkResponse)

    render(<ThemeAnalysis />)

    // default가 'full'이므로 quick 캐시는 무시 → fetch 발생
    await waitFor(() => {
      const calls = vi.mocked(client.get).mock.calls
      expect(calls.some(([url]) => url === '/themes/v2/snapshot')).toBe(true)
      expect(calls.some(([url]) => url === '/themes/v2/quick')).toBe(false)
    })
  })

  it('mode toggle to quick uses quick cache without fetching when present', async () => {
    // full cache 저장 (default 진입 시 사용)
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify(buildCacheEntry('FullCached')))
    // quick cache도 저장 (quick 토글 시 사용)
    localStorage.setItem('theme-analysis-cache-quick', JSON.stringify(buildCacheEntry('QuickCached')))

    vi.mocked(client.get).mockResolvedValue(mockOkResponse)

    render(<ThemeAnalysis />)

    // default full → FullCached 표시, fetch 0
    await waitFor(() => {
      expect(screen.getAllByText('FullCached').length).toBeGreaterThan(0)
    })
    expect(themeCallCount()).toBe(0)

    // quick 토글
    fireEvent.click(screen.getByRole('button', { name: /빠른 조회/i }))

    // quick cache hit → QuickCached 표시, 여전히 fetch 0
    await waitFor(() => {
      expect(screen.getAllByText('QuickCached').length).toBeGreaterThan(0)
    })
    expect(themeCallCount()).toBe(0)
  })
})

// ---------------------------------------------------------------------------
// SPEC-THEME-TABLE-FIX-001 — AC-TTF-005 (정렬에서 결측은 항상 뒤), AC-TTF-012 (CACHE_VERSION v2)
// ---------------------------------------------------------------------------

// AC-TTF-005 Given: 테마 4개 — A(+2, 0.6), B(+1, 1.2), C(−1, −0.6), D(결측, 결측)
const fourSortThemes = [
  { theme_id: 1, theme_name: 'A', change_pct: 2, change_pct_3d: 2 as number | null, momentum_score: 0.6, breadth_ratio: null },
  { theme_id: 2, theme_name: 'B', change_pct: 1, change_pct_3d: 1 as number | null, momentum_score: 1.2, breadth_ratio: null },
  { theme_id: 3, theme_name: 'C', change_pct: -1, change_pct_3d: -1 as number | null, momentum_score: -0.6, breadth_ratio: null },
  { theme_id: 4, theme_name: 'D', change_pct: 0, change_pct_3d: null, momentum_score: null, breadth_ratio: null },
]

const sortMockResponse = {
  data: {
    themes: fourSortThemes,
    strong_themes: fourSortThemes,
    stocks: [],
    leaders: [],
    multi_theme_stocks: [],
    metadata: {
      collected_at: '2026-12-02T00:00:00+00:00',
      theme_count: 4,
      stock_count: 0,
      elapsed_sec: 0.5,
      errors: [],
    },
  },
}

// tbody 행의 첫 칸(theme_name)들을 표시 순서대로 읽는다
const rowNames = (container: HTMLElement): string[] =>
  Array.from(container.querySelectorAll('tbody tr td:first-child')).map(
    td => (td as HTMLElement).textContent ?? ''
  )

describe('ThemeAnalysis — 정렬에서 결측은 항상 뒤 (AC-TTF-005, REQ-TTF-006)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('3일등락률 내림차순 [A,B,C,D], 오름차순 [C,B,A,D] — 결측 D는 항상 맨 뒤', async () => {
    vi.mocked(client.get).mockResolvedValue(sortMockResponse)
    const { container } = render(<ThemeAnalysis />)

    await waitFor(() => {
      expect(container.querySelector('tbody tr')).not.toBeNull()
    })

    fireEvent.click(screen.getByText('3일등락률'))
    expect(rowNames(container)).toEqual(['A', 'B', 'C', 'D'])

    fireEvent.click(screen.getByText('3일등락률'))
    expect(rowNames(container)).toEqual(['C', 'B', 'A', 'D'])
  })

  it('모멘텀점수 내림차순 [B,A,C,D], 오름차순 [C,A,B,D] — 결측 D는 항상 맨 뒤', async () => {
    vi.mocked(client.get).mockResolvedValue(sortMockResponse)
    const { container } = render(<ThemeAnalysis />)

    await waitFor(() => {
      expect(container.querySelector('tbody tr')).not.toBeNull()
    })

    fireEvent.click(screen.getByText('모멘텀점수'))
    expect(rowNames(container)).toEqual(['B', 'A', 'C', 'D'])

    fireEvent.click(screen.getByText('모멘텀점수'))
    expect(rowNames(container)).toEqual(['C', 'A', 'B', 'D'])
  })
})

describe('ThemeAnalysis — CACHE_VERSION v2로 올라 옛 캐시는 미스 (AC-TTF-012, REQ-TTF-010)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it("'v1' 항목은 미스라 마운트 때 fetch가 불린다", async () => {
    const stale = { ...buildCacheEntry('OldV1'), cache_version: 'v1' }
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify(stale))
    vi.mocked(client.get).mockResolvedValue(mockOkResponse)

    render(<ThemeAnalysis />)

    await waitFor(() => {
      const calls = vi.mocked(client.get).mock.calls
      expect(calls.some(([url]) => url === '/themes/v2/snapshot')).toBe(true)
    })
  })

  it("'v2' 항목은 히트라 fetch가 불리지 않는다", async () => {
    const fresh = { ...buildCacheEntry('FreshV2'), cache_version: 'v2' }
    localStorage.setItem('theme-analysis-cache-full', JSON.stringify(fresh))
    vi.mocked(client.get).mockResolvedValue(mockOkResponse)

    render(<ThemeAnalysis />)

    await waitFor(() => {
      expect(screen.getAllByText('FreshV2').length).toBeGreaterThan(0)
    })
    expect(themeCallCount()).toBe(0)
  })
})
