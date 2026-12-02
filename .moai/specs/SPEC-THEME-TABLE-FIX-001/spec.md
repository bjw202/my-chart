---
id: SPEC-THEME-TABLE-FIX-001
title: "테마 순위표 두 칸 바로잡기 — 3일등락률의 가짜 0.00%를 없애고, 대표종목 빈 칸을 topItems로 채운다"
version: "0.2.0"
status: in-progress
created: 2026-12-02
updated: 2026-12-02
author: jw
priority: P2
phase: "v0.6.0 target"
module: "backend/services/naver_theme_v2, frontend/src/components/ThemeAnalysis"
lifecycle: spec-anchored
tags: "theme, naver-theme-v2, change-pct-3d, momentum-score, top-stocks-preview, null-serialization, defect"
tier: M
depends_on: [SPEC-THEME-DISPLAY-UNIFY-001]
related_specs: [SPEC-NAVER-THEME-CONSOLIDATED, SPEC-NAVER-THEME-003, SPEC-NAVER-THEME-002]
---

# SPEC-THEME-TABLE-FIX-001 — 테마 순위표 두 칸 바로잡기

> 칸반 카드 t14(3일등락률)와 t15(대표종목)를 한 SPEC으로 묶었다. 두 카드는 같은 함수(`parse_theme_list`)와 같은 화면(`ThemeRankingTable`)을 고친다. 따로 나누면 같은 함수를 두 번 열게 된다.

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 |
|---|---|---|---|
| 0.1.0 | 2026-12-02 | jw | 초안. `research.md`(라이브 재현 기록)를 근거로 삼되, 코드 인용은 이 세션에서 다시 읽어 확인했다. 사용자 결정 5건(Q1~Q5)이 plan.md "결정이 필요한 질문"에 열려 있고, 그에 기대는 요구사항은 `[조건부: Qn]`으로 표시했다. research.md와 달랐던 점 6건은 §1.5에 적었다. |
| 0.1.1 | 2026-12-02 | jw | plan-audit 1회차(FAIL 0.84, `plan-audit.md`) 반영. 차단 결함 D2(문자열 열의 `None`이 pandas 3에서 `NaN`이 됨): REQ-TTF-004를 "모든 필드"로 넓히고 §1.4 M2에 재현을 추가했다. D3: REQ-TTF-011에 기존 `cache_version` 불일치 경로 예외를 넣었다. D6~D13: `top_stocks_preview` nullable, `module` 경로화, `tsc -b` 범위 Gap 해소(§1.4 M5), 003이 CONSOLIDATED에 대체됨(A6), 허용 목록·범위 명령 보정. D14: Q2=b·Q3=D 선택 시 v0.2.0에서 식·원천을 먼저 확정한다는 문장을 REQ-TTF-003·007에 추가했다. D1(Q1~Q5 미결정)은 사용자 결정 대기라 그대로 열어 두었고 선택지를 고르지 않았다. 요구사항 14개·인수 기준 15개는 변함없다. |
| 0.2.0 | 2026-12-02 | jw | 사용자 결정 반영(2026-12-02, 다섯 건 모두 작업자 추천안): Q1=A(3일 열 유지, 결측은 `–`, 일봉 DB 계산 안 함), Q2=a(모멘텀점수도 결측), Q3=A(topItems 이름을 `", "`로 이음), Q4=A(API 필드는 문자열), Q5=A(`CACHE_VERSION` `'v1'`→`'v2'`). 조건부 가지를 하나로 정리했다: REQ-TTF-003·005·007·010을 무조건 요구사항으로 바꾸고 AC-TTF-002(3)·004·005·006·007·010·012에서 고르지 않은 가지를 지웠다. AC-TTF-005의 모멘텀 기대값은 Q2=a 하나만 남겼다(plan-audit N2 해소). 3일 계산 마일스톤(M1b)과 `three_day.py`·그 시험, `service.py` 변경을 범위에서 뺐다 — V1 `build_strong_themes`가 `themes_df.copy()`로 모든 열을 그대로 넘기므로(`analyzer.py:20`) 파서가 만든 `top_stocks_preview`가 서비스 수정 없이 `strong_themes`에 실리고, 모멘텀 결측은 V1 식이 그대로 만든다. **depends_on 변경**: `SPEC-NAVER-THEME-003`을 depends_on에서 빼서 related_specs로 옮겼다. 003과 그것을 대체한 CONSOLIDATED는 둘 다 `status: Implemented`라 run 사전 점검(`completed`만 충족)이 멈추는데, 이 SPEC이 003에서 기대는 캐시 경로(REQ-NT3-015/016)는 이미 코드에 있다(`ThemeAnalysis.tsx:16-17`, `:34`, `:92`, `:168`). 즉 멈춤의 원인은 선행 작업 미완이 아니라 상태 라벨이다(plan.md "run 사전 점검: depends_on"). 다른 SPEC의 status는 건드리지 않았다. 요구사항 14개·인수 기준 15개 유지, 번호 삭제·변경 없음. plan-audit N1(AC-003 Given 조립법)·N3(progress 본문)은 그대로 둔다. |

---

## §1 배경

### §1.1 쉬운 말 요약

테마 순위표에서 두 칸이 사실과 다르다.

첫째, "3일등락률" 칸은 스무 행이 전부 `+0.00%`로 보인다. "3일 동안 변동 없음"으로 읽히지만 사실이 아니다. 네이버 모바일 API가 3일 등락률을 주지 않는데, 백엔드가 그 자리에 `0.0`을 채워 넣고 있다. 같은 이유로 "모멘텀점수"는 1일 등락률의 0.6배일 뿐이며 3일 정보가 전혀 들어 있지 않다.

둘째, "대표종목" 칸은 늘 비어 있다. 네이버 목록 응답에는 테마마다 종목 3개(`topItems`)가 이미 들어 있는데, 파서가 그 필드를 읽지 않는다.

이 SPEC은 첫째의 가짜 0을 없애고(값이 없으면 없다고 보이게), 둘째는 이미 받은 데이터를 칸에 채운다. 사용자가 2026-12-02에 정한 대로, 3일 열과 모멘텀 열은 그대로 두고 값이 없으면 `–`로 보이며, 대표종목은 `topItems`의 이름을 쉼표로 이은 문자열로 보인다. 브라우저에 남은 옛 응답은 캐시 버전을 올려 한 번에 정리한다.

### §1.2 카드 원문 (그대로)

- **t14**: 테마 순위표 3일등락률이 실제 값이 아니다 — 네이버 모바일 API가 change_pct_3d를 제공하지 않아 백엔드(naver_theme_v2/parser.py)가 0.0을 채우고, 화면엔 모든 행이 0.00%로 떠 '변동 없음'처럼 보인다. 값 없음은 결측('–')으로 표시하거나 컬럼을 숨길 것.
- **t15**: 테마 순위표 대표종목 칸이 항상 비어 있다 — top_stocks_preview가 API 응답에 없어 20행 모두 '–'. 네이버 새 목록 응답에는 테마별 topItems(종목 3개)가 들어 있으므로 이를 매핑해 채울 수 있다.

### §1.3 관측 — 코드 (이 워크트리 HEAD `3fd6da4`, 2026-12-02 직접 확인)

모든 행은 이 세션에서 해당 줄을 직접 읽었다. 워크트리 루트에서 마지막 열의 명령으로 다시 확인할 수 있다.

| # | 관측 | 위치 | 재확인 |
|---|---|---|---|
| C1 | `parse_theme_list`가 `change_pct_3d`를 `0.0`으로 고정한다(주석: "모바일 API 미제공 → 0.0 기본값") | `backend/services/naver_theme_v2/parser.py:34-35` | `sed -n '34,35p' backend/services/naver_theme_v2/parser.py` |
| C2 | 같은 함수는 `topItems`를 읽지 않고 `top_stocks_preview` 키도 만들지 않는다. V2 전체에서 이 키를 만드는 곳이 없고 V1 파서(`:75`)만 HTML 셀에서 만든다 | `parser.py:6-38`, V1 `backend/services/naver_theme/parser.py:75` | `grep -rn 'topItems\|top_stocks_preview' backend/` → V1 `parser.py:75` 한 줄뿐 |
| C3 | `momentum_score = change_pct*0.6 + change_pct_3d*0.4`. 3일이 `0.0`이면 1일의 0.6배다. 함수 첫 줄은 `df = themes_df.copy()`(`:20`)라 입력의 모든 열이 결과에 남는다 | `backend/services/naver_theme/analyzer.py:20-23`, 가중치 `config.py:15-16` | `sed -n '20,23p' backend/services/naver_theme/analyzer.py` |
| C4 | `breadth_ratio`는 `fillna(0)`로 항상 값이 있다. 상위 N은 `change_pct` 내림차순으로 정하므로 3일 값과 무관하다 | `analyzer.py:24-26` | `sed -n '24,26p' backend/services/naver_theme/analyzer.py` |
| C5 | 상위 N 선정(`build_strong_themes`)은 `service.py:75`에서 하고, 상세 호출은 그 N개에만 한다. `skip_details`(quick 모드)면 상세 호출이 없다 | `backend/services/naver_theme_v2/service.py:75`, `:78-107` | `sed -n '75p;78,81p' backend/services/naver_theme_v2/service.py` |
| C6 | 빈 결과의 테마 열 정의에 `change_pct_3d`는 있고 `momentum_score`·`breadth_ratio`·`top_stocks_preview`는 없다 | `service.py:185-197` | `sed -n '185,197p' backend/services/naver_theme_v2/service.py` |
| C7 | `_records`는 `df.to_dict(orient="records")` 그대로이며 V1·V2 라우트 네 곳이 공유한다 | `backend/routers/themes.py:10-12`, `:27-32`, `:43-47`, `:61-68`, `:78-82` | `grep -n '_records' backend/routers/themes.py` |
| C8 | 응답 타입: `change_pct_3d: number`(필수), `momentum_score?: number`, `top_stocks_preview?: string`. 응답은 `as`로 단언만 한다 | `frontend/src/api/themes.ts:10-13`, `:74`, `:80` | `sed -n '9,14p' frontend/src/api/themes.ts` |
| C9 | 열 정의 `:16-23`, 색 함수 `getChangePctColor(value: number)` `:25-29`, 3일 셀 `:78-85`, 모멘텀 `:86-88`(`MetricCell` + `toMetricValue`, 배경 없음), 대표종목 `:95-97`(`?? MISSING_TEXT`) | `frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx` | `sed -n '16,29p;78,97p' frontend/src/components/ThemeAnalysis/ThemeRankingTable.tsx` |
| C10 | `MetricCell`은 `null`을 결측으로 정규화하고(`:56`, `:63`) 결측이면 `MISSING_TEXT`(`–`)를 그린다(`:87`). `toMetricValue`는 비유한값을 `null`로 접는다(`:106-110`) | `frontend/src/components/common/MetricCell.tsx` | `sed -n '56p;63p;87p;106,110p' frontend/src/components/common/MetricCell.tsx` |
| C11 | 정렬값: `change_pct_3d`는 날것, `momentum_score ?? 0`, `top_stocks_preview`는 default(= `change_pct`). 비교는 `aVal - bVal` | `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx:64-73`, `:159` | `sed -n '64,73p;159p' frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` |
| C12 | 표는 `strong_themes ?? themes`를 그린다 | `ThemeAnalysis.tsx:148` | `sed -n '148p' frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` |
| C13 | 캐시: `CACHE_VERSION = 'v1'`(`:17`), 주석이 "backend 응답 schema 변경 시 'v2'로 올려서 자동 무효화"라고 안내(`:16`), 버전이 같을 때만 사용(`:34`), 갱신 버튼 안내 "약 30초"(`:225`) | `ThemeAnalysis.tsx` | `sed -n '16,17p;34p;225p' frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` |
| C14 | 테스트의 `'v1'`: 픽스처 `:182`, 단언 `:325`. `:242`는 `'v0'`(불일치 사례) | `frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx` | `grep -n "cache_version" frontend/src/components/ThemeAnalysis/__tests__/ThemeAnalysis.test.tsx` |
| C15 | 저장소 픽스처에 실제 `topItems`가 있다: `list_live.json` 5테마가 3개씩, `list_synthetic.json:59`(테마 402)는 `topItems: []` | `tests/fixtures/naver_theme_v2/` | §1.4 M1 명령 |
| C16 | V1 모듈은 "import만, 수정 금지"다 | `backend/services/naver_theme_v2/service.py:12`, `.moai/specs/SPEC-NAVER-THEME-002/spec.md:208,293,309` | `sed -n '12p' backend/services/naver_theme_v2/service.py` |

### §1.4 직접 측정 (이 세션, 서버 없이 라이브러리·읽기 전용 호출만)

**M1 — 저장소 픽스처의 원천 키와 `topItems` 개수**

```
$ "$PY" - <<'EOF'   # PY="$(git rev-parse --show-toplevel)/.venv/bin/python"
import json
d=json.load(open('tests/fixtures/naver_theme_v2/list_live.json'))
s=d['result']['sectors']; print(sorted(s[0].keys())); print([len(x['topItems']) for x in s])
EOF
['changeRate', 'code', 'fallingCount', 'name', 'risingCount', 'topItems', 'unchangedCount']
[3, 3, 3, 3, 3]
```

**M2 — 결측이 분석기를 지나면 무슨 일이 생기는가 (pandas 3.0.1, `.venv`)**

- `change_pct_3d`가 파이썬 `None`인 열(dtype `object`)로 `change_pct*0.6 + change_pct_3d*0.4`를 계산하면 예외 없이 `[nan, nan]`이 나온다. 즉 파서가 `None`을 내면 `analyzer.py:21-23`은 **수정 없이** `momentum_score = NaN`을 만든다.
- `NaN`이 든 레코드를 `json.dumps(..., allow_nan=False)`에 넣으면 `ValueError: Out of range float values are not JSON compliant: nan`.
- `df.astype(object).where(df.notna(), None)`로 바꾼 레코드는 `null`로 직렬화된다.
- **문자열 열도 같다 (plan-audit D2, 이 세션에서 직접 재현).** 파서가 `None`을 낸 `top_stocks_preview` 열은 pandas 3.0.1에서 `StringDtype(storage='python', na_value=nan)`으로 추론되어, `to_dict(orient="records")` 값이 `nan`이 된다(`pd.isna`는 참, `is None`은 거짓). 이 레코드를 `json.dumps(..., allow_nan=False)`에 넣으면 `ValueError: Out of range float values are not JSON compliant: nan`이고, `astype(object).where(notna, None)` 변환 뒤에는 `null`이 되며 정수 열은 `int`로 남는다(`theme_id` → `1`). 즉 서비스 결과(DataFrame)에서 비어 있는 대표종목은 `None`이 아니라 `NaN`이며, 직렬화 변환은 숫자 열만이 아니라 **모든 열**에 적용해야 한다(REQ-TTF-004).

**M3 — FastAPI 응답 경로 (라이브러리 호출, 앱·서버 미기동)**

```
jsonable_encoder keeps nan: nan
JSONResponse RAISES: ValueError Out of range float values are not JSON compliant: nan
```

즉 `NaN`이 `_records`를 통과하면 응답 렌더 단계에서 터진다. `themes_v2_*` 라우트의 `try/except`(`routers/themes.py:53-60`, `:74-77`)는 `collect_and_analyze_v2` 호출만 감싸므로 이 렌더 오류는 잡히지 않는다.

**M4 — 라이브 응답 (읽기 전용 GET 2회, 호출 간 1.2초)**

```
pageSize=3  themes= 3  keys= ['changeRate','code','fallingCount','name','risingCount','topItems','unchangedCount']  topItems_lengths= [3]
pageSize=50 themes= 50 keys= (같음)                                                                              topItems_lengths= [3]
PROBE PASS
```

운영이 쓰는 `pageSize=50`(`config.py` `LIST_PAGE_SIZE`)에서도 테마 50개 모두 3일 필드가 없고 `topItems`는 정확히 3개다. 이 스크립트가 acceptance.md AC-TTF-014다.

**M5 — 타입 검사(`typecheck`)의 범위 (plan-audit D9, 직접 읽음)**

`frontend/package.json:10`의 `typecheck`는 `tsc -b`이고, `frontend/tsconfig.json`이 `tsconfig.app.json`·`tsconfig.node.json`·`tsconfig.test.json`·`tsconfig.e2e.json`을 참조한다. `tsconfig.test.json:8-16`의 `include`가 `src/**/__tests__/**/*`와 `src/**/*.test.ts(x)`를 포함하므로 시험 파일도 `typecheck`의 검사 범위다.

### §1.5 research.md와 달랐던 점

| # | research.md | 이 세션의 확인 | 처리 |
|---|---|---|---|
| D1 | `service.py:73`이 상위 N 선정 | 실제는 `:75`(`:73`은 빈 줄). `service.py:109`의 기존 주석도 "line 73"으로 낡아 있다 | research.md의 인용을 `:75`로 고쳤다(경미한 사실 오류) |
| D2 | §1.1 응답 예시를 픽스처 근거로 쓸 수 있어 보임 | 예시는 일부 값만 보인 축약본이다. 테마 178·537에는 `risingCount`·`unchangedCount`·`fallingCount`가 없는데 파서는 이 키를 인덱싱한다(`parser.py:27-29`) → 그대로 픽스처로 쓰면 `KeyError` | 인수 기준은 저장소의 완전한 `list_live.json`을 쓴다. 12월 캡처를 보존하려면 완전한 객체로 새로 받는다(AC-TTF-007) |
| D3 | §6 "`topItems`가 항상 3개인지 미확인" | 운영 크기 첫 페이지 50개는 전부 3개(M4). `list_synthetic.json:59`에 빈 배열 사례가 있으나 합성 데이터다. 전체 264개는 여전히 미확인 | §1.6 Gaps에 범위를 한정해 기록 |
| D4 | §2·§6 "NaN이 직렬화를 깨는지 직접 실행해 보지 않았다" | 라이브러리 수준에서 `ValueError` 확인(M2·M3). 라우트·앱 수준은 여전히 미실행 | REQ-TTF-004와 AC-TTF-003이 이를 막는다. 문자열 열의 `NaN`도 같은 위험이다(§1.4 M2) |
| D5 | §4(A) "정렬·색 배경 처리 필요" | 맞다. 다만 프론트에서 `null`을 `–`로 그리는 일은 **이미 된다**(C10, 표시 테스트 `ThemeRankingTable.display.test.tsx:108-111`이 `null` 주입을 다룬다). 프론트의 빈틈은 렌더가 아니라 **타입(C8)·색 함수 시그니처(C9)·정렬(C11)** | AC-TTF-004는 되돌림 대조가 아니라 회귀 방지로 분류했다 |
| D6 | (언급 없음) | 의존 SPEC `SPEC-NAVER-THEME-003`(`status: Implemented`)과 통합본 `SPEC-NAVER-THEME-CONSOLIDATED`(`status: Implemented`)는 enum 값 `completed`가 아니다. 003은 CONSOLIDATED가 대체했다 | §2 A6, plan.md "run 사전 점검: depends_on" |

### §1.6 확인하지 못한 것 (Gaps)

- 라우트·앱 수준에서 `NaN`이 실제로 HTTP 오류를 내는지는 실행하지 않았다(M3은 라이브러리 호출). AC-TTF-003이 run 단계에서 확인한다.
- 위 측정은 pandas 3.0.1(`.venv`) 한 버전에서만 했다.
- 라이브 프로브는 변동률 상위 50개 테마만 봤다. 전체 264개(research.md 기준)의 `topItems` 개수와 키는 미확인이다.
- `topItems`의 정렬 기준(대표성의 의미), `topItems` 종목과 상세 응답 종목의 일치 여부는 미확인이다.
- 대표종목 칸의 폭·줄바꿈(인라인 `fontSize: 11`, `ThemeRankingTable.tsx:95`)이 이름 3개에서 어떻게 보이는지 측정하지 않았다.
- `phase`의 릴리스 라벨 `v0.6.0`은 같은 미출시 구간에 있는 `SPEC-VALUE-LEADERS-001`을 따랐다. CHANGELOG `[Unreleased]`에 그 항목이 있음은 확인했지만 버전 번호 자체는 대조하지 않았다.

---

## §2 가정

| # | 가정 | 근거 / 어긋나면 |
|---|---|---|
| A1 | `topItems`의 순서가 곧 네이버가 말하는 "대표" 순서이며, 이 SPEC은 순서를 바꾸지 않고 그대로 쓴다 | 정렬 기준 미확인(§1.6). 어긋나면 "대표"의 의미가 달라지므로 별도 카드로 다룬다. 이 SPEC은 순서를 해석하지 않는다 |
| A2 | 운영 목록 응답은 `pageSize=50`에서도 `pageSize=3`과 같은 테마 객체 형태다 | M4가 첫 50개에서 확인. 나머지 페이지는 미확인 |
| A3 | 개발 방법론은 TDD(RED 먼저) | `.moai/config/sections/quality.yaml:4` `development_mode: "tdd"` 직접 확인 |
| A4 | `MetricCell`·표시 규약은 `SPEC-THEME-DISPLAY-UNIFY-001`이 이미 확정했다 | 그 SPEC `status: completed`(직접 확인). 이 SPEC은 그 결과 위에 쌓으며, 이것이 v0.2.0의 유일한 depends_on이다 |
| A5 | 상위 N 선정 기준은 계속 `change_pct`다 | C4. 3일 값이 선정에 들어가면 순환(상세 호출은 상위 N에만 하므로)이 생긴다 |
| A6 | 캐시 경로(REQ-NT3-015/016)는 `SPEC-NAVER-THEME-003`이 납품했고 지금 코드에 있다. 이 SPEC은 그 결과를 참고만 하므로 depends_on이 아니라 related_specs에 둔다 | 003·CONSOLIDATED는 둘 다 `status: Implemented`(enum 밖)라 엄격한 depends_on 사전 점검(`spec-workflow.md` § Depends_on Pre-flight Check)이 미충족으로 읽는다. 납품 여부는 코드로 확인했다: `ThemeAnalysis.tsx:16-17`(`CACHE_VERSION`), `:34`(불일치 시 미스), `:92`(캐시 우선 읽기), `:168`(명시적 갱신). **대체 관계**: 003은 CONSOLIDATED에 대체됐다(CONSOLIDATED `spec.md:9` `supersedes: [..., SPEC-NAVER-THEME-003]`). 이 SPEC이 인용한 REQ-NT3-015/016은 CONSOLIDATED에도 그대로 있다. 처리와 대안(override 로그)은 plan.md "run 사전 점검: depends_on" |

---

## §3 요구사항 (GEARS)

요구사항 14개. 2026-12-02 사용자 결정(Q1=A, Q2=a, Q3=A, Q4=A, Q5=A)으로 모두 하나의 가지로 정해졌다. 결정 기록은 plan.md "결정 기록"에 있다.

### 3.1 t14 — 3일등락률

#### REQ-TTF-001 — 가짜 0 금지
The theme-list parser shall emit `change_pct_3d` as `None` for every theme whose source object carries no 3-day field, and shall not emit any fabricated number, including `0.0`, in its place.

> 근거: C1, M1·M4. 결정 Q1=A: 3일 값을 다른 원천으로 계산해 채우지 않는다.

#### REQ-TTF-002 — 나머지 값과 상위 N 불변
The V2 analysis service shall leave every theme field other than `change_pct_3d`, `momentum_score`, and `top_stocks_preview` unchanged, and the top-N selection, meaning which themes and in what order, shall remain determined by `change_pct` alone.

> 근거: C4, A5.

#### REQ-TTF-003 — 모멘텀점수는 결측
While a theme's `change_pct_3d` is `None`, the V2 analysis service shall emit that theme's `momentum_score` as missing (`NaN` in the result DataFrame, JSON `null` in the response), and shall not substitute any number derived from `change_pct` alone.

> 근거: 결정 Q2=a. V1 식(`analyzer.py:21-23`)을 그대로 두면 `None`이 든 열에서 `NaN`이 나온다(§1.4 M2). 그래서 분석기도 서비스도 고치지 않는다(REQ-TTF-012).

#### REQ-TTF-004 — 결측의 직렬화
When any field of a v2 themes API response, snapshot or quick, numeric or text, is missing (`NaN` or `None`), the router shall serialize it as JSON `null` and shall respond with HTTP 200 instead of failing at render time.

> 근거: M2·M3. pandas 3.0.1은 문자열 열의 `None`도 `NaN`으로 바꾼다(M2 마지막 항목). 그래서 숫자 열(`change_pct_3d`, `momentum_score`)만이 아니라 `top_stocks_preview` 같은 문자열 열도 대상이다. `_records`가 V1 라우트와 공유되므로(C7) 변환 범위는 plan.md 위험 R3에서 다룬다.

#### REQ-TTF-005 — 3일·모멘텀 칸 표시
While a theme's `change_pct_3d` or `momentum_score` is missing, the ThemeRankingTable component shall render the canonical `MISSING_TEXT` in the corresponding cell, shall leave the 3-day cell's background `transparent`, and shall keep both the "3일등락률" and "모멘텀점수" columns.

> 근거: 결정 Q1=A(열 유지, 결측 `–`), Q2=a. 렌더는 지금도 `MetricCell`이 맡는다(C10). 프론트의 빈틈은 타입과 색 함수 시그니처다(C8·C9).

#### REQ-TTF-006 — 정렬에서 결측은 뒤로
When the user sorts by 3일등락률 or 모멘텀점수, the ThemeAnalysis component shall place every theme whose sort value is `null` or `undefined` after every theme whose sort value is a number, in both ascending and descending order.

> 근거: C11. 지금은 `null`이 뺄셈에서 0으로 바뀌어 양수와 음수 사이에 끼어든다.

### 3.2 t15 — 대표종목

#### REQ-TTF-007 — topItems 매핑
The theme-list parser shall build each theme's `top_stocks_preview` as one string that joins the `name` of every item in that theme's `topItems` with `", "`, keeping the source order and neither truncating nor reordering the items.

> 근거: 결정 Q3=A(이름을 주어진 그대로 모두 이음), Q4=A(문자열 필드). 라이브 응답은 테마마다 정확히 3개를 준다(M4) → 예: `한미반도체, 아모텍, 프로텍`. 1개뿐이면 이음 없이 이름 하나다.

#### REQ-TTF-008 — 빈 대표종목은 결측
When a theme's `topItems` is absent, `null`, or empty, the parser shall emit the preview as `None` and shall not emit an empty string.

> 근거: `ThemeRankingTable.tsx:96`의 `?? MISSING_TEXT`는 빈 문자열을 결측으로 보지 않는다(`'' ?? x`는 `''`). `list_synthetic.json:59`에 빈 배열 사례가 있다(C15).

#### REQ-TTF-009 — 두 응답과 칸 표시
The `strong_themes` records of both the v2 snapshot and the v2 quick responses shall carry the preview, and the ThemeRankingTable component shall render a non-`None` preview as given and a `None` preview as `MISSING_TEXT`. The frontend response type shall declare the preview as nullable (`string | null`) because REQ-TTF-008 makes the backend send `null`.

> 근거: 대표종목은 목록 응답에서 오므로 상세 호출을 건너뛰는 quick 모드(C5)에서도 채워진다. V1 `build_strong_themes`는 `themes_df.copy()`로 시작하므로(C3) 파서가 만든 열이 서비스 수정 없이 `strong_themes`에 실린다.

### 3.3 공통 — 캐시와 제약

#### REQ-TTF-010 — 낡은 캐시
The ThemeAnalysis component shall set `CACHE_VERSION` to `'v2'`, and shall treat any stored entry whose `cache_version` is not `'v2'`, including every existing `'v1'` entry, as a cache miss.

> 근거: 결정 Q5=A. 응답이 바뀌어도 `localStorage`의 `v1` 항목은 옛 값(`change_pct_3d: 0`, 대표종목 없음)을 그대로 보여 준다(C13). 코드 주석(`ThemeAnalysis.tsx:16`)이 이 경우 `'v2'`로 올리라고 이미 안내한다.

#### REQ-TTF-011 — 수동 갱신 유지 [HARD]
The ThemeAnalysis component shall not introduce automatic expiry, a timer, or an automatic re-fetch of the cached response; refreshing shall remain exclusively the explicit refresh button (REQ-NT3-015, REQ-NT3-016). The existing `cache_version`-mismatch path that REQ-NT3-015 already defines is exempt: when a stored entry's version differs from the current `CACHE_VERSION` it is a miss and one fetch happens on mount without the button. That single fetch is not a new automatic re-fetch, and with REQ-TTF-010 it is the intended way old entries are cleared.

#### REQ-TTF-012 — V1 무수정 [HARD]
The change shall not modify any file under `backend/services/naver_theme/`.

> 근거: C16. 모멘텀 결측(Q2=a)은 V1 식이 그대로 `NaN`을 내므로 분석기 수정이 필요 없다(§1.4 M2).

#### REQ-TTF-013 — 표시 정본 무변경 [HARD]
The change shall not modify `frontend/src/components/common/MetricCell.tsx`, and every missing-value cell shall use the `MISSING_TEXT` constant without introducing a new glyph.

#### REQ-TTF-014 — 네이버 추가 호출 금지
The V2 analysis service shall not issue Naver HTTP requests beyond those it issued before the change.

> 근거: `topItems`는 이미 받는 목록 응답 안에 있다. 3일 값은 다른 원천에서 가져오지 않는다(Q1=A).

---

## §4 결정 기록

다섯 건 모두 2026-12-02 사용자가 정했다(작업자 추천안). 질문 원문과 버린 안은 plan.md "결정 기록"에 있다.

| 결정 | 선택 | 한 줄 | 반영 요구사항 | 반영 AC |
|---|---|---|---|---|
| Q1 | A | 3일 열은 유지, 값이 없으면 `–`. 일봉 DB로 계산하지 않는다 | REQ-TTF-001·005 | AC-TTF-001·004·006 |
| Q2 | a | 모멘텀점수도 결측(`null`). V1 분석기는 그대로이며 `NaN`이 `null`로 직렬화된다 | REQ-TTF-003·005 | AC-TTF-002(3)·005 |
| Q3 | A | 대표종목 = `topItems` 이름을 `", "`로 이음(주어진 3개 전부). 빈 `topItems`는 결측 | REQ-TTF-007·008 | AC-TTF-007·008 |
| Q4 | A | API 필드는 문자열 유지(`top_stocks_preview: string \| null`) | REQ-TTF-007·009 | AC-TTF-007·010 |
| Q5 | A | `CACHE_VERSION` `'v1'`→`'v2'`. 그 밖의 수동 갱신 설계는 그대로 | REQ-TTF-010·011 | AC-TTF-012·013 |

## §5 제약

| # | 제약 | 근거 |
|---|---|---|
| C-1 | 수동 갱신 설계(REQ-NT3-015/016)를 바꾸지 않는다 | REQ-TTF-011 |
| C-2 | `backend/services/naver_theme/**`(V1) 무수정 | REQ-TTF-012 |
| C-3 | `MetricCell.tsx` 무수정, 결측 글리프는 `MISSING_TEXT`만 | REQ-TTF-013 |
| C-4 | 상위 N 선정 기준은 `change_pct` 유지 | A5 |
| C-5 | Tier M 상한: 요구사항 16개·인수 기준 16개 이하 | `spec-workflow.md` § SPEC Complexity Tier. 현재 REQ 14, AC 15 |

---

## §6 제외 범위 (Exclusions)

### Out of Scope — 3일 등락률의 정식 계산

- 일봉 DB(`Output/stock_data_daily.db`)로 소속 종목의 3거래일 수익률을 계산해 3일 칸을 채우는 일(Q1=C를 고르지 않았다). 원하면 코드↔종목명 매핑을 먼저 측정하는 별도 카드로 한다.
- 네이버 `weekly` 목록의 `changeRate`(기간이 3일이 아님, research.md §1.3)를 3일 값 대용으로 쓰는 일.

### Out of Scope — 모멘텀점수 재정의

- 모멘텀점수를 `change_pct`만으로 다시 정의하거나 새 식을 만드는 일(Q2=b를 고르지 않았다).
- 모멘텀 열 또는 3일 열을 화면에서 숨기는 일(Q1=B·Q2=d를 고르지 않았다).

### Out of Scope — 대표종목의 모양과 부가 정보

- 대표종목의 등락률·현재가 표시(`topItems`에 없다. 상세 응답이나 일봉 DB가 필요하다).
- 칩 모양, 배열 응답 필드(`[{code, name}, …]`), 개수를 1개로 줄이는 일(Q3=B·C, Q4=B·C를 고르지 않았다).
- 종목 로고 이미지(`itemLogoUrl`), 종목 클릭 이동.

### Out of Scope — 다른 화면과 공용 모듈

- `backend/services/naver_theme/**`(V1) 수정, V1 라우트(`/themes/snapshot`, `/themes/quick`)의 동작 변경(공유 `_records`의 `NaN → null` 변환은 예외이며 plan.md R3에서 다룬다).
- `MetricCell.tsx`, `ThemeDetailPanel.tsx`, 섹터·종목 탐색·차트 그리드 화면.
- 캐시 설계 자체(자동 만료·TTL·자동 갱신) 변경.

### Out of Scope — 다른 SPEC 문서

- `SPEC-NAVER-THEME-003`·`SPEC-NAVER-THEME-CONSOLIDATED`의 REQ-NT3-015 본문에 박힌 `cache_version: "v1"` 문구 수정(코드가 `'v2'`가 되면 생기는 표류는 받아들인다, plan.md Q5 기록).
- 다른 SPEC의 `status` 값 정정(003·CONSOLIDATED의 `Implemented` 포함).

### Out of Scope — 전수 확인

- 전체 264개 테마의 `topItems` 개수·순서 의미를 전수 확인하는 일(§1.6에 Gap으로 기록).
- 칸반 카드 t36(가격 구조 배지)의 작업.
