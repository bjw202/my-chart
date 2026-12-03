/**
 * SectorComparePanel — 그리드 비교 모드의 섹터 종목 비교 표 (SPEC-SECTOR-EXPLORE-001)
 *
 * REQ-SEX-010(확정 Q3=A·Q6=A·Q7=A) — 한 섹터(대분류 전체)의 종목을 나란히 비교한다.
 * 1개월 RS 열은 두지 않는다. 값은 ChartGrid가 이미 받은 stage overview 응답에서
 * 온다(새 요청 없음 — REQ-SEX-014). 결측은 0이 아니라 "—"으로 보인다. RS 변화와
 * 낙폭의 정의는 머리글 툴팁에 적는다.
 *
 * aside 리뷰 I18(카드 t43) — 열 3개 추가(5일 평균 거래대금·그룹 안 거래대금 비중·
 * 50일선 이격), 머리글 클릭 오름/내림 정렬(▲/▼·aria-sort로 상태 표시), RS 변화에
 * pt 단위, 행 키를 종목명에서 code로(동명 종목 충돌 방지).
 */

import { useMemo, useState } from 'react'
import type { ReactElement } from 'react'

/** {value, reason} 결측 3상태 — stage 응답의 모양 그대로. */
export interface SectorCompareMetric {
  value: number | null
  reason: string | null
}

export interface SectorCompareRow {
  /** 행 묶음 키(종목코드). 화면에는 이름을 보인다. */
  code: string
  name: string
  stage: number | null
  chg1w: number | null
  chg3m: number | null
  rs1m: number | null
  rs12m: number | null
  dd52w: number | null
  avgTv5d: SectorCompareMetric | null
  tvShareInGroup: SectorCompareMetric | null
  fromSma50Pct: SectorCompareMetric | null
}

interface SectorComparePanelProps {
  sector: string
  rows: SectorCompareRow[]
}

/** RS 변화 값 — rs_1m − rs_12m(등급 점수 차). 둘 중 하나라도 없으면 결측. */
function rsChangeValueOf(row: SectorCompareRow): number | null {
  if (row.rs1m == null || row.rs12m == null) return null
  return Math.round((row.rs1m - row.rs12m) * 100) / 100
}

/** RS 변화 칸 글자 — 부호 명시(REQ-SEX-012) + pt 단위(I18 t43). */
function rsChangeTextOf(row: SectorCompareRow): string | null {
  const diff = rsChangeValueOf(row)
  if (diff == null) return null
  return diff > 0 ? `+${diff}pt` : `${diff}pt`
}

function pctText(v: number | null): string {
  return v == null ? '—' : `${v}%`
}

// StockTable.tsx(SPEC-VALUE-LEADERS-001 D-8)의 사유 문구 지도와 같은 지도다.
// 그쪽은 export하지 않아 이 컴포넌트가 같은 문구를 둔다 — 두 곳을 함께 고친다.
const TV_REASON_TITLE: Record<string, string> = {
  insufficient_history: '거래 이력이 부족하다 (60거래일 미만 등)',
  no_down_days: '하락일이 없다',
  no_trades: '거래가 없었다',
  not_in_group_universe: '그룹 유니버스 밖 종목 — 비중·순위 없음',
}

function metricText(m: SectorCompareMetric | null): string {
  return m?.value == null ? '—' : m.value.toFixed(1)
}

function metricPercentText(m: SectorCompareMetric | null): string {
  return m?.value == null ? '—' : `${m.value.toFixed(1)}%`
}

/** 결측 사유 툴팁 — 라벨 + 알려진 사유 문구(모르는 사유는 응답 문장 그대로). */
function metricTitle(m: SectorCompareMetric | null, label: string): string | undefined {
  if (m?.reason) return `${label} — ${TV_REASON_TITLE[m.reason] ?? m.reason}`
  return undefined
}

const RS_CHANGE_DEFINITION = 'RS 1M − RS 12M — 단기(1개월) RS에서 장기(12개월) RS를 뺀 값(등급 점수 차, pt)'
const DRAWDOWN_DEFINITION =
  '52주 최고 종가 대비 — 주봉 종가가 52주 최고 종가(MAX52, 종가의 52봉 이동 최댓값)에서 얼마나 내려와 있는지(%)'
const AVG_TV_DEFINITION = '5일 평균 거래대금(억 원)'
const TV_SHARE_DEFINITION = '그룹 내 거래대금 비중(%)'
const SMA50_DEV_DEFINITION =
  '종가가 50일 이동평균선(SMA50)보다 높이 떨어진 정도(%) — 과열 판정 근거'

// ── 정렬(I18 t43) ──

type SortKey =
  | 'name'
  | 'dd52w'
  | 'rsChange'
  | 'chg1w'
  | 'chg3m'
  | 'stage'
  | 'avgTv5d'
  | 'tvShareInGroup'
  | 'fromSma50Pct'

interface SortState {
  key: SortKey
  dir: 'asc' | 'desc'
}

interface CompareColumn {
  key: SortKey
  label: string
  title?: string
}

const COLUMNS: CompareColumn[] = [
  { key: 'name', label: '종목명' },
  { key: 'dd52w', label: '낙폭', title: DRAWDOWN_DEFINITION },
  { key: 'rsChange', label: 'RS 변화', title: RS_CHANGE_DEFINITION },
  { key: 'chg1w', label: '1W' },
  { key: 'chg3m', label: '3M' },
  { key: 'stage', label: 'Stage' },
  { key: 'avgTv5d', label: '5일 대금(억)', title: AVG_TV_DEFINITION },
  { key: 'tvShareInGroup', label: '대금 비중(%)', title: TV_SHARE_DEFINITION },
  { key: 'fromSma50Pct', label: '50일 이격(%)', title: SMA50_DEV_DEFINITION },
]

function sortValueOf(row: SectorCompareRow, key: SortKey): number | string | null {
  switch (key) {
    case 'name':
      return row.name
    case 'dd52w':
      return row.dd52w
    case 'rsChange':
      return rsChangeValueOf(row)
    case 'chg1w':
      return row.chg1w
    case 'chg3m':
      return row.chg3m
    case 'stage':
      return row.stage
    case 'avgTv5d':
      return row.avgTv5d?.value ?? null
    case 'tvShareInGroup':
      return row.tvShareInGroup?.value ?? null
    case 'fromSma50Pct':
      return row.fromSma50Pct?.value ?? null
  }
}

export function SectorComparePanel({ sector, rows }: SectorComparePanelProps): ReactElement {
  const [sort, setSort] = useState<SortState | null>(null)

  // 머리글 클릭 순환: 없음 → 오름 → 내림 → 없음. 같은 머리글을 다시 누르면 방향이 바뀐다.
  function headerClick(key: SortKey): void {
    setSort((prev) => {
      if (prev?.key !== key) return { key, dir: 'asc' }
      return prev.dir === 'asc' ? { key, dir: 'desc' } : null
    })
  }

  // 정렬된 사본 — 결측(null)은 방향과 무관하게 맨 끝으로 보낸다.
  const sortedRows = useMemo(() => {
    if (!sort) return rows
    const keyed = rows.map((row) => ({ row, v: sortValueOf(row, sort.key) }))
    keyed.sort((a, b) => {
      if (a.v == null || b.v == null) {
        if (a.v == null && b.v == null) return 0
        return a.v == null ? 1 : -1
      }
      const cmp =
        typeof a.v === 'string' || typeof b.v === 'string'
          ? String(a.v).localeCompare(String(b.v), 'ko')
          : (a.v as number) - (b.v as number)
      return sort.dir === 'asc' ? cmp : -cmp
    })
    return keyed.map((k) => k.row)
  }, [rows, sort])

  return (
    <div className="sector-explore-compare" data-testid="sector-compare-panel">
      <table className="sector-explore-compare-table">
        <caption className="sector-explore-compare-caption">{`${sector} 종목 비교`}</caption>
        <thead>
          <tr>
            {COLUMNS.map((col) => {
              const active = sort?.key === col.key
              return (
                <th
                  key={col.key}
                  scope="col"
                  className="sector-explore-compare-sort-th"
                  title={col.title}
                  aria-sort={active ? (sort!.dir === 'asc' ? 'ascending' : 'descending') : undefined}
                  onClick={() => headerClick(col.key)}
                >
                  {`${col.label}${active ? (sort!.dir === 'asc' ? ' ▲' : ' ▼') : ''}`}
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody>
          {sortedRows.map((row) => (
            <tr key={row.code}>
              <td className="sector-explore-compare-name">{row.name}</td>
              <td>{pctText(row.dd52w)}</td>
              <td>{rsChangeTextOf(row) ?? '—'}</td>
              <td>{pctText(row.chg1w)}</td>
              <td>{pctText(row.chg3m)}</td>
              <td>{row.stage != null ? row.stage : '—'}</td>
              <td title={metricTitle(row.avgTv5d, AVG_TV_DEFINITION)}>{metricText(row.avgTv5d)}</td>
              <td title={metricTitle(row.tvShareInGroup, TV_SHARE_DEFINITION)}>
                {metricPercentText(row.tvShareInGroup)}
              </td>
              <td title={metricTitle(row.fromSma50Pct, SMA50_DEV_DEFINITION)}>
                {metricPercentText(row.fromSma50Pct)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
