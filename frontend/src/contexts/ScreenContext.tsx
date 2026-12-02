import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { screenStocks } from '../api/screen'
import { useDataVersion } from './DataLoadContext'
import type { ScreenRequest } from '../types/filter'
import { DEFAULT_SCREEN_REQUEST } from '../types/filter'
import type { ScreenResponse } from '../types/stock'

interface ScreenContextValue {
  filters: ScreenRequest
  results: ScreenResponse | null
  loading: boolean
  error: string | null
  applyFilters: (filters: ScreenRequest) => Promise<void>
  updateFilters: (partial: Partial<ScreenRequest>) => void
  clearResults: () => void
  // 현재 화면이 실제로 보여주는 모집단 수. 화면이 자체 필터를 갖는 경우(종목 탐색)
  // 그 화면이 게시하고, 게시자가 없으면 null → 푸터는 스크리닝 전체 수로 되돌아간다.
  visibleCount: number | null
  publishVisibleCount: (count: number | null) => void
}

const ScreenContext = createContext<ScreenContextValue | null>(null)

export function ScreenProvider({ children }: { children: React.ReactNode }): React.ReactElement {
  const [filters, setFilters] = useState<ScreenRequest>(DEFAULT_SCREEN_REQUEST)
  const [results, setResults] = useState<ScreenResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [visibleCount, setVisibleCount] = useState<number | null>(null)

  // REQ-DFR-004 — 사용자가 실제로 적용한 필터만 신호 뒤 재실행한다. updateFilters 로
  // 바꾼만 필터(미적용)는 재실행하지 않는다. 마지막 적용 값은 ref 에 따로 둔다.
  const lastAppliedRef = useRef<ScreenRequest | null>(null)

  const publishVisibleCount = useCallback((count: number | null) => {
    setVisibleCount((prev) => (prev === count ? prev : count))
  }, [])

  const applyFilters = useCallback(async (newFilters: ScreenRequest) => {
    lastAppliedRef.current = newFilters
    setFilters(newFilters)
    setLoading(true)
    setError(null)
    try {
      const data = await screenStocks(newFilters)
      setResults(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Screen request failed')
      setResults(null)
    } finally {
      setLoading(false)
    }
  }, [])

  const updateFilters = useCallback((partial: Partial<ScreenRequest>) => {
    setFilters((prev) => ({ ...prev, ...partial }))
  }, [])

  const clearResults = useCallback(() => {
    setResults(null)
    setFilters(DEFAULT_SCREEN_REQUEST)
    lastAppliedRef.current = null
  }, [])

  // REQ-DFR-003/004 — 성공 종결 신호 때 마지막 적용 필터로 스크린을 1회 재실행한다.
  // 사용자가 한 번도 적용하지 않았으면 재실행하지 않는다. 신호는 성공 종결에만
  // 발생하므로 실패·진행 중에는 이 효과가 산지 않는다.
  const dataVersion = useDataVersion()
  const seenDataVersionRef = useRef(0)
  useEffect(() => {
    if (dataVersion === seenDataVersionRef.current) return
    seenDataVersionRef.current = dataVersion
    const last = lastAppliedRef.current
    if (!last) return
    void applyFilters(last)
  }, [dataVersion, applyFilters])

  return (
    <ScreenContext.Provider value={{ filters, results, loading, error, applyFilters, updateFilters, clearResults, visibleCount, publishVisibleCount }}>
      {children}
    </ScreenContext.Provider>
  )
}

const noopPublish = (): void => {}

// 게시 전용 훅 — Provider 밖(단독 렌더 테스트 등)에서는 무동작이다. 보이는 모집단 수를
// 게시하려는 화면이 ScreenProvider 존재 여부에 결합되지 않게 한다.
export function usePublishVisibleCount(): (count: number | null) => void {
  return useContext(ScreenContext)?.publishVisibleCount ?? noopPublish
}

export function useScreen(): ScreenContextValue {
  const ctx = useContext(ScreenContext)
  if (!ctx) throw new Error('useScreen must be used within ScreenProvider')
  return ctx
}
