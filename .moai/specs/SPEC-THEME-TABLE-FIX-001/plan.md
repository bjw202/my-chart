# SPEC-THEME-TABLE-FIX-001 — 구현 계획

> 배치 원칙: **뒤집힐 가능성이 큰 결정을 위로, 기계적 작업을 아래로.** 맨 앞의 "결정 기록"이 사람의 판단이 들어간 부분이고, 마일스톤은 그 판단이 확정된 뒤의 실행 순서다.
> 이 문서는 plan 단계 산출물이다(v0.2.0). 코드는 건드리지 않았고 서버도 띄우지 않았다.

---

## 결정 기록

다섯 건 모두 2026-12-02 사용자가 정했다. 모두 작업자가 추천한 "가장 위험이 낮은 선택"이다. 아래 각 항목에 무엇을 골랐는지, 그 결과 코드에서 무엇이 바뀌는지, 버린 안이 무엇이었는지를 적었다.

### Q1 — 3일 등락률을 화면에서 어떻게 다룰까

결정됨 (2026-12-02, 사용자): Q1 = A — 3일 열은 그대로 두고, 값이 없으면 `–`로 보인다. 일봉 DB로 계산하지 않는다.

- 바뀌는 것: 파서가 `None`을 내고(`parser.py:35`) 응답은 `null`, 화면은 기존 `MetricCell`이 `–`를 그린다(`MetricCell.tsx:56`, `:87`). 이 칸은 배경색을 입히지 않는다(`getChangePctColor`가 `transparent`를 돌려준다). 프론트에서 고칠 곳은 렌더가 아니라 타입(`themes.ts`), 색 함수 시그니처(`ThemeRankingTable.tsx:25`), 정렬(`ThemeAnalysis.tsx:64-73`, `:159`)이다.
- 버린 안: B(열 숨김) — 열 자리를 포기하는 선택. C(일봉 DB로 계산) — 매핑 누락률·기준일 일치·50종목 한도·quick 모드 계산 불가 네 가지가 측정되지 않았다. C가 필요하면 매핑을 먼저 측정하는 별도 카드로 한다. `backend/services/naver_theme_v2/three_day.py`는 만들지 않는다.

### Q2 — 모멘텀점수를 어떻게 정의할까

결정됨 (2026-12-02, 사용자): Q2 = a — 3일 값이 없으면 모멘텀점수도 결측(`null`)이다. V1 분석기는 그대로이며, 그 식이 내는 `NaN`이 응답에서 `null`로 직렬화된다.

- 바뀌는 것: 없음(백엔드 계산 코드 기준). `None`이 든 열로 V1 식(`analyzer.py:21-23`)을 돌리면 예외 없이 `NaN`이 나온다(spec.md §1.4 M2). 직렬화는 REQ-TTF-004가, 화면은 REQ-TTF-005·006이 맡는다.
- 귀결: 3일 열과 모멘텀 열이 모두 `–`로만 채워진다(위험 R5). 사용자가 이를 받아들였다.
- 버린 안: b(1일 값만으로 재정의 — 식 미정), c(3일 계산값 사용 — Q1=C 전제), d(모멘텀 열 숨김).

### Q3 — 대표종목을 몇 개, 어떤 모양으로 보일까

결정됨 (2026-12-02, 사용자): Q3 = A — `topItems`의 이름을 주어진 순서 그대로 모두 `", "`로 잇는다(라이브는 3개). 빈 `topItems`는 결측이다(REQ-TTF-008).

- 바뀌는 것: 파서만. 예: `한미반도체, 아모텍, 프로텍`. 추가 호출·타입 모양 변경이 없다. "대표"의 의미는 네이버가 준 순서를 따른다(spec.md A1).
- 알려진 위험: 이름이 길면 칸이 넓어지거나 줄바꿈된다. 폭은 측정하지 않았다(인라인 `fontSize: 11`, `ThemeRankingTable.tsx:95`). M4 라이브 확인에서 본다(위험 R6).
- 버린 안: B(1개만), C(칩 — 배열 필요), D(이름+등락률 — `topItems`에 등락률이 없어 원천 필요).

### Q4 — API에서 대표종목을 문자열로 둘까, 배열로 바꿀까

결정됨 (2026-12-02, 사용자): Q4 = A — 문자열 필드를 유지한다(`top_stocks_preview: string | null`).

- 바뀌는 것: 프론트 타입이 nullable로 바뀔 뿐, 렌더 코드(`ThemeRankingTable.tsx:95-97`, `?? MISSING_TEXT`)는 그대로다. V1(`naver_theme/parser.py:75`)과 같은 형태다.
- 버린 안: B(배열 필드 신설), C(문자열+배열 둘 다).

### Q5 — 브라우저에 남은 옛 캐시를 어떻게 정리할까

결정됨 (2026-12-02, 사용자): Q5 = A — `CACHE_VERSION`을 `'v1'`에서 `'v2'`로 올린다. 수동 갱신 설계(REQ-NT3-015/016)는 그 밖에 바꾸지 않는다.

- 바뀌는 것: `ThemeAnalysis.tsx:17` 상수와 `:5`·`:16` 주석, 시험 `ThemeAnalysis.test.tsx:182`·`:325`의 `'v1'`. `:16` 주석이 이미 "backend 응답 schema 변경 시 'v2'로 올려서 자동 무효화"를 설계 의도로 적어 두었다. TTL·자동 갱신을 새로 만드는 게 아니라 있던 장치를 쓴다.
- 비용: 사용자당 첫 열람 때 전체 크롤링 약 30초(`ThemeAnalysis.tsx:225`, `:238`). 두 모드(quick·full) 캐시가 모두 무효화된다. 마운트 때 일어나는 최초 1회 fetch는 REQ-NT3-015가 이미 정의한 `cache_version` 불일치 경로라서 REQ-TTF-011의 예외로 적어 두었다.
- 받아들인 문서 표류: `SPEC-NAVER-THEME-003`(spec.md:232)과 `SPEC-NAVER-THEME-CONSOLIDATED`(spec.md:349)의 REQ-NT3-015 본문이 `cache_version: "v1"`을 글자로 박고 있어, 코드가 `'v2'`가 되면 두 정본 문서가 코드와 어긋난다. 이 SPEC은 두 문서를 고치지 않는다(spec.md §6). sync에서 주석을 남길지는 그때 정한다.
- 버린 안: B(올리지 않음 — 갱신 버튼을 누르기 전까지 고친 칸에 옛 `0.00%`가 보인다).

---

## run 사전 점검: depends_on

**사실 (이 세션에서 각 SPEC의 frontmatter를 직접 읽음)**

| SPEC | `status` | 위치 | run 사전 점검에서 |
|---|---|---|---|
| `SPEC-NAVER-THEME-003` | `Implemented` | `.moai/specs/SPEC-NAVER-THEME-003/spec.md:4` | 미충족 |
| `SPEC-NAVER-THEME-CONSOLIDATED` | `Implemented` (`supersedes: [..., SPEC-NAVER-THEME-003]`, `:9`) | `.moai/specs/SPEC-NAVER-THEME-CONSOLIDATED/spec.md:4` | 미충족 |
| `SPEC-THEME-DISPLAY-UNIFY-001` | `completed` | `.moai/specs/SPEC-THEME-DISPLAY-UNIFY-001/spec.md:5` | 충족 |

run 단계의 Depends_on Pre-flight Check(`spec-workflow.md`)는 `status: completed`만 충족으로 본다. `Implemented`는 8개 enum 값에 없는 레거시 라벨이다. 그래서 v0.1.1의 `depends_on: [SPEC-NAVER-THEME-003, SPEC-THEME-DISPLAY-UNIFY-001]`이면 run 진입 때 사전 점검이 멈추고 wait / override / abort 질문이 뜬다. depends_on을 CONSOLIDATED로 바꿔도 같은 이유로 멈춘다.

**이 SPEC이 003에 실제로 기대는 것은 이미 코드에 있다.** 003이 납품한 캐시 경로 REQ-NT3-015/016이 `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx`에 있음을 직접 확인했다. `:16-17` `CACHE_VERSION`, `:34` 버전 불일치 시 미스, `:92` 캐시 우선 읽기, `:129` fetch 성공 시 쓰기, `:168`·`:208` 명시적 갱신 버튼이다. 따라서 멈춤의 원인은 선행 작업이 끝나지 않아서가 아니라 상태 라벨이다.

**v0.2.0에서 반영한 처리**

- `depends_on: [SPEC-THEME-DISPLAY-UNIFY-001]` — `completed`라 사전 점검을 통과할 것으로 본다(사전 점검 자체는 run 단계가 실행한다. plan 단계에서는 실행하지 않았다).
- `SPEC-NAVER-THEME-003`은 `related_specs`로 옮겼다(CONSOLIDATED·002와 함께 참고 관계). 관계 자체는 spec.md A6에 남아 있다.
- 다른 SPEC의 `status`는 건드리지 않았다. 003·CONSOLIDATED의 `Implemented` 라벨 정상화는 이 SPEC 범위 밖이다(spec.md §6).

**대안 (의존 관계를 depends_on에 남기고 싶을 때)**: depends_on에 003을 되돌리고, run 진입 시 사전 점검의 override를 고른다. 이때 `--ignore-deps`와 함께 `.moai/logs/depends-on-override.log`에 미충족 ID(`SPEC-NAVER-THEME-003`)와 근거(위 코드 위치 여섯 곳)를 남긴다. 근거 없는 override는 금지다.

---

## 수정 예정 파일 목록

범위 점검(acceptance.md §C)의 허용 목록과 정확히 같다. 결정이 모두 내려져 조건부 파일은 없다.

| # | 파일 | 변경 | 근거 |
|---|---|---|---|
| 1 | `backend/services/naver_theme_v2/parser.py` | `change_pct_3d`를 `None`으로(`:34-35`). `sec.get("topItems")`에서 이름을 `", "`로 이어 `top_stocks_preview`를 만들고, 없거나 `null`이거나 비었으면 `None` | REQ-001·007·008 |
| 2 | `backend/routers/themes.py` | `_records`(`:10-12`)가 **모든 열(숫자·문자열)의** `NaN`을 `None`으로 바꿔 내보낸다. 문자열 열 `top_stocks_preview`도 pandas 3.0.1에서 `NaN`이 되기 때문이다(spec.md §1.4 M2) | REQ-004 |
| 3 | `frontend/src/api/themes.ts` | `:10` → `change_pct_3d: number \| null`, `:11` → `momentum_score?: number \| null`, `:13` → `top_stocks_preview?: string \| null` | REQ-005·009 |
| 4 | `frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx` | `getChangePctColor`(`:25`)가 `null`·`undefined`를 받게 한다. 열 구성(`:16-23`)과 대표종목 칸(`:95-97`)은 바꾸지 않는다 | REQ-005·009 |
| 5 | `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | `getSortValue`(`:64-73`)·정렬(`:150-162`)이 결측을 뒤로 보낸다. `:17`의 `CACHE_VERSION`을 `'v2'`로, `:5`·`:16` 주석을 맞춘다 | REQ-006·010 |
| 6 | `tests/test_naver_theme_v2_parser.py` | AC-001·007·008·011 추가 | |
| 7 | `tests/test_naver_theme_v2_service.py` | AC-002·009 추가(`:54-97`의 모킹 방식 그대로) | |
| 8 | `tests/test_naver_theme_v2_routes.py` | AC-003·009 추가(라우터만 올린 최소 앱, 아래 기술 접근 참조) | |
| 9 | `frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx` | AC-005 정렬 시험 추가, `:182`·`:325`의 `'v1'`을 `'v2'`로(AC-012) | |
| 10 | `frontend/src/components/ThemeAnalysis/__tests__/ThemeRankingTable*.test.tsx` | AC-004·010 추가(기존 `ThemeRankingTable.test.tsx` 또는 같은 폴더의 신규 파일) | |
| 11 | `tests/fixtures/naver_theme_v2/list_live_20261202.json` | AC-014 프로브로 받은 완전한 응답 3개 테마를 보존 — **선택**(보존할 때만) | spec.md D2 |
| 12 | `CHANGELOG.md` | sync 단계가 쓴다 | |
| 13 | `.moai/specs/SPEC-THEME-TABLE-FIX-001/**` | progress.md §E.2~§E.4, frontmatter `status` | run·sync |

**건드리지 않는 파일** (acceptance.md §C의 ✘ 행과 같다)

| 파일 | 이유 |
|---|---|
| `backend/services/naver_theme/**` (V1, 특히 `analyzer.py`) | import만(REQ-NT2-C-002, REQ-TTF-012). `None`이면 `:21-23`이 `NaN`을 내므로 Q2=a는 무수정으로 성립한다 |
| `backend/services/naver_theme_v2/service.py` | **변경 없음.** 결정 Q1=A·Q2=a에서는 계산 단계가 없다. 파서가 만든 `top_stocks_preview`는 V1 `build_strong_themes`의 `themes_df.copy()`(`analyzer.py:20`)로 `strong_themes`에 그대로 실린다(직접 확인). quick 모드도 같은 `build_strong_themes`를 지난다(`service.py:75`) |
| `frontend/src/components/common/MetricCell.tsx` | REQ-TTF-013 |
| `my_chart/db/weekly.py`, `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/StockExplorer/StockTable.tsx` | 카드 t36 소유 |

## 기술 접근 (확인된 것만)

- **파서**: `sec.get("topItems")`로 읽는다. 목록이 있고 비어 있지 않으면 각 항목의 `name`을 원본 순서대로 `", ".join(...)`으로 잇는다. 없거나 `null`이거나 빈 목록이면 `None`(빈 문자열 금지 — `", ".join([])`은 `""`). `change_pct_3d`는 `None`.
- **결측이 분석기를 지나가는 방식**: `None`이 든 열로 `build_strong_themes`를 돌려도 예외가 없고 `momentum_score`가 `NaN`이 된다(spec.md §1.4 M2). 상위 N은 `change_pct`로 정하므로(`analyzer.py:26`) 선정은 그대로다.
- **직렬화**: `_records`가 `df.astype(object).where(df.notna(), None)`로 바꾼 뒤 `to_dict(orient="records")`를 부르면 `null`이 된다(M2에서 이 형태가 `json.dumps(allow_nan=False)`를 통과함을 확인). 이 변환은 **숫자 열만이 아니라 모든 열**에 걸어야 한다. 파서가 `None`을 낸 `top_stocks_preview` 열이 pandas 3.0.1에서 `StringDtype(na_value=nan)`이 되어 `NaN`으로 남기 때문이다. 그래서 서비스 결과(DataFrame)에서는 비어 있는 대표종목이 `None`이 아니라 `NaN`이고, 시험은 그 단계에서 `pd.isna(...)`로 판정한다(AC-TTF-009). 정수·문자열·실수 값이 변하지 않는지는 AC-003 (4)가 고정한다. 구현 형태는 run 단계가 확인한다.
- **정렬**: 결측 판정을 비교 앞에 두고, 둘 다 숫자일 때만 `aVal - bVal`. 결측끼리는 원래 순서를 유지한다(`Array.prototype.sort`는 안정 정렬).
- **캐시**: `CACHE_VERSION = 'v2'` 한 줄. 불일치 미스 경로(`:34`)는 그대로 쓴다.
- **라우트 시험**: `TestClient(app)`을 `with` 없이 쓰고, `FastAPI()`에 `backend.routers.themes.router`만 올린다. `backend.main`의 lifespan을 타지 않으므로 운영 하니스 설치(과거 사고 메모: pytest가 lifespan을 돌리면 실제 `~/.goose-harness`에 설치됨) 위험이 없다. 라우터에서 부르는 `collect_and_analyze_v2`는 `monkeypatch`로 `NaN`이 든 `ThemeAnalysisResult`를 돌려주게 한다.
- **방법론**: TDD(`quality.yaml:4`). 각 마일스톤은 RED 시험 → 구현 순서이고, RED 출력은 축자로 남긴다.

## 마일스톤 (우선순위 순, 시간 추정 없음)

문서 순서는 "뒤집힐 가능성이 큰 순서"다. **실행은 M0을 가장 먼저** 한다. (v0.1.x의 M1b "3일 계산"은 Q1=A로 없어졌다.)

### M1 — 응답 계약 (Priority High · 데이터 모델·타입이 바뀌는 곳)
1. RED 먼저: AC-TTF-001·002(2)(3)·003·007·008·009가 현행 코드에서 실패하는 출력을 축자 캡처.
2. `parser.py`(1번), `routers/themes.py`(2번), `themes.ts`(3번) 변경.
3. GREEN: 위 AC와 AC-011(불변)이 통과.

### M2 — 화면 흐름 (Priority High · 사용자가 보는 곳)
1. RED 먼저: AC-TTF-005(정렬)가 현행에서 3일 내림차순 `['A','B','D','C']`로 실패하는 출력을 캡처.
2. `ThemeAnalysis.tsx`(5번) 정렬, `ThemeRankingTable.tsx`(4번) 색 함수 시그니처. AC-004·006·010 확인.

### M3 — 캐시 정리 (Priority Medium)
RED: `'v2'` 항목이 미스, `'v1'` 항목이 히트가 되는 현행 거동을 캡처 → `CACHE_VERSION`을 `'v2'`로 → `ThemeAnalysis.test.tsx` 수정 → AC-012·013.

### M4 — 증거와 범위 점검 (Priority Medium)
되돌림 실증(AC 대조 항목을 변경 전 상태로 되돌려 RED 재현 → 복원 → `git status --short`로 증명), 범위 점검(AC-015), 라이브 프로브 재실행(AC-014), dev 서버를 **재시작한 뒤** 라이브 확인(과거 메모: Fast Refresh가 낡은 effect를 보존해 변경이 미반영처럼 보인 사례가 있다). 대표종목 칸의 폭·줄바꿈도 이때 눈으로 본다(R6). 증거는 `.moai/state/verify/<session>/`에 둔다.

### M0 — 기준선 고정 (Priority High · 실행은 가장 먼저, 변경 0줄)
변경 **전에** 아래를 실행해 출력을 축자 저장하고 이후 델타 비교의 기준으로 쓴다.
- 백엔드: `"$PY" -m pytest tests/test_naver_theme_v2_parser.py tests/test_naver_theme_v2_service.py tests/test_naver_theme_v2_routes.py -q`
- 프론트: `npm --prefix frontend run test -- src/components/ThemeAnalysis`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`(변경 대상 폴더 범위의 개수 기록)
- `BASE=$(git rev-parse HEAD)`를 progress.md §E.2에 기록(범위 점검의 기준).
- `moai spec lint .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md`를 한 번 더 돌린다(plan 단계 결과는 progress.md §E.1).

## 위험

| # | 위험 | 근거 | 완화 |
|---|---|---|---|
| R1 | 결측이 `NaN`으로 응답에 실려 렌더 단계에서 터짐. 숫자 열만이 아니라 문자열 열(`top_stocks_preview`)도 대상 | 라이브러리 수준 확인(spec.md §1.4 M2·M3). 앱 수준은 미실행 | REQ-004(모든 필드), AC-003·009(RED 먼저) |
| R2 | 정렬에서 `null`이 0으로 둔갑해 양수·음수 사이에 끼어듦 | `ThemeAnalysis.tsx:68-69`, `:159` | REQ-006, AC-005(현행 결과 `['A','B','D','C']`) |
| R3 | `_records`가 V1 라우트 두 곳과 공유됨(`routers/themes.py:27-32`, `:43-47`) — 변환 범위가 V1 응답까지 넓어짐 | V1 응답에 `NaN`이 있으면 지금도 같은 이유로 터지므로 실제 악화는 없을 것으로 **추정**(미검증). 정수·문자열이 변하는 부작용이 있으면 V1에도 번짐 | AC-003 (4)가 `NaN` 없는 입력에서 출력 동일을 고정. V1 라우트 존재 시험(`test_v1_routes_unchanged`)은 그대로 통과해야 함. 부담스러우면 V2 라우트에서만 변환하는 별도 헬퍼로 바꾼다(같은 `routers/themes.py` 안이라 허용 목록은 그대로) |
| R4 | 낡은 캐시가 `0.00%`를 계속 보여 줌 | `ThemeAnalysis.tsx:34`, `:17` | REQ-010(`'v2'`), AC-012 |
| R5 | 3일 열과 모멘텀 열이 모두 `–`라 화면이 허전함 | 결정 Q1=A·Q2=a의 귀결 | 사용자가 받아들임(2026-12-02). 열 숨김은 범위 밖(spec.md §6) |
| R6 | 대표종목 칸이 이름 3개로 넓어지거나 줄바꿈됨 | 폭 미측정 | M4에서 라이브로 눈 확인. 문제면 이 SPEC을 바꾸지 않고 별도 카드로 다룬다 |
| R7 | 네이버 스키마가 또 바뀜(2026-10 전례, `parser.py:17`, `:60`) | 전례 있음 | `.get` 방어, AC-014 프로브를 재실행하면 키 변화를 조기에 잡는다 |
| R8 | **실현된 위험**: pandas 3.0.1은 문자열 열의 `None`을 `NaN`으로 바꾼다(재현함, spec.md §1.4 M2). 서비스 결과에서 비어 있는 대표종목은 `None`이 아니라 `NaN`이다. 버전에 따라 다를 수 있다는 점은 여전히 미측정 | 3.0.1만 측정 | AC-002·009가 `pd.isna(...)`로 판정하고, AC-003이 JSON `null`을 고정한다 |
| R9 | (해소) 3일 계산안의 미측정 4건 | Q1=A로 해당 없음 | — |
| R10 | depends_on 사전 점검이 `Implemented`를 미충족으로 읽어 run 진입이 멈춤 | 위 "run 사전 점검: depends_on" | v0.2.0에서 depends_on을 `SPEC-THEME-DISPLAY-UNIFY-001`(completed)로 좁혔다. 되돌릴 때는 override + 근거 로그 |
| R11 | 범위 이탈: V1 분석기·`service.py`·`MetricCell` 수정 유혹 | REQ-012·013, 위 "건드리지 않는 파일" | AC-015의 diff 점검 |
| R12 | 타입을 nullable로 바꾸면 `ThemeItem` 사용처가 깨짐 | 사용처 3곳(`ThemeAnalysis`, `ThemeDetailPanel`, `ThemeRankingTable`)을 grep으로 확인. `ThemeDetailPanel.tsx`는 `change_pct_3d`를 쓰지 않는다(소스 grep에서 일치 없음) | `typecheck` 델타 비교(AC-006) |

## 다른 카드와 겹칠 수 있는 파일

**카드 t36(가격 구조 배지)**는 `my_chart/db/weekly.py`, `frontend/src/components/ChartGrid/ChartCell.tsx`, 종목 표(`frontend/src/components/StockExplorer/StockTable.tsx`)를 건드린다고 전달받았다.

- **직접 겹침: 없음.** (1) 위 "수정 예정 파일 목록"에 세 파일이 하나도 없다. (2) 세 파일에서 이 SPEC의 식별자를 찾았다.
  ```
  grep -n 'ThemeRankingTable\|ThemeAnalysis\|naver_theme\|change_pct_3d\|top_stocks_preview\|momentum_score' \
    my_chart/db/weekly.py frontend/src/components/ChartGrid/ChartCell.tsx frontend/src/components/StockExplorer/StockTable.tsx
  ```
  → 출력 없음(v0.1.0 세션 직접 실행). 또 이 SPEC의 프론트 파일이 쓰는 `api/themes.ts`는 `ThemeDetailPanel`·`ThemeAnalysis`·`ThemeRankingTable` 세 곳만 import한다(grep 확인).
- **공유 의존(간접)**: `frontend/src/components/common/MetricCell.tsx`를 `ThemeRankingTable`·`ChartCell`·`StockTable` 등 9개 파일(운영 8, 시험 1)이 import한다(`grep -rln "common/MetricCell" frontend/src`). 이 SPEC은 `MetricCell`을 수정하지 않는다(REQ-013). t36이 `MetricCell`을 바꾸는지는 **확인하지 못했다** — 전달받은 t36 파일 목록에는 없다. 병합 전 `git diff --name-only`로 한 번 확인한다.
- **문서 겹침**: 두 카드가 sync 단계에서 `CHANGELOG.md`의 같은 `[Unreleased]` 구간을 건드린다. 전례가 있다 — `c8d6384 merge: t34에 main(t35 지수 일봉·시장 판단)을 받아 CHANGELOG 충돌을 정리한다`. sync 커밋 직전에 `main`을 받아 충돌 여부를 먼저 본다.
- **같은 화면의 선행 SPEC**: `SPEC-THEME-DISPLAY-UNIFY-001`(completed)이 같은 `ThemeRankingTable.tsx`를 고쳤다. 그 SPEC의 표시 시험(`ThemeRankingTable.display.test.tsx`)은 그대로 통과해야 한다.

## 알려진 갭

spec.md §1.6을 따른다. plan 단계에서 하지 않은 것: 프론트 시험·타입 검사·린트 실행(M0이 한다), 라우트 수준 `NaN` 재현, 대표종목 칸 폭 측정, depends_on 사전 점검 실행(run 단계가 한다). `moai spec lint`는 v0.2.0 작성 직후 실행했다(progress.md §E.1).
