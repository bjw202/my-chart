# SPEC-WEAK-BASE-LISTS-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. plan 단계 산출물이며 코드를 바꾸지 않았다. **사용자 결정 D1~D7이 열려 있다(§G).** run 단계는 결정이 확정된 뒤에만 시작한다. 아래 마일스톤·파일 목록은 권장안(D1=A, D2~D7 권장안) 기준이다.

## §A 맥락

### A.1 목표

`spec.md` §1.3 참조. 요약: 종목 표 응답에 두 판정과 근거값을 더하고, 종목 탐색기에 목록 칩을 달고, 섹터 순위에 RS 1개월 방향을 더한다.

### A.2 Tier 판단 — M

- 새 파일 3(엔진 1, 목록 칩 1, 시험 다수 제외 시), 수정 파일 약 12, 시험 파일 새로 6개 안팎. REQ 16개·AC 15개로 Tier M 상한(16) 안.
- 새 하위 시스템 없음(기존 응답 필드 추가 + 칩 하나). Tier L(design.md)은 과하다.

### A.3 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|------|------|
| `my_chart/analysis/price_badges.py` | S2(t36) 엔진. `weekly30.slope_state`를 읽기만 한다 |
| `my_chart/analysis/stage_classifier.py`, `my_chart/db/weekly.py`, `my_chart/db/daily.py` | 분류·적재 경로. 새 계산은 읽기 전용 질의 |
| `my_chart/analysis/trading_value_metrics.py` | `leader_floor` 상수를 읽기만 한다 |
| `frontend/src/presets/filter-presets.ts`, `PresetChips.tsx` (D1=A일 때) | 프리셋 3종 고정 시험(`toHaveLength(3)`) 보존 |
| `frontend/src/api/stage.ts` 함수 시그니처 | 15개 시험이 이 모듈을 모의한다. 새 함수를 더하지 않는다 |
| 운영 DB, `.claude/settings.json`, 테마 캐시 | 쓰기 금지 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | 후보 수가 작아 목록이 비어 보임(베이스 0~9) | 빈 상태에 막은 조건을 보인다. D4·D5 결정에 달림 |
| B2 | `vi.mock('../../../api/stage')` 시험 15개가 새 호출에 깨짐 | 새 API 함수 금지(§A.3). 응답 필드 추가만 |
| B3 | 응답 필드를 자식에만 시험하고 부모 배선을 놓침(웨이브 3 선례: `StockExplorer`가 `pbg_thresholds`를 `StockTable`에 안 넘김) | AC-WBL-010·011·012·013·014는 부모 컨테이너 렌더로 판정 |
| B4 | 임계값을 프론트에도 적어 두 곳이 어긋남 | REQ-WBL-008: 서버 상수 → 응답 메타 → 화면. 프론트 리터럴 금지, 되돌림 RED로 고정 |
| B5 | 격자 "13칸 전"을 달력 91일로 구현 | AC-WBL-001이 같은 주 두 날짜(11-27·12-01) 픽스처로 고정 |
| B6 | 다른 카드와 같은 파일 수정(§C) | run 순서 권고 §C.2 |
| B7 | pytest가 `~/.goose-harness`를 건드림(프로젝트 교훈) | `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출 |
| B8 | 프론트 시험을 저장소 루트에서 돌리면 워크트리 시험까지 모음 | `npm --prefix frontend run test -- <패턴>`만 사용 |
| B9 | 루트 `tsc -p .`는 빈 통과 | `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`. 기준선 두 설정 모두 0건 |

## §C 수정 예정 파일 (다른 카드와의 겹침 표시)

범례: ★ = 같은 웨이브 다른 plan이 같은 파일을 건드릴 가능성. t39 RS 가독성 / t40 섹터 단위 탐색 / t41 신규 상장 결측.

### C.1 표

| # | 파일 | 새 파일? | 변경 | 겹침 |
|---|------|----------|------|------|
| 1 | `my_chart/analysis/weak_base.py` | 새 | 판정·근거 계산 엔진, 임계값 상수, 섹터 RS 1M 집계 | — |
| 2 | `backend/schemas/stage.py` | | `WeakBaseModel`, `StageStock.weak_base`, 응답 루트 `weak_base_thresholds` | ★ t39 (같은 `StageStock`·`rs_12m/rs_1m` 근처), ★ t41 (RS 결측 필드) |
| 3 | `backend/services/stage_service.py` | | 응답 조립 뒤 `_apply_weak_base_fields` 배선 (`_apply_price_badge_fields` 패턴) | ★ t39, ★ t41 (`rs = ... or 0.0` 근처 `:397`) |
| 4 | `backend/schemas/sector.py` | | `SectorRankItem.rs_1m_med / rs_1m_med_prev / rs_1m_dir` | ★ t40 |
| 5 | `backend/services/sector_ranking_service.py` | | 위 필드 채움 | ★ t40 |
| 6 | `my_chart/analysis/sector_metrics.py` | | 섹터 `RS_1M_Rating` 중앙값 집계(직전 격자 포함) | ★ t40 |
| 7 | `my_chart/analysis/aggregate_types.py` | | `SectorAggregate`에 선택 필드 | ★ t40 |
| 8 | `frontend/src/types/stage.ts` | | `WeakBase` 타입, `weak_base_thresholds` | ★ t39 |
| 9 | `frontend/src/types/market.ts` | | `SectorRankItem` 선택 필드 | ★ t40 |
| 10 | `frontend/src/components/StockExplorer/stockFilter.ts` | | `StockFilterState.weakBaseList` 추가 → `filterCandidates` | ★ t40 (섹터 필터 술어) |
| 11 | `frontend/src/components/StockExplorer/StockExplorer.tsx` | | 칩 상태·부모 배선 | ★ t40 |
| 12 | `frontend/src/components/StockExplorer/WeakBaseListBar.tsx` | 새 | 칩 두 개 + 빈 상태 문구 | — |
| 13 | `frontend/src/components/StockExplorer/StockTable.tsx` | | 목록별 근거 열 | ★ t39 (RS 열) |
| 14 | `frontend/src/components/StockExplorer/stockTableColumns.ts` | | 새 근거 열 키 상수 하나 추가(접기 비대상; 열 정의는 `StockTable.tsx`). `COLLAPSE_ORDER`·`INVARIANT_COLUMN_KEYS` 배열은 불변 | ★ t39 |
| 15 | `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | | `rs_1m_med`·방향 열 | ★ t40 |
| 16 | `CHANGELOG.md` | | sync가 씀 | — |

새 시험 파일: `tests/test_weak_base_engine.py`, `backend/tests/test_weak_base_api.py`, `frontend/src/components/StockExplorer/__tests__/StockExplorerWeakBase.test.tsx`, `frontend/src/components/StockExplorer/__tests__/WeakBaseListBar.test.tsx`, `frontend/src/components/SectorAnalysis/__tests__/SectorRankingRs1m.test.tsx`.

### C.2 run 순서 권고 (리더용)

1. t41(RS 결측 처리)과 t39(RS 응답)를 먼저 병합하면 `stage.py`·`stage_service.py`의 충돌 줄이 가장 적다. 이 카드는 그 main을 받은 뒤 run.
2. t40(섹터 단위 탐색)과는 `StockExplorer.tsx`·`stockFilter.ts`·`SectorRankingTable.tsx`가 겹친다. 이 카드의 섹터 표시(REQ-WBL-011·015, D7)는 t40 병합 뒤에 하는 것이 안전하다. 마일스톤을 "종목 목록 쪽"(M1~M4)과 "섹터 쪽"(M5)으로 나눠 놓았으므로, t40이 늦으면 M1~M4만 먼저 run하고 M5를 미룰 수 있다.
3. 같은 줄을 서로 고치는 충돌은 §C.1의 ★ 파일에서만 난다. 다른 파일은 독립이다.

## §D 마일스톤 (권장안 기준)

| M | 내용 | 주요 파일 | 독립 검증 |
|---|------|-----------|-----------|
| M0 | 기준선 캡처: 새 필드 도입 전 `/api/stage/overview`·`/api/sectors/ranking` 응답 키 목록과 기존 시험 결과를 `progress.md` §E.2에 기록 | 없음 | 기존 시험 전체 통과(기준) |
| M1 | 엔진 `weak_base.py`: 상수·순수 계산(13주 전 RS 판정, 박스 폭, 낙폭, RS3M 변화, 두 판정)·날짜 일괄 질의 | 1 | `tests/test_weak_base_engine.py` (합성 주봉 DB) |
| M2 | 서버 배선: 스키마 + `stage_service` `_apply_weak_base_fields` + 임계값 메타 | 2, 3 | `backend/tests/test_weak_base_api.py` (픽스처 DB, 운영 DB 경로 감시) |
| M3 | 프론트 데이터 경로: 타입, `filterCandidates` 확장, 칩 + 부모 배선 | 8, 10, 11, 12 | `StockExplorerWeakBase.test.tsx` (부모 렌더) |
| M4 | 목록별 근거 열 | 13, 14 | 같은 부모 렌더 시험 + `StockTable` 기존 시험 무변경 |
| M5 | 섹터 RS 1개월: 집계 + 응답 + 순위 표 열 (D7) | 4~7, 9, 15 | `SectorRankingRs1m.test.tsx`, `tests/test_weak_base_engine.py` 섹터 케이스 |
| M6 | 전체 회귀·타입 검사·되돌림 RED 관측·범위 점검 | — | `progress.md` §E.2 |

각 M 다음에 `git status --short`로 범위 밖 파일이 없는지 본다(범위 점검은 `acceptance.md` §2).

## §E 시험 전략 요약

- 엔진은 합성 주봉 DB(날짜 격자 포함)로 순수 계산·경계값(85/60/50억/−20/30/5 각각 경계 포함·미달)을 직접 시험한다.
- API는 픽스처 DB로 `/api/stage/overview` 전체를 호출하고 `weak_base` 필드 모양·결측 이유·메타를 단언한다. 운영 DB 경로를 여는 호출이 0임을 감시한다(기존 `test_price_badges_api.py:91` 방식).
- 화면은 **부모 `StockExplorer`를 렌더**한다(`vi.mock('../../../api/stage')`로 `fetchStageOverview`만 모의, 새 호출 없음). 칩 → 표 → 푸터를 한 흐름으로 단언한다.
- 되돌림 RED는 `acceptance.md` 각 AC의 "되돌림" 줄에 한 줄씩 적었다. run 단계가 되돌려 실제로 RED가 관측되는지 `progress.md` §E.2에 기록한다.

## §F 선행 조건

1. D1~D7 사용자 확정(§G).
2. (권고) t39·t41 병합 main을 받은 뒤 M1 시작. M5는 t40 병합 뒤.
3. 이 worktree에는 `.venv`가 없으므로 run 단계는 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/…` 절대 경로로 pytest를 돈다(`HOME`·`AI_REPORT_GOOSE_HARNESS_DIR` 격리).

## §G 사용자 결정 질문 [NEEDS CLARIFICATION]

> 모두 카드 원문이 "SPEC에서 정할 것"으로 적었거나 보고서가 수치를 비워 둔 항목이다. 추측으로 정하지 않았다. 아래는 선택지와 작업자 권장안이며, 권장안은 `spec.md`·`acceptance.md`의 기본 가정이다.

### D1 [NEEDS CLARIFICATION] — 프리셋 / 새 목록 화면 / 새 탭

| 선택지 | 내용 | 비용(조사 근거) |
|--------|------|-----------------|
| **A (권장)** 종목 탐색기 안 목록 칩 | `/api/stage/overview` 응답에 필드를 더하고 `filterCandidates`에 술어 추가. 기존 Stage·섹터·시장 필터와 겹쳐 쓸 수 있다 | 파일 약 8, 새 API 없음. 프리셋 개수 시험 불변 |
| B `FilterBar` 프리셋 | `ScreenRequest`·`/screen`·`stock_meta` DDL 세 곳을 넓히고 `PresetId`에 2종 추가 | 13주 전 RS 등은 `stock_meta`에 없어 열을 더해야 하고 DB 재생성 필요. `filter-presets.test.ts:11` `toHaveLength(3)` 등 프리셋 시험 수정 필요 |
| C 새 탭 | 새 목록 화면 | `TabContext`·`AppContent`·`TabNavigation`·`market.test.ts:9` 탭 4개 단언 등 수정, 새 API 필요(15개 api 모의 시험 영향 위험) |

권장 전제조건: 두 목록이 `ScreenRequest`에 없는 값(13주 전 RS 등)을 쓰고, 종목 탐색기가 이미 `/api/stage/overview`를 읽는다(research.md §2).

### D2 [NEEDS CLARIFICATION] — 두 목록의 열 구성

| 선택지 | 내용 |
|--------|------|
| **A (권장)** 목록이 켜지면 기존 열 뒤에 새 근거 열을 더한다(무너진: `RS 13주 전`·`낙폭` 2개 / 베이스: `30주선 기울기`·`박스 폭`·`RS3M 변화`·`낙폭` 4개). 현재 RS·5일대금·Stage는 기존 열 재사용. 목록이 꺼지면 기존 열 그대로 | 기존 열·접기 배열을 안 바꾸므로 기존 시험 보존 |
| B 항상 모든 근거 열을 표에 추가 | 표가 넓어져 좁은 화면 접기 순서·시험 영향 큼 |
| C 두 목록 열 구성을 같게(공통 6열) | 사용자가 목록별로 다른 근거를 보지 못함 |

권장 전제조건: D1=A.

### D3 [NEEDS CLARIFICATION] — 정의 수치 조정 가능 여부

| 선택지 | 내용 |
|--------|------|
| **A (권장)** 서버 상수 한 곳에 고정, 응답 메타로 내려 화면은 표시만 | 보고서가 "확정"한 값. 후보 수 변동(43→…)은 정의 재검토로 해결 |
| B 화면에서 사용자가 수치 입력 | 서버가 요청 파라미터를 받아야 하고 캐시 키가 늘어난다. 별도 SPEC 규모 |
| C 환경 설정 파일로 조정 | UI는 고정이나 설정 한 곳을 더 둔다 |

권장 전제조건: v1은 정의를 시험하는 단계이며, 값이 흔들리면 SPEC 개정으로 고친다.

### D4 [NEEDS CLARIFICATION] — "하락 뒤"의 정의

보고서는 "하락 뒤 30주선 평평"이라고만 적었다.

| 선택지 | 베이스 후보 수(운영 DB 마지막 날짜, 박스·평평 130개 중, RS 조건 전) |
|--------|----|
| 52주 고점 대비 −15% 이하 | 45 |
| **A (권장)** 52주 고점 대비 −20% 이하 | 30 |
| 52주 고점 대비 −30% 이하 | 23 |
| "하락 뒤" 조건을 두지 않음 | 130 (이미 평평하고 좁은 종목 전부) |

권장 전제조건: 정의 대상은 "내려앉은 뒤 다지는 종목"이다. −20%는 통상의 조정 깊이 하한이다. 측정은 날짜 하나뿐이다(안정성 미검증).

### D5 [NEEDS CLARIFICATION] — "RS 3개월 +5% 이상"의 뜻

| 선택지 | 의미 | 후보 수(D4=−20% 기준) |
|--------|------|----|
| **A (권장)** `RS_3M_Rating`이 13주 전 대비 +5포인트 이상 | RS 순위가 되살아남 | 4 |
| B 원시 3개월 상대수익률 `RS_3M ≥ +5%` | 가격 수익률 | 1 |
| C `RS_12M_Rating`이 13주 전 대비 +5포인트 이상 | 같은 열을 쓰는 두 목록의 대칭 | 미측정 |

권장 전제조건: 문구의 맥락("RS가 되살아남")과 무너진 주도주 쪽이 RS "등급"을 쓰는 점과 같은 종류의 값. B로 읽으면 후보가 1개라 목록이 사실상 비어 있다.

### D6 [NEEDS CLARIFICATION] — RS 등급 컬럼

| 선택지 | 내용 |
|--------|------|
| **A (권장)** `RS_12M_Rating` | 표의 RS 열(`rs_12m`)과 같은 컬럼. 운영 DB: 13주 전 ≥85 → 지금 <60이 43개. 단 "지금" 값은 `StageStock.rs_12m`(결측→0.0 대체)이 아니라 `relative_strength` 기준일 값을 읽는다(REQ-WBL-002) |

권장 전제조건: 화면에서 사용자가 표의 RS 열과 대조할 수 있어야 한다.
| B `RS_6M_Rating` | 표에 없는 값 |

### D7 [NEEDS CLARIFICATION] — 섹터 RS 1개월 방향의 자리

| 선택지 | 내용 |
|--------|------|
| **A (권장)** 섹터 순위 표 열(중앙값 + 방향 화살표). 필터 없음 | t40이 같은 표를 다룬다 |
| B 종목 탐색기의 섹터 필터 옆에 "오르는 섹터만" 토글 | `stockFilter.ts`·`StockExplorer.tsx`에서 t40과 충돌 큼 |
| C 둘 다 | 비용 큼 |

권장 전제조건: t40 병합 뒤 run. 방향 경계(±1.0포인트)도 이 결정에 포함된다.

## §G.2 사용자 결정이 아닌 작업자 기본값 (감사 D12)

- 5일 평균 거래대금은 기존 `avg_tv_5d`를 그대로 쓴다(새 창 길이를 만들지 않는다).
- 박스 폭 분모는 최저가(`min(Low)`)다("저점 대비 몇 % 위까지"). 최고가 분모로 바꾸면 같은 박스가 더 좁게 나오며, 이 정의 선택이 바뀌면 AC-WBL-004를 개정한다.
- 낙폭은 주봉 `Close / MAX52`(주봉 기준 52주 고점)다.

## §G.3 분리 선택지 (감사 D15)

섹터 RS 1개월(REQ-WBL-011·015, M5)은 t40과 같은 표를 다루므로, 별도 SPEC(`SPEC-WEAK-BASE-LISTS-002` 후보)으로 쪼개는 것이 충돌을 가장 줄인다. 이 plan은 한 SPEC으로 두되 M5를 독립 마일스톤으로 두었다. 분리 여부는 D7과 함께 결정한다.

## §H 확인하지 못한 것

- 거래대금 조건을 적용한 최종 후보 수.
- 후보 수의 날짜별 안정성.
- 13주 박스 폭 계산 시 `High/Low`가 부분 주 바(주 중 임시 행)에서 정규 대표 바만 오는지(`compute_weekly_grid` 정규 격자 날짜만 쓰므로 맞을 것으로 보나 질의로 확인하지 않았다).
- 골든 JSON 시험이 키 집합 포함 비교인지(읽은 범위에서는 포함 비교).
