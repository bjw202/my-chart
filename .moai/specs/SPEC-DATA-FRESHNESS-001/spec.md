---
id: SPEC-DATA-FRESHNESS-001
title: "데이터 신선도와 1주 수익률 정의 — DB 업데이트 후 재조회·테마 기준 시각·1W 정의 통일·주봉 잔존 행 점검"
version: "0.1.3"
status: draft
created: 2026-12-02
updated: 2026-12-02
author: jw
priority: P1
phase: "v0.6.0 target"
module: "frontend/src/hooks, frontend/src/contexts, frontend/src/components, backend/routers, backend/schemas, backend/services, my_chart/analysis, scripts"
lifecycle: spec-anchored
tags: "freshness, db-update, refresh, 1w, partial-week, theme-cache, weekly-db, swing-scan, F01, F02, F08, F12"
tier: M
related_specs: [SPEC-SECTOR-GRID-001, SPEC-SECTOR-UX-001, SPEC-NAVER-THEME-003, SPEC-SECTOR-AGGREGATION-001, SPEC-DAILY-INDEX-001, SPEC-PRICE-BADGES-001]
---

# SPEC-DATA-FRESHNESS-001 — 데이터 신선도와 1주 수익률 정의

> 이 SPEC은 칸반 카드 t37 `[S4] 데이터 신선도·1주 정의`의 plan 산출물이다. **코드는 변경하지 않았다.** 사용자가 정해야 할 결정 6건(D1~D6, 하위 결정 D3b·D5-셀 포함)은 아직 열려 있고 `plan.md` §G에 선택지와 작업자 권장안이 있다. 결정에 기대는 요구사항에는 "Where <결정>" 조건을 달았고, 결정 전에는 run 단계가 그 부분을 착수할 수 없다(`plan.md` §E 결정 관문). 조사 명령과 측정 원문은 `research.md`와 `evidence/`에 있다.

## HISTORY

| 버전 | 날짜 | 작성 | 내용 |
|------|------|------|------|
| 0.1.0 | 2026-12-02 | manager-spec | 최초 작성(draft). 카드 t37, 근거 장부 swing-scan-feedback-2026-12-01 v3 §3 S4(F02, F01=F08, F12). 결정 D1~D6 미확정. |
| 0.1.1 | 2026-12-02 | manager-spec | plan-audit 1회차(FAIL 0.68) 반영. 1W 표면 전수 재조사(미니 히트맵·섹터 버블 추가), A안 창을 t−5 세션으로 고정하고 월·화 재측정, 업데이트 완료 신호를 조회 없는 전용 신호로 분리, 테마 기준 시각 요구를 실제 차이로 재작성, 하위 결정 D3b(필드 전략)·D5-셀(차트 셀) 추가. |
| 0.1.2 | 2026-12-02 | manager-spec | plan-audit 2회차(FAIL 0.84, 결정 관문 외 SHOULD-FIX 4건) 반영. "저장 `CHG_1W`" 수치 두 개를 일봉 재구성 값으로 바로잡고 실제 저장 값(12-01 ≥10% 230)을 새로 측정, 테마 오래됨을 데이터 갱신 신호 뒤 재판정하고 시각을 문자열이 아니라 시점으로 비교하도록 REQ-008 보강, A안 기준일 정의, 잔존 행 조건 ①의 대표 날짜 범위 명시, D3b 비용·권장 재판단. |
| 0.1.3 | 2026-12-02 | manager-spec | plan-audit 3회차(FAIL 0.86, 머스트패스 실패는 결정 관문 하나) 반영. D3b=(i)의 기존 테스트 비용을 두 파일(SQL 문자열 단언 1건 + `backend/tests/test_minervini_template.py` 픽스처 함수 1개, 흉내 실행 관측)로 정정하고 두 선택지 비용을 나란히 비교, 권장 (i) 유지. 테마 탭의 업데이트 시각 재조회를 D5 재조회 범위 밖 메타데이터 읽기로 정하고 D5=C 계수 명시. 오래됨 비교 시각을 `metadata.collected_at`으로 고정. 시간대 없는 소수 6자리 업데이트 시각의 정규화와 파싱 실패 처리 정의. SELECT 인용 범위 `:184-188`로 통일. 결정 D1~D6은 계속 미결 |

## 1. 환경과 문제

### 1.1 문제

카드 원문 요지는 세 가지다.

1. **DB 업데이트 뒤에도 화면이 옛 데이터를 보여 준다(F02).** 업데이트가 끝나도 섹터·종목 탐색 화면의 기준일이 11-27에 머물렀고, Market Overview의 Stage 2 종목 수는 새로고침 전 282, 새로고침 후 348이었다. 테마 캐시는 수동 갱신 설계(SPEC-NAVER-THEME-003 REQ-NT3-015/016)를 유지하되, 기준 시각과 오래됨 표시를 다듬는다.
2. **1주 수익률(1W)의 기준이 화면마다 다르고, 월요일에는 1D와 같아진다(F01=F08).** 주봉의 최신 행이 아직 끝나지 않은 주(부분 주)이기 때문이다.
3. **주봉 DB에 종목 1개짜리 날짜 행이 있다(F12).** 어떤 적재 경로가 만드는지 먼저 조사하고, 1W 정의는 그 결과를 보고 정한다.

사용자가 얻을 것: DB 업데이트가 끝나면 새로고침 없이 화면 숫자가 새 기준일로 바뀌고, 테마 탭에서는 데이터가 언제 것이고 캐시에서 온 것인지 보이며, 1W 값은 어느 화면에서나 같은 정의이거나 적어도 어떤 구간을 비교했는지 보인다.

### 1.2 조사 결론 요약 (상세와 원문은 research.md)

| 항목 | 결론 | 근거 |
|------|------|------|
| F12 원인 | 결함 있는 적재가 아니라 **더 이상 적재되지 않는 종목의 마지막 주봉 행**이 남은 것이다. 19행 19종목, 15개 날짜(2026-06-29~2026-11-19). 각 행이 그 종목의 마지막 주봉 행이고, 일봉의 마지막 날짜와 같다. 19종목 중 18종목은 종목 원장(`sectormap-original.xlsx`)에 없고 1종목(코람코더원리츠)은 원장에 남아 있으나 2026-11-19 이후 행이 없다. | research.md §2, `evidence/f12_*.txt` |
| F12가 1W에 주는 영향 | **찾지 못했다.** 정규 주봉 격자는 이 15개 날짜를 대표 날짜로 고르지 않는다(0/15). 종목별 1W는 종목 안에서만 계산되므로 다른 종목에 영향이 없다. | research.md §2.3, `evidence/f12_grid_leak.txt` |
| 1W 정의 | 서로 다른 정의 **3가지**가 공존한다(저장 `CHG_1W` = 부분 주 포함 직전 주봉 대비, 섹터 `anchor(t,7)`, 어디에도 쓰지 않는 5거래일 후보). 저장 `CHG_1W`는 최신 주봉 행을 직전 행과 비교하므로(`my_chart/price.py:154-156`, `pct_change(1)`) 최신 주가 월요일 하루뿐이면 정의상 1D와 같다. 월요일 11-30 행은 이미 12-01 행으로 대체되어 주봉 DB에서 관측할 수 없고, 그날의 "1W ≥10% 139 = 1D ≥10% 139, 집합 동일"은 같은 정의를 **일봉 종가로 재구성한 값**이다(재구성이므로 같은 것이 당연하다). 실제 저장 값은 12-01 기준 ≥10% **230**종목이다. 같은 날 A안(t−5 세션)은 11-30(기준 11-23) 967개, 12-01(기준 11-24) 839개다. | research.md §3.3, `evidence/n3_stored_chg1w.txt`, `evidence/f01_1w_window_t5.txt` |
| 1W 표면 | 1W 값을 보이는 화면 요소는 종목 단위 4곳(종목 표, 트리맵, 종목 버블, 시장 개요 지수 카드), 섹터 단위 5곳(미니 히트맵, 섹터 순위, 섹터 상세, 섹터 버블, Bump 툴팁), 임계값 입력 1곳(필터 바 1W)이다. 시장 폭의 상승·하락 수는 화면에 보이지 않는다. | research.md §3.2, `evidence/w1_surface_inventory.txt` |
| F02 원인 | 업데이트 완료 후 다시 조회하는 곳이 `DbUpdateButton`의 기준일 하나뿐이다. 화면들은 1시간 TTL 캐시, 탑재 시 1회 조회, 세션 고정 캐시 중 하나에 묶여 있다. Market Overview의 Stage 2 수는 MarketContext가 아니라 **그 컴포넌트가 탑재 때 한 번 부르는 조회**에서 온다. | research.md §4 |
| 실패 신호 | 진행 상태 스트림의 응답 모델에 실패 여부·오류 문구 필드가 **없다**. 업데이트가 실패해도 브라우저는 백엔드 오류 문구를 받을 수 없다. | `backend/schemas/db.py:8-15`, research.md §4.1 |
| 테마 기준 시각 | 수집 시각은 **이미** 툴바에 UTC ISO 원문(`2026-…T…+00:00`)으로 보인다. 캐시 저장 시각(`saved_at`), 캐시에서 왔는지 여부, 지역 시간 표기는 없다. | `ThemeAnalysis.tsx:239-242`, research.md §5 |

### 1.3 사용 패턴 가정 (교훈 #5)

- 사용자는 한 명이다. DB 업데이트는 장 마감 뒤 사용자가 버튼으로 직접 시작하며 하루 한 번 안팎이다.
- 신선도 기대치: 업데이트 완료 알림을 본 순간부터 테마 탭을 제외한 화면의 숫자와 기준일이 새 DB를 따라야 한다. 페이지 새로고침이 필요하면 결함으로 본다.
- 테마 데이터는 네이버 크롤링이라 30초 이상 걸리므로 자동 조회하지 않는다(REQ-NT3-015/016 유지). 대신 "언제 것인지", "캐시에서 왔는지", "DB보다 오래됐는지"를 보여 준다.
- 화면 탭은 모두 탑재된 채 CSS로 보이고 숨는다(`frontend/src/AppContent.tsx:65-93`). 따라서 숨은 탭의 화면도 재조회 대상이 될 수 있다.

### 1.4 용어

- **업데이트 완료 신호**: 진행 상태 스트림이 보내는, 업데이트가 성공으로 끝났음을 뜻하는 종결 상태. 진행률 숫자만으로 추정한 완료와 구분한다.
- **데이터 갱신 신호**: 업데이트가 성공으로 끝난 뒤 프론트가 한 번 올리는 **전용** 신호. 이 신호는 그 자체로 어떤 조회·캐시 비움·`refreshTick` 변경도 일으키지 않는다. 재조회와의 연결은 결정 D5에 따른다(REQ-003, REQ-016). 예외 하나: 테마 탭의 DB 마지막 업데이트 시각 재조회(REQ-008)는 화면 데이터 재조회가 아니라 시각 한 개를 읽는 메타데이터 조회이므로 D5와 무관하게(C 포함) 신호 때 한 번 일어난다.
- **재조회 범위**: 데이터 갱신 신호를 받으면 다시 조회하는 화면 집합(결정 D5와 하위 결정 D5-셀).
- **기준 시각(테마)**: 테마 캐시가 저장된 시각(`saved_at`)과 응답 자체의 수집 시각(`metadata.collected_at`, UTC ISO 문자열). 표시(REQ-007)는 둘 다 쓰고, 오래됨 판정(REQ-008)은 수집 시각만 쓴다.
- **오래됨(테마)**: 테마 데이터의 수집 시각(`metadata.collected_at`)이 DB의 마지막 업데이트보다 이른 상태(판정 규칙은 결정 D6).
- **1W 표면**: 화면에 1W 라벨이 붙은 값, 또는 라벨이 없어도 1주 기간 수익률인 값을 보이는 화면 요소. 목록은 §3.7이다. 1W 기간을 고르는 토글 버튼과 임계값 설명 문구는 값이 아니므로 표면이 아니다(§4).
- **1W 정의 식별자**: 화면에 표시되는 1W 값이 어떤 정의로 계산됐는지 가리키는 이름. 후보: `weekly_bar`(저장 `CHG_1W`, 부분 주 포함), `trading_days_5`(일봉 t−5 세션 대비), `completed_week`(완성된 마지막 주봉 대비 그 전 주봉), `anchor_7d`(섹터 `anchor(t,7)`).
- **시장 거래일 달력**: 일봉 DB의 날짜 중 행 수가 최근 120개 날짜 행 수 중앙값의 50% 이상인 날짜. `trading_days_5`의 "5세션 전"은 이 달력에서 센다. 종목 자신의 행으로 세지 않는다.
- **기준일(종목 1W, A안)**: 일봉 DB 시장 거래일 달력의 마지막 날짜. 1W 구간의 종료일이 이 날짜다. 응답의 `as_of_date`(주봉 정규 격자의 최신 대표 바)와 다를 수 있으며, 그때 화면은 REQ-DFR-009의 구간 날짜로 실제 종료일을 보인다. (참고) 운영 DB에서는 두 날짜가 모두 2026-12-01이다(`evidence/f01_1w_window_t5.txt`, research.md §3.5).
- **1W 구간**: 1W 값을 만든 두 종가의 날짜(시작일, 종료일).
- **잔존 행(F12)**: 주봉 DB에서 다음 네 조건을 모두 만족하는 행. ① 그 날짜가 자기 ISO 주의 대표 날짜가 아니다. ② 그 날짜의 종목 행 수가 대표 바 행 수 중앙값의 50% 미만이다. ③ 그 종목이 최신 대표 날짜에 행이 없다. ④ 그 행이 그 종목의 마지막 행이다. ③은 ①④에서 따라 나온다(그 종목의 마지막 행이 대표 날짜가 아니면 최신 대표 날짜보다 이르므로 그 종목은 최신 대표 날짜에 행이 없다). 판정을 읽기 쉽게 하려고 남겼으며, 변별력 있는 대조는 ②와 ④로 한다(`evidence/f12_criterion_ablation.txt`). ①의 "대표 날짜"는 격자 규칙 CG-1의 후보(ISO 주의 `MAX(Date)`)이며 CG-3로 격자에서 배제된 날짜도 포함한다. 그래서 주 전체가 잔존 행 하나뿐인 주의 그 행은 ①을 통과하지 못해 잔존 행이 아니다(지우지 않는 쪽). 운영 DB에는 그런 주가 없다(research.md §2.4, `evidence/o1_sparse_only_week.txt`).

## 2. 결정 대기 항목 (상세는 plan.md §G)

| 결정 | 질문 | 작업자 권장 |
|------|------|-------------|
| D1 | 종목 단위 1W를 어느 정의로 통일할지 (A 일봉 t−5 세션 / B 완성 주봉 / C 정의 유지 + 화면별 라벨) | A, 구간 날짜를 툴팁으로 표시 |
| D2 | 섹터 단위 1W(`anchor(t,7)`)를 같은 규칙으로 맞출지, 그대로 두고 라벨로 구분할지 | 라벨로 구분(약한 권장) |
| D3 | 바꾸기 전 1W(이번 주 누적)를 옵션으로 남길지. 하위 결정 D3b: 스크린 필터가 읽는 `stock_meta`의 1W 열을 새 정의로 바꿀지, 새 열을 둘지(바뀌는 기존 테스트가 갈림) | 남기지 않음. D3b는 새 열(기존 테스트 두 파일 변경: SQL 문자열 단언 1건과 다른 파일의 픽스처 함수 1개. 완료된 SPEC-SECTOR-GRID-001의 가드는 그대로) |
| D4 | F12 잔존 행 정리 스크립트를 실행할지, 적재 코드도 바꿀지 | 스크립트만 제공, 실행은 사용자 판단. 적재 코드는 바꾸지 않음 |
| D5 | 업데이트 완료 뒤 재조회할 화면 범위 (A 테마 외 전부 / B 공용 캐시 화면만 / C 안내 띠만). 하위 결정 D5-셀: 차트 셀(보이는 셀만 / 탑재된 셀 전부 / 범위 밖) | A, 차트 셀은 보이는 셀만 |
| D6 | 테마 오래됨 표시 형식과 판정 규칙 | 문구 + DB 마지막 업데이트가 테마 기준 시각보다 늦으면 오래됨 배지 |

## 3. 요구사항 (GEARS)

REQ 16개(Tier M 상한 16). 구현 방법(함수명·클래스·API 스키마)은 run 단계로 미룬다. "Where D#=X"가 붙은 요구사항은 해당 결정이 그 값으로 확정될 때만 효력이 있고, 확정 전에는 구현하지 않는다. "(참고)"로 시작하는 줄은 규범이 아니라 풀이다.

### 3.1 업데이트 완료와 실패 (결정 무관)

- **REQ-DFR-001** — When a DB update finishes successfully, the frontend shall recognize completion from an explicit terminal success state carried by the status stream, not from the progress percentage alone, and shall raise a dedicated data-updated signal exactly once for that update.
  - The data-updated signal shall not by itself trigger any query, any cache clear, or any change of the existing manual-refresh counter (`refreshTick`); connecting the signal to re-queries is governed by REQ-DFR-003 and REQ-DFR-016, and connecting it to the theme tab's re-read of the DB update time is governed by REQ-DFR-008.
  - The frontend shall not raise the signal a second time for the same update, including after a stream reconnect or a duplicate terminal frame.
  - (참고) 업데이트 버튼이 완료 뒤 자기 기준일을 다시 읽는 동작(`DbUpdateButton.tsx:16-22`)은 지금도 있으며 이 신호와 별개로 유지된다.
- **REQ-DFR-002** — When a DB update fails, the status stream shall carry a terminal failure state with the backend error message, and the frontend shall display that message and shall not raise the data-updated signal.
  - When the status stream closes without any terminal state, the frontend shall show a distinct "상태 확인 불가" message rather than a success or the backend error text.
  - The status stream shall keep the existing fields (`phase`, `progress`, `current_stock`, `total`, `eta_seconds`) unchanged and shall only add fields.

### 3.2 업데이트 후 재조회 (결정 D5)

- **REQ-DFR-003** — Where D5 is A or B, when the data-updated signal is raised, every screen in the approved re-query scope shall fetch its data again, bypassing the frontend TTL caches, so that each displayed as-of date equals the post-update latest date without a page reload.
  - For one data-updated signal, each mounted screen shall issue each of its own queries at most once; the count is taken per screen and call site, not per shared fetch function.
  - Where D5-셀 includes chart cells, the chart cells in the decided subset shall each fetch their chart data once; where D5-셀 is "out of scope", chart cells shall not fetch.
  - (참고) 범위 표와 차트 셀 하위 선택지는 `plan.md` §G D5. 테마 탭은 어떤 선택지에서도 범위 밖이다(REQ-DFR-006).
- **REQ-DFR-004** — Where D5 is decided (A, B, or C), the frontend shall not re-query any screen when an update fails, while an update is running, or when no update has completed; and whenever it re-runs the stock screen—automatically under A or B, or through the notice action under C—it shall reuse the last applied filters and shall not re-run a screen the user never applied.
- **REQ-DFR-005** — Where D5 is A, when a DB update completes successfully, the backend shall invalidate its per-stock analysis dashboard cache before reporting the terminal success state.
- **REQ-DFR-016** — Where D5 is C, when the data-updated signal is raised, the frontend shall show a notice that the data was updated together with an action that re-queries the same scope as D5=A, and shall not re-query automatically.
  - The theme analysis tab's re-read of the latest DB update time on the signal (REQ-DFR-008) is a metadata read outside the re-query scope, so it shall still occur once under C, and the notice action shall not repeat it.

### 3.3 테마 기준 시각과 오래됨 (결정 D6)

- **REQ-DFR-006** — The theme analysis tab shall keep its manual refresh model unchanged: the data-updated signal shall neither fetch theme data nor clear or rewrite the theme cache, and no automatic expiry shall be added (REQ-NT3-015/016).
- **REQ-DFR-007** — While theme data is displayed, the theme analysis tab shall show, in its default entry state, the collection time (`metadata.collected_at`) formatted in the user's local time zone instead of the raw ISO string, and, when the data was read from the local cache, the cache save time (`saved_at`) in the same format together with an indication that the data came from the cache.
  - When the displayed data was fetched from the network in the current view, the tab shall not show the cache indication or a cache save time.
  - (참고) `96fedf0`에서는 수집 시각만 UTC ISO 원문으로 보이고(`ThemeAnalysis.tsx:239-242`), 저장 시각·출처 표시·지역 시간 표기는 없다. 이 요구사항은 그 차이만 다룬다.
- **REQ-DFR-008** — Where D6 is decided, when the theme data's collection time (`metadata.collected_at`) is earlier than the latest DB update time, the theme analysis tab shall show a staleness indicator in the decided style, and shall not fetch theme data automatically.
  - The tab shall use the collection time (`metadata.collected_at`) as the theme time for this comparison, and shall not use the cache save time (`saved_at`), also when the data was read from the local cache.
  - The tab shall compare the two times as points in time, not as strings: a DB update time without a time-zone offset shall be read as the server's local time, and a theme collection time that carries an offset shall be read with that offset.
  - The tab shall read a DB update time of the form `YYYY-MM-DDTHH:MM:SS` followed by up to six fractional-second digits and no offset as that local wall-clock time with fractional digits beyond milliseconds dropped, so that the result does not depend on how the browser engine parses more than three fractional digits; the value returned by `/api/db/last-updated` shall stay unchanged.
  - When the data-updated signal is raised, the theme analysis tab shall re-read the latest DB update time once and re-evaluate staleness, whether or not the tab is currently visible, without fetching theme data; this metadata read shall occur under every D5 value, including C.
  - When the latest DB update time cannot be read, or when either time cannot be parsed into a valid point in time, the tab shall not show the staleness indicator, shall show only the base time, and shall not raise an error.
  - (참고) 테마 탭은 앱 시작 때 한 번 탑재된 뒤 다른 탭이 보이는 동안 숨김 상태로 남는다(`AppContent.tsx:65-93`). 재판정을 신호에 묶지 않으면 이 요구의 핵심 상황인 "업데이트 직후의 옛 테마 데이터"에서 표시가 켜지지 않는다. DB 마지막 업데이트 시각은 시간대 없는 서버 지역 시각 문자열이고(`2026-12-01T16:05:02.746149`, `backend/services/meta_service.py:292` `datetime.now().isoformat()`), 테마 수집 시각은 UTC 오프셋이 붙은 문자열이다(`naver_theme_v2/service.py:136,199`). 브라우저와 서버가 같은 기기에서 돈다는 전제(개발 서버가 `127.0.0.1`에 뜸)에서 "서버 지역 시각"은 브라우저 지역 시각과 같다. 비교에 수집 시각을 쓰는 이유: 캐시 저장 시각은 브라우저가 캐시에 쓴 순간(`ThemeAnalysis.tsx:49` `new Date().toISOString()`)이라, 업데이트 전에 수집됐지만 업데이트 뒤에 저장된 데이터를 신선하다고 잘못 판정한다. 업데이트 시각 원문은 상태 표시줄이 그대로 보이므로(`StatusBar.tsx:28`) API 값은 바꾸지 않고 테마 탭이 읽을 때 정규화한다.

### 3.4 1W 정의 (결정 D1·D2·D3)

- **REQ-DFR-009** — Every 1W surface listed in §3.7 shall make its definition identifier and its window (start date and end date) available to the user, for example in a tooltip, and the backend responses that carry these values shall include the definition identifier and window dates as additive fields.
  - Where the 1W surface is a threshold input rather than a value (the screen filter 1W), the surface shall show the definition identifier only.
  - (참고) D1의 어느 선택지에서도 적용된다. D1=C이면 이것이 주된 산출물이다.
- **REQ-DFR-010** — Where D1 is A or B, the stock-level 1W surfaces in the approved list (`plan.md` §G D1 표) shall use the decided definition, computed in one backend location, and the stock screen filter `chg_1w_min` shall filter on the same value the stock table displays.
- **REQ-DFR-011** — Where D1 is A or B, while the latest weekly bar is a partial week, the stock-level 1W shall not reduce to the latest single-day change by construction. Under A, the window shall start at the daily close of the session five sessions before the reference date on the market trading calendar (t−5, five return intervals) and end at the daily close of the reference date. Under B, the window shall compare the last completed weekly bar with the completed bar before it.
  - Under A, the reference date shall be the last date on the daily DB's market trading calendar (§1.4), and a stock missing a t−5 row shall have a missing 1W rather than a value computed from its own earlier row.
  - A missing 1W shall be shown and filtered as missing, never as 0.
  - (참고) 계산 예: 기준일 2026-11-30(월)의 t−5 세션은 2026-11-23, 기준일 2026-12-01(화)의 t−5 세션은 2026-11-24다. 운영 DB 실측 ≥10% 종목 수는 각각 967, 839(`evidence/f01_1w_window_t5.txt`).
- **REQ-DFR-012** — Where D2 is "align", the sector-level 1W (sector ranking, market overview mini heatmap, sector detail, sector bubble, Bump history) shall use the same rule as the stock-level 1W; where D2 is "label", the sector-level 1W shall keep the `anchor(t,7)` rule and shall carry a label distinct from the stock-level 1W label.
- **REQ-DFR-013** — Where D3 is "keep", the previous stock-level 1W (`weekly_bar`) shall remain available as a separately labelled alternative on the surfaces in the approved list; where D3 is "drop", the previous definition shall not be displayed under the 1W label.
  - (참고) 화면 응답의 1W 필드는 이름을 유지한 채 결정된 정의의 값을 싣는다. 스크린 필터가 읽는 `stock_meta`의 열을 교체할지 새로 둘지는 하위 결정 D3b(`plan.md` §G D3)다.

### 3.5 주봉 잔존 행 (F12, 결정 D4)

- **REQ-DFR-014** — The project shall provide a read-only detection script that lists the weekly-database dates and rows matching the residual-row criterion (§1.4), reports for each row the stock name, date, and whether the stock is still present in the stock registry, and never writes to any database.
- **REQ-DFR-015** — The project shall provide a cleanup procedure for residual rows that runs in dry-run mode by default, writes a backup copy of the database before any deletion, deletes only rows matching the residual-row criterion, is idempotent, and runs against a database only when the user passes an explicit apply option.
  - The cleanup procedure shall not be executed against the production database as part of run-phase verification; whether and when to execute it on the production database is decision D4.
  - (참고) 주봉 적재 코드(`my_chart/db/weekly.py`)는 바꾸지 않는다(D4 권장안). D4에서 적재 코드 변경(선택지 b)이 채택되면 이 SPEC을 개정해 REQ·AC를 추가한 뒤에 착수한다.

### 3.6 REQ → AC 대응

| REQ | AC |
|-----|----|
| 001 | AC-DFR-001 |
| 002 | AC-DFR-002 |
| 003 | AC-DFR-003 |
| 004 | AC-DFR-004 |
| 005 | AC-DFR-005 |
| 016 | AC-DFR-006 |
| 006 | AC-DFR-007 |
| 007 | AC-DFR-008 |
| 008 | AC-DFR-009 |
| 009 | AC-DFR-010 |
| 010, 011 | AC-DFR-011 |
| 012 | AC-DFR-012 |
| 013 | AC-DFR-013 |
| 014 | AC-DFR-014 |
| 015 | AC-DFR-015 |
| 전체(기존 동작 보존·실데이터 읽기 전용 확인) | AC-DFR-016 |

### 3.7 이 SPEC으로 바뀌는 화면 요소 (교훈 #7 UI 매핑)

1W 표면 목록은 두 축 이상의 프로브(라벨 문자열, 필드 소비처, 백엔드 생산자, 기간 탭 소비처)로 만든 전수 조사 결과다(research.md §3.2).

| 화면 요소 | 위치 (컨테이너 경로) | 변경 | 조건 |
|-----------|---------------------|------|------|
| DB 업데이트 버튼 옆 오류 문구 | 차트 그리드 탭 → `FilterBar` → `DbUpdateButton` | 백엔드 오류 문구 또는 "상태 확인 불가" 표시 | 항상 |
| 각 탭의 숫자·기준일 | 시장 개요, 섹터 분석, 종목 탐색, 차트 그리드, 상태 표시줄 | 업데이트 완료 후 새로고침 없이 갱신 | D5=A/B |
| "데이터가 갱신됐습니다" 안내 띠 | 앱 상단 | 새로 생김 | D5=C |
| 테마 탭 시각 문구 | 테마 분석 툴바 `🔄 갱신` 버튼 옆(`ThemeAnalysis.tsx:239-242`) | **바뀜**: 지금은 수집 시각 UTC ISO 원문. 지역 시간 형식으로 바뀌고, 캐시에서 읽은 경우 저장 시각과 캐시 표시가 더해진다 | 항상 |
| 테마 탭 오래됨 표시 | 같은 곳 | 새로 생김 | D6 확정 후 |
| 1W 툴팁(정의·구간) — 종목 단위 | 종목 탐색 → `StockExplorer` → `StockTable` 1W% 열 / 시장 개요 → `MarketOverview` → `TreemapHeatmap`(Treemap 뷰, 1w) / 섹터 분석 → `SectorAnalysis` → Bubble 하위 탭 → `BubbleChart` → `StockBubbleChart`(섹터 클릭 후 종목 보기) / 시장 개요 → `MarketOverview` → `MarketPhaseCard` KOSPI·KOSDAQ 등락률(화면 라벨 없음, 값은 1W) | 새로 생김 | 항상 |
| 1W 툴팁(정의만) — 임계값 입력 | 차트 그리드 탭 → `FilterBar` → `ReturnFilter` 1W 입력 | 새로 생김(임계값이라 구간 없음) | 항상 |
| 1W 툴팁(정의·구간) — 섹터 단위 | 시장 개요 → `MarketOverview` → `MiniHeatmap` "Sector Performance (1W)"(기본 뷰) / 섹터 분석 → `SectorAnalysis` → `SectorRankingTable` 1W 열 / → `SectorDetailPanel` 1W 막대 / → Bubble 하위 탭 → `BubbleChart` → `SectorBubbleChart` 색(기간 1W일 때) / → Bump 하위 탭 → `BumpChart` 순위 기준 초과수익률 툴팁(기간 1W일 때) | 새로 생김. 라벨 문구는 D2 | 항상 |
| 종목 단위 1W 값 자체 | 위 종목 단위 표면 중 D1 승인 표면 | 정의 변경 | D1=A/B |
| 섹터 단위 1W 값 자체 | 위 섹터 단위 표면 | 정의 변경 | D2=align |

## 4. 제외 항목

### Out of Scope — 테마 캐시 설계 변경

- 테마 탭의 자동 조회, 자동 만료(TTL), 업데이트 완료 시 캐시 삭제는 하지 않는다. REQ-NT3-015/016을 그대로 따른다.
- 테마 크롤링 백엔드(`backend/services/naver_theme_v2/*`, `backend/services/naver_theme/*`)는 수정하지 않는다(카드 t38 영역). `collected_at`의 생성 형식(UTC ISO)도 바꾸지 않고 화면에서만 지역 시간으로 표기한다.

### Out of Scope — 주봉 적재와 격자

- `my_chart/db/weekly.py`, `my_chart/price.py`, `my_chart/analysis/weekly_grid.py`를 수정하지 않는다. 잔존 행은 적재 결함이 아니고 1W에 영향이 없음을 조사로 확인했다(research.md §2).
- 상장폐지 종목을 적재 단계에서 자동 삭제하는 기능은 만들지 않는다(D4 선택지 b, 채택 시 SPEC 개정 필요).
- 운영 DB 쓰기는 run 단계 검증에 포함하지 않는다. 정리 스크립트의 운영 DB 실행은 사용자가 직접 결정한다.

### Out of Scope — 1W 표면이 아닌 것

- 시장 폭의 상승·하락 수는 화면에 표시되지 않는다. 저장 `CHG_1W`로 센 상승/하락 비율(`ad_ratio`)이 Breadth Score의 한 성분(25%)으로만 쓰인다(`market_breadth.py:199-209,237-239`, 프론트 소비처는 타입 선언뿐). 이 SPEC은 시장 폭 계산을 바꾸지 않는다.
- 1W 기간을 고르는 토글 버튼(섹터 분석 헤더, 트리맵, Bump)의 "1W" 글자와 프리셋 설명의 "1주 수익률 ≥ N%" 문구(`presets/utils.ts:50`, `presets/filter-presets.ts:29`)는 값이 아니라 조작부·설명이므로 툴팁 대상이 아니다.
- Weekly Highlights의 순위 변동(`rank_change`)은 1주 수익률이 아니다.

### Out of Scope — 1W 밖의 기간 수익률

- 1M·3M 등 다른 기간 수익률의 정의는 바꾸지 않는다. 같은 부분 주 문제가 있을 수 있으나 카드 범위 밖이다.
- 종목 표 거래대금 열의 집계 구간(`anchor(t,7)`, `backend/services/stage_service.py:171-176`)은 1W라는 이름으로 표시되지 않으므로 이 SPEC에서 다루지 않는다.
- 주봉 12-01 종가와 일봉 12-01 종가가 487종목에서 다른 현상은 관측으로만 기록한다(research.md §3.4). 원인 조사와 수정은 후속 카드로 올린다.

### Out of Scope — 기타

- `compute_rrg_data`의 `weeks<=0` 경로가 잔존 날짜까지 세는 문제(`my_chart/analysis/sector_advanced.py:450-455`)는 관측만 기록한다. 화면 결함으로 확인되지 않았다.
- 실시간 자동 갱신(주기적 폴링), 여러 사용자 동시 업데이트 처리는 하지 않는다.

## 5. 참고

- 카드 t37 원문, 근거 장부 `swing-scan-feedback-2026-12-01.md` v3 §3 S4와 장부 행 F01·F02·F08·F12.
- 조사 근거: `research.md`, `evidence/`. 결정 선택지와 계획: `plan.md`. 검증: `acceptance.md`. 1회차 감사: `plan-audit.md`.
- 관련 설계: SPEC-SECTOR-GRID-001(정규 주봉 격자, REQ-SGR-010 supersede), SPEC-SECTOR-UX-001(데이터 적재 계층·TTL·⟳ 새로고침), SPEC-NAVER-THEME-003(REQ-NT3-015/016), SPEC-DAILY-INDEX-001(일봉 지수 테이블).
