import { useCallback, useEffect, useRef, useState } from 'react'
import { startDbUpdate, subscribeDbStatus } from '../api/db'
import type { UpdateProgress } from '../types/chart'
import { useDataVersionBump } from '../contexts/DataLoadContext'

// SPEC-DATA-FRESHNESS-001 REQ-DFR-001/002 — 완료 판정은 진행률 100% 추정이 아니라
// 스트림이 실는 명시적 종결 상태(status)로 한다. 성공 종결마다 전용 데이터 갱신 신호
// (DataLoadContext.dataVersion)를 같은 업데이트에 정확히 한 번 올린다. 이 신호는 그
// 자체로 조회·캐시 비움·refreshTick 변화를 일으키지 않는다(연결은 REQ-DFR-003/016).
interface DbUpdateState {
  progress: UpdateProgress | null
  isRunning: boolean
  error: string | null
  triggerUpdate: () => Promise<void>
}

export function useDbUpdate(): DbUpdateState {
  const [progress, setProgress] = useState<UpdateProgress | null>(null)
  const [isRunning, setIsRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const unsubscribeRef = useRef<(() => void) | null>(null)
  const bumpDataVersion = useDataVersionBump()
  // 같은 업데이트(스트림 재연결·중복 종결 프레임 포함)에 신호 재발생을 막는 가드.
  // triggerUpdate 시작 때마다 리셋한다.
  const signaledRef = useRef(false)

  useEffect(() => {
    return () => {
      unsubscribeRef.current?.()
    }
  }, [])

  const triggerUpdate = useCallback(async () => {
    if (isRunning) return
    setIsRunning(true)
    setError(null)
    setProgress(null)
    signaledRef.current = false

    try {
      await startDbUpdate()
      unsubscribeRef.current?.()
      unsubscribeRef.current = subscribeDbStatus(
        (p) => {
          setProgress(p)
          if (p.status === 'success') {
            // REQ-DFR-001 — 성공 종결마다 정확히 한 번(중복 종결 프레임·재연결 포함 1회).
            if (!signaledRef.current) {
              signaledRef.current = true
              bumpDataVersion()
            }
            setIsRunning(false)
            unsubscribeRef.current?.()
            unsubscribeRef.current = null
          } else if (p.status === 'failure') {
            // REQ-DFR-002 — 실패 종결: 백엔드 오류 문구를 보이고 신호는 내지 않는다.
            setError(p.error_message ?? 'DB 업데이트 실패')
            setIsRunning(false)
            unsubscribeRef.current?.()
            unsubscribeRef.current = null
          }
        },
        () => {
          // REQ-DFR-002 — 종결 상태 없이 스트림이 닫히면 "상태 확인 불가".
          unsubscribeRef.current?.()
          unsubscribeRef.current = null
          if (!signaledRef.current) {
            setError('상태 확인 불가')
          }
          setIsRunning(false)
        }
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'DB update failed')
      setIsRunning(false)
    }
  }, [isRunning, bumpDataVersion])

  return { progress, isRunning, error, triggerUpdate }
}
