import React, { useState } from 'react'
import type { ScreenRequest } from '../../types/filter'
// SPEC-DATA-FRESHNESS-001 (REQ-DFR-009, D1=A) — 1W 임계값 입력의 정의 식별자 툴팁.
// 임계값 입력이라 구간은 없고 정의 식별자만 보인다(AC-DFR-010 필터 바 행).
import type { W1DefinitionFields } from '../../types/stage'

type PeriodKey = 'chg_1d_min' | 'chg_1w_min' | 'chg_1m_min' | 'chg_3m_min'

interface ReturnFilterProps {
  filters: Pick<ScreenRequest, 'chg_1d_min' | 'chg_1w_min' | 'chg_1m_min' | 'chg_3m_min'>
  onChange: (key: PeriodKey, value: number | null) => void
  // 스크린 필터가 읽는 1W 정의(stage 응답 루트의 메타). 없으면 툴팁 없이 기존 표기.
  w1Definition?: W1DefinitionFields | null
}

const PERIODS: { key: PeriodKey; label: string }[] = [
  { key: 'chg_1d_min', label: '1D' },
  { key: 'chg_1w_min', label: '1W' },
  { key: 'chg_1m_min', label: '1M' },
  { key: 'chg_3m_min', label: '3M' },
]

export function ReturnFilter({ filters, onChange, w1Definition = null }: ReturnFilterProps): React.ReactElement {
  const [selectedPeriod, setSelectedPeriod] = useState<PeriodKey>('chg_1d_min')

  const handleValueChange = (e: React.ChangeEvent<HTMLInputElement>): void => {
    const raw = e.target.value
    onChange(selectedPeriod, raw === '' ? null : Number(raw))
  }

  const currentValue = filters[selectedPeriod]
  // REQ-DFR-009 — 1W 입력은 값이 아니라 임계값이므로 정의 식별자만 툴팁으로 보인다.
  const is1W = selectedPeriod === 'chg_1w_min'
  const w1Title = is1W && w1Definition
    ? `1W 필터 정의: ${w1Definition.w1_label ?? w1Definition.w1_definition_id ?? '1W'}`
    : undefined

  return (
    <div className="filter-group">
      <label className="filter-label">수익률</label>
      <select
        className="filter-select filter-select--sm"
        value={selectedPeriod}
        onChange={(e) => setSelectedPeriod(e.target.value as PeriodKey)}
      >
        {PERIODS.map((p) => (
          <option key={p.key} value={p.key}>
            {p.label}
          </option>
        ))}
      </select>
      <input
        type="number"
        className={`filter-input${w1Title ? ' def-tooltip' : ''}`}
        placeholder="최소 %"
        value={currentValue ?? ''}
        onChange={handleValueChange}
        step="0.1"
        title={w1Title}
        data-testid="return-filter-1w-input"
      />
    </div>
  )
}
