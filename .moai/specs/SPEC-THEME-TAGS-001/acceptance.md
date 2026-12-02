# SPEC-THEME-TAGS-001 — 인수 기준 (acceptance.md)

> 이 문서는 검증 층이다. 각 항목은 `Given / When / Then` 형식이고, 명령 또는 관측으로 이진 판정한다. 요구사항(GEARS)은 spec.md §3의 `REQ-TTG-NNN`이 가진다.
> v0.2.0: 사용자 결정 Q1~Q6(2026-12-02, plan.md "결정 기록")을 반영해 가지를 하나로 정리했다. 인수 기준 15개(Tier M 상한 16), 번호 변화 없음. 고르지 않은 가지의 문장·되돌림·허용 행은 지웠다.

---

## §A 읽는 법과 규칙

1. **실행 환경.** 백엔드 명령은 `PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"`로 돌린다(워크트리에는 `.venv`가 없고 주 체크아웃의 `.venv`를 쓴다). 프런트 명령은 `npm --prefix frontend run <script> -- <경로>` 형태로 돌리고, 저장소 루트에서 `vitest`를 직접 부르지 않는다(`.claude/worktrees`의 시험까지 모여 가짜 실패가 난다).
2. **`[대조]`.** 수정 전 코드(또는 대조 대상 변경만 되돌린 코드)에서 **실제로 RED가 관측돼야** 한다. "시험을 썼다"가 아니라 "되돌렸을 때 RED를 봤다"로만 인정한다(lessons #9). 절차: 대조 대상 변경만 되돌림 → 해당 시험 실행, RED 출력 저장 → 복원 → GREEN → `git status --short`로 복원 증명. 단언의 양쪽(기대값과 실제값)을 같은 식에서 만들지 않는다. 가능하면 잔여 집합이 비었는지(차집합 = ∅)로 단언한다.
3. **`[불변]`.** 지금도 통과하고 수정 뒤에도 통과해야 하는 회귀 방지. RED가 없는 것이 정상이다.
4. **[HARD] 컨테이너 렌더 규칙.** 새 prop이나 새 응답 값을 화면까지 잇는 요구사항(REQ-TTG-012·013·014·015)의 인수 기준은 **그 값을 실제로 넘기는 부모 컨테이너 `StockExplorer`를 그려서** 확인한다. `AnalysisParamsProvider`·`DataLoadProvider`로 감싸 그린다. 대역(mock)으로 바꿔도 되는 것은 **API 모듈(`api/stage`, `api/themes`)과 화면에 들어가는 데 필요한 컨텍스트(`TabContext`, `SelectionContext`)뿐**이다. 종목 표의 조회는 `activeTab === 'stock-explorer'`일 때만 켜지고(`StockExplorer.tsx:44`) `TabContext`의 기본값은 `'chart-grid'`이므로(`TabContext.tsx:30`), 기존 선례처럼 `useTab`이 `activeTab: 'stock-explorer'`를 돌려주게 하고 `useSelection`도 대역으로 둔다(`StockExplorerPbgThresholds.test.tsx:14-24`). `useThemeTags`, `ThemeTagsCollectBar`, `StockTable`, `ThemeTags`는 대역으로 바꾸지 않는다. 자식 컴포넌트에 prop을 직접 넘기는 단위 시험은 보조일 뿐 이 기준을 채우지 못한다. 근거: 웨이브 3에서 `StockExplorer`가 `pbg_thresholds`를 `StockTable`에 넘기지 않은 결함이 자식 단위 시험을 모두 통과했다(`StockExplorerPbgThresholds.test.tsx:1-4`).
5. **밀폐.** 백엔드 시험은 네트워크를 쓰지 않는다(`requests.Session.get` 대역, 기존 `test_naver_theme_v2_crawler.py` 방식). 태그 저장 파일 위치 상수는 `tmp_path`로 바꿔 끼우고 운영 `Output/`·운영 DB를 열지 않는다. 기존 스냅샷 경로(`collect_and_analyze_v2`)를 부르는 시험은 `marketValue`가 빠진 종목이 있으면 운영 일봉 DB를 열므로(research.md C28), 그 모듈의 `enrich_market_cap`을 호출 기록 대역으로 바꾼다. 라우트 시험은 라우터만 붙인 `FastAPI()` 앱과 `with` 없는 `TestClient`로 돌려 lifespan을 띄우지 않으며, 수집 함수 자체는 대역으로 바꿔 시험 중 진짜 수집 스레드가 돌지 않게 한다.
6. **`[관측]`.** 현행 거동을 아직 읽지 못해 run 단계가 처음 관측해 기록한다. 기대와 다르면 코드 결함이 아니라 SPEC 전제의 변경으로 보고한다.
7. **증거 위치.** RED 출력, 되돌림 증거, 라이브 프로브 출력은 `.moai/state/verify/<session>/`에 둔다(`/tmp` 금지). 기준 커밋 `BASE`는 progress.md §E.2에 기록한 M0 시점의 `git rev-parse HEAD`다.
8. **재시도 간격.** 태그 조회가 공용 `useQuery`를 쓰면 실패 시 재시도 간격(기본 2/4/8초, research.md C26) 때문에 시험이 느려지므로, 가짜 타이머로 재시도를 끝까지 넘기거나 그 조회의 재시도 간격을 시험에서 비게 한다. 수집 상태의 되풀이 조회도 가짜 타이머로 넘긴다.
9. **수집 상태.** "상태"는 spec.md §3.0의 필드(`state`·`error_count`·`failure_reason` 등)로 단언한다. 문자열 문구로 단언하지 않는다.

---

## §B 시나리오

### AC-TTG-001 [대조] — 상세는 cursor를 끝까지 따라간다 (REQ-TTG-001)

- **Given** 한 테마의 상세 응답 대역 세 쪽: 1쪽(50종목, `hasNext=True`, `cursor="C1"`, `sectorInfo` 있음), 2쪽(50종목, `hasNext=True`, `cursor="C2"`, `sectorInfo` 없음), 3쪽(20종목, `hasNext=False`, `cursor` 없음). 세 쪽의 종목 코드는 서로 겹치지 않는 120개
- **When** 전수 수집이 그 테마를 받는다
- **Then** (1) 상세 요청이 정확히 3회이고 2·3번째 요청의 `cursor` 파라미터가 각각 `"C1"`, `"C2"`다. (2) 120개 코드 집합과 저장된 그 테마의 연결 코드 집합의 차집합이 양방향 모두 ∅다. (3) 어떤 요청도 `page` 값을 바꿔 다음 쪽을 받으려 하지 않는다
- 대조: cursor 따라가기를 되돌리면(1쪽만 받음) (1)(2)가 RED다

### AC-TTG-002 [대조] — 목록 전 쪽과 연결 내용 (REQ-TTG-001·002)

- **Given** 목록 대역 두 쪽(1쪽 `hasNext=True`·`cursor`, 2쪽 `hasNext=False`)에 테마 3개(A·B는 1쪽, C는 2쪽), 각 테마의 `risingCount`·`unchangedCount`·`fallingCount`. 상세 대역에서 종목 하나가 테마 A와 **2쪽에 있는 테마 C**에 함께 들고, 같은 쌍이 테마 B의 두 쪽에 겹쳐 온다. 테마 B의 2쪽은 `hasNext=True`·새 cursor인데 종목이 0개이고, 3쪽이 `hasNext=False`다
- **When** 전수 수집을 돌린다
- **Then** (1) 목록 요청이 2회다. (2) 각 연결이 6자리 종목 코드·테마 id·테마 이름·`members`(세 수의 합)를 가진다. (3) 겹쳐 온 쌍은 한 번만 기록된다. (4) A·C에 든 종목은 연결 2개(A, C)를 가진다. (5) 종목 코드 `"005930"`처럼 0으로 시작하는 코드가 숫자로 바뀌지 않는다. (6) 종목이 0개인 쪽은 연결을 더하지 않고 멈춤 조건도 아니다 — 테마 B의 3쪽까지 요청되고, 테마 B에 대한 오류 항목은 없다
- 대조: 2쪽 목록을 무시하게 되돌리면 테마 C가 빠져 (1)(4)가, 중복 제거를 빼면 (3)이, 빈 쪽에서 멈추게 하면 (6)이 RED다

### AC-TTG-003 [대조] — 끝나지 않거나 끊긴 cursor (REQ-TTG-003)

- **Given** (가) 매번 같은 `cursor="LOOP"`와 `hasNext=True`를 돌려주는 상세 대역, (나) 매번 새 cursor와 `hasNext=True`를 돌려주는 상세 대역, (다) 1쪽은 정상, 2쪽은 `hasNext=True`인데 `cursor`가 없는(또는 빈 문자열인) 상세 대역
- **When** 각 테마를 수집한다
- **Then** (가)는 같은 cursor가 두 번째로 온 시점에서, (나)는 테마당 쪽 수 상한에서, (다)는 cursor가 없는 쪽을 받은 시점에서 그 테마의 요청이 멈춘다. 세 경우 모두 이미 받은 연결은 남고, 그 테마 id가 적힌 오류 항목이 1개 생기며, 수집은 다음 테마로 넘어간다. 상한 값은 설정 상수 한 곳에서 읽는다(시험에 숫자를 옮겨 적지 않는다)
- 대조: 끊기 조건을 빼면 시험의 호출 수 상한 단언에서 RED다(시험이 대역의 응답 횟수에 상한을 걸어 무한 반복을 막는다). (다)는 "cursor 없음 → 멈춤" 조건을 빼면 cursor 없이 다시 요청해 1쪽을 또 받으므로 요청 수 단언이 RED다

### AC-TTG-004 [대조] — 일부 테마 실패 (REQ-TTG-004)

- **Given** 테마 3개 중 하나의 상세가 두 번 모두 5xx, 하나는 `isSuccess=false`
- **When** 전수 수집을 돌린다
- **Then** 성공한 테마의 연결은 모두 저장되고, 실패한 두 테마마다 `theme_id`·`stage`·`reason`을 가진 오류 항목이 하나씩 있으며, 수집 상태는 `state == "done"`이고 `error_count == 2`다
- 대조: 첫 실패에서 수집을 멈추게 되돌리면 RED다

### AC-TTG-005 [대조] — 실패한 수집은 이전 결과를 지우지 않는다 (REQ-TTG-005)

- **Given** 태그 저장 파일(`tmp_path` 아래)에 이전 결과(연결 N개, 완료 시각 T0)가 있다
- **When** (가) 목록 2쪽에서 예외가 난다 (나) 목록은 다 읽었지만 모든 상세가 실패해 연결이 0개다 (다) 목록이 `LIST_MAX_PAGES`(설정 상수에서 읽음)에 닿았는데 마지막 쪽이 아직 `hasNext=True`다
- **Then** 세 경우 모두 저장 파일이 바이트 단위로 이전과 같고(완료 시각 T0, 연결 N개), 수집 상태가 `state == "failed"`이고 `failure_reason`이 비어 있지 않다
- 대조: 실패해도 빈 결과(또는 읽은 만큼의 결과)를 저장하게 되돌리면 RED다. (다)는 상한 도달을 정상 종료로 보게 되돌리면 RED다

### AC-TTG-006 [대조] — 매너 간격, 단일 실행, 요청 처리 비차단 (REQ-TTG-006)

- **Given** 네이버 요청 시각을 `time.monotonic`으로 기록하는 `requests.Session.get` 대역. 시험 속도를 위해 `REQUEST_SLEEP_SECONDS`를 작은 양수(예: 0.05초)로 바꿀 수 있다. 단 (1) 이 시험 파일은 기존 서비스 시험의 autouse 고정구(간격을 0으로 바꿈, research.md C27)를 쓰거나 베끼지 않고, (2) 판정 전에 `assert config.REQUEST_SLEEP_SECONDS > 0`을 먼저 단언하며, (3) 간격 기준값은 그 시점의 설정 값에서 읽는다
- **When** (가) 두 스레드가 동시에 상세 요청을 각각 5회 낸다 (나) 수집이 도는 중에 수집 시작을 한 번 더 요청한다 (다) 수집이 충분히 길게 돌도록 테마 수를 잡고(예: 테마 40개) 수집을 시작한 뒤, 수집이 도는 중에 기존 v2 스냅샷 경로를 quick 모드(`collect_and_analyze_v2(skip_details=True)`)로 부른다
- **Then** (가) 기록된 모든 연속 두 요청의 간격이 `REQUEST_SLEEP_SECONDS` 이상이다. (나) 두 번째 시작은 새 수집을 만들지 않고 상태가 `state == "running"`임을 돌려주며, 네이버 요청 총수는 수집 한 번 분량이다. (다) 수집 시작 호출은 수집이 끝나기 전에 돌아오고(돌아온 직후 상태가 `running`), 스냅샷 호출도 수집이 끝나기 전에 돌아온다(돌아온 직후 수집 상태가 여전히 `running`). 스냅샷 쪽 요청들도 (가)의 간격 조건을 지킨다
- 대조: 간격 잠금을 되돌리면 (가)가, 단일 실행 확인을 빼면 (나)가 RED다. (다)는 두 가지를 각각 되돌려 본다 — 수집을 시작한 호출 안에서 동기로 돌리게 하면 시작 호출이 수집 끝에 돌아와 RED, 간격 잠금을 요청 하나가 아니라 수집 전체 동안 잡게 하면 스냅샷이 수집 끝에 돌아와 RED다. (가)가 되돌린 코드에서도 우연히 통과하면 대조로 인정하지 않고 그 사실을 기록한다

### AC-TTG-007 [불변] — 기존 스냅샷·quick 경로 무변경 (REQ-TTG-007)

- **Given** 목록 대역(테마 25개)과 상세 대역(모든 테마 `hasNext=True`, `cursor` 있음). 상세 대역의 모든 종목은 `marketValue`를 가진다. 서비스 모듈의 `enrich_market_cap`을 호출 기록 대역으로 바꿔 운영 일봉 DB(`DAILY_DB_PATH`)를 열지 않게 한다(§A-5)
- **When** `collect_and_analyze_v2()`와 `collect_and_analyze_v2(skip_details=True)`를 각각 부른다
- **Then** 상세 요청은 전자가 상위 20 테마당 1회씩 정확히 20회, 후자가 0회이고, 모든 상세 요청의 파라미터가 BASE 시점과 같다(`cursor` 없음, `page=1`, `pageSize=50`). 두 결과의 `themes`·`stocks`·`leaders`·`multi_theme_stocks` 열 집합과 값이 BASE 시점의 같은 입력 결과와 같다. `enrich_market_cap` 대역의 호출 기록은 0회다
- 확인 방법: 같은 시험을 BASE 코드에서 먼저 돌려 GREEN을 기록하고(기준선), 수정 뒤 다시 GREEN을 기록한다. 기존 스냅샷의 50개 잘림은 사용자 결정 Q6에 따라 그대로 남는 것이 정상이다

### AC-TTG-008 [대조] — 한 단위 파일 저장, 재시작 뒤 유지, 운영 DB 읽기 전용 (REQ-TTG-008·009)

- **Given** 태그 저장 파일 위치 상수를 `tmp_path` 아래 경로로 바꿔 끼운다
- **When** (가) 수집이 끝나 저장한다 (나) 저장 도중 쓰기에서 예외가 나게 한다(쓰기 대역이 내용의 앞 절반만 쓴 뒤 예외를 던진다) (다) 저장 모듈을 새로 불러온 뒤(재시작 흉내) 읽는다 (라) 아래 명령을 실행하고, 수집·저장 시험이 도는 동안 `sqlite3.connect`를 감싼 대역으로 연결 모드를 기록한다
  ```bash
  git diff "$BASE" HEAD -- backend/services/naver_theme_v2/ backend/routers/themes.py | grep -nE '^\+.*(sqlite3\.connect|INSERT|UPDATE|CREATE TABLE|DELETE FROM)'
  ```
- **Then** (가) 읽은 결과가 완료 시각·읽은 테마 수·연결 수·오류 항목·연결을 모두 담는다. (나) 저장 파일이 쓰기 전과 바이트 단위로 같고(반쯤 쓴 내용이 보이지 않는다), 같은 폴더에 남은 임시 파일이 없다. (다) (가)의 결과가 그대로 읽힌다. (라) 명령 출력이 없거나, 출력의 모든 줄이 `mode=ro` URI를 쓰는 `sqlite3.connect`이다(쓰기 SQL 줄은 0개). 그리고 대역이 쓰기 모드 연결을 한 번도 기록하지 않는다
- 대조: 임시 이름 → 바꿔 끼우기를 빼고 저장 파일에 제자리 쓰기로 되돌리면 (나)가 RED다

### AC-TTG-009 [대조] — 태그·수집 엔드포인트 (REQ-TTG-011·015)

- **Given** 라우터만 붙인 앱(§A-5), 태그 저장 파일 위치는 `tmp_path`, 수집 함수는 호출 기록 대역. (가) 저장된 결과(종목 2개, 그중 하나는 테마 3개) (나) 아무것도 저장되지 않음 (다) 수집 상태가 `idle` (라) 수집 상태가 `running`
- **When** (가)(나)에서 태그 읽기 엔드포인트를, (다)(라)에서 수집 시작 엔드포인트를 부르고, 이어 수집 상태 엔드포인트를 부른다
- **Then** (가) 200이고 종목 코드별로 묶인 테마 목록(각 테마의 id·이름·`members`)과 수집 상태(§3.0의 `finished_at`·`error_count` 포함)가 있다. 응답에 `NaN`이 없다. (나) 200이고 빈 결과다(오류 응답이 아니다). (다) 202이고 본문 상태가 `running`이며 수집 함수 호출 기록이 1회다. (라) 202이고 본문 상태가 `running`이며 수집 함수 호출 기록이 늘지 않는다. 어느 경우에도 409가 아니다. 상태 엔드포인트는 연결 목록 없이 §3.0 필드만 돌려준다
- 대조: 저장이 없을 때 404·500을 내게 되돌리면 (나)가, 이미 수집 중일 때 409를 내게 하면 (라)가 RED다

### AC-TTG-010 [대조] — 컨테이너에서 행까지 태그가 이어진다 (REQ-TTG-012·014)

- **Given** §A-4대로 `StockExplorer`를 그린다. `api/stage` 대역은 종목 2개(`"005930"`·`"311690"`)를 돌려주고, `api/themes`의 태그 읽기 대역은 `"311690"`에 테마 3개(이름 `가테마`·`나테마`·`다테마`, `members` 각각 30·12·90)를, `"005930"`에는 아무것도 돌려주지 않는다(저장은 있음, 완료 시각 있음)
- **When** 컨테이너를 그리고 두 응답을 기다린다
- **Then** 표(`data-testid="stock-table"`) 안 `"311690"` 행에 `나테마`와 `가테마`가 이 순서로 보이고, `+1`이 보이며, `다테마`는 행 본문에 보이지 않는다. `"005930"` 행의 태그 자리는 `MISSING_TEXT`다. 단언은 행 단위(`within(row)`)로 한다
- 대조: `StockExplorer.tsx`의 `<StockTable … themeTags={themeTags}>` 전달 줄(plan.md §6.1 #5)만 지우면 `StockTable`이 태그 자리를 그리지 않아(plan.md §6.2) `나테마`·`+1`·`MISSING_TEXT` 단언이 모두 RED다. 행 컴포넌트에 prop을 직접 넘기는 시험은 이 항목을 채우지 못한다

### AC-TTG-011 [대조] — 개수·순서·생략 표기·툴팁 (REQ-TTG-012)

- **Given** §A-4대로 `StockExplorer`를 그린다. 한 종목에 테마 4개(`members` 각각 145, 18, 40, 18, 이름은 서로 다르며 18인 두 테마의 이름은 `B테마`·`A테마`)와 완료 시각 `2026-12-02T15:30:00`
- **When** 컨테이너를 그린다
- **Then** 보이는 이름이 정확히 2개이고 `A테마`, `B테마` 순이다(소속 종목 수 오름차순, 같으면 이름순). 나머지는 `+2`로 보인다. 태그의 툴팁(`title`)에 테마 4개의 이름이 모두 있고 완료 시각이 있다
- 대조: 정렬을 빼면 순서 단언이, 같은 수에서 이름순을 빼면 `A테마`/`B테마` 순서 단언이, `+k`를 빼면 `+2` 단언이, 툴팁 내용을 빼면 툴팁 단언이 RED다

### AC-TTG-012 [대조] — 결측의 세 경우와 조회 실패 격리 (REQ-TTG-013)

- **Given** §A-4대로 `StockExplorer`를 그린다. (가) 태그 읽기 응답이 빈 결과(저장 없음) (나) 저장은 있으나 그 종목의 연결 없음 (다) 태그 읽기 API가 예외를 던짐. 재시도 간격은 §A-8대로 넘긴다
- **When** 각 경우 컨테이너를 그린다
- **Then** 세 경우 모두 태그 자리에 `MISSING_TEXT`(`'–'`)가 보이고 툴팁이 각 원인(수집 전 / 속한 테마 없음 / 불러오기 실패)을 구분한다. (다)에서도 종목 이름·코드 등 나머지 칸과 수집 막대가 그려진다. 이 변경이 더한 운영 소스 줄에 결측 글리프 문자 리터럴(`'–'`, `'-'`, `'N/A'`)이 없다 — 시험 파일은 git 경로 제외로 뺀다
  ```bash
  git diff "$BASE" HEAD -- frontend/src ':(exclude)*/__tests__/*' | grep -nE "^\+.*['\"](–|-|N/A)['\"]"
  # 기대: 출력 없음(rc=1)
  ```
- 대조: (다)는 태그 조회 오류를 화면 수준 오류 분기(종목 표 조회 실패와 같은 분기)로 합치게 되돌리면 표가 사라져 "나머지 칸이 그려진다"가 RED다. 리터럴 검사는 운영 소스에 `'–'`를 직접 쓰게 되돌리면 출력이 생겨 RED다

### AC-TTG-013 [대조] — 버튼을 누를 때만 수집 (REQ-TTG-015)

- **Given** §A-4대로 `StockExplorer`를 그린다. `api/themes`의 수집 시작·수집 상태·태그 읽기 함수는 호출 기록 대역이다. 시작 대역은 `state: "running"`을 돌려주고, 상태 대역은 처음 두 번 `running`, 그 뒤 `done`(새 완료 시각)을 돌려준다. 되풀이 조회는 §A-8대로 가짜 타이머로 넘긴다
- **When** (가) 화면을 그리고 기다린다 (나) "테마 태그 새로 받기" 버튼을 누른다 (다) 수집 중에 버튼을 다시 누르려 한다 (라) 상태가 `done`으로 바뀐다
- **Then** (가) 수집 시작 호출 0회. (나) 시작 호출 1회, 진행 중 표시가 보인다. (다) 버튼이 비활성이고 시작 호출이 1회 그대로다. (라) 새 완료 시각이 보이고 태그 읽기 호출이 1회 늘며, 그 뒤 타이머를 더 넘겨도 상태 조회 호출 수가 늘지 않는다. "DB update already in progress" 문구가 어디에도 보이지 않는다
- 대조: 마운트 때 수집을 시작하게 되돌리면 (가)가, 완료 뒤 태그를 다시 읽지 않게 하면 (라)의 태그 읽기 단언이, 완료 뒤에도 상태 조회를 계속하게 하면 (라)의 조회 수 단언이 RED다

### AC-TTG-014 [관측] — 라이브 cursor 사슬 프로브 (읽기 전용 GET 최대 10회, 서버 불필요) (spec.md 가정 A2·A3)

- **Given** 네이버 모바일 목록·상세 엔드포인트와 운영 헤더(`config.py:9-14`와 같은 값)
- **When** 아래 스크립트를 한 번 돌린다(목록 최대 6회 + 상세 최대 4회, 호출 사이 1.0초)
  ```bash
  PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"
  "$PY" -I - <<'EOF'
  import time, requests
  H = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
       "Referer": "https://m.stock.naver.com/domestic/home/theme/daily", "Accept": "application/json"}
  B = "https://m.stock.naver.com/front-api"
  calls = 0
  def get(path, params):
      global calls
      if calls: time.sleep(1.0)
      calls += 1
      r = requests.get(B + path, params=params, headers=H, timeout=10)
      assert r.status_code == 200 and "application/json" in r.headers.get("Content-Type", ""), (r.status_code, r.headers.get("Content-Type"))
      return r.json()["result"]
  members, cur = {}, None
  for _ in range(6):
      p = {"sectorType": "theme", "businessDayCategory": "daily", "sectorSortType": "CHANGE_RATE", "nationType": "domestic", "pageSize": 50}
      if cur: p["cursor"] = cur
      res = get("/stock/sectors/all", p)
      for s in res["sectors"]:
          members[str(s["code"])] = s["risingCount"] + s["unchangedCount"] + s["fallingCount"]
      cur = res.get("cursor") if res.get("hasNext") else None
      if not cur: break
  tid = max(members, key=members.get)
  codes, seen, cur, pages, ended = [], set(), None, 0, False
  for _ in range(4):
      p = {"sectorType": "theme", "sectorCode": tid, "sectorSortType": "CHANGE_RATE", "pageSize": 50}
      if cur: p["cursor"] = cur
      res = get("/domestic/sector/item/list", p)
      pages += 1
      codes += [i["itemCode"] for i in res["items"]]
      if not res.get("hasNext"): ended = True; break
      cur = res.get("cursor")
      if not cur or cur in seen: break
      seen.add(cur)
  uniq = set(codes)
  bad = sorted(c for c in uniq if not (len(c) == 6 and c.isdigit()))
  print(f"calls={calls} themes={len(members)} theme={tid} members={members[tid]} pages={pages} ended={ended} items={len(codes)} unique={len(uniq)} non6digit={bad[:5]}")
  print("PROBE", "PASS" if ended and len(uniq) == len(codes) == members[tid] else "FAIL")
  EOF
  ```
- **Then** 출력 전체를 증거로 남긴다. `PROBE PASS`면 가정 A2(사슬이 끝나고 개수가 `members`와 같다)가 오늘 성립한다. `FAIL`이면 어느 값이 다른지(끝나지 않음 / 중복 / 개수 차이)를 기록하고 REQ-TTG-003의 끊기가 그 상황을 덮는지 확인한다. `non6digit`가 비어 있지 않으면 가정 A3의 예외로 기록한다
- 주의: 호출은 최대 10회로 스크립트가 강제한다. 다시 돌리지 않는다. 서버·앱을 띄우지 않으며 운영 DB·테마 캐시를 건드리지 않는다

### AC-TTG-015 [불변] — 테마 캐시 설계·갱신 버튼·결정 밖 화면·V1·결측 정본 무변경과 범위 점검 (REQ-TTG-007·010·011·012·016)

- **Given** M0 기준선
- **When** 아래와 §C.4의 세 명령을 실행하고 테마 탭·종목 표 시험을 돌린다
  ```bash
  # (가) 금지 파일 — 출력이 없어야 한다(§C.3와 같은 목록)
  git diff --name-only "$BASE" HEAD -- backend/services/naver_theme/ frontend/src/components/common/MetricCell.tsx frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx backend/services/naver_theme_v2/service.py frontend/src/components/ChartGrid/ChartCell.tsx frontend/src/components/ChartGrid/ChartGrid.tsx frontend/src/components/AnalysisModal.tsx backend/services/stage_service.py backend/schemas/stage.py frontend/src/types/stage.ts frontend/src/components/StockExplorer/stockTableColumns.ts backend/services/db_service.py frontend/src/api/client.ts
  # (나) 테마 캐시 키가 운영 소스 변경에 새로 나타나지 않는다 — 출력이 없어야 한다
  git diff "$BASE" HEAD -- frontend/src ':(exclude)*/__tests__/*' | grep -n 'theme-analysis-cache'
  # (다) 테마 탭 시험(캐시 키·항목 모양·갱신 버튼 동작·안내 문구를 지키는 기존 시험)과 종목 표 시험
  npm --prefix frontend run test -- src/components/ThemeAnalysis src/api/__tests__/themes.test.ts src/components/StockExplorer
  ```
- **Then** (가) 출력 없음. (나) 출력 없음(rc=1). (다) 전부 GREEN이고 시험 개수가 M0 기준선 이상이다. §C.4 세 명령이 기대 출력과 같다

---

## §C 범위 점검(변경 허용 목록)

run이 끝났을 때 변경된 파일은 plan.md §3.1 "허용 파일"과 아래 허용 목록 안에 있어야 한다. **두 목록은 같다(22행).** `CHANGELOG.md`는 sync 단계가 쓰므로 허용 목록에 있다. v0.1.1에서 지운 가지별 행은 plan.md §3.2에 있다.

### §C.1 허용

| # | 경로 |
|---|---|
| 1 | `backend/services/naver_theme_v2/crawler.py` |
| 2 | `backend/services/naver_theme_v2/parser.py` |
| 3 | `backend/services/naver_theme_v2/config.py` |
| 4 | `backend/services/naver_theme_v2/stock_tags.py` (신규) |
| 5 | `backend/routers/themes.py` |
| 6 | `tests/test_naver_theme_v2_crawler.py` |
| 7 | `tests/test_naver_theme_v2_parser.py` |
| 8 | `tests/test_naver_theme_v2_stock_tags.py` (신규) |
| 9 | `tests/test_naver_theme_v2_service.py` |
| 10 | `tests/test_naver_theme_v2_routes.py` |
| 11 | `frontend/src/api/themes.ts` |
| 12 | `frontend/src/api/__tests__/themes.test.ts` |
| 13 | `frontend/src/components/common/ThemeTags.tsx` (신규) |
| 14 | `frontend/src/components/common/__tests__/ThemeTags.test.tsx` (신규, 보조 시험) |
| 15 | `frontend/src/components/StockExplorer/StockExplorer.tsx` |
| 16 | `frontend/src/components/StockExplorer/StockTable.tsx` |
| 17 | `frontend/src/components/StockExplorer/__tests__/StockExplorerThemeTags.test.tsx` (신규) |
| 18 | `frontend/src/components/StockExplorer/useThemeTags.ts` (신규) |
| 19 | `frontend/src/components/StockExplorer/ThemeTagsCollectBar.tsx` (신규) |
| 20 | `frontend/src/styles/global.css` |
| 21 | `CHANGELOG.md` (sync) |
| 22 | `.moai/specs/SPEC-THEME-TAGS-001/**` |

### §C.2 (비움)

v0.1.1의 선택지별 표는 결정으로 하나로 합쳐져 §C.1에 들어갔다.

### §C.3 금지

| 경로 | 이유 |
|---|---|
| `backend/services/naver_theme/**` (V1) | REQ-TTG-016 |
| `frontend/src/components/common/MetricCell.tsx` | REQ-TTG-016 |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | REQ-TTG-010 [HARD], 사용자 결정 Q2 |
| `backend/services/naver_theme_v2/service.py` | 사용자 결정 Q6, REQ-TTG-007 |
| `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/ChartGrid/ChartGrid.tsx`, `frontend/src/components/AnalysisModal.tsx` | 사용자 결정 Q3 |
| `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts` | 사용자 결정 Q5 |
| `frontend/src/components/StockExplorer/stockTableColumns.ts` | 사용자 결정 Q4 |
| `backend/services/db_service.py` | 사용자 결정 Q2 |
| `frontend/src/api/client.ts` | plan.md §3.3 |
| `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py` | 카드 t37 소유 |
| 다른 SPEC 폴더(`.moai/specs/SPEC-*` 중 이 SPEC 밖) | 다른 SPEC 문서 |

### §C.4 명령

```bash
ALLOW='^(backend/services/naver_theme_v2/(crawler|parser|config|stock_tags)\.py|backend/routers/themes\.py|tests/test_naver_theme_v2_(crawler|parser|stock_tags|service|routes)\.py|frontend/src/api/themes\.ts|frontend/src/api/__tests__/themes\.test\.ts|frontend/src/components/common/ThemeTags\.tsx|frontend/src/components/common/__tests__/ThemeTags\.test\.tsx|frontend/src/components/StockExplorer/(StockExplorer|StockTable|ThemeTagsCollectBar)\.tsx|frontend/src/components/StockExplorer/useThemeTags\.ts|frontend/src/components/StockExplorer/__tests__/StockExplorerThemeTags\.test\.tsx|frontend/src/styles/global\.css|CHANGELOG\.md|\.moai/specs/SPEC-THEME-TAGS-001/.*)$'

# (1) 허용 목록 밖 변경 — 출력이 없어야 한다
git diff --name-only "$BASE" HEAD | grep -vE "$ALLOW"

# (2) 금지 경로 — 출력이 없어야 한다(AC-TTG-015 (가)와 같은 목록 + t37 파일)
git diff --name-only "$BASE" HEAD -- backend/services/naver_theme/ frontend/src/components/common/MetricCell.tsx frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx backend/services/naver_theme_v2/service.py frontend/src/components/ChartGrid/ChartCell.tsx frontend/src/components/ChartGrid/ChartGrid.tsx frontend/src/components/AnalysisModal.tsx backend/services/stage_service.py backend/schemas/stage.py frontend/src/types/stage.ts frontend/src/components/StockExplorer/stockTableColumns.ts backend/services/db_service.py frontend/src/api/client.ts my_chart/db/weekly.py my_chart/analysis/sector_advanced.py

# (3) 커밋되지 않은 변경 — 런타임 잡음을 걸러낸 뒤 이 SPEC 밖 경로가 없어야 한다
git status --short | grep -vE '^(.M|\?\?|M.|A.) (\.moai/(state|logs|harness)/|\.moai/lessons-inbox\.jsonl|\.claude/agent-memory/)' | grep -v 'SPEC-THEME-TAGS-001'
```

- 기대: 세 명령 모두 출력 없음. 워크트리에 처음부터 있던 ` M .moai/state/session-memo.md`, `?? .moai/harness/`, `?? .moai/logs/`, `?? .moai/lessons-inbox.jsonl`은 (3)의 필터가 걸러낸다. (3)의 상태 두 글자는 `git status --short`의 XY 칸이다(`.M` = 작업 트리 수정, `M.`·`A.` = 스테이징된 수정·추가).
- `ALLOW`의 경로 22개는 §C.1의 22행과 하나씩 대응한다(행 22는 폴더 전체).
- (1)에 목록 밖 파일이 나오면 되돌리거나, 사유를 적어 blocker로 보고해 plan.md §3을 먼저 갱신한다(manager-develop은 SPEC 본문을 고치지 않는다).

---

## §D 요구사항 ↔ 인수 기준 추적

| 요구사항 | 인수 기준 |
|---|---|
| REQ-TTG-001 | AC-TTG-001, AC-TTG-002 |
| REQ-TTG-002 | AC-TTG-002 |
| REQ-TTG-003 | AC-TTG-003, AC-TTG-002 (6) 빈 쪽 (+ AC-TTG-014 관측) |
| REQ-TTG-004 | AC-TTG-004 |
| REQ-TTG-005 | AC-TTG-005 |
| REQ-TTG-006 | AC-TTG-006 |
| REQ-TTG-007 | AC-TTG-007, AC-TTG-015 (가) |
| REQ-TTG-008 | AC-TTG-008 |
| REQ-TTG-009 | AC-TTG-008 (라) |
| REQ-TTG-010 | AC-TTG-015 |
| REQ-TTG-011 | AC-TTG-009, AC-TTG-015 (가) (stage 응답 무변경) |
| REQ-TTG-012 | AC-TTG-010, AC-TTG-011, AC-TTG-015 (가) (다른 화면 무변경) |
| REQ-TTG-013 | AC-TTG-012 |
| REQ-TTG-014 | AC-TTG-010 (컨테이너 렌더, §A-4) |
| REQ-TTG-015 | AC-TTG-013, AC-TTG-009 (다)(라) |
| REQ-TTG-016 | AC-TTG-015 |

가정 A2·A3은 AC-TTG-014가 관측한다. 모든 요구사항이 인수 기준을 하나 이상 가진다.

---

## §E 가장자리 경우와 완료 정의

### 가장자리 경우

- 소속 종목이 정확히 50개인 테마: 1쪽에 `hasNext=False`가 오면 한 번으로 끝난다. `hasNext=True`인데 다음 쪽에 종목이 없으면, 그 쪽은 연결을 더하지 않을 뿐 멈춤 조건이 아니며 REQ-TTG-001·003대로 처리한다 — cursor가 있으면 계속 따라가고, cursor가 없거나 되풀이되거나 쪽 수 상한에 닿으면 REQ-TTG-003의 오류 항목을 남긴다(AC-TTG-002 (6), AC-TTG-003).
- `hasNext=True`인데 `cursor`가 없거나 빈 문자열인 상세 쪽: 그 테마의 요청을 멈추고, 받은 연결은 남기며, 오류 항목 1개를 남긴다(REQ-TTG-003, AC-TTG-003 (다)).
- 같은 테마에서 받은 종목 수가 `members`보다 많거나 같은 cursor가 되풀이됨: 개수 초과만으로는 멈추지 않고, 되풀이는 같은 cursor 확인으로, 그 밖의 끝없는 사슬은 테마당 쪽 수 상한으로 끝난다(REQ-TTG-003).
- 목록이 `LIST_MAX_PAGES`에 닿았는데 아직 `hasNext=True`: 목록 전체를 못 읽은 것이므로 수집 실패(`state == "failed"`)이고 이전 결과를 지킨다(REQ-TTG-005, AC-TTG-005 (다)).
- cursor로 받은 쪽에는 `sectorInfo`가 없다(research.md §1.2). 테마 이름은 목록에서 가져오므로 영향이 없어야 한다.
- 종목 표에 없는 코드(ETF·KRX 밖 등): 저장은 하되 화면에는 표에 있는 종목만 그린다.
- 수집 중 서버가 재시작됨: 이전 결과 파일이 그대로 남고 수집 상태는 `idle`로 돌아온다. 화면의 상태 조회는 `idle`을 받으면 되풀이를 멈춘다(REQ-TTG-005·008·015).
- 종목의 테마가 정확히 2개: `+k`를 보이지 않는다. 1개면 하나만 보인다.
- 테마 이름에 쉼표·괄호가 있다(예: `코리아 밸류업 지수(Korea Value-up Index)`): 이음 문자로 나누지 않고 목록으로 다룬다.
- 같은 테마가 목록 두 쪽에 겹쳐 오면 한 번만 센다(테마 id 기준).
- stage 응답이 오기 전(로딩·오류 화면)에는 수집 막대가 보이지 않는다(plan.md §6.1).

### 품질 기준

- 개발 방식 TDD(`quality.yaml:4`): 각 `[대조]` 항목의 RED 출력을 먼저 남긴 뒤 구현한다.
- 백엔드: 이 SPEC이 건드린 시험 파일 전체가 GREEN. 새 모듈 `stock_tags.py` 커버리지 85% 이상(`coverage run --source=backend -m pytest <files>`로 측정, lessons #9의 수집 함정 참고).
- 프런트: `src/components/StockExplorer`, `src/components/common`, `src/api` 시험 전체가 GREEN, `typecheck`·`lint`가 M0 기준선 이하.
- 결측 글리프는 `MISSING_TEXT`뿐이다.

### 완료 정의 (Definition of Done)

- [ ] AC-TTG-001~015가 각각 관측된 명령 출력으로 PASS(`[대조]`는 되돌림 RED 출력 포함, AC-TTG-014는 출력 전체 기록)
- [ ] §C.4 세 명령이 기대 출력과 같음
- [ ] M0 기준선 대비 델타(시험 개수, `typecheck`·`lint` 개수)를 progress.md §E.2에 기록
- [ ] 병합 뒤 화면 확인(리더): dev 서버를 **재시작한 뒤** 종목 표에서 "테마 태그 새로 받기"를 1회 눌러 수집 → 진행 표시 → 완료 시각 갱신 → 이름 아래 태그 2개와 `+k`, 툴팁에 전체 목록과 완료 시각. 테마 탭 갱신은 이전과 같이 약 30초로 동작. 추가로 수집이 도는 동안 테마 탭 갱신을 1회 눌러 걸린 시간과 다른 화면의 응답 여부를 기록한다(plan.md 위험 R11). 스크린샷·관측 문장을 progress.md에 남긴다
- [ ] `moai spec lint`가 이 SPEC에 오류 0
- [ ] `CHANGELOG.md` `[Unreleased]` 항목은 sync가 작성(카드 t38 표기). 기존 스냅샷의 50개 잘림은 알려진 한계로 적는다(사용자 결정 Q6)
- [ ] `status`는 run 진입 시 `in-progress`, sync 완료 시 `completed`로 각 단계 담당이 전환(이 문서의 작성자는 `draft`만 쓴다)
