# SPEC-THEME-TABLE-FIX-001 — 인수 기준 (acceptance.md)

> 이 문서는 검증 층이다. 각 항목은 `Given / When / Then` 형식이고, 명령 또는 눈으로 확인할 수 있는 관측으로 이진 판정한다. 요구사항(GEARS)은 spec.md §3의 `REQ-TTF-NNN`이 가진다.
> `[조건부: Qn]` 표시가 붙은 항목은 plan.md "결정이 필요한 질문"이 풀려야 가지가 하나로 정해진다. 아직 정하지 않았으므로 두 가지를 모두 적었다.

---

## §A 읽는 법과 규칙

- `PY="$(git rev-parse --show-toplevel)/.venv/bin/python"` — 백엔드 명령은 모두 이 인터프리터로 돌린다(시스템 `python3`에는 pandas가 없다). 프론트 명령은 `npm --prefix frontend run <script>` 형태로, 저장소 루트에서 `vitest`를 직접 부르지 않는다(루트에서 부르면 `.claude/worktrees`의 시험까지 모아 가짜 실패가 난다).
- **`[대조]`** 표시: 수정 전 코드에서 **실제로 실패(RED)** 해야 하고, run 단계가 그 출력을 축자 캡처한다. 이 표시는 "시험을 썼다"가 아니라 "되돌렸을 때 RED가 관측됐다"로만 인정한다(lessons #9). 되돌림 절차: 대조 대상 변경만 되돌린 상태에서 해당 시험을 돌려 RED 출력을 저장 → 복원 → 시험 GREEN → `git status --short`로 복원 증명.
- **`[불변]`** 표시: 지금도 통과하고 수정 뒤에도 통과해야 하는 회귀 방지. RED가 없는 것이 정상이다.
- **`[관측]`** 표시: 현행 거동을 아직 읽지 못해 RED 여부를 run 단계가 처음 관측해 기록한다.
- RED 출력, 라이브 프로브 출력, 되돌림 증거는 `.moai/state/verify/<session>/`에 둔다(`/tmp` 금지).
- 이 문서에는 열린 결정 표지를 두지 않는다. 열린 결정은 plan.md에만 있다.

## §B 시나리오

### AC-TTF-001 [대조] — 파서가 가짜 0을 내지 않는다 (t14, REQ-TTF-001)

- **Given** 저장소 픽스처 `tests/fixtures/naver_theme_v2/list_live.json` (테마 5개, 3일 필드 없음)
- **When** `parse_theme_list(_load("list_live.json"))`을 부른다
- **Then** 5개 테마 모두에서 `change_pct_3d is None`이다. 그리고 `0.0`이 아니다(`assert t["change_pct_3d"] is None`)
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_parser.py -q -k change_pct_3d`
- RED: 현행 `parser.py:35`가 `0.0`을 채우므로 5개 모두 `0.0 is None`에서 실패해야 한다.

### AC-TTF-002 [대조(3)·불변(1)(2)] — 서비스 결과: 상위 N 불변, 3일·모멘텀 결측 (REQ-TTF-002, REQ-TTF-003 [조건부: Q2])

- **Given** `test_naver_theme_v2_service.py:54-97`의 모킹 방식(`list_synthetic.json`, `detail_synthetic.json`)으로 `collect_and_analyze_v2`를 돌린 결과
- **When** `strong_themes`의 행을 읽는다
- **Then**
  1. 행의 순서가 `change_pct` 내림차순이고 테마 집합이 변경 전과 같다 (`[전선, AI 로봇, 2차전지, 보합테마, 하락테마]`의 변경 전 순서 — M0에서 기록) **[불변]**
  2. 모든 행의 `change_pct_3d`가 결측이다 (`0.0`이 아님). DataFrame 단계에서는 `pd.isna(값)`이 참인지로 판정한다(`is None`으로 판정하지 않는다 — 숫자 열도 구현에 따라 `NaN`이 될 수 있다)
  3. 모든 행의 `momentum_score`가 Q2 결정에 따른다 **[대조]** **[조건부: Q2]**
     - Q2=a: 결측(`pd.isna(값)`이 참). Q2=b: `change_pct`로 V2 안에서 계산한 값이며 V1 분석기는 수정되지 않았다(AC-TTF-015). **식이 정해지지 않았으므로 Q2=b를 고르면 v0.2.0에서 식과 이 줄의 기대값을 먼저 확정한 뒤에만 run에 들어간다.** Q2=c: Q1=C의 계산값을 V1 식에 대입한 값. Q2=d: 값은 a와 같고 화면에서 열이 숨겨진다(AC-TTF-006).
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_service.py -q -k "strong or momentum"`
- RED: (2)는 현행에서 `0.0`이라 실패, (3)은 현행의 `momentum_score = change_pct*0.6`(spec.md C3)이 Q2 결정값과 달라 실패해야 한다. (1)은 현행에서도 통과한다.

### AC-TTF-003 [대조] — 결측이 있어도 v2 라우트가 200을 낸다 (REQ-TTF-004)

- **Given** `FastAPI()`에 `backend.routers.themes.router`만 올린 최소 앱(`backend.main`의 lifespan을 타지 않는다), `collect_and_analyze_v2`를 `monkeypatch`로 아래 `strong_themes`를 가진 결과로 대체. 이 `strong_themes`는 손으로 쓴 `float('nan')`이 아니라 `list_synthetic.json`을 `parse_theme_list`로 파싱해 `pd.DataFrame`으로 만들고 V1 `build_strong_themes`(import만, 수정 없음)를 거친 것이어야 한다(문자열 열의 `NaN`은 pandas가 만든 그대로여야 하고, `momentum_score`는 파서가 아니라 V1 분석기가 만들기 때문 — spec.md §1.4 M2 마지막 항목, plan-audit N1)
  - 숫자 열 결측 행: `momentum_score`는 `NaN`, `change_pct_3d`는 `None`으로 남는다(2회차 감사가 `.venv`에서 관측한 형태)
  - **문자열 열 결측 행**: 테마 `402`(`topItems: []`)의 `top_stocks_preview`가 결측(DataFrame에서 `NaN`)
- **When** `GET /themes/v2/snapshot`과 `GET /themes/v2/quick`을 `TestClient`(`with` 없이)로 부른다
- **Then**
  1. 두 응답 모두 HTTP 200
  2. 응답 JSON에서 결측이던 자리 세 곳 — `change_pct_3d`, `momentum_score`, **`top_stocks_preview`(테마 402)** — 가 모두 `null`이다
  3. 응답 본문 전체를 `json.loads(..., parse_constant=...)`로 읽어도 `NaN`·`Infinity` 토큰이 없다
  4. `NaN`이 없는 입력으로 부른 응답은 변경 전과 필드·값이 같다 (정수는 정수로, 문자열은 문자열로) **[불변]**
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_routes.py -q -k nan`
- RED: (1)(2)가 현행 `_records`(`routers/themes.py:10-12`)에서 실패해야 한다. (2)의 `top_stocks_preview` 단언은 **숫자 열만 `None`으로 바꾸는 구현**에서도 실패해야 한다 — 문자열 열의 `NaN`이 남기 때문이다(plan-audit D2의 함정). 라이브러리 수준 `ValueError: Out of range float values are not JSON compliant: nan`(spec.md §1.4 M3)은 확인했으나 **라우트 수준 RED는 run 단계가 처음 관측**한다. 만약 현행이 우연히 통과하면 그 사실과 이유를 기록하고 대조 표시를 `[불변]`으로 내린다.

### AC-TTF-004 [불변] — 3일 칸이 결측일 때 `–`이고 배경이 `transparent`다 (REQ-TTF-005 [조건부: Q1])

- **Given** `ThemeItem` 한 개의 `change_pct_3d: null`로 `ThemeRankingTable`을 렌더
- **When** 그 행의 3일 칸을 읽는다
  - Q1=A·Q1=C(계산 실패 행): 칸 텍스트가 `MISSING_TEXT`(`–`, `MetricCell.tsx`의 정본)이고 칸의 `background` 값이 정확히 `transparent`다(`getChangePctColor`의 `return 'transparent'` 분기, `ThemeRankingTable.tsx:25-29` — 런타임에서 `null > 0`·`null < 0`이 모두 거짓이라 이 분기로 떨어진다)
  - Q1=B: 열 머리글 "3일등락률"과 해당 칸이 DOM에 없다
  - Q1=C(값이 계산된 행): 기존 `percent2` 형식 값이 보인다
- **Then** 위 서술이 성립한다
- 명령: `npm --prefix frontend run test -- src/components/ThemeAnalysis/__tests__/ThemeRankingTable`
- RED 여부: `–` 텍스트와 `transparent` 배경은 모두 현행에서 이미 성립한다(`MetricCell`이 `null`을 결측으로 그림 — spec.md C10, `getChangePctColor`가 `null`에 `transparent`를 돌려줌 — plan-audit이 코드로 확인). 따라서 이 두 단언은 **[불변]**(회귀 방지)이고 RED가 없는 것이 정상이다. Q1=B의 "열이 없다"는 현행에서 열이 있으므로 RED이며 그때만 `[대조]`가 된다. 프론트의 빈틈은 렌더가 아니라 타입이다(AC-TTF-006).

### AC-TTF-005 [대조] — 정렬에서 결측은 항상 뒤 (REQ-TTF-006)

- **Given** `ThemeAnalysis`가 받은 테마 4개

  | 테마 | `change_pct_3d` | `momentum_score` (Q2=a·d) | `momentum_score` (Q2=b·c, D만 숫자) |
  |---|---|---|---|
  | A | +2 | 0.6 | 0.6 |
  | B | +1 | 1.2 | 1.2 |
  | C | −1 | −0.6 | −0.6 |
  | D | `null` | `null` | 0.3 (v0.2.0이 정의한 식의 결과를 이 값으로 둔다) |

- **When** "3일등락률" 머리글을 눌러 내림차순, 한 번 더 눌러 오름차순으로 정렬한다. 모멘텀점수 머리글도 같게 한다
- **Then** (결측 규칙: 결측값은 방향과 상관없이 맨 뒤)
  - 3일등락률: 내림차순 `[A, B, C, D]`, 오름차순 `[C, B, A, D]`
  - 모멘텀점수, Q2=a(D가 결측): 내림차순 `[B, A, C, D]`, 오름차순 `[C, A, B, D]`
  - 모멘텀점수, Q2=b·c(D가 숫자 0.3): 내림차순 `[B, A, D, C]`, 오름차순 `[C, D, A, B]` — 이 경우 D는 숫자이므로 뒤로 밀리지 않는다
  - Q1=B(3일 열 없음)이면 3일등락률 케이스를, Q2=d(모멘텀 열 없음)이면 모멘텀 케이스를 생략한다
- 명령: `npm --prefix frontend run test -- src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx -t "결측|null|정렬"`
- RED: 현행은 `null`이 뺄셈에서 0이 되고 모멘텀은 `?? 0`이 되어(`ThemeAnalysis.tsx:64-73`, `:159`) 3일 내림차순이 `[A, B, D, C]`, Q2=a 모멘텀 내림차순이 `[B, A, D, C]`로 나와 실패해야 한다(plan.md R2의 추정 — RED 출력이 확정한다).

### AC-TTF-006 [불변] — 타입 검사와 열 구성 (REQ-TTF-005·003 [조건부: Q1, Q2])

- **Given** `frontend/src/api/themes.ts`의 `ThemeItem`이 `change_pct_3d: number | null`, `momentum_score?: number | null`, `top_stocks_preview?: string | null`로 바뀐 상태
- **When** `npm --prefix frontend run typecheck`와 `npm --prefix frontend run lint`를 돌린다
- **Then**
  1. `typecheck`의 오류 개수가 M0 기준선 이하다(기준선이 0이면 0). 기준선과 델타를 같이 적는다
  2. `lint`의 개수가 M0 기준선 이하다
  3. Q1=B이면 `ThemeRankingTable`의 `COLUMNS`에 3일 열이 없다. Q2=d이면 모멘텀 열이 없다. 그 외에는 두 열이 그대로 있다
  4. `themes.ts`에서 `ThemeItem`의 세 필드가 위 nullable 형태다 (`grep -n "change_pct_3d\|momentum_score\|top_stocks_preview" frontend/src/api/themes.ts`)
- 명령: 위 두 명령 + `grep -n "change_pct_3d\|momentum_score" frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx`
- 범위: `typecheck`는 `tsc -b`(`frontend/package.json:10`)이고 `tsconfig.test.json`이 `src/**/__tests__/**/*`를 포함하므로(`tsconfig.test.json:8-16`) 시험 파일도 검사 범위다. 그래서 AC-004·005의 시험 파일 타입 오류도 이 명령이 잡는다.
- RED 기대(추정): `ThemeItem.change_pct_3d`를 `number | null`로 먼저 바꾸면 `getChangePctColor(value: number)` 호출부(`ThemeRankingTable.tsx:25`, `:78-85`)에서 `typecheck`가 실패해야 한다. 색 함수 시그니처를 고친 뒤 GREEN. 현행에서 그 실패가 나는지는 아직 관측하지 못했다.

### AC-TTF-007 [대조] — 대표종목을 `topItems`에서 채운다 (t15, REQ-TTF-007 [조건부: Q3·Q4])

- **Given** `list_live.json`
- **When** `parse_theme_list`를 부른다
- **Then** (Q3=A·Q4=A 기준)
  1. 테마 `18`(전자파)의 `top_stocks_preview == "한미반도체, 아모텍, 프로텍"`
  2. 테마 `149`는 `"다이나믹솔루션, 씨어스, 인바디"`
  3. 5개 테마 모두 값이 `None`이 아니고 `", "`로 나눈 이름이 3개이며 순서가 원본 `topItems` 순서와 같다
  - Q3·Q4가 다른 선택이면 같은 세 가지를 그 형태로 바꾼다 (개수 B: 첫 이름 1개, 칩·배열 C: `[{code,name}…]`).
  - Q3=D(이름+등락률)는 데이터 원천이 아직 없어 이 AC에 가지를 두지 않는다. 이 안을 고르면 v0.2.0에서 원천·형식·결측 규칙과 이 항목의 가지를 먼저 확정한 뒤에만 run에 들어간다(spec.md REQ-TTF-007).
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_parser.py -q -k top_stocks`
- RED: 현행 파서는 `top_stocks_preview` 키를 만들지 않으므로(spec.md C2) `KeyError`로 실패해야 한다.

### AC-TTF-008 [대조] — 빈 대표종목은 결측이다 (REQ-TTF-008)

- **Given** `list_synthetic.json:59`의 테마 `402`(`topItems: []`), 그리고 같은 테마 객체에서 `topItems` 키를 지운 사본, `topItems`를 `null`로 바꾼 사본
- **When** `parse_theme_list`를 부른다
- **Then** 세 경우 모두 `top_stocks_preview is None`이다 (`""`가 아님)
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_parser.py -q -k "empty_top or no_top"`
- RED: 현행은 키 자체가 없어 `KeyError`다. 구현이 `", ".join([])`을 쓰면 `""`가 나와 실패하는 점이 이 항목이 막는 함정이다(`ThemeRankingTable.tsx:96`의 `??`는 빈 문자열을 결측으로 보지 않는다).

### AC-TTF-009 [대조] — 두 응답 모두 대표종목을 싣는다 (REQ-TTF-009)

- **Given** AC-TTF-002와 같은 모킹(`crawler`의 `requests.Session.get`만 가짜), 한 번은 상세 호출을 건너뛰는 quick 모드(`skip_details`, spec.md C5), 한 번은 일반 모드
- **When** (a) `collect_and_analyze_v2`의 결과 `strong_themes`(DataFrame)를 읽고, (b) 같은 모킹으로 `TestClient`(`with` 없이, AC-TTF-003과 같은 최소 앱)에서 `GET /themes/v2/snapshot`과 `GET /themes/v2/quick`을 부른다
- **Then**
  1. DataFrame 단계: 테마 `178`은 `"KBI메탈"`, `301`은 `"SK하이닉스"`, `402`는 **`pd.isna(값)`이 참**이다. `is None`으로 판정하지 않는다 — pandas 3.0.1이 문자열 열의 `None`을 `NaN`으로 바꾸므로 올바른 구현에서도 `is None`은 거짓이다(spec.md §1.4 M2 마지막 항목)
  2. JSON 단계: 응답의 `strong_themes`에서 `178`은 `"KBI메탈"`, `402`의 `top_stocks_preview`는 JSON `null`이다(`NaN` 토큰 없음, HTTP 200)
  3. 1·2가 두 모드에서 같다
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_service.py tests/test_naver_theme_v2_routes.py -q -k top_stocks`
- RED: 현행은 키가 없어 1이 `KeyError`로 실패하고, 2는 응답에 키가 없어 실패해야 한다.

### AC-TTF-010 [불변] — 화면이 대표종목을 그대로 그린다 (REQ-TTF-009 [조건부: Q4])

- **Given** `top_stocks_preview: "한미반도체, 아모텍, 프로텍"`인 행과 `top_stocks_preview: undefined`(또는 `null`)인 행
- **When** `ThemeRankingTable`을 렌더한다
- **Then** 첫 행의 대표종목 칸 텍스트가 문자열과 같고, 둘째 행은 `–`다
- 명령: `npm --prefix frontend run test -- src/components/ThemeAnalysis/__tests__/ThemeRankingTable`
- RED 여부: Q4=A에서는 현행 렌더(`ThemeRankingTable.tsx:95-97`)가 이미 이렇게 그리므로 **통과가 정상**이다. Q4=B·C(배열·칩)를 고르면 이 항목이 `[대조]`로 바뀌고 RED가 필요하다.

### AC-TTF-011 [불변] — 건드리지 않은 값과 호출 수 (REQ-TTF-002, REQ-TTF-014)

- **Given** M0에서 저장한 변경 전 기준선(파서·서비스 출력, `Session.get` 호출 횟수)
- **When** 같은 모킹 입력으로 변경 후 코드를 돌린다
- **Then**
  1. `parse_theme_list` 출력에서 `change_pct_3d`·`top_stocks_preview`를 뺀 모든 키·값이 기준선과 같다 (기존 `test_parse_theme_list_live_schema`·`test_parse_theme_list_basic`도 그대로 통과)
  2. `collect_and_analyze_v2` 한 번이 일으키는 `requests.Session.get` 호출 횟수가 기준선과 같다 (Q1=C도 HTTP 호출은 늘지 않는다)
  3. `strong_themes`의 상위 N 구성·순서가 `change_pct` 내림차순이다
- 명령: `"$PY" -m pytest tests/test_naver_theme_v2_parser.py tests/test_naver_theme_v2_service.py tests/test_naver_theme_v2_routes.py -q`
- RED: 없음(회귀 방지). 기준선 대비 델타를 적는다.

### AC-TTF-012 [대조] — 낡은 캐시 처리 (REQ-TTF-010 [조건부: Q5])

- **Given** `localStorage`에 이전 버전(`'v1'`)으로 저장된 `theme-analysis-cache-{mode}` 항목
- **When** `ThemeAnalysis`가 마운트된다
  - Q5=A: `'v1'` 항목은 미스라 fetch가 불린다. 새 버전 항목은 히트라 fetch가 안 불린다
  - Q5=B: `CACHE_VERSION`이 `'v1'`로 남고 `'v1'` 항목은 히트다
- **Then** 위 서술이 성립하고, `ThemeAnalysis.test.tsx`의 `'v1'` 픽스처·단언(`:182`, `:325`)은 새 버전에 맞게 갱신되어 모두 GREEN이다(`:242`의 `'v0'` 불일치 사례는 그대로 미스)
- 명령: `npm --prefix frontend run test -- src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx`
- RED: Q5=A에서 새 버전 상수를 고르기 전에 "새 버전 항목이 히트"·"`'v1'` 항목이 미스" 두 단언이 현행(`'v1'` 고정)에서 실패해야 한다. Q5=B는 코드 변경이 없어 RED가 없다(`[불변]`).

### AC-TTF-013 [불변] — 수동 갱신 설계 (REQ-TTF-011)

- **Given** 변경 후 `ThemeAnalysis.tsx`
- **When** 기존 캐시 시험(`ThemeAnalysis.test.tsx`의 REQ-NT3-015·016 관련 케이스)을 돌리고, 변경분에서 자동 만료·타이머 흔적을 찾는다
- **Then** 기존 캐시 시험이 모두 통과하고, 변경분에 `setInterval`·`setTimeout`·`ttl`·`expire`를 더한 줄이 없다. Q5=A에서 저장된 항목의 `cache_version`이 현재 상수와 달라 마운트 때 일어나는 최초 1회 fetch는 REQ-NT3-015가 이미 정의한 불일치 경로이므로 이 항목의 위반이 아니다(spec.md REQ-TTF-011의 예외). 버튼 없이 반복되는 fetch만 위반이다
- 명령:
  ```
  npm --prefix frontend run test -- src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx
  git diff "$BASE" HEAD -- frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx | grep -nE '^\+.*(setInterval|setTimeout|ttl|TTL|expire)'
  ```
  (`BASE`는 progress.md §E.2에 기록한 M0 시점 HEAD)
- RED: 없음. `grep`은 **출력이 없어야** 통과다.

### AC-TTF-014 [관측] — 라이브 응답 프로브 (읽기 전용 GET 2회, 서버 불필요) (spec.md A2·§1.4 M4)

- **Given** 네이버 모바일 목록 엔드포인트와 운영 파서가 쓰는 헤더(`crawler.py`의 `_build_headers`와 같은 값)
- **When** 아래 스크립트를 돌린다 (GET 2회, 호출 사이 1.2초)
  ```bash
  PY="$(git rev-parse --show-toplevel)/.venv/bin/python"
  "$PY" - <<'EOF'
  import time, requests
  H = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
       "Referer": "https://m.stock.naver.com/domestic/home/theme/daily", "Accept": "application/json"}
  U = "https://m.stock.naver.com/front-api/stock/sectors/all"
  def get(ps):
      r = requests.get(U, params={"sectorType": "theme", "businessDayCategory": "daily", "sectorSortType": "CHANGE_RATE", "nationType": "domestic", "pageSize": ps}, headers=H, timeout=10)
      assert r.status_code == 200 and "application/json" in r.headers.get("Content-Type", ""), (r.status_code, r.headers.get("Content-Type"))
      return r.json()["result"]["sectors"]
  a = get(3); time.sleep(1.2); b = get(50)
  EXPECTED = ["changeRate", "code", "fallingCount", "name", "risingCount", "topItems", "unchangedCount"]
  ok = True
  for name, s in (("pageSize=3", a), ("pageSize=50", b)):
      keys = sorted(set().union(*(x.keys() for x in s)))
      lens = sorted({len(x.get("topItems") or []) for x in s})
      print(name, "themes=", len(s), "keys=", keys, "topItems_lengths=", lens)
      ok = ok and keys == EXPECTED and 3 in lens
  print("PROBE", "PASS" if ok else "FAIL")
  EOF
  ```
- **Then** 마지막 줄이 `PROBE PASS`다. 이는 (a) 3일 필드가 여전히 없고(키 집합이 7개로 같음) (b) `topItems`가 있다는 두 전제가 오늘도 성립함을 뜻한다.
- 주의: 2회를 넘기지 않는다(매너 호출 정책 `REQUEST_SLEEP_SECONDS = 0.7`). 이 세션에서 한 번 돌려 `PROBE PASS`를 봤다(spec.md §1.4 M4). `FAIL`이면 네이버 스키마가 바뀐 것이므로 코드 결함이 아니라 SPEC 전제의 변경으로 보고한다.
- 이 항목은 앱·서버를 띄우지 않는다. 화면의 라이브 확인(dev 서버를 **재시작한 뒤** 20행의 3일 칸·대표종목 칸 확인)은 DoD §E에 따로 둔다.

### AC-TTF-015 [불변] — 범위 점검 (REQ-TTF-012, REQ-TTF-013)

§C "범위 점검(변경 허용 목록)"의 세 명령이 모두 기대 출력과 같다.

---

## §C 범위 점검(변경 허용 목록)

run이 끝났을 때 변경된 파일은 plan.md "수정 예정 파일 목록"과 아래 허용 목록 안에 있어야 한다. `CHANGELOG.md`는 sync 단계가 쓰므로 허용 목록에 있다.

| 허용 | 경로 | 조건 |
|---|---|---|
| ✔ | `backend/services/naver_theme_v2/parser.py` | 항상 |
| ✔ | `backend/services/naver_theme_v2/service.py` | Q1=C 또는 Q2=b일 때만 |
| ✔ | `backend/services/naver_theme_v2/three_day.py`, `tests/test_naver_theme_v2_three_day.py` | Q1=C일 때만 |
| ✔ | `backend/routers/themes.py` | 항상 |
| ✔ | `frontend/src/api/themes.ts` | 항상 |
| ✔ | `frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx` | 항상 |
| ✔ | `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | 항상 |
| ✔ | `tests/test_naver_theme_v2_parser.py`, `tests/test_naver_theme_v2_service.py`, `tests/test_naver_theme_v2_routes.py` | 항상 |
| ✔ | `frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx` | 항상 |
| ✔ | `frontend/src/components/ThemeAnalysis/__tests__/ThemeRankingTable*.test.tsx` | 항상(기존 파일 또는 같은 폴더 신규 파일) |
| ✔ | `tests/fixtures/naver_theme_v2/list_live_20261202.json` | 선택 |
| ✔ | `CHANGELOG.md` | sync |
| ✔ | `.moai/specs/SPEC-THEME-TABLE-FIX-001/**` | run·sync |
| ✘ | `backend/services/naver_theme/**` (V1) | 어떤 경우에도 금지 |
| ✘ | `frontend/src/components/common/MetricCell.tsx` | 금지 |
| ✘ | `my_chart/db/weekly.py`, `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/StockExplorer/StockTable.tsx` | 카드 t36 소유 — 이 SPEC은 건드리지 않는다 |

기준 커밋 `BASE`는 progress.md §E.2에 기록한 M0 시점의 `git rev-parse HEAD`다.

```bash
# (1) 허용 목록 밖 변경 — 출력이 없어야 한다
git diff --name-only "$BASE" HEAD | grep -vE '^(backend/services/naver_theme_v2/(parser|service|three_day)\.py|backend/routers/themes\.py|frontend/src/api/themes\.ts|frontend/src/components/ThemeAnalysis/(ThemeRankingTable|ThemeAnalysis)\.tsx|tests/test_naver_theme_v2_(parser|service|routes|three_day)\.py|frontend/src/components/ThemeAnalysis/__tests__/(ThemeAnalysis|ThemeRankingTable[^/]*)\.test\.tsx|tests/fixtures/naver_theme_v2/list_live_20261202\.json|CHANGELOG\.md|\.moai/specs/SPEC-THEME-TABLE-FIX-001/.*)$'

# (2) 금지 경로 — 출력이 없어야 한다
git diff --name-only "$BASE" HEAD -- backend/services/naver_theme/ frontend/src/components/common/MetricCell.tsx my_chart/db/weekly.py frontend/src/components/ChartGrid/ChartCell.tsx frontend/src/components/StockExplorer/StockTable.tsx

# (3) 커밋되지 않은 변경 — 이 SPEC 폴더 밖의 수정·미추적 파일이 없어야 한다.
#     런타임이 만드는 잡음(.moai/state·logs·harness, .moai/lessons-inbox.jsonl, .claude/agent-memory)은 걸러낸다
git status --short | grep -vE '^( M|\?\?|M | A) (\.moai/(state|logs|harness)/|\.moai/lessons-inbox\.jsonl|\.claude/agent-memory/)' | grep -v 'SPEC-THEME-TABLE-FIX-001'
```

- 기대: 세 명령 모두 출력 없음. 이 워크트리에 처음부터 있던 ` M .moai/state/session-memo.md`와 `?? .moai/harness/`·`?? .moai/logs/`·`?? .moai/lessons-inbox.jsonl`은 (3)의 필터가 걸러낸다(`.moai/state/` 아래의 검증 증거 `.moai/state/verify/`도 같다).
- 필터에 걸리지 않는 새 경로(예: 허용 목록 밖의 소스 파일)가 `git status`에 나타나면 그것이 범위 이탈이다.
- 조건부 파일(`service.py`, `three_day.py`)이 diff에 나타나면 해당 결정(Q1=C, Q2=b)이 실제로 그렇게 내려졌음을 progress.md에서 확인한다. 결정과 무관하게 나타나면 범위 이탈이다.
- `(1)`의 정규식에 없는 파일이 나오면 두 가지 중 하나다: plan.md 수정 예정 목록에 사유와 함께 추가(plan 갱신 후 허용)하거나 되돌린다.

## §D 요구사항 ↔ 인수 기준 추적

| REQ | 내용 | AC | 결정 의존 |
|---|---|---|---|
| REQ-TTF-001 | 가짜 0 금지 | 001, 002(2) | 없음 |
| REQ-TTF-002 | 나머지 값·상위 N 불변 | 002(1), 011 | 없음 |
| REQ-TTF-003 | 모멘텀점수 | 002(3), 006(3) | Q2 |
| REQ-TTF-004 | 결측 직렬화(숫자·문자열 모든 필드) | 003, 009(2) | 없음 |
| REQ-TTF-005 | 3일 칸 표시 | 004, 006 | Q1 |
| REQ-TTF-006 | 정렬에서 결측 뒤로 | 005 | 없음 |
| REQ-TTF-007 | topItems 매핑 | 007 | Q3·Q4 |
| REQ-TTF-008 | 빈 대표종목은 결측 | 008 | 없음 |
| REQ-TTF-009 | 두 응답과 칸 표시 | 009, 010 | Q4 |
| REQ-TTF-010 | 낡은 캐시 | 012 | Q5 |
| REQ-TTF-011 | 수동 갱신 유지 | 013 | 없음 |
| REQ-TTF-012 | V1 무수정 | 015 | 없음 |
| REQ-TTF-013 | MetricCell 무수정 | 015 | 없음 |
| REQ-TTF-014 | 네이버 추가 호출 금지 | 011(2), 014 | 없음 |

요구사항 14개, 인수 기준 15개(Tier M 상한 16개 이내). AC-TTF-014는 요구사항이 아니라 스펙 전제(A2)를 지탱한다.

## §E 가장자리 경우와 완료 정의

### 가장자리 경우

- 테마의 `topItems`가 1개뿐(`list_synthetic.json`의 `178`·`200`·`301`·`503`): 이음 없이 이름 하나(AC-TTF-009).
- `topItems`가 빈 배열(`402`)·키 없음·`null`: 결측(AC-TTF-008).
- 종목 이름에 쉼표가 들어 있으면 문자열 이음이 모호해진다. 실제 응답에서 확인하지 못했다(spec.md §1.6). Q4=B를 고르면 사라지는 문제이며 필수 AC는 두지 않았다.
- 3일 값이 일부 테마에만 있는 경우(Q1=C): 값 있는 행은 색이 입혀지고 없는 행은 `–`·배경 없음(AC-TTF-004).
- 정렬에서 결측끼리의 순서: 원래 순서를 유지한다(안정 정렬).
- 빈 결과(`_empty_result`, `service.py:185-197`): 열 정의에 `change_pct_3d`는 있고 `momentum_score`·`top_stocks_preview`는 없다. 프론트가 이 응답을 받아도 오류 없이 빈 표를 그려야 한다(`[관측]`, run 단계 확인).

### 품질 기준

- 개발 방식 TDD(`quality.yaml:4`): 각 `[대조]` 항목의 RED 출력을 먼저 캡처한 뒤 구현한다.
- 백엔드: AC-001·002·003·007·008·009·011 시험이 GREEN이고, 이 SPEC이 건드린 세 시험 파일 전체가 GREEN이다.
- 프론트: `src/components/ThemeAnalysis` 아래 시험 전체가 GREEN, `typecheck`·`lint`가 M0 기준선 이하다.
- 결측 글리프는 `MISSING_TEXT`뿐이다. 새 문자를 도입하지 않는다.

### 완료 정의 (Definition of Done)

- [ ] plan.md의 Q1~Q5가 모두 사용자 결정으로 풀렸고 spec.md가 v0.2.0으로 올라 `[조건부]` 가지가 하나로 정리됨
- [ ] AC-TTF-001~015가 각각 관측된 명령 출력으로 PASS (`[대조]` 항목은 되돌림 RED 출력 포함)
- [ ] §C 범위 점검 세 명령이 기대 출력과 같음
- [ ] M0 기준선 대비 델타(시험 개수, `typecheck`·`lint` 개수)를 progress.md §E.2에 기록
- [ ] dev 서버를 **재시작한 뒤** 테마 탭에서 확인: 3일 칸이 결정한 방식대로 보이고(가짜 `0.00%` 없음), 대표종목 칸이 20행에서 채워지며, 낡은 캐시 항목이 Q5 결정대로 처리됨. 라이브 확인은 사람 확인이므로 스크린샷·관측 문장을 progress.md에 남긴다
- [ ] `moai spec lint`가 이 SPEC에 오류 0
- [ ] `CHANGELOG.md` `[Unreleased]` 항목은 sync가 작성(카드 t14·t15 표기, 2026-12-02). 같은 구간을 다른 카드가 고쳤으면 sync 직전 `main`을 받아 충돌 정리
- [ ] `status`는 run 진입 시 `in-progress`, sync 완료 시 `completed`로 각 단계 담당이 전환(이 문서의 작성자는 `draft`만 쓴다)
