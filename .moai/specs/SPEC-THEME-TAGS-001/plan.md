# SPEC-THEME-TAGS-001 — 구현 계획 (plan.md)

> 배치 원칙: **뒤집힐 가능성이 큰 결정을 위로, 기계적 작업을 아래로.** 맨 앞의 "결정 기록"이 사람의 판단이 들어간 부분이고, 마일스톤은 그 판단이 확정된 뒤의 실행 순서다.
> 이 문서는 plan 단계 산출물이다(v0.2.0). 코드는 건드리지 않았고 서버도 띄우지 않았다. 근거 자료는 `research.md`, 요구사항은 `spec.md` §3, 인수 기준은 `acceptance.md`다. 시간 예측은 쓰지 않는다. 우선순위(Priority High/Medium/Low)와 순서만 적는다.
> 코드 줄 번호는 HEAD `305fa9d` 기준이다(이 세션에서 다시 읽음).

---

## 결정 기록

여섯 건 모두 2026-12-02 사용자가 정했다(사용자 결정). 모두 작업자가 추천한 안이다. 각 항목에 무엇을 골랐는지, 그 결과 무엇이 바뀌는지, 버린 안이 무엇이었는지를 적었다.

추천의 공통 기준이었던 세 가지는 그대로 지켜진다. 테마 캐시 수동 갱신 설계(REQ-NT3-015/016)를 건드리지 않는다. 카드 t37과 겹치는 파일을 줄인다. 영향 범위를 작게 잡는다.

### Q1 — 저장 위치

결정됨 (2026-12-02, 사용자 결정): Q1 = (b) — 백엔드가 쓰는 별도 파일 `Output/naver_theme_stock_tags.json`. 브라우저 저장소와 운영 DB 새 테이블은 쓰지 않는다.

- 바뀌는 것: `config.py`에 저장 위치 상수 하나를 둔다(시험은 이 상수를 `tmp_path`로 바꿔 끼운다). `stock_tags.py`가 임시 이름으로 쓴 뒤 바꿔 끼우는 방식으로 한 단위 저장을 한다(REQ-TTG-008). `Output/`은 git 추적 밖이라(research.md C22) 운영 파일은 diff에 나타나지 않는다. 운영 DB에는 쓰지 않는다(REQ-TTG-009).
- 버린 안: (a) 브라우저 `localStorage` — 브라우저마다 따로 있고, 서버가 결과를 들고 있다가 넘기는 사이 재시작되면 사라지며, 요구사항 셋(REQ-005·011·014)을 다시 써야 했다. (c) 운영 DB 새 테이블 — DB 업데이트와의 잠금 충돌이 미실측이고 카드 t37의 DB 업데이트 경로와 엮이며, 위치 기반 INSERT 사고 전례가 있다(lessons #8). `themeTagsStorage.ts`는 만들지 않는다.

### Q2 — 갱신 시점

결정됨 (2026-12-02, 사용자 결정): Q2 = (b) — 종목 표 화면의 별도 버튼("테마 태그 새로 받기"). 수집 시작 요청은 202로 바로 돌아오고, 화면은 수집이 도는 동안 상태를 조회한다. 테마 수동 갱신(REQ-NT3-016)과 REQ-TTG-010은 그대로이며, 태그 수집을 테마 갱신에 합치지 않는다.

- 바뀌는 것: 라우터에 엔드포인트 셋(태그 읽기, 수집 시작, 수집 상태)이 생긴다(§4-8). "이미 수집 중"은 409가 아니라 202와 함께 본문의 `state: "running"`으로 알린다. `client.ts`의 409 변환(research.md C21)이 "DB update already in progress"를 띄우기 때문이다(위험 R7). 버튼과 진행 표시는 새 컴포넌트 파일 하나에 담아 `StockExplorer.tsx`의 변경을 줄인다(§6.1).
- 버린 안: (a) 테마 갱신 버튼과 함께 — REQ-TTG-010 [HARD]와 REQ-NT3-016에 정면으로 걸리고, 30초 안내가 약 4.5분이 되며, quick 모드에서 동작할 수 없다. (c) 일봉 DB 업데이트 안 — DB 업데이트를 약 4.5분 늘리고 실패가 섞이며 카드 t37의 경로와 겹친다. (d) 정해진 시각의 자동 수집 — 실행 장치가 없고(research.md C25) 사람이 누르지 않아도 하루 302회 호출이 나간다. `db_service.py`는 건드리지 않는다.

### Q3 — 표시 화면

결정됨 (2026-12-02, 사용자 결정): Q3 = 종목 표만. 차트 셀 머리글과 종목 상세에는 표시하지 않는다. `ChartCell.tsx`는 바뀌지 않는다.

- 바뀌는 것: 컨테이너는 `StockExplorer`, 행은 `StockTable`이다. 컨테이너 렌더 시험은 `StockExplorer`를 그린다(acceptance.md §A-4).
- 버린 안: 차트 셀 머리글(`ChartGrid`·`ChartCell`) — `ChartCell.tsx`는 같은 웨이브에 넣지 않기로 한 겹침 파일이다. 종목 상세(`AnalysisModal`) — `ChartCell.tsx`를 거치거나 811줄짜리 모달이 직접 조회해야 한다. 둘 다 후속 카드로 다룰 수 있다.

### Q4 — 표시 개수·순서·자리·생략 표기·툴팁

결정됨 (2026-12-02, 사용자 결정): 종목당 테마 2개. 순서는 테마 소속 종목 수 오름차순, 같으면 테마 이름순. 자리는 이름 칸 아래. 나머지는 `+k`로 보인다. 툴팁에는 그 종목의 테마 전체 목록과 수집 완료 시각이 있다.

- 바뀌는 것: 연결은 `members`(소속 종목 수)를 가진다(REQ-TTG-002). 이름 칸(`StockTable.tsx:277-280`) 안에 태그를 붙이므로 열 접기 순서(`COLLAPSE_ORDER`)와 `stockTableColumns.ts`는 바뀌지 않는다. 결측 세 경우의 원인 안내(REQ-TTG-013)는 툴팁에 그대로 들어간다.
- 버린 안: 개수 1·3·전부, 순서 (ii) 오늘 테마 등락률(수집 시각 값이라 낡고 `changeRate`를 따로 저장해야 했다) · (iii) 네이버 응답 순서(테마 순서를 뜻하지 않는다), 자리 "새 열", 생략 표기 말줄임·표시 안 함, 툴팁 "목록만"·"없음". 그래서 `changeRate`는 저장하지 않는다. 분포가 관측되면(AC-TTG-014 뒤) 개수는 후속 카드에서 다시 볼 수 있다.

### Q5 — 화면 전달 경로

결정됨 (2026-12-02, 사용자 결정): Q5 = (a) — 별도 엔드포인트. `/api/stage/overview`에 합치지 않는다. `stage_service.py`, `schemas/stage.py`, `types/stage.ts`는 바뀌지 않는다.

- 바뀌는 것: `backend/routers/themes.py`와 `frontend/src/api/themes.ts`만 바뀐다. 태그 조회가 실패해도 종목 표는 그대로 나온다(REQ-TTG-013).
- 버린 안: (b) stage 응답에 합치기 — 차트 그리드·시장 개요가 같은 응답을 받고, 카드 t37의 다시 받기 작업과 응답 모양이 엮이며, 태그만 따로 실패하는 경우가 사라진다.

### Q6 — 기존 스냅샷의 50개 잘림

결정됨 (2026-12-02, 사용자 결정): Q6 = (a) — 기존 스냅샷의 50개 잘림은 그대로 둔다. 후속 카드로 넘기며, 카드를 만들지는 리더가 사용자에게 따로 묻는다. 이 SPEC의 새 종목→테마 수집 경로는 cursor를 끝까지 따라가 모든 테마의 소속 종목을 받는다.

- 바뀌는 것: `service.py`는 건드리지 않는다. 기존 v2 스냅샷·quick의 요청 수와 파라미터는 그대로다(REQ-TTG-007, AC-TTG-007 [불변]). 잘림은 CHANGELOG의 알려진 한계로 적는다.
- 버린 안: (b) 함께 고친다 — 큰 테마마다 호출이 1~2회 늘어 30초 예산·안내 문구와 부딪치고(안내를 고치면 REQ-TTG-010 [HARD]에 걸린다), `leaders`·`multi_theme_stocks` 값이 달라진다.

### 결정 반영에 쓴 plan-audit 2회차 지적

- N1(빈 쪽 가장자리 경우): "빈 쪽은 연결을 더하지 않을 뿐 멈춤 조건이 아니다"로 맞췄다(spec.md REQ-TTG-003 근거, acceptance.md §E). 요구사항은 늘리지 않았다.
- N2(테마 캐시 키): AC-TTG-015에 `theme-analysis-cache` 문자열이 운영 소스 diff에 새로 나타나지 않는다는 검사를 더했다.
- N3(AC-008 (라) 판정 문장): "출력의 모든 줄이 `mode=ro` URI를 쓰는 `sqlite3.connect`이다(쓰기 SQL 줄은 0개)"로 바꿨다.

---

## §2 run 사전 점검

### depends_on

| SPEC | 상태 | 확인 명령 |
|---|---|---|
| SPEC-THEME-TABLE-FIX-001 | `completed` | `grep -n "^status" .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md` → `status: completed` (2026-12-02 확인) |

`SPEC-NAVER-THEME-003`·`SPEC-NAVER-THEME-CONSOLIDATED`는 `status: Implemented`(enum 밖)라 related_specs로만 둔다. CONSOLIDATED가 003을 대체하므로 REQ-NT3-015/016의 현재 정본은 CONSOLIDATED다(spec.md A6).

### 결정 확인

두 명령은 표지의 모양(요구사항 제목 줄의 조건부 표시, 질문 제목 줄의 명확화 표지)만 센다. HISTORY·본문 설명·이 명령 줄 자체는 세지 않는다. v0.2.0에서 둘 다 0이어야 run을 시작한다(v0.1.1에서는 7과 6이었다).

```bash
grep -cE '^#{4} REQ-.*[[]조건부: Q' .moai/specs/SPEC-THEME-TAGS-001/spec.md   # 기대: 0
grep -cE '^### Q[0-9]+ [[]NEEDS CLARIF' .moai/specs/SPEC-THEME-TAGS-001/plan.md   # 기대: 0
```

---

## §3 수정 예정 파일 목록

이 표가 acceptance.md §C 변경 허용 목록의 정본이다. 두 목록은 같다. "v0.1.1 대비" 칸은 v0.1.1의 공통 행 또는 추천안 가지 행에 있던 파일이면 "유지", v0.2.0에서 처음 들어온 파일이면 "추가"다.

### §3.1 허용 파일 (22행)

| # | 파일 | 변경 | 요구사항·인수 기준 | v0.1.1 대비 |
|---|---|---|---|---|
| 1 | `backend/services/naver_theme_v2/crawler.py` | `fetch_theme_detail`에 선택 인자 `cursor`(주지 않으면 지금과 같은 요청), 매너 간격을 프로세스 전체에서 지키는 요청 하나 단위의 잠금 | REQ-TTG-001·006·007 | 유지 |
| 2 | `backend/services/naver_theme_v2/parser.py` | 상세 응답의 다음 cursor 읽기 | REQ-TTG-001·003 | 유지 |
| 3 | `backend/services/naver_theme_v2/config.py` | 테마당 쪽 수 상한, 태그 저장 파일 위치 상수 | REQ-TTG-003·008 | 유지 |
| 4 | `backend/services/naver_theme_v2/stock_tags.py` (신규) | 전수 수집·연결 만들기·한 단위 저장·읽기·수집 상태·뒤에서 실행·단일 실행 | REQ-TTG-001~006·008·009 | 유지 |
| 5 | `backend/routers/themes.py` | 태그 읽기·수집 시작(202)·수집 상태 엔드포인트 셋 | REQ-TTG-011·015 | 유지 (Q2=b·Q5=a 행) |
| 6 | `tests/test_naver_theme_v2_crawler.py` | cursor 인자·간격 잠금 시험 | AC-TTG-001·006 | 유지 |
| 7 | `tests/test_naver_theme_v2_parser.py` | 상세 cursor 파싱 시험 | AC-TTG-001·003 | 유지 |
| 8 | `tests/test_naver_theme_v2_stock_tags.py` (신규) | 수집·저장·단일 실행·수집 중 스냅샷 비차단 시험 | AC-TTG-001~006·008 | 유지 |
| 9 | `tests/test_naver_theme_v2_service.py` | 기존 스냅샷 호출 무변경 시험 추가 | AC-TTG-007 | 유지 |
| 10 | `tests/test_naver_theme_v2_routes.py` | 새 엔드포인트 셋의 응답 시험 | AC-TTG-009 | 유지 (Q2=b·Q5=a 행) |
| 11 | `frontend/src/api/themes.ts` | 태그·수집 상태 타입, 읽기·시작·상태 조회 함수 | REQ-TTG-011·015 | 유지 (Q2=b·Q5=a 행) |
| 12 | `frontend/src/api/__tests__/themes.test.ts` | 새 함수의 요청 경로·응답 변환 시험 | AC-TTG-009 보조 | 유지 (Q2=b·Q5=a 행) |
| 13 | `frontend/src/components/common/ThemeTags.tsx` (신규) | 태그 표시 컴포넌트(2개·`+k`·툴팁·결측) | REQ-TTG-012·013 | 유지 |
| 14 | `frontend/src/components/common/__tests__/ThemeTags.test.tsx` (신규) | 표시 단위 시험 | AC-TTG-011·012의 **보조**. 판정은 행 17의 컨테이너 시험(acceptance.md §A-4) | 유지 |
| 15 | `frontend/src/components/StockExplorer/StockExplorer.tsx` | import 2줄, 훅 호출 1줄, 수집 막대 1줄, `StockTable` prop 1줄(§6.1) | REQ-TTG-014·015 | 유지 (Q3=종목 표 행) |
| 16 | `frontend/src/components/StockExplorer/StockTable.tsx` | 선택 prop `themeTags`, 이름 칸 아래 `ThemeTags`(§6.2) | REQ-TTG-012·013·014 | 유지 (Q3=종목 표 행) |
| 17 | `frontend/src/components/StockExplorer/__tests__/StockExplorerThemeTags.test.tsx` (신규) | 컨테이너 렌더 시험 | AC-TTG-010·011·012·013 판정 | 유지 (Q3=종목 표 행) |
| 18 | `frontend/src/components/StockExplorer/useThemeTags.ts` (신규) | 태그 읽기·수집 시작·수집 중 상태 조회·완료 뒤 다시 읽기를 묶은 훅 `useThemeTags`와 타입 `ThemeTagsState` | REQ-TTG-011·013·015 | **추가** (v0.1.1의 "Q3 컨테이너 파일" 자리를 새 파일로 분리) |
| 19 | `frontend/src/components/StockExplorer/ThemeTagsCollectBar.tsx` (신규) | "테마 태그 새로 받기" 버튼, 진행 중 표시, 마지막 수집 완료 시각 | REQ-TTG-015 | **추가** (위와 같은 이유) |
| 20 | `frontend/src/styles/global.css` | 태그·수집 막대 클래스 몇 줄 추가(기존 규칙 무변경) | REQ-TTG-012 | **추가** (기존 `.stock-name`·`.stock-code` 규칙이 이 파일에 있다, `global.css:2297-2298`) |
| 21 | `CHANGELOG.md` | `[Unreleased]` 항목(sync가 작성) | — | 유지 |
| 22 | `.moai/specs/SPEC-THEME-TAGS-001/**` | SPEC 문서·증거 | — | 유지 |

### §3.2 v0.1.1에서 지운 행 (고르지 않은 가지)

| 가지 | 지운 파일 |
|---|---|
| Q1 (a) 브라우저 저장소 | `frontend/src/components/common/themeTagsStorage.ts`, `frontend/src/components/common/__tests__/themeTagsStorage.test.ts` |
| Q1 (c) DB 테이블 | (추가 파일 없던 가지 — 운영 DB 쓰기 경로 자체가 사라짐) |
| Q2 (a) 테마 갱신과 함께 | 후보로만 적혀 있던 `ThemeAnalysis.tsx`·`ThemeAnalysis.test.tsx`·`service.py` 등 — 허용된 적 없음 |
| Q2 (c) DB 업데이트 안 | `backend/services/db_service.py`, `tests/test_db_service.py` |
| Q2 (d) 정해진 시각 | (허용 파일 없던 가지) |
| Q3 차트 셀 | `frontend/src/components/ChartGrid/ChartGrid.tsx`, `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/ChartGrid/__tests__/ChartGridThemeTags.test.tsx` |
| Q3 종목 상세 | `frontend/src/components/AnalysisModal.tsx`, `frontend/src/components/ChartGrid/__tests__/ChartCellAnalysisThemeTags.test.tsx` |
| Q4 새 열 | `frontend/src/components/StockExplorer/stockTableColumns.ts`, `frontend/src/components/StockExplorer/__tests__/stockTableColumns.test.ts` |
| Q5 (b) stage 응답 | `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts` |
| Q6 (b) 함께 고친다 | `backend/services/naver_theme_v2/service.py` |

### §3.3 건드리지 않는 파일

| 파일 | 이유 |
|---|---|
| `backend/services/naver_theme/**` (V1) | REQ-TTG-016 |
| `frontend/src/components/common/MetricCell.tsx` | REQ-TTG-016, 결측 표기 정본 |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | REQ-TTG-010 [HARD], 사용자 결정 Q2 |
| `backend/services/naver_theme_v2/service.py` | 사용자 결정 Q6, REQ-TTG-007 |
| `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/ChartGrid/ChartGrid.tsx`, `frontend/src/components/AnalysisModal.tsx` | 사용자 결정 Q3 |
| `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts` | 사용자 결정 Q5 |
| `frontend/src/components/StockExplorer/stockTableColumns.ts` | 사용자 결정 Q4(이름 칸 아래) |
| `backend/services/db_service.py` | 사용자 결정 Q2 |
| `frontend/src/api/client.ts` | 409 문구 변환은 다른 화면 공통 동작(C21). 새 엔드포인트가 409를 쓰지 않는 것으로 피한다 |
| `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py` | 카드 t37 소유 |
| `.moai/specs/SPEC-NAVER-THEME-*/**`, `.moai/specs/SPEC-THEME-TABLE-FIX-001/**` | 다른 SPEC 문서 |
| 운영 DB·`Output/` 아래 파일 | 시험과 run 단계 검증은 임시 경로만 쓴다 |

---

## §4 기술 접근

1. **cursor 따라가기.** 상세 호출에 선택 인자 `cursor`를 더한다. 인자를 주지 않으면 지금과 똑같은 요청이 나가야 한다(REQ-TTG-007). 다음 cursor는 목록용 `parse_list_next_cursor`와 같은 규칙(`isSuccess`·`hasNext`·`cursor`)으로 읽는다. 다음 쪽이 있다는데 cursor가 없거나 비었을 때, 같은 cursor가 다시 올 때, 쪽 수가 상한에 닿을 때 멈추고 오류 항목을 남긴다(REQ-TTG-003). 종목이 없는 쪽은 연결을 더하지 않을 뿐 그것만으로 멈추지 않는다. 받은 종목이 `members`보다 많아도 멈추지 않는다. 반복은 쪽 수 상한이 끝낸다.
2. **목록 상한은 실패다.** 목록이 `LIST_MAX_PAGES`(`config.py:24`)에 닿았는데 아직 다음 쪽이 있다고 하면, 뒤쪽 테마를 못 읽은 것이므로 수집 실패로 처리하고 이전 결과를 지킨다(REQ-TTG-005).
3. **연결 만들기.** 목록의 테마별 `members`(상승+보합+하락)를 연결에 함께 싣는다. 종목 코드는 6자리 문자열 그대로 둔다(C12). 같은 쌍은 한 번만. `changeRate`는 싣지 않는다(Q4).
4. **저장은 한 단위로 갈아 끼운다.** 같은 폴더의 임시 이름으로 다 쓴 뒤 이름을 바꿔 끼운다. 읽는 쪽은 반쯤 쓴 결과를 보지 않는다(REQ-TTG-008). 목록을 다 못 읽었거나 연결이 0개면 저장하지 않는다(REQ-TTG-005). 파일 위치는 `config.py` 상수 하나에서만 읽는다.
5. **수집 상태.** spec.md §3.0의 모양(`state`·`started_at`·`finished_at`·`themes_read`·`link_count`·`error_count`·`failure_reason`, 오류 항목은 `theme_id`·`stage`·`reason`)을 그대로 쓴다. 상태는 프로세스 메모리에 두며, 서버가 재시작되면 `idle`로 돌아오고 저장된 결과는 남는다.
6. **긴 작업은 요청 밖에서, 잠금은 요청 하나만.** 수집은 그것을 시작한 요청 밖(뒤의 스레드)에서 돈다. 시작 요청은 바로 202로 돌아온다. 이미 돌고 있으면 새로 시작하지 않고 같은 202에 `state: "running"`을 담는다(REQ-TTG-006). 매너 간격 잠금은 네이버 요청 하나를 보내는 동안만 잡는다. 그래야 수집 중에 누른 테마 갱신이 수집 끝까지 기다리지 않는다(위험 R12).
7. **매너 간격은 프로세스 전체에서.** 지금 간격은 잠금 없는 전역 시각으로 지킨다(C6). 새 수집과 테마 탭 스냅샷이 겹쳐도 연속 두 요청 사이가 0.7초 이상이 되게 묶는다.
8. **엔드포인트 셋.** 경로 이름은 run이 기존 v2 라우트(`/themes/v2/...`, `routers/themes.py:53`, `:74`)에 맞춰 정한다. 예: `GET /api/themes/v2/stock-tags`(종목 코드별 연결 + 수집 상태, 저장 없음이면 200 빈 결과), `POST /api/themes/v2/stock-tags/collect`(202 + 상태), `GET /api/themes/v2/stock-tags/status`(상태만). 상태 조회를 따로 두는 이유는 수집 중 되풀이 조회 때 연결 6,559개를 매번 받지 않기 위해서다. 새 모듈도 네이버 주소를 `config.py`에서만 읽는다(기존 `test_endpoint_url_from_config_only`·`test_no_inline_url_in_crawler_service`, `tests/test_naver_theme_v2_routes.py:82`, `:119`).
9. **화면은 컨테이너에서 받아 넘긴다.** `StockExplorer`가 훅 `useThemeTags`를 부르고, 그 결과를 `StockTable`과 수집 막대에 넘긴다. 행 컴포넌트는 받은 값만 그린다. 진행 상태 조회는 수집이 도는 동안에만 되풀이하고, `done`이 되면 태그를 다시 읽는다(REQ-TTG-015). 시험은 컨테이너를 그려서 확인한다(REQ-TTG-014, acceptance.md §A-4).
10. **결측은 공용 글리프.** `MISSING_TEXT`를 import해서 쓰고 새 글리프를 만들지 않는다(REQ-TTG-013).

---

## §5 마일스톤 (결정 위험 순)

| 순서 | 마일스톤 | 우선순위 | 내용 | 끝났다는 증거 |
|---|---|---|---|---|
| M0 | 기준선 | High | BASE SHA 기록, 기존 테마·종목 표 시험과 `typecheck`·`lint` 실행 결과 저장 | progress.md §E.2에 명령·출력 |
| M1 | 저장 계약 | High | 태그 저장 파일, 한 단위 갈아 끼우기, 실패 시 보존, 운영 DB 읽기 전용 | AC-TTG-005·008 |
| M2 | 화면 전달과 표시 | High | 엔드포인트 셋, `useThemeTags`, `ThemeTags`, `StockTable` 이름 칸, `StockExplorer` 배선 | AC-TTG-009~012 (컨테이너 렌더 포함) |
| M3 | 갱신 흐름 | High | 버튼으로만 수집, 202 + 상태 조회, 진행 표시, 단일 실행, 완료 뒤 다시 읽기 | AC-TTG-013 |
| M4 | cursor 전수 수집 | Medium | crawler cursor 인자, parser 다음 cursor, 연결 만들기, 끝나지 않거나 끊긴 cursor, 일부 실패 | AC-TTG-001~004 |
| M5 | 매너·비차단·기존 경로 보호 | Medium | 요청 단위 간격 잠금, 뒤에서 실행·단일 실행, 수집 중 스냅샷 비차단, 기존 스냅샷·quick 무변경, 금지 파일·캐시 키 점검 | AC-TTG-006·007·015 |
| M6 | 라이브 관측·마감 | Low | 횟수 제한 라이브 프로브, MX 태그, §C.4 범위 점검 | AC-TTG-014, §C.4 |

TDD로 진행한다(`quality.yaml:4`). M1~M5 각각 실패하는 시험을 먼저 쓰고 RED 출력을 §E.2에 남긴다. 시험 사이 의존 때문에 실제 작성 순서는 M4를 M1보다 먼저 해도 된다. 위 순서는 검토 순서다(뒤집히면 다시 짜야 할 것부터). 요구사항 16개·인수 기준 15개(Tier M 상한 16·16)는 run 중에 늘리지 않는다.

---

## §6 카드 t37과 겹칠 수 있는 파일

카드 t37(데이터 최신성)은 병렬로 진행된다. 전달받은 t37의 범위는 `my_chart/db/weekly.py`, `my_chart/analysis/sector_advanced.py`, DB 업데이트 뒤 다시 받는 화면, 테마 화면의 "기준 시각" 표시다. t37의 정확한 파일 목록은 받지 못했다(research.md §7). 이 SPEC의 허용 파일 중 t37과 겹칠 수 있는 것은 `StockExplorer.tsx` 하나이며(DB 업데이트 뒤 다시 받는 화면 후보), `global.css`는 겹침이 확인되지 않았다(미확인). 테마 v2 백엔드 파일은 t37 범위에 없다.

병합 순서는 리더가 정한다. 먼저 병합된 쪽 뒤에 이 브랜치를 맞추고 컨테이너 렌더 시험(AC-TTG-010·012·013)과 기존 `StockExplorer` 시험 4개를 다시 돌린다.

### §6.1 `StockExplorer.tsx` 변경 범위 (HEAD `305fa9d`, 292줄)

더하는 줄만 있고 지우거나 고치는 줄은 없다. 모두 5줄(+ `@MX:NOTE` 주석 1줄)이다.

| # | 위치 | 더하는 내용 |
|---|---|---|
| 1 | import 묶음 끝, `:15`(`usePublishVisibleCount` import) 바로 뒤 | `import { useThemeTags } from './useThemeTags'` |
| 2 | 같은 자리, 1 다음 줄 | `import { ThemeTagsCollectBar } from './ThemeTagsCollectBar'` |
| 3 | `:53`(`const [selectedStocks, setSelectedStocks] = useState…`) 바로 뒤 | `const themeTags = useThemeTags(activeTab === 'stock-explorer')` 와 그 위의 `@MX:NOTE` 한 줄(행이 아니라 컨테이너가 넘긴다, 웨이브 3 전례). stage `useQuery` 묶음(`:39-45`)과 8줄 떨어뜨려 t37이 그 묶음을 고쳐도 같은 덩어리로 겹치지 않게 한다 |
| 4 | 도구 막대가 끝나는 `:242`(`</div>`)와 분포 막대 주석 `:244` 사이 | `<ThemeTagsCollectBar themeTags={themeTags} />` — 도구 막대 밖의 독립된 한 줄 |
| 5 | `<StockTable` props `:279-287`, `:287`(`pbgThresholds=…`) 바로 뒤 | `themeTags={themeTags}` |

- **새 이름**: 훅 `useThemeTags`(파일 `useThemeTags.ts`), 컴포넌트 `ThemeTagsCollectBar`(파일 `ThemeTagsCollectBar.tsx`), `StockTable`에 새로 넘기는 prop은 `themeTags` 하나다(타입 `ThemeTagsState`, `useThemeTags.ts`가 내보냄). 수집 막대도 같은 `themeTags` 값 하나만 받는다.
- **버튼 자리**: "테마 태그 새로 받기" 버튼은 새 파일 `ThemeTagsCollectBar.tsx`에 있다. 버튼, 진행 중 표시, 마지막 수집 완료 시각을 한 줄 막대로 그린다. `StockExplorer.tsx`는 그 막대를 한 줄로 놓기만 한다.
- **건드리지 않는 것**: `RETRY_DELAYS_MS`(`:19`)와 `stageMeta`(`:22-26`), stage `useQuery` 호출의 키·조회 함수·옵션(`:40-45`), `data`·`loading`·`error`(`:46-48`), 필터 상태와 처리 함수들, `visibleRows`와 게시 효과(`:157-171`), 데이터가 없을 때의 이른 반환(`:175-192`, 그래서 stage 응답이 오기 전에는 수집 막대가 보이지 않는다), `DataStatusBar`(`:197-205`), 도구 막대 전체(`:207-242`, 섹터 칩·선택 수·View Charts), `StageDistributionBar`(`:245-254`), `EmptyStateWithCause`(`:257-271`), 표 래퍼 `div`의 `ref`·`className`(`:277`), `StockTable`의 기존 9개 prop(`:279-287`)과 그 값.
- **재확인 명령**: `git diff "$BASE" HEAD -- frontend/src/components/StockExplorer/StockExplorer.tsx | grep -cE '^-[^-]'` → `0`(지운 줄 없음), `… | grep -cE '^\+[^+]'` → `6` 이하.

### §6.2 `StockTable.tsx` 변경 범위 (HEAD `305fa9d`, 396줄)

| # | 위치 | 더하는 내용 |
|---|---|---|
| 1 | import 묶음 끝, `:26`(`} from '../../utils/priceBadges'`) 바로 뒤 | `import { ThemeTags } from '../common/ThemeTags'`, `import type { ThemeTagsState } from './useThemeTags'` |
| 2 | `StockTableProps`, `:42`(`pbgThresholds?: …`) 바로 뒤 | 선택 prop `themeTags?: ThemeTagsState` (+ 한 줄 설명 주석) |
| 3 | 구조 분해, `:128`(`pbgThresholds = null,`) 바로 뒤 | `themeTags,` |
| 4 | 이름 칸 `<td data-col-key="name">`(`:277-280`) 안, `:279`(`stock-code` span) 바로 뒤 | 그 종목의 태그를 그리는 `ThemeTags` 한 요소 |

- prop을 선택으로 두는 이유: `StockTable`을 직접 그리는 기존 시험 파일 6개(`StockTable.test.tsx`·`StockTable.m4.test.tsx`·`StockTable.rsHeat.test.tsx`·`StockTablePriceBadges.test.tsx`·`StockTableTv.test.tsx`·`M7.perf-mobile.test.tsx`)와 컨테이너를 그리는 기존 시험(`StockExplorer.test.tsx` 등)은 이 prop 없이 그린다. 시험 파일도 `tsc -b`의 대상이라(`tsconfig.test.json:8-15`) 필수로 두면 허용 목록 밖 시험 파일을 고쳐야 한다. 대신 prop이 없으면 태그 자리를 아예 그리지 않는다. 그래서 컨테이너가 prop을 넘기지 않으면 태그 문자열도 결측 표기도 보이지 않고, AC-TTG-010의 대조가 그 누락을 RED로 잡는다.
- **건드리지 않는 것**: 열 머리(`<thead>`, `:189-241`)와 정렬 키, `COLLAPSE_ORDER`·`hiddenColumnKeys`(`:4`) 그리고 `stockTableColumns.ts`, 필터(`filterCandidates`), 체크리스트, 이름 칸 밖의 모든 칸(시장·Stage·RS·등락률·거래대금 등), `<tr>`의 `title`(`:268`), 기존 prop 9개의 기본값과 쓰임.

---

## §7 위험

| # | 위험 | 대응 |
|---|---|---|
| R1 | cursor 사슬이 끝나지 않거나 개수가 `members`와 다르다(가정 A2) | REQ-TTG-003 끊기, AC-TTG-014에서 라이브 관측 |
| R2 | 302회 호출로 네이버가 막는다 | 매너 간격 유지, 버튼으로만, 동시 실행 금지(REQ-TTG-006·015) |
| R3 | 새 수집과 테마 탭 스냅샷이 겹쳐 간격이 깨진다(C6) | 요청 단위 간격 잠금, AC-TTG-006 (가)에서 두 스레드 동시 호출로 대조 |
| R4 | 4.5분 동안 서버가 응답하지 않는다(C7) | 뒤의 스레드에서 실행, 시작 요청은 바로 202, 상태 조회 분리. AC-TTG-006 (다) |
| R5 | 컨테이너가 값을 넘기지 않아 화면에 안 보인다(웨이브 3) | 컨테이너 렌더 시험과 prop 전달 줄 삭제 대조(AC-TTG-010) |
| R6 | 쓰기 도중 중단으로 반쯤 쓴 파일 | 임시 이름 → 바꿔 끼우기, AC-TTG-008 (나) |
| R7 | "이미 수집 중"을 409로 돌려주면 화면에 "DB update already in progress"가 뜬다(C21) | 202 + 본문 `state: "running"`. `client.ts`는 고치지 않는다. AC-TTG-013에서 문구 부재 단언 |
| R8 | t37과 병합 충돌 | `StockExplorer.tsx`는 더하는 5줄만, stage 조회 묶음과 떨어진 자리(§6.1) |
| R9 | 시험이 운영 `Output/` 파일이나 운영 DB, 실제 네이버를 건드린다 | 저장 경로를 설정 상수 한 곳에서 정하고 시험은 `tmp_path`로 바꿔 끼운다. 기존 스냅샷 경로를 부르는 시험은 `enrich_market_cap`을 대역으로 바꾼다(research.md C28). 네트워크는 `requests.Session.get` 대역으로 막는다 |
| R10 | 종목 표에 없는 코드(ETF 등)가 연결에 섞인다(A3) | 저장은 하되 화면은 표에 있는 종목만 그린다. 비율은 AC-TTG-014에서 관측 |
| R11 | 수집 중에 테마 탭 갱신을 누르면 스냅샷 요청 약 26회가 수집 요청과 번갈아 0.7초 간격을 기다려 평소보다 길어진다(대략 두 배로 **추정**, 미실측). v2 스냅샷 라우트는 `async def` 안에서 동기 호출을 하므로(C7) 그 동안 다른 화면 요청도 늦어질 수 있다(추론) | 잠금은 요청 하나 단위로만 잡는다(AC-TTG-006 (다)). "약 30초" 안내 문구는 바꾸지 않는다(REQ-TTG-010). 실제 지연은 병합 뒤 라이브 확인에서 재어 progress.md에 남긴다. 문제면 후속 카드 |
| R12 | 수집 상태 조회를 너무 자주 하거나 수집이 끝난 뒤에도 계속한다 | 상태 조회는 `running`인 동안에만 되풀이하고 `done`·`failed`·`idle`에서 멈춘다. AC-TTG-013 (라)에서 완료 뒤 조회가 멈추는지 본다 |

---

## §8 MX 태그 계획

`code_comments: ko`이므로 설명은 한국어로 쓴다.

| 위치 | 태그 | 내용 |
|---|---|---|
| `stock_tags.py` 수집 진입 함수 | `@MX:ANCHOR` + `@MX:REASON` | 라우트·뒤에서 실행·시험이 부르는 단일 진입점 |
| `stock_tags.py` 뒤에서 실행하는 부분 | `@MX:WARN` + `@MX:REASON` | 스레드·단일 실행 잠금, 테마 스냅샷과 간격 공유 |
| `crawler.py` 간격 잠금 | `@MX:WARN` + `@MX:REASON` | 모듈 전역 상태 + 잠금, 매너 정책, 요청 하나 단위로만 잡는 이유(R11) |
| `crawler.py` `fetch_theme_detail` cursor 인자 | `@MX:NOTE` | `page`는 무시되고 다음 쪽은 cursor로만 온다(research.md §1.2) |
| `stock_tags.py` 저장부 | `@MX:NOTE` | 임시 이름 → 바꿔 끼우기, 실패 시 이전 결과 보존 |
| `StockExplorer.tsx` `useThemeTags` 호출 줄 | `@MX:NOTE` | 행이 아니라 컨테이너가 넘긴다(웨이브 3 전례, AC-TTG-010) |
| `useThemeTags.ts` 상태 조회 반복 | `@MX:WARN` + `@MX:REASON` | 타이머 정리, `running`일 때만 되풀이(R12) |
| `service.py` 상세 루프 | 태그 추가 안 함 | 파일을 건드리지 않는다(Q6). 잘림은 research.md·후속 카드에 기록 |

---

## §9 알려진 갭

- 종목당 테마 수 분포와 실제 수집 시간은 전체 수집 뒤에만 안다(research.md §7).
- 수집 중 테마 갱신의 실제 지연은 측정하지 않았다(R11).
- 카드 t37의 정확한 파일 목록을 받지 못했다(§6). `global.css` 겹침 여부도 미확인이다.
- 기존 스냅샷의 50개 잘림을 고칠 후속 카드는 아직 만들어지지 않았다(리더가 사용자에게 묻는다, Q6).
- V1 라우트는 앱 화면에서 쓰이지 않지만(research.md C8) 그 정리는 이 카드 범위 밖이다.
