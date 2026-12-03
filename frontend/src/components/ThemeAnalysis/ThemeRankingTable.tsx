// @MX:NOTE: [AUTO] ThemeRankingTable은 강세 테마 목록을 정렬 가능한 테이블로 렌더링; theme_description hover tooltip 지원
// @MX:SPEC: SPEC-NAVER-THEME-001 REQ-NT-005, SPEC-NAVER-THEME-003 REQ-NT3-004, SPEC-THEME-DISPLAY-UNIFY-001
import type { ReactElement } from 'react'
import type { ThemeItem } from '../../api/themes'
import { MetricCell, percent2, toMetricValue, MISSING_TEXT } from '../common/MetricCell'

interface ThemeRankingTableProps {
  themes: ThemeItem[]
  sortField: string
  sortDirection: 'asc' | 'desc'
  onSort: (field: string) => void
  onThemeClick: (themeId: number) => void
  selectedThemeId: number | null
}

const COLUMNS: { label: string; field: string; align: 'left' | 'right'; title?: string }[] = [
  { label: '테마명', field: 'theme_name', align: 'left' },
  { label: '등락률', field: 'change_pct', align: 'right' },
  // 서버가 소속 종목 3거래일 수익률 중앙값으로 계산해 내려온다 (t46)
  { label: '3일등락률', field: 'change_pct_3d', align: 'right', title: '소속 종목 3거래일 수익률 중앙값' },
  { label: '모멘텀점수', field: 'momentum_score', align: 'right' },
  { label: '상승비율', field: 'breadth_ratio', align: 'right' },
  { label: '대표종목', field: 'top_stocks_preview', align: 'left' },
]

function getChangePctColor(value: number | null | undefined): string {
  // 결측(null·undefined)은 배경을 입히지 않는다 — 런타임 비교 전에 명시적으로 걸러낸다 (REQ-TTF-005)
  if (value == null) return 'transparent'
  if (value > 0) return `rgba(38, 166, 154, ${Math.min(Math.abs(value) / 10, 0.4)})`
  if (value < 0) return `rgba(239, 83, 80, ${Math.min(Math.abs(value) / 10, 0.4)})`
  return 'transparent'
}

export function ThemeRankingTable({
  themes,
  sortField,
  sortDirection,
  onSort,
  onThemeClick,
  selectedThemeId,
}: ThemeRankingTableProps): ReactElement {
  return (
    <table className="sector-ranking-table">
      <thead>
        <tr>
          {COLUMNS.map(col => (
            <th
              key={col.field}
              style={{ textAlign: col.align }}
              onClick={() => onSort(col.field)}
              title={col.title}
            >
              {col.label}
              {sortField === col.field && (
                <span className="sort-arrow">{sortDirection === 'asc' ? ' ▲' : ' ▼'}</span>
              )}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {themes.map(theme => (
          <tr
            key={theme.theme_id}
            className={selectedThemeId === theme.theme_id ? 'selected' : undefined}
            onClick={() => onThemeClick(theme.theme_id)}
          >
            <td
              style={{ textAlign: 'left' }}
              title={theme.theme_description || undefined}
            >
              {theme.theme_name}
            </td>
            <td
              style={{
                textAlign: 'right',
                background: getChangePctColor(theme.change_pct),
              }}
            >
              <MetricCell value={toMetricValue(theme.change_pct)} format={percent2} />
            </td>
            <td
              style={{
                textAlign: 'right',
                background: getChangePctColor(theme.change_pct_3d),
              }}
            >
              <MetricCell value={toMetricValue(theme.change_pct_3d)} format={percent2} />
            </td>
            <td style={{ textAlign: 'right' }}>
              <MetricCell value={toMetricValue(theme.momentum_score)} format={(n) => n.toFixed(2)} />
            </td>
            <td style={{ textAlign: 'right' }}>
              <MetricCell
                value={toMetricValue(theme.breadth_ratio)}
                format={(n) => `${(n * 100).toFixed(1)}%`}
              />
            </td>
            <td style={{ textAlign: 'left', fontSize: 11, color: 'var(--text-muted)' }}>
              {theme.top_stocks_preview ?? MISSING_TEXT}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
