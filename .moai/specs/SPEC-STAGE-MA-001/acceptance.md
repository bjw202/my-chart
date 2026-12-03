# SPEC-STAGE-MA-001 인수 기준 (acceptance)

> 요구사항은 `spec.md` §3, 계획은 `plan.md`. D1~D7이 사용자 확정 전이라 AC는 **작업자 권장안**(spec §5)을 전제로 쓰였다. 줄 번호·파일 사실은 병합 main 기준으로 M0에서 다시 확인한다(plan §G.1). 모든 AC는 "되돌림" 한 줄을 갖는다: run은 그 한 줄을 실제로 되돌려 시험이 **RED가 되는 것을 관측**한 뒤 복구하고 GREEN을 확인해 `progress.md` §E.2에 출력 원문을 남긴다(교훈 #9).

## §1 인수 기준 (16개)

### 엔진 (파이썬, `tests/test_stage_ma.py`, 합성 주봉 DB)

**AC-S30-001 — 기울기는 격자 위치 16칸 전** (REQ-S30-004)
- Given 격자 20칸 합성 DB. 격자 인덱스 k의 `SMA30`이 서로 다른 값. 휴장으로 일수 간격이 불규칙한 격자(16칸 전 날짜와 기준일−112일이 다른 날짜가 되도록 구성).
- Then `ma_weeks=30` 입력의 `SMA40_slope`는 `SMA30[idx]/SMA30[idx−16] − 1`이다(일수 기준 날짜의 값이 아니다).
- 되돌림: `prev_n_grid_date`의 16을 4로 바꾼다 → RED.

**AC-S30-002 — 30주 분류는 SMA30·16칸 기울기를 읽는다** (REQ-S30-005, 008)
- Given 종목 3개 합성: (A) SMA40 기준 Stage 4, SMA30 기준 Stage 2; (B) 양쪽 같은 Stage; (C) SMA30 기준 Stage 3. 같은 종가·SMA10.
- Then `ma_weeks=40`은 (A)=4, `ma_weeks=30`은 (A)=2. 골든크로스 후보 조건은 30에서 `SMA10 > SMA30`이다. `classify_stage` 시그니처는 `inspect.signature`로 불변.
- 되돌림: 로더에서 30주 분기의 SMA30 대신 SMA40 열을 읽게 한다 → (A) 케이스 RED.

**AC-S30-005 — 30주 결측 경로는 분류 불가, NULL 기울기를 0으로 접지 않는다** (REQ-S30-006, D7)
- Given (가) SMA30 NULL, (나) 기준일 격자 인덱스 < 16(16칸 전 날짜 없음), (다) 16칸 전 행 없음, (라) 16칸 전 SMA30 NULL, (마) SMA10 NULL.
- Then 다섯 모두 분류 불가이며 0이나 Stage 1로 접히지 않는다. t49 형식(M0 확인)대로 표현된다. 경로별 사유는 t49가 사유 필드를 주면 응답에서, 주지 않으면 엔진 반환값(`stage_ma.py`의 사유 코드)에서 서로 구분됨을 단언한다. (라) 경로용 합성 종목(SMA40 기울기 NULL, SMA10·SMA40 존재)은 40주 기준에서는 NULL 기울기가 0.0으로 접혀 분류되고 30주 기준에서는 분류 불가임을 함께 단언한다(비대칭이 의도임을 고정).
- 되돌림: 16칸 전 NULL을 0으로 대체한다 → (라) RED.

**AC-S30-008 — 질의는 날짜 단위 일괄, 종목 수 무관** (REQ-S30-010)
- Given 종목 5개 / 50개 합성 DB, `sqlite3.connect` 호출·`execute` 수를 센다(`test_price_badges_api.py:398-420`의 `_CountingConn` 방식을 새 시험 파일에 **복사**해 쓴다, 다른 시험의 비공개 헬퍼를 import하지 않는다).
- Then 두 크기에서 30주 입력 조회 질의 수가 같고 3 이하.
- 되돌림: 종목별 `SELECT … WHERE Name = ?` 루프로 바꾼다 → RED.

### 서비스·라우터 (`backend/tests/test_stage_30w_api.py`)

**AC-S30-003 — 기본 응답은 바뀌지 않는다** (REQ-S30-003, 011)
- Given 같은 합성/동결 DB에서 `stage_ma` 생략 호출과 `stage_ma=40` 호출.
- Then 두 응답이 `stage_ma` 루트 키를 제외하고 JSON 동일하고, `all_stocks[*].stage`·`stage_detail`·`distribution`·`by_sector`·`stage2_candidates`가 이 SPEC 이전 서비스 함수 결과와 같다(이전 결과는 시험 안에서 분류기를 `ma_weeks` 인자 없이 직접 호출해 만든 기대값).
- 되돌림: 라우터 기본값을 30으로 바꾼다 → RED.

**AC-S30-004 — 잘못된 값은 422, 응답이 기준을 알린다** (REQ-S30-001, 002)
- Then `stage_ma=35`·`stage_ma=abc`·`stage_ma=`는 422. `stage_ma=30` 응답 루트 `stage_ma == 30`, 생략 응답은 `40`.
- 되돌림: 쿼리 `pattern="^(30|40)$"`를 `^\d+$`로 느슨하게 한다 → `stage_ma=35` 케이스 RED. 또 `stage_ma=30`·`40`이 200이고 `35`·`abc`·빈 값이 422임을 한 시험에서 단언한다(`Literal[30,40]` 형태는 30도 422라 쓰지 않는다).

**AC-S30-006 — 한 응답 안에서 기준이 섞이지 않는다** (REQ-S30-007, 008)
- Given `stage_ma=30`, 종목 5개에서 (A)류(40/30 결과가 갈리는) 포함.
- Then `distribution`의 Stage별 합이 `all_stocks`의 Stage별 개수 + 미분류와 같고, `by_sector` 합이 `distribution`과 같고, `stage2_candidates`는 모두 `all_stocks`에서 Stage 2이며 골든크로스는 SMA30 기준이다.
- 되돌림: 후보 선별만 `ma_weeks` 전달을 끊는다 → RED.

**AC-S30-007 — 근거 수치가 선택한 기준을 따른다** (REQ-S30-009)
- Then `stage_ma=30`이면 `StageStock.sma200`과 `stage_basis.sma40`·`sma40_slope_pct`가 SMA30·16칸 기울기(%)이고 `stage_basis.ma_weeks == 30`; 40이면 값이 현재와 같고 `ma_weeks == 40`.
- 되돌림: `stage_basis`를 40주 열로 고정한다 → RED.

**AC-S30-009 — 이 응답 밖은 불변이다** (REQ-S30-011)
- Given 같은 DB에서 `stage_ma=30` 호출 직후 섹터 순위·버블·트리맵·섹터 상세 응답 함수를 호출.
- Then 각 응답이 `stage_ma=30` 호출 전에 얻은 응답과 JSON 동일(호출이 전역 상태를 바꾸지 않음). `sector_metrics.py`·`sector_advanced.py`·`sector_detail_service.py` 소스에 `ma_weeks`·`stage_ma` 문자열이 없다(시험이 소스를 읽어 단언).
- 되돌림: 모듈 전역에 `_STAGE_MA = 30`을 쓰고 `_load_stocks_for_classification`이 읽게 한다 → 섹터 상세 비교 RED.

### 프런트엔드 (`frontend/src/**/__tests__`)

**AC-S30-010 — API는 30일 때만 쿼리를 붙인다** (REQ-S30-012)
- Then `fetchStageOverview()`와 `fetchStageOverview(40)`은 `client.get('/stage/overview')`를 매개변수 없이 호출, `fetchStageOverview(30)`은 `{ params: { stage_ma: 30 } }`로 호출.
- 되돌림: 인자 40에도 `stage_ma`를 붙인다 → 기본 케이스 RED.

**AC-S30-011 — 컨텍스트는 저장·복원하고 오염값을 40으로 접는다** (REQ-S30-013)
- Then `setStageMa(30)` 뒤 `localStorage` 키에 `30`이 저장되고, 새 Provider 마운트 시 30으로 복원. 저장값이 없을 때(빈 localStorage)와 `'35'`·`'abc'`·접근 예외(getItem throw)이면 40.
- 되돌림: 복원 시 검증을 제거한다 → `'35'` 케이스 RED.

**AC-S30-012 — 종목 탐색기 토글이 조회·분포를 바꾼다 (부모 배선)** (REQ-S30-014, 015)
- Given `StockExplorer`를 `AnalysisParamsProvider` 안에서 렌더, `fetchStageOverview` 모의가 인자에 따라 다른 분포를 반환.
- Then 토글 "30주" 클릭 → `fetchStageOverview`가 30으로 다시 호출되고(쿼리 키 변경) 분포 막대의 S2 개수가 30주 응답 값으로 바뀌며 토글 상태 라벨에 "30주선"이 보이고, 종목 근거 문구(`StockTable`의 `<td title=...>`, `stageCellTitle`)도 `ma_weeks=30` 응답에서 "30주선"을 쓰고 40(또는 `ma_weeks` 부재)에서 "40주선"을 쓴다. 다시 "40주" → 40으로 호출.
- 되돌림: (가) `StockExplorer`가 `stageMa`를 `fetchStageOverview`에 넘기지 않게 한다 → RED(자식 단독 시험으로는 잡히지 않는 부모 배선). (나) `priceBadges.ts`의 문구를 "40주선" 하드코딩으로 되돌린다 → 30주 근거 문구 단언 RED.

**AC-S30-013 — 차트 그리드·시장 요약도 같은 기준을 쓴다 (부모 배선)** (REQ-S30-014)
- Given `ChartGrid`·`MarketOverview`를 각각 Provider 안에서 렌더, 초기 `stageMa=30`(localStorage 선주입).
- Then 두 컴포넌트 모두 `fetchStageOverview`를 처음부터 30으로 호출하고(저장값 30이면 첫 호출이자 유일한 호출이 `fetchStageOverview(30)`이며 40으로 먼저 호출하지 않는다, `toHaveBeenNthCalledWith(1, 30)`), ChartGrid의 셀 배지 `S{n}`은 30주 응답의 값, MarketOverview의 Stage 2 숫자는 30주 응답의 `distribution.stage2`이다. 토글 변경 뒤 다시 조회한다.
- 되돌림: (가) `ChartGrid`의 effect 의존 배열에서 `stageMa`를 뺀다 → 토글 변경 케이스 RED. (나) Provider가 localStorage를 마운트 후 effect에서 복원하게 바꾼다(첫 호출이 40) → 첫 호출 30 단언 RED. (다) `MarketOverview`의 쿼리 키/effect에서 `stageMa`를 뺀다 → MarketOverview의 토글 변경 뒤 재조회 단언 RED.

**AC-S30-014 — 기본 상태(40주)는 이 SPEC 이전과 같이 조회한다** (REQ-S30-012, 013)
- Given 새 시험 `StockExplorer.stageMa.test.tsx`에서 저장값이 없는(빈 localStorage) 상태로 `StockExplorer`를 Provider 안에 렌더하고 `fetchStageOverview` 모의를 둔다.
- Then 첫 호출이자 유일한 호출이 인자 없는 `fetchStageOverview()` 또는 `fetchStageOverview(40)`이며 호출 횟수는 1이다(`toHaveBeenCalledTimes(1)`, `toHaveBeenNthCalledWith(1, 40)` 허용 형태 하나로 고정). 기존 `StockExplorer.test.tsx`(`:102`의 1회, `:142`의 4회)와 AC-DFR-003(계수 3), `ChartCellPriceBadge.test.tsx:204`의 호출 횟수 단언은 수정 없이 또는 §2.3의 한 줄 수정만으로 통과한다.
- 되돌림: Provider 기본값을 30으로 바꾼다 → 위 새 시험의 `NthCalledWith(1, 40)`이 RED. 별도로 마운트 직후 effect에서 `setStageMa(40)`을 다시 부르게 해도 `useQuery` 키는 같아 기존 시험은 GREEN일 수 있으므로 이 되돌림은 기존 시험의 RED 근거로 쓰지 않는다(기존 시험이 단언하는 것은 호출 횟수뿐이며 인자·쿼리 키를 단언하지 않는다).

### 회귀

**AC-S30-015 — 타입 검사 오류 0건** (전 REQ)
- Then frontend에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`이 둘 다 오류 0건(루트 `-p .`는 빈 통과라 쓰지 않는다). main 기준선도 0/0.
- 되돌림: `types/stage.ts`의 `stage_ma`를 필수로 두고 시험 모의 한 곳에서 빼 둔다 → test 설정 RED(예: 모의 타입 불일치 관측).

**AC-S30-016 — 회귀 기준선 이하** (전 REQ)
- Then (가) `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -B -m pytest backend/tests tests --tb=no -q`의 실패 집합이 기준선 `.moai/state/verify/9fda51a9-w6/t46-fail-set.txt`(실패 4·오류 52, main 32c8772 기준)와 같거나 줄어든다(기준선에 없는 새 실패 0건). (나) `npm --prefix frontend run test`가 통과 수 ≥ 1102(리더 측정, 7eb2796) + 새 시험 수, `e2e/preset-flow.spec.ts` 수집 실패 1건은 기존.
- 되돌림: AC-S30-003의 되돌림(기본값 30)을 적용한 채 (가)를 돌려 기준선에 없는 실패가 나타남을 관측한다.

## §2 변경 허용 목록

### 2.1 새 파일

- `my_chart/analysis/stage_ma.py`
- `tests/test_stage_ma.py` (AC-001·002·005·008)
- `backend/tests/test_stage_30w_api.py` (AC-003·004·006·007·009)
- `frontend/src/api/__tests__/stage.stageMa.test.ts` (AC-010)
- `frontend/src/contexts/__tests__/AnalysisParamsContext.stageMa.test.tsx` (AC-011)
- `frontend/src/components/StockExplorer/__tests__/StockExplorer.stageMa.test.tsx` (AC-012)
- `frontend/src/components/ChartGrid/__tests__/ChartGrid.stageMa.test.tsx`, `frontend/src/components/MarketOverview/__tests__/MarketOverview.stageMa.test.tsx` (AC-013)

### 2.2 수정 소스

plan §C 표의 1~15행. 그 밖의 소스 파일은 건드리지 않는다. `CHANGELOG.md`는 sync가 쓴다.

### 2.3 기존 시험 — 수정 허용 예외 행 (처음부터 올림, 한 줄씩)

백엔드(`backend/tests`, `tests`):

| 시험 파일 | 바뀌는 단언 / 확인 사항 |
|---|---|
| `backend/tests/test_price_badges_api.py` (`PBG_STRIP_KEYS` :46-51, `:292-309`) | 응답 루트 키 비교가 있으면 `stage_ma`를 strip 집합에 더한다. `:309`의 `stock["stage"] == classify_stage(row).stage`(기본 40)는 불변 |
| `backend/tests/test_sector_explore_api.py` (`BASE_KEYS` :51) | 루트 키 집합에 `stage_ma` 추가(깨지는 경우만) |
| `backend/tests/test_value_leaders_api.py` (`TV_STRIP_KEYS`) | 위와 같음 |
| `backend/tests/test_weak_base_api.py` (:299 인용) | 위 둘을 인용 — 위 수정이 반영되면 불변 |
| `backend/tests/test_stage_service.py` | `get_stage_overview` 기본 호출(기본 40) 결과 불변 단언. 새 인자는 기본값이라 수정 없음 예상 |
| `tests/test_stage_classifier.py` | `_load_stocks_for_classification`·`classify_all`·`screen_stage2_entry` 기본 호출 불변. 새 선택 인자 추가에 따른 수정 없음 예상 |
| `tests/test_sag_m6_router_wiring.py`, `tests/test_response_contract.py`, `tests/test_ac_sag_037_endpoint_date_consistency.py`, `tests/test_consumer_dates.py` | 라우터 인자·응답 계약 단언 — 루트 키 추가에 깨지는 경우만 한 줄 수정 |
| `backend/tests/test_sector_detail_service.py` (`classify_stage_or_none` 대조 :292-351) | 수정 없음(시그니처 불변 확인용) |

그 밖에 grep에 걸린 `tests/test_market_api.py`, `test_m6_gap_closure.py`, `test_period_returns.py`, `test_price_badges.py`, `test_rsr_m3_threshold_single_source.py`, `test_rsr_m4_rs1m_responses.py`, `test_sectors_bubble_market_contract.py`, `test_universe.py`, `backend/tests/test_data_freshness_api.py`: 기본 동작이 같아 수정 없음을 M0에서 실행으로 확인한다(수정이 필요하면 그 파일·단언 한 줄을 progress에 적고 이 표에 올린다).

프런트(`frontend/src`):

| 시험 파일 | 바뀌는 단언 / 확인 사항 |
|---|---|
| `components/StockExplorer/__tests__/StockExplorer.test.tsx` (:102, :142) | `fetchStageOverview` 호출 횟수 단언 불변. `toHaveBeenCalledWith()` 인자 단언이 있으면 `stageMa` 인자(40)를 받는 한 줄로 수정 |
| `api/__tests__/stage.test.ts`, `types/__tests__/stage.test.ts` | 기본 호출·타입 불변, `stage_ma` 선택 필드 추가에 따른 수정 없음 예상 |
| `components/MarketOverview/__tests__/MarketOverview.test.tsx`, `MarketOverview1W.test.tsx`, `MarketOverviewBreadthCurrent.test.tsx` | `MarketOverview`가 `useAnalysisParams()`를 부르게 되어 Provider 밖 렌더는 예외. 세 파일 모두 컨텍스트를 `vi.mock`으로 하나씩 대체하고 Provider가 없으므로, `useAnalysisParams` 모의 또는 `AnalysisParamsProvider` 래퍼를 더하는 한 줄 수정 |
| `components/ChartGrid/__tests__/ChartGrid.test.tsx`, `ChartGrid.integration.test.tsx`, `ChartGrid.perf.test.tsx`, `ChartCellPriceBadge.test.tsx` | `fetchStageOverview` 모의가 `AnalysisParamsProvider` 밖에서 렌더되면 `useAnalysisParams` 예외 — Provider 래퍼 추가 한 줄 (M0에서 현재 래퍼 유무 확인) |
| `components/StockExplorer/__tests__/StockExplorer*.test.tsx`(11개), `StockTable*.test.tsx`, `M7.perf-mobile.test.tsx` | 위와 같은 Provider·모의 인자 확인 |
| `components/SectorAnalysis/__tests__/StockBubbleChart*.test.tsx`(7개), `M7.static-scan.test.ts` | 수정 없음 예상(버블은 40주 고정). 정적 스캔이 새 파일 문자열을 막는지 M0에서 확인 |
| `__tests__/DataFreshnessApp.test.tsx`, `__tests__/SectorExploreApp.test.tsx`, `components/common/__tests__/er2-screens.test.tsx`, `components/StatusBar/__tests__/StatusBar.visibleCount.test.tsx`, `components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx`, `utils/__tests__/rsHeat.injected.test.tsx` | `fetchStageOverview` 모의·Provider 구성 확인, 수정은 한 줄 이내 |

## §3 완료 정의

1. AC-S30-001~016 전부 PASS, 각 AC의 되돌림 RED 관측 원문이 `progress.md` §E.2에 있다.
2. 새 시험이 기본 경로(`stage_ma` 생략)가 이 SPEC 이전과 같음을 단언한다(AC-003·014).
3. tsc 두 설정 0건, 실패 집합 ≤ 기준선, vitest 통과 수 ≥ 기준선.
4. 변경 파일이 §2.1·§2.2·§2.3 밖에 없다(`git diff --name-only` 대조).
5. `CHANGELOG.md`는 sync가 쓴다.
