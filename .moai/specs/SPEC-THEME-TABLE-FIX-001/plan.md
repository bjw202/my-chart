# SPEC-THEME-TABLE-FIX-001 — 구현 계획

> 배치 원칙: **뒤집힐 가능성이 큰 결정을 위로, 기계적 작업을 아래로.** 맨 앞의 "결정이 필요한 질문"이 사람의 판단이 필요한 부분이고, 마일스톤은 그 판단이 확정된 뒤의 실행 순서다. 검토 시간은 앞쪽에 쓰면 된다.
> 이 문서는 plan 단계 산출물이다. 코드는 건드리지 않았고 서버도 띄우지 않았다.

---

## 결정이 필요한 질문

다섯 건이다. 모두 Implementation Kickoff Approval 전에 풀려야 한다. 아래 표시가 붙은 항목은 작업자가 임의로 정하지 않았다. 각 질문에는 작업자 추천과 이유를 붙였고, 추천은 "가장 위험이 낮은 선택"을 기준으로 했다.

### Q1 — 3일 등락률을 화면에서 어떻게 다룰까

[NEEDS CLARIFICATION: Q1 — 네이버가 3일 등락률을 주지 않는다(라이브 50개 테마 전부 확인). 지금은 가짜 0.00%가 보인다. 값이 없다는 사실을 화면에 어떻게 드러낼 것인가]

| 안 | 무엇이 바뀌나 | 모멘텀점수는 (Q2 참조) | 비용·위험 |
|---|---|---|---|
| **A. 결측 `–` 표시** | 파서가 `None`을 내고(`parser.py:35`) 응답은 `null`, 화면은 기존 `MetricCell`이 `–`를 그린다. 이 칸은 배경색을 입히지 않는다 | Q2에서 따로 정한다(추천 a: 결측) | 백엔드 2곳 + 타입 + 정렬. 프론트 렌더는 이미 `null`을 `–`로 그린다(`MetricCell.tsx:56`, `:87`). 3일 열과 모멘텀 열이 **둘 다 `–`로만** 채워진다 |
| **B. 열 숨김** | 3일 열을 표에서 뺀다(`ThemeRankingTable.tsx:19`, `:78-85`). 백엔드는 A와 같이 `None`을 낸다 | Q2에서 따로 정한다 | 화면이 단순해진다. 나중에 열을 되살리려면 다시 작업해야 한다 |
| **C. 일봉 DB로 계산** | 서비스가 소속 종목의 3거래일 수익률(평균 또는 시총 가중)을 계산해 채운다. 운영 일봉 DB `Output/stock_data_daily.db`, 테이블 `stock_prices`가 원천(research.md §4) | Q2=c로 3일 정보가 실제로 들어간다 | 새 로직과 DB 읽기. 측정하지 않은 것 4건: 코드↔종목명 매핑 누락률, 일봉 기준일과 라이브 당일의 일치, 상세 응답이 50종목까지만이라는 한도, **quick 모드는 소속 종목이 없어(`service.py:78-81`) 계산 불가**. 고르면 평균 방식·한도 초과·매핑 실패 처리를 다시 물어야 한다 |

**작업자 추천: A.** 가장 작고 되돌리기 쉽다. 카드 t14의 원문("결측('–')으로 표시하거나 컬럼을 숨길 것")이 가리키는 방향이기도 하다. C는 실제 값을 주는 유일한 안이지만 미측정 항목이 넷이라, A로 거짓을 먼저 없애고 C는 매핑을 측정한 뒤 별도 카드로 하는 편이 안전하다. B는 열 자리를 포기하는 선택이라 사용자가 자리를 아까워하지 않을 때만 권한다.

영향: REQ-TTF-003·005, AC-TTF-002·004·006. 이 질문이 풀리면 spec.md REQ-TTF-005의 가지 두 개가 지워진다.

### Q2 — 모멘텀점수를 어떻게 정의할까

[NEEDS CLARIFICATION: Q2 — 지금 모멘텀점수는 `0.6×1일 + 0.4×3일`인데 3일이 가짜 0이라 "1일 등락률의 0.6배"일 뿐이다(`analyzer.py:21-23`). 3일 값이 없어지면 이 열의 정의를 정해야 한다]

| 안 | 값이 어떻게 되나 | 분석기(V1) | 비용·위험 |
|---|---|---|---|
| **a. 결측** | 3일이 없으면 모멘텀도 없다(`None` → `–`) | **무수정.** `None` 열로 V1 식을 돌리면 `NaN`이 나온다(spec.md §1.4 M2, pandas 3.0.1) | 가장 단순. Q1=A면 두 열이 모두 `–`가 되어 화면이 허전하다 |
| **b. 1일만으로 재정의** | `change_pct`만으로 계산 | V1은 수정 금지(REQ-NT2-C-002, `service.py:12`)라 **V2 안에서 따로 계산**해야 한다 | 식을 정해야 한다: `change_pct` 그대로면 등락률 열과 같은 값이 중복되고, `×0.6`을 유지하면 의미 없는 상수배다. 지금도 그 상태이긴 하다 |
| **c. 3일 계산값 사용** | Q1=C의 계산값을 V1 식에 넣는다 | 무수정 | Q1=C를 골랐을 때만 성립 |
| **d. 열 숨김** | 응답에는 두고 화면에서 모멘텀 열을 뺀다 | 무수정 | 의미 없는 열을 정리한다. a와 같은 값 규칙에 열만 숨기는 선택 |

**작업자 추천: a** (Q1이 A 또는 B일 때), **c** (Q1이 C일 때). a는 분석기를 건드리지 않고도 성립하므로 V1 무수정 제약과 가장 잘 맞는다. 두 열이 모두 `–`인 화면이 거슬리면 d를 함께 고르는 길이 있다.

**Q2=b를 고르면**: 식이 정해지지 않았으므로(`change_pct` 그대로인지, 계수를 곱하는지) v0.2.0에서 식과 AC-TTF-002(3)·AC-TTF-005의 기대값(D의 모멘텀 숫자)을 **먼저** 확정하고, 그 뒤에만 run에 들어간다. Q1=C의 M1b와 같은 장치다.

영향: REQ-TTF-003, AC-TTF-002(3).

### Q3 — 대표종목을 몇 개, 어떤 모양으로 보일까

[NEEDS CLARIFICATION: Q3 — `topItems`는 테마마다 종목 3개이고 항목은 `code`·`name`·`itemLogoUrl`뿐이다(등락률 없음). 몇 개를 어떤 모양으로 보일까]

| 안 | 모양 | 비용·위험 |
|---|---|---|
| **A. 이름 3개, 쉼표로 이음** | `한미반도체, 아모텍, 프로텍` | 파서만 고치면 된다. 이름이 길면(`다이나믹솔루션, 씨어스, 인바디` 같은 경우) 칸이 넓어지거나 줄바꿈된다. **폭은 측정하지 않았다**(인라인 `fontSize: 11`, `ThemeRankingTable.tsx:95`) |
| **B. 1개만** | `한미반도체` | 가장 좁다. 정보는 가장 적다 |
| **C. 3개 칩** | 종목마다 작은 상자 | 배열이 필요하다(Q4=B). 스타일 추가, 파일이 늘어난다 |
| **D. 이름 + 등락률** | `한미반도체 +9.5%` | `topItems`에 등락률이 없다. 상세 응답(상위 N·full 모드만)이나 일봉 DB가 필요해 범위가 커진다 |

**작업자 추천: A.** 추가 호출·타입 변경이 없고 `topItems`를 그대로 쓴다. 폭이 문제이면 개수만 B로 줄이면 되고 그 변경은 파서 한 줄이다. "대표"의 의미는 네이버가 준 순서를 따른다는 가정(spec.md A1)이다.

**Q3=D를 고르면**: `topItems`에 등락률이 없어 데이터 원천(상세 응답은 상위 N·full 모드에만 있고, 일봉 DB는 매핑이 미측정)이 정해져야 한다. v0.2.0에서 원천·표시 형식·결측 규칙(상위 N 밖 테마, quick 모드)과 AC-TTF-007의 가지를 **먼저** 확정하고, 그 뒤에만 run에 들어간다.

영향: REQ-TTF-007, AC-TTF-007.

### Q4 — API에서 대표종목을 문자열로 둘까, 배열로 바꿀까

[NEEDS CLARIFICATION: Q4 — 지금 타입은 `top_stocks_preview?: string`(`themes.ts:13`), V1도 문자열이다(`naver_theme/parser.py:75`). 응답 형태를 정해야 한다]

| 안 | 내용 | 비용·위험 |
|---|---|---|
| **A. 문자열 유지** | 백엔드가 `"A, B, C"`를 만들어 보낸다 | 프론트 코드가 **바뀌지 않는다**(이미 `?? MISSING_TEXT`로 그린다). V1과 같은 형태 |
| **B. 배열로 변경** | `[{code, name}, …]` 신규 필드 | 칩·종목 클릭이 가능해진다. 타입 변경, 캐시된 옛 응답과 모양이 달라진다(Q5와 연결) |
| **C. 둘 다** | 문자열 + 배열 | 응답이 커지고 두 필드를 일치시켜야 한다 |

**작업자 추천: A.** Q3=C(칩)를 고르지 않는 한 배열이 필요 없다. Q3=C면 Q4=B 또는 C가 따라온다.

영향: REQ-TTF-007, AC-TTF-007·010.

### Q5 — 브라우저에 남은 옛 캐시를 어떻게 정리할까

[NEEDS CLARIFICATION: Q5 — 테마 탭은 응답을 `localStorage`에 저장하고 갱신 버튼을 누를 때만 새로 받는다(REQ-NT3-015/016, 자동 만료 없음). 수정 뒤에도 저장된 옛 응답에는 `change_pct_3d: 0`이 들어 있다. 이 캐시 설계는 바꾸지 않는다. 다만 옛 항목을 정리하는 방법을 정해야 한다]

| 안 | 내용 | 비용·위험 |
|---|---|---|
| **A. `CACHE_VERSION`을 `'v1'` → `'v2'`로 올림** | 옛 항목이 일괄 미스가 되어 첫 열람 때 새로 받는다 | `ThemeAnalysis.tsx:16` 주석이 "backend 응답 schema 변경 시 'v2'로 올려서 자동 무효화"를 설계 의도로 적어 두었다. TTL·자동 갱신을 새로 만드는 게 아니라 있던 장치를 쓴다. **비용**: 사용자당 첫 열람 때 전체 크롤링 약 30초(`ThemeAnalysis.tsx:225`, `:238`), 두 모드(quick·full) 캐시가 모두 무효화된다, 테스트 `:182`·`:325`의 `'v1'` 수정 필요. 마운트 때 일어나는 최초 1회 fetch는 REQ-NT3-015가 이미 정의한 `cache_version` 불일치 경로라서 REQ-TTF-011(수동 갱신 유지)의 예외로 적어 두었다. **문서 표류**: `SPEC-NAVER-THEME-003`(spec.md:232)과 `SPEC-NAVER-THEME-CONSOLIDATED`(spec.md:349)의 REQ-NT3-015 본문이 `cache_version: "v1"`을 글자로 박고 있어(불일치 시 미스 경로 자체는 003 `spec.md:227`에 있다), 코드가 `'v2'`가 되면 두 정본 문서가 코드와 어긋난다. 이 SPEC은 두 문서를 고치지 않는다. 받아들일 표류로 보고 sync에서 주석을 남길지는 사용자·오케스트레이터가 정한다 |
| **B. 올리지 않음** | 사용자가 갱신 버튼을 한 번 누른다 | 코드 변경이 없다. 그러나 누르기 전까지 **고친 칸에 옛 `0.00%`가 그대로** 보여 수정이 실패한 것처럼 보인다 |

**작업자 추천: A.** 이 SPEC의 목적이 "가짜 0.00%를 없애는 것"인데, 캐시가 그 값을 계속 보여 주면 목적이 어긋난다. 한 번의 30초 대기가 부담이면 B도 받아들일 수 있다.

영향: REQ-TTF-010, AC-TTF-012. 선택 A는 `localStorage` 항목 이름과 `cache_version` 값만 바꾸며 수동 갱신 모델(REQ-TTF-011)은 건드리지 않는다. 그러나 사용자가 "자동 정리 장치는 일절 원치 않는다"고 하면 B다.

### 추천 조합과 결정 전에 진행 가능한 부분

| 결정 | 가장 위험이 낮은 선택 |
|---|---|
| Q1 | A (결측 `–`) |
| Q2 | a (결측) |
| Q3 | A (이름 3개, 쉼표) |
| Q4 | A (문자열 유지) |
| Q5 | A (버전 올림). 코드 위험만 보면 B가 더 낮다 |

결정 없이도 확정된 것: REQ-TTF-001·002·004·006·008·009(렌더 부분)·011~014, AC-TTF-001·003·005·008·011·013·014·015. 결정에 기대는 것: REQ-TTF-003·005·007·010, AC-TTF-002(3)·004·006·007·010·012. 특히 Q1·Q2는 "파서가 `None`을 낸다"(REQ-001)까지는 어느 선택에서도 같으므로 M1의 앞부분은 결정을 기다리지 않아도 된다.

---

## 수정 예정 파일 목록

범위 점검(acceptance.md)의 허용 목록과 같다. "조건"은 결정에 따라 생기거나 사라지는 파일이다.

| # | 파일 | 변경 | 조건 | 근거 |
|---|---|---|---|---|
| 1 | `backend/services/naver_theme_v2/parser.py` | `change_pct_3d`를 `None`으로(`:34-35`), `topItems`에서 `top_stocks_preview` 생성. 키가 없을 때를 위해 `.get` 사용 | 항상 | REQ-001·007·008 |
| 2 | `backend/services/naver_theme_v2/service.py` | Q1=C면 상위 N·상세 호출 뒤에 3일 계산 단계, Q2=b면 V2 안의 모멘텀 계산. 그 외에는 **변경 없음** | Q1=C 또는 Q2=b | REQ-003·005 |
| 3 | `backend/services/naver_theme/analyzer.py` | **수정하지 않는다.** V1은 import만(REQ-NT2-C-002). `None`이면 `:21-23`이 `NaN`을 내므로 Q2=a는 무수정으로 성립한다 | 금지 | REQ-012, spec.md M2 |
| 4 | `backend/routers/themes.py` | `_records`(`:10-12`)가 **모든 열(숫자·문자열)의** `NaN`을 `None`으로 바꿔 내보낸다. 문자열 열 `top_stocks_preview`도 pandas 3.0.1에서 `NaN`이 되기 때문이다(spec.md §1.4 M2) | 항상 | REQ-004 |
| 5 | `frontend/src/api/themes.ts` | `:10` → `change_pct_3d: number \| null`, `:11` → `momentum_score?: number \| null`, `:13` → `top_stocks_preview?: string \| null`. Q4=B면 배열 필드 추가 | 항상(Q4=B 추가) | REQ-005·009 |
| 6 | `frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx` | `getChangePctColor`(`:25`)가 `null`·`undefined`를 받게. Q1=B면 `:19`·`:78-85` 삭제. Q3=C·Q4=B면 `:95-97`을 칩으로 | 색 함수는 항상 | REQ-005·009 |
| 7 | `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | `getSortValue`(`:64-73`)·정렬(`:150-162`)이 결측을 뒤로 보낸다. Q5=A면 `:17`의 `CACHE_VERSION`과 `:5`·`:16` 주석 | 정렬은 항상, 캐시는 Q5=A | REQ-006·010 |
| 8 | `tests/test_naver_theme_v2_parser.py` | AC-001·007·008·011 추가 | 항상 | |
| 9 | `tests/test_naver_theme_v2_service.py` | AC-002·009 추가(`:54-97`의 모킹 방식 그대로) | 항상 | |
| 10 | `tests/test_naver_theme_v2_routes.py` | AC-003 추가(라우터만 올린 최소 앱, 아래 기술 접근 참조) | 항상 | |
| 11 | `frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx` | AC-005 정렬 시험 추가, Q5=A면 `:182`·`:325`의 `'v1'` 수정 | 항상(Q5=A 추가) | |
| 12 | `frontend/src/components/ThemeAnalysis/__tests__/ThemeRankingTable.test.tsx` | AC-004·010 추가(또는 같은 폴더의 신규 파일) | 항상 | |
| 13 | `tests/fixtures/naver_theme_v2/list_live_20261202.json` | AC-014 프로브로 받은 완전한 응답 3개 테마를 보존 | 선택(보존할 때만) | spec.md D2 |
| 14 | `backend/services/naver_theme_v2/three_day.py`, `tests/test_naver_theme_v2_three_day.py` | 3일 계산 로직과 시험(신규) | Q1=C만 | |
| 15 | `CHANGELOG.md` | sync 단계가 쓴다 | sync | |
| 16 | `.moai/specs/SPEC-THEME-TABLE-FIX-001/**` | progress.md §E.2~§E.4, frontmatter `status` | run·sync | |

**V1 표시**: 3번은 V1 파일이므로 어떤 선택에서도 수정하지 않는다. Q2=b·c가 분석기 수정을 요구하는 듯 보이면 V2 안에서 구현하거나 별도 SPEC으로 분리한다.

## 기술 접근 (확인된 것만)

- **파서**: `sec.get("topItems")`로 읽고, 비었거나 없으면 `None`. 이름 이음은 Q3·Q4 결정대로. `change_pct_3d`는 `None`.
- **결측이 분석기를 지나가는 방식**: `None`이 든 열로 `build_strong_themes`를 돌려도 예외가 없고 `momentum_score`가 `NaN`이 된다(spec.md §1.4 M2). 상위 N은 `change_pct`로 정하므로(`analyzer.py:26`) 선정은 그대로다.
- **직렬화**: `_records`가 `df.astype(object).where(df.notna(), None)`로 바꾼 뒤 `to_dict(orient="records")`를 부르면 `null`이 된다(M2에서 이 형태가 `json.dumps(allow_nan=False)`를 통과함을 확인). 이 변환은 **숫자 열만이 아니라 모든 열**에 걸어야 한다. 파서가 `None`을 낸 `top_stocks_preview` 열이 pandas 3.0.1에서 `StringDtype(na_value=nan)`이 되어 `NaN`으로 남기 때문이다(이 세션에서 재현). 그래서 서비스 결과(DataFrame)에서는 비어 있는 대표종목이 `None`이 아니라 `NaN`이고, 시험은 그 단계에서 `pd.isna(...)`로 판정한다(AC-TTF-009). 정수·문자열·실수 값이 변하지 않는지는 AC-003 (4)가 고정한다. 구현 형태는 run 단계가 확인한다.
- **정렬**: 결측 판정을 비교 앞에 두고, 둘 다 숫자일 때만 `aVal - bVal`. 결측끼리는 원래 순서를 유지한다(`Array.prototype.sort`는 안정 정렬).
- **라우트 시험**: `TestClient(app)`을 `with` 없이 쓰고, `FastAPI()`에 `backend.routers.themes.router`만 올린다. `backend.main`의 lifespan을 타지 않으므로 운영 하니스 설치(과거 사고 메모: pytest가 lifespan을 돌리면 실제 `~/.goose-harness`에 설치됨) 위험이 없다. 라우터에서 부르는 `collect_and_analyze_v2`는 `monkeypatch`로 `NaN`이 든 `ThemeAnalysisResult`를 돌려주게 한다.
- **방법론**: TDD(`quality.yaml:4`). 각 마일스톤은 RED 시험 → 구현 순서이고, RED 출력은 축자로 남긴다.

## 마일스톤 (우선순위 순, 시간 추정 없음)

문서 순서는 "뒤집힐 가능성이 큰 순서"다. **실행은 M0을 가장 먼저** 한다.

### M1 — 응답 계약 (Priority High · 데이터 모델·타입이 바뀌는 곳)
1. RED 먼저: AC-TTF-001·002(2)(3)·003·007·008·009가 현행 코드에서 실패하는 출력을 축자 캡처.
2. `parser.py`(1번), `routers/themes.py`(4번), `themes.ts`(5번) 변경. Q1=C면 M1b를 이어서 한다.
3. GREEN: 위 AC와 AC-011(불변)이 통과.

### M1b — 3일 계산 (Priority High · **Q1=C일 때만**)
먼저 plan을 v0.2.0으로 올려 평균 방식·한도 초과·매핑 실패 처리를 확정한 뒤 시작한다. 이 마일스톤은 Q1=A·B에서는 없다.

### M2 — 화면 흐름 (Priority High · 사용자가 보는 곳)
1. RED 먼저: AC-TTF-005(정렬)가 현행에서 `['A','B','D','C']`로 실패하는 출력을 캡처.
2. `ThemeAnalysis.tsx`(7번) 정렬, `ThemeRankingTable.tsx`(6번) 색 함수·열 처리·대표종목 칸. AC-004·006·010 확인.

### M3 — 캐시 정리 (Priority Medium · **Q5=A일 때만 코드 변경**)
RED: `'v1'` 항목이 히트가 되어 fetch가 안 불리는 현행 거동을 캡처 → `CACHE_VERSION` 변경 → `ThemeAnalysis.test.tsx` 수정 → AC-012·013.

### M4 — 증거와 범위 점검 (Priority Medium)
되돌림 실증(AC 대조 항목을 변경 전 상태로 되돌려 RED 재현 → 복원 → `git status --short`로 증명), 범위 점검(AC-015), 라이브 프로브 재실행(AC-014), dev 서버를 **재시작한 뒤** 라이브 확인(과거 메모: Fast Refresh가 낡은 effect를 보존해 변경이 미반영처럼 보인 사례가 있다). 증거는 `.moai/state/verify/<session>/`에 둔다.

### M0 — 기준선 고정 (Priority High · 실행은 가장 먼저, 변경 0줄)
변경 **전에** 아래를 실행해 출력을 축자 저장하고 이후 델타 비교의 기준으로 쓴다.
- 백엔드: `"$PY" -m pytest tests/test_naver_theme_v2_parser.py tests/test_naver_theme_v2_service.py tests/test_naver_theme_v2_routes.py -q`
- 프론트: `npm --prefix frontend run test -- src/components/ThemeAnalysis`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`(변경 대상 폴더 범위의 개수 기록)
- `BASE=$(git rev-parse HEAD)`를 progress.md §E.2에 기록(범위 점검의 기준).
- `moai spec lint`로 이 SPEC의 형식 검사를 한 번 돌린다(plan 단계에서는 실행하지 않았다).

## 위험

| # | 위험 | 근거 | 완화 |
|---|---|---|---|
| R1 | 결측이 `NaN`으로 응답에 실려 렌더 단계에서 터짐. 숫자 열만이 아니라 문자열 열(`top_stocks_preview`)도 대상 | 라이브러리 수준 확인(spec.md §1.4 M2·M3). 앱 수준은 미실행 | REQ-004(모든 필드), AC-003·009(RED 먼저) |
| R2 | 정렬에서 `null`이 0으로 둔갑해 양수·음수 사이에 끼어듦 | `ThemeAnalysis.tsx:68-69`, `:159` | REQ-006, AC-005(현행 결과 `['A','B','D','C']`) |
| R3 | `_records`가 V1 라우트 두 곳과 공유됨(`routers/themes.py:27-32`, `:43-47`) — 변환 범위가 V1 응답까지 넓어짐 | V1 응답에 `NaN`이 있으면 지금도 같은 이유로 터지므로 실제 악화는 없을 것으로 **추정**(미검증). 정수·문자열이 변하는 부작용이 있으면 V1에도 번짐 | AC-003 (4)가 `NaN` 없는 입력에서 출력 동일을 고정. V1 라우트 존재 시험(`test_v1_routes_unchanged`)은 그대로 통과해야 함. 부담스러우면 V2 라우트에서만 변환하는 별도 헬퍼로 바꾼다 |
| R4 | 낡은 캐시가 `0.00%`를 계속 보여 줌 | `ThemeAnalysis.tsx:34`, `:17` | Q5, AC-012 |
| R5 | Q1=A·Q2=a에서 두 열이 모두 `–`라 화면이 허전함 | 설계상 귀결 | Q1·Q2 질문에서 사용자가 선택(d로 열 숨김 가능) |
| R6 | 대표종목 칸이 이름 3개로 넓어지거나 줄바꿈됨 | 폭 미측정 | M4에서 라이브로 눈 확인, 문제면 Q3의 개수를 줄임(파서 한 줄) |
| R7 | 네이버 스키마가 또 바뀜(2026-10 전례, `parser.py:17`, `:60`) | 전례 있음 | `.get` 방어, AC-014 프로브를 재실행하면 키 변화를 조기에 잡는다 |
| R8 | **실현된 위험**: pandas 3.0.1은 문자열 열의 `None`을 `NaN`으로 바꾼다(재현함, spec.md §1.4 M2). 서비스 결과에서 비어 있는 대표종목은 `None`이 아니라 `NaN`이다. 버전에 따라 다를 수 있다는 점은 여전히 미측정 | 3.0.1만 측정 | AC-002·009가 `pd.isna(...)`로 판정하고, AC-003이 JSON `null`을 고정한다 |
| R9 | Q1=C의 미측정 4건 | research.md §4 | C를 고르면 v0.2.0에서 측정 마일스톤을 앞에 둔다 |
| R10 | depends_on 사전 점검이 의존 SPEC `Implemented`를 미충족으로 읽어 run 진입이 멈춤 | spec.md A6 | 오케스트레이터가 override(근거 로그)를 쓰거나 related_specs로 옮긴다 |
| R11 | 범위 이탈: V1 분석기·`MetricCell` 수정 유혹 | REQ-012·013 | AC-015의 diff 점검 |
| R12 | 타입을 nullable로 바꾸면 `ThemeItem` 사용처가 깨짐 | 사용처 3곳(`ThemeAnalysis`, `ThemeDetailPanel`, `ThemeRankingTable`)을 grep으로 확인. `ThemeDetailPanel.tsx`는 `change_pct_3d`를 쓰지 않는다(소스 grep에서 일치 없음) | `typecheck` 델타 비교(AC-006) |

## 다른 카드와 겹칠 수 있는 파일

**카드 t36(가격 구조 배지)**는 `my_chart/db/weekly.py`, `frontend/src/components/ChartGrid/ChartCell.tsx`, 종목 표(`frontend/src/components/StockExplorer/StockTable.tsx`)를 건드린다고 전달받았다.

- **직접 겹침: 없음.** (1) 위 "수정 예정 파일 목록"에 세 파일이 하나도 없다. (2) 세 파일에서 이 SPEC의 식별자를 찾았다.
  ```
  grep -n 'ThemeRankingTable\|ThemeAnalysis\|naver_theme\|change_pct_3d\|top_stocks_preview\|momentum_score' \
    my_chart/db/weekly.py frontend/src/components/ChartGrid/ChartCell.tsx frontend/src/components/StockExplorer/StockTable.tsx
  ```
  → 출력 없음(이 세션 직접 실행). 또 이 SPEC의 프론트 파일이 쓰는 `api/themes.ts`는 `ThemeDetailPanel`·`ThemeAnalysis`·`ThemeRankingTable` 세 곳만 import한다(grep 확인).
- **공유 의존(간접)**: `frontend/src/components/common/MetricCell.tsx`를 `ThemeRankingTable`·`ChartCell`·`StockTable` 등 9개 파일(운영 8, 시험 1)이 import한다(`grep -rln "common/MetricCell" frontend/src`). 이 SPEC은 `MetricCell`을 수정하지 않는다(REQ-013). t36이 `MetricCell`을 바꾸는지는 **확인하지 못했다** — 전달받은 t36 파일 목록에는 없다. 병합 전 `git diff --name-only`로 한 번 확인한다.
- **문서 겹침**: 두 카드가 sync 단계에서 `CHANGELOG.md`의 같은 `[Unreleased]` 구간을 건드린다. 전례가 있다 — `c8d6384 merge: t34에 main(t35 지수 일봉·시장 판단)을 받아 CHANGELOG 충돌을 정리한다`. sync 커밋 직전에 `main`을 받아 충돌 여부를 먼저 본다.
- **같은 화면의 선행 SPEC**: `SPEC-THEME-DISPLAY-UNIFY-001`(completed)이 같은 `ThemeRankingTable.tsx`를 고쳤다. 그 SPEC의 표시 시험(`ThemeRankingTable.display.test.tsx`)은 그대로 통과해야 한다.

## 알려진 갭

spec.md §1.6을 따른다. plan 단계에서 하지 않은 것: `moai spec lint` 실행, 프론트 시험·타입 검사·린트 실행(M0이 한다), 라우트 수준 `NaN` 재현, 대표종목 칸 폭 측정.
