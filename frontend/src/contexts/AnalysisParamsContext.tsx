// AnalysisParamsContext — 02-screen-flow.md §3.3 상태 소유권 표의 계약 본체.
// market / period (사용자 제어) + asOfDate / asOfIsPartialWeek / gridVersion (읽기 전용, 서버 응답 기록 전용).
import React, { createContext, useCallback, useContext, useMemo, useState } from 'react'

// 기간 값 단일화 (D5 / CT-12 / AC-SUX-009) — 상태는 '1w'|'1m'|'3m' 만 사용.
// 응답 스키마 키(w1/m1/m3)는 변환 계층에서 흡수한다 (별개 축).
export type Period = '1w' | '1m' | '3m'

// 시장 값 — 백엔드 전송 필터 all/kospi/kosdaq (소문자, 01-data-contract.md §8 / §3.3).
export type Market = 'all' | 'kospi' | 'kosdaq'

// 그룹 단위(SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-011, D3=A) — 대분류(major, 기본) |
// 중분류(minor). 전역 하나, 비저장(새로고침 시 초기화).
export type GroupLevel = 'major' | 'minor'

// 분류 기준 이동평균 기간(SPEC-STAGE-MA-001 REQ-S30-013, D4=A) — 40주(기본) | 30주.
// 전역 하나, 브라우저 localStorage 저장·복원. 오염값·접근 불가는 40으로 접는다.
export type StageMaWeeks = 30 | 40

// localStorage 키 — 같은 브라우저에서 선택을 기억한다(REQ-S30-013).
export const STAGE_MA_KEY = 'mychart.stageMa'

// localStorage 복원값 검증 — 30·40 문자열만 받고 나머지(오염·부재)는 40으로 접는다.
function readStageMaFromStorage(): StageMaWeeks {
  try {
    const raw = window.localStorage.getItem(STAGE_MA_KEY)
    if (raw === '30') return 30
    if (raw === '40') return 40
    return 40
  } catch {
    // localStorage 접근 불가(개인정보 보호 모드 등) — 기본 40.
    return 40
  }
}

// 공개 읽기/쓰기 계약 — UI 소비자가 사용 (AC-SUX-001).
export interface AnalysisParamsValue {
  // 사용자 제어 필드 (토글이 쓴다)
  market: Market
  period: Period
  setMarket: (m: Market) => void
  setPeriod: (p: Period) => void
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, D3=A) — 그룹 단위 전환. 기본 'major',
  // Sector Analysis 컨트롤 줄과 Chart Grid 도구줄 두 토글이 같은 상태를 쓴다.
  groupBy: GroupLevel
  setGroupBy: (g: GroupLevel) => void
  // SPEC-STAGE-MA-001 (REQ-S30-013, D4=A) — Stage 분류 기준 토글. 전역 하나,
  // StockExplorer·ChartGrid·MarketOverview 세 화면이 같은 값을 쓴다(REQ-S30-014).
  stageMa: StageMaWeeks
  setStageMa: (m: StageMaWeeks) => void
  // 읽기 전용 필드 — 서버 응답 기록 전용 내부 경로로만 갱신 (AC-SUX-001: 쓰기 API 비노출)
  asOfDate: string | null
  asOfIsPartialWeek: boolean
  gridVersion: string | null
}

// 내부 기록 계약 — 데이터 적재 경로(M6)가 사용. UI 소비자에게는 노출되지 않는다.
export interface AnalysisParamsRecorder {
  recordAsOf: (date: string | null, isPartialWeek: boolean, gridVer: string | null) => void
}

// @MX:ANCHOR: [AUTO] AnalysisParamsContext — 02 §3.3 상태 소유권 표. market/period 사용자 제어, asOf*·gridVersion 읽기전용
// @MX:REASON: 섹터 4탭 + Stock Explorer 전역 파라미터 단일 출처; 읽기전용 필드의 UI 쓰기 금지 계약 (fan_in >= 5 화면 소비 예정)
const AnalysisParamsContext = createContext<AnalysisParamsValue | null>(null)
const RecorderContext = createContext<AnalysisParamsRecorder | null>(null)

export function AnalysisParamsProvider({ children }: { children: React.ReactNode }): React.ReactElement {
  // 사용자 제어 (초기값 — §3.3 소유권 표)
  const [market, setMarket] = useState<Market>('all')
  const [period, setPeriod] = useState<Period>('1m')
  // SPEC-SECTOR-MINOR-GROUPS-001 (REQ-SMG-011, D3=A) — 그룹 단위. 기본 대분류, 비저장.
  const [groupBy, setGroupBy] = useState<GroupLevel>('major')
  // SPEC-STAGE-MA-001 (REQ-S30-013, D4=A) — Stage 분류 기준. 기본 40주, localStorage
  // 복원은 마운트 시 1회(첫 stage 조회가 30주여야 한다 — AC-S30-013 첫 호출 단언).
  const [stageMa, setStageMaState] = useState<StageMaWeeks>(readStageMaFromStorage)
  // 읽기 전용 — 서버 응답 기록 전용 내부 경로(recordAsOf)로만 갱신 (AC-SUX-001)
  const [asOfDate, setAsOfDate] = useState<string | null>(null)
  const [asOfIsPartialWeek, setAsOfIsPartialWeek] = useState(false)
  const [gridVersion, setGridVersion] = useState<string | null>(null)

  // 서버 응답 기록 전용 내부 경로 — UI(useAnalysisParams)에는 노출되지 않는다 (AC-SUX-001 읽기전용 계약).
  // M6 데이터 적재 훅이 호출한다. M1-M5 에는 호출자가 없어도 계약은 존재한다.
  const recordAsOf = useCallback(
    (date: string | null, isPartialWeek: boolean, gridVer: string | null) => {
      setAsOfDate(date)
      setAsOfIsPartialWeek(isPartialWeek)
      setGridVersion(gridVer)
    },
    [],
  )

  // SPEC-STAGE-MA-001 (REQ-S30-013) — 값과 localStorage 를 함께 갱신한다.
  const setStageMa = useCallback((m: StageMaWeeks) => {
    setStageMaState(m)
    try {
      window.localStorage.setItem(STAGE_MA_KEY, String(m))
    } catch {
      // 저장 불가 환경 — 세션 메모리만으로 동작한다(40 기본값은 유지).
    }
  }, [])

  // 공개 value — 읽기전용 필드의 setter 를 포함하지 않는다 (useMemo 안정화 — §3.4 리렌더 범위 통제).
  const value = useMemo<AnalysisParamsValue>(
    () => ({
      market,
      period,
      setMarket,
      setPeriod,
      groupBy,
      setGroupBy,
      stageMa,
      setStageMa,
      asOfDate,
      asOfIsPartialWeek,
      gridVersion,
    }),
    [market, period, groupBy, stageMa, setStageMa, asOfDate, asOfIsPartialWeek, gridVersion],
  )

  const recorder = useMemo<AnalysisParamsRecorder>(() => ({ recordAsOf }), [recordAsOf])

  return (
    <AnalysisParamsContext.Provider value={value}>
      <RecorderContext.Provider value={recorder}>{children}</RecorderContext.Provider>
    </AnalysisParamsContext.Provider>
  )
}

// UI 소비자용 — 읽기전용 필드는 읽기만 가능 (setter 비노출, AC-SUX-001).
export function useAnalysisParams(): AnalysisParamsValue {
  const ctx = useContext(AnalysisParamsContext)
  if (!ctx) throw new Error('useAnalysisParams must be used within AnalysisParamsProvider')
  return ctx
}

// 데이터 적재 경로용 — 읽기전용 필드의 서버 응답 기록 (M6+).
export function useAnalysisParamsRecorder(): AnalysisParamsRecorder {
  const ctx = useContext(RecorderContext)
  if (!ctx) throw new Error('useAnalysisParamsRecorder must be used within AnalysisParamsProvider')
  return ctx
}
