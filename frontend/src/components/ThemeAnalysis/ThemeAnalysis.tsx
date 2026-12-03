// @MX:ANCHOR: [AUTO] ThemeAnalysis는 테마 분석 탭의 컨테이너; 좌열=ThemeRankingTable, 우열=ThemeDetailPanel, 하단=멀티테마 위젯
// @MX:REASON: AppContent에서 theme-analysis 탭에 마운트되는 단일 진입 컴포넌트; SPEC-NAVER-THEME-003 V2 endpoint 채택 + retry 패턴 + localStorage 캐시
// @MX:SPEC: SPEC-NAVER-THEME-001 REQ-NT-R-001, REQ-NT-R-002, SPEC-NAVER-THEME-003 REQ-NT3-007 / REQ-NT3-015 / REQ-NT3-016
// @MX:NOTE: [AUTO] retry 패턴은 race-safe — useEffect cleanup(cancelled flag, ba3f20c) + retryNonce trigger
// @MX:NOTE: [AUTO] localStorage 캐시는 cache_version='v2' 매칭 시에만 사용. mount/mode 변경 시 cache 우선 → cache miss이면 fetch + 결과를 cache에 write. 갱신은 명시적 🔄 버튼만 트리거 (자동 만료 없음, REQ-NT3-015/016, v1.0.5)
import { useState, useMemo, useRef } from 'react'
import type { ReactElement } from 'react'
import { ThemeRankingTable } from './ThemeRankingTable'
import { ThemeDetailPanel } from './ThemeDetailPanel'
import type { ThemesSnapshotResponse, ThemeItem } from '../../api/themes'
import { fetchThemesSnapshot, fetchThemesQuick } from '../../api/themes'
import { fetchLastUpdated } from '../../api/db'
import { useDataVersion } from '../../contexts/DataLoadContext'
import { useEffect } from 'react'

type LoadMode = 'quick' | 'full'

// ── SPEC-DATA-FRESHNESS-001 REQ-DFR-007/008 도우미 ──────────────────────────
// 이 파일 안에 두는 이유: run 허용 목록에 새 util 파일이 없다(계획 §E 확정 표).

/** 시간대 없는 서버 지역 시각(YYYY-MM-DDTHH:MM:SS[.f{1,6}])을 지역 벽시 시각으로 읽는다.
 * 밀리초 아래 자릿수는 버린다(REQ-DFR-008 — 엔진 의존 해석 차단). 오프셋이 붙은 값은
 * 표준 Date 파싱에 맡긴다. 파싱 불가는 null(읽기 실패와 같은 취급). */
export function parseDbUpdateTime(raw: string | null | undefined): Date | null {
  if (!raw) return null
  const m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?$/.exec(raw)
  if (m) {
    const ms = m[2] ? Number(m[2].slice(0, 3).padEnd(3, '0')) : 0
    const d = new Date(m[1]) // 'Z' 없음 — 브라우저 지역 시각(=서버 지역 시각 전제)
    if (Number.isNaN(d.getTime())) return null
    return new Date(d.getTime() + ms)
  }
  const d = new Date(raw)
  return Number.isNaN(d.getTime()) ? null : d
}

/** 테마 수집 시각(UTC 오프셋 포함 ISO)을 시점으로 읽는다. 파싱 불가는 null. */
export function parseCollectedAt(raw: string | null | undefined): Date | null {
  if (!raw) return null
  const d = new Date(raw)
  return Number.isNaN(d.getTime()) ? null : d
}

/** 경과 시간 문구 — 내림, 1분 미만·음수(기기 시계 차이)는 "방금"(REQ-DFR-008). */
export function formatElapsed(collectedAt: Date, now: Date): string {
  const elapsedMs = now.getTime() - collectedAt.getTime()
  if (elapsedMs < 60_000) return '방금'
  const minutes = Math.floor(elapsedMs / 60_000)
  if (minutes < 60) return `${minutes}분 전`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}시간 전`
  const days = Math.floor(hours / 24)
  return `${days}일 전`
}

/** 지역 시각 HH:mm 표기(REQ-DFR-007). */
export function formatLocalClock(d: Date): string {
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${hh}:${mm}`
}

// ── aside 리뷰 I20 — 수집 시각 표기·장중 판정 도우미(순수 함수) ─────────────
// 한국은 서머타임이 없으므로 KST는 UTC+9 고정 오프셋이다. Date에 오프셋을 더한 뒤
// UTC 게터로 읽으면 브라우저(기기) 시간대와 무관하게 한국 시간 기준 판정이 된다.

/** 시점을 한국 시간 벽시(Date)로 옮긴다. 이후 UTC 게터로 읽어 KST 구성요소를 얻는다. */
export function toKstWall(d: Date): Date {
  return new Date(d.getTime() + 9 * 3_600_000)
}

/** 수집 시각을 한국 시간 `MM-DD HH:mm` 표기로 바꾼다(I20). 장중 배지와 같은 기준이라
 * 지역 시각(formatLocalClock) 대신 KST 고정 표기로 바꿨다. */
export function formatKstClock(d: Date): string {
  const k = toKstWall(d)
  const mm = String(k.getUTCMonth() + 1).padStart(2, '0')
  const dd = String(k.getUTCDate()).padStart(2, '0')
  const hh = String(k.getUTCHours()).padStart(2, '0')
  const mi = String(k.getUTCMinutes()).padStart(2, '0')
  return `${mm}-${dd} ${hh}:${mi}`
}

export type MarketSession = '장중' | '장마감 후'

/** 한국 시간 기준 평일 09:00~15:30 수집이면 장중, 아니면 장마감 후(I20).
 * 분 단위 판정이다(15:30:59는 장중 쪽에 포함). 주말은 장마감 후. 공휴일은 판정하지
 * 않는다(알려진 한계 — 진행 메모에 기록). */
export function judgeMarketSession(d: Date): MarketSession {
  const k = toKstWall(d)
  const day = k.getUTCDay()
  if (day === 0 || day === 6) return '장마감 후'
  const minutes = k.getUTCHours() * 60 + k.getUTCMinutes()
  return minutes >= 9 * 60 && minutes <= 15 * 60 + 30 ? '장중' : '장마감 후'
}

/** 한국 시간 기준 날짜(YYYY-MM-DD) — 수집일을 latest_data_date(일봉 기준일, KST 날짜)와
 * 같은 시간대로 비교하기 위해 쓴다(I20). */
export function kstDatePart(d: Date): string {
  const k = toKstWall(d)
  const yyyy = String(k.getUTCFullYear())
  const mm = String(k.getUTCMonth() + 1).padStart(2, '0')
  const dd = String(k.getUTCDate()).padStart(2, '0')
  return `${yyyy}-${mm}-${dd}`
}

// REQ-NT3-015 (v1.0.5): localStorage 캐시 schema 버전. backend 응답 schema 변경 시 올려서 자동 무효화.
// SPEC-THEME-TABLE-FIX-001 (REQ-TTF-010): 응답이 change_pct_3d=null(결측)·top_stocks_preview를 실어 보내므로
// 'v1'→'v2' — 옛 v1 캐시(가짜 0.00%, 대표종목 빈 칸)는 첫 열람 때 불일치 미스로 한 번 다시 받아진다.
const CACHE_VERSION = 'v2'

function getCacheKey(mode: LoadMode): string {
  return `theme-analysis-cache-${mode}`
}

interface CacheEntry {
  cache_version: string
  saved_at: string
  data: ThemesSnapshotResponse
}

function readCacheEntry(mode: LoadMode): { data: ThemesSnapshotResponse; savedAt: string | null } | null {
  try {
    const raw = localStorage.getItem(getCacheKey(mode))
    if (!raw) return null
    const parsed = JSON.parse(raw) as Partial<CacheEntry>
    if (parsed?.cache_version !== CACHE_VERSION) return null
    if (!parsed.data) return null
    return { data: parsed.data as ThemesSnapshotResponse, savedAt: parsed.saved_at ?? null }
  } catch {
    // 손상된 JSON, localStorage 접근 불가 등 → silent miss
    return null
  }
}

function writeCache(mode: LoadMode, data: ThemesSnapshotResponse): void {
  try {
    const entry: CacheEntry = {
      cache_version: CACHE_VERSION,
      saved_at: new Date().toISOString(),
      data,
    }
    localStorage.setItem(getCacheKey(mode), JSON.stringify(entry))
  } catch {
    // QuotaExceededError, SecurityError 등 → silent (캐시 부재로도 정상 동작)
  }
}

function clearCache(mode: LoadMode): void {
  try {
    localStorage.removeItem(getCacheKey(mode))
  } catch {
    // silent
  }
}

// 결측(null·undefined)은 null로 정규화해 정렬 비교에서 맨 뒤로 보낸다 (REQ-TTF-006).
// 뺄셈에서 null이 0으로 둔갑하면 결측이 양수와 음수 사이에 끼어든다.
function getSortValue(theme: ThemeItem, field: string): number | null {
  switch (field) {
    case 'theme_name': return 0
    case 'change_pct': return theme.change_pct
    case 'change_pct_3d': return theme.change_pct_3d ?? null
    case 'momentum_score': return theme.momentum_score ?? null
    case 'breadth_ratio': return theme.breadth_ratio ?? null
    default: return theme.change_pct
  }
}

export function ThemeAnalysis(): ReactElement {
  const [data, setData] = useState<ThemesSnapshotResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [mode, setMode] = useState<LoadMode>('full')  // v1.0.3 amendment: default 'full' (REQ-NT3-012) — quick 모드는 backend가 detail skip → theme_description/inclusion_reason null이라 사용자가 description 못 봄
  const [retryNonce, setRetryNonce] = useState(0) // retry trigger — useEffect deps에 포함 (REQ-NT3-007)
  const [selectedThemeId, setSelectedThemeId] = useState<number | null>(null)
  const [sortField, setSortField] = useState('change_pct')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('desc')
  // REQ-DFR-007 — 응답 출처(캐시 여부)와 캐시 저장 시각. 네트워크 조회면 source가
  // 'network'가 되고 캐시 표시·저장 시각은 보이지 않는다.
  const [sourceInfo, setSourceInfo] = useState<{ source: 'cache' | 'network'; savedAt: string | null }>({ source: 'network', savedAt: null })
  // REQ-DFR-008 — DB 마지막 업데이트 시각 원문(/api/db/last-updated). 읽기 실패는 null.
  const [dbUpdatedRaw, setDbUpdatedRaw] = useState<string | null>(null)
  // aside 리뷰 I20 — 일봉 데이터 최종 기준일(latest_data_date). 수집일과 다르면 경고.
  const [latestDataDate, setLatestDataDate] = useState<string | null>(null)

  // REQ-DFR-008 — 데이터 갱신 신호 때 테마 조회 없이 DB 업데이트 시각만 한 번 다시 읽고
  // 재판정한다(메타데이터 읽기 — REQ-DFR-003 재조회 범위 밖, AC-DFR-003에서 별도 계수).
  // 첫 값 0은 마운트 때의 초기 읽기와 겹친다. 테마 캐시·테마 조회는 건드리지 않는다(REQ-DFR-006).
  const dataVersion = useDataVersion()
  const seenVersionRef = useRef(0)
  useEffect(() => {
    if (dataVersion !== seenVersionRef.current) {
      seenVersionRef.current = dataVersion
    }
    let cancelled = false
    fetchLastUpdated()
      .then((d) => {
        if (!cancelled) {
          setDbUpdatedRaw(d.last_updated)
          // I20 — 데이터 기준일을 저장해 수집일과 비교한다(같은 응답의 필드).
          setLatestDataDate(d.latest_data_date ?? null)
        }
      })
      .catch(() => {
        if (!cancelled) {
          setDbUpdatedRaw(null)
          setLatestDataDate(null)
        }
      })
    return () => {
      cancelled = true
    }
  }, [dataVersion])

  useEffect(() => {
    // race condition 방지: 이전 fetch가 진행 중일 때 mode가 변경되면
    // 이전 응답이 새 mode 화면을 덮어쓰지 않도록 cleanup flag로 무시한다.
    // 시나리오: quick(10s) 진행 중 사용자가 full 클릭 → 새 useEffect run.
    // 이전 quick의 then이 늦게 도착하면 cancelled=true이므로 setData 건너뜀.
    let cancelled = false

    // REQ-NT3-015 (v1.0.5): localStorage 캐시 우선 읽기. cache hit이면 fetch skip + 즉시 표시.
    const cached = readCacheEntry(mode)
    if (cached) {
      setData(cached.data)
      setSourceInfo({ source: 'cache', savedAt: cached.savedAt })
      setLoading(false)
      setError(null)
      const list = cached.data.strong_themes ?? cached.data.themes
      if (selectedThemeId == null && list.length > 0) {
        setSelectedThemeId(list[0].theme_id)
      }
      return () => {
        cancelled = true
      }
    }

    setLoading(true)
    setError(null)
    setSourceInfo({ source: 'network', savedAt: null })
    const promise = mode === 'quick'
      ? fetchThemesQuick()
      : fetchThemesSnapshot()

    promise
      .then(result => {
        if (cancelled) return
        // quick 모드는 stocks/leaders/multi_theme_stocks가 없으므로 빈 배열로 정규화
        const normalized: ThemesSnapshotResponse = mode === 'quick'
          ? ({
              ...result,
              stocks: [],
              leaders: [],
              multi_theme_stocks: [],
            } as ThemesSnapshotResponse)
          : (result as ThemesSnapshotResponse)
        setData(normalized)
        if (selectedThemeId == null && (result.strong_themes ?? result.themes).length > 0) {
          setSelectedThemeId((result.strong_themes ?? result.themes)[0].theme_id)
        }
        // REQ-NT3-015 (v1.0.5): fetch 성공 시 localStorage에 캐시 쓰기
        writeCache(mode, normalized)
      })
      .catch((e: unknown) => {
        if (cancelled) return
        setError(e instanceof Error ? e.message : '데이터 로딩 실패')
      })
      .finally(() => {
        if (cancelled) return
        setLoading(false)
      })

    return () => {
      cancelled = true
    }
  // mode 변경 또는 retryNonce 증가 시 재실행 (REQ-NT3-007)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, retryNonce])

  const themes = data?.strong_themes ?? data?.themes ?? []

  const sortedThemes = useMemo((): ThemeItem[] => {
    const list = [...themes]
    list.sort((a, b) => {
      if (sortField === 'theme_name') {
        const cmp = a.theme_name.localeCompare(b.theme_name)
        return sortDirection === 'asc' ? cmp : -cmp
      }
      const aVal = getSortValue(a, sortField)
      const bVal = getSortValue(b, sortField)
      // 결측(null·undefined)은 오름·내림차순 모두 맨 뒤 (REQ-TTF-006).
      // 결측끼리는 원래 순서를 유지한다(Array.prototype.sort는 안정 정렬).
      if (aVal == null && bVal == null) return 0
      if (aVal == null) return 1
      if (bVal == null) return -1
      return sortDirection === 'asc' ? aVal - bVal : bVal - aVal
    })
    return list
  }, [themes, sortField, sortDirection])

  // retry 핸들러 — retryNonce 증가로 useEffect 재실행 유도 (REQ-NT3-007, D-1)
  // V1 자동 폴백 없음 (REQ-NT3-C-006): setError 후 사용자가 직접 재시도
  const handleRetry = (): void => setRetryNonce(n => n + 1)

  // REQ-NT3-016 (v1.0.5): 명시적 갱신 핸들러 — 현재 mode 캐시 무효화 + 새 fetch 트리거.
  // 자동 만료 없음 — 사용자가 본 버튼을 누를 때만 새 데이터를 가져온다.
  const handleRefresh = (): void => {
    clearCache(mode)
    setRetryNonce(n => n + 1)
  }

  const handleSort = (field: string): void => {
    if (field === sortField) {
      setSortDirection(d => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDirection(field === 'theme_name' ? 'asc' : 'desc')
    }
  }

  const selectedTheme = selectedThemeId != null
    ? sortedThemes.find(t => t.theme_id === selectedThemeId) ?? null
    : null

  const multiThemeStocks = data?.multi_theme_stocks ?? []

  // REQ-DFR-007/008 — 표시용 파생 값. 수집 시각은 지역 시각 형식으로, 출처가 캐시면
  // 저장 시각과 캐시 표시를 더한다. 경과 시간과 오래됨 판정은 수집 시각만 쓰고
  // saved_at 은 쓰지 않는다. 파싱 불가면 경과·배지를 모두 내지 않는다(REQ-DFR-008).
  const collectedAtRaw = data?.metadata?.collected_at ?? null
  const collectedDate = parseCollectedAt(collectedAtRaw)
  const lastUpdatedDate = parseDbUpdateTime(dbUpdatedRaw)
  // 시점 비교(REQ-DFR-008) — 문자열 비교가 아니다. DB 업데이트가 수집보다 늦으면 오래됨(규칙 (i)).
  const stale = collectedDate != null && lastUpdatedDate != null
    && lastUpdatedDate.getTime() > collectedDate.getTime()
  const elapsedText = collectedDate != null ? formatElapsed(collectedDate, new Date()) : null
  // I20 — 수집 시각은 한국 시간 MM-DD HH:mm으로 보이고 장중 여부를 붙인다.
  // 수집일(한국 시간)이 latest_data_date(일봉 기준일)와 다르면 짧은 경고+툴팁을 보인다.
  const collectedDisplay = collectedAtRaw
    ? (collectedDate ? formatKstClock(collectedDate) : collectedAtRaw)
    : null
  const sessionBadge = collectedDate != null ? judgeMarketSession(collectedDate) : null
  const collectedDay = collectedDate != null ? kstDatePart(collectedDate) : null
  const dataDateMismatch = collectedDay != null && latestDataDate != null
    && collectedDay !== latestDataDate
  const savedDate = parseCollectedAt(sourceInfo.savedAt)
  const savedDisplay = sourceInfo.savedAt
    ? (savedDate ? formatLocalClock(savedDate) : sourceInfo.savedAt)
    : null
  const fromCache = sourceInfo.source === 'cache'

  return (
    <div className="sector-analysis">
      {/* 툴바: 로딩 모드 선택 + 갱신 버튼 */}
      <div className="sector-analysis-toolbar">
        <div className="period-toggle">
          <button
            className={mode === 'quick' ? 'active' : undefined}
            onClick={() => setMode('quick')}
          >
            빠른 조회
          </button>
          <button
            className={mode === 'full' ? 'active' : undefined}
            onClick={() => setMode('full')}
          >
            전체 조회
          </button>
        </div>
        {/* REQ-NT3-016 (v1.0.5): 명시적 데이터 갱신 — 클릭 시 캐시 무효화 + 새 fetch */}
        <button
          type="button"
          data-testid="theme-refresh-button"
          onClick={handleRefresh}
          disabled={loading}
          style={{
            marginLeft: 8,
            padding: '4px 10px',
            fontSize: 12,
            background: 'var(--bg-surface)',
            color: 'var(--text-secondary)',
            border: '1px solid var(--border)',
            borderRadius: 4,
            cursor: loading ? 'not-allowed' : 'pointer',
            opacity: loading ? 0.5 : 1,
          }}
          title="저장된 데이터를 무시하고 네이버에서 새로 받아옵니다 (약 30초)"
        >
          🔄 갱신
        </button>
        {data?.metadata && (
          <span className="theme-time-info" style={{ fontSize: 11, color: 'var(--text-muted)', marginLeft: 12 }}>
            {collectedDisplay && <span className="theme-collected-time">{collectedDisplay}</span>}
            {sessionBadge && (
              <span
                className="theme-session-badge"
                data-testid="theme-session-badge"
                title="수집 시각을 한국 시간 기준으로 판정한 것입니다 (평일 09:00~15:30 장중, 공휴일은 판정하지 않음)."
              >
                {' '}({sessionBadge})
              </span>
            )}
            {dataDateMismatch && latestDataDate && (
              <span
                className="theme-data-date-warning"
                data-testid="theme-date-mismatch"
                title={`테마 수집일(${collectedDay})과 일봉 데이터 최종 기준일(${latestDataDate})이 다릅니다. 테마 데이터가 최신 일봉보다 오래됐거나 최신일 수 있습니다.`}
              >
                {' '}· 데이터 {latestDataDate}
              </span>
            )}
            {' | '}테마 {data.metadata.theme_count}개 | {data.metadata.elapsed_sec}초
            {fromCache && savedDisplay && (
              <span className="theme-saved-time"> | 저장 {savedDisplay}</span>
            )}
            {fromCache && (
              <span className="theme-cache-indicator" data-testid="theme-cache-indicator"> | 캐시</span>
            )}
            {elapsedText && (
              <span className="theme-elapsed-time" data-testid="theme-elapsed-time"> · {elapsedText}</span>
            )}
            {stale && (
              <span className="theme-stale-badge" data-testid="theme-stale-badge" title="DB가 이 테마 데이터보다 나중에 업데이트됐습니다">
                오래됨
              </span>
            )}
          </span>
        )}
      </div>

      {loading && (
        <div style={{ padding: 24, fontSize: 13, color: 'var(--text-muted)' }}>
          {mode === 'full' ? '전체 크롤링 중... (~30초)' : '빠른 조회 중...'}
        </div>
      )}

      {error && (
        <div className="theme-analysis-error" style={{ padding: 24, fontSize: 13 }}>
          <p style={{ color: 'var(--negative)', marginBottom: 12 }}>
            테마 데이터를 가져오지 못했습니다. 다시 시도해 주세요.
          </p>
          <p style={{ color: 'var(--text-muted)', fontSize: 11, marginBottom: 12 }}>
            오류: {error}
          </p>
          <button type="button" onClick={handleRetry}>
            다시 시도
          </button>
        </div>
      )}

      {!loading && !error && data && (
        <>
          <ThemeRankingTable
            themes={sortedThemes}
            sortField={sortField}
            sortDirection={sortDirection}
            onSort={handleSort}
            onThemeClick={setSelectedThemeId}
            selectedThemeId={selectedThemeId}
          />

          {/* 빠른 조회 모드 안내 (REQ-NT3-013, v1.0.3 amendment) */}
          {mode === 'quick' && (
            <div
              data-testid="theme-quick-advisory"
              style={{
                padding: '10px 14px',
                margin: '8px 0',
                fontSize: 12,
                color: 'var(--text-secondary)',
                background: 'var(--bg-surface)',
                borderRadius: 6,
                borderLeft: '3px solid var(--text-muted)',
                lineHeight: 1.55,
              }}
            >
              빠른 조회 모드는 테마 설명과 종목 편입설명을 포함하지 않습니다. 자세한 정보는 위의 <strong>[전체 조회]</strong>를 클릭해 주세요 (약 30초 소요).
            </div>
          )}

          {selectedTheme && (
            <ThemeDetailPanel
              theme={selectedTheme}
              stocks={data.stocks}
              leaders={data.leaders}
            />
          )}

          {/* 멀티테마 종목 위젯 */}
          {multiThemeStocks.length > 0 && (
            <div style={{ marginTop: 16, background: 'var(--bg-surface)', borderRadius: 6, padding: 12 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 8, borderBottom: '1px solid var(--border)', paddingBottom: 6 }}>
                멀티테마 종목 (2개 이상 테마 편입)
              </div>
              <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ color: 'var(--text-muted)', fontSize: 11 }}>
                    <th style={{ textAlign: 'left', padding: '4px 0' }}>종목명</th>
                    <th style={{ textAlign: 'right', padding: '4px 6px', width: 44 }}>테마수</th>
                    <th style={{ textAlign: 'right', padding: '4px 6px', width: 60 }}>평균등락</th>
                    <th style={{ textAlign: 'left', padding: '4px 0' }}>포함 테마</th>
                  </tr>
                </thead>
                <tbody>
                  {multiThemeStocks.map((stock, idx) => (
                    <tr key={stock.stock_code} style={{ background: idx % 2 === 0 ? 'transparent' : 'rgba(255,255,255,0.02)' }}>
                      <td style={{ padding: '5px 0' }}>
                        <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{stock.stock_name}</span>
                        <span style={{ color: 'var(--text-muted)', marginLeft: 4, fontSize: 11 }}>{stock.stock_code}</span>
                      </td>
                      <td style={{ textAlign: 'right', padding: '5px 6px', color: 'var(--text-secondary)' }}>
                        {stock.theme_count}
                      </td>
                      <td style={{ textAlign: 'right', padding: '5px 6px' }}>
                        <span style={{ color: stock.avg_change_pct > 0 ? 'var(--positive)' : stock.avg_change_pct < 0 ? 'var(--negative)' : 'var(--text-secondary)' }}>
                          {stock.avg_change_pct > 0 ? '+' : ''}{stock.avg_change_pct.toFixed(2)}%
                        </span>
                      </td>
                      <td style={{ padding: '5px 0', color: 'var(--text-muted)', fontSize: 11 }}>
                        {stock.theme_names.join(', ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  )
}
