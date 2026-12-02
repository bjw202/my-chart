// 종목 표 이름 칸 아래의 테마 태그 — SPEC-THEME-TAGS-001 REQ-TTG-012·013.
// 많아야 2개를 소속 종목 수 오름차순(같으면 이름순)으로 보이고, 나머지는 +k로 생략한다.
// 툴팁에는 그 종목의 테마 전체 목록과 수집 완료 시각이 있다.
import type { ReactElement } from 'react'
// 결측 표기 정본 — 새 글리프를 만들지 않는다(REQ-TTG-013, MetricCell.tsx 무수정)
import { MISSING_TEXT } from './MetricCell'
import type { ThemeTagEntry } from '../../api/themes'

interface ThemeTagsProps {
  code: string
  // 종목 코드별 테마 목록. null이면 아직 읽는 중이다.
  tags: Record<string, ThemeTagEntry[]> | null
  // 마지막 수집 완료 시각. null이면 아직 수집된 것이 없다.
  completedAt: string | null
  // 태그 읽기 API 실패 — 결측 원인 셋 중 하나다(REQ-TTG-013)
  loadFailed: boolean
}

function MissingTag({ title }: { title: string }): ReactElement {
  return (
    <span
      className="stock-theme-tags stock-theme-tags--missing"
      data-testid="stock-theme-tags"
      data-missing="true"
      title={title}
    >
      {MISSING_TEXT}
    </span>
  )
}

export function ThemeTags({ code, tags, completedAt, loadFailed }: ThemeTagsProps): ReactElement | null {
  // 결측 원인 셋 — 툴팁이 어느 원인인지 구분한다(REQ-TTG-013)
  if (loadFailed) {
    return <MissingTag title="테마 태그를 불러오지 못했다" />
  }
  if (tags === null) {
    // 아직 읽는 중 — 결측으로 오독하지 않게 아무것도 그리지 않는다
    return null
  }
  if (completedAt === null) {
    return <MissingTag title="아직 테마 태그를 수집하기 전이다" />
  }
  const entries = tags[code]
  if (!entries || entries.length === 0) {
    return <MissingTag title="속한 테마가 없다" />
  }

  // 소속 종목 수 오름차순, 같으면 이름순(사용자 결정 Q4 — 작은 테마가 더 구체적인 재료라는 가정)
  const ordered = [...entries].sort(
    (a, b) => a.members - b.members || a.theme_name.localeCompare(b.theme_name),
  )
  const shown = ordered.slice(0, 2)
  const restCount = ordered.length - shown.length
  // 툴팁 — 테마 전체 목록(쉼표·괄호가 섞인 이름도 하나의 이름으로)과 수집 완료 시각
  const tooltip = `${ordered.map((t) => `${t.theme_name}(${t.members})`).join(', ')} — 수집: ${completedAt}`

  return (
    <span className="stock-theme-tags" data-testid="stock-theme-tags" title={tooltip}>
      {shown.map((t) => (
        <span key={t.theme_id} className="stock-theme-tag">
          {t.theme_name}
        </span>
      ))}
      {restCount > 0 && (
        <span className="stock-theme-tag-more" data-testid="stock-theme-tags-more">
          +{restCount}
        </span>
      )}
    </span>
  )
}
