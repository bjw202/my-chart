import React, { useEffect, useState } from 'react'
import { useDbUpdate } from '../../hooks/useDbUpdate'
import { fetchLastUpdated } from '../../api/db'

export function DbUpdateButton(): React.ReactElement {
  const { progress, isRunning, error, triggerUpdate } = useDbUpdate()
  const [latestDate, setLatestDate] = useState<string | null>(null)

  useEffect(() => {
    fetchLastUpdated()
      .then((data) => setLatestDate(data.latest_data_date))
      .catch(() => {/* ignore */})
  }, [])

  // Refresh date after update completes — 판정 기준만 종결 상태로 바꾸고 유지한다
  // (SPEC-DATA-FRESHNESS-001 REQ-DFR-001 참고 줄. 기존 동작과 별개다).
  useEffect(() => {
    if (!isRunning && progress?.status === 'success') {
      fetchLastUpdated()
        .then((data) => setLatestDate(data.latest_data_date))
        .catch(() => {/* ignore */})
    }
  }, [isRunning, progress?.status])

  return (
    <div className="db-update">
      {latestDate && (
        <span className="db-latest-date">기준일: {latestDate}</span>
      )}
      <button
        type="button"
        className="db-update-btn"
        onClick={() => void triggerUpdate()}
        disabled={isRunning}
      >
        {isRunning ? 'DB 업데이트 중...' : 'DB 업데이트'}
      </button>

      {isRunning && progress && (
        <div className="db-update-progress">
          <div
            className="db-update-progress-bar"
            style={{ width: `${progress.progress}%` }}
          />
          <span className="db-update-progress-label">
            {progress.phase} — {Math.round(progress.progress)}%
            {progress.current_stock && ` (${progress.current_stock})`}
          </span>
        </div>
      )}

      {error && <span className="db-update-error">{error}</span>}
    </div>
  )
}
