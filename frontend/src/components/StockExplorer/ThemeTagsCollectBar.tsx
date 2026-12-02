// "테마 태그 새로 받기" 수집 막대 — SPEC-THEME-TAGS-001 REQ-TTG-015.
// 수집은 이 버튼으로만 시작한다(마운트·타이머·다른 동작의 부수 효과 금지).
// 진행 표시, 마지막 수집 완료 시각, 실패 문구(결함 R1)를 한 줄 막대로 그린다.
import type { ReactElement } from 'react'
import type { ThemeTagsState } from './useThemeTags'

export function ThemeTagsCollectBar({ themeTags }: { themeTags: ThemeTagsState }): ReactElement {
  const { status, completedAt, startCollect } = themeTags
  const running = status.state === 'running'
  return (
    <div className="theme-tags-collect-bar" data-testid="theme-tags-collect-bar">
      <button
        type="button"
        className="theme-tags-collect-btn"
        data-testid="theme-tags-collect-btn"
        disabled={running}
        onClick={startCollect}
      >
        테마 태그 새로 받기
      </button>
      {running && (
        <span className="theme-tags-collect-progress" data-testid="theme-tags-collect-progress">
          테마 태그를 모으는 중…
        </span>
      )}
      {status.state === 'failed' && (
        <span
          className="theme-tags-collect-error"
          data-testid="theme-tags-collect-error"
          title={status.failure_reason ?? ''}
        >
          테마 태그 수집이 실패했다{status.failure_reason ? ` — ${status.failure_reason}` : ''}
        </span>
      )}
      {completedAt && (
        <span className="theme-tags-collect-time" data-testid="theme-tags-collect-time">
          마지막 수집: {completedAt}
        </span>
      )}
    </div>
  )
}
