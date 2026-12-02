# SPEC-WEAK-BASE-LISTS-001 인수 기준 (acceptance)

> 요구사항은 `spec.md` §3, 계획은 `plan.md`. 임계값은 2026-12-03 확정된 D1~D7 기준이다. 웨이브 B: 줄 번호·파일 사실은 병합 main 기준으로 M0에서 다시 확인한다(plan §G.1). 모든 AC는 "되돌림" 한 줄을 갖는다: run 단계는 그 한 줄을 실제로 되돌려 시험이 **RED가 되는 것을 관측**한 뒤 복구하고 GREEN을 확인해 `progress.md` §E.2에 출력 원문을 남긴다(교훈 #9: 작성이 아니라 되돌림 RED 관측이 판정 기준).

## §1 인수 기준 (15개)

### 엔진 (파이썬, `tests/test_weak_base_engine.py`, 합성 주봉 DB)

**AC-WBL-001 — 13주 전은 격자 13칸 전** (REQ-WBL-002)
- Given 격자 끝이 2026-12-01이고 그 앞 칸이 2026-11-27인(ISO 주 기준 서로 다른 주의 연속 두 칸 — 운영 격자 실측, M0: `last5: …'2026-11-27', '2026-12-01'`) 16칸 합성 격자, `RS_12M_Rating`이 격자 인덱스별로 서로 다른 값인 합성 DB. 참고: 달력 −91일은 2026-09-01이고 격자 13칸 전은 2026-09-04로 서로 다른 날짜다(M0 실측).
- Then `rs_12m_13w_ago`는 `grid.dates[-14]` 날짜의 값이다(달력 91일 전 값이 아니다). 그 날짜 행이 없으면 `{value:null, reason}`이고 0이 아니다.
- 되돌림: `weak_base.py`에서 `dates[-14]`를 `dates[-1] - 91일` 달력 계산으로 바꾼다 → 이 시험 RED.

**AC-WBL-002 — 무너진 옛 주도주 경계 4면** (REQ-WBL-002, 003)
- Given 종목 8개: (13주 전 85 / 현재 59.9 / 5일대금 50.0) = true, (84.9) = false, (현재 60.0) = false, (대금 49.9) = false, (현재 RS 행 없음) = null, (13주 전 결측) = null, (대금 결측) = null, (현재 RS가 실제 값 0.0) = 판정에 정상 사용(0.0 < 60이므로 13주 전 ≥85와 대금 조건이 맞으면 true)
- Then 각각 `collapsed_leader.value` true / false / false / false / null / null / null / true. 85·50.0 경계는 포함, 60.0 경계는 미포함(미만). 결측은 `{value:null, reason}`이다.
- Then (현재 RS 출처) `relative_strength` 기준일 행이 없는 종목은, `/api/stage/overview`가 그 종목 `rs_12m`을 0.0으로 채워 내려보내더라도 `collapsed_leader.value`가 **null**이다(0.0을 "60 미만"으로 읽지 않는다 — AC-WBL-008 서버 케이스로도 단언).
- 되돌림: `>= 85`를 `> 85`로 바꾼다 → 경계 케이스 RED. `< 60`을 `<= 60`으로 바꾼다 → RED. 현재 RS를 `StageStock.rs_12m` 값으로 읽도록 바꾼다 → 결측 케이스 RED.

**AC-WBL-003 — 거래대금 하한은 기존 상수를 읽고 메타로 복사된다** (REQ-WBL-003, 008)
- Then 판정에 쓰는 거래대금 하한이 `TvThresholds().leader_floor`와 같은 값이고, `weak_base_thresholds`의 대금 하한이 그 값의 복사이며, `grep -rn "50.0\|= 50\b" my_chart/analysis/weak_base.py`에 거래대금 리터럴이 없다(시험이 소스를 읽어 단언). `weak_base.py`의 상수는 85·60·−20·30·5·±1.0 여섯 개뿐이다.
- 되돌림: `weak_base.py`에 `LEADER_FLOOR = 50.0`을 새로 쓰고 읽기를 끊는다 → RED.

**AC-WBL-004 — 박스 폭·낙폭·RS3M 변화 계산** (REQ-WBL-004~006)
- Given 13칸 `High/Low`가 (110,100)…, `Close/MAX52`, `RS_3M_Rating` 현재·13칸 전이 알려진 합성 값
- Then `box_width_13w_pct == (max(High)−min(Low))/min(Low)×100`(소수 둘째 자리), `drawdown_52w_pct == (Close/MAX52−1)×100`, `rs_3m_change == 현재 − 13칸 전`. 12칸뿐이면 박스 폭 결측, `MAX52` 0이면 낙폭 결측.
- 되돌림: 박스 폭 분모를 `max(High)`로 바꾼다 → RED.

**AC-WBL-005 — 베이스 후보 경계와 결측 전파** (REQ-WBL-007)
- Given 낙폭 −20.0 / −19.9, 박스 30.0 / 30.1, RS3M 변화 5.0 / 4.9, `slope_state` flat / up 조합 + 입력 하나 결측 케이스
- Then 모든 조건 충족(경계 포함)만 true, 하나라도 미달이면 false, 하나라도 결측이면 null.
- 되돌림: `slope_state == "flat"` 검사를 제거한다 → RED.

**AC-WBL-006 — 질의는 날짜 단위 일괄, 종목 수 무관** (REQ-WBL-009)
- Given 종목 5개 / 50개 합성 DB, `sqlite3.connect`를 센다(`test_price_badges_api.py:410-440`의 `_CountingConn` 방식을 새 시험 파일에 **복사해 쓴다** — 다른 시험 파일의 비공개 헬퍼를 import하지 않는다 — 호출 모듈 `my_chart.analysis.weak_base`로 필터)
- Then 두 크기에서 주봉 질의 수가 같고 3 이하.
- 되돌림: 종목별 `SELECT … WHERE Name = ?` 루프로 바꾼다 → RED.

**AC-WBL-007 — 섹터 RS 1개월 집계와 방향** (REQ-WBL-011)
- Given 섹터 3개: 중앙값이 +1.0 초과 상승 / ±1.0 이내 / −1.0 미만 하락, 결측 제외 후 유효 종목 0인 섹터 1개. 이전 값은 `grid.dates[-2]` 날짜의 `RS_1M_Rating`.
- Then `rs_1m_dir` = up / flat / down / null+이유. 경계 ±1.0은 flat. 중앙값은 `rs_med`와 같은 결측 제외 규칙. `rs_1m_med_prev`는 직전 격자(`dates[-2]`) 값이다(`dates[-1]`이 아니다).
- Then 새 주봉 질의가 섹터 수 3개·30개에서 모두 같은 횟수(2날짜 일괄 1회)다(AC-WBL-006 방식).
- 되돌림: 방향 경계를 0으로 바꾼다 → flat 케이스 RED. 이전 값 날짜를 `dates[-2]`에서 `dates[-1]`로 바꾼다 → RED.

### 서버 응답 (`backend/tests/test_weak_base_api.py`, 전용 픽스처 DB)

**AC-WBL-008 — `/api/stage/overview`에 필드·메타가 실린다, 기존 필드는 그대로** (REQ-WBL-001, 002, 008, 010, 016)
- Given **전용 빌더 `build_weak_base_fixture`**(새 시험 파일 안에 정의). 기존 `build_pbg_fixture`는 10주뿐이고 `RS_3M_Rating` 열이 없으며 High·Low·Close가 같아 박스 폭이 항상 0이므로 쓰지 않는다. 새 빌더 요건: ① 격자 ≥ 16주(13칸 전 날짜 존재), ② `relative_strength`에 `RS_12M_Rating`·`RS_3M_Rating`·`RS_1M_Rating`, ③ 종목별 서로 다른 `High/Low/Close/MAX52/SMA30`, ④ 현재 RS 행이 없는 종목 1개, ⑤ 운영 DB 아님(`tmp_path`).
- Then 응답 종목에 `weak_base`(값 4개 + 두 판정, 모두 `{value, reason}`)가 있고 루트에 `weak_base_thresholds`(85,60,50.0,−20,30,5, 섹터 방향 경계 1.0)가 있다. 현재 RS 행이 없는 종목은 응답 `rs_12m`이 0.0이어도 `collapsed_leader.value`가 null이다. 기존 키 집합은 이 SPEC 이전 응답의 상위집합이다(`weekly30`, `pbg_thresholds`, `avg_tv_5d` 불변). 엔진이 예외를 던지도록 패치하면 `weak_base` 값이 `calc_unavailable` 결측이고 응답은 200이며 기존 필드는 정상이다. 시험 중 운영 DB 경로를 여는 `sqlite3.connect` 호출 0건.
- 되돌림: `_apply_weak_base_fields`의 `try/except`를 제거한다 → 예외 케이스 RED.

**AC-WBL-009 — `/api/sectors/ranking`에 섹터 필드가 실린다, 기존 키는 보존** (REQ-WBL-011, 016)
- Given 동결 픽스처(`tests/fixtures/frozen/aggregation-2026-08-11`)에 `RS_1M_Rating`이 있는 합성 보강, `market=all`·`market=kospi`, `period` 2종
- Then 각 섹터에 `rs_1m_med`·`rs_1m_med_prev`·`rs_1m_dir`이 있고, `market=kospi`일 때 중앙값은 KOSPI 소속 종목만으로 계산되며(전체와 다른 값), `period`가 달라도 세 필드는 같다. 골든 `tests/fixtures/golden/pre-sector-ux/ranking-current.json`의 섹터 항목 키(예: `rs_top_pct`·`rank`)가 응답 항목에 모두 남아 있다(새 시험의 포함 단언). 골든 파일 자체는 수정하지 않는다.
- 되돌림: `sector_ranking_service.py`에서 `rs_1m_dir` 채우는 줄을 지운다 → 새 필드 단언 RED. `SectorRankItem`에서 기존 `rs_top_pct` 필드를 지운다 → 키 보존 단언 RED.

### 화면 (프론트, 부모 컨테이너 렌더)

**AC-WBL-010 — 부모가 응답을 자식에게 실제로 넘긴다 (목록 칩 → 표 → 푸터)** (REQ-WBL-012)
- Given `vi.mock('../../../api/stage')`로 `fetchStageOverview`만 모의해 `weak_base`가 서로 다른 종목 4개와 `weak_base_thresholds`를 반환, **`StockExplorer`를 렌더**(자식 직접 렌더 금지, `StockExplorerPbgThresholds.test.tsx` 방식)
- When "무너진 옛 주도주" 칩 클릭
- Then 표 행은 `collapsed_leader.value === true`인 종목만이고, 푸터 종목 수와 표 행 수가 같으며(같은 술어 단일 출처), 판정 null 종목은 제외된다. 칩을 끄면 원래 행 수로 돌아온다.
- 되돌림: `stockFilter.ts`의 새 목록 술어 줄을 지운다 → 이 시험의 행 수 단언 RED. `StockExplorer`가 `weak_base`를 `StockTable`에 넘기는 줄을 지운다 → AC-WBL-012의 근거 열 단언 RED(그 시험의 단언이므로 AC-WBL-012 실행으로 관측한다).

**AC-WBL-011 — 기존 필터와 겹쳐 쓴다** (REQ-WBL-012)
- Given 같은 부모 렌더, Stage 2 세그먼트 + 목록 칩 동시 선택
- Then 행은 두 조건의 교집합이고, 빈 결과면 빈 상태 문구가 막은 조건을 이름으로 보인다.
- 되돌림: `filterCandidates`에서 목록 술어를 Stage 술어 앞에서 early return 시킨다 → RED.

**AC-WBL-012 — 목록별 새 근거 열, 결측 표시, 접기 동작** (REQ-WBL-013, 014)
- Given 같은 부모 렌더, 두 칩을 각각 켠다. 결측 근거값 종목 포함.
- Then 무너진 목록: 기존 열 뒤에 새 열 `RS 13주 전`·`낙폭` 2개(현재 RS·5일대금·Stage 열은 기존 열 그대로). 베이스 목록: 새 열 `30주선 기울기`(값 `sma30_slope_4w_pct`와 `slope_state` 라벨)·`박스 폭`·`RS3M 변화`·`낙폭` 4개. 결측 칸은 "—"이고 `title`에 이유 코드 설명이 있다. 칩이 꺼지면 열은 기존 구성 그대로.
- Then (접기) jsdom 레이아웃이 아니라 `stockTableColumns.ts`의 열 결정 함수에 접기 단계를 인자로 직접 주는 단위 시험으로: `hiddenColumnKeys(n)`(n=0..6)이 `COLLAPSE_ORDER.slice(0,n)`과 같고, 새 근거 열 키(`stockTableColumns.ts`가 상수 하나로 내보냄)는 그 결과에 하나도 없다. `stockTableColumns.ts`의 `COLLAPSE_ORDER`·`INVARIANT_COLUMN_KEYS` 배열은 변하지 않는다(`stockTableColumns.test.ts:7` 불변).
- 되돌림: 열 정의에서 `box_width_13w_pct` 열을 지운다 → RED. 새 열을 접힘 대상으로 `COLLAPSE_ORDER`에 넣는다 → 접기 단언과 `stockTableColumns.test.ts:7` RED.

**AC-WBL-013 — 임계값은 응답 메타에서만 온다** (REQ-WBL-008)
- Given 부모 렌더에서 `weak_base_thresholds`를 모의 응답에서 −25로 바꿔 준다
- Then 칩 설명·열 머리말 툴팁의 숫자가 −25로 바뀐다. 소스 단언은 세 패턴으로 확인한다(M0 개정 — 감사 D9): `WeakBaseListBar.tsx` 소스에 `\b(85|60)\b`가 없고, `\b30\b(?!주선)`이 없다("30주선"은 이동평균 이름이라 임계값이 아니다 — lookahead는 grep -E에서 지원하지 않아 이 검사는 시험의 JS 정규식으로 수행한다: `WeakBaseListBar.test.tsx` "소스에 임계값 리터럴" 시험), `[-−]20`(ASCII 하이픈·U+2212 둘 다)도 없다.
- 되돌림: 칩 설명에 `−20%`을 리터럴로 쓴다 → 위 소스 단언 RED. `StockExplorer`가 `weak_base_thresholds`를 `WeakBaseListBar`에 넘기는 prop 한 줄을 지운다 → 칩 설명(−25 변경) 단언 RED(감사 D10 — 이 되돌림은 AC-WBL-010에서 이곳으로 옮겨졌다).

**AC-WBL-014 — 섹터 순위 표에 RS 1개월 방향이 보인다** (REQ-WBL-015)
- Given `SectorAnalysis`(부모) 렌더, 모의 `fetchSectorRanking`이 방향 up/flat/down/null을 반환
- Then 표에 `rs_1m_med` 값과 방향 표지(텍스트 라벨 포함, 색만으로 구분하지 않음, ⓔ 배지 없음 — `SectorRankingTable.m4.test.tsx:144-148`의 ⓔ 5개 단언 불변)가 보이고, 모의 응답이 `SectorAnalysis`의 기간 조인 분기(`SectorAnalysis.tsx:158` 부근 spread)를 통과하도록 기간·시장 모의값을 맞춘다. 결측은 "—"+이유 `title`. 새 열은 `RS 80+ 비중` 열 바로 오른쪽이고 `RS Avg`·`RS Med`·`RS 80+ 비중` 세 열은 인접 그대로다(`SectorRankingTable.rsMed.test.tsx`(인접 단언, 51-58행 부근) 불변).
- 되돌림(표): `SectorRankingTable.tsx`에서 새 열 셀 렌더 줄을 지운다 → RED. (부모 배선): `SectorAnalysis.tsx`의 섹터 객체를 표로 넘기는 곳(`{...s, …}` 전개, 158행 부근)에서 `rs_1m_dir: undefined`로 덮는다 → RED.

**AC-WBL-015 — 타입 검사 오류 0건, 범위 점검, 기존 시험 보존** (REQ-WBL-016)
- Then 모두 만족:
  1. `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 오류 0건
  2. `./node_modules/.bin/tsc --noEmit -p tsconfig.test.json` 오류 0건 (루트 `-p .`는 `files:[]`라 빈 통과 — 쓰지 않는다)
  3. `npm --prefix frontend run test` 전체, 서버 `pytest` 전체가 §2 예외 행의 변경 외에는 변경 없이 통과
  4. 칩을 하나도 켜지 않은 상태의 표·열·푸터가 기준선(M0 캡처)과 같다
  5. `git status --short`와 `git diff --stat main..HEAD`가 §2 허용 목록 밖 파일을 담지 않는다
  6. M0 기록: 병합 main 재조회 결과(파일·줄·심볼 갱신)와 기준선 재측정이 `progress.md` §E.2에 있고, 읽기 전용 후보 수·날짜별 안정성 측정(plan §G.3) 출력 원문이 있다
- 되돌림: `StockExplorer`의 칩 기본 상태를 "켜짐"으로 바꾼다 → 항목 4 RED.

## §2 범위 점검 — 변경 허용 목록

허용 목록 밖 파일이 diff에 있으면 AC-WBL-015 실패. 기존 시험은 아래 예외 행에 있는 것만, 바뀌는 단언 한 줄씩만 고친다.

### 2.1 새로 만드는 파일

`my_chart/analysis/weak_base.py`, `frontend/src/components/StockExplorer/WeakBaseListBar.tsx`, `tests/test_weak_base_engine.py`, `backend/tests/test_weak_base_api.py`, `frontend/src/components/StockExplorer/__tests__/StockExplorerWeakBase.test.tsx`, `…/__tests__/WeakBaseListBar.test.tsx`, `frontend/src/components/SectorAnalysis/__tests__/SectorRankingRs1m.test.tsx`

### 2.2 수정하는 소스 (plan.md §C.1과 같다)

`backend/schemas/stage.py`, `backend/services/stage_service.py`, `backend/schemas/sector.py`, `backend/services/sector_ranking_service.py`, `my_chart/analysis/sector_metrics.py`, `my_chart/analysis/aggregate_types.py`, `frontend/src/types/stage.ts`, `frontend/src/types/market.ts`, `frontend/src/components/StockExplorer/{stockFilter.ts,StockExplorer.tsx,StockTable.tsx,stockTableColumns.ts}`, `frontend/src/components/SectorAnalysis/{SectorAnalysis.tsx,SectorRankingTable.tsx}`, **`CHANGELOG.md`**(sync 단계가 `[Unreleased]`에 씀), `.moai/specs/SPEC-WEAK-BASE-LISTS-001/*`

### 2.3 기존 시험 예외 행 (영향 전수 조사 결과)

조사: `grep -rln` 로 `fetchStageOverview|api/stage`(25개), `StageStock|stage/overview`(33개), `rs_top_pct`(프론트 20·서버 3), `pbg_thresholds`(10), `filterCandidates|StockFilterState`(시험 0개)를 `backend/tests tests frontend/src`에서 찾았다. 새 필드는 모두 선택이고 새 API 함수가 없으므로 대부분은 "수정 없이 통과"가 기대값이다. 아래는 **바뀔 수 있는 단언이 있어 처음부터 예외로 올리는 파일**이다. 확정은 run M0에서 기준선 실행으로 한다(이 plan에서는 시험을 실행하지 않았다).

| # | 기존 시험 파일 | 바뀌는(바뀔 수 있는) 단언 한 줄 | 근거 |
|---|---|---|---|
| 1 | `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTable.rsMed.test.tsx:51-58` | `RS Avg`·`RS Med`·`RS 80+ 비중` 세 열이 인접해야 한다는 단언. 새 열을 `RS 80+ 비중` **오른쪽**에 두므로 불변(불변 확인 예외) | REQ-WBL-015 위치 고정 |
| 2 | `…/SectorRankingTable.test.tsx`, `SectorRankingTable.m4.test.tsx`, `SectorRankingTableTv.test.tsx` | 열 개수·모바일 접기 순서·`rs_med` 근처 인덱스 단언이 있으면 새 열 1개만큼 변한다(`columnheader` 길이 단언은 없음을 확인함 — 인덱스 단언 유무는 M0 기준선에서 확정) | D7=A 열 추가 |
| 3 | `frontend/src/components/StockExplorer/__tests__/stockTableColumns.test.ts:7`, `StockTable.m4.test.tsx:73-140` | `COLLAPSE_ORDER` 정확 배열·접기 단계 단언. 배열을 바꾸지 않고 새 열을 접기 비대상으로 처리하므로 불변(불변 확인 예외, REQ-WBL-014) | 접기 동작 |
| 4 | `…/SectorAnalysis.test.tsx`, `SectorAnalysis.m4.test.tsx`, `sectorPeriodToggle.test.tsx` | 섹터 목록 모의 응답 고정 객체 모양(필드 추가는 영향 없음, 열 개수 단언이 있으면 영향) | 같음 |
| 5 | `frontend/src/components/StockExplorer/__tests__/StockExplorer.test.tsx` | 필터 영역 버튼/칩 개수 단언이 있다면 칩 2개가 더해진다 | 칩 바 추가 |
| 6 | `…/StockExplorer.m6.test.tsx:99` | `empty-state-filter-label` `toHaveLength(3)` — 칩이 꺼진 상태에선 불변(목록 칩이 켜진 경우에만 라벨 +1). 불변 확인용으로 예외에 둔다 | 빈 상태 라벨 |
| 7 | `…/StockExplorerPbgThresholds.test.tsx`, `StockExplorer1WDefinition.test.tsx`, `StockExplorerThemeTags.test.tsx`, `StockTablePriceBadges.test.tsx` | 응답 모의 객체에 `weak_base_thresholds`가 없을 때 칩 바가 안전하게 숨는지(불변 기대) | 선택 필드 기본값 |
| 8 | `tests/test_sector_metrics.py`, `tests/test_rsr_m4_rs_med.py` | `SectorAggregate` 필드 목록·`asdict` 키 집합 단언이 있으면 새 필드 3개 추가 | 집계 데이터클래스 확장 |
| 9 | `tests/test_golden_baseline.py`, `tests/test_ac_sag_045_r1_r4_r5a.py` | 키 집합 **포함** 비교(`key in s`)라 불변 기대. 골든 JSON은 수정하지 않는다 | 읽은 범위에서 포함 비교 |
| 10 | `backend/tests/test_price_badges_api.py:46` (`PBG_STRIP_KEYS`) | 새 응답 최상위·종목 키 `weak_base`, `weak_base_thresholds`를 집합 **끝에 추가**(기존 원소 줄과 기존 `|=` 줄은 바꾸지 않는다 — 다음 줄에 `|=` 한 줄을 더한다). 기준선 응답 비교에서 새 키가 제거돼야 하므로 필요. RED 관측 방법: **변경 전에** `scripts/spec_checks/capture_price_badges_baseline.py`로 기준선 디렉터리를 캡처해 두고, 키를 추가한 뒤 `PBG_BASELINE_DIR=<그 경로>`를 두고 이 시험 파일을 실행해 `test_existing_fields_unchanged`가 RED인 것을 관측한다(감사 D1 — 비교는 환경변수가 있을 때만 돈다, `:139-141`) | 공유 STRIP 집합 |
| 10b | `backend/tests/test_value_leaders_api.py:56` (`TV_STRIP_KEYS`) | `"weak_base"`, `"weak_base_thresholds"`와 섹터 새 필드 `"rs_1m_med"`, `"rs_1m_med_prev"`, `"rs_1m_dir"`, `"rs_1m_reason"`를 합집합 끝에 추가(값 리더 기준선은 `/api/sectors/ranking`도 캡처하므로 섹터 키도 필요 — `scripts/spec_checks/capture_value_leaders_baseline.py:49-50`). RED 관측 방법은 10행과 같고 환경변수는 `VLD_BASELINE_DIR`(`:161-163`)다 | 공유 STRIP 집합 |
| 10c | `backend/tests/test_price_badges_api.py:410-440` | 질의 카운트는 호출 모듈 `my_chart.analysis.price_badges`만 센다 → 새 모듈 `weak_base`는 세지 않아 불변 | 모듈 필터 |

`vi.mock('../../../api/stage')` 시험 15개: 새 함수를 `api/stage.ts`에 더하지 않으므로 불변이다(§plan B2). 만약 run 중 새 호출이 필요해지면 그 시점에 파일을 이 표에 더하고 plan을 개정한다.

## §3 요구사항 ↔ 인수 기준

| REQ | AC |
|---|---|
| 001 | 008 |
| 002 | 001, 002, 008 |
| 003 | 002, 003 |
| 004~006 | 004 |
| 007 | 005 |
| 008 | 003, 008, 013 |
| 009 | 006 |
| 010 | 008 |
| 011 | 007, 009 |
| 012 | 010, 011 |
| 013 | 012 |
| 014 | 012 |
| 015 | 014 |
| 016 | 008, 009, 015 |

## §4 시험 실행 규칙 (교훈 반영)

- 서버: `HOME`과 `AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출. 이 워크트리엔 `.venv`가 없으므로 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -B -m pytest …`. 운영 DB 쓰기 금지, 새 시험은 합성·픽스처 DB만.
- 프론트: `npm --prefix frontend run test -- <패턴>`(저장소 루트에서 vitest 직접 실행 금지: 워크트리 시험까지 모아 거짓 실패).
- 시험 전 `git status --short`로 범위 밖 파일이 없는지 확인하고, 스테이징은 명시적 경로.
