---
id: SPEC-THEME-TAGS-001
title: "종목→테마 태그 — 종목마다 속한 테마를 빠짐없이 모아 저장하고, 섹터로는 안 보이는 재료 묶음을 화면에서 찾게 한다"
version: "0.2.0"
status: in-progress
created: 2026-12-02
updated: 2026-12-02
author: jw
priority: P2
phase: "v0.6.0 target"
module: "backend/services/naver_theme_v2, backend/routers/themes.py, frontend/src/components/StockExplorer"
lifecycle: spec-anchored
tags: "theme, naver-theme-v2, stock-theme-tags, cursor-pagination, catalyst, stock-table"
tier: M
depends_on: [SPEC-THEME-TABLE-FIX-001]
related_specs: [SPEC-NAVER-THEME-CONSOLIDATED, SPEC-NAVER-THEME-003, SPEC-NAVER-THEME-002, SPEC-PRICE-BADGES-001]
---

# SPEC-THEME-TAGS-001 — 종목→테마 태그

> 칸반 카드 t38(웨이브 4, 묶음 S9의 남은 항목 I13). 지금은 테마에서 종목으로만 찾아갈 수 있다. 이 SPEC은 반대 방향, 종목에서 테마로 찾아가는 연결을 만든다.

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 |
|---|---|---|---|
| 0.1.0 | 2026-12-02 | jw | 초안. 근거는 `research.md`(오케스트레이터의 라이브 프로브 2건 + 이 세션의 코드 확인). 사용자 결정 6건(Q1~Q6)이 plan.md "결정이 필요한 질문"에 열려 있고, 그에 기대는 요구사항·인수 기준은 제목 끝에 결정 번호를 단 조건부 표시를 달았다. 작업자 추천안은 plan.md에 따로 적었고 이 문서는 어느 가지도 고르지 않았다. |
| 0.1.1 | 2026-12-02 | jw | plan-audit 1회차(FAIL 0.82)의 작성자 결함 반영. 사용자 결정은 하나도 내리지 않았다. 바뀐 것: REQ-002(Q4 순서 (ii)의 저장 항목), REQ-003·005(cursor 없음·목록 상한 도달), REQ-006(수집이 요청 처리를 막지 않음), REQ-010([HARD] 유지, 갱신 버튼 동작·안내 문구 포함), REQ-012(`+k` 표기·툴팁 내용을 Q4로), REQ-015(Q2에 정해진 시각 수집 선택지 반영), §3.0 수집 상태 정의, A6에 CONSOLIDATED의 003 대체 관계, §4에 Q1=(a)가 바꾸는 요구사항, Out of Scope의 자동 수집 항목. 인수 기준은 옛 AC-009를 AC-008에 합쳐 15개가 됐다(번호를 당겼다). |
| 0.2.0 | 2026-12-02 | jw | 사용자 결정 Q1~Q6 반영(2026-12-02, 모두 작업자 추천안). Q1=백엔드 별도 파일, Q2=별도 버튼(시작 202 + 상태 조회), Q3=종목 표만, Q4=2개·소속 종목 수 오름차순(같으면 이름순)·이름 칸 아래·`+k`·툴팁(전체 목록 + 수집 시각), Q5=별도 엔드포인트, Q6=기존 스냅샷 그대로. 조건부 가지를 모두 정리해 요구사항이 한 가지로만 읽히게 했고, 고르지 않은 가지의 문장은 지웠다(버린 안은 plan.md 결정 기록). 요구사항 16개·인수 기준 15개 그대로(번호 변화 없음). plan-audit 2회차 경미 결함 N1(빈 쪽 가장자리 경우), N2(테마 캐시 키 검사), N3(AC-008 (라) 판정 문장)을 함께 고쳤다. |

---

## §1 배경

### §1.1 쉬운 말 요약

네이버 테마는 "어떤 재료로 함께 움직이는 종목 묶음"이다. 섹터 분류(산업)로는 같은 칸에 들지 않는 종목들이 같은 테마로 묶이기도 한다. 지금 앱은 테마마다 소속 종목을 받지만, 거꾸로 "이 종목은 어떤 테마들에 속하나"는 저장하지 않는다. 그래서 종목 표를 보다가 이 종목이 어떤 재료에 엮여 있는지 알 수 없다.

이 SPEC은 265개 테마 전부의 소속 종목을 한 번에 모아 "종목 → 테마들" 연결을 백엔드의 별도 파일에 저장하고, 종목 표의 종목 이름 아래에 그 종목의 테마 두 개를 보여 준다. 전부 모으려면 네이버를 약 300번 불러야 해서 약 4.5분이 걸린다(추정). 그래서 지금의 테마 갱신(약 30초)과 섞지 않고, 종목 표의 별도 버튼을 누를 때만 모은다.

조사하면서 기존 결함 하나를 찾았다. 네이버 상세 응답은 한 번에 50종목만 주고 다음 쪽은 `cursor`로만 준다. 지금의 테마 스냅샷은 첫 쪽만 받아서, 50종목이 넘는 테마 28개가 조용히 50개로 잘린다. 새 수집은 cursor를 끝까지 따라가 이 잘림이 없게 한다. 기존 스냅샷의 잘림은 이 SPEC에서 고치지 않고 후속 카드로 넘긴다(사용자 결정 Q6).

### §1.2 카드 원문 (그대로)

- **t38**: [S9-I13] 종목→테마 태그 — 지금은 테마별 소속 종목만 수집한다(v1·v2). 종목마다 속한 테마를 저장하고 화면에 보여 줘 섹터 분류로는 안 보이는 재료(촉매) 그룹을 찾게 한다. 저장 위치·갱신 시점·표시 화면은 SPEC에서 정한다. 함께 움직인 종목 묶음(상관관계 군집)은 보류 항목이라 이 카드 범위 밖이다. 출처: swing-scan-feedback-2026-12-01 v3 §3 S9(I13)

### §1.3 관측 요약 (자세한 표와 재확인 명령은 research.md)

| # | 관측 | 근거 |
|---|---|---|
| O1 | 테마는 265개, 소속 종목 수 합 6,559, 최대 145, 50 초과 28개 | research.md §1.1 (라이브, 2026-12-02) |
| O2 | 상세 응답은 한 번에 최대 50종목, `page`는 무시, 다음 쪽은 `result.cursor`로만 온다 | research.md §1.2 |
| O3 | 지금의 상세 호출은 첫 쪽만 받고 cursor를 따르지 않는다 → 50 초과 테마가 잘린다 | research.md C1~C3 |
| O4 | 종목→테마 대응은 `multi_theme_stocks`뿐이며, 상위 20 테마 안에서 2개 이상 테마에 든 종목만 담는다 | research.md C10 |
| O5 | 테마 캐시는 브라우저 `localStorage`뿐이고 갱신은 버튼으로만 한다(REQ-NT3-015/016) | research.md C11 |
| O6 | 상세 응답의 `itemCode`는 운영 DB `stock_meta.code`와 같은 6자리 문자열이다 | research.md C12 |
| O7 | 종목 표는 `/api/stage/overview`를 받아 그린다. 웨이브 3에서 컨테이너가 응답 값을 자식에 넘기지 않은 결함을 자식 단위 시험이 놓쳤다 | research.md C14·C15 |
| O8 | 전체 수집은 302회 호출, 약 4.5분(추정) | research.md §2 |
| O9 | v2 스냅샷 라우트는 `async def` 안에서 동기 호출을 하고, 매너 간격은 잠금 없는 전역 시각으로 지킨다 | research.md C6·C7 |

### §1.4 확인하지 못한 것 (Gaps)

research.md §7을 따른다. 요지: cursor 사슬이 늘 끝나는지와 개수가 맞는지, 종목당 테마 수 분포, 실제 수집 시간, 동시 실행 때의 실제 요청 간격과 응답 지연은 아직 관측하지 못했다.

---

## §2 가정

| # | 가정 | 근거 / 어긋나면 |
|---|---|---|
| A1 | 목록 응답의 테마 객체는 `code`·`name`·`risingCount`·`unchangedCount`·`fallingCount`를 계속 준다 | 프로브 1(265개 전부 응답). 어긋나면 수집 실패로 기록하고 이전 결과를 지킨다(REQ-TTG-005) |
| A2 | 상세 응답의 다음 쪽은 `result.cursor`로 오고, 마지막 쪽은 `hasNext=False`다 | 프로브 2는 2쪽까지만 봤다. AC-TTG-014가 라이브로 관측한다. 사슬이 끝나지 않으면 REQ-TTG-003이 끊는다 |
| A3 | 상세 응답의 `itemCode`는 종목 표의 종목 코드와 같은 6자리 문자열이다 | research.md C12. 종목 표에 없는 코드(ETF 등)는 저장만 되고 화면에 나타나지 않는다 |
| A4 | 개발 방법론은 TDD(RED 먼저) | `.moai/config/sections/quality.yaml:4` |
| A5 | 결측 표기 규약은 `SPEC-THEME-DISPLAY-UNIFY-001`이 확정한 `MetricCell`·`MISSING_TEXT`(`–`)를 따른다 | `MetricCell.tsx:12` |
| A6 | 테마 순위표의 응답·직렬화 규약은 `SPEC-THEME-TABLE-FIX-001`(completed)이 정한 상태 위에 쌓는다 | depends_on. `SPEC-NAVER-THEME-003`·`CONSOLIDATED`는 `status: Implemented`(enum 밖)라 depends_on이 아니라 related_specs에 둔다. CONSOLIDATED가 001·002·003을 대체하므로(`SPEC-NAVER-THEME-CONSOLIDATED/spec.md:9` `supersedes`) REQ-NT3-015/016의 현재 정본은 CONSOLIDATED 본문이다. 이 SPEC이 거기서 기대는 캐시 설계는 코드에 이미 있다(`ThemeAnalysis.tsx:19`, `:96-109`, `:177-182`) |

---

## §3 요구사항 (GEARS)

요구사항 16개(Tier M 상한 16). 사용자 결정(2026-12-02)이 모두 반영되어 조건부 요구사항은 없다. 결정 내용과 버린 안은 plan.md "결정 기록"에 있다.

### 3.0 용어

- **연결**: 종목 하나와 그 종목이 속한 테마 하나의 쌍.
- **수집 상태**: 화면과 시험이 읽는 수집 경과 기록. 다음 값을 가진다 — `state`(`idle` / `running` / `done` / `failed` 중 하나), `started_at`, `finished_at`, `themes_read`(읽은 테마 수), `link_count`(연결 수), `error_count`(오류 항목 수), `failure_reason`(`state`가 `failed`일 때만). 오류 항목 하나는 `theme_id`·`stage`·`reason`을 가진다.
- **태그 저장 파일**: 수집 결과를 담는 백엔드 쪽 파일. 기본 위치는 `Output/naver_theme_stock_tags.json`이고, 위치는 설정 상수 한 곳에서만 정한다.

### 3.1 수집

#### REQ-TTG-001 — 전수 수집
When a stock-theme collection runs, the collector shall request every page of the theme list until the list reports no next page, and, for every listed theme, shall request every member page by sending back the previous detail response's `result.cursor` until the detail response reports `hasNext` false, and shall not rely on the `page` parameter to advance.

> 근거: O2·O3. 이 요구사항은 새 수집에만 걸린다. 기존 스냅샷은 REQ-TTG-007이 다룬다.

#### REQ-TTG-002 — 연결 기록의 내용
The collector shall record one stock-theme link per distinct pair of 6-digit stock code and theme id, and each link shall carry the stock code, the theme id, the theme name, and the theme's member count as given by the theme list (`risingCount + unchangedCount + fallingCount`).

> 근거: O1·O6. 소속 종목 수는 화면의 표시 순서(REQ-TTG-012)를 정하는 값이다. 같은 쌍이 두 쪽에 겹쳐 오면 한 번만 기록한다.

#### REQ-TTG-003 — 끝나지 않거나 끊긴 cursor
When a theme's detail page reports a next page but carries no cursor or an empty cursor, returns a cursor already received earlier for the same theme, or the number of pages requested for one theme reaches a fixed ceiling, the collector shall stop requesting pages for that theme, keep the links already collected for it, and record an error entry naming that theme.

> 근거: A2가 아직 관측되지 않았다. 프로브 2에서 `page`를 바꿔도 같은 cursor(`MTIzNzAw`)가 돌아온 사례가 있다. 받은 종목 수가 그 테마의 `members`보다 많아도 오류로 보지 않으며, 반복은 위 쪽 수 상한으로 끝난다. 종목이 없는 쪽은 연결을 더하지 않을 뿐 그 자체로는 멈춤 조건이 아니다.

#### REQ-TTG-004 — 일부 테마 실패
When the detail requests of some themes fail, the collector shall keep the links of every theme that succeeded, record one error entry per failed theme with its theme id, stage, and reason, and finish the collection with state `done` and `error_count` equal to the number of error entries instead of aborting it.

#### REQ-TTG-005 — 실패한 수집은 이전 결과를 지우지 않는다
When a collection cannot read the whole theme list — including a list request failing and the list reaching its page ceiling while it still reports a next page — or no theme yields any link, the collector shall leave the previously stored result unchanged and shall set the collection state to `failed` with the reason.

> 근거: 목록이 중간에 끊기면 뒤쪽 테마가 통째로 빠진다. 그 결과로 이전 결과를 덮으면 태그가 조용히 사라진다.

#### REQ-TTG-006 — 매너 호출, 단일 실행, 요청 처리 비차단
While a stock-theme collection is running, the collector shall issue Naver requests one at a time with at least `REQUEST_SLEEP_SECONDS` (0.7 s) between any two consecutive Naver theme requests made by the backend process, a request to start another collection shall not start a second one, the collection shall run outside the request that started it, and a v2 theme snapshot requested during the collection shall be answered without waiting for the collection to finish.

> 근거: research.md C5·C6·C7. 매너 정책(REQ-NT2-NF-001)은 비공식 엔드포인트를 쓰는 조건이다. 간격은 프로세스 전체에 걸리므로 수집 중의 스냅샷은 요청 사이마다 수집 요청과 번갈아 기다린다. 그래서 간격을 지키는 잠금은 요청 하나 단위로만 잡아야 한다. 스냅샷이 평소보다 얼마나 느려지는지는 REQ-TTG-007이 다루지 않으며 병합 뒤 라이브 확인에서 관측한다(plan.md 위험 R11).

#### REQ-TTG-007 — 기존 스냅샷·quick 경로 무변경
The v2 snapshot and v2 quick paths shall issue the same Naver requests as before the change, in count and parameters, and their responses shall keep the same fields and values.

> 근거: 사용자 결정 Q6. 기존 스냅샷의 50개 잘림은 이 SPEC에서 고치지 않고 후속 카드로 넘긴다. 이 요구사항은 요청의 수와 모양만 묶고 걸리는 시간은 묶지 않는다(REQ-TTG-006 근거 참고).

### 3.2 저장

#### REQ-TTG-008 — 저장되는 것
When a collection finishes and REQ-TTG-005 does not apply, the system shall store in the tag storage file, as one unit replacing the previous one, the completion time, the number of themes read, the number of links, the error entries, and the links; a reader shall never observe a partially written result, and the stored result shall survive a backend restart.

> 근거: 사용자 결정 Q1. 백엔드 별도 파일이라 서버를 다시 띄워도 남고 모든 브라우저가 같은 값을 본다. 파일 위치는 설정 상수 한 곳에서만 정해 시험이 운영 파일을 건드리지 않게 한다.

#### REQ-TTG-009 — 운영 DB는 읽기만
The change shall not write to `stock_data_daily.db` or `stock_data_weekly.db`, and any access to them shall open them read-only.

#### REQ-TTG-010 — 테마 캐시와 테마 갱신 버튼 무변경 [HARD]
The change shall not alter the theme cache keys, the cache entry shape, `CACHE_VERSION`, what triggers a theme re-fetch, what the theme refresh button does, or the guidance text that states how long a theme refresh takes in the ThemeAnalysis component, so that refreshing the theme ranking remains exclusively the explicit refresh button with its current behaviour (REQ-NT3-015, REQ-NT3-016).

> 근거: 카드 지시와 사용자 결정 Q2. 태그 수집은 테마 갱신에 합치지 않는다.

### 3.3 제공과 표시

#### REQ-TTG-011 — 제공
When the screen requests stock-theme tags from the dedicated tag endpoint, the backend shall return the stored links grouped by stock code together with the collection status (§3.0), and when nothing has been stored yet it shall return an empty result with HTTP 200 instead of an error; the stage overview response shall not carry stock-theme tags.

> 근거: 사용자 결정 Q5. 태그는 별도 엔드포인트로만 오므로 태그 조회가 실패해도 종목 표는 그대로 나온다(REQ-TTG-013).

#### REQ-TTG-012 — 표시
While a stock shown in the stock table has stored links, the stock table shall show, under the stock's name, the names of at most two of its themes ordered by member count ascending and then by theme name, shall show the number of remaining themes as `+k` when the stock has more than two, and shall expose in the tags' tooltip every theme name of that stock together with the collection completion time; no other screen shall show stock-theme tags.

> 근거: 사용자 결정 Q3·Q4. 작은 테마가 더 구체적인 재료라는 가정으로 소속 종목 수가 적은 테마를 먼저 보인다. 차트 셀 머리글과 종목 상세에는 보이지 않는다.

#### REQ-TTG-013 — 결측
While no link exists for a shown stock, because nothing has been stored, the stock belongs to no theme, or the tag request failed, the tag position shall render `MISSING_TEXT` without introducing a new glyph, its tooltip shall say which of those three causes applies, and a failed tag request shall not prevent the rest of the screen from rendering.

#### REQ-TTG-014 — 부모 컨테이너에서 이어지는 값
The tags shown in a stock table row shall be the value that the stock table's mounted container obtained from the tag endpoint and passed down, so that the screen as actually mounted, not only the row component rendered in isolation, shows them.

> 근거: O7(웨이브 3). 이 요구사항은 acceptance.md §A 규칙과 AC-TTG-010이 컨테이너 렌더로 검증한다.

#### REQ-TTG-015 — 갱신 계기
When the user presses the dedicated tag-collection button on the stock table screen, the system shall acknowledge the start immediately, start exactly one collection, expose that a collection is in progress until it ends, and then expose the new completion time and re-read the tags; the system shall never start a collection on mount, on a timer, or as a side effect of another action, including the theme refresh button and the daily-DB update.

> 근거: 사용자 결정 Q2. 4.5분짜리 수집이 화면을 열 때마다 돌면 매너 정책과 체감 속도 모두 무너진다. 진행 상태 조회는 수집이 도는 동안에만 되풀이한다(수집을 새로 시작하는 것이 아니다).

#### REQ-TTG-016 — V1·표시 정본 무수정 [HARD]
The change shall not modify any file under `backend/services/naver_theme/` nor `frontend/src/components/common/MetricCell.tsx`.

---

## §4 결정 기록 요약

여섯 건(Q1~Q6) 모두 2026-12-02 사용자가 정했다(작업자 추천안). 버린 안과 그 이유는 plan.md "결정 기록"에 있다.

| 질문 | 결정 | 반영된 요구사항 | 반영된 AC |
|---|---|---|---|
| Q1 저장 위치 | 백엔드 별도 파일 `Output/naver_theme_stock_tags.json` | REQ-TTG-008·009 | AC-TTG-008 |
| Q2 갱신 계기 | 종목 표의 별도 버튼(시작 202 + 상태 조회) | REQ-TTG-010·015 | AC-TTG-013 |
| Q3 표시 화면 | 종목 표만 | REQ-TTG-012·014 | AC-TTG-010·011·012 |
| Q4 표시 방식 | 2개, 소속 종목 수 오름차순(같으면 이름순), 이름 칸 아래, 나머지 `+k`, 툴팁에 전체 목록 + 수집 완료 시각 | REQ-TTG-002·012 | AC-TTG-002·011 |
| Q5 전달 경로 | 별도 엔드포인트(stage 응답에 합치지 않음) | REQ-TTG-011 | AC-TTG-009 |
| Q6 기존 스냅샷의 잘림 | 그대로 두고 후속 카드로 | REQ-TTG-007 | AC-TTG-007 |

## §5 제약

| # | 제약 | 근거 |
|---|---|---|
| C-1 | 테마 캐시 수동 갱신 설계(REQ-NT3-015/016)와 테마 갱신 버튼의 동작·안내 문구를 바꾸지 않는다 | REQ-TTG-010 |
| C-2 | `backend/services/naver_theme/**`(V1)와 `MetricCell.tsx` 무수정 | REQ-TTG-016 |
| C-3 | 매너 정책(0.7초 간격, 한 번에 한 요청) 유지, 수집이 요청 처리를 막지 않음 | REQ-TTG-006 |
| C-4 | 운영 DB는 읽기 전용 | REQ-TTG-009 |
| C-5 | 새 수집은 cursor로 잘림 없이 받는다 | REQ-TTG-001 |
| C-6 | Tier M 상한: 요구사항 16개·인수 기준 16개 이하 | `spec-workflow.md` § SPEC Complexity Tier. 현재 REQ 16, AC 15 |

---

## §6 제외 범위 (Exclusions)

### Out of Scope — 함께 움직인 종목 묶음

- 가격 움직임의 상관관계로 종목을 묶는 군집(카드가 보류로 명시, 보고서 §3 보류 표의 "I13 일부"). 테마 태그가 먼저 있고, 군집은 그 뒤에 따로 판단한다.
- 테마끼리의 유사도, 테마 간 종목 겹침 지도.

### Out of Scope — 기존 화면과 기존 계산

- 테마 순위표·테마 상세 패널·멀티테마 위젯의 표시 변경.
- 기존 v2 스냅샷의 50개 잘림 수정, `leaders`·`multi_theme_stocks` 계산 방식 변경(사용자 결정 Q6 — 후속 카드).
- 차트 셀 머리글과 종목 상세(`AnalysisModal`)의 태그 표시(사용자 결정 Q3).
- `/api/stage/overview` 응답에 태그 필드 추가(사용자 결정 Q5).
- V1 라우트(`/themes/snapshot`, `/themes/quick`)의 제거나 동작 변경. V1 수집이 앱 화면에서 실행되지 않는다는 사실(research.md C8)은 기록만 한다.

### Out of Scope — 태그로 하는 일

- 테마 태그로 종목을 거르는 필터, 테마별 묶어 보기, 태그 클릭 이동.
- 종목 상세의 테마별 등락률·테마 설명 표시, 테마 등락률 저장(사용자 결정 Q4는 소속 종목 수 순서).
- 태그 변화 이력(언제 테마에 편입·제외됐는지) 보관.

### Out of Scope — 자동화

- 화면을 열 때의 자동 수집, 정해진 시각의 자동 수집, 테마 갱신·일봉 DB 업데이트에 붙은 수집(사용자 결정 Q2 — 버튼으로만).
- 테마 캐시의 자동 만료·TTL(REQ-TTG-010).

### Out of Scope — 다른 카드와 다른 SPEC 문서

- 카드 t37(데이터 최신성)이 소유한 `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py`와 테마 화면의 "기준 시각" 표시. `StockExplorer.tsx`에서 이 SPEC이 바꾸는 범위는 plan.md §6.1에 줄 단위로 적었다.
- `SPEC-NAVER-THEME-003`·`SPEC-NAVER-THEME-CONSOLIDATED`의 본문·`status` 수정.
