// SPEC-WEAK-BASE-LISTS-001 — WeakBaseListBar 단위 시험 (AC-WBL-012·013 칩 바 측면).
// 부모 배선·표·푸터 검증은 StockExplorerWeakBase.test.tsx (부모 렌더) 소관이다.
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { WeakBaseListBar } from '../WeakBaseListBar'

const THRESHOLDS = {
  rs_12m_strong_min: 85,
  rs_12m_weak_max: 60,
  drawdown_max_pct: -20,
  box_width_max_pct: 30,
  rs_3m_change_min: 5,
  sector_dir_flat_band: 1,
  leader_floor: 50,
}

describe('WeakBaseListBar', () => {
  it('칩 두 개(무너진 옛 주도주·베이스 후보)를 보인다', () => {
    render(<WeakBaseListBar weakBaseThresholds={THRESHOLDS} activeList={null} onListChange={vi.fn()} />)
    expect(screen.getByTestId('weak-base-chip-collapsed').textContent).toBe('무너진 옛 주도주')
    expect(screen.getByTestId('weak-base-chip-base').textContent).toBe('베이스 후보')
  })

  it('칩 설명(title)은 메타 값으로 쓴다', () => {
    render(<WeakBaseListBar weakBaseThresholds={THRESHOLDS} activeList={null} onListChange={vi.fn()} />)
    const collapsedTitle = screen.getByTestId('weak-base-chip-collapsed').getAttribute('title')
    expect(collapsedTitle).toContain('85')
    expect(collapsedTitle).toContain('60')
    expect(collapsedTitle).toContain('50')
    const baseTitle = screen.getByTestId('weak-base-chip-base').getAttribute('title')
    expect(baseTitle).toContain('-20')
    expect(baseTitle).toContain('30')
    expect(baseTitle).toContain('5')
  })

  it('임계값 메타가 −25로 바뀌면 칩 설명이 따라 간다(AC-WBL-013)', () => {
    render(
      <WeakBaseListBar
        weakBaseThresholds={{ ...THRESHOLDS, drawdown_max_pct: -25 }}
        activeList={null}
        onListChange={vi.fn()}
      />,
    )
    expect(screen.getByTestId('weak-base-chip-base').getAttribute('title')).toContain('-25')
    expect(screen.getByTestId('weak-base-chip-base').getAttribute('title')).not.toContain('-20')
  })

  it('꺼진 칩을 클릭하면 해당 목록을 켠다', () => {
    const onListChange = vi.fn()
    const { unmount } = render(<WeakBaseListBar weakBaseThresholds={THRESHOLDS} activeList={null} onListChange={onListChange} />)
    fireEvent.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(onListChange).toHaveBeenLastCalledWith('collapsed')
    unmount()
  })

  it('켜진 칩을 다시 클릭하면 끈다', () => {
    const onListChange = vi.fn()
    const { unmount } = render(<WeakBaseListBar weakBaseThresholds={THRESHOLDS} activeList="collapsed" onListChange={onListChange} />)
    fireEvent.click(screen.getByTestId('weak-base-chip-collapsed'))
    expect(onListChange).toHaveBeenLastCalledWith(null)
    unmount()
  })

  it('켜진 칩은 aria-pressed=true다', () => {
    render(<WeakBaseListBar weakBaseThresholds={THRESHOLDS} activeList="base" onListChange={vi.fn()} />)
    expect(screen.getByTestId('weak-base-chip-base').getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByTestId('weak-base-chip-collapsed').getAttribute('aria-pressed')).toBe('false')
  })

  it('메타가 없으면(기존 응답 소비자) 칩 바를 렌더하지 않는다', () => {
    render(<WeakBaseListBar weakBaseThresholds={null} activeList={null} onListChange={vi.fn()} />)
    expect(screen.queryByTestId('weak-base-list-bar')).not.toBeInTheDocument()
  })

  // AC-WBL-013 소스 단언 — 임계값 리터럴이 소스에 없다(응답 메타로만 안다).
  // 마이너스는 ASCII 하이픈과 U+2212 둘 다 검사한다(감사 D9 — 단순 \b 패턴은
  // "-20"·"−20" 둘 다 놓치므로 두 패턴으로 나눈다).
  it('소스에 임계값 리터럴(85·60·30·±20)이 없다', () => {
    const src = readFileSync(join(__dirname, '..', 'WeakBaseListBar.tsx'), 'utf-8')
    expect(src).not.toMatch(/\b(85|60)\b/)
    // "30"은 13주 박스 폭 임계값이어야 하고 "30주선"(이동평균 이름)은 예외다.
    expect(src).not.toMatch(/\b30\b(?!\s*주선)/)
    expect(src).not.toMatch(/[-−]20/)
  })
})
