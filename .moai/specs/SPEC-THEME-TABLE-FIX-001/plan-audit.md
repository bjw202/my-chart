# SPEC 감사 보고서: SPEC-THEME-TABLE-FIX-001

Iteration: 1/3
Verdict: FAIL (명확화 게이트 MP-7 + 차단 결함 1건)
Overall Score: 0.84 (네 차원의 조화평균, Tier M 통과선 0.80)

> 작성자 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 근거는 SPEC 폴더의 문서 5개와 이 감사에서 직접 읽은 코드·직접 실행한 명령뿐이다.
> 교차 모델 감사(codex·GLM)는 돌리지 않았다. 프로젝트 설정에 `audit_model`이 없고, 의뢰 조건이 외부 호출을 제한했다. Claude 단독 감사다.
> 네트워크 호출: 0회. 코드·DB·캐시에 쓰지 않았고 서버를 띄우지 않았다.

## 요약

SPEC 자체의 품질은 높다. 코드 인용 16건(C1~C16)을 전부 실제 파일과 대조했고 어긋난 줄 번호는 없었다. 사용자 결정 다섯 건(Q1~Q5)은 선택지·추천·비용과 함께 plan.md에 열려 있고, 그에 기대는 요구사항 넷은 `[조건부]`로 표시되어 있다. V1 모듈은 편집 목록에서 금지로 묶였고, t36과의 겹침 판단도 재현됐다.

판정이 FAIL인 이유는 둘이다. 첫째, plan.md에 `[NEEDS CLARIFICATION]` 표지 5개가 열려 있다. 이것은 의도된 설계이고 형식도 바르지만, 감사 규칙(MP-7)상 사용자가 답하기 전에는 구현 착수 승인으로 넘어갈 수 없다. 둘째, 이 감사에서 직접 돌려 본 결과 pandas 3.0.1은 문자열 열의 `None`을 `NaN`으로 바꾼다. 그래서 대표종목이 비는 테마가 있으면 응답 렌더가 터질 수 있는데, REQ-TTF-004는 "숫자 필드"만 `null`로 바꾸라고 적었고 AC-TTF-009는 서비스 단계에서 `None`을 기대한다. 구현 방향(모든 열 변환)은 맞지만 요구사항 문장이 그것을 묶지 못한다.

두 건 모두 SPEC을 새로 쓸 일은 아니다. 사용자가 Q1~Q5에 답한 뒤 v0.2.0에서 조건부 가지를 정리할 때 D2를 함께 고치면 된다.

## Must-Pass 결과

- [PASS] MP-1 REQ 번호 일관성: `REQ-TTF-001`(spec.md:153)부터 `REQ-TTF-014`(spec.md:224)까지 14개, 빈 번호·중복 없음. AC도 `AC-TTF-001`(acceptance.md:19)~`AC-TTF-015`(acceptance.md:181) 15개 연속. 판정 층: 요구사항 층(spec.md §3).
- [PASS] MP-2 GEARS 형식: 판정 층은 요구사항 층(REQ-XXX)이다. Ubiquitous(001·002·007·009), Unwanted `shall not`(011~014), Event `When`(004·006·008), State `While`(003·005), Where(010). 조건부 REQ(003·005·007)는 패턴 문장 뒤에 결정별 응답을 나열한 형태로, 결정 전 단계에서는 허용 가능하다. Given-When-Then인 AC는 검증 층이므로 여기서 채점하지 않았다.
- [PASS] MP-3 프런트매터: 12개 필수 필드 모두 존재(spec.md:2-13). `version: "0.1.0"` 따옴표, `status: draft`, `priority: P2`, `lifecycle: spec-anchored`, `tags` 쉼표 문자열, `phase: "v0.6.0 target"`(단계명 아님). 금지 별칭 없음. `moai spec lint .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md` → `✓ No findings — all SPEC documents are valid`(이 감사에서 실행).
- [N/A] MP-4 언어 중립성: 단일 프로젝트(Python 백엔드 + TS 프런트) 범위의 결함 수정이며 다언어 도구 SPEC이 아니다.
- [PASS] MP-5 D7 교차 SPEC: 참조 SPEC 6개 모두 존재. 상태 — NAVER-THEME-003 `Implemented`, CONSOLIDATED `Implemented`, NAVER-THEME-002 `Draft`, THEME-DISPLAY-UNIFY-001 `completed`, VALUE-LEADERS-001 `completed`. retired·superseded·archived 상태값이 없어 BLOCKING 없음. 다만 CONSOLIDATED가 003을 대체한다는 관계(CONSOLIDATED spec.md:9)는 본문에 적혀 있지 않다(D12, 경미).
- [PASS] MP-6 D8 교차 플랫폼: 다섯 문서 모두 `syscall` 0건.
- [FAIL] MP-7 명확화 게이트: `grep -rn '\[NEEDS CLARIFICATION' plan.md research.md` → plan.md:14(Q1), :28(Q2), :43(Q3), :58(Q4), :72(Q5) 다섯 건 열림. research.md:51도 걸리지만 표지가 아니라 "plan.md의 [NEEDS CLARIFICATION]"이라는 본문 언급이다(D10). 이 실패는 SPEC 결함이 아니라 설계된 정지점이다. 오케스트레이터가 사용자에게 Q1~Q5를 물어 풀어야 하며, 점수가 높아도 자동으로 풀리지 않는다.

## 차원별 점수

| 차원 | 점수 | 구간 | 근거 |
|---|---|---|---|
| 명확성 | 0.80 | 0.75 | 대부분 한 가지로만 읽힌다(spec.md:154, :184, :197). 해석이 갈리는 곳 3곳: REQ-TTF-011의 "자동 재요청 금지"가 Q5=A와 문자 그대로 충돌(D3), AC-005의 모멘텀 정렬 기댓값 미지정(D5), AC-004의 "배경 비어 있음" 판정값 미지정(D6) |
| 완전성 | 0.90 | 1.0/0.75 사이 | HISTORY(spec.md:23), 배경·관측(§1), 가정(§2), 요구사항(§3), 결정 대기(§4), 제약(§5), `### Out of Scope — …` H3 4개와 `-` 항목(spec.md:257-276), Gaps(§1.6) 모두 있음. 빠진 것: Q3=D·Q2=b를 고를 때 필요한 기댓값 보강 계획(D14), `top_stocks_preview` 타입 nullable화(D7) |
| 시험 가능성 | 0.75 | 0.75 | `[대조]`·`[불변]`·`[관측]` 분류와 명령이 각 AC에 붙어 있다(acceptance.md:11-13). 그러나 AC-009는 올바른 구현에서도 `None` 단언이 실패한다(D2, 실측). AC-005 모멘텀 부분은 입력이 부족해 이진 판정이 안 된다(D5) |
| 추적성 | 0.95 | 1.0 | §D 표(acceptance.md:229-244)에서 REQ 14개 모두 AC 1개 이상, AC 15개 모두 존재하는 REQ 또는 전제(A2)를 가리킴. 감점은 AC-014가 REQ가 아닌 전제 A2를 지탱한다는 점뿐이며 이는 본문에 명시돼 있다(acceptance.md:246) |

조화평균 = 4 / (1/0.80 + 1/0.90 + 1/0.75 + 1/0.95) ≈ 0.84.

## 의뢰 항목별 확인

### 1. 코드 인용 정확성 (16건 전수 대조)

| # | 인용 | 대조 결과 |
|---|---|---|
| C1 | `parser.py:34-35` `"change_pct_3d": 0.0` + 주석 | 일치 |
| C2 | `topItems`·`top_stocks_preview` 생성처는 V1 `parser.py:75`뿐 | `grep -rn` 결과 한 줄, 일치 |
| C3 | `analyzer.py:21-23`, 가중치 `config.py:15-16` | 일치(0.6 / 0.4) |
| C4 | `analyzer.py:24-26` `fillna(0)`, `change_pct` 내림차순 | 일치 |
| C5 | `service.py:75` 상위 N, `:78-107` 상세 호출, `skip_details` | 일치. `:109` 주석의 "line 73"이 낡았다는 D1도 맞다 |
| C6 | `service.py:185-197` 빈 결과 열 | 일치(`change_pct_3d` 있음, 나머지 셋 없음) |
| C7 | `routers/themes.py:10-12` 외 4곳 | 일치. `try/except`가 서비스 호출만 감싼다는 서술(`:53-60`, `:74-77`)도 맞다 |
| C8 | `themes.ts:10-13`, `:74`, `:80` | 일치 |
| C9 | `ThemeRankingTable.tsx:16-23`, `:25-29`, `:78-85`, `:86-88`, `:95-97` | 일치 |
| C10 | `MetricCell.tsx:56`, `:63`, `:87`, `:106-110` | 일치 |
| C11 | `ThemeAnalysis.tsx:64-73`, `:159` | 일치 |
| C12 | `ThemeAnalysis.tsx:148` | 일치 |
| C13 | `ThemeAnalysis.tsx:16`, `:17`, `:34`, `:225` | 일치(`:238` "~30초"도 맞음) |
| C14 | 시험 `:182`·`:325` `'v1'`, `:242` `'v0'` | 일치 |
| C15 | `list_live.json` 5테마 × 3개, `list_synthetic.json:59` 빈 배열 | 일치. AC-007의 테마 18·149 이름, AC-009의 178·301·402 값도 픽스처와 일치 |
| C16 | `service.py:12`, NAVER-THEME-002 `:208,293,309` | 일치 |

부수 확인: `quality.yaml:4` `development_mode: "tdd"`, `config.py` `LIST_PAGE_SIZE = 50`·`REQUEST_SLEEP_SECONDS = 0.7`, 표시 시험 `ThemeRankingTable.display.test.tsx:108-111`의 `null` 주입 — 모두 일치. 어긋난 것은 plan.md:187의 "MetricCell을 8개 파일이 import"뿐이다(실제 9개, D8).

M2 재현(이 감사에서 실행, `.venv` pandas 3.0.1): `change_pct_3d`가 전부 `None`이면 열이 `object` 형이고 `build_strong_themes`는 예외 없이 `momentum_score = nan`을 낸다. `astype(object).where(notna(), None)` 뒤 `json.dumps(allow_nan=False)`가 통과하고 정수는 `int`로 남는다. 여기까지는 SPEC 서술과 같다. 새로 드러난 사실은 D2에 적었다.

### 2. 사용자 결정의 비침묵 처리

- Q1(3일: 결측 / 열 숨김 / 일봉 계산) — plan.md:12-24, 선택지 3개·추천 A·근거·미측정 4건 명시. REQ-TTF-005 `[조건부: Q1]`(spec.md:176), AC-004·006에 가지별 기댓값.
- Q3·Q4(대표종목 개수·모양, 문자열 대 배열) — plan.md:41-68. REQ-TTF-007 `[조건부: Q3·Q4]`(spec.md:190), AC-007에 B·C 가지.
- Q2·Q5도 같은 형식. 결정 없이 확정된 부분과 결정 의존 부분이 plan.md:93에 분리되어 있다.
- 빈틈: Q3=D(이름+등락률)와 Q2=b(식 미정)는 고를 경우의 기댓값이 없다(D14). Q1=C는 M1b(plan.md:140-141)로 이를 처리했으니 같은 장치를 두 가지에도 적용하면 된다.

### 3. 캐시 수동 갱신 설계

REQ-NT3-015/016(NAVER-THEME-003 spec.md:221-256) 본문과 대조했다. 이 SPEC은 TTL·타이머·자동 재요청을 금지하고(REQ-TTF-011, spec.md:214), AC-013이 diff에서 `setInterval|setTimeout|ttl|expire`를 찾는다(acceptance.md:146). 버전 올림은 Q5로 사용자 결정에 올라가 있고 REQ-TTF-010이 조건부다. 침묵 변경은 없다. 다만 문장 충돌(D3)과 원 SPEC 문서 표류(D4)를 고쳐야 한다.

### 4. 허용 목록·RED 우선·기계 검증

- 허용 목록에 `CHANGELOG.md` 있음(acceptance.md:204, 정규식 :214). plan.md 수정 예정 16행과 acceptance §C 행이 1:1로 맞는다(analyzer는 양쪽 모두 금지).
- 카드별 RED 우선 AC: t14 → AC-001 `[대조]`(현행 `parser.py:35`의 `0.0`이 RED를 보장), t15 → AC-007 `[대조]`(키 부재로 `KeyError`). 되돌림 RED 절차가 lessons #9 기준으로 적혀 있다(acceptance.md:11).
- 기계 검증: 대부분 명령과 기댓값이 있다. 예외는 D2·D5·D6, 그리고 §C(3)의 "출력 없음" 기대와 기존 `session-memo.md` 수정의 충돌(D11).

### 5. V1 모듈 import 전용

편집 목록에서 `backend/services/naver_theme/analyzer.py`는 "금지"(plan.md:105), 허용 목록에서 ✘(acceptance.md:206), 정규식은 `naver_theme_v2/`만 허용, 금지 경로 명령 (2)가 V1 폴더를 직접 검사(acceptance.md:217). REQ-TTF-012 [HARD]. 통과.

### 6. 카드 t36 겹침

plan.md:183의 grep을 다시 돌렸다. 세 파일 모두 존재하고 출력 없음(종료 코드 1). 프런트 `api/themes.ts` 사용처가 ThemeAnalysis 폴더 3곳뿐이라는 서술도 맞다. 간접 의존(MetricCell)과 CHANGELOG 충돌 가능성을 따로 적은 점도 정확하다. t36이 MetricCell을 고치는지는 확인할 수 없다는 점을 솔직하게 Gap으로 남겼다. 판단은 올바르다. 개수 표기만 틀렸다(D8).

## 결함 목록

D1. MP7-GATE — plan.md:L14, :L28, :L43, :L58, :L72 — `[NEEDS CLARIFICATION]` 5건 미해결 — Severity: critical — Class: blocking (BLOCKING) — Required fix: SPEC 수정이 아니라 오케스트레이터가 AskUserQuestion으로 Q1~Q5를 사용자에게 묻는다. 답을 받으면 manager-spec이 spec.md를 v0.2.0으로 올려 REQ-003·005·007·010과 AC-002(3)·004·006·007·010·012의 가지를 하나로 정리하고 표지를 지운다.

D2. NAN-STRING — spec.md:L172 (REQ-TTF-004), acceptance.md:L45 (AC-003), acceptance.md:L105 (AC-009) — pandas 3.0.1은 문자열 열을 `StringDtype(na_value=nan)`으로 추론해 파서가 낸 `None`을 DataFrame 안에서 `NaN`으로 바꾼다(이 감사의 실측: `top_stocks_preview` dtype `StringDtype(storage='python', na_value=nan)`, 레코드 값 `nan`). 결과 두 가지. (a) REQ-TTF-004는 "numeric field"만 `null` 직렬화를 요구하므로, 구현자가 숫자 열만 변환하면 `topItems`가 빈 테마가 상위 N에 들어올 때 v2 응답 렌더가 터진다. AC-003은 `change_pct_3d`·`momentum_score`만 본다. (b) AC-009는 서비스 결과 `strong_themes`에서 402의 값이 `None`이길 기대하지만 올바른 구현에서도 `NaN`이 나온다 — Severity: major — Class: blocking (BLOCKING) — Required fix: REQ-TTF-004의 "any numeric field"를 "any field"로 바꾼다. AC-003 Given에 `top_stocks_preview`가 `NaN`인 행을 넣고 Then (2)에 그 자리의 `null`을 추가한다. AC-009의 402 기댓값을 "`pd.isna(...)`가 참(서비스 단계)"으로 바꾸거나 라우트 응답의 `null`로 옮긴다. spec.md §1.4 M2에 이 측정을 한 줄 추가하고 R8(plan.md:171)을 "실현된 위험"으로 고친다.

D3. CACHE-WORDING — spec.md:L214 (REQ-TTF-011) — "shall not introduce … an automatic re-fetch … refreshing shall remain exclusively the explicit refresh button"이 문자 그대로는 REQ-TTF-010 Q5=A(spec.md:209)와 충돌한다. 버전을 올리면 첫 마운트에서 버튼 없이 한 번 fetch가 일어난다 — Severity: minor — Class: blocking (SHOULD-FIX) — Required fix: REQ-TTF-011에 "REQ-NT3-015가 이미 정의한 cache_version 불일치 시의 미스 경로는 예외"를 덧붙인다.

D4. CACHE-DOC-DRIFT — plan.md:L76 (Q5 A안 비용) — REQ-NT3-015 본문이 `cache_version: 'v1'`을 문자로 박고 있다(NAVER-THEME-003 spec.md:225·:233, CONSOLIDATED spec.md:345·:349). Q5=A면 정본 SPEC 문서가 코드와 어긋나는데 비용 칸에 없다 — Severity: minor — Class: optional (SHOULD-FIX) — Required fix: Q5 A안 비용에 "CONSOLIDATED·003의 REQ-NT3-015 본문이 'v1'로 남는다"를 추가하고, 받아들일 표류로 §6에 적을지 sync에서 주석을 남길지 정한다.

D5. AC005-MOMENTUM — acceptance.md:L64-L66 — When은 모멘텀점수 정렬도 같게 하라는데 Given에 A·B·C의 `momentum_score`가 없어 기대 순서를 판정할 수 없다 — Severity: minor — Class: blocking (SHOULD-FIX) — Required fix: A·B·C의 모멘텀 값(예: 1.2 / 0.6 / −0.6)을 Given에 넣고 모멘텀 정렬의 내림·오름 기대 순서를 따로 적는다.

D6. AC004-BACKGROUND — acceptance.md:L55, :L60 — "배경 스타일이 비어 있다"의 판정값이 없다. 현행 `getChangePctColor`는 런타임에서 `null`을 받으면 이미 `'transparent'`를 돌려준다(`null > 0`, `null < 0` 모두 거짓, ThemeRankingTable.tsx:25-28). 그래서 "현행에서 RED일 수 있다"는 메모는 사실상 틀린 예측이다 — Severity: minor — Class: optional (MINOR) — Required fix: 기댓값을 `'transparent'` 같은 구체 값으로 고정하고 배경 단언을 `[불변]`으로 분류한다(spec.md D5가 이미 "프런트 빈틈은 타입뿐"이라고 적은 것과 맞춘다).

D7. TYPE-PREVIEW-NULL — plan.md:L107 (파일 5번), frontend/src/api/themes.ts:13 — REQ-TTF-008로 백엔드는 `null`을 보내는데 타입은 `top_stocks_preview?: string`이다. 편집 목록은 `change_pct_3d`·`momentum_score`만 nullable로 바꾼다 — Severity: minor — Class: optional (MINOR) — Required fix: 5번 행에 `top_stocks_preview?: string | null`을 추가한다.

D8. COUNT-METRICCELL — plan.md:L187 — "8개 파일" 서술과 달리 인용된 명령 `grep -rln "common/MetricCell" frontend/src`의 결과는 9개(운영 8 + `ThemeRankingTable.display.test.tsx`) — Severity: minor — Class: optional (MINOR) — Required fix: "9개(운영 8, 시험 1)"로 고친다.

D9. GAP-TSCONFIG — spec.md:L128, acceptance.md:L79 — 이미 확인 가능한 Gap이다. `typecheck`는 `tsc -b`(frontend/package.json:10)이고 `tsconfig.json`이 `tsconfig.test.json`을 참조하며, 그 파일이 `src/**/__tests__/**/*`를 포함한다. 시험 파일도 타입 검사 범위다 — Severity: minor — Class: optional (MINOR) — Required fix: §1.6에서 이 Gap을 지우고 AC-006의 주의 문단을 "시험 파일 포함"으로 바꾼다.

D10. MP7-PROSE-HIT — research.md:L51 — 표지가 아닌 본문 언급 "[NEEDS CLARIFICATION]"이 MP-7 grep에 걸린다. 표지를 모두 풀어도 게이트가 계속 실패로 읽힌다 — Severity: minor — Class: optional (MINOR) — Required fix: "plan.md의 결정 질문 Q5"로 바꿔 쓴다.

D11. SCOPE-CMD3 — acceptance.md:L220-L223 — "세 명령 모두 출력 없음"이 기대값인데 명령 (3)은 기존 ` M .moai/state/session-memo.md`를 걸러내지 않아 처음부터 출력이 난다. 같은 단락의 "델타로 비교"와 모순된다 — Severity: minor — Class: optional (MINOR) — Required fix: (3)에 `| grep -v 'session-memo\.md'`를 붙이거나 기대값을 "run 시작 시 기록한 줄과 같음"으로 바꾼다.

D12. DEP-SUPERSEDED — spec.md:L15, :L143 (A6) — `depends_on`의 SPEC-NAVER-THEME-003은 CONSOLIDATED가 대체했다(CONSOLIDATED spec.md:9 `supersedes: [..., SPEC-NAVER-THEME-003]`). 003의 상태값이 `Implemented`라 D7 BLOCKING은 아니지만 본문에 관계가 없다. 인용한 REQ-NT3-015/016은 CONSOLIDATED:341·:354에 그대로 있다 — Severity: minor — Class: optional (MINOR) — Required fix: A6에 대체 관계 한 줄을 추가한다. depends_on을 CONSOLIDATED로 옮길지는 오케스트레이터 판단(어느 쪽이든 `completed`가 아니라 사전 점검 문제는 남는다).

D13. MODULE-PATHLIKE — spec.md:L11 — `module: "theme-analysis"`는 스키마가 요구하는 경로 형태가 아니다(lint는 통과) — Severity: minor — Class: optional (MINOR) — Required fix: 예) `"backend/services/naver_theme_v2, frontend/src/components/ThemeAnalysis"`.

D14. BRANCH-NO-ORACLE — acceptance.md:L35 (AC-002(3) Q2=b), :L89 (AC-007 Q3=D 없음) — Q2=b는 식이 정해지지 않아 기댓값이 없고, Q3=D(이름+등락률)는 AC 가지 자체가 없다. 두 선택은 범위가 커지는 안이다 — Severity: minor — Class: optional (SHOULD-FIX) — Required fix: Q1=C의 M1b처럼 "Q2=b·Q3=D를 고르면 v0.2.0에서 식·데이터 원천과 AC를 먼저 확정한다"는 문장을 plan.md 해당 질문 아래에 넣는다.

## 회귀 점검

1회차이므로 해당 없음.

## 권고

1. 오케스트레이터: Q1~Q5를 AskUserQuestion으로 사용자에게 묻는다(D1). 질문 전에 이 보고서의 D2·D3을 함께 보여 주면 Q5 판단에 도움이 된다.
2. manager-spec(v0.2.0, 한 번의 개정으로): 사용자 답으로 조건부 가지를 정리하면서 D2(차단)를 고친다. 같은 개정에서 D3·D5(SHOULD-FIX)와 D4·D14를 처리하고, D6~D13은 여유가 있으면 함께 고친다.
3. 재감사(2회차)는 D1~D14의 델타만 본다. D2가 고쳐지고 표지가 사라지면 현재 점수(0.84)로 보아 통과선 0.80을 넘을 것으로 예상한다. 다만 이는 예상이며 재감사가 판정한다.

선택적 결함(optional)이 많다는 이유만으로 FAIL을 준 것은 아니다. FAIL의 근거는 MP-7과 D2 두 가지뿐이다.

---

# 2회차 감사 (SPEC v0.1.1)

Iteration: 2/3
판정 (a) 엄격한 게이트: **FAIL** — MP-7 단독. 다른 must-pass 항목은 모두 통과했다.
판정 (b) 조건부(사용자가 Q1~Q5를 제시된 선택지 안에서 답한다고 가정): **PASS-WITH-DEBT** — v0.2.0 개정으로 넘어갈 준비가 됐다. 남은 결함 N1은 v0.2.0 개정에서 한 문장으로 고치면 되며, 이를 위해 따로 감사 회차를 둘 필요는 없다.
Overall Score: **0.90** (1회차 0.84 → 상승. 점수가 내려가지 않았으므로 STOP 신호는 없다.)

오케스트레이터 지시에 따라 D1(Q1~Q5 미결정)은 평가에서 뺐다. Q1~Q5는 사용자에게 올려 보낼 의도된 정지점이며, 선택지를 대신 고르지 않은 것은 결함이 아니다. 작성자의 수정 보고는 믿지 않고 파일을 직접 읽어 판정했다. 작성자의 추론 맥락은 M1(맥락 격리)에 따라 무시했다.

## 2회차 must-pass 결과

- [PASS] MP-1 REQ 번호: REQ-TTF-001~014가 빠짐·중복 없이 이어진다(spec.md:158~230).
- [PASS] MP-2 GEARS(요구사항 층에서 판정): 변경된 REQ-004(spec.md:177, 사건 구동 "When any field …, the router shall …"), REQ-011(spec.md:220, 보편형 "shall not" + 예외 조항)이 모두 패턴에 맞는다. AC는 Given-When-Then이며 이 항목에서 채점하지 않았다.
- [PASS] MP-3 frontmatter: 12개 필드가 모두 있다. `version: "0.1.1"`(spec.md:4), `updated: 2026-12-02`(:7). `moai spec lint .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md` 출력은 "✓ No findings — all SPEC documents are valid"였다(이 회차 직접 실행).
- [N/A] MP-4 언어 중립: 이 프로젝트 하나에 한정된 SPEC이다.
- [PASS] MP-5 D7: 참조 SPEC의 상태는 1회차와 같다(003·CONSOLIDATED `Implemented`, DISPLAY-UNIFY `completed`, 002 `Draft`). retired·superseded·archived 상태가 없으므로 BLOCKING은 없다. 003이 CONSOLIDATED에 대체됐다는 관계는 A6에 적혔다(spec.md:148).
- [PASS] MP-6 D8: `syscall`이 문서에 없다.
- [FAIL] MP-7 명확화 게이트: `grep -rn '\[NEEDS CLARIFICATION' plan.md research.md` 결과는 plan.md:14·28·45·62·76 다섯 줄뿐이다. research.md는 더 이상 걸리지 않는다(D10 해소). 남은 다섯 줄은 모두 D1(의도된 사용자 결정)이다.

## 회귀 점검 — 1회차 결함

| 결함 | 판정 | 근거 |
|---|---|---|
| D1 Q1~Q5 미결정 | 평가 제외(의도됨) | plan.md:14·28·45·62·76. 각 질문에 선택지·비용·추천이 있고, 기대는 REQ에는 `[조건부]` 표시가 있다 |
| D2 문자열 열 `NaN` (차단) | **해소** | REQ-004가 "any field … numeric or text"로 넓어졌다(spec.md:177). §1.4 M2에 재현이 추가됐다(spec.md:91). AC-003 Given에 테마 402의 `top_stocks_preview` 결측 행이 있고 Then(2)가 그 자리를 `null`로 단언한다(acceptance.md:43·47). RED 설명에 "숫자 열만 바꾸는 구현에서도 실패"가 있다(:51). AC-009는 `pd.isna`로 판정한다(:123). plan.md 4번(:110)과 R8(:175 "실현된 위험")도 맞춰졌다. 이 회차에 `.venv`로 다시 확인했다: 새 파서 출력을 흉내 내어 `build_strong_themes`를 돌리면 대표종목은 `['KBI메탈', '로봇테크', 'SK하이닉스', nan, '하락종목A']`이 된다 |
| D3 REQ-011과 Q5=A 충돌 | **해소** | spec.md:220에 `cache_version` 불일치 경로 예외가 들어갔다. AC-013도 같은 예외를 적었다(acceptance.md:162) |
| D4 Q5=A의 문서 표류 | **해소** | plan.md:80. 인용한 줄을 직접 대조했다: 003 spec.md:232 `"cache_version": "v1"`, :227 불일치 경로, CONSOLIDATED spec.md:349 `{ "cache_version": "v1", …}`가 모두 정확하다 |
| D5 AC-005 모멘텀 값 | **해소** | acceptance.md:68~79에 값 표와 가지별 기대 순서가 있다. 네 가지 순서를 손으로 계산해 모두 맞음을 확인했다. RED 순서 `[A, B, D, C]`와 `[B, A, D, C]`도 현행 `null→0` 동작과 맞는다. 다만 새 결함 N2를 보라 |
| D6 AC-004 배경 값 | **해소** | acceptance.md:57이 `transparent`로 못 박았고, :62에서 `[불변]`으로 다시 분류했다 |
| D7 대표종목 타입 nullable | **해소** | plan.md:111 `top_stocks_preview?: string \| null`, REQ-009(spec.md:208), AC-006(4)(acceptance.md:92) |
| D8 MetricCell 사용처 수 | **해소** | plan.md:191 "9개 파일(운영 8, 시험 1)" |
| D9 tsconfig Gap | **해소** | §1.6에서 그 Gap이 빠졌고 §1.4 M5가 추가됐다(spec.md:112~114). `frontend/tsconfig.test.json:8-16`의 `include`가 `src/**/__tests__/**/*`를 포함함을 직접 읽어 확인했다 |
| D10 research.md 본문 표지 | **해소** | MP-7 grep이 research.md에서 0건이다 |
| D11 §C(3) 기대 출력 모순 | **해소** | acceptance.md:241의 필터로 이 워크트리에서 명령 (3)을 직접 돌렸다. 출력 없음, rc=1. `.claude/agent-memory/`는 `.gitignore:179`가 무시한다 |
| D12 003 대체 관계 | **해소** | spec.md:148(A6) |
| D13 module 경로형 | **해소** | spec.md:11 `"backend/services/naver_theme_v2, frontend/src/components/ThemeAnalysis"`. lint가 통과한다 |
| D14 Q2=b·Q3=D 기대값 | **해소** | REQ-003(spec.md:172), REQ-007(spec.md:200), AC-002(3)(acceptance.md:35), AC-007(:106), plan.md:39·56에 "v0.2.0에서 먼저 확정한 뒤에만 run" 장치가 들어갔다 |

남은 1회차 결함은 D1뿐이다. 같은 결함이 두 회차 연속 그대로인 경우(진척 없음)는 없다.

## 2회차 점수

| 차원 | 점수 | 구간 | 근거 |
|---|---|---|---|
| 명료성 | 0.85 | 0.75~1.0 사이 | D3·D14로 해석이 갈리던 곳이 정리됐다. 남은 모호함은 N1(AC-003의 결측 행을 만드는 방법)과 N2(REQ-003 Q2=c 가지가 While 조건 아래에서 성립하지 않음)다 |
| 완결성 | 0.95 | 1.0에 가까움 | 모든 절과 Out of Scope H3이 있다(spec.md:263~282). progress.md 본문에 낡은 문장 하나가 남았다(N3) |
| 시험 가능성 | 0.85 | 0.75~1.0 사이 | D5·D6·D14로 기대값이 빠진 가지가 채워졌다. AC-003의 Given 조립법은 문자 그대로 따르면 `momentum_score` 열이 없어 Then(2)를 판정할 수 없다(N1) |
| 추적성 | 0.95 | 1.0에 가까움 | §D(acceptance.md:249~268)에서 14개 REQ 모두에 AC가 있고, 없는 REQ를 가리키는 AC도 없다. AC-014는 REQ가 아니라 전제 A2를 지탱한다고 밝혀 두었다 |

종합(조화평균): 4 / (1/0.85 + 1/0.95 + 1/0.85 + 1/0.95) ≈ **0.90**. Tier M 통과선은 0.80이다.

## 2회차 결함 목록

N1. AC003-GIVEN-RECIPE — acceptance.md:L41-L43 — Given이 "`list_synthetic.json`을 `parse_theme_list`로 파싱해 `pd.DataFrame`으로 만든 것"이라고 하면서 `momentum_score` 결측 행을 요구한다. 그런데 `momentum_score`는 파서가 아니라 V1 분석기(`build_strong_themes`, analyzer.py:21-23)가 만든다. 이 회차에 `.venv`로 직접 확인했다: 현행 파서 출력 키는 `['change_pct', 'change_pct_3d', 'change_rate', 'down_count', 'flat_count', 'theme_description', 'theme_id', 'theme_name', 'up_count']`이고, 파싱 결과로 만든 DataFrame에는 `momentum_score` 열이 없다(`False`). 분석기를 거치면 `change_pct_3d`는 전부 `None`(object 열, `NaN`이 아님)으로 남고 `momentum_score`는 전부 `nan`이 된다. 글자 그대로 따르면 Then(2)의 `momentum_score` 단언은 올바른 구현에서도 판정할 수 없다. 숙련된 작업자라면 같은 방향으로 고쳐 읽겠지만, 이 문서가 스스로 내건 기준 안의 모순이다 — Severity: major — Class: blocking(문서 내부 일관성). 다만 엄격한 게이트 판정을 바꾸지는 않는다 — Required fix: Given을 "`parse_theme_list` → `pd.DataFrame` → `build_strong_themes(df, top_n)`(V1 분석기 import만, 수정 없음)의 결과"로 고친다. 또 "숫자 열 결측 행"의 실체가 `momentum_score`의 `NaN`이고 `change_pct_3d`는 `None` 그대로라는 점을 한 줄 적는다. v0.2.0 개정에서 함께 처리하면 된다.

N2. Q2C-VACUOUS — spec.md:L169/L173, acceptance.md:L68/L79 — REQ-003은 "While `change_pct_3d` is `None`"으로 시작하는데, Q2=c 가지("계산된 3일 값을 V1 식에 대입")는 3일 값이 있을 때만 의미가 있다. 3일 값이 `None`인 행(Q1=C에서 계산 실패)에 V1 식을 그대로 쓰면 M2대로 `NaN`이 나온다. 그래서 AC-005 표의 "Q2=b·c, D만 숫자" 열에서 3일 값이 `null`인 D가 모멘텀 0.3을 갖는 경우는 Q2=c에서는 생길 수 없다(Q2=c라면 D는 Q2=a와 같은 순서). 1회차에서도 있던 문제인데 놓쳤다 — Severity: minor — Class: optional — Required fix: AC-005의 열 제목을 "Q2=b"로 좁히고 "Q2=c: D는 결측 → Q2=a 순서"를 덧붙인다. REQ-003의 c 가지에는 "3일 값이 계산되지 않은 테마는 a와 같다"를 적는다. Q2=c는 Q1=C일 때만 성립하므로, 사용자가 Q1=C를 고르지 않으면 v0.2.0에서 저절로 사라진다.

N3. PROGRESS-STALE-PROSE — progress.md(§E.1 아래 본문) — "plan-auditor 감사는 아직 하지 않았다"는 문장이 같은 절의 `audit_history`(1회차 FAIL 0.84)와 어긋난다 — Severity: minor — Class: optional — Required fix: 그 문장을 지우거나 "감사 이력은 위 `audit_history` 참조"로 바꾼다.

## 2회차 권고

1. 오케스트레이터: 지금 남은 엄격한 게이트 실패는 MP-7(D1)뿐이다. Q1~Q5를 AskUserQuestion으로 사용자에게 묻는다.
2. manager-spec(v0.2.0, 한 번의 개정으로): 답에 맞춰 `[조건부]` 가지를 하나로 정리하고 plan.md의 표지 다섯 개를 결정 기록으로 바꾼다. 같은 개정에서 N1을 고친다. N2는 Q1=C를 고르지 않으면 저절로 사라지고, N3은 한 줄이다.
3. 3회차 감사(최대 회차)는 D1 해소(MP-7 grep 0건)와 N1 해소, 그리고 v0.2.0에서 가지를 정리하다가 생긴 회귀만 본다. 사용자가 Q1=C·Q2=b·Q3=D처럼 범위를 넓히는 선택을 하면, SPEC이 이미 정해 둔 대로 v0.2.0에서 식·원천·AC를 먼저 확정해야 한다. 그때는 새로 쓴 부분의 감사 범위가 그만큼 넓어진다.

이 회차에 한 일은 모두 읽기 전용이었다. 실행한 것은 SPEC 파일 읽기, 인용 줄 대조, `moai spec lint`, §C(3) 명령, 그리고 `.venv` 안에서 서버를 띄우지 않고 부른 라이브러리 호출 하나다. 코드 수정·커밋·서버·네트워크 호출은 없었다.
