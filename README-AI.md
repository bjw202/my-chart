# README-AI — AI 에이전트를 위한 MyChart 안내서

이 문서는 브라우저나 로컬 API로 MyChart를 쓰는 AI 에이전트를 위한 것이다. 화면이 어디에 무엇을 보여 주는지, 값이 무엇을 뜻하는지, 숫자를 어디서 정확히 읽는지를 적는다. 사람용 소개는 `README.md`에 있다.

- 기준 코드: `main` 55cb4f0 (2026-12-04, 웨이브 8·t58 반영)
- 기준 데이터: 일봉·주봉 DB 최신 기준일 2026-12-03 (본문의 2026-12-02 수치는 그날 기준으로 잰 값이다)
- 코드가 바뀌면 이 문서가 낡을 수 있다. 응답 최상위의 `*_thresholds`, `w1_*`, `return_window_days`, `stage_ma`처럼 응답이 스스로 밝히는 정의를 이 문서보다 먼저 믿는다.

## 0. 먼저 지킬 것

1. **값은 API나 DB에서 읽고, 화면 그림은 모양만 본다.** 캔들 차트, Breadth 차트, Bubble·RRG·Bump·트리맵은 canvas라 텍스트로 읽히지 않는다. 표(섹터 순위표, 종목 표, 비교 표, 테마 표)는 텍스트로 읽힌다.
2. **DB는 읽기 전용으로만 연다.** `sqlite3.connect("file:<경로>?mode=ro", uri=True)`.
3. **실행형 호출은 사용자 승인을 받은 뒤에만 한다.** `POST /api/db/update`, `POST /api/ai-report/{code}`, `POST /api/ai-report/jobs/{id}/cancel`, `POST /api/themes/v2/stock-tags/collect`. 화면의 `DB 업데이트`, `AI`, `테마 태그 새로 받기`, 테마 `🔄 갱신` 버튼도 같다.
4. **앱의 Stage 라벨과 프리셋은 앱 규칙에 따른 판정이다.** 사용자는 이것을 판단 근거로 그대로 쓰지 않는다. 판정을 인용할 때는 근거 수치(`stage_basis`)를 함께 적는다.
5. **1W에는 정의가 세 가지 있다.** 섞어 쓰지 않는다(4.1절).
6. **서버가 떠 있으면 다시 띄우지 않는다.** 재기동하면 진행 중인 DB 업데이트와 AI 분석이 끊긴다.

## 1. 기본 정보

| 항목 | 값 |
|---|---|
| 레포 | `/Users/byunjungwon/Dev/my-project-01/my_chart` |
| 프런트 | `http://127.0.0.1:5173` 또는 `http://localhost:5173` (React + Vite). `[::1]`로는 열리지 않는다 |
| 백엔드 | `http://127.0.0.1:8000` (FastAPI). 모든 API는 `/api/...` 아래에 있다 |
| 기동 | 레포의 `launch-dev.sh`(백엔드 → 프런트 순). 데스크톱의 `MyChart.app`이 이 스크립트를 실행한다 |
| 로그 | `<레포>/.dev-server.log` |
| 일봉 DB | `<레포>/Output/stock_data_daily.db` |
| 주봉 DB | `<레포>/Output/stock_data_weekly.db` |
| 섹터 분류 원본 | `Input/sectormap-original.xlsx` — 대분류 29개, 중분류 161개. 중분류는 모두 대분류 하나에만 속한다 |

첫 로딩은 수십 초 걸릴 수 있다. `Loading...`과 하단 `DB 업데이트 필요`는 로딩 중에 잠깐 보이는 정상 표시다. 데이터가 최신인지는 `GET /api/db/last-updated`의 `latest_data_date`로 확인한다.

## 2. 화면 구조

탭은 다섯 개다. `Market Overview`, `Sector Analysis`, `Stock Explorer`, `Chart Grid`, `테마 분석` 순이다.

- 앱은 `Chart Grid` 탭으로 열린다.
- 다섯 탭은 처음부터 모두 렌더링돼 있고, 탭을 바꾸면 CSS로 보이는 탭만 바뀐다. 활성 탭만 고르려면 `.tab-content:not([style*="none"])`를 쓴다.
- 탭 이동은 `getByRole('tab', { name })`로 한다.
- 활성 탭, 섹터 선택, 필터, 비교 보기, 칩 상태는 URL에 남지 않는다. 새로고침하면 Chart Grid로 돌아가고 필터도 초기화된다. 예외는 프리셋(`?preset=`)과 Stage 기준(localStorage `mychart.stageMa`)이다.

### 2.1 모든 탭에 공통으로 보이는 것

- **위쪽 컨텍스트 바**: 시장 국면 배지(`Bull`/`Sideways`/`Bear`, 해당하면 `Choppy`), 상위 섹터 2개와 하위 섹터 2개.
- **아래 상태 줄**:
  - 왼쪽: `{N}개 종목 검색됨`(관심 종목이 있으면 ` | 관심 {n}개`). Stock Explorer가 활성일 때는 그 표의 종목 수, 아니면 Chart Grid 검색 결과 수다.
  - 오른쪽: `마지막 업데이트: {시각}` 또는 `DB 업데이트 필요`.
- **전역 매개변수**: 여러 화면이 함께 쓴다.

| 매개변수 | 값 | 기본값 | 바꾸는 곳 | 유지 |
|---|---|---|---|---|
| 시장 | `all`/`kospi`/`kosdaq` | `all` | Sector Analysis 머리줄 | 새로고침하면 초기화 |
| 기간 | `1w`/`1m`/`3m` | `1m` | Sector Analysis 머리줄 | 새로고침하면 초기화 |
| 그룹 단위 | `major`(대분류)/`minor`(중분류) | `major` | Sector Analysis 머리줄, Chart Grid 도구줄 | 새로고침하면 초기화 |
| Stage 기준 | 40주/30주 | 40 | Stock Explorer 분포 막대 | localStorage `mychart.stageMa` |

Stock Explorer 표도 이 전역 시장 값으로 걸러진다. Stock Explorer에는 시장 토글이 없다.

### 2.2 Market Overview

1. **지수 카드**: `KOSPI`·`KOSDAQ` 종가와 1W 등락(종목 1W 정의, 5세션). 툴팁에 구간이 나온다. API의 지수 값은 `kospi`에만 채워지고 `kosdaq`은 늘 `null`이다. KOSDAQ 지수 값이 필요하면 DB `index_prices`에서 읽는다.
2. **국면 배지**: `KOSPI 기준` 표시가 붙는다. 국면은 KOSPI 주간 데이터로만 판정한다.
3. **시장 판단 카드**(KOSPI, KOSDAQ 각각): `분산일: N개`(툴팁에 날짜 목록), `팔로스루: {날짜|없음}`. 이력이 짧으면 `이력 부족`.
4. **Breadth 차트** `Market Breadth (1-year) · 기준 {날짜}`:
   - 범례 위 숫자는 **이번 주 현재 값**(`/api/market/overview`의 `breadth.kospi`)이다. 차트 선은 완료된 주까지의 이력이라 마지막 점과 다를 수 있다.
   - 범례: `% > SMA50`, `Breadth Score`(0~100), `NH-NL Ratio`.
   - KOSPI 종목만 센다. KOSDAQ 값은 API `breadth.kosdaq`에만 있다.
5. **Mini / Treemap 전환**:
   - `Mini`: 섹터 1W 타일. 타일을 누르면 그 섹터를 선택한 채 Sector Analysis로 간다.
   - `Treemap`: 자체 `1W`/`1M`/`3M` 토글이 있다(전역 기간과 별개). 섹터를 누르면 확대되고, 종목을 누르면 Chart Grid로 간다. 단, 그 종목이 이미 그리드에 있을 때만 강조된다.
6. **Weekly Highlights**: 국면, 순위 변화가 가장 큰 섹터, Stage 2 종목 수(현재 Stage 기준을 따른다), 떠오르는 섹터, 약해지는 섹터.

### 2.3 Sector Analysis

**머리줄**(아래 모든 보기가 공유한다):

- 기간 `1W` `1M` `3M`: RRG 보기에서는 꺼진다(RRG는 자체 주 단위 lookback을 쓴다).
- 시장 `All` `KOSPI` `KOSDAQ`.
- 그룹 `대분류` `중분류`: 중분류로 바꾸면 순위 응답을 다시 받는다. 응답이 올 때까지(첫 조회는 10초 가까이 걸릴 수 있다) 표 자리에 `단위 전환 중 — 섹터 데이터 로딩 중...`이 보이고 이전 단위의 표는 보이지 않는다. 반대 방향도 같다. 이 문구가 사라지면 전환이 끝난 것이다(대분류 29행, 중분류 약 149행).
- 시장이나 기간을 바꾸면 정렬이 순위순으로 돌아간다.

**보기 탭** `Table` / `Bubble` / `RRG` / `Bump`:

- 중분류 모드에서는 Bubble·RRG·Bump가 꺼지고 `대분류 전용 — RRG·버블·Bump는 대분류 모드에서만 동작합니다` 안내가 나온다. 보기는 Table로 돌아간다.

**Table 보기**:

- 위쪽 데이터 상태 줄: `기준일 {as_of_date}`(진행 중인 주면 ` · 진행 중`), `⟳ 새로고침`.
- 순위 기준 문구: `순위 기준: 종합점수(3기간 가중)`. 순위가 아닌 열로 정렬하면 `… — 순위와 다릅니다.` 배너와 `[순위순으로]` 버튼이 나온다.
- 열:
  - `Rank`: `n / 전체` 형식이고, 변화는 `▲n`/`▼n`/`–`/`신규`로 표시한다. 머리글에 비교 기준일이 붙는다.
  - `Sector`: 중분류 모드에서는 `· 대분류` 이름이 붙는다.
  - 나머지 열은 아래 표와 같다.

| 열 | 뜻 |
|---|---|
| `1W`ⓦ `1M`ⓦ `3M`ⓦ | 섹터 수익률. 종목당 시총 상한 10%를 둔 시총가중 |
| `RS Avg`ⓔ `RS Med`ⓔ | 소속 종목 RS 12M 등급 평균·중앙값(등가중) |
| `RS 80+ 비중`ⓔ | RS 80 이상 종목 비율 |
| `RS등급 변화(직전 주 대비)` | 소속 종목 RS 1M 등급 중앙값이 직전 주간 막대보다 오르거나 내렸는지. 예: `63.7 하락`. ±1.0 이내면 보합 |
| `52W High %`ⓔ | 52주 고가 2% 안에 있는 종목 비율 |
| `Stage 2 %`ⓔ | Stage 2 종목 비율. 종목 Stage와 같은 입력으로 판정하며 항상 40주 기준이다(8절) |
| `Composite` | 종합점수(4.3절) |
| `그룹액션` | `✓`/`✗` |
| `쏠림` | 거래대금 대장 종목과 1위 비중. 80% 이상이면 ⚠ |
| `대금비중Δ` | 섹터 거래대금 비중의 5거래일 변화(%p) |

- 범례: ⓦ는 시총가중(상한 10%), ⓔ는 등가중이다.
- 표 아래 `순위 대상 제외 (N)`: 순위에서 빠진 그룹이 `이름 — 사유 (n=종목 수)`로 나온다. 사유는 한글로 보인다(`구성 종목 부족` = `insufficient_members`, `구성 종목 없음` = `no_members`, `초과수익률 없음` = `excess_return_missing`; 원문 코드는 마우스를 올리면 보인다). 중분류 모드에서 `구성 종목 부족` 그룹에는 거래대금 칩이 붙는다: 배수(`1.45배`), 대장 종목 이름(또는 `1위 종목이 유동성 하한 미달`), `동반 n%`, `액션`(그룹액션 참일 때만), `n=종목 수`, `단일`(1종목 그룹). 2026-12-03 기준 12개 그룹이다. 값의 뜻은 4.3절, 작은 표본 해석 주의도 4.3절에 있다.
- 행을 누르면 섹터 상세 패널이 열린다. 패널에는 `이 섹터 종목 보기 →`(Stock Explorer로 이동), 지표 카드, `Sub-sector` 표, `Top 5 by RS` 표가 있다.

**Bubble / RRG / Bump 보기**:

- `Bubble`: 섹터 버블. 섹터를 누르면 종목 버블로 들어가고, `← 섹터 목록`으로 나온다.
- `RRG`: RS-Ratio·RS-Momentum 사분면. 순위표의 RS 등급과는 다른 지표다. 시장 토글은 벤치마크 이름표만 바꾼다.
- `Bump`: `8주`/`12주`/`26주`, `Top 5`/`Top 10`/`전체` 순위 추이.

### 2.4 Stock Explorer

순서대로 다음이 있다.

1. **데이터 상태 줄**과 `⟳ 새로고침`.
2. **도구줄**: 섹터를 따라가는 중이면 `{섹터} ×` 칩이 보인다. 행을 체크하면 `{n} selected`와 `View Charts`가 나온다. `View Charts`는 고른 종목만으로 Chart Grid 검색을 돌린다.
3. **`테마 태그 새로 받기`**: 실행형이다. 네이버 테마를 수집하고, 끝나면 `마지막 수집: {시각}`이 보인다. 태그는 종목명 아래에 붙는다.
4. **칩** `무너진 옛 주도주`, `베이스 후보`: 기본은 꺼짐. 켜면 해당 종목만 남기고 관련 열을 더한다. 조건은 툴팁에 있다(4.6절).
5. **Stage 분포 막대**:
   - 머리글: `40주`/`30주` 토글, 문구 `Stage 기준 40주선` 또는 `Stage 기준 30주선`.
   - 버튼: `S1 n` `S2 n` `S3 n` `S4 n` `미분류 n`. 누르면 그 Stage만 거르고, 다시 누르면 해제한다.
   - 범례 문구는 `미분류(SMA40 부족)`다. 30주 기준에서도 이 문구는 바뀌지 않는다.
6. **종목 표**:
   - 열: 체크, `Name`, `Market`, `Stage`, `RS`, `1W%`, `1M%`, `3M%`, `Vol배`, `52W고`, `섹터비중`, `5일대금(억)`, `거래대금비중`(대장에 ★), `상승/하락 대금비`, `Check`.
   - 칩을 켜면 열이 더해진다. 무너진 옛 주도주는 `RS 13주 전`·`낙폭`, 베이스 후보는 `30주선 기울기`·`박스 폭`·`RS3M 변화`·`낙폭`.
   - 정렬할 수 있는 열은 Name, Market, Stage, RS, 1M%다. 기본 정렬은 RS 내림차순이다.
   - Stage를 분류할 수 없는 종목은 `—`로 표시하고, 툴팁은 `주봉 이력이 부족해 Stage를 분류할 수 없습니다`다. Stage로 정렬하면 늘 맨 뒤로 간다. Stage 칸에 `——`처럼 대시가 두 개 보이면 Stage 결측과 과열 결측 배지가 나란히 있는 것이다.
   - Stage 칸 툴팁에는 판정 근거(종가, 10주선, 40주선 또는 30주선, 기울기)가 나온다.
   - 화면이 좁으면 5일대금 → 거래대금비중 → 상승/하락 대금비 → 섹터비중 → Vol배 → 52W고 순서로 열이 접힌다.
7. **결과가 없을 때**: 걸린 필터를 해제하는 버튼(`[Stage 필터 해제]`, `[시장 전체로]`, `[섹터 스코프 해제]`, `[목록 칩 해제]`)이 나온다.

### 2.5 Chart Grid

**필터 바**(왼쪽부터). 필터를 바꾼 것만으로는 아무것도 돌지 않고, `검색`을 눌러야 `POST /api/screen`이 실행된다.

1. **프리셋** `미너비니 풀`, `Stage2 돌파`, `Stage1 매집`:
   - 누르면 조건을 채우고 바로 검색한다.
   - 활성 칩을 다시 누르면 조건만 초기화하고 검색은 하지 않는다.
   - URL에 `?preset=minervini_full|breakout_init|stage1_accumulation`이 남는다.
   - 조건 내용은 4.8절에 있다.
2. **`시가총액`**: `전체`, `1000억+`, `2000억+`, `3000억+`, `5000억+`, `1조+`.
3. **`수익률`**: 기간(`1D`/`1W`/`1M`/`3M`)을 고르고 `최소 %`를 넣는다. 입력칸은 하나라서 지금 고른 기간에만 적용된다. 1W는 5세션 정의다.
4. **`패턴 조건`**: `+ 조건 추가`로 최대 5개까지 넣는다.
   - 형식: `지표A 연산자 지표B × 배수`. 두 번째 줄부터 `AND`/`OR`를 고른다.
   - 지표: Close, Open, High, Low, EMA10, EMA20, SMA5, SMA50, SMA100, SMA200. Open·High·Low는 최신 일봉의 시가·고가·저가다(`stock_meta.open`·`high`·`low`).
5. **`RS 점수`**: 최소 RS(0~100). RS 12M 등급에 적용한다.
6. **`5일 평균 거래대금 하한(억)`**: 체크하면 50억이 들어가고, 값을 고칠 수 있다.
7. **`검색`**, **`초기화`**, **`기준일: {날짜}`**, **`DB 업데이트`**(실행형, 이 탭에만 있다).

검색 전에는 `필터를 적용하여 종목을 검색하세요.`가 보인다.

**도구줄**:

- `종목명/코드/초성 검색`
- `2×2`/`3×3`, `W`/`D`(주봉·일봉), 페이지 `‹ p / n ›`
- 섹터 이동 콤보박스 `{섹터} ({종목 수})`: 그 섹터 첫 종목이 있는 페이지로 가고, 고른 섹터를 기억한다.
- `대분류`/`중분류`: 바꾸면 선택한 섹터와 섹터 필터가 풀린다.
- `비교 보기`

**섹터 띠**(페이지에 나온 섹터마다 한 줄):

- 형식: `섹터 {이름} · {이 페이지 종목 수}/{전체 종목 수}종목 순위 … RS중앙 … 신고가 … Stage 2 … 대장 …`. 중분류 모드에서는 이름이 중분류다.
- 값이 없으면 `—`로 표시한다. 툴팁은 `순위를 불러오는 중`, `섹터 순위에 없음`, `값 없음`, `구성종목 5개 미만` 중 하나다.
- `이 섹터만 보기`를 누르면 `{섹터}만 보는 중`과 `전체 보기`가 나타난다. 중분류 모드에서는 `sector_minors`로 다시 검색한다.
- 기준 문구 `섹터 지표 기준: 시장 {m} · 기간 {p}`. 검색 필터의 시장과 다르면 그 사실도 함께 표시한다.

**비교 보기 표**:

- 대상: 섹터 이동으로 고른 섹터. 없으면 페이지 첫 섹터.
- 열: `종목명`, `낙폭`, `RS 변화`, `1W`, `3M`, `Stage`, `5일 대금(억)`, `대금 비중(%)`, `50일 이격(%)`. 머리글을 누르면 오름차순 → 내림차순 → 해제 순으로 정렬된다.
  - `낙폭`: 52주 최고 종가 대비 %.
  - `RS 변화`: RS 1M 등급 − RS 12M 등급(pt).
  - `50일 이격`: 종가가 SMA50에서 떨어진 정도(%).

**차트 셀**(`[aria-label^="Chart for"]`):

- 머리글 1줄: 종목명, `대분류 > 중분류`.
- 머리글 2줄: 코드, 1일 등락, `RS등급 n`, `RS1M ±x`, `RS신고가`(해당하면), `S{n}`(현재 Stage 기준), `연장`/`과열`/`—`, `30↑`/`30↓`/`30=`(30주선 기울기 방향), 시총.
- 차트 선: 캔들, EMA10·EMA20, SMA50·SMA100·SMA150·SMA200, RS선, `52주 고가` 점선.
- 버튼:
  - `%`: 등락폭 측정, 단축키 M.
  - `RS`: RS선 끄기·켜기.
  - `+`/`✓`: 관심 등록·해제. 관심 목록은 메모리에만 있다.
  - `FS`: 재무 모달(`/api/analysis/{code}`).
  - `TR`: TradingView 새 창.
  - `AI`: AI 분석 모달(실행형, 7절).

**오른쪽 종목 목록**:

- `전체`/`체크(n)` 탭. `대분류 > 중분류` 머리글로 접고 펼친다.
- `Export`는 `KRX:코드,…`를 클립보드로 복사한다.
- 가상 스크롤이라 화면에는 일부 행만 있다. 전체 목록은 `/api/screen`으로 읽는다.
- 그리드 순서, 목록 순서, `/api/screen` 순서는 모두 같다(섹터명순, 섹터 안에서는 시총 내림차순). 그래서 페이지는 `인덱스 // 셀 수 + 1`로 구한다.

**단축키**: `←`/`→` 페이지 이동(입력칸에 초점이 있으면 무시), `↑`/`↓` 종목 선택 이동, 셀 안에서 `M` 측정, `Esc` 모달 닫기.

### 2.6 테마 분석

- 버튼: `빠른 조회`(`/api/themes/v2/quick`), `전체 조회`(기본, `/api/themes/v2/snapshot`), `🔄 갱신`(저장값을 무시하고 네이버에서 다시 받는다, 약 20~30초).
- 머리줄 형식: `{MM-DD HH:mm} ({장중|장마감 후})[ · 데이터 {날짜}] | 테마 {n}개 | {소요}초 … [오래됨]`.
  - `장중`은 평일 09:00~15:30 KST 수집이라는 뜻이다. 휴장일은 따지지 않는다.
  - ` · 데이터 {날짜}` 경고는 수집일과 일봉 DB 기준일이 다를 때 나온다.
  - `오래됨`은 DB가 수집 뒤에 갱신됐다는 뜻이다. 자동으로 다시 수집하지는 않는다.
- 순위표 열: `테마명`(툴팁에 설명), `등락률`, `3일등락률`(소속 종목 3거래일 수익률 중앙값), `모멘텀점수`, `상승비율`, `대표종목`.
- 그 밖에 테마 상세 패널(`종목 (N개)`, 종목별 편입 설명)과 `멀티테마 종목 (2개 이상 테마 편입)` 표가 있다.
- 결과는 localStorage(`theme-analysis-cache-quick`, `theme-analysis-cache-full`)에 저장되고 만료되지 않는다.

## 3. 데이터 갱신과 캐시

### 3.1 DB 업데이트

- Chart Grid의 `DB 업데이트` 버튼이 `POST /api/db/update`를 보낸다. 202가 오면 시작된 것이고, 이미 돌고 있으면 409다.
- 진행 상황은 `GET /api/db/status`(SSE)로 본다. 0.5초마다 `data: {...}`가 오고, 필드는 `phase`, `progress`(0~100), `current_stock`, `total`, `eta_seconds`, `status`, `error_message`다.
- 단계는 `starting` → `weekly_prices`(주봉, 네이버) → `weekly_rs`(RS 등급) → `daily_prices`(일봉 730일) → `rebuilding_meta`(`stock_meta` 전체 재작성) 순이다.
- 끝나면 `status`가 `success` 또는 `failure`(+`error_message`)가 되고 스트림이 닫힌다. 보통 1.5~2.5분 걸린다.
- 확인은 `GET /api/db/last-updated`의 `latest_data_date`로 한다.
- 장중(15:30 전)에 돌리면 당일 값이 장중 값이 된다.
- 화면에서는 진행 중에 `DB 업데이트 중...`과 `{phase} — {p}% ({종목})`이 보인다.

### 3.2 화면별 캐시

| 화면·데이터 | 캐시 | `⟳ 새로고침`으로 갱신 | DB 업데이트 성공 시 갱신 |
|---|---|---|---|
| Sector Analysis 표·Bubble·RRG·Bump·섹터 상세 | 메모리 1시간 | 예 | 예 |
| Stock Explorer(`/stage/overview`) | 메모리 1시간, 그룹 단위·Stage 기준별로 따로 | 예 | 예 |
| Market Overview, 트리맵 | 메모리 | 아니오(`page.reload()`) | 예 |
| Chart Grid 검색 결과·차트 셀·비교 표 | 없음 또는 메모리 | 아니오(다시 검색) | 예(마지막 검색을 다시 돌린다) |
| 테마 분석 | localStorage, 만료 없음 | 아니오 | 아니오(`🔄 갱신`만) |
| 하단 `마지막 업데이트`, `기준일` | — | — | 예 |

여러 패널의 기준일이 다르면 `기준일이 서로 다릅니다 — …` 배너가 뜬다. 업데이트 뒤 확실하게 하려면 `page.reload()`를 한 번 한다.

## 4. 지표 정의

### 4.1 1W는 세 가지다

| 이름 | 정의 | 쓰는 곳 |
|---|---|---|
| 종목·시장 1W (`w1_definition_id: trading_days_5`) | 일봉 5세션 전 종가 대비. 라벨 `종목 1W(일봉 t−5 세션)` | `/api/stage/overview`, `/api/market/overview`, 트리맵, 종목 버블, Chart Grid 1W 필터, DB `stock_meta.chg_1w_t5` |
| 섹터 1W (`w1_definition_id: anchor_7d`) | 기준일 7일 전을 주간 격자로 당긴 날부터. 라벨은 "7일"이지만 실제 일수는 `return_window_days.1w`(2026-12-02 기준 12일) | `/api/sectors/ranking`, 섹터 버블, Bump |
| 옛 정의 | 주봉 기준 이번 주 누적(주초 대비) | DB `stock_meta.chg_1w`, 주봉 `CHG_1W`. 어떤 화면도 읽지 않는다 |

1W를 적을 때는 `w1_window_start`~`w1_window_end` 구간을 함께 적는다. `return_window_days`는 1w·1m·3m 각각의 실제 일수다(2026-12-02 기준 12/33/96일).

### 4.2 RS

- **RS 등급**(`relative_strength` 테이블, 0~100 백분위)은 주봉 날짜마다 전 종목 순위로 계산한다.
  - `RS_12M_Rating`: 최근 4분기 수익률을 0.4·0.2·0.2·0.2로 가중해 백분위로 바꾼 값.
  - `RS_1M_Rating`: 4주 수익률의 백분위.
  - 순위 계산에서 빠지는 종목: 거래량 0, 우선주, 스팩, 결측 행.
- **주봉 원본 `RS_1M`~`RS_12M` 열은 지수 대비가 아니라 단순 수익률이다.** 지수 대비인 것은 `RS_Line`(종가 ÷ KOSPI 종가)뿐이다. KOSDAQ 종목도 KOSPI로 나눈다.
- **응답의 `rs_12m`이 0.0이면 먼저 `rs_missing_reason`을 본다.** 값은 `halted`(거래 정지), `insufficient_history`(이력 부족·신규 상장), `excluded`(우선주·스팩 등), `null`(등급 있음) 중 하나다.
- **차트의 `rs_summary`**(`/api/chart/{code}`):
  - `rs_line_change_1m_pct`: RS선 1개월 변화율. 일봉 21봉, 주봉 4봉 기준.
  - `rs_new_high_52w`: RS선 52주 신고가 여부.
  - `rs_vs_52w_max`: 현재 RS선 ÷ 52주 최댓값.
  - `high_52w_price`: 52주 최고가.
- **섹터 `rs_1m_dir`**: 소속 종목 RS 1M 등급 중앙값을 마지막 두 주간 격자에서 비교한다. 차이가 ±1.0 이내면 `flat`이고, 나머지는 `up`/`down`이다. 한 달 RS선의 방향이 아니다.

### 4.3 섹터 집계

- **수익률**: `종가(t) ÷ 종가(기준일) − 1`을 % 단위로 낸 값. 시총가중이며 종목당 상한 10%다. 상한은 `max(0.10, 1/n)`이라 10종목 이하 섹터는 사실상 등가중이 된다. 시총가중 값은 유효 종목이 5개 미만이거나 시총 커버리지가 50% 미만이면 비고, 80% 미만이면 `low_confidence`가 붙는다.
- **초과수익률**: 섹터 수익률에서 시총가중 전체 유니버스 수익률(지수 행이 아니다)을 뺀 값.
- **Composite**: `0.30·초과1W + 0.40·초과1M + 0.30·초과3M`. 각 항은 0~100 백분위로 바꾼 값이다. 기간을 지정하면 그 기간의 초과수익률로 순위를 매긴다.
- **구성 종목 5개 미만** 그룹은 `excluded[]`에 `insufficient_members`로 들어간다. 0명이면 `no_members`다.
- **`group_by=minor`**: 그룹 키만 산업명(대)에서 산업명(중)으로 바뀌고, 계산 방식은 같다.
- **거래대금 그룹 지표**(`tv_thresholds`): 대장은 5일 평균 거래대금 1위 종목이고, 그 값이 50억 이상일 때만 정한다. 나머지는 아래 표와 같다.

| 필드 | 정의 |
|---|---|
| `tv_share_in_group` | 종목 5일 평균 대금 ÷ 그룹 합(%) |
| `tv_top1_share`, `tv_concentrated` | 1위 비중, 80% 이상이면 쏠림 |
| `tv_breadth_5d` | 5일 수익률 +5% 이상 종목 비율(%) |
| `tv_multiple_5d_60d` | 그룹 5일 평균 대금 합 ÷ 60일 평균 대금 합 |
| `group_action` | `tv_breadth_5d ≥ 50` 그리고 `tv_multiple_5d_60d ≥ 1.3` |
| `tv_share_change_1w` | 섹터 대금 비중의 최근 5일 대 직전 5일 변화(%p) |
| `tv_single_member` | 5일 평균 거래대금이 있는 종목이 1개면 참(구성 수 `count`와 다를 수 있다) |

**minor 응답의 작은 그룹 제외 항목에도 같은 거래대금 그룹 지표가 온다(SPEC-SECTOR-SMALL-GROUPS-001)**: `group_by=minor` 응답의 `excluded[]` 중 `insufficient_members`(구성 5종목 미만, AG-5) 항목에는 위 표의 8개 키(`tv_leader_name`·`tv_top1_share`·`tv_concentrated`·`tv_single_member`·`tv_breadth_5d`·`tv_multiple_5d_60d`·`group_action`·`tv_share_change_1w`)가 선택 키로 더 붙는다. 값의 이름·의미는 `data[]` 항목과 같고, 숫자·문자열 필드는 `{value, reason}` 객체이며 값이 없으면 `value=null`과 사유가 온다. 표본 크기는 `count`로 읽는다. 사유가 `excess_return_missing`·`no_members`인 항목과 기본(대분류) 응답의 `excluded[]`는 `sector·reason·count` 3키 그대로다. **작은 표본 해석 주의**: 구성 2~4종목 그룹의 동반 상승·액션은 0/50/100 같은 계단 값이라 한 종목이 판정을 뒤집고, 1종목 그룹(`tv_single_member=true`)은 대장이 자기 자신이라 대장·비중·쏠림은 정보가 없다. 이 값들은 순위 근거가 아니라 참고 신호로, 반드시 `count`와 함께 본다. 순위·수익률·초과수익률·composite·시총가중·등가중 지표는 계속 제공하지 않는다.

### 4.4 Stage 판정

입력은 주봉의 종가, `SMA10`(약 50일선), `SMA40`(약 200일선), 40주선 기울기다. 기울기는 16주 전 대비 변화율(`SMA40_Trend_4M`)이다. 위에서부터 차례로 검사한다.

| 순서 | 판정 | 조건 |
|---|---|---|
| 1 | Stage 4 | 종가 < SMA10, 종가 < SMA40, 기울기 < −1% |
| 2 | Stage 2 | 종가 > SMA10, 종가 > SMA40, SMA10 > SMA40, 기울기 > +0.5%. RS 12M > 60이면 `Stage 2 Strong`, 아니면 `Stage 2 Weak` |
| 3 | Stage 3 | 종가가 SMA40 ±7% 안, 기울기 절댓값 ≤ 2%, SMA10 < SMA40 |
| 4 | Stage 1 | 기울기 절댓값 < 0.5%, 종가가 SMA40 ±5% 안 |
| 5 | 나머지 | 종가 > SMA40이면 `Stage 2 Early`. 단 기울기가 −10%보다 가파르게 내려가면(−10% 미만) `stage: 4`, `Stage 4 Rebound`(하락 추세 속 반등)이다. 경계(−10%)는 Early다. 종가 ≤ SMA40이면 `Stage 4 Late` |

- **분류 불가**: SMA10, SMA40, 기울기 중 하나라도 없으면 `stage: null`, `stage_detail: null`, `stage_missing_reason: "insufficient_history"`가 된다. 기울기는 16주 전 40주선 대비 변화율이라, 40주선이 생긴 지 16주가 안 된 신규 상장주도 여기에 든다(2026-12-04부터, 전에는 기울기 0으로 읽혀 대부분 `Stage 4 Late`였다). 이런 종목도 `all_stocks`에 포함되고(2026-12-03 기준 40주 46종목, 30주 25종목), `distribution.unclassified_count`로 따로 센다. Stage 2 비율의 분모에서는 빠진다. 섹터 `Stage 2 %`, 종목 버블·트리맵의 Stage도 같은 규칙이다.
- **30주 기준**(`stage_ma=30`, 화면의 `30주`):
  - SMA40 자리에 SMA30을 넣고, 기울기는 주간 격자 16칸 전 SMA30 대비로 구한다. 임계값은 40주와 같다.
  - 30주 기울기를 구할 수 없으면 0으로 바꾸지 않고 분류 불가로 둔다(2026-12-02 기준 25종목).
  - 2026-12-03 기준 Stage 2는 40주 315개, 30주 307개다(분류 불가 40주 46, 30주 25).
- **`Stage 4 Rebound`**(SPEC-STAGE-EARLY-SLOPE-001, 2026-12-04): 5번 규칙의 −10% 문턱은 30주·40주 모두에 적용된다. 과거 데이터(2021-07~2026-08)에서 기울기 −10%보다 가파른 Early는 13주 뒤 성과가 시장 중앙값보다 3~9%p 낮았고, −5%보다 완만한 Early는 정식 Stage 2와 성과가 비슷했다. 2026-12-03 기준 30주 264종목, 40주 77종목이 Rebound다(예: 레인보우로보틱스는 30주선 기울기 −21%라 30주에서는 Rebound, 40주에서는 Stage 2). 화면에서는 일반 S4 배지로 그려진다. 문턱 값은 응답에 없다. 기울기는 `stage_basis.sma40_slope_pct`로 읽는다.
  - 이 옵션은 종목 Stage 응답(`/api/stage/overview` 계열)에만 적용된다. 섹터 순위·버블·트리맵·섹터 상세의 Stage는 늘 40주다.
- **근거값**: `stage_basis`(`close`, `sma10`, `sma40`, `sma40_slope_pct`, `dist_from_sma10_pct`, `dist_from_sma40_pct`, `ma_weeks`)에 있다. 필드 이름은 30주 기준에서도 `sma40`이므로 `ma_weeks`로 어느 기준인지 읽는다.
- **Stage 2 진입 후보**(`stage2_candidates`): Stage 2이면서 종가 > SMA10 > SMA40(30주 기준이면 SMA30), `volume_ratio` ≥ 1.5(값이 없으면 후보가 아니다), RS 12M ≥ 70, 1개월 수익률 > 0인 종목. 2026-12-03 기준 40주 20개, 30주 16개다.

### 4.5 종목 지표

| 필드 | 정의 | 단위 |
|---|---|---|
| `avg_tv_5d`, `avg_tv_60d` | 일봉 `VolumeWon` 최근 5·60일 평균 | 억 |
| `ud_tv_ratio` | 최근 50일 상승일 거래대금 합 ÷ 하락일 합. 하락일이 없으면 `no_down_days` | 배 |
| `dd_52w_pct` | 주봉 종가 ÷ 52주 최고 **종가** − 1. 장중 고가 기준보다 낙폭이 작게 나온다 | %(≤0) |
| `near_52w_high` | 52주 고가 2% 안 | bool |
| `volume_ratio` (`Vol배`) | 이번 주 거래량 ÷ 10주 평균 거래량. 10주 평균이 없는 신규 상장주는 `null`이고 `volume_ratio_missing_reason: "insufficient_history"`가 붙는다(화면 `–`, 정렬 맨 뒤, 2026-12-03 기준 6종목). 10주 평균이 0이고 이번 주 거래량도 0인 종목(거래정지 등, 77종목)은 `0.0`이다. 10주 평균이 0인데 이번 주 거래가 있으면(거래 재개 직후) `null`과 같은 사유다 | 배 |
| `weight_in_sector` | 섹터 안 시총 비중(상한 0.10) | 소수 |
| `trading_value` | 1W 기준 구간 거래대금 | 억 |
| `sma50`, `sma200` | 이름과 달리 주봉 10주선, 40주선(30주 기준이면 30주선). 분류 불가 종목은 `null`일 수 있다 | 원 |
| `chg_1w`, `chg_1m`, `chg_3m` | 수익률. `chg_1w`는 5세션 정의 | % |

### 4.6 가격 구조 배지

- **과열 `overheat`**(`pbg_thresholds`): 성분은 세 가지다. 일봉 50일선 대비 ≥ 30%, 주봉 10주선 대비 ≥ 15%, 3개월 수익률 ≥ 50%. 해당하는 성분이 0개면 `none`, 1개면 `extended`(화면 `연장`), 2개 이상이면 `overheated`(화면 `과열`)다. `evaluated`는 판정에 쓸 수 있었던 성분 수다.
- **`weekly30`**: 30주선 위치(`above`/`equal`/`below`)와 4주 기울기다. 기울기가 +1% 이상이면 `rising`, −1% 이하면 `falling`, 그 사이면 `flat`이다. 화면의 `30↑`/`30↓`/`30=`이고, Stage 기준(40/30)과 상관없다.
- **`weak_base`**(`weak_base_thresholds`). 13주 전은 주간 격자 13칸 전이다.
  - `collapsed_leader`(무너진 옛 주도주): 13주 전 RS 12M ≥ 85, 지금 < 60, 5일 평균 거래대금 ≥ 50억.
  - `base_candidate`(베이스 후보): 52주 최고 종가 대비 ≤ −20%, 30주선 `flat`, 13주 박스 폭(최고가−최저가)/최저가 ≤ 30%, RS 3M 등급 13주 변화 ≥ +5, 5일 평균 거래대금 ≥ 10억(`base_tv_floor`).
  - 입력이 없으면 `false`가 아니라 `null`과 사유가 온다.

### 4.7 시장 판단

- **분산일**: 지수 종가가 전일 대비 −0.2% 이상 하락하고 거래량이 전일보다 많은 날이다. 최근 25거래일에서 센다. 5개 이상이면 `pressure: true`. 거래량이 없거나 0인 날은 `skipped_days`로 센다.
- **팔로스루**: 25일 창의 최저 종가 뒤 반등 4~7일째 가운데, +1.25% 이상 오르고 거래량이 전일보다 많은 첫날.
- **조정**: 최근 252봉 최고 종가 대비 −5% 이하면 `in_correction`이다. `drawdown`은 소수(예: −0.05)다.
- **Breadth**(주봉 기준): 일봉 `stock_meta.market`으로 그 시장 종목만 센다. 과거 주도 지금 `stock_meta`에 있는 종목으로 세므로 상장폐지 종목은 빠진다.
  - `pct_above_sma50`: 종가 > 10주선 종목 비율.
  - `pct_above_sma200`: 종가 > 40주선 종목 비율.
  - `nh_nl_ratio`: 신고가 ÷ (신고가 + 신저가).
  - `ad_ratio`: 상승 종목 ÷ 하락 종목.
  - `breadth_score`: 위 네 값을 0.25씩 가중한 값.

### 4.8 검색 조건과 프리셋

| 프리셋 | 시총 | RS·수익률 | 패턴(AND) |
|---|---|---|---|
| `미너비니 풀` (`minervini_full`) | ≥ 1000억 | RS ≥ 70 + 트렌드 템플릿 | — |
| `Stage2 돌파` (`breakout_init`) | ≥ 1000억 | RS ≥ 70, 1W ≥ 3% | 종가 > EMA20, EMA20 > SMA50, 종가 > SMA200 |
| `Stage1 매집` (`stage1_accumulation`) | ≥ 1000억 | 1M ≥ −5% | 종가 > SMA200×0.95, 종가 < SMA200×1.05, SMA50 < SMA200×1.02 |

- **미너비니 트렌드 템플릿**(8개 모두 충족):
  1. 종가 > SMA150, 종가 > SMA200
  2. SMA150 > SMA200
  3. SMA200이 20일 전보다 높다
  4. SMA50 > SMA150, SMA50 > SMA200
  5. 종가 > SMA50
  6. 종가 ≥ 52주 저가 × 1.25
  7. 52주 고가 × 0.75 ≤ 종가 ≤ 52주 고가
  8. RS 12M ≥ 70
- **이동평균 출처**: 검색의 이동평균은 일봉 기준(`stock_meta`의 최신 일봉 값)이다. Stage 판정의 주봉 이동평균과 다르다.

### 4.9 테마 3일 등락률

- 정의: 소속 종목 3거래일 수익률의 **중앙값**이다.
- 기준일: 삼성전자의 일봉 최신일이고, `metadata.change_pct_3d_base_date`에 있다.
- 거래일 4개(오늘과 3거래일 전) 구간을 쓴다. 거래일 달력에서는 종목 수가 너무 적은 날짜를 뺀다.
- 유효한 소속 종목이 없으면 0이 아니라 `null`이다. 매칭 통계는 `metadata.change_pct_3d_match`에 있다.
- 장중이나 DB 업데이트 전에는 네이버가 주는 당일 `change_pct`와 기준일이 다르다.
- `빠른 조회`에서는 3일 값이 늘 비어 있다.

## 5. 로컬 API

모든 경로는 `http://127.0.0.1:8000/api` 아래에 있다. 쿼리 값이 정해진 패턴을 벗어나면 422가 온다. 예를 들어 `market`은 소문자 `all|kospi|kosdaq`만 받으므로 `KOSPI`를 보내면 422다.

**`{value, reason}` 래퍼**: 값이 없을 때 이유를 함께 담는 형식이다. `value`가 `null`이면 `reason`을 읽는다. 사유 코드는 `missing`, `insufficient`, `unavailable`, `not_in_group_universe`, `insufficient_history`, `below_liquidity_floor`, `no_down_days` 등이다.

### 5.1 조회

| 용도 | 호출 | 요점 |
|---|---|---|
| 데이터 신선도 | `GET /db/last-updated` | `latest_data_date`, `last_updated`, DB 크기(바이트) |
| 종목 전체 지표 | `GET /stage/overview?market=&group_by=&stage_ma=` | 응답 약 4.5MB, 수 초 걸린다. 아래 5.2절 |
| 섹터 순위 | `GET /sectors/ranking?period=1w\|1m\|3m&market=&group_by=` | 섹터 배열이 `data[]`(래퍼)와 `sectors[]`(평문) 두 개다. **`rs_1m_med`·`rs_1m_dir` 등은 `sectors[]`에만 있으니 섹터 값은 `sectors[]`에서 읽는다.** `period`는 `data[].rank`만 바꾸고, `sectors[].rank`는 늘 종합점수 순위다 |
| 섹터 상세 | `GET /sectors/{이름}/detail?market=&group_by=` | `sub_sectors[]`, `top_stocks[]`(RS 상위 5). **`top_stocks.chg_1m`은 소수다(0.11 = 11%).** 중분류면 `sub_sectors`가 비어 있다 |
| 섹터 목록 | `GET /sectors` | `{sector_name, count}` 목록(대분류) |
| 섹터 버블 | `GET /sectors/bubble?period=&market=` | 섹터별 초과수익률, RS 평균, 거래대금(억) |
| 종목 버블 | `GET /sectors/{이름}/bubble?period=&market=` | **`trading_value`는 원 단위다**(섹터 쪽은 억) |
| RRG | `GET /sectors/rrg?market=` | `rs_ratio`·`rs_momentum`(100 기준), `quadrant`, `trail[]` |
| 순위 추이 | `GET /sectors/history?weeks=1~52&period=&market=` | Bump 데이터. 마지막 점이 잠정값(`provisional`)일 수 있다 |
| 시장 | `GET /market/overview` | `breadth.kospi`·`breadth.kosdaq`(현재 값, 각 시장 종목만), `breadth_history[]`(주간 52개, KOSPI), `regime.kospi/kosdaq`, `cycle`(KOSPI 기준), `kospi`. `kosdaq` 지수 카드는 늘 `null`이다. 화면은 KOSPI Breadth만 보여 준다 |
| 트리맵 | `GET /market/treemap?period=` | 섹터·종목 시총과 수익률(%) |
| 차트 | `GET /chart/{코드}?timeframe=daily\|weekly` | `candles`, `volume`, `ma`, `rs_line`, `rs_summary`. 일봉은 최대 504봉, 주봉은 200봉. 잘못된 `timeframe`은 422가 아니라 400이다 |
| 재무 | `GET /analysis/{6자리 코드}` | 섹션별로 비어 있을 수 있다(금융사 등) |
| 테마 | `GET /themes/v2/snapshot`, `/themes/v2/quick` | `themes`, `strong_themes`, `stocks`, `leaders`, `multi_theme_stocks`, `metadata` |
| 종목→테마 태그 | `GET /themes/v2/stock-tags`, `/themes/v2/stock-tags/status` | `tags{코드: [{theme_id, theme_name, members}]}`, `completed_at` |
| 종목 검색 | `POST /screen` | 아래 5.3절 |
| AI 분석 이력 | `GET /ai-report/{코드}/history`, `GET /ai-report/goose/active` | 저장된 보고서 목록, 실행 중인 Goose 작업 |

### 5.2 `/stage/overview` 응답

- **최상위**:
  - 집계: `distribution{stage1..4, unclassified_count, total}`, `by_sector[]`(늘 대분류 단위).
  - 종목: `stage2_candidates[]`, `all_stocks[]`.
  - 기준: `stage_ma`(늘 있다), `w1_*`, `as_of_date`, `as_of_is_partial_week`, `return_window_days`.
  - 임계값: `pbg_thresholds`, `weak_base_thresholds`, `tv_thresholds`, `tv_windows`.
  - `group_by: "minor"`는 중분류를 요청했을 때만 붙는다.
- **종목(`all_stocks[]`)**:
  - 평문 값: `code`, `name`, `market`, `sector_major`, `sector_minor`, `stage`, `stage_detail`, `stage_missing_reason`, `rs_12m`, `rs_1m`, `rs_missing_reason`, `chg_1w/1m/3m`, `close`, `sma50`, `sma200`, `volume_ratio`, `volume_ratio_missing_reason`, `weight_in_sector`, `trading_value`, `near_52w_high`, `dd_52w_pct`, `is_tv_leader`, `tv_rank_in_group`.
  - 래퍼: `avg_tv_5d`, `avg_tv_60d`, `tv_share_in_group`, `ud_tv_ratio`.
  - 묶음: `stage_basis`, `weekly30`, `overheat`, `weak_base`(4.4~4.6절).
- **`group_by=minor`**: 종목의 그룹 값(`tv_share_in_group`, `tv_rank_in_group`, `is_tv_leader`)만 중분류 기준으로 바뀐다. `by_sector`와 `sector_major`는 그대로다.
- **`stage_ma=30`**: Stage, 분포, 후보, `stage_basis`, `sma200`이 30주선 기준으로 바뀐다. 30·40 외의 값은 422다.

### 5.3 `POST /screen`

| 필드 | 뜻 |
|---|---|
| `market_cap_min` | 억 |
| `chg_1d_min`, `chg_1w_min`, `chg_1m_min`, `chg_3m_min` | %. 1W는 `chg_1w_t5` 열로 거른다 |
| `rs_min` | RS 12M 등급 하한 |
| `avg_tv_5d_min` | 5일 평균 거래대금 하한(억) |
| `patterns` | 최대 5개. `{indicator_a, operator: gt\|gte\|lt\|lte, indicator_b, multiplier}` |
| `pattern_logic` | `AND`/`OR` |
| `markets` | 대문자 `KOSPI`/`KOSDAQ` |
| `sectors` | 대분류 이름 목록 |
| `sector_minors` | 중분류 이름 목록. `sectors`와 함께 주면 AND로 묶인다 |
| `codes` | 종목코드 목록 |
| `minervini_trend_template` | 트렌드 템플릿 8조건 |

- **응답**: `{total, sectors[{sector_name: "대분류 > 중분류", stock_count, stocks[]}]}`.
- **종목 필드**: `market_cap`(원), `change_1d`(%), `close`, `rs_12m`, 일봉 `ema10`, `ema20`, `sma50`, `sma100`, `sma200`, `trend_template_score`.

### 5.4 실행형 (승인 후에만)

| 호출 | 결과 |
|---|---|
| `POST /db/update` | 202 시작, 409 이미 실행 중. 진행은 `GET /db/status`(SSE) |
| `POST /themes/v2/stock-tags/collect` | 늘 202. 진행은 `/themes/v2/stock-tags/status`의 `state`(`idle`/`running`/`done`/`failed`) |
| `POST /ai-report/{코드}?mode=fast` | 빠른 분석(Codex CLI). SSE로 마크다운이 흘러온다. 같은 종목이 실행 중이거나 1분에 3회를 넘으면 429 |
| `POST /ai-report/{코드}?mode=deep` | Goose 분석(Claude CLI, 약 10분). 202 `{job_id}`. 서버 전체에서 한 번에 1건만 돌고, 다른 종목이 돌고 있으면 429 `goose_busy`. 진행은 `GET /ai-report/jobs/{id}/events`(SSE, `Last-Event-ID`로 이어 받기) |
| `POST /ai-report/jobs/{id}/cancel` | Goose 작업 취소 |

AI 보고서는 `backend/reports/<종목명>/`에 저장된다. 빠른 분석은 `YYYY-MM-DD.md`, Goose는 `goose/<run>/report.html`과 근거 파일이다. 저장본은 `GET /ai-report/{코드}/{파일명}`과 `GET /ai-report/{코드}/goose/{run}/report.html`로 읽는다.

## 6. DB 직접 읽기

| DB | 테이블 | 요점 |
|---|---|---|
| 일봉 `stock_data_daily.db` | `stock_prices` | Name, Date, OHLC, Volume, **`VolumeWon`(거래대금, 억 = (고+저+종)/3 × 거래량 ÷ 1억)**, `Change`(%), EMA10/20, SMA5~SMA200, `SMA200_20D_AGO`, `High52W`(250일 고가), `LOW_52W`, `FromSMA50`(%), `RS_Line`. 최근 730일 |
| 같은 파일 | `stock_meta` | 종목당 한 행(코드 키, 2,537행). `code`, `name`, `market`, `market_cap`(원), `sector_major`, `sector_minor`, `product`, `close`, `change_1d`(%), `chg_1w`(옛 정의), `chg_1w_t5`, `chg_1m`, `chg_3m`(**소수**), `rs_12m`, `rs_1m`, 일봉 이동평균, `open`·`high`·`low`(최신 일봉 시가·고가·저가, 맨 끝 열). DB 업데이트 때마다 통째로 다시 만든다 |
| 같은 파일 | `index_prices` | `KOSPI`/`KOSDAQ` 일봉 |
| 주봉 `stock_data_weekly.db` | `stock_prices` | Name, Date, OHLC, Volume, `VolumeSMA10`, `CHG_1W`~`CHG_12M`(소수), `SMA10/20/30/40`, `SMA40_Trend_1M~4M`, `MAX52`(52주 최고 종가), `min52`, `RS_1M`~`RS_12M`(단순 수익률), `RS_Line`. KOSPI·KOSDAQ 행이 섞여 있다 |
| 같은 파일 | `relative_strength` | Name, Date, `RS_12M/6M/3M/1M_Rating`(0~100) |

- **조인 키**: 가격 테이블과 `relative_strength`는 **종목명(Name)**으로 연결된다. 코드는 `stock_meta`에서 붙인다.
- **주봉 날짜 고르기**: 주봉 `stock_prices`에는 종목이 1~4개뿐인 날짜가 섞여 있다. 거래가 멈춘 종목의 마지막 주봉이라 정상 데이터다. 앱은 주간 격자를 만들 때 자동으로 뺀다. 직접 읽을 때는 `GROUP BY Date HAVING count(*) > 1000`인 날짜만 쓴다.
- **신규 상장주**: 40주선이 없는 신규 상장 종목도 DB와 `all_stocks`에 있다. 이 종목들은 Stage가 `null`이다.

## 7. AI 분석 기능

차트 셀의 `AI` 버튼을 누르면 모달이 열리고, 분석은 두 가지다.

- **빠른 분석**: Codex CLI로 마크다운 보고서를 만든다. 수 분이 걸린다.
- **Goose 분석**: Claude CLI로 DART 공시와 네이버 뉴스를 미리 받은 뒤 HTML 보고서를 만들고, 검수까지 한다. 약 10분이 걸린다.

두 분석 모두 사용자 구독을 쓰는 실행형이다. 사용자가 요청할 때만 시작한다. Goose는 서버 전체에서 한 번에 1건만 돈다.

## 8. 값을 읽을 때 알아 둘 함정

아래는 코드를 직접 읽어 확인한 동작이다(2026-12-03). 의도와 다를 수 있지만 지금은 이렇게 동작한다.

1. **Breadth 이력의 과거 주는 지금 상장된 종목으로 센다.** 시장 구분을 현재 `stock_meta.market`에서 읽기 때문에, 그 사이 상장폐지된 종목은 과거 주의 분모에서도 빠진다(52주 전 주 기준 약 1%).
2. **섹터 `Stage 2 %`는 늘 40주다.** 종목 Stage(40주)를 섹터별로 묶은 값과 같다(2026-12-04부터 대분류 29개·중분류 149개 모두 차이 0). Stage 기준을 30주로 골라도 섹터 값은 40주 그대로다.
3. **`volume_ratio`는 `null`일 수 있다.** 신규 상장주처럼 10주 평균 거래량이 없으면 `null`이다(2026-12-04 이전에는 분모가 1이 돼 수백만 배가 나왔다). 숫자로 가정한 계산·정렬에는 `null` 처리가 필요하다. 반대로 `0.0`은 거래정지처럼 최근 거래가 없는 종목이다.
4. **`rs_12m` 0.0은 "RS 최하위"가 아닐 수 있다.** 등급이 없으면 0.0이 되니 `rs_missing_reason`을 함께 본다.
5. **`sma50`·`sma200`은 주봉 10주선·40주선이다.** 일봉 50일선·200일선은 `/screen` 응답과 `stock_meta`에 있다.
6. **단위가 섞여 있다.**
   - 거래대금: 억(`avg_tv_*`, `VolumeWon`, 섹터 `trading_value`)과 원(종목 버블 `trading_value`)이 섞여 있다.
   - 시총: `market_cap`은 원이고 검색 입력은 억이다.
   - 수익률: 응답은 대부분 %다. `stock_meta`의 `chg_*`, 주봉 `CHG_*`, 섹터 상세 `top_stocks.chg_1m`, 시장 `correction.drawdown`은 소수다.
7. **Stage 2 Early가 늘 "상승 초입"은 아니다.** 장기선이 −10%까지 내려가는 중이어도 종가가 선 위면 Early다. 성과가 정식 Stage 2와 비슷한 구간은 기울기 −5%보다 완만할 때다. `stage_basis.sma40_slope_pct`를 함께 본다.

## 9. 최근 바뀐 계약 (2026-12-03 ~ 12-04)

| 변경 | 내용 |
|---|---|
| 기울기 없는 신규 상장주 분류 불가 (12-04) | 40주선이 생긴 지 16주가 안 돼 기울기가 없는 종목은 기울기 0이 아니라 분류 불가(`stage: null`, `stage_missing_reason: "insufficient_history"`)다. 12-03 기준 24종목, 40주 분류 불가 22 → 46, Stage 4 2,117 → 2,095, Stage 2 316 → 315, 진입 후보 그대로. 섹터 `Stage 2 %`는 대분류 17개·중분류 26개가 바뀐다(예: 화장품 19.23 → 17.65, 항공 54.55 → 60.0). 종목 버블·트리맵의 `stage`도 `null`일 수 있다. 30주 응답은 그대로다 |
| Stage 4 Rebound (12-04) | 종가가 장기선 위여도 16주 기울기가 −10% 미만이면 `stage: 4`, `stage_detail: "Stage 4 Rebound"`다. 30주·40주 모두 적용. 12-03 기준 40주 Stage 2 393 → 316, 30주 571 → 307. 섹터 `Stage 2 %`도 같은 규칙으로 내려간다(예: 운송 30.2 → 25.6). 진입 후보 40주 21 → 20, 30주 29 → 16. 응답 키는 그대로다. 예전 판정으로 읽으려면 `Stage 4 Rebound`를 `Stage 2 Early`로 바꿔 읽는다 |
| `volume_ratio` null (12-04) | 10주 평균 거래량이 없으면 `null` + `volume_ratio_missing_reason: "insufficient_history"`(12-03 기준 신규 상장 6종목). 거래정지처럼 평균·이번 주 거래량이 모두 0이면 `0.0`. 진입 후보에는 늘 숫자가 있다 |
| 작은 중분류 거래대금 지표 (12-04) | `group_by=minor` 순위 응답의 `excluded[]` 중 `insufficient_members` 항목에 거래대금 그룹 지표 8키가 선택 키로 붙는다(4.3절). 대분류 응답과 `data[]`는 그대로다 |
| 화면만 (12-04) | Sector Analysis 단위 전환 중 로딩 표시, 제외 영역 사유 한글 표시와 칩. 응답 변화 없음 |
| 중분류 그룹 단위 | `group_by=minor`를 `/stage/overview`, `/sectors/ranking`, `/sectors/{이름}/detail`에서 받는다. `/screen`에는 `sector_minors`가 생겼다. 붙이지 않은 기본 응답은 그대로다. 순위 응답은 중분류 모드에서 `group_by` 에코와 `parent_major`를 더한다 |
| 신규 상장주 포함 | `all_stocks`가 2,515종목에서 2,537종목이 됐다. 분류할 수 없는 종목은 `stage: null`과 `stage_missing_reason`으로 온다. 이 종목들의 `sma50`·`sma200`·`chg_1m`은 `null`일 수 있다. 분포와 섹터별 집계 값은 그대로다 |
| 30주 Stage 선택 | `/stage/overview?stage_ma=30\|40`(기본 40). 기본 응답의 값은 그대로이고, 최상위 `stage_ma`와 종목별 `stage_basis.ma_weeks` 두 키만 늘었다 |
| 베이스 후보 유동성 하한 | 5일 평균 거래대금 10억 이상 조건이 추가됐다(`weak_base_thresholds.base_tv_floor`) |
| 테마 3일 등락률 | 소속 종목 3거래일 수익률 중앙값으로 채운다. 기준일은 `metadata.change_pct_3d_base_date` |
| 시장별 Breadth | `breadth.kospi`가 전 종목(2,537)에서 KOSPI 종목(822)만 세도록 바뀌었고, `breadth.kosdaq`이 새로 채워진다. 52주 이력과 시장 판단도 KOSPI 종목 기준이다. 12-03 기준 `% > SMA50` 39.77 → 37.23 |
| 지수 기울기 | `kospi.sma200_slope`는 저장된 40주선 16주 변화율 그대로, `kospi.sma50_slope`는 10주선의 4주 전 대비 변화율이다. 전에는 비율을 가격으로 읽어 수만 단위 값이 나왔다. 시장 판단의 `SMA50 slope` 기준도 이 값을 쓴다(12-03 기준 −0.1104, 신뢰도 66 → 83) |
| 섹터 Stage 2 % | 섹터 순위·상세의 40주선 기울기를 종목 Stage와 같은 저장 비율로 바꿨다. 12-03 기준 대분류 29개 중 12개 값이 내려갔다(최대 비철금속 −2.94%p). 섹터 순위는 그대로다 |
| 패턴 조건 Open·High·Low | 종가 대신 최신 일봉 시가·고가·저가로 계산한다. `stock_meta`에 `open`·`high`·`low` 열이 붙었다(DB 업데이트 때 자동으로 추가되고 채워진다) |
