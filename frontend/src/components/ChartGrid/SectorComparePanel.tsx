/**
 * SectorComparePanel — 그리드 비교 모드의 섹터 종목 비교 표 (SPEC-SECTOR-EXPLORE-001)
 *
 * REQ-SEX-010(확정 Q3=A·Q6=A·Q7=A) — 한 섹터(대분류 전체)의 종목을 여섯 열
 * (종목명·낙폭·RS 변화·1W·3M·Stage)로 나란히 비교한다. 1개월 RS 열은 두지 않는다.
 * 값은 ChartGrid가 이미 받은 stage overview 응답에서 온다(새 요청 없음 — REQ-SEX-014).
 * 결측은 0이 아니라 "—"으로 보인다. RS 변화와 낙폭의 정의는 머리글 툴팁에 적는다.
 */

import type { ReactElement } from 'react'

export interface SectorCompareRow {
  name: string
  stage: number | null
  chg1w: number | null
  chg3m: number | null
  rs1m: number | null
  rs12m: number | null
  dd52w: number | null
}

interface SectorComparePanelProps {
  sector: string
  rows: SectorCompareRow[]
}

/** RS 변화 — rs_1m − rs_12m, 부호 명시(REQ-SEX-012). 둘 중 하나라도 없으면 결측. */
function rsChangeOf(row: SectorCompareRow): string | null {
  if (row.rs1m == null || row.rs12m == null) return null
  const diff = Math.round((row.rs1m - row.rs12m) * 100) / 100
  return diff > 0 ? `+${diff}` : `${diff}`
}

function pctText(v: number | null): string {
  return v == null ? '—' : `${v}%`
}

const RS_CHANGE_DEFINITION = 'RS 1M − RS 12M — 단기(1개월) RS에서 장기(12개월) RS를 뺀 값'
const DRAWDOWN_DEFINITION =
  '52주 최고 종가 대비 — 주봉 종가가 52주 최고 종가(MAX52, 종가의 52봉 이동 최댓값)에서 얼마나 내려와 있는지(%)'

export function SectorComparePanel({ sector, rows }: SectorComparePanelProps): ReactElement {
  return (
    <div className="sector-explore-compare" data-testid="sector-compare-panel">
      <table className="sector-explore-compare-table">
        <caption className="sector-explore-compare-caption">{`${sector} 종목 비교`}</caption>
        <thead>
          <tr>
            <th scope="col">종목명</th>
            <th scope="col" title={DRAWDOWN_DEFINITION}>낙폭</th>
            <th scope="col" title={RS_CHANGE_DEFINITION}>RS 변화</th>
            <th scope="col">1W</th>
            <th scope="col">3M</th>
            <th scope="col">Stage</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const change = rsChangeOf(row)
            return (
              <tr key={row.name}>
                <td className="sector-explore-compare-name">{row.name}</td>
                <td>{pctText(row.dd52w)}</td>
                <td>{change ?? '—'}</td>
                <td>{pctText(row.chg1w)}</td>
                <td>{pctText(row.chg3m)}</td>
                <td>{row.stage != null ? row.stage : '—'}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
