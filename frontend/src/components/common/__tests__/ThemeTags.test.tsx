// SPEC-THEME-TAGS-001 — ThemeTags 단위 시험(보조).
// 판정은 StockExplorerThemeTags.test.tsx의 컨테이너 렌더 시험이다(acceptance.md §A-4).
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ThemeTags } from '../ThemeTags'
import type { ThemeTagEntry } from '../../../api/themes'
import { MISSING_TEXT } from '../MetricCell'

const COMPLETED = '2026-12-02T15:30:00'

function tagsOf(...entries: ThemeTagEntry[]): Record<string, ThemeTagEntry[]> {
  return { '311690': entries }
}

describe('ThemeTags 단위 — 표시 규칙 (REQ-TTG-012)', () => {
  it('소속 종목 수 오름차순 2개, 같으면 이름순, 나머지 +k', () => {
    render(
      <ThemeTags
        code="311690"
        completedAt={COMPLETED}
        loadFailed={false}
        tags={tagsOf(
          { theme_id: 1, theme_name: '다테마', members: 90 },
          { theme_id: 2, theme_name: '가테마', members: 30 },
          { theme_id: 3, theme_name: '나테마', members: 12 },
          { theme_id: 4, theme_name: 'A테마', members: 12 },
        )}
      />,
    )
    const el = screen.getByTestId('stock-theme-tags')
    const shown = Array.from(el.querySelectorAll('.stock-theme-tag')).map((e) => e.textContent)
    // members 12가 두 개 — 이름순으로 A테마, 나테마가 먼저다
    expect(shown).toEqual(['A테마', '나테마'])
    expect(screen.getByText('+2')).toBeInTheDocument()
  })

  it('툴팁에 전체 목록과 수집 완료 시각이 있다', () => {
    render(
      <ThemeTags
        code="311690"
        completedAt={COMPLETED}
        loadFailed={false}
        tags={tagsOf(
          { theme_id: 1, theme_name: '가테마', members: 30 },
          { theme_id: 2, theme_name: '나테마', members: 12 },
        )}
      />,
    )
    const title = screen.getByTestId('stock-theme-tags').getAttribute('title') ?? ''
    expect(title).toContain('가테마')
    expect(title).toContain('나테마')
    expect(title).toContain(COMPLETED)
  })

  it('테마가 정확히 2개면 +k가 없고, 1개면 하나만 보인다', () => {
    const { rerender } = render(
      <ThemeTags
        code="311690"
        completedAt={COMPLETED}
        loadFailed={false}
        tags={tagsOf(
          { theme_id: 1, theme_name: '가테마', members: 30 },
          { theme_id: 2, theme_name: '나테마', members: 12 },
        )}
      />,
    )
    expect(screen.queryByText(/^\+\d+$/)).toBeNull()

    rerender(
      <ThemeTags
        code="311690"
        completedAt={COMPLETED}
        loadFailed={false}
        tags={tagsOf({ theme_id: 1, theme_name: '가테마', members: 30 })}
      />,
    )
    expect(screen.getByText('가테마')).toBeInTheDocument()
    expect(screen.queryByText(/^\+\d+$/)).toBeNull()
  })
})

describe('ThemeTags 단위 — 결측 세 경우 (REQ-TTG-013)', () => {
  it('조회 실패 → 불러오기 실패 결측', () => {
    render(<ThemeTags code="311690" completedAt={null} loadFailed tags={null} />)
    const el = screen.getByTestId('stock-theme-tags')
    expect(el.textContent).toBe(MISSING_TEXT)
    expect(el.getAttribute('title')).toContain('불러오지 못했다')
  })

  it('저장이 없으면 → 수집 전 결측', () => {
    render(<ThemeTags code="311690" completedAt={null} loadFailed={false} tags={{}} />)
    const el = screen.getByTestId('stock-theme-tags')
    expect(el.textContent).toBe(MISSING_TEXT)
    expect(el.getAttribute('title')).toContain('수집하기 전')
  })

  it('연결이 없으면 → 속한 테마 없음 결측', () => {
    render(<ThemeTags code="311690" completedAt={COMPLETED} loadFailed={false} tags={{}} />)
    const el = screen.getByTestId('stock-theme-tags')
    expect(el.textContent).toBe(MISSING_TEXT)
    expect(el.getAttribute('title')).toContain('속한 테마')
  })

  it('아직 읽는 중이면 아무것도 그리지 않는다', () => {
    const { container } = render(
      <ThemeTags code="311690" completedAt={null} loadFailed={false} tags={null} />,
    )
    expect(container.textContent).toBe('')
  })

  it('테마 이름에 쉼표·괄호가 있어도 하나의 이름으로 다룬다', () => {
    render(
      <ThemeTags
        code="311690"
        completedAt={COMPLETED}
        loadFailed={false}
        tags={tagsOf(
          { theme_id: 1, theme_name: '코리아 밸류업 지수(Korea Value-up Index)', members: 20 },
        )}
      />,
    )
    expect(screen.getByText('코리아 밸류업 지수(Korea Value-up Index)')).toBeInTheDocument()
  })
})
