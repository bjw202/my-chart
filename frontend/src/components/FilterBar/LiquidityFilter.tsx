import React, { useState } from 'react'

// SPEC-VALUE-LEADERS-001 (D-8·D-9): 차트 그리드 탭 필터 막대의 "5일 평균 거래대금
// 하한(억)" 입력. 기본 꺼짐이고 꺼져 있으면 요청 필드는 null(기존 스크린 결과·프리셋
// 칩 동작 그대로). 켜면 입력 기본값은 50(억원)이다. 음수는 백엔드가 422로 거부한다.
const DEFAULT_FLOOR = 50

interface LiquidityFilterProps {
  value: number | null
  onChange: (value: number | null) => void
}

export function LiquidityFilter({ value, onChange }: LiquidityFilterProps): React.ReactElement {
  const [enabled, setEnabled] = useState(value != null)

  const toggle = (): void => {
    if (enabled) {
      setEnabled(false)
      onChange(null)
    } else {
      setEnabled(true)
      onChange(DEFAULT_FLOOR)
    }
  }

  const handleInput = (e: React.ChangeEvent<HTMLInputElement>): void => {
    const raw = e.target.value
    onChange(raw === '' ? null : Number(raw))
  }

  return (
    <div className="filter-group" data-testid="liquidity-filter">
      <label className="filter-label">
        <input
          type="checkbox"
          checked={enabled}
          onChange={toggle}
          aria-label="5일 평균 거래대금 하한 사용"
        />
        {' '}5일 평균 거래대금 하한(억)
      </label>
      <input
        type="number"
        className="filter-input"
        data-testid="liquidity-floor-input"
        placeholder={String(DEFAULT_FLOOR)}
        value={value ?? ''}
        disabled={!enabled}
        onChange={handleInput}
        min={0}
        step={1}
      />
    </div>
  )
}
