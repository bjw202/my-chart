# SPEC-THEME-TAGS-001 — 조사 기록 (research.md)

칸반 카드 t38(S9-I13, 종목→테마 태그)의 근거 자료다. 2026-12-02에 읽기 전용으로만 조사했다. 테마 캐시·운영 DB에는 쓰지 않았고, 개발 서버(launch-dev.sh·uvicorn·vite)는 띄우지 않았다. 네이버 라이브 호출은 오케스트레이터가 한 두 번의 프로브(§1)뿐이며, 이 문서를 쓰는 동안에는 네이버를 다시 부르지 않았다.

코드 인용은 이 워크트리(브랜치 `WT-stock-theme-tags`, HEAD `96fedf0`)에서 직접 읽어 확인했다. v0.2.0 시점의 HEAD는 `305fa9d`이지만 그 사이 바뀐 파일은 `.moai/` 아래뿐이라(`git diff --name-only 96fedf0 305fa9d | grep -v '^.moai/'` → 출력 없음) 줄 번호가 그대로 맞다. 각 행의 마지막 열 명령으로 다시 확인할 수 있다(lessons #10).

## 1. 라이브 프로브 (오케스트레이터 실행, 2026-12-02, 출력 그대로)

### 1.1 프로브 1 — 목록 엔드포인트 전 페이지

- 요청: `GET https://m.stock.naver.com/front-api/stock/sectors/all`
- 파라미터: `sectorType=theme`, `businessDayCategory=daily`, `sectorSortType=CHANGE_RATE`, `nationType=domestic`, `pageSize=50`, 둘째 페이지부터 직전 응답의 `cursor`
- 헤더: `backend/services/naver_theme_v2/config.py`와 같은 모바일 UA·Referer
- 간격: 호출 사이 1.0초
- `members` = 목록 응답의 테마별 `risingCount + unchangedCount + fallingCount`

```
page=1 status=200 sectors=50 hasNext=True
page=2 status=200 sectors=50 hasNext=True
page=3 status=200 sectors=50 hasNext=True
page=4 status=200 sectors=50 hasNext=True
page=5 status=200 sectors=50 hasNext=True
page=6 status=200 sectors=15 hasNext=False
calls=6 elapsed=5.8s themes=265 unique_codes=265
members: sum=6559 min=2 median=18 max=145 >50=28 >100=3
largest: [('27', '자동차부품', 145), ('64', '2차전지', 143), ('111', '지주사', 126), ('568', '코리아 밸류업 지수(Korea Value-up Index)', 99), ('12', '반도체 장비', 98), ('227', '전기차', 97), ('110', '화장품', 95), ('175', '의료기기', 95)]
topItems len set: [2, 3]
```

### 1.2 프로브 2 — 상세 엔드포인트 (5회, 호출 사이 1초)

- 요청: `GET https://m.stock.naver.com/front-api/domestic/sector/item/list`
- 파라미터: `sectorType=theme`, `sectorSortType=CHANGE_RATE`, `sectorCode`, `page`, `pageSize`, 선택적으로 `cursor`

```
code=27 list_n=145 page=1 pageSize=50 cursor=N status=200 isSuccess=True items=50 result_keys=['cursor', 'hasNext', 'items', 'sectorInfo'] hasNext=True cursor_out='MTIzNzAw'
code=27 list_n=145 page=2 pageSize=50 cursor=N status=200 isSuccess=True items=50 result_keys=['cursor', 'hasNext', 'items', 'sectorInfo'] hasNext=True cursor_out='MTIzNzAw'
  page2 overlaps page1: 50 of 50
code=27 list_n=145 page=1 pageSize=100 cursor=N status=200 isSuccess=True items=50 result_keys=['cursor', 'hasNext', 'items', 'sectorInfo'] hasNext=True cursor_out='MTIzNzAw'
  pageSize=100 unique codes: 50
code=27 list_n=145 page=1 pageSize=50 cursor=Y status=200 isSuccess=True items=50 result_keys=['cursor', 'hasNext', 'items'] hasNext=True cursor_out='MDExMjEw'
  cursor page overlaps page1: 0 of 50
code=470 list_n=18 page=1 pageSize=50 cursor=N status=200 isSuccess=True items=18 result_keys=['hasNext', 'items', 'sectorInfo'] hasNext=False cursor_out=None
  sample item: {'itemCode': '311690', 'name': 'CJ 바이오사이언스', 'marketType': 'KOSDAQ', 'stockExchangeType': 'KRX', 'fluctuationsRatio': '4.82', 'description': '마이크로바이옴 전문 업체. …(생략)'}
  sectorInfo keys: ['changeRate', 'sectorDescription', 'sectorName']
```

### 1.3 프로브가 말해 주는 것 (오케스트레이터 결론, 이 문서가 받아들인 범위)

- 상세 응답은 한 번에 최대 50종목을 준다. `page`는 무시되고(2쪽 요청이 1쪽과 50개 모두 겹침), `pageSize`를 50보다 크게 줘도 50개로 잘린다.
- 다음 쪽은 `result.cursor`를 되돌려 보낼 때만 온다(겹침 0). cursor로 받은 쪽에는 `sectorInfo`가 없다.
- 지금의 `fetch_theme_detail`은 `page=1, pageSize=50`만 보내고(§3 C1), 서비스는 `hasNext`·`cursor`를 따르지 않는다(§3 C2·C3). 그래서 **소속 종목이 50개를 넘는 테마는 지금의 v2 스냅샷에서 조용히 50개로 잘린다.** 오늘 기준 265개 중 28개 테마가 해당한다.
- 이 잘림은 이 SPEC 이전부터 있던 결함이다. 상위 20 테마에 큰 테마가 들어오면 그 테마의 주도주(`leaders`)와 멀티테마 종목(`multi_theme_stocks`)이 50종목만 보고 계산된다. 기존 스냅샷은 고치지 않고 후속 카드로 넘긴다(사용자 결정 Q6, 2026-12-02, plan.md 결정 기록). 새 종목→테마 수집 경로만 cursor를 끝까지 따른다.

### 1.4 프로브로도 확인되지 않은 것

- cursor 사슬이 늘 `hasNext=False`로 끝나는지, 끝까지 따라가면 정확히 `members`개가 모이는지는 모른다. 테마 27은 2쪽(100개)까지만 봤다. 145개를 모으려면 3쪽이 필요하다.
- 목록의 `members`(상승+보합+하락 수)에 KRX 밖 종목이나 ETF가 섞이는지 모른다.
- 종목당 속한 테마 수의 분포는 전체 수집 전에는 알 수 없다. 연결 6,559개가 몇 종목에 나뉘는지도 모른다.

## 2. 전체 수집 비용 추정 (프로브 1의 숫자로 계산)

| 항목 | 값 | 근거 |
|---|---|---|
| 목록 호출 | 6회 | 프로브 1 |
| 상세 호출 | Σ ceil(members/50) = 296회 | 프로브 1의 테마별 `members` |
| 합계 | 302회 | |
| 매너 간격 | `REQUEST_SLEEP_SECONDS = 0.7` | `config.py:17` |
| 호출당 시간 | 약 0.9초(간격 0.7초 + 측정 지연 0.15~0.2초) | 프로브 1·2 |
| 소요 | 약 4.5분 (간격 0.7초면 3.5분, 1.5초면 7.5분) | 302 × 호출당 시간 |
| 연결(종목-테마 쌍) | 약 6,559개 | `members` 합 |
| 비교: 지금의 테마 수동 갱신 | 목록 6회 + 상세 20회, 화면 안내 "약 30초" | `ThemeAnalysis.tsx:234`, 예산 `SNAPSHOT_TIMEOUT_BUDGET = 30`(`config.py:27`) |

이 숫자는 실행 시간 추정이며 작업 일정이 아니다. 실제 시간은 run 단계의 라이브 확인에서 관측한다.

## 3. 코드 관측 (HEAD `96fedf0`, 이 세션에서 직접 읽음)

| # | 관측 | 위치 | 재확인 |
|---|---|---|---|
| C1 | `fetch_theme_detail(theme_id, page_size)`는 `page=1`, `pageSize=page_size`만 보내고 `cursor` 인자가 없다 | `backend/services/naver_theme_v2/crawler.py:107-122` | `sed -n '107,122p' backend/services/naver_theme_v2/crawler.py` |
| C2 | 서비스는 상위 N 테마마다 상세를 **한 번만** 부르고 `hasNext`를 보지 않는다. 상세 호출은 `skip_details=False`일 때만 | `backend/services/naver_theme_v2/service.py:78-107` | `sed -n '78,84p' backend/services/naver_theme_v2/service.py` |
| C3 | `parse_theme_detail`은 `hasNext`·`cursor`를 읽지 않는다. 파서에서 두 키를 읽는 곳은 `parse_list_next_cursor`뿐이다 | `backend/services/naver_theme_v2/parser.py:55-65`, `:68-118` | `grep -n "hasNext\|cursor" backend/services/naver_theme_v2/parser.py` → `:55-65`만 |
| C4 | `parse_list_next_cursor`는 `isSuccess`·`result.hasNext`·`result.cursor`만 본다. 상세 응답도 같은 키 모양이다(프로브 2의 `result_keys`) | `parser.py:55-65` | `sed -n '55,65p' backend/services/naver_theme_v2/parser.py` |
| C5 | 매너 정책 상수: 간격 0.7초(`:17`), 상세 쪽 크기 50(`:23`), 목록 최대 쪽 10(`:24`), 스냅샷 예산 30초(`:27`) | `backend/services/naver_theme_v2/config.py` | `sed -n '17p;23,24p;27p' backend/services/naver_theme_v2/config.py` |
| C6 | 간격 정책은 모듈 전역 `_LAST_REQUEST_TIME`으로만 지킨다. 잠금(lock)이 없어, 두 스레드가 동시에 부르면 간격이 지켜진다는 보장이 없다(추론, 미실측) | `crawler.py:12-13`, `:23-28`, `:83-84`, `:136-137` | `grep -n "_LAST_REQUEST_TIME\|Lock" backend/services/naver_theme_v2/crawler.py` → `Lock` 0건 |
| C7 | v2 라우트 두 개는 `async def`이며 그 안에서 동기 `requests` 호출 경로(`collect_and_analyze_v2`)를 부른다. 즉 스냅샷 갱신 동안 이벤트 루프가 막힌다(FastAPI 동작에서 나온 추론, 막히는 시간은 미실측) | `backend/routers/themes.py:53-61`, `:74-78` | `grep -n "async def themes_v2" backend/routers/themes.py` |
| C8 | V1 수집(`collect_and_analyze`)을 부르는 곳은 `routers/themes.py`의 import(`:4`)와 두 라우트(`:22`, `:43`)뿐이다. 프런트는 v2만 부르며(`api/themes.ts:73`, `:81`, `ThemeAnalysis.tsx:114-115`), 시험 두 곳이 V1 호출이 0건임을 단언한다(`api/__tests__/themes.test.ts:58`, `:72`, `ThemeAnalysis.test.tsx:62`). 즉 앱 화면은 지금 V1 수집을 실행하지 않고, V1 라우트만 남아 있다 | 왼쪽 | `git grep -n "themes/snapshot\|themes/quick" -- ':!*.md' \| grep -v themes/v2` |
| C9 | v2 서비스는 V1의 분석기·`db_join` 함수를 import만 한다(주석 "import만, 파일 수정 X") | `service.py:12-20` | `sed -n '12,20p' backend/services/naver_theme_v2/service.py` |
| C10 | 이미 있는 부분적 종목→테마 대응은 `multi_theme_stocks`뿐이다. V1 `build_multi_theme_stocks`가 **상위 20 테마 안에서 2개 이상 테마에 든 종목만** 고른다(`theme_count >= 2`). 위 C2 때문에 테마당 50종목으로 잘린 뒤의 결과다. 테마 탭 하단 위젯에만 보이고(`ThemeAnalysis.tsx:197`, `:303-`), quick 모드는 빈 배열이다(`:120-127`) | `backend/services/naver_theme/analyzer.py:62-80`, `service.py:131` | `sed -n '62,80p' backend/services/naver_theme/analyzer.py` |
| C11 | 테마 캐시는 브라우저 `localStorage`뿐이다. 키 `theme-analysis-cache-{quick\|full}`(`:21-23`), 항목 `{cache_version, saved_at, data}`(`:25-29`), `CACHE_VERSION = 'v2'`(`:19`), 캐시 우선 읽기(`:96-109`), 성공 시 쓰기(`:134`), 명시적 갱신(`:177-182`, 버튼 `:218-237`). 백엔드에는 테마 캐시가 없다 | `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | `git grep -n "theme-analysis-cache\|localStorage" -- backend` → 0건 |
| C12 | 운영 일봉 DB의 `stock_meta.code`는 `TEXT`, 6자리, 2,537행(KOSPI 822 / KOSDAQ 1,715). 상세 응답의 `itemCode` `'311690'`은 `stock_meta`에 `CJ 바이오사이언스`, `KOSDAQ`으로 있다. 테이블은 `stock_prices`·`stock_meta` 둘이다 | `Output/stock_data_daily.db`(주 체크아웃) | §3.1 명령 |
| C13 | 읽기 전용 DB 접근의 선례: `enrich_market_cap`이 `file:{db_path}?mode=ro` URI로 연다 | `backend/services/naver_theme/db_join.py:20` | `sed -n '20p' backend/services/naver_theme/db_join.py` |
| C14 | 종목 표: `StockExplorer`가 `fetchStageOverview`를 `useQuery`로 받고(`:40-45`), `StockTable`에 `candidates`·`pbgThresholds` 등을 넘긴다(`:278-288`, `pbgThresholds`는 `:287`). `StockTable`의 이름 칸은 `:277-280`, 결측 표기는 공용 `MetricCell`(`:6`) | `frontend/src/components/StockExplorer/StockExplorer.tsx`, `StockTable.tsx` | `sed -n '278,288p' frontend/src/components/StockExplorer/StockExplorer.tsx` |
| C15 | 웨이브 3 선례: 컨테이너가 응답 값을 자식에 넘기지 않은 결함을 자식 단위 시험이 못 잡았다. 그 재현 시험이 컨테이너 렌더로 쓰여 있다 | `frontend/src/components/StockExplorer/__tests__/StockExplorerPbgThresholds.test.tsx:1-4` | `sed -n '1,4p' frontend/src/components/StockExplorer/__tests__/StockExplorerPbgThresholds.test.tsx` |
| C16 | 종목 표의 열 접기 순서는 단일 상수 `COLLAPSE_ORDER`가 정하고 시험이 그 배열을 그대로 고정한다. 새 열을 만들면 이 상수와 시험을 함께 바꿔야 한다 | `frontend/src/components/StockExplorer/stockTableColumns.ts:10`, `__tests__/stockTableColumns.test.ts:6-15` | `sed -n '6,15p' frontend/src/components/StockExplorer/__tests__/stockTableColumns.test.ts` |
| C17 | 차트 셀: `ChartGrid`가 마운트 때 `fetchStageOverview`를 **한 번** 부르고(`:100-118`) 배지를 종목에 덧붙여(`:121-129`) `ChartCell`에 넘긴다(`:374-382`). 운영 코드에서 `<ChartCell`을 그리는 곳은 여기 하나다 | `frontend/src/components/ChartGrid/ChartGrid.tsx` | `grep -rn "<ChartCell" frontend/src \| grep -v __tests__` → `ChartGrid.tsx:374` 1건 |
| C18 | 종목 상세: `AnalysisModal`은 `ChartCell` 안에서 그려지고(`ChartCell.tsx:23` import, `:475`), 셀의 버튼(`handleOpenAnalysis`, `:61-65`)으로 열린다. 데이터는 `fetchAnalysis(code)`(`hooks/useAnalysis.ts:25`) | `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/AnalysisModal.tsx` | `grep -n "AnalysisModal" frontend/src/components/ChartGrid/ChartCell.tsx` |
| C19 | 종목 표·차트 그리드가 받는 응답은 `/api/stage/overview`이다(`routers/stage.py:14-25`). 응답 모델 `StageOverviewResponse`에 `all_stocks`(`:127`), `pbg_thresholds`(`:134`)가 있다 | `backend/routers/stage.py`, `backend/schemas/stage.py:121-134` | `grep -n "all_stocks\|pbg_thresholds" backend/schemas/stage.py` |
| C20 | 오래 걸리는 작업의 선례: DB 업데이트는 `POST /api/db/update`가 202를 돌려주고(`routers/db.py:20-33`) 백그라운드 스레드에서 돈다(`db_service.py:23` 잠금, `:26` `start_update`, `:42` `Thread`). 진행 상황은 `GET /api/db/status` SSE | `backend/routers/db.py`, `backend/services/db_service.py` | `grep -n "_update_lock\|def start_update\|threading.Thread" backend/services/db_service.py` |
| C21 | 프런트 HTTP 클라이언트는 **모든** 409 응답을 `'DB update already in progress'` 오류로 바꾼다. 타임아웃은 설정하지 않았다 | `frontend/src/api/client.ts:3-8`, `:19-21` | `sed -n '19,21p' frontend/src/api/client.ts` |
| C22 | `Output/`은 통째로 git 추적 밖이다(`.gitignore:267`). 경로는 `my_chart/config.py:36`의 `OUTPUT_DIR`. 이 워크트리에는 `Output/`이 없다 | 왼쪽 | `grep -n "^Output/$" .gitignore; ls Output` |
| C23 | 결측 글리프 정본은 `MISSING_TEXT = '–'` | `frontend/src/components/common/MetricCell.tsx:12` | `grep -n "MISSING_TEXT =" frontend/src/components/common/MetricCell.tsx` |
| C24 | 개발 방법론은 TDD | `.moai/config/sections/quality.yaml:4` | `sed -n '4p' .moai/config/sections/quality.yaml` |
| C25 | 백엔드에 정해진 시각에 작업을 돌리는 장치(스케줄러)가 없다. 정해진 시각의 자동 수집(plan.md Q2의 버린 안 (d))은 실행 장치부터 새로 만들어야 했다 | 프로브 결과 0건 | `git grep -nliE "apscheduler\|BackgroundScheduler\|schedule\.every\|repeat_every" -- backend my_chart pyproject.toml` → 출력 없음, rc=1 (v0.1.1에서 실행) |
| C26 | 공용 `useQuery`는 조회 예외를 잡아 오류 상태로 바꾸고, `retryDelays`(기본 2/4/8초) 간격으로 다시 시도한다. 종목 표는 이 간격을 명시해 넘긴다 | `frontend/src/contexts/DataLoadContext.tsx:12`, `:232`, `:333-345`; `StockExplorer.tsx:40-45` | `grep -n "RETRY_DELAYS_MS\|retryDelays" frontend/src/contexts/DataLoadContext.tsx` |
| C27 | 기존 v2 서비스 시험 파일은 autouse 고정구로 `REQUEST_SLEEP_SECONDS`·`RETRY_BACKOFF_SECONDS`를 0으로 바꾼다. 이 고정구를 새 시험에 베끼면 간격 단언이 항상 통과한다 | `tests/test_naver_theme_v2_service.py:112-117` | `sed -n 112,117p tests/test_naver_theme_v2_service.py` |
| C28 | v2 스냅샷 서비스는 `marketValue`가 빠진 종목이 있으면 `enrich_market_cap(…, DAILY_DB_PATH)`로 운영 일봉 DB를 연다 | `backend/services/naver_theme_v2/service.py:117-125` | `sed -n 117,125p backend/services/naver_theme_v2/service.py` |

### 3.1 C12의 명령과 출력 (읽기 전용 `mode=ro`, 이 세션)

```
$ PY=/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python
$ "$PY" -I - <<'EOF'
import sqlite3
db="/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db"
c=sqlite3.connect(f"file:{db}?mode=ro",uri=True)
print(c.execute("select count(*), min(length(code)), max(length(code)), typeof(code) from stock_meta").fetchall())
print(c.execute("select market, count(*) from stock_meta group by market").fetchall())
print(c.execute("select code,name,market from stock_meta where code='311690'").fetchall())
print(c.execute("select name from sqlite_master where type='table'").fetchall())
EOF
[(2537, 6, 6, 'text')]
[('KOSDAQ', 1715), ('KOSPI', 822)]
[('311690', 'CJ 바이오사이언스', 'KOSDAQ')]
[('stock_prices',), ('stock_meta',)]
```

### 3.2 저장소 픽스처의 모양 (이 세션, 읽기 전용)

```
detail_live.json            isSuccess=True  result_keys=['hasNext','items','sectorInfo']  items=3   hasNext=False cursor=None
detail_no_market_value.json isSuccess=True  result_keys=['hasNext','items','sectorInfo']  items=3   hasNext=False cursor=None
detail_synthetic.json       isSuccess=True  result_keys=['hasNext','items','sectorInfo']  items=3   hasNext=False cursor=None
error_5xx_response.json     isSuccess=False result_keys=[]                                (result 비어 있음)
list_live.json              isSuccess=True  result_keys=['cursor','hasNext','sectors']    sectors=5 hasNext=True  cursor=Mzc5LDQuMDM
list_live_last.json         isSuccess=True  result_keys=['cursor','hasNext','sectors']    sectors=3 hasNext=False cursor=None
list_synthetic.json         isSuccess=True  result_keys=['cursor','hasNext','sectors']    sectors=5 hasNext=False cursor=None
```

재확인: `ls tests/fixtures/naver_theme_v2/` → 7개(v0.1.1에서 전수로 다시 읽음. v0.1.0은 4개만 적었다).

상세 응답 픽스처 3개 모두 `hasNext=False`라, `hasNext=True`·`cursor`가 있는 상세 픽스처는 저장소에 없다. cursor 사슬 시험은 run 단계가 합성 응답으로 만들어야 한다.

## 4. 오케스트레이터 근거와 달랐던 점

| # | 오케스트레이터 근거 | 이 세션의 확인 | 처리 |
|---|---|---|---|
| D1 | 테마 캐시 `ThemeAnalysis.tsx:17-60`, 갱신 `:177`, 버튼 `:217-236`, "약 30초" `:225` | HEAD `96fedf0`에서 `CACHE_VERSION`은 `:19`, 캐시 함수는 `:21-64`, 갱신 핸들러 `:177-182`, 버튼 `:218-237`, "약 30초" 안내는 버튼 `title`의 `:234`(로딩 문구 `~30초`는 `:247`, quick 안내 "약 30초 소요"는 `:291`). `:225`는 스타일 줄이다 | 이 SPEC은 확인한 줄 번호를 쓴다. 결론(브라우저 캐시뿐, 수동 갱신 버튼만)은 같다 |
| D2 | `ChartGrid` 배지 `:22-24`, `:83-84` | `:22-24`는 import 주석, 상태 선언은 `:84`, 조회는 `:100-118`, 덧붙임은 `:121-129`, `ChartCell` 호출은 `:374-382` | 확인한 줄을 쓴다(C17) |
| D3 | `analyzer.py:62-81` | 파일이 80줄이라 `build_multi_theme_stocks`는 `:62-80` | 경미 |
| D4 | 종목 상세 화면을 찾아 확인하라 | `AnalysisModal`이 `ChartCell` 안에 있다(C18). 그러므로 종목 상세에 태그를 보이려면 `ChartCell.tsx`(겹침이 잦은 파일)를 건드리거나 `AnalysisModal`이 스스로 조회해야 한다 | plan.md 결정 기록 Q3(종목 표만)의 근거 |
| D5 | (언급 없음) | 프런트 클라이언트가 모든 409를 "DB 업데이트 진행 중"으로 바꾼다(C21). 새 갱신 엔드포인트가 "이미 수집 중"을 409로 알리면 화면에 엉뚱한 문구가 뜬다 | plan.md 위험 R7 |
| D6 | (언급 없음) | 매너 간격을 지키는 전역 시각에 잠금이 없다(C6). 새 수집을 백그라운드 스레드로 돌리면 테마 탭 스냅샷과 겹칠 때 간격이 깨질 수 있다(추론) | REQ-TTG-006, plan.md 위험 R3 |
| D7 | (언급 없음) | v2 라우트가 `async def` 안에서 동기 호출을 한다(C7). 4.5분짜리 수집을 같은 방식으로 붙이면 그 시간 동안 서버 전체가 응답하지 않을 수 있다(추론) | plan.md 기술 접근, 위험 R4 |

나머지 근거(V1 경로 도달 범위, `stock_meta` 형태, `StockExplorer`·`stage.py` 줄 번호, `Output/`에 DB 두 개뿐인 점)는 그대로 확인됐다.

## 5. 저장 위치 후보에 관한 사실 (결정: 백엔드 별도 파일, plan.md 결정 기록 Q1)

| 후보 | 확인된 사실 | 확인하지 못한 것 |
|---|---|---|
| (a) 테마 캐시(`localStorage`) 확장 | 브라우저마다 따로 있고, 지금은 테마 탭만 쓴다(C11). 종목 표·차트 셀은 다른 화면이다. 브라우저는 네이버를 직접 부를 수 없으므로 수집은 어차피 백엔드가 해야 한다. 캐시 항목 모양이나 `CACHE_VERSION`을 바꾸면 REQ-NT3-015/016 설계를 건드린다 | 연결 6,559개를 담은 JSON 크기(수백 KB로 **추정**, 미측정) |
| (b) 백엔드가 쓰는 별도 파일(예: `Output/` 아래) | `Output/`은 git 추적 밖(C22). 운영 DB를 건드리지 않는다. 서버를 다시 띄워도 남는다. 모든 브라우저가 같은 값을 본다 | 쓰기 도중 서버가 죽을 때의 동작(원자적 쓰기로 막아야 함, run 단계 시험) |
| (c) 운영 DB 새 테이블(`stock_data_daily.db`) | 지금 테이블은 둘뿐(C12). 새 경로에서 운영 DB에 쓰게 된다. 위치 기반 INSERT 사고 전례가 있다(lessons #8) | DB 업데이트(`/api/db/update`)가 테이블을 지우거나 파일을 새로 만드는지, 업데이트와 동시에 쓸 때 SQLite 잠금 충돌 |

## 6. 표시 화면 후보에 관한 사실 (결정: 종목 표만, plan.md 결정 기록 Q3)

| 화면 | 그리는 곳 | 받는 응답 | 비고 |
|---|---|---|---|
| 종목 표 | `StockExplorer` → `StockTable` | `/api/stage/overview` (`useQuery`) | 웨이브 3의 배선 누락 전례(C15). 새 열은 `COLLAPSE_ORDER`를 건드린다(C16) |
| 차트 셀 머리글 | `ChartGrid` → `ChartCell` | `/api/stage/overview` (마운트 때 1회) | `ChartCell.tsx`는 Q2·S1·S2·S5·S9가 겹치는 파일(보고서 파일 겹침 절) |
| 종목 상세 | `ChartCell` 안의 `AnalysisModal` | `fetchAnalysis(code)` | `ChartCell.tsx`를 거쳐야 한다(C18) |

## 7. 확인하지 못한 것 (Gaps)

- cursor 사슬의 종료와 개수 일치(§1.4). acceptance.md AC-TTG-014가 횟수를 제한한 라이브 프로브로 관측한다.
- 종목당 테마 수 분포, 연결이 나뉘는 종목 수. 전체 수집 뒤에만 알 수 있다(plan.md 결정 기록 Q4의 "2개"는 이 분포를 보기 전의 선택이다).
- 실제 전체 수집 시간. 4.5분은 추정이다(§2).
- 테마 탭 스냅샷과 새 수집이 같은 순간에 돌 때 실제 요청 간격(C6은 코드를 읽은 추론).
- `async def` 경로가 서버를 얼마나 막는지(C7은 추론).
- 저장 후보 (a)의 크기, (c)의 DB 업데이트와의 상호작용(§5).
- 카드 t37이 건드릴 파일의 정확한 목록. 전달받은 것은 `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py`, "DB 업데이트 뒤 다시 받는 화면", 테마 화면의 "기준 시각" 표시뿐이다(plan.md "t37과 겹칠 수 있는 파일").
- 결정 Q1~Q6은 2026-12-02 사용자가 모두 정했다(plan.md 결정 기록). 저장 위치는 백엔드 별도 파일(Q1), 기존 스냅샷의 잘림은 그대로 두고 후속 카드로(Q6).
