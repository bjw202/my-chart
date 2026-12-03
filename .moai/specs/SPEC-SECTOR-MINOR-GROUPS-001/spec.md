---
id: SPEC-SECTOR-MINOR-GROUPS-001
title: "중분류(161개) 그룹 단위 — 그룹 액션·대장·쏠림·RS 1M을 중분류로도 계산하고 화면에서 대분류/중분류를 전환한다"
version: "0.1.3"
status: in-progress
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v0.6.0 target"
module: "my_chart/analysis, backend/services, backend/routers/sectors.py, frontend/src/components/SectorAnalysis, frontend/src/components/ChartGrid"
lifecycle: spec-anchored
tags: "sector-minor, group-by, sector-ranking, chart-grid, I17, t48, aside"
tier: L
---

# SPEC-SECTOR-MINOR-GROUPS-001

> 카드 t48 (웨이브 6, aside 12-03 I17). 근거: `.moai/reports/aside-review-2026-12-03-plan.md` §6, 조사 증거는 `research.md`, 설계는 `design.md`. 이 SPEC은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **상태**: 사용자 결정 D1~D6 확정 — **사용자 확정 2026-12-03(권장안 A)**, 여섯 결정 모두 권장안 A 그대로다(§2). run 순서는 t48 → t49 → t50(같은 웨이브가 `stage_service.py`를 함께 만진다).

## 1. 배경과 목표

### 1.1 문제

대분류(29개)는 너무 넓다. 같은 대분류에 완성차와 자동차부품이 함께 들어 있어 그룹 순위·거래대금 대장·쏠림·RS 1개월 방향이 두 업종의 평균으로 흐려진다(aside 요청). 중분류(161개, 이름 중복 없음, 크기 1~123)는 이미 종목 표·종목 버블에 나오지만 **그룹 단위 계산과 화면 전환이 없다**.

### 1.2 사전 조사가 정한 것 (research.md)

- 집계 알고리즘은 그룹 키와 무관하다. 그룹 매핑을 만드는 `_load_registry_mapping` 한 곳이 대분류로 고정돼 있다(research §2). 벤치마크는 전체 유니버스 합이라 그룹 단위에 영향받지 않는다.
- 이미 있는 중분류 집계(`sector_detail_service.py`)는 평균 RS·Stage 2 비율뿐이다(research §3).
- **REQ-SUX-054(종목 목록 중분류 필터)는 2026-08-12 철회됐고**, 중분류 집계는 미결(O-6/O-7/O-A2)로 유보됐다(research §4). 이 SPEC이 번복한다.
- 랭킹 응답은 이미 약 4초다. 두 단위를 항상 함께 계산하면 요청당 약 2배가 되므로 **요청한 단위만 계산**하는 설계를 쓴다(research §6).
- 중분류 이름이 대분류 이름과 같은 경우가 7개다. 한 응답에 두 단위를 섞지 않는다(research §1).
- 5개 미만 그룹: 전체 12/161이지만 KOSPI는 74/135, KOSDAQ은 44/145(research §7).

### 1.3 목표

1. 서버: `/api/sectors/ranking`·`/api/stage/overview`·상세·`/api/screen`이 쿼리 매개변수로 중분류 단위를 지원한다. 매개변수가 없으면 응답은 지금과 **키·값이 같다**.
2. 화면: Sector Analysis(순위 표·상세), Chart Grid(섹터 띠·점프 드롭다운·비교 보기·섹터만 보기)에서 대분류/중분류를 전환한다. 전환 상태는 화면 전역 하나이고 기본은 대분류다.
3. REQ-SUX-054를 번복해 종목 목록에서 중분류 조건을 쓸 수 있게 한다.

### 1.4 비목표

§4.1 참고.

## 2. 사용자 결정 (확정 — 사용자 확정 2026-12-03(권장안 A), 여섯 모두 A)

| ID | 질문 | 선택지 | 작업자 권장안 | 권장 전제조건 |
|---|---|---|---|---|
| D1 | 5개 미만 중분류 그룹 처리 | (A) 집계에서 제외하고 `excluded[]`에 사유 표시(대분류와 같은 AG-5) (B) 표시하되 지표 결측 (C) 같은 대분류의 "기타 중분류"로 합침 | **A** | 대분류와 같은 규칙이라 코드 변경이 없고, 표본 4개 이하의 중앙값·쏠림을 순위에 섞지 않는다. 단 KOSPI 필터 시 135개 중 74개(55%)가 빠진다는 점을 감수할 때. 구성원이 0명인 중분류는 코드상 `no_members`로 따로 분류되어 `insufficient_members`와 구분되므로(plan-auditor O5), 사용자에게 제시할 제외 수치에 이 0명 그룹 수도 함께 보여준다(수치는 M1 측정) |
| D2 | 종목별 "그룹 순위·대장·비중"의 단위 | (A) 전환(`group_by`)을 따라 같은 필드가 바뀐다 (B) 두 단위 값을 새 필드로 항상 함께 내린다 (C) 대분류 고정 | **A** | 화면 전환과 표의 대장 마커가 항상 같은 단위여야 섹터 표 대장과 종목 표 대장이 일치하고(AC-VLD-004d 불변식), 기본 응답은 불변이다 |
| D3 | 전환 상태 위치·기본값 | (A) 전역 하나(`AnalysisParamsContext`), 기본 대분류, 새로고침 시 초기화 (B) 화면별 독립 (C) 전역 + 로컬 저장 | **A** | 두 화면이 같은 단위를 보고 있어야 띠 지표와 표가 어긋나지 않는다. 기본 대분류는 aside 스킬·기존 사용자 경험 유지 |
| D4 | API 계약 | (A) 쿼리 매개변수 `group_by=major\|minor`(기본 major), 응답 필드 의미는 요청 단위를 따름 (B) 중분류 값을 새 필드로 항상 추가 | **A** | 기본 응답 불변(키 집합 단언 시험 4종 불변)·요청당 계산 1벌. B는 랭킹 약 8초·`/stage/overview` +수백 KB가 든다 |
| D5 | 중분류 모드에서 RRG·섹터 버블·트리맵·Bump | (A) 대분류 전용으로 두고 중분류 모드에서는 비활성+안내 (B) 중분류로도 계산 (C) 숨김 | **A** | 이 경로들은 집계가 아니라 가격지수 경로(`_build_sector_stock_map`)라 별도 계산이 필요하고 비용·검증 범위가 크다. 필요하면 후속 카드 |
| D6 | 마일스톤 분할 | (A) M1 서버 → M2 Sector Analysis+전역 상태 → M3 Chart Grid, 각각 독립 병합 (B) 한 덩어리 | **A** | M1은 추가 전용·기본 불변이라 단독 병합 가능, M2/M3은 앞 마일스톤 필요(§plan D) |

> 사용자 확정 2026-12-03(권장안 A) — 표의 "작업자 권장안" 열이 그대로 확정값이다. 아래 REQ 본문의 `[NEEDS CLARIFICATION …]` 표시는 같은 확정으로 갈음한다.

## 3. 요구사항 (GEARS, 18개)

### 서버 — 집계

- **REQ-SMG-001** — `(사용자 확정 2026-12-03: D4=A)` Where the `/api/sectors/ranking` request carries `group_by=minor`, the server shall compute every group-level value (return, excess return, rank, rank change, member count, RS 1M median and direction, trading-value leader and concentration) with the 중분류 as the group key instead of the 대분류; where `group_by` is absent or `major`, the response shall have exactly the same keys and values as before this SPEC.
- **REQ-SMG-002** — The server shall obtain the group mapping from a single function that takes the group level as a parameter (the existing `_load_registry_mapping`), shall leave the aggregation algorithms (`_compute_sector_aggregates_core`, `_aggregate_members`, `compute_group_universe`, `apply_sector_rs_1m`, `compute_group_metrics`) unaware of which level the key represents, and shall compute the benchmark from the whole universe so that the benchmark returns do not depend on `group_by`; the group level shall also reach the pre-built shared inputs that the table path (a request with `period`, which is the route default) builds before aggregation, so that a default-period request with `group_by=minor` groups by 중분류 as well.
- **REQ-SMG-003** — `(사용자 확정 2026-12-03: D1=A)` Where a 중분류 group has fewer than `MIN_SECTOR_MEMBERS` (5) members after the universe and market filters, the server shall exclude it from `data[]` and `sectors[]` and list it in `excluded[]` with reason `insufficient_members` and its member count, exactly as for 대분류.
- **REQ-SMG-004** — `(사용자 확정 2026-12-03: D4=A)` Where `group_by=minor`, the server shall echo `group_by: "minor"` in the response and shall give each `data[]`·`sectors[]` item a `parent_major` field holding its 대분류 name; where `group_by` is absent, the new keys shall not appear, and the default response models shall declare no new fields: the minor-only keys are added by a separate response path (a plain JSON response built from the unchanged default model plus the extra keys), because the response models would otherwise serialize an unset optional field as `null` and change the default key set.
- **REQ-SMG-005** — The server shall reject any `group_by` value other than `major` or `minor` with a 422 response, and `group_by` shall compose with `market` and `period`: the member counts, `excluded[]` and `rank_change` shall follow the filtered universe at both the as-of date and the baseline date.

### 서버 — 종목 표·상세·필터

- **REQ-SMG-006** — `(사용자 확정 2026-12-03: D2=A·D4=A)` Where the `/api/stage/overview` request carries `group_by=minor`, the server shall compute each stock's `tv_share_in_group`, `tv_rank_in_group` and `is_tv_leader` from the same 중분류 snapshot as the ranking's group table (the AC-VLD-004d consistency), shall echo `group_by`, and shall leave `by_sector`, `sector_major`, `sector_minor`, `weight_in_sector` and every other field unchanged; where `group_by` is absent the response shall be unchanged.
- **REQ-SMG-007** — `(사용자 확정 2026-12-03: D4=A)` Where `GET /api/sectors/{name}/detail` carries `group_by=minor`, `name` shall be a 중분류, the response shall carry that 중분류's top stocks and `as_of_date`/`market_filter` as for 대분류, `sub_sectors` shall be empty, and an unknown name shall return an empty (not error) response as the 대분류 path does.
- **REQ-SMG-008** — `(사용자 확정 2026-12-03: D4=A)` The `/api/screen` request shall accept an optional `sector_minors: list[str]` that adds a `sector_minor IN (…)` condition to the query; combined with `sectors`, both conditions shall apply (AND); an empty or absent list shall add no condition.

### 서버 — 성능·보존

- **REQ-SMG-009** — The default (대분류) paths shall not run any additional query or computation introduced by this SPEC, and a `group_by=minor` ranking request shall take no more than 1.3× the time of the same request with `group_by=major` measured in the same environment.
- **REQ-SMG-010** — The server shall keep every existing endpoint contract (paths, keys, value meanings, status codes) unchanged for requests without `group_by`/`sector_minors`, including the default-response key sets captured at run M0 from the unmodified code (a fresh capture — the 2026-08-11 `pre-sector-ux` golden predates later fields) and the response-key-set assertions of the existing API tests.

### 화면 — 전역 상태와 Sector Analysis

- **REQ-SMG-011** — `(사용자 확정 2026-12-03: D3=A)` The app shall hold one global group-level state (`major`|`minor`, default `major`, not persisted) in `AnalysisParamsContext` next to market and period, shall expose the toggle in the Sector Analysis controls (beside market and period) and in the Chart Grid toolbar (beside the sector jump dropdown), both bound to the same state, and shall refetch the ranking and every stage-overview consumer that reads a group-level value (the Chart Grid compare table, the stock explorer) with the matching `group_by` when it changes.
- **REQ-SMG-012** — While the group level is `minor`, Sector Analysis shall show the ranking table and detail panel with 중분류 rows (name, parent 대분류, all existing columns), shall show excluded 중분류 (D1) in the existing excluded-sector note, and `(사용자 확정 2026-12-03: D5=A)` shall disable the RRG, sector-bubble, treemap and Bump views with a notice "대분류 전용" instead of drawing 대분류 data under a 중분류 label.
- **REQ-SMG-013** — The frontend shall pass the group level to `fetchSectorRanking`, the stage-overview fetch, the sector-detail fetch and the screen request, shall omit the parameter when the level is `major` (so default requests are byte-identical to today), shall add only optional fields to the response types, and shall include the group level in the query key of every cached stage-overview and sector-detail request so that a same-named 대분류 and 중분류 never share a cache entry.

### 화면 — Chart Grid

- **REQ-SMG-014** — When the group level changes, the app shall clear `selectedSector`, the Chart Grid `jumpedSector` and its page reference, and the active sector filter, because the name spaces differ (seven 중분류 share a name with a 대분류).
- **REQ-SMG-015** — `(사용자 확정 2026-12-03: D1=A)` While the group level is `minor`, the Chart Grid shall derive segments, strip chips, the jump dropdown options and the compare-view rows with the stock's 중분류 as the key (an empty 중분류 is "기타") through the single key function, shall take chip metrics from the 중분류 ranking by name, and shall show "—" with the tooltip "구성종목 5개 미만" for a 중분류 absent from the ranking (D1), without recomputing any metric.
- **REQ-SMG-016** — While the group level is `minor`, the strip's "섹터만 보기" action and the explorer's sector filter shall filter on `sector_minor` (client predicate and `sector_minors` on the screen request); this reverses the REQ-SUX-054 withdrawal of 2026-08-12 (SPEC-SECTOR-UX-001 §3.7), and the old SPEC document shall stay unmodified. The explorer's sector header (`StockExplorer.tsx:148-149`, which looks the selected name up in `by_sector`) shall not look up a 중분류 name in the 대분류 `by_sector` and shall use the count of the filtered rows instead.

### 보존

- **REQ-SMG-017** — The Chart Grid shall keep every t43 behaviour at group level `major` unchanged: the jumped-sector memory (F20), the two-line cell header, and the compare-table columns and sorting (I18).
- **REQ-SMG-018** — The frontend type check (`tsconfig.app.json` and `tsconfig.test.json`) shall report 0 errors, and the Python and vitest failure sets shall be equal to or smaller than the main 32c8772 baseline.

## 3.1 HISTORY

| 날짜 | 버전 | 변경 |
|---|---|---|
| 2026-12-03 | 0.1.3 | run M0 — 사용자 결정 D1~D6을 **사용자 확정 2026-12-03(권장안 A)** 으로 갈음한다(§2 표·REQ 표시 교체). 요구사항 본문 변경 없음. |
| 2026-12-03 | 0.1.2 | plan-auditor iter-2 FAIL(0.84) 결함 반영: 구간 연속성 출처를 `/api/screen` 버킷 키로 정정(R5·AC-012), 낡은 골든 대신 M0 캡처 키 집합(REQ-010·AC-008·024), `get_group_parent_map` 공급 경로, AC-002·006 경로별 되돌림, Chart Grid props 전용 배선(REQ-011), REQ-005 문구. |
| 2026-12-03 | 0.1.1 | plan-auditor iter-1 FAIL(0.79) 결함 반영: 공유 입력(`build_shared_inputs`) 단위 전달(REQ-002), 기본 응답 불변 메커니즘(REQ-004), 토글 위치·질의 키(REQ-011·013), 정렬 출처 정정(R5), 결정 의존 표시 보강, AC 22→25. |
| 2026-12-03 | 0.1.0 | 최초 작성(plan). 결정 D1~D6 미확정. **REQ-SUX-054 번복**: SPEC-SECTOR-UX-001 §3.7이 2026-08-12 철회한 "종목 목록의 산업명(중) 필터"를 REQ-SMG-016이 되살린다(철회 사유 (1) 종목 버블이 드릴다운을 이미 제공 (2) 161개 선택지를 스코프로 좁히는 UI 규약 부재 (3) 집계 미결 O-6/O-7/O-A2 — 이번 설계는 전환 단위 안에서 칩으로 직접 선택해 (2)를 풀고, (3)을 REQ-SMG-001이 해소). 옛 SPEC은 완료본이라 고치지 않는다. |

## 4. 인수 기준 요약

AC 25개(Tier L 상한 25), 상세는 `acceptance.md`. 서버(엔진·API) 14, 화면 9, 보존·측정 2. 모든 AC는 되돌림 한 줄을 갖는다.

### 4.1 Out of Scope — 이 SPEC이 하지 않는 것

- RRG·섹터 버블·트리맵·Bump의 중분류 계산(D5 권장안 기준; 중분류 모드에서는 비활성+안내).
- `by_sector`(종목 표 응답의 섹터별 Stage 분포)의 중분류화 — 이 값은 대분류로 남는다.
- 중분류 단위의 `/api/sectors/history`(Bump)·알림(`detect_sector_transitions`).
- 3단계 이상 계층, 사용자 정의 그룹, 대분류↔중분류 동시 표시(분할 뷰).
- 전환 상태의 로컬 저장·URL 동기화(SPEC-SECTOR-UX-001 §4 "localStorage/URL 동기화 도입하지 않는다"를 따른다).
- 새 계산 지표 추가(기존 지표를 단위만 바꿔 계산한다).
- 시장 필터와 5개 미만 규칙의 재정의(기존 AG-5를 그대로 쓴다).
- 운영 DB·레지스트리 데이터 변경, 업종 분류표(sectormap) 수정.

## 5. 범위와 제약

- 코드 변경은 run 단계에서만. 이 SPEC의 변경 파일 목록은 `plan.md` §C.
- 기본(대분류) 요청의 응답은 키·값 불변 — aside 스킬이 대분류 기준 응답을 이미 읽고 있다.
- 운영 DB·테마 캐시에 쓰지 않는다. 개발 서버를 띄우지 않는다(시험은 합성 픽스처 DB).
- 시험 설계는 되돌림 RED 관측을 요구한다(lessons #9).

## 6. 열린 위험

- **R1 응답 시간**: 랭킹 약 4초(콜드 8초). 중분류도 같은 규모일 것으로 예상하나 측정 전이다(M1에서 측정, AC-SMG-011).
- **R2 5개 미만 그룹 비율**: 시장 필터 시 KOSPI 55%·KOSDAQ 30%(상한). 표가 짧아 보일 수 있다(D1).
- **R3 같은 웨이브 병합 충돌**: t49·t50이 `stage_service.py`·`schemas/stage.py`·`types/stage.ts`를 건드린다. run 직렬(t48 먼저)이고 M0에서 병합 main 기준으로 다시 읽는다.
- **R4 이름 충돌**: 중분류 7개가 대분류와 같은 이름이다. 응답 단일 단위·전환 시 선택 초기화로 막고 AC-SMG-018이 7개 이름을 모두 시험한다.
- **R5 Chart Grid 구간 연속성**: Chart Grid가 읽는 종목 목록(`/api/screen`)은 `screen_service.py:247-252`에서 `"대 > 중"` 버킷으로 묶고 `sorted()`로 내보내며, 프론트가 `AppContent.tsx:54`에서 `flatMap`으로 펼친다. 중분류는 한 대분류에만 속하므로(research §1) 같은 중분류는 구조상 연속한다. 버킷 키(`bucket`)나 `flatMap` 평탄화를 바꾸면 같은 중분류가 여러 구간으로 갈라질 수 있다(점프는 첫 구간). SQL `ORDER BY`(`:193`)는 버킷 안 순서만 정한다.
