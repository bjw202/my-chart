// 종목→테마 태그 훅 — SPEC-THEME-TAGS-001 REQ-TTG-011·013·015.
// 컨테이너(StockExplorer)가 이 훅을 부르고 그 결과를 종목 표와 수집 막대에 넘긴다.
// 태그 읽기는 마운트 때 한 번, 수집은 버튼(startCollect)으로만 시작한다.
import { useCallback, useEffect, useState } from 'react'
import {
  fetchStockThemeTags,
  fetchStockThemeTagsStatus,
  startStockThemeTagsCollect,
} from '../../api/themes'
import type { ThemeTagEntry, ThemeTagsStatus } from '../../api/themes'

// 수집이 도는 동안의 상태 조회 간격. running이 아니면 조회하지 않는다(위험 R12).
export const STATUS_POLL_MS = 1000

// 컨테이너가 종목 표(StockTable)와 수집 막대(ThemeTagsCollectBar)에 넘기는 상태.
// tags가 null이면 아직 읽는 중이거나 실패한 것이다(loadFailed가 원인을 구분한다).
export interface ThemeTagsState {
  tags: Record<string, ThemeTagEntry[]> | null
  completedAt: string | null
  loadFailed: boolean
  collecting: boolean
  status: ThemeTagsStatus
  startCollect: () => void
}

const INITIAL_STATUS: ThemeTagsStatus = {
  state: 'idle',
  started_at: null,
  finished_at: null,
  themes_read: 0,
  link_count: 0,
  error_count: 0,
  failure_reason: null,
}

export function useThemeTags(enabled: boolean): ThemeTagsState {
  const [tags, setTags] = useState<Record<string, ThemeTagEntry[]> | null>(null)
  const [completedAt, setCompletedAt] = useState<string | null>(null)
  const [loadFailed, setLoadFailed] = useState(false)
  const [status, setStatus] = useState<ThemeTagsStatus>(INITIAL_STATUS)
  const collecting = status.state === 'running'

  const readTags = useCallback(async () => {
    try {
      const res = await fetchStockThemeTags()
      setTags(res.tags)
      setCompletedAt(res.completed_at)
      setLoadFailed(false)
    } catch {
      // 태그 조회 실패는 화면 수준 오류가 아니라 결측 한 가지 원인이다(REQ-TTG-013)
      setLoadFailed(true)
    }
  }, [])

  // 최초 읽기 — 수집을 절대 시작하지 않는다(REQ-TTG-015: 마운트·타이머·부수 효과 금지)
  useEffect(() => {
    if (!enabled) return
    // eslint-disable-next-line react-hooks/set-state-in-effect -- readTags의 setState는 await 이후에만 도달한다(응답 도착 후). 같은 규칙은 TreemapHeatmap 등 기존 조회 효과 전반의 기준선 소음이다.
    void readTags()
  }, [enabled, readTags])

  // @MX:WARN: 상태 조회 되풀이 — running인 동안에만 되풀이하고 완료·실패·idle에서 멈춘다
  // @MX:REASON: 수집이 끝난 뒤에도 조회를 계속하면 불필요한 요청이 쌓인다(위험 R12).
  //   done이 되면 태그를 한 번 다시 읽는다(REQ-TTG-015).
  useEffect(() => {
    if (!enabled || status.state !== 'running') return
    let stopped = false
    const tick = async () => {
      try {
        const res = await fetchStockThemeTagsStatus()
        if (stopped) return
        setStatus(res.status)
        if (res.status.state === 'done') {
          void readTags()
        }
      } catch {
        // 상태 조회 1회 실패로 수집 진행 표시를 끊지 않는다 — 다음 간격에 다시 조회한다
      }
    }
    const id = window.setInterval(() => {
      void tick()
    }, STATUS_POLL_MS)
    return () => {
      stopped = true
      window.clearInterval(id)
    }
  }, [enabled, status.state, readTags])

  const startCollect = useCallback(() => {
    if (status.state === 'running') return
    void (async () => {
      try {
        const res = await startStockThemeTagsCollect()
        setStatus(res.status)
      } catch {
        // 시작 요청 자체가 실패했다 — 실패 상태로 표시한다(결함 R1)
        setStatus({ ...INITIAL_STATUS, state: 'failed', failure_reason: '수집 시작 요청이 실패했다' })
      }
    })()
  }, [status.state])

  return { tags, completedAt, loadFailed, collecting, status, startCollect }
}
