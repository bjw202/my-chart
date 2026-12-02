# SPEC-RS-READABILITY-001 인수 기준

## A. 규칙

### A.1 실행 환경과 명령

이 worktree에는 `frontend/node_modules`와 `.venv`가 없다(plan 단계에서 확인). run 단계는 아래 명령 그대로 쓰되 설치·경로를 먼저 맞추고, 실제 실행한 명령과 출력은 `progress.md §E.2`에 적는다.

```bash
# 파이썬: 주 체크아웃 .venv를 가리킨다. HOME·AI_REPORT_GOOSE_HARNESS_DIR는 임시 디렉터리로 격리한 한 번의 호출로 돌린다(SPEC-TEST-HERMETIC-001, 실제 ~/.goose-harness 오염 금지).
PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"
HOME="$(mktemp -d)" AI_REPORT_GOOSE_HARNESS_DIR="$(mktemp -d)" "$PY" -m pytest tests/test_rs_summary.py -q

# 프론트 시험: --root frontend (저장소 루트에서 돌리면 .claude/worktrees 시험까지 모아 거짓 실패)
./frontend/node_modules/.bin/vitest run --root frontend ChartCellRsReadability rsLineStyle
# 같은 효과의 저장소 규약 형태: npm --prefix frontend run test -- <패턴>

# 타입 검사: 반드시 구성 파일을 지정한다(-p . 는 files: [] 라 빈 통과). 기준선(main eb55199, t37 마감 기준) 오류 0건.
cd frontend && ./node_modules/.bin/tsc --noEmit -p tsconfig.app.json && ./node_modules/.bin/tsc --noEmit -p tsconfig.test.json
```

증거 파일은 `.moai/state/verify/<session>/`에 둔다(`/tmp` 금지). 출력이 50줄·2KB를 넘으면 파일로 보내고 종료 코드와 마지막 줄만 인용한다.

### A.2 표기

- `[대조]`: 되돌렸을 때 RED가 되는 것을 직접 관측해 증명한다. 각 AC에 "되돌림" 한 줄(고칠 코드 한 곳)과 RED가 되는 시험 이름을 적는다.
- `[불변]`: 변경이 없어야 하는 것(기존 시험·범위). 되돌림 대상이 없다.
- `[관측]`: 사람이 화면에서 확인한다(ego-browser, 스크린샷을 증거로).
- 기대값은 **손으로 계산한 리터럴**이다. 시험 안에서 구현과 같은 식으로 기대값을 만들지 않는다(교훈 #9). 계산 과정은 해당 AC에 함께 적는다.
- **RS 점·봉 단위**(spec.md §3 용어): RS 숫자의 "n점 앞"은 null 행을 건너뛴 `rs_line` 점 목록 안의 칸 수다. 가격 숫자의 "n봉"은 `candles`의 칸 수다.
- 컨테이너 배선: 화면 AC는 `ChartCell`을 실제로 렌더하고 `fetchChartData` 모의가 새 필드(`rs_summary`)를 실은 응답으로 해결되게 한 뒤 효과를 단언한다. 자식에 값을 직접 넘기는 시험은 이 규칙을 충족하지 않는다. 새 값은 prop이 아니라 이 fetch 응답으로 들어오므로 `ChartGrid.tsx`를 거치는 prop 경로는 없다.
- **페이로드 타입**: AC-RSRD-009~014의 응답 리터럴은 `ChartResponse`(`frontend/src/types/chart.ts`) 타입을 붙여 쓴다(`const payload: ChartResponse = { timeframe, candles, volume, ma, rs_line, rs_summary }`). 필수 필드를 채우고 `as unknown as ChartResponse` 형변환은 쓰지 않는다. 그러면 `rs_summary` 필드 이름이 `types/chart.ts`와 어긋날 때 `tsconfig.test.json` 검사(AC-RSRD-015(3))가 실패한다. 서버 키 집합(AC-RSRD-007)과 프런트 `RsSummary` 네 필드는 같은 철자여야 한다(REQ-RSRD-008). `rs_summary`를 일부러 빼거나 null로 두는 경우(AC-RSRD-014(b)(c))를 위해 프런트 타입은 `rs_summary?: RsSummary | null`이다.

### A.3 확정된 결정과 AC 연결 (2026-12-03 리더 확정, 근거=작업자 권장안)

| Q | 확정 | 이 결정을 증명하는 AC |
|---|---|---|
| Q1 | B — RS 선 색·불투명도 + RS 신고가 표지 (RS 축 눈금 없음) | AC-RSRD-008, 010, 011 |
| Q2 | C — 서버 `rs_summary` + 셀 머리글 글자 | AC-RSRD-001~007, 013 |
| Q3 | B — 52주 고점 가로선 + 일봉 기본 252봉 (1년 토글 없음) | AC-RSRD-009, 011, 012 |
| Q4 | A — 일봉 250봉 `High`, 주봉 52봉 `High` | AC-RSRD-003~006 |
| Q5 | A — 일봉 21점·주봉 4점 앞 대비(`P[-22]`·`P[-5]`) | AC-RSRD-001, 005 |
| 규칙 | 머리글 글자 형식(양수 `+5.6%`·음수 `-3.2%`·0은 `0.0%`·null은 글자 없음) | AC-RSRD-013(a)(b) |
| 규칙 | 늦게 도착한 응답은 요청 키가 최근 요청 키와 같을 때만 반영 | AC-RSRD-013(e)(f) |
| 규칙 | 차트 재생성 뒤에도 RS 숨김 유지 | AC-RSRD-011(c) |

채택하지 않은 안(RS 축 눈금, 1년 토글, 종가 기준 창, 달력 30일 기준)에 대한 AC는 없다. 만들지 않는 것은 spec.md §4.3이 가리키며, AC-RSRD-016이 범위 밖 변경이 없음을 확인한다.

## B. 시나리오

### 서버 (`tests/test_rs_summary.py`, 임시 인메모리 DB)

**AC-RSRD-001 [대조]** (REQ-RSRD-002, 006)
- Given 일봉 DB 네 가지: (a) 300행, `RS_Line = 100 + i`(i=0..299). (b) 같은 300행인데 290~295번 행의 `RS_Line`이 NULL(RS 점 294개). (c) RS 점이 정확히 21개인 DB(21행, `100 + i`)와 22개인 DB(22행, `100 + i`). (d) 22행인데 0번 행 `RS_Line = 0.0`, 나머지 `100 + i`.
- When 각각 `get_chart_data`로 응답을 만든다.
- Then (a) `rs_summary.rs_line_change_1m_pct == 5.6`(마지막 399, 21점 앞 378: 399÷378−1 = 5.555…%→5.6). (b) `== 7.3`(점 목록의 마지막 399, 21점 앞은 272번 행의 372: 399÷372−1 = 7.258…%→7.3. 봉 21개 앞(278번 행, 378)으로 세면 5.6이 나오므로 구분된다). (c) 21점 DB는 `None`, 22점 DB는 `21.0`(121÷100−1). (d) `None`(기준점 값 0.0, 0으로 나누지 않음).
- 되돌림: (a) 간격을 21→22로 바꾼다(→ 5.8). RED 시험: `test_change_1m_daily`. (b) 점 목록 대신 `candles` 봉 인덱스로 21봉 앞 RS를 읽는다(→ 5.6). RED 시험: `test_change_1m_counts_points_not_bars`. (c) 최소 점 수 22를 1로 바꾼다(→ 21점 DB에서 `None` 대신 예외). (d) `기준점 <= 0` 검사를 지운다(→ `ZeroDivisionError`). RED 시험: `test_change_1m_null_boundaries`.

**AC-RSRD-002 [대조]** (REQ-RSRD-003)
- Given 일봉 300행에서 RS가 100번째 행에서 80.0(최댓값)이고 마지막 행도 80.0(같은 값), 나머지는 80.0 미만.
- When 응답을 만든다.
- Then `rs_new_high_52w is True`.
- 되돌림: 비교 `>=`를 `>`로 바꾼다. RED 시험: `test_new_high_tie_counts`.

**AC-RSRD-003 [대조]** (REQ-RSRD-003, 004, 006)
- Given (a) 마지막 RS 90.0, 창 안 최댓값 100.0인 300행, (b) RS 점이 249개뿐인 DB, (c) RS 점이 정확히 250개인 DB: 0번 행 `RS_Line = 400.0`, 1~248번 행 `RS_Line = 100.0 + i`(i=1..248, 따라서 248번 행은 348.0), 249번 행 `RS_Line = 300.0`, (d) RS 점 250개가 모두 0.0인 DB.
- When 각각 응답을 만든다.
- Then (a) `rs_new_high_52w is False`이고 `rs_vs_52w_max == 0.9`(90.0÷100.0). (b) `rs_new_high_52w is None`·`rs_vs_52w_max is None`(0·false 아님). (c) `rs_new_high_52w is False`이고 `rs_vs_52w_max == 0.75`(손계산: 점 250개 전부가 창 안, 최댓값은 0번 행의 400.0, 마지막 300.0, 300.0÷400.0 = 0.75). 0번 행이 창 안 첫 칸이라는 경계를 이 값이 고정한다. (d) `rs_vs_52w_max is None`(창 최대 0.0, 0으로 나누지 않음).
- 되돌림: 최소 점수 검사 250을 1로 바꾼다(→ (b)가 bool로 나옴). 또는 `rs_vs_52w_max`의 나눗셈을 뒤집는다(→ (a) 1.111). 또는 창 길이 250을 249로 바꾼다(→ (c)에서 0번 행이 창 밖이 되어 최댓값이 348.0, `rs_vs_52w_max == 0.862`). 또는 `창 최대 <= 0` 검사를 지운다(→ (d)에서 `ZeroDivisionError`). RED 시험: `test_new_high_false_and_null_when_short`, `test_vs_max_ratio`, `test_vs_max_window_edge_250`, `test_vs_max_null_when_max_not_positive`.

**AC-RSRD-004 [대조]** (REQ-RSRD-005, 006)
- Given (a) 일봉 300행(번호 0~299, 최근 250봉 창은 50~299번). **49번 행**의 `High`=999.0(창 바깥), **50번 행**의 `High`=500.0(창 안 첫 행), 나머지는 500.0 미만. (b) 일봉 249행 DB와 250행 DB(250행 DB는 0번 행 `High`=500.0, 나머지 500.0 미만).
- When 응답을 만든다.
- Then (a) `high_52w_price == 500.0`. (b) 249행은 `high_52w_price is None`, 250행은 `== 500.0`.
- 되돌림: (a) 창 250을 300으로 바꾼다(→ 999.0). RED 시험: `test_high_52w_excludes_outside_window`. (b) 최소 봉 수 250을 1로 바꾼다(→ 249행에서 값이 채워짐). RED 시험: `test_high_52w_null_below_250_bars`.

**AC-RSRD-005 [대조]** (REQ-RSRD-002, 003, 004, 005, 006 — 주봉)
- Given (a) 주봉 60행, `RS_Line = 1.00 + 0.01*i`, 7번 행(최근 52행 창 바깥)의 `High`=9999.0, 8번 행 이후 `High` 최대 160.0. (b) 주봉 경계 DB 넷: RS 점 4개 DB와 5개 DB(`1.00 + 0.01*i`), 52행 DB와 51행 DB. 52행 DB는 `RS_Line`이 0번 행 2.00, 1~51번 행 `1.00 + 0.01*i`이고 `High = 100.0 + i`(i=0..51). 51행 DB는 같은 모양에서 51번 행이 없다(0~50번).
- When `get_weekly_chart_data`로 응답을 만든다.
- Then (a) `rs_line_change_1m_pct == 2.6`(1.59÷1.55−1 = 2.58…%), `rs_new_high_52w is True`, `high_52w_price == 160.0`. (b) 4점 DB는 `rs_line_change_1m_pct is None`, 5점 DB는 `4.0`(1.04÷1.00−1). 51행 DB는 `rs_new_high_52w is None`·`rs_vs_52w_max is None`·`high_52w_price is None`. 52행 DB는 `rs_new_high_52w is False`, `rs_vs_52w_max == 0.755`, `high_52w_price == 151.0`(손계산: 마지막 RS = 1.00+0.01×51 = 1.51, 창 안 최대 RS = 0번 행 2.00, 1.51÷2.00 = 0.755. 창 안 최대 High = 51번 행 100.0+51 = 151.0).
- 되돌림: (a) 주봉 1개월 간격 4를 5로 바꾼다(→ 3.2). RED 시험: `test_weekly_windows`. (b) 주봉 최소 점 수 5를 일봉 값 22로 바꾼다(→ 5점 DB에서 `None`). 또는 주봉 창 52를 51로 바꾼다(→ 52행 DB에서 0번 행이 창 밖, 최대 RS 1.51이 되어 `rs_new_high_52w is True`, `rs_vs_52w_max == 1.0`, `high_52w_price == 151.0`은 그대로). RED 시험: `test_weekly_boundaries`.

**AC-RSRD-006 [불변+대조]** (REQ-RSRD-005, 006, 007)
- Given RS_Line 열이 없는 구버전 일봉 DB(세 번째 폴백)와 RS_Line 열이 없는 주봉 DB — 각각 (a) 봉 수가 창에 못 미치는 짧은 DB(일봉 30행, 주봉 10행), (b) 봉 수가 충분한 DB(일봉 300행에 최대 `High` 700.0, 주봉 60행에 최근 52행 안 최대 `High` 160.0).
- When 응답을 만든다.
- Then `rs_line == []`이고(기존 동작), `rs_summary`는 객체이며(`None` 아님) RS 세 필드(`rs_line_change_1m_pct`, `rs_new_high_52w`, `rs_vs_52w_max`)는 모두 None. `high_52w_price`는 (a)에서 None, (b)에서 각각 700.0·160.0. 응답은 예외 없이 만들어지며 `candles`·`ma` 길이는 기존과 같다.
- 되돌림: `rs_summary.py`의 RS 세 필드 기본값을 `None`에서 `0.0`/`False`/`0.0`으로 바꾼다(→ 구버전 DB에서 0·false가 나와 RED). RED 시험: `test_legacy_db_rs_summary_null`.

**AC-RSRD-007 [대조]** (REQ-RSRD-001, 007, 008)
- Given `/api/chart/{code}` 라우터를 임시 DB 모의와 `TestClient`로 호출한다. 방식은 `tests/test_api.py`의 `client` 픽스처(`:53-56`, `scope="module"`, `_make_test_app()`)를 따른다. 새 파일은 같은 모양의 픽스처를 복제하고 `test_api.py`는 건드리지 않는다.
- When 일봉·주봉을 각각 요청한다.
- Then JSON에 `rs_summary`가 있고 키 집합이 정확히 `{rs_line_change_1m_pct, rs_new_high_52w, rs_vs_52w_max, high_52w_price}`이며(`rs_1m`·`rs_12m` 없음), 기존 키 `timeframe, candles, volume, ma, rs_line`이 그대로 있다.
- 되돌림: 응답 모델에서 `rs_summary` 필드를 지운다(라우터 `response_model`이 걸러냄). RED 시험: `test_route_includes_rs_summary_keys`.

### 화면 (`ChartCellRsReadability.test.tsx`, `rsLineStyle.test.ts`)

시험은 `lightweight-charts`를 `ChartCellRsBadge.test.tsx`와 같은 방식으로 모의하되 시리즈 객체에 `setData`, `applyOptions`, `createPriceLine`, `setMarkers`를 `vi.fn()`으로 두어 호출을 기록한다. 이때 RS 시리즈는 `priceScaleId: 'rs-line'`으로 만든 시리즈로 구분한다. `api/chart`는 새 필드를 실은 `ChartResponse` 타입 페이로드로 해결한다(§A.2).

**AC-RSRD-008 [대조]** (REQ-RSRD-009)
- Given RS 선 스타일 상수 모듈과 `maColors.ts`의 일봉·주봉 색, 양봉 `#ef5350`·음봉 `#1565ef`, 배경 `#1a1a2e`.
- When `ChartCellMaColors.test.ts`와 같은 WCAG 대비·색상각 함수로 계산한다. **불투명도는 다음 한 규칙으로 읽는다**: 색 문자열이 `rgba(r, g, b, a)`이면 `a`, 알파 없는 `#rrggbb`이면 `1.0`. 시험은 이 읽기 함수를 따로 두고 입력 두 개(`rgba(108, 92, 231, 0.5)` → 0.5, `#7be635` → 1.0)로 함수 자체도 단언한다.
- Then 배경 대비 ≥ 4.5, 위 규칙으로 읽은 불투명도 ≥ 0.9, 일봉·주봉 모든 이평선 및 양·음봉 색과의 색상각 차이 ≥ 40도, 선 굵기 상수 `lineWidth === 2`.
- 되돌림: RS 색을 이전 값 `rgba(108, 92, 231, 0.5)`(`#6c5ce7`, 불투명도 0.5)로 되돌린다. RED 시험: `RS 선 색 대비·불투명도·색상각`. (굵기는 `lineWidth` 상수를 1로 바꾸면 같은 시험 `RS 선 굵기 2 유지`가 RED.)

**AC-RSRD-009 [대조]** (REQ-RSRD-011)
- Given `ChartCell`을 렌더, `fetchChartData`가 `high_52w_price: 123456`을 실은 `ChartResponse`(캔들 300개)로 해결.
- When 렌더가 안정되길 기다린다(`waitFor`).
- Then 캔들 시리즈의 `createPriceLine`이 한 번 호출되고 인자 `price === 123456`, `lineStyle === 2`(대시선), `title === '52주 고가'`다. `high_52w_price: null`이면 호출 0회.
- 되돌림: `.then` 안의 `createPriceLine` 호출을 지운다. RED 시험: `draws 52w price line from payload`. (선 모양은 `lineStyle` 값을 1로 바꾸면 같은 시험이 RED.)

**AC-RSRD-010 [대조]** (REQ-RSRD-010)
- Given 위와 같은 렌더, `rs_new_high_52w: true`와 마지막 RS 점이 `2026-12-01`인 `rs_line`.
- When 안정되길 기다린다.
- Then RS 시리즈의 `setMarkers`가 비어 있지 않은 배열(길이 1, `time === '2026-12-01'`)로 한 번 호출된다. `false`·`null`이면 비어 있지 않은 배열 호출 0회.
- 되돌림: 조건 `rs_new_high_52w`를 반전(`!`)한다. RED 시험: `marks RS new high only when true`.

**AC-RSRD-011 [대조]** (REQ-RSRD-013)
- Given AC-RSRD-009와 같은 렌더(52주 선 있음)에 `rs_new_high_52w: true`와 `rs_line`(마지막 점 `2026-12-01`)을 더한 응답.
- When (a)(b) `chart-cell-rs-line-btn`을 눌러 RS를 숨기고, 다시 눌러 켠다. (c) 다른 렌더에서 RS를 숨긴 채 `timeframe` prop을 `daily`→`weekly`로 `rerender`하고 두 번째 조회(응답은 같은 모양)가 해결되길 기다린다.
- Then (a) RS 시리즈에 `applyOptions({ visible: false })`가 호출되고, 52주 선은 제거되지 않는다(`removePriceLine` 0회, `createPriceLine` 누적 1회). (b) 신고가 표지는 RS 시리즈에만 붙어 있다: RS 시리즈의 비어 있지 않은 `setMarkers` 호출이 토글 전·중·후 합쳐 정확히 1회이고(토글이 표지를 지우거나 다시 만들지 않는다), 캔들·이평선 시리즈의 `setMarkers`는 0회다. 따라서 표지는 RS 시리즈의 `visible`과 함께 숨고 돌아온다(라이브러리 동작, 화면 확인은 AC-RSRD-016(4)). (c) 두 번째 차트에서 만들어진 RS 시리즈(`priceScaleId: 'rs-line'`)가 `visible: false`로 만들어지거나 만든 직후 `applyOptions({ visible: false })`를 받는다(숨긴 상태가 새 RS 선에 다시 적용됨). RS를 켠 채 전환한 대조 렌더에서는 `visible: false`가 없다. 또한 RS를 숨긴 채 전환해 새 응답이 `rs_new_high_52w: true`이면, RS를 다시 켠 뒤 새 RS 시리즈에 비어 있지 않은 `setMarkers` 호출이 정확히 1회 있다(표지 부착은 RS 표시 여부와 무관, REQ-RSRD-010).
- 되돌림: (a) RS 토글 효과에서 52주 선 제거를 함께 호출하게 만든다. RED 시험: `RS toggle leaves 52w line`. (b) 표지 호출을 캔들 시리즈의 `setMarkers`로 옮긴다(→ RS 시리즈 0회, 캔들 시리즈 1회). RED 시험: `new-high marker lives on the RS series`. (c) RS 시리즈 옵션이 `showRsLineRef`를 읽는 부분을 지운다(→ 새 RS 시리즈에 `visible: false`가 없다). RED 시험: `RS hidden state survives chart re-creation`.

**AC-RSRD-012 [대조]** (REQ-RSRD-012)
- Given 일봉 캔들 300개(날짜 순번 0~299)와 주봉 캔들 300개로 각각 렌더.
- When 안정되길 기다린다.
- Then 일봉: `timeScale().setVisibleRange`의 `from`이 `candles[48].time`(300−252)이고 `to`가 마지막 시간. 주봉: `from`이 `candles[100].time`(300−200).
- 되돌림: 일봉 범위 252를 200으로 되돌린다(→ `candles[100]`). RED 시험: `daily visible range is 252 bars`.

**AC-RSRD-013 [대조]** (REQ-RSRD-014)
- Given 렌더. 응답 `rs_summary`를 바꿔 가며 쓴다.
- When (a) `rs_line_change_1m_pct`가 `5.6`·`-3.2`·`0.0`인 응답 세 가지를 각각 렌더하고 안정되길 기다린다. (b) 값이 `null`인 응답. (c) 그 뒤 `timeframe` prop을 `daily`→`weekly`로 `rerender`하고 두 번째 `fetchChartData` 모의는 영원히 대기(`new Promise(() => {})`)하게 한다(종목 `stock.code`를 바꿔 `rerender`해도 같다). (d) 두 번째 조회를 거절(reject)로 해결한다. (e) 첫 조회를 직접 해결할 수 있는 지연 약속으로 두고 `timeframe`을 `daily`→`weekly`로 바꾼 뒤, 두 번째 조회(`rs_line_change_1m_pct: 5.6`, `high_52w_price: 200`)를 먼저 해결하고 그 다음 첫 조회(`rs_line_change_1m_pct: -3.2`, `high_52w_price: 300`)를 해결한다. (f) (e)에서 첫 조회를 해결한 뒤 화면 상태를 본다.
- Then (a) `data-testid="chart-cell-rs-change"` 글자가 각각 `RS1M +5.6%`, `RS1M -3.2%`, `RS1M 0.0%`(0에는 부호가 없고 `+0.0%`가 아니다). `rs_new_high_52w: true`이면 `chart-cell-rs-newhigh` 배지에 `RS신고가`. (b) 값이 null이면 두 요소 모두 없다(`queryByTestId`가 null, "0"도 없음). (c) 전환 직후(새 응답 전)에 두 요소가 모두 없다(이전 `RS1M +5.6%`가 남지 않는다). (d) 조회가 실패한 뒤에도 두 요소가 없다. (e) 늦게 온 첫 응답 뒤에도 글자는 `RS1M +5.6%` 그대로(`-3.2%`로 덮이지 않음). (f) 늦게 온 응답은 52주 선·표지·보이는 범위·오류 문구 어느 것도 바꾸지 않는다: `createPriceLine` 호출의 `price`는 200만 있고 300은 없으며, `.chart-cell-error`가 없다.
- 되돌림: (a) 글자 만들기 함수의 부호 조건을 `value > 0`에서 `value >= 0`으로 바꾼다(→ 0이 `+0.0%`). RED 시험: `header RS1M format signs`. (b) 머리글 글자의 null 검사를 `value ?? 0` 대체로 바꿔 null을 `+0.0%`로 그린다. RED 시험: `header shows RS1M text; null renders nothing`. (c)(d) 조회 효과 시작부의 요약 초기화 한 줄을 지운다(→ 전환 직후·실패 후에도 이전 값이 남는다). RED 시험: `header clears RS text on switch and failed refetch`. (e)(f) `.then` 맨 앞의 "내 키 ≠ 최근 요청 키면 return" 한 줄을 지운다(→ 늦게 온 응답이 `-3.2%`·300을 적용). RED 시험: `discards late response for superseded request key`.

**AC-RSRD-014 [대조]** (REQ-RSRD-015)
- Given (a)(b)(c) 시리즈 모의에 `setMarkers`가 없고, `ChartResponse` 타입 응답이 (a) `{timeframe: 'daily', candles: [], volume: [], ma: {}, rs_line: [], rs_summary: {rs_new_high_52w: true, high_52w_price: 100, …}}`, (b) `rs_summary` 없음, (c) `rs_summary: null`. (d) `rsLineStyle.test.ts`에서 `vi.mock('lightweight-charts', () => ({}))`(내보내는 export 없음, 모의에 없는 export를 읽으면 예외)인 상태.
- When (a)(b)(c) 각각 렌더한다. (d) `await import('../rsLineStyle')`를 한다.
- Then (a)(b)(c) 오류 문구(`.chart-cell-error` 등 기존 오류 표시)가 없고 예외가 올라오지 않는다. (d) import가 성공하고 대시선 상수가 숫자 `2`다(라이브러리 런타임 export 참조 없음).
- 되돌림: (a)~(c) `typeof series.setMarkers === 'function'` 방어를 제거한다(→ `.then` 안 예외가 `.catch`로 가 오류 문구가 뜸). RED 시험: `tolerates missing setMarkers and empty payload`. (d) `rsLineStyle.ts` 최상위에서 `LineStyle`을 import해 `LineStyle.Dashed`를 읽는다(→ 모의에 없는 export 예외로 import 실패). RED 시험: `rsLineStyle imports without lightweight-charts runtime exports`.

### 회귀·범위

**AC-RSRD-015 [불변]** (REQ-RSRD-007, 015)
- Given 변경 후 트리.
- When 아래를 실행한다. (1) 기존 시험 `./frontend/node_modules/.bin/vitest run --root frontend ChartCellRsBadge ChartCellPriceBadge ChartCellGoose DataFreshnessApp ThemeFreshness ChartCellMaColors BreadthChart ChartGrid M7.static-scan`, (2) `tests/test_chart_service.py tests/test_rs_line.py tests/test_api.py tests/test_consumer_dates.py`를 위 격리 한 번의 호출로, (3) tsc app·test(위 §A.1 명령 그대로, 오류 0건).
- Then 기존 시험은 **수정 없이** 전부 통과, tsc 두 구성 모두 오류 0건. (1)의 `ChartCellRsBadge`·`ChartCellPriceBadge`·`ChartCellGoose`(모의가 `createChart`만 내보냄)와 `ThemeFreshness`(`LineStyle: { Solid: 0 }`뿐)·`DataFreshnessApp`의 통과가 REQ-RSRD-015의 import 시점 방어를 실측으로 확인한다. 깨지는 기존 시험이 나오면 그것은 §C의 예외 행으로 올리고 SPEC을 갱신한다(조용히 기존 시험을 고치지 않는다).
- 되돌림: 없음(회귀 확인). 단 이 AC의 근거 분석은 아직 실행으로 확인되지 않았다(§D의 한계).

**AC-RSRD-016 [불변+관측]** (REQ-RSRD-016, 범위)
- Given 변경이 끝난 브랜치.
- When (1) `git diff --name-only main...HEAD`를 §C 표와 대조, (2) `git diff --stat main...HEAD -- my_chart .claude/settings.json frontend/src/components/ChartGrid/ChartGrid.tsx frontend/src/components/ChartGrid/maColors.ts frontend/src/components/StockExplorer/StockTable.tsx backend/schemas/__init__.py backend/schemas/stage.py backend/services/stage_service.py frontend/src/types/stage.ts`, (3) `ChartCellRsReadability` 시험이 `createChart` 호출이 셀당 1회이고 RS 시리즈가 같은 차트 객체의 `priceScaleId: 'rs-line'` 시리즈임을 단언, (4) ego-browser로 일봉·주봉 셀 스크린샷과 RS 버튼을 눌러 숨긴 스크린샷(RS를 숨긴 채 기간을 바꾼 스크린샷 포함), (5) 공유 파일 추가만 규칙: `git diff --numstat main...HEAD -- frontend/src/styles/global.css CHANGELOG.md`와 `git diff -U0 main...HEAD -- frontend/src/styles/global.css`.
- Then (1) 변경 파일이 §C의 허용 행에 모두 있고 그 밖 파일 0개, (2) 출력 비어 있음, (3) 통과, (4) RS 선이 가격 차트 위에 겹쳐 있고 별도 패널이 없으며 52주 가로선·머리글 글자가 기본 화면에서 보임. RS를 숨기면 RS 선과 신고가 표지(신고가인 종목일 때)가 함께 사라지고 52주 가로선은 남음. RS를 숨긴 채 기간을 바꿔도 새 RS 선이 숨은 채로 있음(스크린샷 경로를 `progress.md`에 기록), (5) `global.css`는 numstat 삭제 열이 `0`이고 `-U0` 출력에 `@@` 머리가 정확히 하나이며 그 머리의 옛 줄 수가 `0`(순수 삽입), 옛 시작 줄이 기준 파일의 마지막 줄 번호(eb55199에서 2958, 다른 카드의 끝 묶음이 먼저 병합됐다면 그 병합 뒤 줄 수)와 같다. 추가된 첫 줄은 `/* SPEC-RS-READABILITY-001 */`이고 추가된 모든 선택자는 `.chart-cell-rs-summary`로 시작한다. `CHANGELOG.md`는 run 단계에서 diff 0이고, sync 단계에서는 삭제 열이 `0`이며 추가가 `## [Unreleased]` 블록 안에만 있다. 병합에서 다른 카드의 추가와 같은 위치가 겹쳐 충돌하면 양쪽 묶음을 모두 남기는 것이 정답이다.
- 되돌림: (3)에 한해 RS 시리즈를 두 번째 `createChart`로 옮기면 RED. RED 시험: `RS stays an overlay on the same chart`. (5)는 `global.css`의 기존 `.chart-cell-rs` 규칙 한 줄을 고치면 삭제 열이 `1`이 되어 RED(수동 확인).

## C. 변경 허용 목록

run 단계의 모든 변경 파일은 아래 행에 있어야 한다. 이 목록 밖의 파일 변경은 AC-RSRD-016 실패다.

| # | 파일 | 구분 | 변경 한 줄 |
|---|---|---|---|
| 1 | `backend/schemas/chart.py` | 수정 | `RsSummary` 모델과 `ChartResponse.rs_summary` 추가 |
| 2 | `backend/services/rs_summary.py` | 신규 | RS 요약·52주 고점 순수 계산. `tests/test_consumer_dates.py`가 `backend/services/`에서 찾는 `MAX(Date)`·`DISTINCT Date`·`GROUP BY Date` 관용구를 쓰지 않는다 |
| 3 | `backend/services/chart_service.py` | 수정 | 두 반환 지점에서 요약 계산 호출 |
| 4 | `frontend/src/types/chart.ts` | 수정 | `RsSummary`와 `ChartResponse.rs_summary?: RsSummary \| null` |
| 5 | `frontend/src/components/ChartGrid/rsLineStyle.ts` | 신규 | RS 선 색·굵기 상수, 표지·52주 선 옵션, 머리글 글자 만들기(숫자 리터럴만, `lightweight-charts` 런타임 export 참조 금지) |
| 6 | `frontend/src/components/ChartGrid/ChartCell.tsx` | 수정 | RS 시리즈 옵션과 숨김 상태 재적용, `.then` 안 요약 적용·`visibleBars`와 요청 키 방어, 효과 시작부 요약 초기화·요청 키 기록, 머리글 글자 |
| 7 | `frontend/src/styles/global.css` | 수정 — **파일 끝에 추가만, 기존 줄 변경 0** | `/* SPEC-RS-READABILITY-001 */` 묶음의 `.chart-cell-rs-summary-change`, `.chart-cell-rs-summary-newhigh` |
| 8 | `tests/test_rs_summary.py` | 신규 | AC-RSRD-001~007 |
| 9 | `frontend/src/components/ChartGrid/__tests__/ChartCellRsReadability.test.tsx` | 신규 | AC-RSRD-009~014(a~c), 016(3) |
| 10 | `frontend/src/components/ChartGrid/__tests__/rsLineStyle.test.ts` | 신규 | AC-RSRD-008, 014(d) |
| 11 | `CHANGELOG.md` | 수정 — **`[Unreleased]` 블록 끝에 추가만, 기존 줄 변경 0** | sync 단계(manager-docs)가 기록. run 단계는 건드리지 않음 |
| 12 | `.moai/specs/SPEC-RS-READABILITY-001/**` | SPEC 산출물 | spec/plan/acceptance/research/progress |

허용 목록 밖(수정 금지): `backend/schemas/__init__.py`(`RsSummary`는 `backend.schemas.chart`에서 직접 가져온다), `ChartGrid.tsx`, `StockTable.tsx`, `maColors.ts`, stage 계열 파일(`backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/types/stage.ts`). 웨이브 A의 형제 카드 t40·t41은 t39와 같은 시기에 다른 워크트리에서 run한다. 형제 카드 plan 중 일부는 t39가 stage 파일과 `ChartGrid.tsx`를 고친다고 가정했지만 그 가정은 틀렸다(plan.md §1.1). t40은 `ChartCell.tsx`를 고치지 않는다(t40 plan의 수정 금지 파일 목록).

**예외 행(기존 시험 파일 중 바꿔야 하는 것)**: 지금까지 **0건 확정**이다. 아래는 plan 단계 정적 분석 결과이며 실행으로 확인되지 않았다(AC-RSRD-015가 확정한다).

| 기존 시험 | 새 코드가 닿는가 | 판단 근거(research.md R5, R8) |
|---|---|---|
| `ChartCellRsBadge.test.tsx`, `ChartCellPriceBadge.test.tsx`, `ChartCellGoose.test.tsx` | `.then`에는 안 들어옴 — **import 시점에는 닿음(조건부)** | `fetchChartData`가 영원히 대기해 `.then`에 안 들어옴. 시리즈 모의 `{setData, applyOptions}`는 새 시리즈 옵션(색·굵기)을 그냥 받음. `getByText(/RS등급 76/)`은 새 머리글 글자 없이도·있어도 한 요소에만 맞음. **다만** 세 파일의 `lightweight-charts` 모의는 `createChart`만 내보낸다(`ChartCellRsBadge.test.tsx:8-18` 등): `rsLineStyle.ts`·`ChartCell.tsx`가 import 시점에 `LineStyle` 같은 export를 읽으면 import에서 깨진다. REQ-RSRD-015 (숫자 리터럴만)와 AC-RSRD-014(d)·015(1)가 막는다 |
| `rsLineStyle.ts` (신규)의 import | 닿음 | 이 모듈은 `lightweight-charts`의 런타임 export를 가져오지 않는다(REQ-RSRD-015). `import type`만 허용. `ThemeFreshness.test.tsx:59`의 `LineStyle: { Solid: 0 }`(`Dashed`·`Dotted` 없음)에서도 `.then` 안에서 `LineStyle.Dashed`를 읽지 않으므로 값이 `undefined`가 되지 않는다 |
| `DataFreshnessApp.test.tsx`, `ThemeFreshness.test.tsx` | 들어옴 | `.then`이 `{candles: [], volume: [], ma: {}}`로 실행되고 시리즈 모의에 `setMarkers`가 없음. `rs_summary` 부재·빈 캔들·`setMarkers` 부재를 방어하므로 통과해야 함(AC-RSRD-014가 같은 조건을 새 시험으로 고정). `DataFreshnessApp`의 모의는 `LineStyle` 전체를 갖는다(`:85`) |
| `ChartCellMaColors.test.ts` | 아니오 | `maColors.ts`를 수정하지 않음. RS 색은 별도 모듈 |
| `BreadthChart.test.tsx`, `AppContent.test.tsx` | 아니오 | 다른 컴포넌트. `AppContent.test.tsx`는 `lightweight-charts`를 `vi.mock`하지 않는다(문자열은 `:55` 주석에만 있음). `ChartGrid`를 `:21`에서 통째로 모의 |
| `ChartGrid.test/perf/integration.test.tsx` | 아니오 | `../ChartCell`을 통째로 모의 |
| `rsMetrics.test.ts`, `StockBubbleChart.test.tsx` | 아니오 | 소스를 읽지만 대상은 `stage_classifier.py`, `types/bubble.ts` 등으로 `ChartCell.tsx`·`types/chart.ts`가 아님 |
| `frontend/src/components/SectorAnalysis/__tests__/M7.static-scan.test.ts` | 아니오(안전) | `import.meta.glob`으로 테스트가 아닌 프론트 소스 전체를 읽어 `min:\s*75\|max:\s*125`·`crossTabParams`·`history.back` 같은 정규식을 센다. 계획한 새 코드(`rsLineStyle.ts`, `ChartCell.tsx` 변경)는 이 문자열을 쓰지 않는다. AC-RSRD-015(1)에 포함 |
| `tests/test_chart_service.py`, `tests/test_rs_line.py` | 아니오(필드 추가만) | `ChartResponse(...)`를 `rs_line`만으로 구성(`test_rs_line.py:315-321`) → `rs_summary` 기본값 null이면 통과. 구버전 DB 시험(`rs_line == []`)은 그대로 통과해야 함 |
| `tests/test_consumer_dates.py` | 아니오(안전) | `backend/services/`·`backend/routers/`·`my_chart/analysis/`에서 `MAX(Date)\|DISTINCT Date\|GROUP BY Date` 관용구를 정적 검사한다. `rs_summary.py`는 날짜 질의를 하지 않고 이미 읽은 행만 쓰므로 이 관용구가 없다. AC-RSRD-015(2)에 포함 |
| `tests/test_api.py` 차트 절(`:210-245`) | 아니오 | 키 존재만 확인(`candles`, `volume`, `ma`, 404) — 추가 필드는 안전 |
| `backend/tests/test_price_badges_api.py` (`PBG_STRIP_KEYS`, `:46`) | **아니오 — 키 줄 불필요** | 이 시험이 기준선과 비교하는 요청은 `/api/stage/overview?market=all\|kospi\|kosdaq` 세 건뿐이다(`scripts/spec_checks/capture_price_badges_baseline.py:48`). 차트 응답(`/api/chart`)을 요청하지 않으므로 `rs_summary`를 `PBG_STRIP_KEYS`에 더할 필요가 없다. 증거 명령과 출력 원문은 research.md R8 |
| `backend/tests/test_value_leaders_api.py` (`TV_STRIP_KEYS`, `:56`) | **아니오 — 키 줄 불필요** | 요청은 `/api/sectors/ranking`(시장·기간 조합), `/api/stage/overview` 세 건, `/api/screen` 한 건이다(`scripts/spec_checks/capture_value_leaders_baseline.py:50-53`). 차트 응답을 요청하지 않는다. 증거: research.md R8 |

## D. 엣지 케이스와 한계

- RS 계산은 `rs_line` **점**(null 행 제외)을 센다. 일봉 22점 미만(주봉 5점 미만)이면 `rs_line_change_1m_pct` null, 250점(주봉 52점) 미만이면 신고가·비율 null, 봉이 250개(주봉 52개) 미만이면 `high_52w_price` null. t41이 "이력 부족"을 화면에 표시하므로 이 SPEC은 표시 문구를 만들지 않고 null만 준다.
- RS 기준점(21점 앞)이 0 이하이면 `rs_line_change_1m_pct`는 null, 창 안 최대 RS가 0 이하이면 `rs_vs_52w_max`는 null이다(0으로 나누지 않음, AC-RSRD-001(d), 003(d)).
- RS 행이 null로 중간에 끼어 있으면 그 행은 건너뛰고 점 목록 안에서 센다(AC-RSRD-001(b): 7.3). 마지막 봉의 RS가 null이면 마지막 점은 그 앞의 마지막 RS 값이다.
- 정확히 250점·52점·250봉이면 값이 채워진다(경계 포함, AC-RSRD-003(c), 004(b), 005(b)). 창의 첫 칸이 창 안이라는 것도 같은 AC의 리터럴(0.75, 0.755)이 고정한다.
- 신고가 동률(마지막 RS = 창 내 최댓값)은 true(AC-RSRD-002). `scan.py`의 0.999 허용 오차·260행과 다르다(spec.md §1.3 F8, 참고용 표시).
- 구버전 DB(RS 열 없음): `rs_summary`는 객체이고 RS 세 필드는 null, `high_52w_price`는 봉 수로 정해진다(AC-RSRD-006).
- 반올림은 Python 내장 `round()`(동률은 짝수 쪽)이다. 시험 리터럴은 동률이 없다.
- 머리글 글자: 양수 `+5.6%`, 음수 `-3.2%`, 0은 `0.0%`(부호 없음), null은 글자 없음(AC-RSRD-013). 값이 아주 작은 음수가 반올림으로 `-0.0`이 되어도 `(-0).toFixed(1)`은 `"0.0"`이므로 화면에는 `0.0%`로 나온다(Node로 확인, 부호 없음 규칙과 일치).
- 늦게 도착한 응답: 요청 키(종목 코드·기간)가 최근 요청 키와 같을 때만 반영하고 다르면 버린다(AC-RSRD-013(e)(f)). 같은 종목·기간에서 재조회(`reloadTick`)가 겹치는 경우는 구현이 재조회 횟수를 키에 더해 막지만(plan §3) 이 경로의 전용 시험은 요구하지 않는다.
- RS 숨김은 차트가 다시 만들어져도 새 RS 선에 다시 적용된다(AC-RSRD-011(c)). 신고가 표지는 RS 시리즈에 붙어 같이 숨는다는 것은 라이브러리 동작 가정이며 화면 확인(AC-RSRD-016(4))이 확정한다.
- 확인하지 못한 것: tsc·vitest·pytest 실행(환경 없음), 기준선 0건 재측정, `setMarkers`의 실제 화면 모양과 RS 숨김 시 표지 사라짐(라이브러리 동작 가정), 모의에 없는 export를 읽으면 예외가 난다는 것(정적 분석), 형제 SPEC은 미병합 초안이라 겹침 판단이 바뀔 수 있음, `STRIP_KEYS` 두 시험은 실행하지 않았고 요청 목록을 grep으로 읽었음(research.md R8).

## E. 완료 정의 (Definition of Done)

- AC-RSRD-001~016 모두 PASS이고, `[대조]` 항목은 되돌림 후 RED를 한 번씩 관측해 `progress.md §E.2`에 시험 이름·출력 원문을 적었다.
- tsc app·test 두 구성 모두 오류 0건. 기존 시험 수정 0건(예외 행이 생겼다면 SPEC 갱신 후 승인된 것만).
- 변경 파일이 §C 허용 행 안에 있고, `global.css`·`CHANGELOG.md`는 추가만(AC-RSRD-016(5)).
- ego-browser 스크린샷(일봉·주봉)으로 겹친 RS 선, 52주 가로선, 머리글 `RS1M` 글자가 기본 화면에서 보이고, RS 숨김 시 신고가 표지가 RS 선과 함께 사라지며, RS를 숨긴 채 기간을 바꿔도 새 RS 선이 숨은 채로 있음을 확인했다.
- CHANGELOG는 sync 단계에서 기록.
