# SPEC-RS-READABILITY-001 구현 계획

## 0. 확정된 결정 (2026-12-03 리더 확정, 근거=작업자 권장안, 사용자 위임)

카드가 SPEC에 맡긴 결정 다섯 건은 모두 닫혔다. 사용자가 리더에게 결정을 위임했고, 리더는 작업자(manager-spec)의 권장안을 그대로 확정했다. 미결정 표지와 결정 대기 절은 이 문서에서 모두 지웠다(plan-audit review-1 D1·review-2의 게이트 해소).

| Q | 주제 | 확정 | 확정 날짜·근거 | 반영한 REQ·AC | 채택하지 않은 안 (spec §4.3) |
|---|---|---|---|---|---|
| Q1 | RS 선 가독성 수단 | **B** 색·불투명도 + RS 신고가 표지 | 2026-12-03 리더 확정, 근거=작업자 권장안 | REQ-RSRD-009, 010 / AC-RSRD-008, 010 | A 색만, C RS 축 눈금 표시 |
| Q2 | AI용 숫자의 위치 | **C** 서버 `rs_summary` + 셀 머리글 글자 | 2026-12-03 리더 확정, 근거=작업자 권장안 | REQ-RSRD-001~008, 014 / AC-RSRD-001~007, 013 | A 응답만, B 머리글만 |
| Q3 | 52주 비교 수단 | **B** 52주 고점 가로선 + 일봉 기본 252봉 (1년 전용 토글 없음) | 2026-12-03 리더 확정, 근거=작업자 권장안 | REQ-RSRD-011, 012, 013 / AC-RSRD-009, 011, 012 | A 가로선만, C 1년 보기 토글 버튼 |
| Q4 | 52주 창 정의 | **A** 일봉 250봉 `High`, 주봉 52봉 `High` | 2026-12-03 리더 확정, 근거=작업자 권장안 | REQ-RSRD-003~005 / AC-RSRD-002~006 | B 종가 기준 `MAX52`, C 252봉 |
| Q5 | "RS 1개월" 정의 | **A** 일봉 21봉 전·주봉 4봉 전 대비 변화율 (RS 점 기준) | 2026-12-03 리더 확정, 근거=작업자 권장안 | REQ-RSRD-002 / AC-RSRD-001, 005 | B 달력 30일 전 |

권장안이 성립한다고 본 전제(기록용): Q1은 "색만으로는 1개월 방향이 안 읽히고 선 끝 위치(신고가 여부)가 핵심"이라는 가정, Q2는 "AI가 모양은 캡처로, 숫자는 DB로 읽는 현재 방식을 둘 다 대체하길 원한다"는 가정, Q3는 "가는 캔들이 허용되고 기본 보기에서 1년을 원한다"는 가정, Q4는 "`HIGH_52W`(250봉 `High`)가 앱의 52주 고점 기준"이라는 확인(`my_chart/db/daily.py:173`), Q5는 "AI 스킬이 계속 `scan.py`의 21봉 정의를 쓴다"는 가정이다. 전제가 어긋나면 spec §2.1 표를 고쳐 다시 결정한다.

**같은 날 함께 확정한 규칙** (각 규칙은 REQ 한 줄과 AC 단언으로 고정):

| 규칙 | REQ | AC |
|---|---|---|
| 머리글 글자 형식: 소수 1자리, 양수 `+5.6%`, 음수는 부호를 그대로 둔 `-3.2%`, 0은 부호 없는 `0.0%`, null이면 글자 없음 (D19) | REQ-RSRD-014 | AC-RSRD-013(a)(b) |
| 늦게 도착한 응답: 응답의 요청 키(종목 코드·기간)가 셀의 최근 요청 키와 같을 때만 반영, 다르면 버림 (D23) | REQ-RSRD-014 | AC-RSRD-013(e)(f) |
| 차트가 다시 만들어져도 RS 숨김 상태를 새 RS 선에 다시 적용 (D24) | REQ-RSRD-013 | AC-RSRD-011(c) |

## 1. 수정 예정 파일과 공유 파일 정책

웨이브 A(t39·t40·t41)는 서로 다른 워크트리에서 동시에 run하고 리더가 병합한다(t42는 웨이브 B로 A가 병합된 뒤 시작). 그래서 아래 공유 파일 규칙이 [HARD]다.

### 1.0 공유 파일 규칙 — 추가만, 기존 줄은 한 줄도 바꾸지 않는다

- **`frontend/src/styles/global.css`**: `.chart-cell-rs`(`:857-858`) 근처에 넣지 **않는다**. **파일 맨 끝에** 구분 주석 `/* SPEC-RS-READABILITY-001 */`로 시작하는 새 묶음을 붙이고, 선택자는 `.chart-cell-rs-summary-change`, `.chart-cell-rs-summary-newhigh`처럼 `.chart-cell-rs-summary` 접두만 쓴다. t40도 파일 끝에 `sector-explore-` 접두 묶음을 붙이므로 두 묶음의 선택자는 서로 겹치지 않는다. 기존 규칙(`.chart-cell-rs`, `.chart-cell-rs--high` 포함)은 수정하지 않는다. 현재 파일 끝은 줄바꿈으로 끝나므로(마지막 바이트 `0a`, 2958줄) 추가가 마지막 기존 줄을 바꾸지 않는다.
- **`CHANGELOG.md`**: sync 단계(manager-docs)가 `## [Unreleased]` 블록 끝(다음 `## [` 제목 바로 앞)에 새 `###` 항목을 **추가만** 한다. 기존 줄은 바꾸지 않는다. run 단계는 건드리지 않는다.
- **t39가 고치지 않는 파일(명시)**: `backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/types/stage.ts`, `frontend/src/components/StockExplorer/StockTable.tsx`, `frontend/src/components/ChartGrid/ChartGrid.tsx`, `backend/schemas/__init__.py`, `maColors.ts`. 새 값은 prop이 아니라 `ChartCell` 안의 fetch 응답으로 들어오므로 `ChartGrid.tsx`를 거치지 않는다.
- **t40은 `ChartCell.tsx`를 고치지 않는다**(t40 plan의 수정 금지 파일 목록, 아래 §1.1). 따라서 `ChartCell.tsx`를 고치는 카드는 웨이브 A에서 t39뿐이다.
- 병합에서 같은 위치(파일 끝, `[Unreleased]` 끝)에 두 카드의 추가가 맞닿아 텍스트 충돌이 나면, 정답은 **양쪽 묶음을 모두 남기는 것**이다. 묶음의 선택자·항목이 서로 다르기 때문이다. 이 규칙은 acceptance.md §C 허용 목록과 AC-RSRD-016(5)에 반영했다.

### 1.1 파일 표와 겹침 (형제 plan을 2026-12-03에 다시 읽은 결과)

읽은 곳(읽기 전용, research.md R6): `../t40/.moai/specs/SPEC-SECTOR-EXPLORE-001/plan.md`, `../t41/.moai/specs/SPEC-NEW-LISTING-GAP-001/plan.md`, `../t42/.moai/specs/SPEC-WEAK-BASE-LISTS-001/plan.md`. 이 SPEC들은 이 worktree에 없고 각자의 worktree에만 있는 미병합 초안이라 줄 번호는 읽은 시점 기준이다.

| 파일 | 변경 | 다른 카드와 겹침? |
|---|---|---|
| `backend/schemas/chart.py` | `RsSummary` 모델 추가, `ChartResponse.rs_summary`(기본값 null) 추가 | **없음** — 형제 plan 모두 이 파일을 목록에 올리지 않는다. |
| `backend/services/rs_summary.py` (신규) | RS 요약·52주 고점 계산 순수 함수 | 없음(새 파일) |
| `backend/services/chart_service.py` | 두 반환 지점에서 요약 계산 호출(이미 읽은 행 사용, 쿼리 추가 없음) | **없음** — t41·t42는 `stage_service.py`를 고친다. |
| `frontend/src/types/chart.ts` | `RsSummary` 타입, `ChartResponse.rs_summary?` 추가 | **없음** — t41·t42는 `types/stage.ts`를 고친다. |
| `frontend/src/components/ChartGrid/rsLineStyle.ts` (신규) | RS 선 색·굵기 상수, 표지·52주 선 옵션, 보이는 봉 수 상수, 머리글 글자 만들기 함수 | 없음(새 파일) |
| `frontend/src/components/ChartGrid/ChartCell.tsx` | ① RS 시리즈 옵션(`:226-239`)과 숨김 상태 재적용 ② `.then` 안 요약 적용·표지·52주 선·`visibleBars`(`:265` 뒤, `:269-270`), 효과 시작부의 요약 초기화·요청 키 기록(`:161-162` 바로 뒤) ③ 머리글 `RS등급` 옆 글자(`:376-381`) | **없음** — t40은 이 파일을 "수정하지 않는 파일"로 적었고(t40 plan `:51`, 바꿀 정당한 이유가 나오면 SPEC 개정 후 허용), t41은 차트 셀 표시를 하지 않는다(t41 plan `:17` Q4: 차트 셀 제외). |
| `frontend/src/styles/global.css` | **파일 끝에 추가만**: `/* SPEC-RS-READABILITY-001 */` 묶음, `.chart-cell-rs-summary-*` 선택자 | **약한 실제 겹침** — t40도 파일 끝에 새 묶음을 붙인다(t40 plan `:146,167`). 같은 위치에서 맞닿아 텍스트 충돌이 날 수 있으나 선택자가 달라 두 묶음을 모두 남기면 된다(§1.0). |
| `frontend/src/components/ChartGrid/__tests__/ChartCellRsReadability.test.tsx` (신규) | AC-RSRD-009~014 시험 | 없음 |
| `frontend/src/components/ChartGrid/__tests__/rsLineStyle.test.ts` (신규) | AC-RSRD-008, 014(d) 시험 | 없음 |
| `tests/test_rs_summary.py` (신규) | AC-RSRD-001~007 시험 | 없음 |
| `CHANGELOG.md` | sync 단계(manager-docs)가 `[Unreleased]` 끝에 **추가만** | 모든 카드(t41 plan `:40`이 같은 규칙을 적었다). 병합 순서에 따라 한 위치 충돌 — 항목은 모두 남긴다 |

**t39가 건드리지 않는 것**: §1.0의 파일 목록, `my_chart/**`, DB, `.claude/settings.json`, 다른 SPEC 폴더.

**형제 plan의 가정이 틀렸던 점(정정 완료)**: 이 SPEC의 v0.1.x 시점에 t40(`ChartGrid.tsx`)·t41·t42(`stage.py`·`stage_service.py`·`types/stage.ts`·`StockTable.tsx`)의 plan은 "t39가 이 파일들을 고친다"고 가정했다. **그 가정은 틀렸다 — t39는 이 파일들을 하나도 고치지 않는다.** 2026-12-03 재확인 결과 t40 plan(`:66` B2, `:187`)과 t41 plan(`:26`), t42 plan(`:121`)은 이미 이를 정정했다. 다만 t42 plan `:61`의 `StockTable.tsx` 행에 남은 "★ t39 (RS 열)" 표시와 `:121`의 "겹침이 남는 곳은 `StockTable.tsx`(RS 열) 정도"라는 문장도 같은 이유로 틀렸다(t39는 `StockTable.tsx`를 고치지 않는다). t42는 웨이브 B라 t39 병합 뒤에 시작하므로 리더는 그 표시를 무시하면 된다(research.md R6).

### 1.2 실행 순서에 주는 결과

- 형제 plan 기준 실제 공유 파일은 `global.css`(파일 끝 두 묶음)와 `CHANGELOG.md`(블록 끝 항목)뿐이고 둘 다 추가만 하므로 충돌은 텍스트 위치 충돌 한 종류다. `ChartCell.tsx`·`chart_service.py`·`schemas/chart.py`·`types/chart.ts`는 형제가 고치지 않는다.
- t39의 `ChartCell.tsx` 변경은 세 곳(시리즈 옵션, `.then` 안 한 덩어리와 효과 시작부 초기화, 머리글 한 덩어리)으로 한정해 앞으로 다른 카드가 이 파일을 건드릴 때의 충돌 면적을 줄인다. 새 논리는 `rsLineStyle.ts`와 `rs_summary.py`에 두고 `ChartCell.tsx`에는 호출만 둔다.
- 병합 순서는 자유다. t41이 나중에 차트 셀 표시(c)안으로 바뀌면 t39가 만드는 `high_52w_price`·`rs_summary`를 읽어야 하므로 t39를 먼저 병합하는 편이 낫다(제안이며 결정 사항이 아니다).

## 2. 마일스톤 (결정 되돌리기 어려운 순)

우선순위만 적는다(시간 추정 없음).

### M1 — 응답 인터페이스 (Priority High · 되돌리기 가장 어려움)

외부(AI 스킬 등)가 읽는 계약이라 한 번 배포되면 이름을 바꾸기 어렵다.
- `RsSummary` 네 필드 이름·단위·null 의미·점/봉 단위·반올림 확정(REQ-RSRD-001~008). `rs_1m` 등급과 혼동되는 이름 금지.
- 프론트 `types/chart.ts` 같은 모양 추가.
- 시험(RED 먼저): `tests/test_rs_summary.py`의 AC-RSRD-001~007(null 경계 포함).

### M2 — 사용자가 보는 화면 흐름 (Priority High)

- RS 선 색·불투명도·굵기 상수(`rsLineStyle.ts`, 숫자 리터럴만) → AC-RSRD-008, 014(d).
- `.then` 안에서 52주 가로선(대시선 2)·신고가 표지(RS 시리즈에 부착)·보이는 범위 252봉 → AC-RSRD-009~012.
- RS 토글과 52주 선의 독립, 표지는 RS와 함께, 차트 재생성 뒤 숨김 유지 → AC-RSRD-011.
- 머리글 글자(형식·null)와 종목·기간 전환·실패 시 비우기, 늦은 응답 버림 → AC-RSRD-013.
- 모의 객체 방어(`setMarkers` 유무, 빈 캔들, 요약 없음, `createChart`만 내보내는 모의) → AC-RSRD-014.
- 마지막에 ego-browser로 실제 모양과 RS 숨김 시 표지 사라짐을 눈으로 확인(run 단계 DoD의 관측 항목). 이때 RS를 숨긴 채 기간을 바꾸는 순서도 한 번 확인한다(D24 재적용).

### M3 — 계산 구현·정리 (Priority Medium · 되돌리기 쉬움)

- `rs_summary.py` 순수 함수 구현, `chart_service.py` 두 반환 지점 연결.
- `global.css` 파일 끝 묶음(§1.0).
- 기존 시험 불변 확인(AC-RSRD-015)과 변경 허용 목록·추가만 규칙 대조(AC-RSRD-016).
- sync 단계: CHANGELOG(블록 끝 추가만).

## 3. 기술 접근

- **계산 위치**: 응답을 만드는 서비스가 이미 읽은 `rows`(일봉 최대 504행, 주봉 최대 200행)에서 계산한다. 추가 쿼리·DB 쓰기·새 열이 없다. `rows`는 서비스가 시간순으로 뒤집은 뒤(`chart_service.py:79,190`) 쓰므로 RS 점 목록은 `rs_line` 시리즈를 만드는 같은 루프의 값이며 이미 시간 오름차순이다.
- **점과 봉**: RS 관련 숫자(REQ-RSRD-002~004)는 `rs_line` 점 목록 `P`에서만 센다 — 1개월 기준 `P[-22]`(주봉 `P[-5]`), 52주 창은 마지막 250점(주봉 52점). RS가 null인 행은 점이 아니므로 건너뛴다. 가격(REQ-RSRD-005)은 마지막 250봉(주봉 52봉)의 `High`다. 구현은 `high_52w_price`를 위해 `High` 목록을 따로 모으고, RS는 `rs_line`에 들어가는 값만 모은다. 점이 모자라면 null(REQ-RSRD-006).
- **반올림·0 나눗셈**: `round(x, 1)`(변화율), `round(x, 3)`(비율). Python 내장 `round`는 동률을 짝수 쪽으로 처리하며 `scan.py`도 같은 함수를 쓴다. 기준점 ≤ 0(변화율), 창 최대 ≤ 0(비율)이면 null.
- **신고가 규칙(정확 비교)**: `rs_new_high_52w = P[-1] >= max(P[-250:])`. `scan.py`의 `rs[-1] >= rsmax*0.999`(260행, 0.1% 허용)와 다르다. 앱은 정확 비교를 쓴다: 앱의 `HIGH_52W`(250)와 규약을 맞추고, 시험이 경계값을 정확히 고정할 수 있으며, 허용 오차는 근거 없는 상수가 되기 때문이다. 이 값은 참고용 표시(머리글 배지·표지·API 필드)일 뿐 정렬·필터·알림에 쓰이지 않는다. 스킬 쪽 정의를 맞추는 일은 범위 밖(spec §4.1).
- **새 차트 호출의 위치**: `createPriceLine`·`setMarkers`는 `fetchChartData(...).then` 안에서만, 존재 여부와 빈 데이터를 확인한 뒤 호출한다. 이유는 research.md R4-R5: 기존 시험 3개(`ChartCellRsBadge/PriceBadge/Goose`)는 fetch가 영원히 대기하고, `DataFreshnessApp`·`ThemeFreshness`는 `{candles: [], volume: [], ma: {}}`로 해결되며 시리즈 모의에 `setMarkers`가 없다.
- **import 시점 방어(REQ-RSRD-015의 구현 세부)**: `rsLineStyle.ts`와 `ChartCell.tsx`는 `lightweight-charts`에서 `createChart`(그리고 `import type`)만 가져온다. `LineStyle`·`LineType` 같은 런타임 export를 모듈 최상위에서 읽지 않는다 — 대시선은 숫자 `2`, 실선은 `0`을 상수로 쓴다. 이유: 기존 모의 세 개(`ChartCellRsBadge`·`PriceBadge`·`Goose`)는 `createChart`만 내보내(`ChartCellRsBadge.test.tsx:8-18`) 모의에 없는 export를 읽으면 예외가 나고, `ThemeFreshness`의 `LineStyle`은 `{ Solid: 0 }`뿐(`:59`)이라 `Dashed`가 `undefined`가 된다(모두 정적 분석 — 실행으로 확인되지 않음, AC-RSRD-014(d)·015).
- **RS 선 색 표기(AC-RSRD-008의 읽는 법과 짝)**: 색 상수는 `rgba(r, g, b, a)` 문자열이거나 알파 없는 `#rrggbb` 문자열 하나로 내보낸다. 후보는 연두 계열 `#7be635`(색상각 약 96도)다. 색상각 사용 구간을 보면 이평선이 0·42·164·197·218·292도를 점유해 40도 이상 비는 곳이 이 근처뿐이다. 최종 값은 AC-RSRD-008 시험이 통과하는 값으로 run 단계가 정한다.
- **표지 부착**: 신고가 표지는 RS 시리즈의 `setMarkers`로 붙인다(캔들·이평선 시리즈가 아님). 시점은 `rs_line`의 마지막 점 시간이다. 시리즈 `visible: false`와 함께 라이브러리가 표지를 숨기므로 RS 토글 효과는 표지를 건드리지 않는다. `lightweight-charts ^4.2.0`에는 시리즈 `setMarkers`가 있다(`frontend/package.json:20`).
- **선 모양**: 52주 선은 `lineStyle: 2`(대시선, 점선 `1`이 아님), 이름표 `52주 고가`. RS 선은 `lineWidth: 2` 유지, 색·불투명도만 바꾼다.
- **머리글 글자(REQ-RSRD-014, D19)**: 글자는 `rsLineStyle.ts`의 작은 함수가 만든다. 부호는 `value > 0 ? '+' : ''`, 이어서 `value.toFixed(1)`과 `%`다. `ChartCell.tsx:342`의 `change_1d`는 `>= 0`에 `+`를 붙이지만 이 값은 **0에 부호를 붙이지 않으므로** 그 줄을 복사하지 않는다(`-0`도 `0.0%`로 나온다). 요소는 한 글자 덩어리로 만들고(`RS1M +5.6%`가 하나의 텍스트 노드) `data-testid`는 `chart-cell-rs-change`·`chart-cell-rs-newhigh`, 스타일 클래스는 `.chart-cell-rs-summary-change`·`.chart-cell-rs-summary-newhigh`(§1.0)다.
- **머리글 값 비우기(REQ-RSRD-014)**: 요약 값은 `ChartCell`의 상태로 두고, 조회 효과(`[stock.code, timeframe, reloadTick]`, `ChartCell.tsx:159` 시작, 의존 배열 `:313`)가 다시 실행될 때 시작부의 `setLoading(true)`·`setError(null)`(`:161-162`) 바로 뒤에서 비운다. 실패 경로(`.catch`, `:291-294`)는 새 값을 채우지 않으므로 시작부에서 비운 값이 그대로 남아 이전 종목·기간의 값이 보이지 않는다.
- **늦은 응답 버림(REQ-RSRD-014, D23)**: 효과 시작부에서 요청 키를 만들어 ref(`latestRequestKeyRef`)에 기록하고, `.then`과 `.catch`의 맨 앞에서 "내 키 ≠ ref 값이면 바로 return"한다. 이 한 줄이 늦은 응답의 요약·52주 선·표지·보이는 범위·오류 문구를 모두 막는다(사라진 차트에 호출하는 `candleSeries.setData` 예외가 새 셀의 오류 문구로 번지는 기존 위험도 함께 막는다). 키는 `종목코드|기간`에 재조회 횟수(`reloadTick`)를 더한 값이다 — REQ는 종목·기간이 다른 응답을 버리라고만 요구하고, 같은 종목·기간의 오래된 재조회 응답도 버리는 것은 그 상위 집합이다(새 재조회 응답이 곧 온다).
- **차트 재생성과 RS 숨김 유지(REQ-RSRD-013, D24)**: 효과는 `[stock.code, timeframe, reloadTick]`이 바뀔 때 `chart.remove()` 후 새로 만든다(정리 함수 `ChartCell.tsx:303-310`, 주석 `:302`). 가로선·표지는 새 차트에 새로 붙으므로 누적되지 않는다. 그런데 RS 토글 효과는 `[showRsLine]`에만 의존해(`:316-320`) 새로 만든 RS 시리즈에는 `visible` 옵션이 없어, RS를 숨긴 채 종목·기간을 바꾸면 새 RS 선이 보이는 기존 동작이 있다(plan-audit review-2 D24, 코드 읽기로 확인, 재현하지 않음). 이 SPEC은 이를 고친다: 효과가 RS 시리즈를 만들 때 현재 `showRsLine`을 ref(`showRsLineRef`)로 읽어 `visible`로 적용한다(RS 시리즈 옵션 한 곳 변경, ① 범위 안). 표지는 시리즈를 따라 숨는다.
- **줄 번호 기준**: 위 줄 번호는 `ChartCell.tsx` main `eb55199`를 2026-12-03에 읽은 값이다(효과 시작 `:159`, 로딩·오류 초기화 `:161-162`, `.then` `:244`, `.catch` `:291`, 정리 함수 `:303-310`, 의존 배열 `:313`).

## 4. 위험

| 위험 | 대응 |
|---|---|
| `ChartCell.tsx` 병합 충돌 | 형제 plan은 이 파일을 고치지 않는다(§1.1). 그래도 변경 세 덩어리 한정, 새 논리는 별도 모듈 (§1.2) |
| `global.css`·`CHANGELOG.md` 끝에서 t40·t41과 텍스트 충돌 | 추가만 하고 묶음 선택자·항목이 서로 다르므로 양쪽을 모두 남기는 것이 정답(§1.0). AC-RSRD-016(5)이 삭제 0·단일 순수 삽입을 확인 |
| `rsLineStyle.ts`가 import 시점에 `LineStyle`을 읽으면 기존 시험 3~4개가 import 오류로 깨짐 | REQ-RSRD-015: 숫자 리터럴만, AC-RSRD-014(d)·015로 고정 |
| `setMarkers`가 이 저장소에서 처음 쓰임 — 실제 모양 불확실 | run 단계 ego-browser 확인. 안 맞으면 표지 없이 머리글 배지(REQ-RSRD-014)만으로 후퇴할 수 있음(리더 확인 필요) |
| 주봉 52주 고점 정의가 앱의 다른 52주 정의와 다름: 주봉 DB의 `MAX52`는 **종가** 기준이고 일봉 `High52W`는 **고가** 기준 | Q4=A로 확정. 주봉 가로선은 고가 기준이라 `MAX52`와 다른 것이 알려진 차이이며 spec §4.3에 채택하지 않은 안으로 기록 |
| 신고가 정의가 `scan.py`와 다름(정확 비교·250점 vs 0.999·260행) | 참고용 표시임을 spec §1.3 F8에 명시. 스킬 수정은 후속 |
| 기존 시험이 실제로는 깨질 수 있음(이번에 실행 못 함) | run 첫 단계에서 AC-RSRD-015로 먼저 실측하고, 깨지는 파일은 예외 행으로 추가한 뒤 SPEC 갱신(manager-spec 재위임) |
| 컨테이너가 값을 안 넘기는 배선 결함(웨이브 3·4의 `StockExplorerPbgThresholds`형) | 이 값은 prop이 아니라 `ChartCell` 안 fetch 응답으로 들어오므로 그 유형 결함의 경로가 없다. 그래도 AC-RSRD-009~014는 `ChartCell`을 실제 렌더하고 fetch 응답(`ChartResponse` 타입 리터럴)에 새 필드를 실어 효과를 단언한다(자식에 값 직접 주입 금지) |
| 이전 종목·기간의 머리글 값이 남음 | REQ-RSRD-014 두 번째 문장, AC-RSRD-013(c)(d) |
| 늦게 도착한 응답이 새 셀의 머리글·오류 문구를 덮음 | REQ-RSRD-014 마지막 문장, AC-RSRD-013(e)(f). 요청 키 한 줄 방어 |
| RS를 숨긴 채 기간을 바꾸면 새 RS 선이 보이는 기존 동작 | REQ-RSRD-013 마지막 문장, AC-RSRD-011(c) |
| 재조회(`reloadTick`)가 같은 종목·기간이라 요청 키만으로 구분되지 않음 | 계획 단계에서 키에 재조회 횟수를 더하기로 함(§3). 구현 중 다른 문제가 나오면 리더에게 보고 |

## 5. 환경 메모

- 이 worktree에는 `frontend/node_modules`·`.venv`가 없다. run 단계는 `.venv`를 `PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"`로 가리키고, 프론트는 설치 후 실행한다.
- tsc는 `-p .`가 빈 통과이므로 `tsconfig.app.json`·`tsconfig.test.json`만 쓴다.
