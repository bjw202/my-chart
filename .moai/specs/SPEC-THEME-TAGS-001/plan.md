# SPEC-THEME-TAGS-001 — 구현 계획 (plan.md)

이 문서는 결정이 바뀔 가능성이 큰 것부터 적는다. 저장 위치·갱신 시점·표시 화면이 정해지지 않으면 run을 시작할 수 없다. 그래서 §1(결정이 필요한 질문)이 맨 앞이고, 기계적인 수집 코드(cursor 따라가기)는 뒤쪽 마일스톤에 둔다.

근거 자료는 `research.md`, 요구사항은 `spec.md` §3, 인수 기준은 `acceptance.md`다. 시간 예측은 쓰지 않는다. 우선순위(Priority High/Medium/Low)와 순서만 적는다.

> v0.1.1: plan-audit 1회차의 작성자 결함을 반영했다. 사용자 결정은 내리지 않았다. 인수 기준 번호는 옛 AC-009를 AC-008에 합치면서 한 칸씩 당겨졌다(옛 010 → 009 … 옛 016 → 015).

---

## §1 결정이 필요한 질문

각 질문에 선택지, 확인된 사실, 선택지별 비용, 작업자 추천을 적었다. **추천은 추천일 뿐이며 이 문서는 어느 가지도 고르지 않았다.** 결정이 나면 spec.md v0.2.0에서 요구사항 제목의 조건부 표시를 지우고 가지 하나만 남긴다.

추천의 공통 기준은 세 가지다. 테마 캐시 수동 갱신 설계(REQ-NT3-015/016)를 건드리지 않는다. 카드 t37과 겹치는 파일을 줄인다. 영향 범위를 작게 잡는다.

### Q1 [NEEDS CLARIFICATION: 저장 위치]

| 선택지 | 내용 | 사실 | 비용·위험 |
|---|---|---|---|
| (a) 브라우저 저장소 | 테마 캐시처럼 `localStorage`에 둔다 | 브라우저마다 따로 있다(research.md C11). 지금 테마 캐시는 테마 탭만 쓴다. 브라우저는 네이버를 직접 부를 수 없어 수집은 어차피 백엔드가 한다 | 다른 브라우저·다른 기기에서는 태그가 비어 보인다. 백엔드는 수집 결과를 저장하지 않고 메모리에 들고 있다가 화면에 한 번 넘겨야 하므로, 그 사이 서버가 재시작되면 결과가 사라진다. **요구사항 넷을 다시 써야 한다:** REQ-TTG-005(이전 결과 보존 주체가 백엔드에서 화면으로), REQ-TTG-011(저장된 연결이 아니라 방금 끝난 수집 결과를 돌려준다), REQ-TTG-014(컨테이너가 백엔드가 아니라 브라우저 저장소에서 읽는다), 그리고 Q5는 뜻을 잃는다(아래 Q1×Q5 표). 인수 기준 AC-TTG-005·009·010도 함께 바뀐다. **테마 캐시 항목을 확장하는 방식은 REQ-TTG-010과 충돌한다.** 별도 키를 쓰면 충돌은 없지만 위 한계는 남는다 |
| (b) 백엔드가 쓰는 별도 파일 | 예: `Output/naver_theme_stock_tags.json` | `Output/`은 git 추적 밖(C22). 운영 DB를 건드리지 않는다. 서버를 다시 띄워도 남고, 모든 브라우저가 같은 값을 본다 | 원자적 쓰기(임시 파일 → 이름 바꾸기)를 지켜야 한다. 파일 위치를 설정 상수 한 곳에서만 정해야 시험이 운영 파일을 건드리지 않는다(위험 R10) |
| (c) 운영 DB 새 테이블 | `stock_data_daily.db`에 테이블 추가 | 지금 테이블은 `stock_prices`·`stock_meta` 둘(C12). 새 경로에서 운영 DB에 쓴다 | DB 업데이트와 동시에 쓰면 잠금 충돌 가능(미실측). 업데이트가 파일을 새로 만드는지 확인하지 않았다. 카드 t37이 DB 업데이트 경로를 건드린다. 위치 기반 INSERT 사고 전례(lessons #8) |

Q1×Q5 조합(화면이 태그를 받는 경로):

| Q1 \ Q5 | (a) 별도 엔드포인트 | (b) stage 응답에 합치기 |
|---|---|---|
| (a) 브라우저 저장소 | Q5 무의미. 수집이 끝나면 화면이 결과를 한 번 받아 브라우저에 저장하고, 이후 컨테이너는 브라우저 저장소에서 읽는다. 받는 통로는 수집 상태 조회 응답(Q2=(b)일 때)이 된다 | 성립하지 않는다(stage 응답은 백엔드 저장을 읽을 수 없다) |
| (b) 파일 · (c) DB | 새 엔드포인트가 저장을 읽어 돌려준다 | `stage_service`가 저장을 읽어 종목마다 붙인다 |

- **작업자 추천: (b) 별도 파일.** 운영 DB와 테마 캐시를 둘 다 건드리지 않고, 브라우저와 무관하게 같은 값을 보여 준다.

### Q2 [NEEDS CLARIFICATION: 갱신 시점]

| 선택지 | 내용 | 사실 | 비용·위험 |
|---|---|---|---|
| (a) 테마 수동 갱신과 함께 | 테마 탭 "갱신" 버튼이 태그 수집까지 한다 | 지금 갱신은 약 30초로 안내된다(`ThemeAnalysis.tsx:234`, `:247`, `:291`). 예산 상수 `SNAPSHOT_TIMEOUT_BUDGET = 30`(`config.py:27`). quick 모드는 상세를 부르지 않는다(`service.py:80`) | 30초가 약 4.5분이 된다. quick 모드에서는 동작할 수 없다. **갱신 버튼의 동작과 안내 문구를 바꾸므로 REQ-TTG-010 [HARD]와 REQ-NT3-016(정본은 CONSOLIDATED)에 정면으로 걸린다. 이 가지를 고르려면 사용자가 그 두 요구사항을 먼저 풀어야 하며, 풀기 전에는 이 가지로 run할 수 없다.** `ThemeAnalysis.tsx`는 카드 t37의 "기준 시각" 작업과도 겹친다 |
| (b) 별도의 명시적 버튼 | 태그를 보여 주는 화면에 "테마 태그 새로 받기" 버튼. 백엔드는 시작 요청을 받으면 바로 응답하고 뒤에서 수집, 상태는 따로 조회 | DB 업데이트가 같은 구조다(`POST /api/db/update` 202 + 백그라운드 스레드, C20) | 새 엔드포인트 2개(시작·상태). 진행 중 표시가 필요하다. "이미 수집 중"을 409로 알리면 화면에 "DB update already in progress"가 뜬다(C21, 위험 R7) |
| (c) DB 업데이트 파이프라인 안 | 일봉 DB 업데이트 끝에 태그 수집을 붙인다 | DB 업데이트는 `db_service.start_update`가 백그라운드로 돈다(C20) | DB 업데이트가 약 4.5분 길어지고, 그 동안 네이버 호출이 붙는다. 카드 t37(데이터 최신성)이 같은 경로를 건드린다. 업데이트 실패와 태그 실패가 섞인다. 화면 쪽 기댓값(진행 표시를 어디에 둘지, 409 문구를 그대로 둘지)은 v0.2.0에서 정해야 run할 수 있다 |
| (d) 정해진 시각의 자동 수집 | 예: 장 마감 뒤 하루 한 번 백엔드가 스스로 수집 | 백엔드에 정해진 시각에 작업을 돌리는 장치가 없다(research.md C25) | 실행 장치(스케줄러)를 새로 만들어야 한다. 사용자가 누르지 않아도 하루 302회 호출이 나간다(매너 정책 REQ-NT2-NF-001). 테마 쪽 "갱신은 사람이 누를 때만"이라는 원칙(REQ-NT3-016)과 결이 다르다. 서버가 그 시각에 꺼져 있으면 돌지 않는다. 화면·단언은 v0.2.0에서 정해야 run할 수 있다 |

- **작업자 추천: (b) 별도 버튼.** 테마 캐시 설계를 그대로 두고, t37과 겹치지 않으며, 사용자가 누를 때만 302회 호출이 일어난다. (d)를 추천하지 않는 이유: 새 실행 장치와 무인 호출이 이 카드의 범위보다 크다.

### Q3 [NEEDS CLARIFICATION: 표시 화면] (여러 개 선택 가능)

| 선택지 | 그리는 곳 | 사실 | 비용·위험 |
|---|---|---|---|
| 종목 표 | `StockExplorer` → `StockTable` | `/api/stage/overview`를 `useQuery`로 받는다(C14). 웨이브 3의 배선 누락 전례(C15). 새 열을 만들면 `COLLAPSE_ORDER`와 그 시험을 바꿔야 한다(C16) | 이름 칸 아래에 붙이면 열 접기 순서를 건드리지 않는다. 행이 높아진다 |
| 차트 셀 머리글 | `ChartGrid` → `ChartCell` | `ChartGrid`가 마운트 때 한 번 조회해 덧붙인다(C17) | `ChartCell.tsx`는 보고서가 "같은 웨이브에 넣지 않는다"고 적은 겹침 파일이다(Q2·S1·S2·S5·S9) |
| 종목 상세 | `ChartCell` 안의 `AnalysisModal` | 셀 버튼으로 열리고 `fetchAnalysis(code)`로 받는다(C18) | `ChartCell.tsx`를 거치거나 모달이 직접 조회해야 한다. 모달은 811줄짜리 파일이다 |

- **작업자 추천: 종목 표 먼저, 하나만.** 차트 셀·종목 상세는 후속 카드로 둔다. 겹침 파일을 피하고, 컨테이너 렌더 시험을 한 화면에 집중할 수 있다.

### Q4 [NEEDS CLARIFICATION: 종목당 표시 개수·순서·자리·생략 표기·툴팁]

| 항목 | 선택지 | 사실·비용 |
|---|---|---|
| 개수 N | 1 / 2 / 3 / 전부 | 종목당 테마 수 분포는 전체 수집 전에는 모른다(research.md §7). 테마 265개·연결 6,559개라 평균은 종목당 수 개로 **추정**되나, 큰 테마(자동차부품 145, 2차전지 143)에 걸친 종목은 더 많을 수 있다. "전부"면 생략 표기가 필요 없지만 행 높이가 종목마다 달라진다 |
| 순서 | (i) 테마 크기 오름차순 (ii) 오늘 테마 등락률 (iii) 네이버 응답 순서 | (i)은 작은 테마가 더 구체적인 재료라는 가정. 저장된 `members`만으로 정해져 결정적이다. (ii)는 수집 시각의 등락률이라 날이 지나면 낡는다. **(ii)를 고르면 REQ-TTG-002의 조건부 가지가 켜져 연결마다 수집 시각의 테마 등락률(`changeRate`)을 함께 저장해야 하고, 저장 계약(REQ-TTG-008)과 AC-TTG-002·011의 단언도 늘어난다.** (iii)은 상세 응답이 종목 등락률 순(`sectorSortType=CHANGE_RATE`)이라 테마 순서를 뜻하지 않는다 |
| 자리 | 이름 칸 아래 작은 글씨 / 새 열 | 새 열이면 `stockTableColumns.ts`와 그 시험이 바뀐다(C16) |
| 생략 표기 | (가) `+k` (나) 생략 개수 없이 말줄임 `…` (다) 표시하지 않음(툴팁에서만 확인) | (가)는 몇 개가 더 있는지 보인다. (다)는 화면이 가장 조용하지만 더 있다는 사실이 툴팁을 열어야만 보인다. N이 "전부"면 이 항목은 필요 없다 |
| 툴팁 내용 | (가) 테마 전체 목록 + 수집 완료 시각 (나) 테마 전체 목록만 (다) 툴팁 없음 | 완료 시각이 있으면 태그가 얼마나 오래된 값인지 보인다. (다)를 고르면 생략 표기 (다)와 함께 쓸 수 없다(숨긴 테마를 볼 길이 없다). 결측 세 경우의 원인 안내(REQ-TTG-013)는 이 선택과 무관하게 툴팁에 남는다 |

- **작업자 추천: N=2, 생략 표기 `+k`, 툴팁에 전체 목록과 수집 완료 시각. 테마 크기 오름차순(같으면 테마 이름). 이름 칸 아래.** 분포가 관측되면(AC-TTG-014 뒤) N을 다시 볼 수 있다.

### Q5 [NEEDS CLARIFICATION: 화면 전달 경로]

| 선택지 | 내용 | 비용·위험 |
|---|---|---|
| (a) 별도 엔드포인트 | 예: `GET /api/themes/v2/stock-tags`. 컨테이너가 따로 받아 종목 코드로 붙인다 | 테마 라우터·프런트 테마 API 파일만 바뀐다. 태그 조회가 실패해도 종목 표는 그대로 나온다(REQ-TTG-013) |
| (b) `/api/stage/overview`에 합치기 | `all_stocks` 각 항목에 태그 필드 추가 | `stage_service.py`·`schemas/stage.py`·`types/stage.ts`가 바뀐다. 차트 그리드·시장 개요(`MarketOverview.tsx`)도 같은 응답을 받는다. 카드 t37이 DB 업데이트 뒤 다시 받는 화면을 손볼 때 같은 응답 모양과 엮인다. 태그만 따로 실패하는 경우가 없어 AC-TTG-012 (다)를 v0.2.0에서 바꿔 써야 한다 |

Q1=(a)와의 조합은 Q1 아래 표를 따른다.

- **작업자 추천: (a) 별도 엔드포인트.**

### Q6 [NEEDS CLARIFICATION: 기존 스냅샷의 50개 잘림]

오케스트레이터 질문 목록의 추가 항목(Q-extra, "기존 상위 20 스냅샷도 cursor를 따라야 하나")에 해당한다.

| 선택지 | 내용 | 비용·위험 |
|---|---|---|
| (a) 그대로 둔다 | 기존 v2 스냅샷·quick은 호출 수·파라미터 무변경(REQ-TTG-007). 잘림은 기록하고 후속 카드로 | 상위 20 테마에 큰 테마가 들어오면 주도주·멀티테마가 계속 50종목만 보고 계산된다 |
| (b) 함께 고친다 | 기존 스냅샷의 상세 호출도 cursor를 끝까지 따른다 | 상위 20 테마가 모두 50 이하면 호출은 그대로, 큰 테마 하나당 1~2회 늘어난다(최악 20 → 60회, 약 +36초 **추정**). 30초 예산·안내 문구와 부딪친다 — 안내 문구를 고치면 REQ-TTG-010 [HARD]에 걸리고, 고치지 않으면 안내가 실제보다 짧아진다. `service.py`가 바뀌고 `leaders`·`multi_theme_stocks` 값이 달라진다 |

- **작업자 추천: (a) 그대로 두고 후속 카드로.** 이 카드는 새 저장·표시이고, 기존 갱신 시간을 늘리는 일은 따로 판단하는 편이 영향이 작다.

### 추천안 묶음 (참고)

Q1=(b) 파일, Q2=(b) 별도 버튼, Q3=종목 표, Q4=N 2·크기 오름차순·이름 칸 아래·`+k`·툴팁(전체 목록 + 완료 시각), Q5=(a) 별도 엔드포인트, Q6=(a) 그대로. 이 묶음에서 t37과 겹칠 수 있는 파일은 `StockExplorer.tsx` 하나다(§6).

---

## §2 run 사전 점검

### depends_on

| SPEC | 상태 | 확인 명령 |
|---|---|---|
| SPEC-THEME-TABLE-FIX-001 | `completed` | `grep -n "^status" .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md` → `status: completed` (2026-12-02 확인) |

`SPEC-NAVER-THEME-003`·`SPEC-NAVER-THEME-CONSOLIDATED`는 `status: Implemented`(enum 밖)라 related_specs로만 둔다. CONSOLIDATED가 003을 대체하므로 REQ-NT3-015/016의 현재 정본은 CONSOLIDATED다(spec.md A6).

### 결정 확인

run을 시작하기 전에 spec.md가 v0.2.0으로 올라가 요구사항 제목의 조건부 표시가 모두 사라졌고, 이 문서 §1의 질문 제목이 결정 기록으로 바뀌었는지 확인한다. 두 명령은 표지의 모양(요구사항 제목 줄, 질문 제목 줄)만 센다. HISTORY·본문 설명·이 명령 줄 자체는 세지 않는다.

```bash
grep -cE '^#{4} REQ-.*[[]조건부: Q' .moai/specs/SPEC-THEME-TAGS-001/spec.md   # 결정 뒤 기대: 0 (v0.1.1에서는 7)
grep -cE '^### Q[0-9]+ [[]NEEDS CLARIF' .moai/specs/SPEC-THEME-TAGS-001/plan.md   # 결정 뒤 기대: 0 (v0.1.1에서는 6)
```

---

## §3 수정 예정 파일 목록

이 표가 acceptance.md §C 변경 허용 목록의 정본이다. 두 문서의 목록은 같아야 한다. 결정 뒤에는 선택된 가지의 행만 남긴다.

### §3.1 모든 선택지 공통

| 파일 | 변경 | 요구사항·인수 기준 |
|---|---|---|
| `backend/services/naver_theme_v2/crawler.py` | `fetch_theme_detail`에 선택 인자 `cursor`(기본값 없음 = 지금과 같은 요청) 추가, 매너 간격을 프로세스 전체에서 지키도록 요청 하나 단위의 잠금 추가 | REQ-TTG-001·006·007 |
| `backend/services/naver_theme_v2/parser.py` | 상세 응답의 다음 cursor 읽기 | REQ-TTG-001·003 |
| `backend/services/naver_theme_v2/config.py` | 테마당 쪽 수 상한, 저장 위치 상수(Q1=b일 때) | REQ-TTG-003·008 |
| `backend/services/naver_theme_v2/stock_tags.py` (신규) | 전수 수집·연결 만들기·저장·읽기·수집 상태·뒤에서 실행 | REQ-TTG-001~006·008 |
| `tests/test_naver_theme_v2_crawler.py` | cursor 인자·간격 잠금 시험 | AC-TTG-001·006 |
| `tests/test_naver_theme_v2_parser.py` | 상세 cursor 파싱 시험 | AC-TTG-001·003 |
| `tests/test_naver_theme_v2_stock_tags.py` (신규) | 수집·저장·단일 실행·수집 중 스냅샷 비차단 시험 | AC-TTG-001~006·008 |
| `tests/test_naver_theme_v2_service.py` | 기존 스냅샷 호출 무변경 대조 시험 추가 | AC-TTG-007 |
| `frontend/src/components/common/ThemeTags.tsx` (신규) | 태그 표시 컴포넌트(N개·생략 표기·툴팁·결측) | REQ-TTG-012·013 |
| `frontend/src/components/common/__tests__/ThemeTags.test.tsx` (신규) | 표시 단위 시험 | AC-TTG-011·012의 **보조**. 판정은 Q3 행의 컨테이너 시험이 한다(acceptance.md §A-4) |
| `CHANGELOG.md` | `[Unreleased]` 항목 | — |
| `.moai/specs/SPEC-THEME-TAGS-001/**` | SPEC 문서·증거 | — |

### §3.2 선택지별 추가 파일

| 질문 | 가지 | 추가 파일 |
|---|---|---|
| Q1 | (a) 브라우저 저장소 | `frontend/src/components/common/themeTagsStorage.ts` (신규), `frontend/src/components/common/__tests__/themeTagsStorage.test.ts` (신규) |
| Q1 | (b) 파일 | 없음(공통 행의 `config.py`·`stock_tags.py`). 운영 파일 `Output/naver_theme_stock_tags.json`은 git 밖이라 diff에 나타나지 않는다 |
| Q1 | (c) DB 테이블 | 없음(테이블 생성·쓰기는 `stock_tags.py` 안). 운영 DB 파일은 git 밖 |
| Q2 | (a) 테마 갱신과 함께 | **허용 파일 없음.** REQ-TTG-010 [HARD]와 REQ-NT3-016에 걸린다. 사용자가 두 요구사항을 풀기로 결정하면 v0.2.0에서 이 행과 §3.3 금지 목록을 함께 고친다. 그때의 후보: `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx`, `frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx`, `backend/services/naver_theme_v2/service.py`, `backend/routers/themes.py`, `tests/test_naver_theme_v2_routes.py` |
| Q2 | (b) 별도 버튼 | `backend/routers/themes.py`, `tests/test_naver_theme_v2_routes.py`, `frontend/src/api/themes.ts`, `frontend/src/api/__tests__/themes.test.ts` + Q3에서 고른 컨테이너 파일(버튼 자리) |
| Q2 | (c) DB 업데이트 안 | `backend/services/db_service.py`, `tests/test_db_service.py` (화면 쪽 파일은 v0.2.0에서 화면·단언과 함께 정한다) |
| Q2 | (d) 정해진 시각 | v0.2.0에서 실행 장치의 위치와 함께 정한다(지금은 허용 파일 없음) |
| Q3 | 종목 표 | `frontend/src/components/StockExplorer/StockExplorer.tsx`, `frontend/src/components/StockExplorer/StockTable.tsx`, `frontend/src/components/StockExplorer/__tests__/StockExplorerThemeTags.test.tsx` (신규, 컨테이너 시험 — AC-TTG-010·011·012 판정). Q4에서 새 열을 고르면 `frontend/src/components/StockExplorer/stockTableColumns.ts`, `frontend/src/components/StockExplorer/__tests__/stockTableColumns.test.ts` 추가 |
| Q3 | 차트 셀 | `frontend/src/components/ChartGrid/ChartGrid.tsx`, `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/ChartGrid/__tests__/ChartGridThemeTags.test.tsx` (신규, 컨테이너 시험 — AC-TTG-010·011·012 판정) |
| Q3 | 종목 상세 | `frontend/src/components/AnalysisModal.tsx`, `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/ChartGrid/__tests__/ChartCellAnalysisThemeTags.test.tsx` (신규, 컨테이너 시험 — AC-TTG-010·011·012 판정) |
| Q5 | (a) 별도 엔드포인트 | `backend/routers/themes.py`, `tests/test_naver_theme_v2_routes.py`, `frontend/src/api/themes.ts`, `frontend/src/api/__tests__/themes.test.ts` |
| Q5 | (b) stage 응답에 합치기 | `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts`, 해당 백엔드 시험 파일(`tests/`에 `stage_service` 시험 파일이 없어 v0.2.0에서 새 이름을 정해 이 표에 추가) |
| Q6 | (a) 그대로 | 없음 |
| Q6 | (b) 함께 고친다 | `backend/services/naver_theme_v2/service.py` (+ 공통 행의 `tests/test_naver_theme_v2_service.py`) |

### §3.3 건드리지 않는 파일

| 파일 | 이유 |
|---|---|
| `backend/services/naver_theme/**` (V1) | REQ-TTG-016 |
| `frontend/src/components/common/MetricCell.tsx` | REQ-TTG-016, 결측 표기 정본 |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | REQ-TTG-010 [HARD]. 예외 없음 — Q2=(a)를 고르려면 먼저 이 요구사항을 푸는 사용자 결정이 필요하다(§1 Q2) |
| `frontend/src/api/client.ts` | 409 문구 변환은 다른 화면 공통 동작(C21). 새 엔드포인트가 409를 쓰지 않는 것으로 피한다 |
| `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py` | 카드 t37 소유 |
| `.moai/specs/SPEC-NAVER-THEME-*/**`, `.moai/specs/SPEC-THEME-TABLE-FIX-001/**` | 다른 SPEC 문서 |
| 운영 DB·`Output/` 아래 파일 | 시험과 run 단계 검증은 임시 경로만 쓴다(Q1=b·c여도 시험에서는 운영 경로 금지) |

---

## §4 기술 접근

결정에 기대지 않는 부분만 적는다.

1. **cursor 따라가기.** 상세 호출에 선택 인자 `cursor`를 더한다. 인자를 주지 않으면 지금과 똑같은 요청이 나가야 한다(REQ-TTG-007). 다음 cursor는 목록용 `parse_list_next_cursor`와 같은 규칙(`isSuccess`·`hasNext`·`cursor`)으로 읽는다. 다음 쪽이 있다는데 cursor가 없거나 비었을 때, 같은 cursor가 다시 올 때, 쪽 수가 상한에 닿을 때 멈추고 오류 항목을 남긴다(REQ-TTG-003). 받은 종목이 `members`보다 많아도 그것만으로는 멈추지 않는다. 반복은 쪽 수 상한이 끝낸다.
2. **목록 상한은 실패다.** 목록이 `LIST_MAX_PAGES`(`config.py:24`)에 닿았는데 아직 다음 쪽이 있다고 하면, 뒤쪽 테마를 못 읽은 것이므로 수집 실패로 처리하고 이전 결과를 지킨다(REQ-TTG-005).
3. **연결 만들기.** 목록의 테마별 `members`(상승+보합+하락)를 연결에 함께 싣는다. 종목 코드는 6자리 문자열 그대로 둔다(C12). 같은 쌍은 한 번만. Q4에서 순서 (ii)를 고르면 목록의 `changeRate`도 싣는다(REQ-TTG-002 조건부 가지).
4. **저장은 한 단위로 갈아 끼운다.** 읽는 쪽이 반쯤 쓴 결과를 보지 않게 한다(REQ-TTG-008). 방법은 저장 위치에 따라 다르다 — 파일은 임시 이름으로 쓴 뒤 바꿔 끼우기, DB는 트랜잭션 하나, 브라우저 저장소는 키 하나에 한 번 쓰기. 목록을 다 못 읽었거나 연결이 0개면 저장하지 않는다(REQ-TTG-005).
5. **수집 상태.** spec.md §3.0의 모양(`state`·`started_at`·`finished_at`·`themes_read`·`link_count`·`error_count`·`failure_reason`, 오류 항목은 `theme_id`·`stage`·`reason`)을 그대로 쓴다. 서버가 재시작되면 상태는 `idle`로 돌아오고 저장된 결과는 남는다.
6. **긴 작업은 요청 밖에서, 잠금은 요청 하나만.** 수집은 그것을 시작한 요청 밖(뒤의 스레드)에서 돈다. 시작 요청은 바로 돌아온다. 동시에 두 번 시작하지 않는다(REQ-TTG-006). 매너 간격 잠금은 네이버 요청 하나를 보내는 동안만 잡고, 수집 전체 동안 잡지 않는다. 그래야 수집 중에 누른 테마 갱신이 수집 끝까지 기다리지 않는다(REQ-TTG-006, 위험 R12).
7. **매너 간격은 프로세스 전체에서.** 지금 간격은 잠금 없는 전역 시각으로 지킨다(C6). 새 수집과 테마 탭 스냅샷이 겹쳐도 연속 두 요청 사이가 0.7초 이상이 되게 묶는다.
8. **화면은 컨테이너에서 받아 넘긴다.** 태그 조회는 화면 컨테이너(추천안이면 `StockExplorer`)가 하고, 행 컴포넌트는 받은 값만 그린다. 시험은 컨테이너를 그려서 확인한다(REQ-TTG-014, acceptance.md §A-4).
9. **결측은 공용 글리프.** `MISSING_TEXT`를 import해서 쓰고 새 글리프를 만들지 않는다(REQ-TTG-013).

---

## §5 마일스톤 (결정 위험 순)

| 순서 | 마일스톤 | 우선순위 | 내용 | 끝났다는 증거 |
|---|---|---|---|---|
| M0 | 기준선 | High | BASE SHA 기록, 기존 테마·종목 표 시험 실행 결과 저장 | progress.md §E.2에 명령·출력 |
| M1 | 결정 반영 | High | Q1~Q6 결정 → spec.md v0.2.0, plan.md 결정 기록, acceptance.md §C 가지 정리. **v0.2.0에서는 요구사항·인수 기준을 더하지 않고 기존 항목을 바꿔 쓴다**(현재 REQ 16·AC 15, Tier M 상한 16·16) | §2의 `grep -cE` 두 줄이 0 |
| M2 | 저장 계약 | High | 저장 단위·한 단위 갈아 끼우기·실패 시 보존·운영 DB 읽기 전용 (Q1) | AC-TTG-005·008 |
| M3 | 화면 전달과 표시 | High | 제공 경로(Q5), 표시 컴포넌트(Q4), 컨테이너 배선(Q3) | AC-TTG-009~012 (컨테이너 렌더 포함) |
| M4 | 갱신 흐름 | High | 결정된 계기에만 수집, 진행 표시, 단일 실행 (Q2) | AC-TTG-013 |
| M5 | cursor 전수 수집 | Medium | crawler cursor 인자, parser 다음 cursor, 연결 만들기, 끝나지 않거나 끊긴 cursor, 일부 실패 | AC-TTG-001~004 |
| M6 | 매너·비차단·기존 경로 보호 | Medium | 요청 단위 간격 잠금, 뒤에서 실행·단일 실행, 수집 중 스냅샷 비차단, 기존 스냅샷·quick 무변경 대조 | AC-TTG-006·007·015 |
| M7 | 라이브 관측·마감 | Low | 횟수 제한 라이브 프로브, CHANGELOG, MX 태그 | AC-TTG-014, CHANGELOG 항목 |

TDD로 진행한다. M2~M6 각각 실패하는 시험을 먼저 쓰고 RED 출력을 §E.2에 남긴다. 시험 사이 의존이 있어 실제 작성 순서는 M5를 M2보다 먼저 해도 된다. 위 순서는 검토 순서다(결정이 바뀌면 다시 짜야 할 것부터).

---

## §6 카드 t37과 겹칠 수 있는 파일

카드 t37(데이터 최신성)은 병렬로 진행된다. 전달받은 t37의 범위는 `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py`, DB 업데이트 뒤 다시 받는 화면, 테마 화면의 "기준 시각" 표시(아마 `ThemeAnalysis.tsx`)다. t37의 정확한 파일 목록은 받지 못했다(research.md §7).

| 이 SPEC의 파일 | 해당 가지 | 겹침 | 근거 |
|---|---|---|---|
| `frontend/src/components/StockExplorer/StockExplorer.tsx` | Q3=종목 표 (추천) | **가능성 있음, 미확인** | DB 업데이트 뒤 다시 받는 화면 후보. `DataLoadContext`의 `useQuery`를 쓴다(`StockExplorer.tsx:11`, `:40`) |
| `frontend/src/components/ChartGrid/ChartGrid.tsx` | Q3=차트 셀 | **가능성 있음, 미확인** | 마운트 때 한 번만 조회한다(C17). t37이 다시 받기를 붙일 후보 |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | Q2=(a) (REQ-TTG-010 해제가 먼저 필요) | **겹침 확실** | t37의 "기준 시각" 표시 |
| `backend/services/db_service.py` | Q2=(c) | **겹침 가능성 높음** | DB 업데이트 경로 |
| `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts` | Q5=(b) | **가능성 있음, 미확인** | 다시 받는 화면들이 같은 응답을 쓴다 |
| `Output/stock_data_daily.db` (런타임) | Q1=(c) | **실행 시점 겹침** | DB 업데이트와 같은 파일에 쓴다 |
| 그 밖의 §3.1 공통 파일 | — | 없음 | t37 범위에 테마 v2 백엔드가 없다 |

- 추천안 묶음에서 겹칠 수 있는 파일은 `StockExplorer.tsx` 하나다. 변경은 태그 조회 훅 호출과 `StockTable`에 넘기는 prop 한 줄로 작게 묶어, 병합 충돌이 나도 손으로 풀기 쉽게 한다.
- 병합 순서는 리더가 정한다. 먼저 병합된 쪽 뒤에 이 브랜치를 맞추고 컨테이너 렌더 시험(AC-TTG-010·012)을 다시 돌린다.

---

## §7 위험

| # | 위험 | 대응 |
|---|---|---|
| R1 | cursor 사슬이 끝나지 않거나 개수가 `members`와 다르다(가정 A2) | REQ-TTG-003 끊기, AC-TTG-014에서 라이브 관측 |
| R2 | 302회 호출로 네이버가 막는다 | 매너 간격 유지, 결정된 계기에만, 동시 실행 금지(REQ-TTG-006·015) |
| R3 | 새 수집과 테마 탭 스냅샷이 겹쳐 간격이 깨진다(C6) | 요청 단위 간격 잠금, AC-TTG-006 (가)에서 두 스레드 동시 호출로 대조 |
| R4 | 4.5분 동안 서버가 응답하지 않는다(C7) | 뒤의 스레드에서 실행, 시작 요청은 바로 돌아옴, 상태 조회 분리. AC-TTG-006 (다) |
| R5 | 컨테이너가 값을 넘기지 않아 화면에 안 보인다(웨이브 3) | 컨테이너 렌더 시험(acceptance.md §A-4, AC-TTG-010·012) |
| R6 | 쓰기 도중 중단으로 반쯤 쓴 결과 | 저장 위치별 한 단위 쓰기, AC-TTG-008 (나) |
| R7 | "이미 수집 중"을 409로 돌려주면 화면에 "DB update already in progress"가 뜬다(C21) | 상태 본문으로 알리고 409를 쓰지 않는다. `client.ts`는 고치지 않는다 |
| R8 | t37과 병합 충돌 | §6, 변경을 작게 |
| R9 | Q1=(c)일 때 DB 업데이트와 쓰기 충돌 | (c)를 고르면 run 전에 잠금 동작 확인을 M2에 추가 |
| R10 | 시험이 운영 `Output/` 파일이나 운영 DB, 실제 네이버를 건드린다 | 저장 경로를 설정 상수 한 곳에서 정하고 시험은 `tmp_path`로 바꿔 끼운다. 기존 스냅샷 경로를 부르는 시험은 `enrich_market_cap`을 대역으로 바꾼다(research.md C28). 네트워크는 `requests.Session.get` 대역으로 막는다(기존 crawler 시험 방식) |
| R11 | 종목 표에 없는 코드(ETF 등)가 연결에 섞인다(A3) | 저장은 하되 화면은 표에 있는 종목만 그린다. 비율은 AC-TTG-014에서 관측 |
| R12 | 수집 중에 테마 탭 갱신을 누르면, 스냅샷의 요청 약 26회가 수집 요청과 번갈아 0.7초 간격을 기다려 평소보다 길어진다(대략 두 배로 **추정**, 미실측). v2 스냅샷 라우트는 `async def` 안에서 동기 호출을 하므로(C7) 그 시간 동안 이벤트 루프가 막혀 다른 화면 요청도 늦어질 수 있다(추론). REQ-TTG-007은 요청 수·모양만 묶고 시간은 묶지 않는다 | 잠금은 요청 하나 단위로만 잡아 스냅샷이 수집 끝까지 기다리지 않게 한다(REQ-TTG-006, AC-TTG-006 (다)). "약 30초" 안내 문구는 바꾸지 않는다(REQ-TTG-010). 실제 지연은 병합 뒤 라이브 확인에서 "수집 중 테마 갱신 1회"의 걸린 시간을 재어 progress.md에 남긴다(acceptance.md 완료 정의). 지연이 커서 문제면 후속 카드로 다룬다 |

---

## §8 MX 태그 계획

`code_comments: ko`이므로 설명은 한국어로 쓴다.

| 위치 | 태그 | 내용 |
|---|---|---|
| `stock_tags.py` 수집 진입 함수 | `@MX:ANCHOR` + `@MX:REASON` | 라우트·뒤에서 실행·시험이 부르는 단일 진입점 |
| `stock_tags.py` 뒤에서 실행하는 부분 | `@MX:WARN` + `@MX:REASON` | 스레드·단일 실행 잠금, 테마 스냅샷과 간격 공유 |
| `crawler.py` 간격 잠금 | `@MX:WARN` + `@MX:REASON` | 모듈 전역 상태 + 잠금, 매너 정책, 요청 하나 단위로만 잡는 이유(R12) |
| `crawler.py` `fetch_theme_detail` cursor 인자 | `@MX:NOTE` | `page`는 무시되고 다음 쪽은 cursor로만 온다(research.md §1.2) |
| `stock_tags.py` 저장부 | `@MX:NOTE` | 한 단위 갈아 끼우기, 실패 시 이전 결과 보존 |
| 화면 컨테이너의 태그 조회·전달 줄 | `@MX:NOTE` | 행이 아니라 컨테이너가 넘긴다(웨이브 3 전례, AC-TTG-010) |
| (Q6=a일 때) `service.py` 상세 루프 | 태그 추가 안 함 | 파일을 건드리지 않는다. 잘림은 research.md·후속 카드에 기록 |

---

## §9 알려진 갭

- 결정 Q1~Q6이 열려 있다(§1).
- 종목당 테마 수 분포와 실제 수집 시간은 전체 수집 뒤에만 안다(research.md §7).
- 수집 중 테마 갱신의 실제 지연은 측정하지 않았다(R12).
- 카드 t37의 정확한 파일 목록을 받지 못했다(§6).
- Q5=(b)의 백엔드 시험 파일 이름은 정하지 않았다(§3.2).
- V1 라우트는 앱 화면에서 쓰이지 않지만(research.md C8) 그 정리는 이 카드 범위 밖이다.
