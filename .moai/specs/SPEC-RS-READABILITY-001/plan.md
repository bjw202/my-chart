# SPEC-RS-READABILITY-001 구현 계획

## 0. 결정 기록 (미결정은 `[NEEDS CLARIFICATION]`)

카드가 SPEC에 맡긴 결정과 그 선택지다. 사용자 결정은 하나도 내리지 않았고, 권장안은 작업자(manager-spec)의 제안이다. spec.md는 권장안 기준으로 쓰였다. 아래 표지 다섯 개는 사용자 결정이 필요해서 일부러 열어 둔 것이며(plan-audit review-1 D1), 오케스트레이터가 사용자에게 물어 닫는다.

| Q | 주제 | 권장안 | 이 안이 바뀌면 영향받는 REQ |
|---|---|---|---|
| Q1 | RS 선 가독성 수단 | B (색·불투명도 + RS 신고가 표지) | REQ-RSRD-009, 010 |
| Q2 | AI용 숫자의 위치 | C (서버 응답 + 셀 머리글 글자) | REQ-RSRD-001~008, 014 |
| Q3 | 52주 비교 수단 | B (52주 가로선 + 일봉 기본 252봉) | REQ-RSRD-011, 012, 013 |
| Q4 | 52주 고점·신고가 창 정의 | A (일봉 250봉 `High`, 주봉 52봉) | REQ-RSRD-003~005 |
| Q5 | "RS 1개월" 정의 | A (일봉 21봉 전, 주봉 4봉 전 대비 변화율) | REQ-RSRD-002 |

- **[NEEDS CLARIFICATION: Q1]** RS 선 가독성 수단 (상세는 §6)
- **[NEEDS CLARIFICATION: Q2]** AI용 숫자의 이름·위치 (§6)
- **[NEEDS CLARIFICATION: Q3]** 52주 비교 수단 (§6)
- **[NEEDS CLARIFICATION: Q4]** 52주 창 정의 (§6)
- **[NEEDS CLARIFICATION: Q5]** RS 1개월 정의 (§6)

## 1. 수정 예정 파일

"겹침" 칸은 2026-12-03에 형제 worktree의 SPEC 본문을 읽은 결과다(읽기 전용, research.md R6): `../t40/.moai/specs/SPEC-SECTOR-EXPLORE-001/`, `../t41/.moai/specs/SPEC-NEW-LISTING-GAP-001/`, `../t42/.moai/specs/SPEC-WEAK-BASE-LISTS-001/`. 그 SPEC들은 이 worktree에는 없고 각자의 worktree에만 있다(미병합 초안일 수 있어 줄 번호는 읽은 시점 기준).

| 파일 | 변경 | 다른 카드와 겹침? (형제 plan 기준) |
|---|---|---|
| `backend/schemas/chart.py` | `RsSummary` 모델 추가, `ChartResponse.rs_summary`(기본값 null) 추가 | **없음** — 세 형제 plan 모두 이 파일을 목록에 올리지 않는다. |
| `backend/services/rs_summary.py` (신규) | RS 요약·52주 고점 계산 순수 함수 | 없음(새 파일) |
| `backend/services/chart_service.py` | 두 반환 지점에서 요약 계산 호출(이미 읽은 행 사용, 쿼리 추가 없음) | **없음** — t41·t42는 `stage_service.py`를 고친다. |
| `frontend/src/types/chart.ts` | `RsSummary` 타입, `ChartResponse.rs_summary?` 추가 | **없음** — t41·t42는 `types/stage.ts`를 고친다. |
| `frontend/src/components/ChartGrid/rsLineStyle.ts` (신규) | RS 선 색·굵기 상수, 표지·52주 선 옵션(숫자 리터럴만, REQ-RSRD-015) | 없음(새 파일) |
| `frontend/src/components/ChartGrid/ChartCell.tsx` | ① RS 시리즈 옵션(`:226-239`) ② `.then` 안 요약 적용(`:265` 뒤)과 `visibleBars`(`:269-270`), 효과 시작부의 요약 초기화(`:158-160` 근처) ③ 머리글 `RS등급` 옆 글자(`:376-381`) | **없음(형제 plan 기준)** — t40은 `ChartCell.tsx`를 "건드리지 않는 파일"로 적었고(`plan.md:158`, `spec.md:169`), t41은 차트 셀 변경 없는 (a)안을 골랐다(`plan.md:53-55`). 다만 t41 (c)안이 채택되면 t39 뒤에 차트 셀 한 줄을 더한다. |
| `frontend/src/styles/global.css` | `.chart-cell-rs` 근처(`:857-858`)에 `.chart-cell-rs-change`, `.chart-cell-rs-newhigh` 스타일 | **실제 겹침(약함)** — t40이 새 클래스 묶음을 **파일 끝**에 `sector-explore-` 접두와 `/* SPEC-SECTOR-EXPLORE-001 */` 주석으로 붙인다(`plan.md:129,150,166`). t39는 `:857-858` 인접에 넣으므로 서로 다른 구간이라 텍스트 충돌은 작다. t41·t42 plan은 `global.css`를 목록에 올리지 않았다. |
| `frontend/src/components/ChartGrid/__tests__/ChartCellRsReadability.test.tsx` (신규) | AC-RSRD-009~014 시험 | 없음 |
| `frontend/src/components/ChartGrid/__tests__/rsLineStyle.test.ts` (신규) | AC-RSRD-008, 014(d) 시험 | 없음 |
| `tests/test_rs_summary.py` (신규) | AC-RSRD-001~007 시험 | 없음 |
| `CHANGELOG.md` | sync 단계(manager-docs)가 기록 | sync 단계만 |

**t39가 건드리지 않는 것**: `ChartGrid.tsx`(새 prop이 없다 — 새 값은 `ChartCell` 안에서 fetch 응답으로 들어온다), `maColors.ts`, `my_chart/**`, DB, `.claude/settings.json`, 다른 SPEC 폴더, `backend/schemas/__init__.py`(`RsSummary`는 `backend.schemas.chart`에서 직접 가져온다), stage 계열 파일(`backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/types/stage.ts`, `frontend/src/components/StockExplorer/StockTable.tsx`).

**형제 plan의 가정과 어긋나는 점**: t40(`plan.md:61,146,164-165`)은 t39가 `ChartGrid.tsx`를 고친다고 가정하고, t41(`plan.md:76-79,110`)·t42(`plan.md:50-51,56,61-62`)는 t39가 `stage.py`·`stage_service.py`·`types/stage.ts`·`StockTable.tsx`를 고친다고 가정한다. **t39는 이 파일들을 모두 건드리지 않는다**(acceptance.md §C 허용 목록 밖). 리더는 형제 카드에 이 사실을 알리면 그 카드들의 "t39와 충돌" 대응(직렬 실행, 줄 단위 분리)이 불필요해진다.

### 1.1 실행 순서에 주는 결과

- 형제 plan 기준 실제 공유 파일은 `global.css` 하나이고 구간이 달라 충돌이 작다. `ChartCell.tsx`·`chart_service.py`·`schemas/chart.py`·`types/chart.ts`는 형제가 고치지 않는다.
- t39의 `ChartCell.tsx` 변경은 세 곳(시리즈 옵션, `.then` 안 한 덩어리와 효과 시작부 초기화, 머리글 한 줄)으로 한정해 앞으로 다른 카드가 이 파일을 건드릴 때의 충돌 면적을 줄인다. 새 논리는 `rsLineStyle.ts`와 `rs_summary.py`에 두고 `ChartCell.tsx`에는 호출만 둔다.
- 권장 순서: t41이 (c)안(차트 셀 표시)으로 바뀌면 t39가 만드는 `high_52w_price`·`rs_summary`를 읽어야 하므로 t39를 **먼저** 병합한다. 그렇지 않다면 병합 순서는 자유다. 이 순서는 사용자 결정 사항이 아니라 제안이다.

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
- RS 토글과 52주 선의 독립, 표지는 RS와 함께 → AC-RSRD-011.
- 머리글 글자와 종목·기간 전환·실패 시 비우기 → AC-RSRD-013.
- 모의 객체 방어(`setMarkers` 유무, 빈 캔들, 요약 없음, `createChart`만 내보내는 모의) → AC-RSRD-014.
- 마지막에 ego-browser로 실제 모양과 RS 숨김 시 표지 사라짐을 눈으로 확인(run 단계 DoD의 관측 항목).

### M3 — 계산 구현·정리 (Priority Medium · 되돌리기 쉬움)

- `rs_summary.py` 순수 함수 구현, `chart_service.py` 두 반환 지점 연결.
- `global.css` 두 클래스.
- 기존 시험 불변 확인(AC-RSRD-015)과 변경 허용 목록 대조(AC-RSRD-016).
- sync 단계: CHANGELOG.

## 3. 기술 접근

- **계산 위치**: 응답을 만드는 서비스가 이미 읽은 `rows`(일봉 최대 504행, 주봉 최대 200행)에서 계산한다. 추가 쿼리·DB 쓰기·새 열이 없다. `rows`는 서비스가 시간순으로 뒤집은 뒤(`chart_service.py:79,190`) 쓰므로 RS 점 목록은 `rs_line` 시리즈를 만드는 같은 루프의 값이며 이미 시간 오름차순이다.
- **점과 봉**: RS 관련 숫자(REQ-RSRD-002~004)는 `rs_line` 점 목록 `P`에서만 센다 — 1개월 기준 `P[-22]`(주봉 `P[-5]`), 52주 창은 마지막 250점(주봉 52점). RS가 null인 행은 점이 아니므로 건너뛴다. 가격(REQ-RSRD-005)은 마지막 250봉(주봉 52봉)의 `High`다. 구현은 `high_52w_price`를 위해 `High` 목록을 따로 모으고, RS는 `rs_line`에 들어가는 값만 모은다. 점이 모자라면 null(REQ-RSRD-006).
- **반올림·0 나눗셈**: `round(x, 1)`(변화율), `round(x, 3)`(비율). Python 내장 `round`는 동률을 짝수 쪽으로 처리하며 `scan.py`도 같은 함수를 쓴다. 기준점 ≤ 0(변화율), 창 최대 ≤ 0(비율)이면 null.
- **신고가 규칙(정확 비교)**: `rs_new_high_52w = P[-1] >= max(P[-250:])`. `scan.py`의 `rs[-1] >= rsmax*0.999`(260행, 0.1% 허용)와 다르다. 앱은 정확 비교를 쓴다: 앱의 `HIGH_52W`(250)와 규약을 맞추고, 시험이 경계값을 정확히 고정할 수 있으며, 허용 오차는 근거 없는 상수가 되기 때문이다. 이 값은 참고용 표시(머리글 배지·표지·API 필드)일 뿐 정렬·필터·알림에 쓰이지 않는다. 스킬 쪽 정의를 맞추는 일은 범위 밖(spec.md §4.1).
- **새 차트 호출의 위치**: `createPriceLine`·`setMarkers`는 `fetchChartData(...).then` 안에서만, 존재 여부와 빈 데이터를 확인한 뒤 호출한다. 이유는 research.md R4-R5: 기존 시험 3개(`ChartCellRsBadge/PriceBadge/Goose`)는 fetch가 영원히 대기하고, `DataFreshnessApp`·`ThemeFreshness`는 `{candles: [], volume: [], ma: {}}`로 해결되며 시리즈 모의에 `setMarkers`가 없다.
- **import 시점 방어**: `rsLineStyle.ts`와 `ChartCell.tsx`는 `lightweight-charts`에서 `createChart`(그리고 `import type`)만 가져온다. `LineStyle`·`LineType` 같은 런타임 export를 모듈 최상위에서 읽지 않는다 — 대시선은 숫자 `2`, 실선은 `0`을 상수로 쓴다. 이유: 기존 모의 세 개(`ChartCellRsBadge`·`PriceBadge`·`Goose`)는 `createChart`만 내보내 모의에 없는 export를 읽으면 예외가 나고, `ThemeFreshness`의 `LineStyle`은 `{ Solid: 0 }`뿐이라 `Dashed`가 `undefined`가 된다(모두 정적 분석 — 실행으로 확인되지 않음, AC-RSRD-014(d)·015).
- **표지 부착**: 신고가 표지는 RS 시리즈의 `setMarkers`로 붙인다(캔들·이평선 시리즈가 아님). 시리즈 `visible: false`와 함께 라이브러리가 표지를 숨기므로 RS 토글 효과는 표지를 건드리지 않는다. `lightweight-charts ^4.2.0`에는 시리즈 `setMarkers`가 있다(`frontend/package.json:20`).
- **선 모양**: 52주 선은 `lineStyle: 2`(대시선, 점선 `1`이 아님), 이름표 `52주 고가`. RS 선은 `lineWidth: 2` 유지, 색·불투명도만 바꾼다.
- **머리글 값 비우기**: 요약 값은 `ChartCell`의 상태로 두고, 조회 효과(`[stock.code, timeframe, reloadTick]`)가 다시 실행될 때 시작부에서 비운다(현재 `:158-160`은 `loading`·`error`만 초기화한다). 실패 경로(`.catch`)는 새 값을 채우지 않으므로 시작부에서 비운 값이 그대로 남아 이전 종목·기간의 값이 보이지 않는다.
- **차트 재생성**: 효과(effect)는 `[stock.code, timeframe, reloadTick]`이 바뀔 때 `chart.remove()` 후 새로 만든다(`ChartCell.tsx:303-310`). 가로선·표지는 새 차트에 새로 붙으므로 누적되지 않는다.
- **RS 색 선정**: 후보는 연두 계열(색상각 약 96도, 예 `#7be635`)이다. 색상각 사용 구간을 보면 이평선이 0·42·164·197·218·292도를 점유해 40도 이상 비는 곳이 이 근처뿐이다. 최종 값은 AC-RSRD-008 시험이 통과하는 값으로 run 단계가 정한다.

## 4. 위험

| 위험 | 대응 |
|---|---|
| `ChartCell.tsx` 병합 충돌 | 형제 plan은 이 파일을 고치지 않는다(§1). 그래도 변경 세 덩어리 한정, 새 논리는 별도 모듈 (§1.1) |
| `rsLineStyle.ts`가 import 시점에 `LineStyle`을 읽으면 기존 시험 3~4개가 import 오류로 깨짐 | REQ-RSRD-015: 숫자 리터럴만, AC-RSRD-014(d)·015로 고정 |
| `setMarkers`가 이 저장소에서 처음 쓰임 — 실제 모양 불확실 | run 단계 ego-browser 확인. 안 맞으면 표지 없이 머리글 배지(REQ-RSRD-014)만으로 후퇴할 수 있음(사용자 확인 필요) |
| 52주 창 정의가 앱의 다른 52주 정의와 다름: 주봉 DB의 `MAX52`는 **종가** 기준이고 일봉 `High52W`는 **고가** 기준 | Q4 결정 사항으로 노출. 선택에 따라 가로선 위치가 다를 수 있음 |
| 신고가 정의가 `scan.py`와 다름(정확 비교·250점 vs 0.999·260행) | 참고용 표시임을 spec §1.3 F8에 명시. 스킬 수정은 후속 |
| 기존 시험이 실제로는 깨질 수 있음(이번에 실행 못 함) | run 첫 단계에서 AC-RSRD-015로 먼저 실측하고, 깨지는 파일은 예외 행으로 추가한 뒤 SPEC 갱신(manager-spec 재위임) |
| 컨테이너가 값을 안 넘기는 배선 결함(웨이브 3·4의 `StockExplorerPbgThresholds`형) | 이 값은 prop이 아니라 `ChartCell` 안 fetch 응답으로 들어오므로 그 유형 결함의 경로가 없다. 그래도 AC-RSRD-009~014는 `ChartCell`을 실제 렌더하고 fetch 응답(`ChartResponse` 타입 리터럴)에 새 필드를 실어 효과를 단언한다(자식에 값 직접 주입 금지) |
| 이전 종목·기간의 머리글 값이 남음 | REQ-RSRD-014 두 번째 문장, AC-RSRD-013(c) |

## 5. 환경 메모

- 이 worktree에는 `frontend/node_modules`·`.venv`가 없다. run 단계는 `.venv`를 `PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"`로 가리키고, 프론트는 설치 후 실행한다.
- tsc는 `-p .`가 빈 통과이므로 `tsconfig.app.json`·`tsconfig.test.json`만 쓴다.

## 6. Decisions needed

각 결정마다 선택지·작업자 권장·권장이 성립하는 전제조건이다. 사용자 승인 전에는 spec.md의 권장안 기준 문장이 확정되지 않는다.

### Q1. RS 선 가독성 수단 — [NEEDS CLARIFICATION: Q1]

| 안 | 내용 | 영향 |
|---|---|---|
| A | 색·불투명도만 바꾼다 | 가장 작음. 선 끝 방향 판독은 여전히 눈으로만 |
| **B (권장)** | A + RS 신고가면 마지막 점에 표지 | `setMarkers` 첫 도입. 신고가 여부가 화면에 드러남 |
| C | B + RS 축 눈금 표시(`visible: true`) | 오른쪽 축이 둘이 되어 가격축과 헷갈릴 수 있고 셀 레이아웃이 달라짐 |

- 권장 B의 전제: 장부 F04의 실패 원인이 "선 끝 위치(신고가 여부)를 못 봄"이고, 색 구분만으로는 1개월 방향이 안 읽힌다는 가정이 맞을 때. 전제가 틀려 색만으로 충분하면 A.

### Q2. AI용 숫자의 위치 — [NEEDS CLARIFICATION: Q2]

| 안 | 내용 | 영향 |
|---|---|---|
| A | `/api/chart/{code}` 응답의 `rs_summary`만 | 파일 3개(서버·타입·ChartCell 최소). AI는 스크린샷만 볼 때 숫자를 못 읽음 |
| B | 셀 머리글 글자만 | 서버 변경 없음. API로 읽는 AI는 못 씀. `ChartCell.tsx` 머리글 변경 필수 |
| **C (권장)** | 둘 다 | 스크린샷을 보는 AI와 API를 읽는 AI 모두 지원. `ChartCell.tsx` 머리글이 t40·t41과 겹칠 위험 |

- 권장 C의 전제: AI가 모양은 캡처로, 숫자는 DB로 읽는 현재 방식(research.md R2)을 둘 다 대체하길 원할 때, 그리고 머리글을 고치는 다른 카드와 `ChartCell.tsx`를 같은 웨이브에 두지 않을 때(§1.1). 겹침을 최소화하려면 A.
- (갱신 2026-12-03, 사실 확인만 — 선택지·권장은 그대로) 형제 plan을 읽은 결과 t40은 `ChartCell.tsx`를 건드리지 않고(`plan.md:158`), t41은 (a)안으로 차트 셀을 건드리지 않는다(`plan.md:53-55`). 위 "겹칠 위험"은 현재 형제 plan 기준으로는 낮다(§1).

### Q3. 52주 비교 수단 — [NEEDS CLARIFICATION: Q3]

| 안 | 내용 | 영향 |
|---|---|---|
| A | 52주 가로선만 | 화면이 9개월이면 선이 화면 밖일 수 있음 |
| **B (권장)** | A + 일봉 기본 범위 252봉 | 일봉 한 칸에 담기는 봉이 25% 늘어 캔들이 가늘어짐 |
| C | A + 1년 보기 토글 버튼 | 버튼·상태 추가(범위 확대). 이 SPEC에서는 후속으로 미룸 |

- 권장 B의 전제: 가는 캔들이 허용되고(9칸 그리드), 사용자가 기본 보기에서 1년을 원할 때. 아니면 A + 기존 확대·이동으로 사용.

### Q4. 52주 창 정의 — [NEEDS CLARIFICATION: Q4]

| 안 | 내용 | 영향 |
|---|---|---|
| **A (권장)** | 일봉 최근 250봉 `High` 최댓값, 주봉 최근 52봉 `High` 최댓값 | 일봉은 앱의 `stock_meta.high52w`(`HIGH_52W`, window=250)와 같음. 주봉은 DB `MAX52`(종가 기준)와 다름 |
| B | 주봉 `MAX52`·일봉 종가 기준(종가 52주 고점) | 앱 다른 화면과 일치하나 가로선이 캔들 꼬리 위에 안 닿음 |
| C | 252봉 | 앱의 어떤 정의와도 안 맞음 |

- 권장 A의 전제: `my_chart/db/daily.py:173`의 `HIGH_52W` 정의(250봉 `High`)가 앱의 52주 고점 기준이라는 것(이번에 확인). 주봉에서 종가 기준이 필요하면 B.
- (갱신 2026-12-03, 사실 확인만) RS 신고가 창(`rs_new_high_52w`, `rs_vs_52w_max`)도 같은 250점(주봉 52점)을 쓰며 `scan.py`의 260행·0.999 허용 오차와 다르다(spec.md §1.3 F8). 신고가 정의를 `scan.py`에 맞추고 싶다면 이 Q4와 함께 정한다.

### Q5. "RS 1개월" 정의 — [NEEDS CLARIFICATION: Q5]

| 안 | 내용 | 영향 |
|---|---|---|
| **A (권장)** | 일봉 21봉 전, 주봉 4봉 전 대비 변화율 | `swing-scan/scripts/scan.py:55`의 `rs[-1]/rs[-22]`와 같은 간격. AI 기존 계산과 숫자가 일치 |
| B | 달력 30일 전 대비 | 휴장일 때문에 봉 수가 흔들림 |

- 권장 A의 전제: AI 스킬이 계속 `scan.py`의 21봉 정의를 쓸 때. 스킬이 달라지면 숫자가 어긋난다.
- (갱신 2026-12-03, 사실 확인만) "21봉"은 이 SPEC에서 RS 점 기준 `P[-22]`로 정의했다(spec.md §3 용어). RS가 null인 행이 없으면 `scan.py`와 같은 숫자이고, null 행이 있으면 `scan.py`(행 기준, 최근 64행에 null이 있으면 종목을 건너뜀)와 달라질 수 있다. 신고가 정의 차이는 Q4 메모 참고.
