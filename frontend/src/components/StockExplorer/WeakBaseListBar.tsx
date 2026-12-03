// SPEC-WEAK-BASE-LISTS-001 REQ-WBL-012 (D1=A) — 종목 탐색기 안의 목록 선택 칩 바.
// "무너진 옛 주도주"·"베이스 후보" 두 칩. 임계값은 응답 메타(weak_base_thresholds)
// 로만 안다 — 이 파일에 임계값 리터럴을 두지 않는다(REQ-WBL-008·AC-WBL-013).
// 메타가 없는 응답(기존 응답 소비자)이면 칩 바를 렌더하지 않는다(선택 필드 기본값).
import type { ReactElement } from 'react'

export type WeakBaseListId = 'collapsed' | 'base'

// 재사용하는 칩 UI 클래스 — 섹터 필터 칩과 같은 보기(좁은 범위만 별도 CSS).
const CHIP_BASE = 'weak-base-chip'

function chipTitle(thresholds: Record<string, number>, listId: WeakBaseListId): string {
  const strong = thresholds.rs_12m_strong_min
  const weak = thresholds.rs_12m_weak_max
  const dd = thresholds.drawdown_max_pct
  const box = thresholds.box_width_max_pct
  const rs3m = thresholds.rs_3m_change_min
  if (listId === 'collapsed') {
    return `13주 전 RS ≥ ${strong} → 지금 RS < ${weak}, 5일 평균 거래대금 ≥ ${thresholds.leader_floor}억`
  }
  // t45 — 베이스 후보에도 5일 평균 거래대금 하한(base_tv_floor)이 판정 조건이다.
  // 이전 응답에는 이 키가 없으므로, 없으면 대금 조건을 붙이지 않는다.
  const tv = thresholds.base_tv_floor
  const tvPart = tv != null ? `, 5일 평균 거래대금 ≥ ${tv}억` : ''
  return `52주 고점 대비 ${dd}% 이하, 30주선 평평, 13주 박스 폭 ≤ ${box}%, RS3M 변화 ≥ +${rs3m}${tvPart}`
}

export function WeakBaseListBar({
  weakBaseThresholds,
  activeList,
  onListChange,
}: {
  weakBaseThresholds: Record<string, number> | null | undefined
  activeList: WeakBaseListId | null
  onListChange: (next: WeakBaseListId | null) => void
}): ReactElement | null {
  if (!weakBaseThresholds) return null
  const chips: Array<{ id: WeakBaseListId; label: string }> = [
    { id: 'collapsed', label: '무너진 옛 주도주' },
    { id: 'base', label: '베이스 후보' },
  ]
  return (
    <div className="weak-base-list-bar" data-testid="weak-base-list-bar">
      {chips.map((chip) => {
        const active = activeList === chip.id
        return (
          <button
            key={chip.id}
            type="button"
            className={`${CHIP_BASE}${active ? ' weak-base-chip--active' : ''}`}
            data-testid={`weak-base-chip-${chip.id}`}
            aria-pressed={active}
            title={chipTitle(weakBaseThresholds, chip.id)}
            onClick={() => onListChange(active ? null : chip.id)}
          >
            {chip.label}
          </button>
        )
      })}
    </div>
  )
}
