// RED: ThemeRankingTable — theme_description tooltip 렌더링 검증 (SPEC-NAVER-THEME-003 AC-4, AC-5)
import { describe, it, expect, vi } from 'vitest'
import { render } from '@testing-library/react'
import { ThemeRankingTable } from '../ThemeRankingTable'

// 공통 props (sort/callback 무관)
const defaultProps = {
  sortField: 'change_pct',
  sortDirection: 'desc' as const,
  onSort: vi.fn(),
  onThemeClick: vi.fn(),
  selectedThemeId: null,
}

// AC-4: theme_description 채워진 셀에 title 속성 존재
describe('ThemeRankingTable — theme_description Tooltip 렌더링 (AC-4)', () => {
  it('renders title attribute when theme_description present', () => {
    const themes = [
      {
        theme_id: 1,
        theme_name: '전선',
        change_pct: 9.2,
        change_pct_3d: 12.0,
        theme_description: '각종 전선 및 전람(電纜) 제조 테마',
      },
    ]

    const { container } = render(
      <ThemeRankingTable {...defaultProps} themes={themes} />
    )

    // theme_name 셀에 title 속성이 description 값으로 설정되어야 함
    const cellWithDesc = container.querySelector('td[title="각종 전선 및 전람(電纜) 제조 테마"]')
    expect(cellWithDesc).not.toBeNull()
    expect(cellWithDesc?.textContent).toContain('전선')
  })
})

// AC-5: theme_description null/undefined/빈 문자열 시 title 속성 hidden (D-4)
describe('ThemeRankingTable — null/undefined/empty description hidden (AC-5)', () => {
  it('omits title attribute when theme_description is null', () => {
    const themes = [
      {
        theme_id: 1,
        theme_name: 'NullDesc',
        change_pct: 1.0,
        change_pct_3d: 1.0,
        theme_description: null,
      },
    ]

    const { container } = render(
      <ThemeRankingTable {...defaultProps} themes={themes} />
    )

    const rows = container.querySelectorAll('tbody tr')
    rows.forEach(row => {
      // theme_name 셀은 첫 번째 td
      const nameCell = row.querySelector('td:first-child')
      const titleAttr = nameCell?.getAttribute('title')
      // title 속성 없거나 빈 문자열이어야 함 (hidden — D-4)
      expect(titleAttr === null || titleAttr === '' || titleAttr === undefined).toBe(true)
    })
  })

  it('omits title attribute when theme_description is undefined', () => {
    const themes = [
      {
        theme_id: 2,
        theme_name: 'NoDesc',
        change_pct: 1.0,
        change_pct_3d: 1.0,
        // theme_description 미포함
      },
    ]

    const { container } = render(
      <ThemeRankingTable {...defaultProps} themes={themes} />
    )

    const rows = container.querySelectorAll('tbody tr')
    rows.forEach(row => {
      const nameCell = row.querySelector('td:first-child')
      const titleAttr = nameCell?.getAttribute('title')
      expect(titleAttr === null || titleAttr === '' || titleAttr === undefined).toBe(true)
    })
  })

  it('omits title attribute when theme_description is empty string', () => {
    const themes = [
      {
        theme_id: 3,
        theme_name: 'EmptyDesc',
        change_pct: 1.0,
        change_pct_3d: 1.0,
        theme_description: '',
      },
    ]

    const { container } = render(
      <ThemeRankingTable {...defaultProps} themes={themes} />
    )

    const rows = container.querySelectorAll('tbody tr')
    rows.forEach(row => {
      const nameCell = row.querySelector('td:first-child')
      const titleAttr = nameCell?.getAttribute('title')
      // 빈 문자열도 hidden — D-4 (|| 연산자로 보장)
      expect(titleAttr === null || titleAttr === '' || titleAttr === undefined).toBe(true)
    })
  })
})

// ---------------------------------------------------------------------------
// SPEC-THEME-TABLE-FIX-001 — AC-TTF-004 (결측 칸 표시·열 유지), AC-TTF-010 (대표종목 렌더)
// 둘 다 [불변] — 현행 렌더(MetricCell + ?? MISSING_TEXT)가 이미 이렇게 그린다 (RED 없음이 정상)
// ---------------------------------------------------------------------------

describe('ThemeRankingTable — 결측 칸 표시와 열 유지 (AC-TTF-004, REQ-TTF-005)', () => {
  it('3일·모멘텀 칸이 –이고 3일 칸 배경은 transparent, 두 열 머리글이 있다', () => {
    const themes = [
      {
        theme_id: 1,
        theme_name: '결측테마',
        change_pct: 1.0,
        change_pct_3d: null as unknown as number,
        momentum_score: null as unknown as number,
      },
    ]

    const { container } = render(
      <ThemeRankingTable {...defaultProps} themes={themes} />
    )

    const headers = Array.from(container.querySelectorAll('thead th')).map(
      th => th.textContent ?? ''
    )
    expect(headers).toContain('3일등락률')
    expect(headers).toContain('모멘텀점수')

    const cells = Array.from(container.querySelectorAll('tbody tr td')) as HTMLElement[]
    // 열 순서: 테마명, 등락률, 3일등락률, 모멘텀점수, 상승비율, 대표종목
    expect(cells[2]?.textContent).toBe('–')
    expect(cells[2]?.style.background).toBe('transparent')
    expect(cells[3]?.textContent).toBe('–')
  })
})

describe('ThemeRankingTable — 대표종목 문자열을 그대로 그린다 (AC-TTF-010, REQ-TTF-009)', () => {
  it('문자열은 주어진 그대로, null/undefined는 –', () => {
    const themes = [
      {
        theme_id: 1,
        theme_name: '채움테마',
        change_pct: 1,
        change_pct_3d: 2,
        top_stocks_preview: '한미반도체, 아모텍, 프로텍',
      },
      {
        theme_id: 2,
        theme_name: '빈테마',
        change_pct: 0.5,
        change_pct_3d: -1,
        top_stocks_preview: null as unknown as string,
      },
    ]

    const { container } = render(
      <ThemeRankingTable {...defaultProps} themes={themes} />
    )

    const rows = container.querySelectorAll('tbody tr')
    const firstCells = rows[0]?.querySelectorAll('td')
    const secondCells = rows[1]?.querySelectorAll('td')
    expect(firstCells?.[5]?.textContent).toBe('한미반도체, 아모텍, 프로텍')
    expect(secondCells?.[5]?.textContent).toBe('–')
  })
})
