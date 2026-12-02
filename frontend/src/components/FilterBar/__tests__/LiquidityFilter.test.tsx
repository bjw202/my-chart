// SPEC-VALUE-LEADERS-001 M6 — 유동성 하한 입력 → 스크린 요청 필드 계약.
// AC-VLD-016 (6)(8) + D-9 — 첫 렌더 꺼짐(null), 켜면 기본값 50, 입력 값 전달.
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { LiquidityFilter } from '../LiquidityFilter'

describe('SPEC-VALUE-LEADERS-001 — LiquidityFilter (AC-VLD-016 (6)(8), D-9)', () => {
  it('첫 렌더 상태는 꺼짐이고 입력이 비활성이다 — value는 null로 유지된다 (8)', () => {
    const onChange = vi.fn()
    render(<LiquidityFilter value={null} onChange={onChange} />)
    const toggle = screen.getByLabelText('5일 평균 거래대금 하한 사용') as HTMLInputElement
    expect(toggle.checked).toBe(false)
    const input = screen.getByTestId('liquidity-floor-input') as HTMLInputElement
    expect(input.disabled).toBe(true)
    expect(input.value).toBe('')
    expect(onChange).not.toHaveBeenCalled()
  })

  it('켜면 입력 기본값은 50이고 onChange(null→50)을 부른다 (8, D-9)', () => {
    const onChange = vi.fn()
    render(<LiquidityFilter value={null} onChange={onChange} />)
    const toggle = screen.getByLabelText('5일 평균 거래대금 하한 사용')
    fireEvent.click(toggle)
    expect(onChange).toHaveBeenCalledWith(50)
  })

  it('하한 입력에 50을 넣으면 요청 필드 값이 50으로 전달된다 (6)', () => {
    const onChange = vi.fn()
    render(<LiquidityFilter value={10} onChange={onChange} />)
    const input = screen.getByTestId('liquidity-floor-input')
    fireEvent.change(input, { target: { value: '50' } })
    expect(onChange).toHaveBeenCalledWith(50)
  })

  it('입력을 비우면 null로 전달된다', () => {
    const onChange = vi.fn()
    render(<LiquidityFilter value={10} onChange={onChange} />)
    const input = screen.getByTestId('liquidity-floor-input')
    fireEvent.change(input, { target: { value: '' } })
    expect(onChange).toHaveBeenCalledWith(null)
  })

  it('라벨 "5일 평균 거래대금 하한(억)"이 보인다 (3)', () => {
    render(<LiquidityFilter value={null} onChange={vi.fn()} />)
    expect(screen.getByText('5일 평균 거래대금 하한(억)')).not.toBeNull()
  })
})
