# SPEC 감사 보고서: SPEC-THEME-TAGS-001

Iteration: 1/3
Verdict: FAIL (명확화 게이트 MP-7 + 작성자가 고칠 차단 결함 2건)
Overall Score: 0.82 (네 차원의 조화평균, Tier M 통과선 0.80)

> 작성자 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 근거는 SPEC 폴더의 문서 5개와 이 감사에서 직접 읽은 코드·직접 실행한 명령뿐이다.
> 교차 모델 감사(codex·GLM)는 돌리지 않았다. 프로젝트 설정에 `audit_model`이 없고(`grep -rn audit_model .moai/config/` 0건), 의뢰 조건이 외부 호출을 제한했다. Claude 단독 감사다.
> 네트워크 호출: 0회. 코드·DB·캐시에 쓰지 않았고 서버를 띄우지 않았다. 운영 일봉 DB는 `mode=ro`로 한 번 읽었다(research.md C12 재현).

## 요약

조사 품질은 높다. research.md의 코드 인용 24건(C1~C24)과 plan.md·spec.md의 줄 번호 인용을 실제 파일과 대조했고, 어긋난 줄은 없었다. 라이브 프로브의 숫자(302회, 약 4.5분)도 프로브 1의 출력만으로 다시 계산해 맞았다. 사용자 결정 여섯 건(Q1~Q6)은 plan.md에만 열려 있고, 그에 기대는 요구사항 여섯 개는 `[조건부: Qn]`으로 표시되어 있다. 테마 캐시 수동 갱신 설계를 바꾸는 선택지(Q1의 캐시 확장, Q2=(a))는 "충돌"로 표시만 했고 고르지 않았다. 컨테이너 렌더 규칙(§A-4)과 변경 허용 목록(§C)도 요구대로 들어 있다.

판정이 FAIL인 이유는 셋이다. 첫째, plan.md에 `[NEEDS CLARIFICATION]` 표지 6개가 열려 있다(MP-7). 의도된 정지점이고 형식도 바르다. 둘째, AC-TTG-013의 결측 글리프 검사 명령은 시험 파일을 걸러내지 못한다. 올바른 구현이라도 시험 파일에 `'–'`를 쓰면 이 AC가 실패한다(이 감사에서 재현). 셋째, run 진입 확인 명령(plan.md §2)과 MP-7 검사가 결정이 끝난 뒤에도 0이 될 수 없다. 표지가 아닌 HISTORY·본문·명령 문자열이 같은 글자를 담고 있기 때문이다.

둘째·셋째는 한 줄짜리 수정이다. 그 밖에 조건부 가지 가운데 Q1=(a)와 Q4의 순서 (ii)는 지금 적힌 요구사항으로는 성립하지 않는다(D4·D5). 사용자에게 묻기 전에 고쳐 두어야 선택지가 정직하게 제시된다.

## Must-Pass 결과

- [PASS] MP-1 REQ 번호 일관성: `REQ-TTG-001`(spec.md:83)부터 `REQ-TTG-016`(spec.md:154)까지 16개, 빈 번호·중복 없음. AC도 `AC-TTG-001`(acceptance.md:23)~`AC-TTG-016`(acceptance.md:179) 16개 연속. 판정 층: 요구사항 층(spec.md §3).
- [PASS] MP-2 GEARS 형식(요구사항 층에서 판정): Event `When`(001·003·004·005·008·011·015), State `While`(006·012·013), Where(007·009), 보편형(002·014), Unwanted `shall not`(010·016). 조건부 REQ(007·008·009·011·012·015)는 패턴 문장 안에 결정 조건을 둔 형태로, 결정 전 단계에서 허용 가능하다. Given-When-Then인 AC는 검증 층이므로 여기서 채점하지 않았다.
- [PASS] MP-3 프런트매터: 12개 필수 필드 모두 존재(spec.md:2-13). `version: "0.1.0"` 따옴표, `status: draft`, `priority: P2`, `phase: "v0.6.0 target"`(단계명 아님), `module` 경로형, `lifecycle: spec-anchored`, `tags` 쉼표 문자열. 금지 별칭 없음. `moai spec lint .moai/specs/SPEC-THEME-TAGS-001/spec.md` → `✓ No findings — all SPEC documents are valid`(이 감사에서 실행).
- [N/A] MP-4 언어 중립성: 이 프로젝트(Python 백엔드 + TS 프런트) 하나에 한정된 기능 SPEC이다.
- [PASS] MP-5 D7 교차 SPEC: 참조 SPEC 6개 모두 존재. 상태 — THEME-TABLE-FIX-001 `completed`, PRICE-BADGES-001 `completed`, THEME-DISPLAY-UNIFY-001 `completed`, NAVER-THEME-003 `Implemented`, CONSOLIDATED `Implemented`, NAVER-THEME-002 `Draft`. retired·superseded·archived 상태값이 없어 BLOCKING 없음. CONSOLIDATED가 003을 대체한다는 관계(CONSOLIDATED spec.md:9)가 본문에 없다(D17, 경미).
- [PASS] MP-6 D8 교차 플랫폼: 다섯 문서 모두 `syscall` 0건.
- [FAIL] MP-7 명확화 게이트: `grep -rn '\[NEEDS CLARIFICATION' plan.md research.md` → plan.md:15(Q1), :25(Q2), :35(Q3), :45(Q4), :55(Q5), :64(Q6) 여섯 건 열림. 그 밖에 research.md:53, :174가 걸리는데 표지가 아니라 "plan.md의 `[NEEDS CLARIFICATION: …]`"라는 본문 언급이다(D3). spec.md·acceptance.md·progress.md는 0건(rc=1). 여섯 건은 SPEC 결함이 아니라 설계된 정지점이다. 오케스트레이터가 사용자에게 물어 풀어야 하며, 점수가 높아도 자동으로 풀리지 않는다.

## 차원별 점수

| 차원 | 점수 | 구간 | 근거 |
|---|---|---|---|
| 명확성 | 0.80 | 0.75 | 대부분 한 가지로만 읽힌다(spec.md:84, :94, :102, :145). 해석이 갈리는 곳: Q1=(a)에서 "백엔드가 저장 결과를 돌려준다"(REQ-011·014)가 성립하지 않음(D4), Q4 순서 (ii)에 필요한 값이 저장 항목에 없음(D5), REQ-010 [HARD]와 "Q2=(a)면 허용" 예외 문구의 관계(D9), cursor 경계 경우(D19) |
| 완전성 | 0.85 | 0.75~1.0 사이 | HISTORY(spec.md:23), 배경·관측·Gaps(§1), 가정(§2), 요구사항(§3), 결정 대기(§4), 제약(§5), `### Out of Scope — …` H3 5개와 `-` 항목(spec.md:187-212) 모두 있음. 빠진 것: Q2=(a)·(c) 가지의 AC 기댓값(D13), 간격 잠금과 `async def` 라우트가 겹칠 때의 위험(D10) |
| 시험 가능성 | 0.70 | 0.50~0.75 사이 | `[대조]`·`[불변]`·`[관측]` 분류와 되돌림 절차(acceptance.md:11)는 좋다. 그러나 AC-013 명령은 올바른 구현에서도 실패할 수 있고(D2, 재현), 대조 4곳은 되돌렸을 때 RED가 난다는 보장이 없다(AC-008 가지별 D6, AC-013 (다) D7, AC-002 (4) D11, AC-006 (가) D12) |
| 추적성 | 0.95 | 1.0에 가까움 | §D 표(acceptance.md:260-277)에서 REQ 16개 모두 AC 1개 이상, AC 16개 모두 존재하는 REQ 또는 가정(A2·A3)을 가리킴. 마일스톤 표(plan.md:171-180)가 AC 16개를 빠짐없이 배정. 감점: plan.md §3.1이 자식 단위 시험을 AC-012·013에 연결(D14) |

조화평균 = 4 / (1/0.80 + 1/0.85 + 1/0.70 + 1/0.95) ≈ 0.82.

## 의뢰 항목별 확인

### 1. 테마 캐시 수동 갱신 설계(REQ-NT3-015/016)를 바꾸지 않는가

- 바꾸는 결정은 없다. REQ-TTG-010(spec.md:128-129)이 캐시 키·항목 모양·`CACHE_VERSION`·재조회 계기를 [HARD]로 묶는다. 코드와 대조했다: `ThemeAnalysis.tsx:19` `CACHE_VERSION = 'v2'`, `:21-23` 키 `theme-analysis-cache-${mode}`, `:25-29` 항목 모양, `:96-109` 캐시 우선 읽기, `:134` 쓰기, `:179-182` `handleRefresh`, `:218-237` 버튼. 백엔드에는 캐시가 없다(`git grep -n "theme-analysis-cache\|localStorage" -- backend` 0건).
- 바꿀 수 있는 선택지는 표시만 했다. Q1=(a) 중 캐시 항목 확장(plan.md:19 굵은 글씨 "REQ-TTG-010과 충돌"), Q2=(a)(plan.md:29, :130), Q6=(b)의 30초 안내 문구 충돌(plan.md:71). 셋 다 "작업자 추천"은 충돌하지 않는 쪽이다.
- 고칠 점 둘. (가) REQ-010은 조건 없는 [HARD]인데, plan.md:147·acceptance.md:184·:231에는 "Q2=(a)를 고르면 `ThemeAnalysis.tsx`를 허용한다"는 예외가 미리 들어 있다. 게다가 REQ-010 문장 자체는 Q2=(a)가 바꾸는 것(갱신 버튼의 부수 동작과 "약 30초" 안내)을 금지하지 않는다. 충돌의 실제 근거는 REQ-NT3-016이다(D9). (나) 공정 간격 잠금(REQ-006)과 `async def` 라우트(C7)가 겹치면, 태그 수집 중에 누른 테마 갱신은 30초보다 길어지고 그동안 서버 전체가 멈출 수 있다(추론, 미실측). 위험 표에 없다(D10).

### 2. 화면까지 잇는 요구사항마다 부모 컨테이너 렌더 시험이 있는가

| 요구사항 | AC | 컨테이너 렌더 여부 |
|---|---|---|
| REQ-012(표시) | AC-011, AC-012 | 예 — "결정된 화면의 컨테이너를 그린다(§A-4)"(acceptance.md:100, :109) |
| REQ-013(결측) | AC-013 | 예 — acceptance.md:115 |
| REQ-014(컨테이너가 넘긴 값) | AC-011 | 예 — 대조가 "컨테이너가 태그를 행에 넘기는 한 줄을 지우면 RED"(acceptance.md:104). 웨이브 3 결함의 형태와 같다 |
| REQ-015(갱신 버튼) | AC-014 | Q2=(b)만 예 — Q3 컨테이너의 버튼(acceptance.md:125). (a)·(c)는 기댓값 없음(D13) |
| REQ-011(제공) | AC-010 | 백엔드 라우트 시험. Q5=(b)면 응답 모델 `StageOverviewResponse.all_stocks: list[StageStock]`(schemas/stage.py:127)이 모르는 필드를 버리므로, 라우트 시험이 그 경로를 지나는 점은 맞다 |

화면별 컨테이너도 코드와 맞다: 종목 표 = `StockExplorer`(`StockExplorer.tsx:40-45` 조회, `:278-288` `StockTable`에 전달), 차트 셀 = `ChartGrid`(`:100-118` 조회, `:374` 운영 코드의 유일한 `<ChartCell`), 종목 상세 = `ChartCell.tsx:475`의 `AnalysisModal`. 고칠 점: §A-4의 "API 모듈만 대역"은 기존 선례와 맞지 않는다. `StockExplorer`의 조회는 `activeTab === 'stock-explorer'`일 때만 켜지고(`StockExplorer.tsx:44`), `TabContext` 기본값은 `'chart-grid'`다(`TabContext.tsx:30`). 그래서 선례 시험은 `TabContext`·`SelectionContext`도 대역으로 바꾼다(`StockExplorerPbgThresholds.test.tsx:14-24`)(D8). plan.md:119가 자식 단위 시험 `ThemeTags.test.tsx`를 AC-012·013에 연결한 것도 §A-4와 어긋난다(D14).

### 3. 변경 허용 목록에 CHANGELOG.md가 있고 plan.md 목록과 같은가

- `CHANGELOG.md`: plan.md:120, acceptance.md:205, 정규식 acceptance.md:241 모두 있음.
- plan.md §3.1(12행)과 acceptance.md §C.1을, §3.2(선택지별 13행)와 §C.2를 행 단위로 대조했다. 경로가 모두 같다. 금지 목록(plan.md §3.3 ↔ acceptance §C.3)도 같다.
- 추천안 묶음의 정규식(acceptance.md:241)을 기계적으로 시험했다(입력 목록은 세션 임시 폴더에만 둠). 허용돼야 할 19개 경로 중 걸러진 것 0개, 금지 경로 6개(`naver_theme/analyzer.py`, `MetricCell.tsx`, `ThemeAnalysis.tsx`, `client.ts`, Q6=(a)에서의 `naver_theme_v2/service.py`, 목록에 없는 훅 파일 예시) 중 통과한 것 0개.
- §C.4 명령 (3)을 이 워크트리에서 돌렸다. 출력 없음, rc=1.
- 남은 빈칸: Q5=(b)의 백엔드 시험 파일 이름이 없다(plan.md:137, §9에 Gap으로 정직하게 적힘). `tests/`에 `stage` 이름을 가진 파일은 `test_stage_classifier.py`, `test_rsr_m3_stage2_ratio_eval.py` 둘뿐이고 `stage_service` 시험 파일은 없다. Q5=(b)를 고르면 v0.2.0에서 새 파일 이름을 정해야 한다.

### 4. `[NEEDS CLARIFICATION]` 표지가 plan.md·research.md에만 있는가

있다. spec.md·acceptance.md·progress.md는 0건이다. 다만 research.md:53, :174의 본문 언급이 MP-7 grep에 걸려, plan.md 표지를 모두 풀어도 게이트가 계속 실패로 읽힌다(D3).

### 5. 코드 인용·프로브 증거의 정합성, 대조 AC의 되돌림 RED

코드 인용 전수 대조(HEAD `96fedf0`):

| # | 인용 | 대조 결과 |
|---|---|---|
| C1 | `crawler.py:107-122` `page=1`, cursor 인자 없음 | 일치 |
| C2 | `service.py:78-107` 상세 1회, `:80` `skip_details` | 일치 |
| C3·C4 | `parser.py:55-65`만 `hasNext`·`cursor`를 읽음 | 일치(grep 결과 :56·:58·:63·:65) |
| C5 | `config.py:17`·`:23`·`:24`·`:27` | 일치(0.7 / 50 / 10 / 30) |
| C6 | `_LAST_REQUEST_TIME` `:13`·`:25-26`·`:83-84`·`:136-137`, `Lock` 0건 | 일치 |
| C7 | `routers/themes.py:53-61`, `:74-78` `async def` | 일치 |
| C8 | V1 호출 `:4`·`:22`·`:43`, 프런트 `themes.ts:73`·`:81`, 시험 `:58`·`:72`·`ThemeAnalysis.test.tsx:62` | 일치 |
| C9 | `service.py:12-20` import만 | 일치 |
| C10 | `analyzer.py:62-80`(파일 80줄), `theme_count >= 2`, `service.py:131`, `ThemeAnalysis.tsx:197`·`:303-`·`:120-127` | 일치 |
| C11 | 위 1번 참조 | 일치 |
| C12 | `stock_meta` 2,537행, 6자리 TEXT, KOSPI 822 / KOSDAQ 1,715, `311690`, 테이블 둘 | 이 감사에서 `mode=ro`로 재실행, 출력 네 줄이 research.md:118-121과 바이트 단위로 같음 |
| C13 | `db_join.py:20` `mode=ro` | 일치 |
| C14 | `StockExplorer.tsx:11`·`:40-45`·`:278-288`·`:287`, `StockTable.tsx:6`·`:277-280` | 일치 |
| C15 | `StockExplorerPbgThresholds.test.tsx:1-4` | 일치 |
| C16 | `stockTableColumns.ts:10`, 시험 `:6-15` | 일치 |
| C17 | `ChartGrid.tsx:84`·`:100-118`·`:121-129`·`:374-382` | 일치 |
| C18 | `ChartCell.tsx:23`·`:61`·`:475`, `AnalysisModal.tsx` 811줄, `useAnalysis.ts:25` | 일치 |
| C19 | `routers/stage.py:14-25`, `schemas/stage.py:121`·`:127`·`:134` | 일치 |
| C20 | `routers/db.py:20-33`, `db_service.py:23`·`:26`·`:42` | 일치 |
| C21 | `client.ts:3-8`(타임아웃 없음), `:19-21` 모든 409 → "DB update already in progress" | 일치 |
| C22 | `.gitignore:267` `Output/`, `my_chart/config.py:36`, 워크트리에 `Output/` 없음 | 일치 |
| C23·C24 | `MetricCell.tsx:12` `'–'`, `quality.yaml:4` `"tdd"` | 일치 |

부수 확인: plan.md의 `ThemeAnalysis.tsx:234`·`:247`·`:291`(약 30초 안내 세 곳), AC-015의 `config.py:9-14`(헤더 값), §A-1의 `PY` 경로(`git rev-parse --git-common-dir` → 주 체크아웃 `.venv/bin/python`, 존재 확인) 모두 맞다. research.md §3.2는 저장소 픽스처 7개 중 4개만 적었지만 결론("hasNext=True인 상세 픽스처가 없다")은 7개 전부에서 성립한다(D21).

프로브 산술: 상세 호출 Σ⌈members/50⌉ = 265 + (50 초과 28개) + (100 초과 3개) = 296(최대 145라 150 초과 없음), 목록 6회를 더해 302. 302 × 0.9초 ≈ 272초(약 4.5분), 0.7초면 211초(3.5분), 1.5초면 453초(7.5분). 모두 research.md §2와 같다. 프로브 2의 "page=2도 같은 cursor `MTIzNzAw`"와 "cursor로 받은 쪽은 겹침 0, `sectorInfo` 없음"이 REQ-001·003과 §E 가장자리 경우의 근거로 정확히 쓰였다.

대조 AC의 되돌림 RED(lessons #9 기준):

| AC | 판단 |
|---|---|
| AC-001 | RED 관측 가능. 1쪽만 받게 하면 요청 수 3회·차집합 ∅ 단언이 깨진다 |
| AC-002 | (3)은 가능. (1)(4)는 Given이 "두 테마에 든 종목"의 한 테마를 목록 2쪽에 두라고 정하지 않아, 2쪽을 무시해도 (4)가 통과할 수 있다(D11) |
| AC-003 | 가능. 시험 쪽 호출 수 상한으로 무한 반복을 막고, 상한 값을 설정에서 읽게 한 점이 좋다 |
| AC-004 | 가능. 실패 테마의 순서와 관계없이 "오류 항목 2개" 단언이 깨진다 |
| AC-005 | 가능 |
| AC-006 | (나)는 가능. (가)는 두 가지 위험이 있다. 본문이 인정한 우연 통과에 더해, 같은 폴더의 `test_naver_theme_v2_service.py:112-117`이 `REQUEST_SLEEP_SECONDS`를 0으로 바꾸는 autouse 고정구를 쓴다. 새 시험이 이것을 베끼면 "간격 ≥ 상수"가 "≥ 0"이 되어 항상 통과한다(D12) |
| AC-008 | Q1=(b)에서만 가능. 되돌림이 "임시 이름 → 바꿔 끼우기"로만 정의되어 (a) 브라우저 저장소·(c) DB 테이블에서는 무엇을 되돌릴지 없다(D6) |
| AC-010·011·012·014 | 가능. AC-011은 웨이브 3 결함과 같은 형태를 되돌린다 |
| AC-013 | (다)의 RED 메커니즘이 코드와 맞지 않는다. `StockExplorer`가 쓰는 공용 `useQuery`는 조회 함수의 예외를 잡아 상태로 바꾸고(`DataLoadContext.tsx:333-345`) 2/4/8초 간격으로 다시 시도한다. "오류를 잡지 않게 되돌리면 화면 전체가 오류로 바뀐다"는 되돌림이 무엇인지 정해지지 않았다(D7) |

### 6. Tier M 상한

요구사항 16개, 인수 기준 16개. 상한 16·16(`spec-workflow.md` § SPEC Complexity Tier, 각각 따로 적용)을 넘지 않는다. 다만 둘 다 상한에 붙어 있어, v0.2.0에서 가지를 정리할 때 AC를 더할 여유가 없다(D20). 추천안 묶음의 파일 수는 운영 코드 9개(백엔드 5, 프런트 4)와 시험 8개, CHANGELOG 1개다. Tier M의 파일 수 안내(5~15)는 운영 코드 기준으로 맞는다.

### 7. spec.md·acceptance.md에서 조용히 내린 결정이 있는가

큰 결정은 없다. 저장 위치·갱신 시점·화면·개수·전달 경로·기존 스냅샷은 모두 열려 있고, 예시 값(AC-012의 "추천안이면 …", §C.4의 추천안 정규식)은 "추천안이면"이라고 밝혀 두었다. 작은 것 셋은 사용자에게 보이도록 올려야 한다(D16): REQ-012가 Q4와 무관하게 `+k`와 툴팁 내용(전체 목록 + 완료 시각)을 고정한 점(plan.md:53은 이것을 추천안의 일부로 제시), Out of Scope가 "정해진 시각의 자동 수집"을 Q2 선택지로 보여 주지 않고 빼 버린 점(spec.md:206), REQ-002의 저장 항목이 Q4 순서 (ii)를 미리 배제한 점(D5).

## 결함 목록

D1. MP7-GATE — plan.md:L15, :L25, :L35, :L45, :L55, :L64 — `[NEEDS CLARIFICATION]` 6건 미해결 — Severity: critical — Class: blocking (BLOCKING) — 구분: 사용자 결정 — Required fix: SPEC 수정이 아니라 오케스트레이터가 AskUserQuestion으로 Q1~Q6을 사용자에게 묻는다. 답을 받으면 manager-spec이 spec.md·acceptance.md를 v0.2.0으로 올려 REQ-007·008·009·011·012·015와 AC-007·008·009·010·011·012·014의 가지를 하나로 정리하고 표지를 결정 기록으로 바꾼다.

D2. AC013-GREP-LEAK — acceptance.md:L118-L120 — `git diff … -- frontend/src | grep -nE "^\+.*['\"](–|-|N/A)['\"]" | grep -v __tests__`의 마지막 필터는 diff 본문 줄을 거르는데, `+` 줄에는 파일 경로가 없다. 그래서 시험 파일의 추가 줄이 그대로 남는다. 이 감사에서 재현했다: `+++ b/frontend/src/components/common/__tests__/ThemeTags.test.tsx` 아래의 `+    expect(cell.textContent).toBe('–')` 줄이 필터를 통과해 출력되고 rc=0이다. 올바른 구현과 정상적인 시험이 이 AC를 실패시킨다 — Severity: major — Class: blocking (BLOCKING) — 구분: 작성자 수정 — Required fix: 경로 제외를 git 쪽으로 옮긴다. 예) `git diff "$BASE" HEAD -- frontend/src ':(exclude)frontend/src/**/__tests__/**' | grep -nE "^\+.*['\"](–|-|N/A)['\"]"`.

D3. MARKER-GATE-SELF-DEFEAT — plan.md:L96-L97, spec.md:L27, :L79, research.md:L53, :L174 — run 진입 확인 `grep -c "조건부: Q" spec.md`(기대 0)는 지금 8이고, 결정 뒤에도 HISTORY 0.1.0 행(:27)과 §3 머리말(:79)이 `[조건부: Qn]` 문자열을 담고 있어 0이 될 수 없다. `grep -c "NEEDS CLARIFICATION" plan.md`(기대 0)는 그 명령이 적힌 :97 자신을 센다. research.md의 두 본문 언급은 MP-7 grep을 계속 실패시킨다. M1 완료 증거(plan.md:174 "§2의 grep -c 두 줄이 0")가 기계적으로 달성 불가능하다 — Severity: major — Class: blocking (BLOCKING) — 구분: 작성자 수정 — Required fix: research.md 두 줄을 "plan.md의 결정 질문 Q1·Q6"으로 바꿔 쓴다. 확인 명령은 표지 모양만 잡도록 좁힌다. 예) `grep -cE '^#{4} REQ-.*\[조건부: Q' spec.md`, `grep -c '^### Q[0-9] \[NEEDS CLARIFICATION' plan.md`. HISTORY·머리말의 설명 문구는 그대로 둔다.

D4. Q1A-BRANCH-CONTRADICTION — spec.md:L136, :L145, :L102; plan.md:L19 — Q1=(a) 브라우저 저장소를 고르면 저장 결과는 브라우저에 있다. 그런데 REQ-011은 "백엔드가 저장된 연결을 돌려준다", REQ-014는 "컨테이너가 백엔드에서 받은 값"을 요구하고, REQ-005는 수집기(백엔드)에게 이전 결과 보존을 요구한다. 세 문장은 (a)에서 성립하지 않으며, Q5의 두 선택지도 백엔드 저장을 전제한다. plan.md Q1 (a) 비용 칸에 이 영향이 없다 — Severity: major — Class: optional (SHOULD-FIX) — 구분: 작성자 수정(사용자에게 묻기 전에) — Required fix: (a)를 남길 거면 REQ-011·014·005에 "Where Q1 is browser storage" 가지를 더하고 Q5와의 조합을 적는다. 아니면 plan.md Q1 (a) 비용 칸에 "REQ-005·011·014와 Q5를 다시 써야 한다"를 적어 사용자가 비용을 알고 고르게 한다.

D5. Q4-ORDER-II-UNSTORED — spec.md:L89, plan.md:L50 — REQ-002가 연결에 싣는 값은 종목 코드·테마 id·이름·`members`뿐이다. Q4 순서 (ii) "오늘 테마 등락률"에 필요한 수집 시각의 테마 등락률이 없다. (ii)를 고르면 저장 계약(REQ-002·008)부터 바뀌어야 하는데 REQ-002에 `[조건부: Q4]` 표시가 없다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: REQ-002에 "Where Q4 orders by theme change rate, each link shall also carry the theme's change rate at collection time"을 더하거나, plan.md Q4 (ii) 비용 칸에 "REQ-002 저장 항목 추가 필요"를 적는다.

D6. AC008-CONTRAST-FILE-ONLY — acceptance.md:L79 — 대조가 "임시 이름 → 바꿔 끼우기를 빼고 제자리 쓰기로 되돌리면 (나)가 RED"로만 정의되어 Q1=(b) 파일에만 맞는다. (a) `localStorage.setItem`은 한 번의 호출이라 "반쯤 쓴 결과"를 만들 되돌림이 정의되지 않고, (c)의 원자성은 트랜잭션이다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: 가지별 되돌림을 적는다. 예) (a) 연결 목록과 메타를 서로 다른 키에 나눠 쓰고 둘째 쓰기에서 예외, (c) 행마다 커밋.

D7. AC013-ERROR-CONTRAST — acceptance.md:L115-L121 — (다)의 대조 "오류를 잡지 않게 되돌리면 화면 전체가 오류로 바뀐다"는 코드와 맞지 않는다. 공용 `useQuery`가 조회 예외를 잡아 오류 상태로 바꾸고(`DataLoadContext.tsx:333-345`) 2/4/8초 백오프로 다시 시도한다(`:12`, `StockExplorer.tsx:44`). 되돌림이 무엇인지 정해지지 않아 RED 관측을 보장하지 못하고, 실제 백오프 때문에 시험이 느려지거나 시간이 끊길 수 있다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: 되돌림을 구체적으로 적는다. 예) "태그 조회 오류를 화면 수준 오류 분기로 합치면 표가 사라져 (다)의 '나머지 칸이 그려진다'가 RED". 아울러 태그 조회의 `retryDelays`를 시험에서 `[]`로 두거나 가짜 타이머를 쓰라고 적는다.

D8. AC011-WRAPPER — acceptance.md:L13, :L100 — "API 모듈만 대역으로 바꾼다"를 문자 그대로 따르면 `StockExplorer`의 조회가 켜지지 않는다. 조건이 `activeTab === 'stock-explorer'`(`StockExplorer.tsx:44`)이고 `TabContext` 기본값이 `'chart-grid'`(`TabContext.tsx:30`)다. 선례 시험은 `TabContext`·`SelectionContext`도 대역으로 바꾼다(`StockExplorerPbgThresholds.test.tsx:14-24`) — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: §A-4를 "API 모듈과 화면 진입에 필요한 컨텍스트(탭·선택)만 대역. 컨테이너 → 행 → 태그 배선과 행 컴포넌트의 prop은 대역 금지"로 바꾼다.

D9. REQ010-CARVEOUT — spec.md:L128-L131; plan.md:L147; acceptance.md:L184, :L231 — REQ-010은 조건 없는 [HARD]인데 세 곳이 "Q2=(a)면 `ThemeAnalysis.tsx` 허용"을 미리 적어 둔다. 또 REQ-010의 문장(키·항목 모양·`CACHE_VERSION`·재조회 계기)은 Q2=(a)가 바꾸는 것(갱신 버튼이 태그 수집까지 하는 부수 동작, "약 30초" 안내 `:234`·`:247`·`:291`)을 직접 금지하지 않는다. 충돌의 근거가 REQ-NT3-016인데 그것이 이 SPEC의 요구사항 문장에 없다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 + 오케스트레이터 결정 — Required fix: REQ-010에 "갱신 버튼의 동작과 안내 문구"를 넣어 충돌을 시험 가능하게 만든다. 그리고 plan.md Q2 (a) 행에 "고르려면 오케스트레이터가 REQ-TTG-010 [HARD]를 먼저 풀어야 한다"를 적는다. 예외 문구 세 곳은 그 조건을 가리키게 한다.

D10. LOCK-ASYNC-RISK — spec.md:L106-L109, plan.md:L163, :L211-L212 — 간격 잠금은 프로세스 전체에 걸린다(REQ-006). v2 스냅샷 라우트는 `async def` 안에서 동기 호출을 한다(`routers/themes.py:53-61`, C7). 태그 수집이 도는 동안 테마 탭 갱신을 누르면, 스냅샷의 요청 약 26회가 수집 요청과 번갈아 기다리게 되어 30초 안내보다 길어지고, 그 시간 내내 이벤트 루프가 막혀 다른 화면도 멈출 수 있다(코드를 읽은 추론, 미실측). R3·R4는 각각 간격과 새 수집의 응답 지연만 다룬다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: §7에 위험 R12로 적고 대응을 정한다. 예) 수집 중에는 테마 갱신 안내를 바꾸지 않되 지연을 progress.md 라이브 확인 항목에 넣는다, 또는 잠금 대기 상한을 둔다. REQ-007(호출 수·파라미터 무변경)이 시간은 다루지 않는다는 점도 함께 적는다.

D11. AC002-PAGE2 — acceptance.md:L32-L35 — 대조 "2쪽 목록을 무시하게 되돌리면 (1)(4)가 RED"는, 두 테마에 든 종목의 한 테마가 목록 2쪽에 있을 때만 (4)에서 성립한다. Given이 그 배치를 정하지 않았다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: Given에 "테마 3개 중 하나는 2쪽에 있고, 두 테마에 든 종목의 한 테마가 그것이다"를 적는다.

D12. AC006-ZERO-SLEEP — acceptance.md:L60-L63 — `test_naver_theme_v2_service.py:112-117`의 autouse 고정구가 `REQUEST_SLEEP_SECONDS`를 0으로 바꾼다. 새 시험 파일이 이것을 베끼면 (가)의 "간격 ≥ 상수"가 "≥ 0"이 되어 잠금을 되돌려도 통과한다(lessons #9의 항진명제 형태) — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: (가)에 "이 시험은 상수가 0보다 클 때만 판정한다(`assert config.REQUEST_SLEEP_SECONDS > 0`을 먼저 단언)"를 적는다.

D13. AC014-BRANCH-ORACLE — acceptance.md:L125-L128 — Given이 Q2=(b)만 정한다. (a)는 테마 탭(`ThemeAnalysis`)의 기존 버튼, (c)는 DB 업데이트 흐름인데, 두 가지의 화면·단언이 없다. 특히 (c)는 DB 업데이트의 409 경로(C21)를 그대로 쓰므로 "DB update already in progress가 어디에도 보이지 않는다"는 단언이 정상 동작과 부딪칠 수 있다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: 이전 SPEC의 처리처럼 "Q2=(a)·(c)를 고르면 v0.2.0에서 화면·단언을 먼저 확정한 뒤에만 run"을 plan.md Q2 아래와 AC-014에 적는다.

D14. PLAN-CHILD-TEST-MAP — plan.md:L119 — `ThemeTags.test.tsx`(자식 단위 시험)를 "AC-TTG-012·013"에 연결했다. §A-4는 자식 시험이 이 기준을 채우지 못한다고 정한다(acceptance.md:13). run 담당이 자식 시험으로 AC를 닫는 웨이브 3 형태의 빈틈이 생긴다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: 그 행을 "AC-012·013의 보조(판정은 컨테이너 시험)"로 바꾸고, Q3 행의 컨테이너 시험 파일에 AC-011·012·013을 명시한다.

D15. AC007-HERMETIC — acceptance.md:L67-L70 — 상세 대역 종목에 `marketValue`가 없으면 서비스가 `enrich_market_cap`으로 `DAILY_DB_PATH`를 연다(`service.py:118-126`, `db_join.py:20`). §A-5의 "운영 DB를 열지 않는다"와 어긋난다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: Given에 "모든 대역 종목은 `marketValue`를 가진다(또는 `enrich_market_cap`을 대역으로 바꾼다)"를 적는다.

D16. SILENT-NARROWING — spec.md:L139, :L206; plan.md:L53 — (가) REQ-012가 `+k`와 툴팁 내용(전체 목록 + 완료 시각)을 Q4와 무관하게 고정했는데, plan.md는 이것을 Q4 추천안의 일부로 제시한다. (나) "정해진 시각의 자동 수집"이 Q2 선택지로 나오지 않고 Out of Scope로 빠졌다. 카드는 "갱신 시점은 SPEC에서 정한다"였다 — Severity: minor — Class: optional (MINOR) — 구분: 사용자 결정 — Required fix: (가)는 Q4 표에 "고정: `+k`, 툴팁 내용"으로 따로 적거나 REQ-012를 Q4에 넘긴다. (나)는 Q2 표에 "(d) 정해진 시각 — 제외, 이유: 매너 정책·REQ-NT3-016 수동 갱신 원칙"을 한 줄로 넣어 사용자가 제외 사실을 보게 한다.

D17. SUPERSEDE-NOTE — spec.md:L16, :L73 (A6) — CONSOLIDATED가 003을 대체한다(CONSOLIDATED spec.md:9 `supersedes: [SPEC-NAVER-THEME-001, SPEC-NAVER-THEME-002, SPEC-NAVER-THEME-003]`). 상태값이 `Implemented`라 D7 BLOCKING은 아니지만 A6에 관계가 없다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: A6에 "REQ-NT3-015/016의 현재 정본은 CONSOLIDATED"를 한 줄 더한다.

D18. PORCELAIN-PREFIX — acceptance.md:L250 — 필터의 ` A`는 `git status --short`가 내지 않는 모양이다(추가는 `A `). 지금은 출력 없음(rc=1)으로 영향이 없다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: `^(.M|\?\?|M.|A.) ` 같은 두 글자 상태 패턴으로 바꾼다.

D19. CURSOR-EDGES — spec.md:L84, :L94, :L102; acceptance.md:L287 — `hasNext=True`인데 `cursor`가 없는 상세 응답(오류인지 정상 종료인지), 목록이 `LIST_MAX_PAGES`(config.py:24)에 닿았는데 `hasNext`가 아직 참인 경우(REQ-005의 "목록 전체를 못 읽음"에 드는지)가 정해지지 않았다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: §E 가장자리 경우에 두 줄을 더하고, 목록 상한 도달을 REQ-005의 실패로 명시한다.

D20. AC-CAP-HEADROOM — spec.md:L181, acceptance.md:L4 — REQ·AC 모두 Tier M 상한(16·16)에 붙어 있다. Q6=(b)·Q1=(c)는 기존 AC를 바꿔 쓰는 것으로 되어 있어 지금은 문제가 없지만, v0.2.0에서 AC를 하나라도 더하면 상한을 넘는다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: v0.2.0에서는 더하지 말고 바꿔 쓴다는 원칙을 plan.md M1에 한 줄 적는다.

D21. FIXTURE-LIST — research.md:L126-L131 — 저장소 픽스처는 7개인데 4개만 적었다(`detail_no_market_value.json`, `error_5xx_response.json`, `list_synthetic.json` 누락). 결론("hasNext=True인 상세 픽스처 없음")은 7개 전부에서 성립한다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: 세 줄을 더하거나 "상세 픽스처 3개 모두"라고 범위를 밝힌다.

D22. AC004-STATUS-SHAPE — acceptance.md:L48 — "수집 상태는 '완료(오류 2)'"가 문자열인지 구조(상태 + 오류 수)인지 정해지지 않았다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: "상태가 완료이고 오류 수가 2"처럼 필드로 적는다.

사용자 결정 항목: D1(Q1~Q6), D9의 후반(Q2=(a)를 허용할지는 오케스트레이터가 [HARD]를 풀지의 문제), D16. 나머지(D2~D8, D10~D15, D17~D22)는 작성자가 고칠 항목이다. D4·D5는 작성자가 고치되, 사용자에게 묻기 전에 고쳐야 선택지 비용이 정직하게 제시된다.

## 회귀 점검

1회차이므로 해당 없음.

## 권고

1. manager-spec(v0.1.1, 사용자에게 묻기 전에): 차단 결함 D2·D3을 고친다. 같은 개정에서 D4·D5(선택지 비용 보강)와 D9(REQ-010 문장과 Q2=(a)의 조건), D13(Q2 가지의 기댓값 확정 장치)을 처리한다. D6~D8, D10~D12, D14는 같은 개정에서 함께 고치면 좋다. D15~D22는 여유가 있으면 고친다.
2. 오케스트레이터: v0.1.1 뒤에 Q1~Q6을 AskUserQuestion으로 묻는다(D1). 질문할 때 D9(Q2=(a)는 [HARD] 해제가 먼저 필요함)와 D16(자동 수집 제외, `+k`·툴팁 고정)을 사용자에게 보여 준다.
3. 재감사(2회차)는 D1~D22의 델타만 본다. D2·D3이 고쳐지면 남는 엄격한 게이트 실패는 MP-7(D1)뿐이다. 현재 점수(0.82)는 Tier M 통과선 0.80을 넘지만, 시험 가능성(0.70)이 가장 낮으므로 D6·D7·D11·D12를 고치면 판정 여유가 생긴다. 이는 예상이며 재감사가 판정한다.

선택적 결함(optional)이 많다는 이유만으로 FAIL을 준 것은 아니다. FAIL의 근거는 MP-7과 D2·D3 세 가지뿐이다.

이 감사에서 한 일은 모두 읽기 전용이었다. 실행한 것은 SPEC 파일 읽기, 인용 줄 대조, `moai spec lint`, MP-7·D7·D8 grep, 참조 SPEC 상태 조회, 운영 일봉 DB `mode=ro` 조회 1회(C12 재현), §C.4 명령 (3), 허용 목록 정규식 시험, AC-013 grep 재현이다. 정규식 시험과 grep 재현의 입력은 세션 임시 폴더와 표준 입력에만 두었다. 코드 수정·커밋·서버·네트워크 호출은 없었다.

---

# SPEC 감사 보고서: SPEC-THEME-TAGS-001 — 2회차

Iteration: 2/3
대상: v0.1.1 (spec.md 221줄, plan.md 264줄, acceptance.md 324줄, research.md 183줄)
Verdict: FAIL (명확화 게이트 MP-7만 남음. 작성자가 고칠 차단 결함 0건)
Overall Score: 0.89 (1회차 0.82에서 상승, 점수 하락에 따른 STOP 신호 없음)

> 작성자 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 이번 회차는 1회차 결함 D1~D22의 델타와 그 수정이 만든 회귀만 본다.
> 네트워크 호출 0회. 코드·DB·캐시·다른 SPEC 파일에 쓰지 않았고 서버를 띄우지 않았다. pathspec 재현은 세션 임시 폴더의 일회용 git 저장소에서만 했다.

## 요약

작성자가 고칠 결함 21건(D2~D22)이 모두 반영됐다. 차단 결함이던 D2(AC 검사 명령이 시험 파일을 걸러내지 못함)는 git 경로 제외로 바뀌었고, 일회용 저장소에서 올바른 구현은 출력 없음(rc=1), 운영 소스에 `'–'`를 쓴 구현은 출력 1줄(rc=0)로 갈리는 것을 확인했다. D3(run 진입 확인이 0이 될 수 없음)도 표지 모양만 세는 명령으로 바뀌어, 지금 7과 6을 내고 표지만 지우면 0이 된다. 남은 FAIL 사유는 사용자 결정 Q1~Q6(MP-7)뿐이며, 이것은 설계된 정지점이다. 새로 찾은 것은 가장자리 경우 한 줄과 요구사항의 모순(N1)과 경미한 두 건(N2·N3)이고, 어느 것도 판정을 좌우하지 않는다.

## Must-Pass 결과 (2회차)

- [PASS] MP-1: `REQ-TTG-001`(spec.md:90)~`REQ-TTG-016`(spec.md:163) 16개 연속. `AC-TTG-001`(acceptance.md:24)~`AC-TTG-015`(acceptance.md:189) 15개 연속. 옛 번호 `AC-TTG-016`은 다섯 문서 어디에도 남지 않았다(grep 0건).
- [PASS] MP-2(요구사항 층): 16개 모두 GEARS 패턴. REQ-002·008의 `Where Q…` 하위 문장은 Where 패턴 그대로다(spec.md:98, :130-132).
- [PASS] MP-3: 12개 필드 유지, `version: "0.1.1"`(spec.md:4). `moai spec lint` → `✓ No findings — all SPEC documents are valid`.
- [N/A] MP-4: 단일 프로젝트 기능 SPEC.
- [PASS] MP-5: 참조 SPEC 상태 변화 없음(retired·superseded·archived 없음). CONSOLIDATED의 대체 관계가 A6에 들어갔다(spec.md:75).
- [PASS] MP-6: `syscall` 0건(SPEC 문서 5개).
- [FAIL] MP-7: `grep -rn '\[NEEDS CLARIFICATION' plan.md research.md` → 6건, 모두 plan.md 질문 제목(:17, :34, :45, :55, :67, :78). research.md의 본문 언급 2건은 사라졌다(0건). 예상된 명확화 게이트이며 작성자 결함이 아니다.

## 차원별 점수 (2회차)

| 차원 | 1회차 | 2회차 | 근거 |
|---|---|---|---|
| 명확성 | 0.80 | 0.85 | Q1=(a)의 영향(spec.md:174, plan.md:21·:25-30), Q4 (ii) 저장 항목(spec.md:98), REQ-010과 Q2=(a)의 관계(spec.md:138-140, plan.md:38)가 분명해졌다. 남은 흠: 빈 쪽 가장자리 경우와 REQ-001·003의 모순(N1), AC-008 (라) 판정 문장(N3) |
| 완전성 | 0.85 | 0.90 | 수집 상태 정의(spec.md:86), cursor 경계(spec.md:103, :111), R12(plan.md:237), Q2 (c)·(d)의 기댓값과 run 조건(acceptance.md:135-138) 추가 |
| 시험 가능성 | 0.70 | 0.85 | D2 재현으로 통과 확인, 가지별 되돌림(acceptance.md:83-86), (다) 되돌림 구체화(:122), 간격 0 방지 단언(:61), 2쪽 테마 배치(:33). 남은 것: AC-006 (가)의 우연 통과 가능성(본문이 인정, :64), 가지 일부의 기댓값이 v0.2.0으로 미뤄짐(:134, :137-138, 정당한 미룸) |
| 추적성 | 0.95 | 0.95 | §D 표(acceptance.md:271-288) 16 REQ 모두 AC 보유. 마일스톤 표(plan.md:188-197)가 AC 15개를 빠짐없이 배정. 보조 시험의 위치가 바로잡혔다(plan.md:133) |

조화평균 = 4 / (1/0.85 + 1/0.90 + 1/0.85 + 1/0.95) ≈ 0.89.

## 회귀 점검 — 1회차 결함

| 결함 | 상태 | 근거 |
|---|---|---|
| D1 MP7-GATE | 미해결(사용자 결정) | plan.md:17/34/45/55/67/78 |
| D2 AC013-GREP-LEAK | 해결 | 이제 AC-012. acceptance.md:119 `git diff "$BASE" HEAD -- frontend/src ':(exclude)*/__tests__/*'`. 일회용 저장소 재현: 시험 파일에만 `'–'` → rc=1, 운영 소스에 `'–'` → `+export const T = '–'` 출력 rc=0 (git 2.54.0) |
| D3 MARKER-GATE-SELF-DEFEAT | 해결 | plan.md:110-111. 현재 출력 7·6(문서에 적힌 기대값과 같음). 명령 줄 자신과 HISTORY는 세지 않는다. research.md 본문 언급 삭제(research.md:183 문장 재작성) |
| D4 Q1A-BRANCH-CONTRADICTION | 해결 | plan.md:21 비용 칸에 REQ-005·011·014 재작성과 Q5 무의미화, plan.md:25-30 Q1×Q5 표, spec.md:174, AC-009·010의 Q1=(a) 문장(acceptance.md:95, :104) |
| D5 Q4-ORDER-II-UNSTORED | 해결 | spec.md:95-98 REQ-002 `[조건부: Q4]` + `changeRate` 가지, AC-002 (6)(acceptance.md:35) |
| D6 AC008-CONTRAST-FILE-ONLY | 해결 | acceptance.md:83-86 가지별 되돌림 3개, §A-2에 "되돌림이 적히지 않은 가지는 run 금지"(:11) |
| D7 AC013-ERROR-CONTRAST | 해결 | 이제 AC-012. acceptance.md:122 되돌림 = 화면 수준 오류 분기로 합치기. :115 재시도 간격 처리. 인용 C26이 코드와 일치(`DataLoadContext.tsx:12` `RETRY_DELAYS_MS = [2000, 4000, 8000]`, `:232`, `StockExplorer.tsx:44`) |
| D8 AC011-WRAPPER | 해결 | acceptance.md:13 §A-4가 탭·선택 컨텍스트 대역을 허용하고 선례(`StockExplorerPbgThresholds.test.tsx:14-24`)를 인용. 코드와 일치 |
| D9 REQ010-CARVEOUT | 해결 | REQ-010이 갱신 버튼 동작·안내 문구를 포함(spec.md:138). 예외 문구가 "예외 없음"으로 바뀜(plan.md:144, :162; acceptance.md:224, :242). AC-015 (가)가 `ThemeAnalysis.tsx` 무변경을 기계적으로 묶는다(:195) |
| D10 LOCK-ASYNC-RISK | 해결 | REQ-006 확장(spec.md:116-118), plan.md §4-6(:179), R12(:237), AC-006 (다)와 되돌림 2종(acceptance.md:62-64), DoD 라이브 관측(:321) |
| D11 AC002-PAGE2 | 해결 | acceptance.md:33 테마 C를 2쪽에 두고 A·C 공유 종목 배치 |
| D12 AC006-ZERO-SLEEP | 해결 | acceptance.md:61 고정구 사용 금지 + `assert config.REQUEST_SLEEP_SECONDS > 0`. C27 일치(`test_naver_theme_v2_service.py:112-117`) |
| D13 AC014-BRANCH-ORACLE | 해결 | 이제 AC-013. acceptance.md:127-138 가지 (a)~(d)별 기댓값 또는 "v0.2.0 확정 전 run 금지" |
| D14 PLAN-CHILD-TEST-MAP | 해결 | plan.md:133 "보조. 판정은 Q3 행의 컨테이너 시험", Q3 행에 AC-010·011·012 판정 명시(:148-150) |
| D15 AC007-HERMETIC | 해결 | acceptance.md:68 모든 대역 종목 `marketValue` + `enrich_market_cap` 대역, §A-5(:14). C28 일치(`service.py:117-125`, import `:20`). 기본값 `top_n_themes=20`(`service.py:30`)이라 "정확히 20회"도 맞다 |
| D16 SILENT-NARROWING | 해결 | Q2 (d) 추가(plan.md:41), Q4에 생략 표기·툴팁 선택지(:62-63), REQ-012가 Q4로 넘김(spec.md:148), Out of Scope 재작성(spec.md:215). C25 재현: `git grep -nliE "apscheduler|BackgroundScheduler|schedule\.every|repeat_every" -- backend my_chart pyproject.toml` → rc=1 |
| D17 SUPERSEDE-NOTE | 해결 | spec.md:75 |
| D18 PORCELAIN-PREFIX | 해결 | acceptance.md:261 `^(.M|\?\?|M.|A.) `. 이 워크트리에서 실행 → 출력 없음 rc=1 |
| D19 CURSOR-EDGES | 해결 | REQ-003 cursor 없음·빈 cursor·되풀이(spec.md:103), REQ-005 목록 상한(:111), AC-003 (다)·AC-005 (다), §E(acceptance.md:299, :301). 단 새 모순 N1 참조 |
| D20 AC-CAP-HEADROOM | 해결 | plan.md:191, spec.md:81, :190. AC가 15개로 줄어 한 칸 여유 |
| D21 FIXTURE-LIST | 해결 | research.md:128-142 픽스처 7개 전부, 이 감사의 1회차 재현 출력과 같다 |
| D22 AC004-STATUS-SHAPE | 해결 | spec.md:86 §3.0, acceptance.md:18 §A-9, :49 `state == "done"`·`error_count == 2` |

1회차와 같은 결함이 그대로 남은 것은 D1(사용자 결정)뿐이라 정체 신호는 없다.

## 새로 찾은 것 (수정이 만든 회귀 포함)

N1. EMPTY-PAGE-EDGE — acceptance.md:L298 vs spec.md:L91, :L103, acceptance.md:L40-L42 — 가장자리 경우는 "`hasNext=True`인데 다음 쪽이 빈 배열이면 연결을 더하지 않고 멈춘다(오류 아님)"라고 적는다. 그러나 REQ-001은 `hasNext`가 거짓이 될 때까지 요청하라고 하고, REQ-003은 멈춤의 조건(cursor 없음·빈 cursor·되풀이·쪽 수 상한)마다 오류 항목을 남기라고 한다. 빈 쪽은 REQ-003의 조건에 없고, 그 빈 쪽에 cursor까지 없으면 AC-003 (다)는 "오류 항목 1개", 가장자리 경우는 "오류 아님"으로 서로 다른 결과를 요구한다. 1회차부터 있던 문장인데 v0.1.1에서 REQ-003이 cursor 없음을 오류로 명시하면서 모순이 드러났다. 시험하는 AC가 없다 — Severity: minor — Class: optional (SHOULD-FIX) — 구분: 작성자 수정 — Required fix: 둘 중 하나로 맞춘다. (가) REQ-003에 "a next-page response with no items" 조건을 넣고 오류 항목 여부를 정한다. (나) 가장자리 경우 문장을 "빈 쪽도 REQ-001·003대로 처리한다(빈 쪽은 연결을 더하지 않을 뿐 멈춤 조건이 아니다)"로 바꾼다. (나)가 요구사항을 늘리지 않는다.

N2. CACHE-KEY-OUTSIDE-FILE — acceptance.md:L195 — REQ-010은 "테마 재조회를 일으키는 것"과 캐시 키를 바꾸지 말라고 하지만, AC-015 (가)는 `ThemeAnalysis.tsx` 파일의 변경만 막는다. 다른 파일(예: Q3 컨테이너나 Q2 버튼)이 `theme-analysis-cache-*` 키를 지우거나 쓰는 변경은 걸리지 않는다. Q1=(a) 문장(acceptance.md:82)은 저장 키 이름만 본다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: AC-015에 한 줄을 더한다. 예) `git diff "$BASE" HEAD -- frontend/src ':(exclude)*/__tests__/*' | grep -n "theme-analysis-cache"` → 출력 없음.

N3. AC008-RA-WORDING — acceptance.md:L79-L81 — (라)의 판정은 "명령 출력이 없거나, 나온 `sqlite3.connect`가 모두 `mode=ro` URI"인데, 명령은 `INSERT|UPDATE|CREATE TABLE|DELETE FROM` 줄도 낸다. 그런 줄이 나왔을 때의 판정이 문장에 없다 — Severity: minor — Class: optional (MINOR) — 구분: 작성자 수정 — Required fix: "출력의 모든 줄이 `mode=ro` URI를 쓰는 `sqlite3.connect`이다(쓰기 SQL 줄은 0개)"로 바꾼다.

회귀 없음으로 확인한 것: AC 번호 당김에 따른 교차 참조(spec.md §4 표, plan.md Q1·Q4·Q5·M2~M7·§6·R5·R12, research.md §7)가 모두 새 번호를 가리킨다. 허용 목록(plan.md §3 ↔ acceptance.md §C)은 Q2 (a)·(d)를 "허용 없음"으로 바꾼 것까지 행 단위로 같다. Tier M 상한(REQ 16·AC 15)을 넘지 않는다.

## 결함 목록 (2회차 잔여)

D1. MP7-GATE — plan.md:L17, :L34, :L45, :L55, :L67, :L78 — Q1~Q6 미해결 — Severity: critical — Class: blocking (BLOCKING) — 구분: 사용자 결정 — Required fix: 오케스트레이터가 AskUserQuestion으로 묻고, manager-spec이 v0.2.0에서 가지를 하나로 정리한다. 질문할 때 Q2=(a)는 REQ-TTG-010 [HARD]·REQ-NT3-016을 먼저 풀어야 한다는 점(plan.md:38)을 함께 보인다.

N1. EMPTY-PAGE-EDGE — acceptance.md:L298 — SHOULD-FIX — 작성자 수정.

N2. CACHE-KEY-OUTSIDE-FILE — acceptance.md:L195 — MINOR — 작성자 수정.

N3. AC008-RA-WORDING — acceptance.md:L79-L81 — MINOR — 작성자 수정.

## 권고 (2회차)

1. 오케스트레이터: 작성자 쪽 차단 결함이 없으므로 지금 Q1~Q6을 사용자에게 물어도 된다. 선택지 비용은 plan.md §1에 정직하게 적혀 있다.
2. manager-spec(v0.2.0): 결정을 반영할 때 N1~N3을 함께 고친다. 요구사항·인수 기준을 더하지 않고 바꿔 쓴다는 원칙(plan.md:191)을 지킨다. N1은 (나)안이면 문장 하나다.
3. 3회차 재감사는 v0.2.0의 결정 반영 델타(조건부 가지 정리, §C 허용 목록 축소, 가지별 되돌림 확정)와 N1~N3만 본다. 그때 MP-7 grep과 plan.md:110-111 두 명령이 0이면 게이트가 풀린다.

이번 회차에서 실행한 것: SPEC 문서 네 개 전문 읽기, `moai spec lint`, MP-7·D7·D8 grep, 게이트 명령 두 줄, 옛 AC 번호 grep, C25 재현 grep, C26·C27·C28·§A-4 인용 줄 대조, §C.4 명령 (3), 일회용 저장소에서의 AC-012 pathspec 재현. 모두 읽기 전용이다.

---

# SPEC 감사 보고서: SPEC-THEME-TAGS-001 — 3회차

Iteration: 3/3 (마지막 회차)
Verdict: PASS
Overall Score: 0.91 (2회차 0.89에서 상승, 점수 하락에 따른 STOP 신호 없음. Tier M 통과선 0.80)
대상: v0.2.0 (spec.md·plan.md·acceptance.md·research.md·progress.md, 작업 트리 미커밋본), 코드 기준 HEAD `305fa9d`

> 작성자 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 교차 모델 감사는 하지 않았다(`.moai/config/`에 `audit_model` 설정 없음).
> 이번 회차는 3회 상한의 마지막이다. 판정과 관계없이 오케스트레이터가 사용자에게 다음 단계를 묻는다(통과 수용 / 범위 축소 / 연장).

## 요약

사용자 결정 Q1~Q6(2026-12-02, 모두 추천안)이 세 문서에 한 가지로 반영됐다. 조건부 표지와 명확화 표지가 모두 사라졌고 run 진입 점검 두 명령이 0을 출력한다. 고르지 않은 가지의 요구사항 문장·인수 기준 부분·허용 행이 함께 지워졌고, 지운 행은 plan.md §3.2에 따로 남았다. plan.md §3.1과 acceptance.md §C.1이 22행으로 같고 `CHANGELOG.md`를 포함한다. plan.md §6.1·§6.2가 인용한 줄 번호를 HEAD `305fa9d`의 코드와 대조했고 판정에 쓰이는 인용은 모두 맞았다. 2회차의 N1~N3은 모두 고쳐졌다. 남은 것은 경미한 선택 사항 3건뿐이다.

## Must-Pass 결과 (3회차)

- [PASS] MP-1 요구사항 번호: `grep -c "^#### REQ-TTG-" spec.md` → 16, 번호 REQ-TTG-001~016 빈틈·중복 없음(spec.md:92-166).
- [PASS] MP-2 GEARS 형식(요구사항 층에서 판정): 16개 모두 Ubiquitous / Event-driven(When) / State-driven(While) 꼴. 예: spec.md:93 "When a stock-theme collection runs, the collector shall …", spec.md:148 "While a stock shown … has stored links, the stock table shall …", spec.md:166 "The change shall not modify …". 인수 기준의 Given-When-Then은 검증 층이라 이 기준에서 보지 않았다.
- [PASS] MP-3 frontmatter: spec.md:1-17에 12개 필수 필드가 모두 있고 형이 맞다(`version: "0.2.0"` 따옴표 문자열, `created`/`updated` ISO 날짜, `priority: P2`, `lifecycle: spec-anchored`, `tags` 쉼표 문자열). 거부 별칭 없음. `moai spec lint` → "No findings".
- [N/A] MP-4 언어 중립: 이 프로젝트 전용 SPEC(파이썬 백엔드 + TS 프런트), 다언어 도구 SPEC 아님.
- [PASS] MP-5 D7: 참조 SPEC 상태 — SPEC-THEME-TABLE-FIX-001 completed, SPEC-PRICE-BADGES-001 completed, SPEC-THEME-DISPLAY-UNIFY-001 completed, SPEC-NAVER-THEME-002 Draft, SPEC-NAVER-THEME-003 Implemented. retired/superseded/archived 없음. CONSOLIDATED가 003을 대체한다는 관계는 plan.md:73에 적혀 있다. BLOCKING 없음.
- [PASS] MP-6 D8: `syscall` 0건.
- [PASS] MP-7 명확화 게이트: `grep -rn '\[NEEDS CLARIF' plan.md research.md` → rc=1(출력 없음). run 진입 점검 `grep -cE '^#{4} REQ-.*[[]조건부: Q' spec.md` → 0, `grep -cE '^### Q[0-9]+ [[]NEEDS CLARIF' plan.md` → 0. `조건부` 문자열은 spec.md HISTORY(:27, :29)·:82 설명과 plan.md:77·:80의 점검 설명·명령 줄에만 남았고 표지 모양은 없다. acceptance.md·research.md에는 0건.

## 차원별 점수 (3회차)

| 차원 | 2회차 | 3회차 | 근거 |
|---|---|---|---|
| 명확성 | 0.85 | 0.90 | 모든 요구사항이 한 가지로만 읽힌다(조건부 가지 제거, spec.md:82). 2회차 N1이 해소(spec.md:105 "종목이 없는 쪽은 … 멈춤 조건이 아니다", acceptance.md:288). 남은 흠: 수집이 `failed`로 끝났을 때 화면 거동이 요구사항·인수 기준에 없다(R1) |
| 완전성 | 0.90 | 0.90 | 필수 절·Out of Scope 5개 H3(spec.md:198-225) 모두 있음. 결정 기록이 날짜와 버린 안을 함께 남김(plan.md:9-61, spec.md:170-181). 감점: R1 |
| 시험 가능성 | 0.85 | 0.90 | 가지별 기댓값 미룸이 사라졌다. AC-010 대조가 구체적 줄 하나(plan.md:198 #5)를 지우는 것으로 고정되고, prop이 없으면 태그 자리를 그리지 않는다는 설계(plan.md:214)로 RED가 보장된다. N2(acceptance.md:178-179)·N3(:80) 반영. 남은 것: AC-006 (가) 우연 통과 가능성(본문이 인정, :64) |
| 추적성 | 0.95 | 0.95 | §D(acceptance.md:261-280) REQ 16개 모두 AC 보유, AC 15개 모두 실재 REQ 또는 가정을 가리킴. 마일스톤 표(plan.md:168-176)가 AC 15개를 빠짐없이 배정. §4 결정 표가 결정 → REQ → AC를 잇는다(spec.md:174-181) |

조화평균: 4 / (1/0.90 × 3 + 1/0.95) = 0.91.

## 의뢰 항목별 확인

| # | 확인 항목 | 결과 | 근거 |
|---|---|---|---|
| 1 | MP-7 통과, 표지 0, 진입 점검 0 | 통과 | 위 MP-7 |
| 2 | 고르지 않은 가지의 REQ·AC 부분·허용 행이 함께 지워짐 | 통과 | REQ에 `changeRate`·`localStorage`·stage 필드 문장 없음(spec.md:98, :143, :148). AC에 가지 문장 없음(acceptance.md:4). 허용 목록에 `themeTagsStorage`·`ChartCell`·`AnalysisModal`·`stockTableColumns`·`db_service`·`stage_service` 없음, 지운 행은 plan.md:117-130. `localStorage`는 spec.md:55(O5 관측)·research.md:90·:162(사실 기록)에만 남았고 요구사항이 아니다 |
| 3 | 결정이 날짜와 함께 plan.md에 기록 | 통과 | plan.md:11 "여섯 건 모두 2026-12-02 사용자가 정했다", Q별 "결정됨 (2026-12-02, 사용자 결정)"(plan.md:17, :24, :31, :38, :45, :52), 버린 안 각 항목 |
| 4 | plan.md §3 = acceptance.md §C, CHANGELOG 포함 | 통과 | 두 표의 경로 열을 추출해 `diff` → 같음(22행). 행 21 `CHANGELOG.md`(plan.md:114, acceptance.md:215). ALLOW 정규식 실측: 허용 경로 22개 모두 통과, 금지 경로 10개(service.py, ThemeAnalysis.tsx, MetricCell.tsx, ChartCell.tsx, stockTableColumns.ts, client.ts, db_service.py, themeTagsStorage.ts, 다른 SPEC 폴더, weekly.py) 모두 거부. §C.4 (2) 목록 = AC-015 (가) 목록 + t37 파일 2개. §C.4 (3) 이 워크트리 실행 → 출력 없음(rc=1) |
| 5 | 컨테이너 렌더 AC가 `StockExplorer`를 그리고 전달 줄 제거 대조가 있음 | 통과 | §A-4(acceptance.md:13) `StockExplorer`를 두 Provider로 감싸고 대역은 API 모듈·`TabContext`·`SelectionContext`만, `useThemeTags`·`ThemeTagsCollectBar`·`StockTable`·`ThemeTags` 대역 금지. AC-010 대조(acceptance.md:95) = `themeTags={themeTags}` 한 줄 삭제. 그 줄만 지워도 `themeTags` 변수는 수집 막대가 계속 쓰므로 타입 검사가 깨지지 않고, 표만 태그를 잃어 RED가 난다(plan.md:197-198, :214) |
| 6 | plan.md §6.1·§6.2 줄 번호가 HEAD `305fa9d`와 맞음 | 통과(경미한 어긋남 1, R2) | 파일 길이 292줄·396줄 일치. §6.1: `:15` import 끝 ✓, `:53` `selectedStocks` ✓, useQuery `:39-45`(주석 39, 호출 40-45) ✓, 45→53 간격 8줄 ✓, `:242` 도구 막대 `</div>`·`:244` 분포 막대 주석 ✓, `<StockTable` props `:279-287`·`:287` `pbgThresholds` ✓, 기존 prop 9개 ✓, `:19` `RETRY_DELAYS_MS` ✓, `:22-26` `stageMeta` ✓, `:46-48` ✓, `:197-205` ✓, `:207-242` ✓, `:245-254` ✓, `:257-271` ✓, `:277` ✓. §6.2: `:26` priceBadges import 끝 ✓, `:42` `pbgThresholds?` ✓, `:128` `pbgThresholds = null,` ✓, 이름 칸 `:277-280`·`:279` `stock-code` ✓, `<thead>` `:189-241` ✓, `:4` `COLLAPSE_ORDER` import ✓, `<tr title>` `:268` ✓. `global.css:2297-2298` `.stock-name`·`.stock-code` ✓. `tsconfig.test.json:8-15` include ✓. 훅 호출 자리(:53 뒤)가 이른 반환(:175) 앞이라 훅 규칙도 지킨다. research.md:5의 "96fedf0→305fa9d 사이 코드 변경 없음" 주장 재현: `git diff --name-only 96fedf0 305fa9d | grep -v '^.moai/'` → rc=1 |
| 7 | REQ-NT3-015/016, REQ-TTG-010 무변경 | 통과 | REQ-TTG-010 제목·본문을 HEAD(v0.1.1)와 `diff` → 같음(spec.md:135-136). `ThemeAnalysis.tsx`는 §C.3 금지(acceptance.md:228)와 AC-015 (가)(:177)에 묶여 있다. 다른 SPEC 폴더 수정 금지(spec.md:225, acceptance.md:236) |
| 8 | N1~N3 수정 | 통과 | 아래 회귀 점검 |
| 9 | Tier M 상한 | 통과 | REQ 16 / AC 15(`grep -c "^### AC-TTG-" acceptance.md` → 15), 상한 16·16(spec.md:192, plan.md:178). `AC-TTG-016`은 progress.md의 v0.1.0 이력 줄에만 있다 |

## 회귀 점검 — 이전 회차 결함

| 결함 | 상태 | 근거 |
|---|---|---|
| D1 MP7-GATE (사용자 결정) | 해결 | 위 MP-7. 진입 점검 두 명령 0 |
| D2~D22 (1회차 작성자 결함) | 해결 유지 | 2회차에 해결로 판정한 항목들이 가지 정리 뒤에도 남아 있다. 표본: D2 리터럴 검사(acceptance.md:110), D6·D13 가지별 대조는 가지가 하나로 줄어 단일 대조로 수렴(acceptance.md:81, :120), D12 간격 0 방지(:61), D15 밀폐(:68), D18 상태 필터(:250), D19 cursor 경계(spec.md:103, :111) |
| N1 EMPTY-PAGE-EDGE | 해결 | spec.md:105 근거 문장, acceptance.md:288 §E 첫 항목이 REQ-001·003으로 처리한다고 고쳐짐. AC-002 (6)(acceptance.md:33, :35)에 빈 쪽 시나리오와 대조(:36)가 새로 들어가 기계적으로 묶였다. §D REQ-003 행에도 반영(:265) |
| N2 CACHE-KEY-OUTSIDE-FILE | 해결 | AC-015 (나) `git diff "$BASE" HEAD -- frontend/src ':(exclude)*/__tests__/*' \| grep -n 'theme-analysis-cache'` 기대 출력 없음(acceptance.md:178-179, :183) |
| N3 AC008-RA-WORDING | 해결 | acceptance.md:80 "출력의 모든 줄이 `mode=ro` URI를 쓰는 `sqlite3.connect`이다(쓰기 SQL 줄은 0개)" |

새로 생긴 회귀: 없음. 버튼과 진행 표시를 새 파일로 분리하면서 허용 파일이 3개(`useThemeTags.ts`, `ThemeTagsCollectBar.tsx`, `global.css`) 늘었고, 세 곳(plan.md §3.1, acceptance.md §C.1, ALLOW 정규식)에 모두 같이 들어갔다.

## 결함 목록 (3회차 잔여)

R1. FAILED-STATE-UI — spec.md:161 (REQ-TTG-015), acceptance.md:115-120 (AC-TTG-013) — 수집이 `failed`로 끝났을 때 화면이 무엇을 보이는지(실패 사유 표시 여부, 진행 표시 해제, 상태 조회 중단)가 요구사항·인수 기준에 없다. AC-013은 `done`만 다루고, `failed`·`idle`에서 조회를 멈춘다는 말은 위험 R12(plan.md:234)와 §E(acceptance.md:294, `idle`만)에만 있다 — Severity: minor — Class: optional — [AUTHOR] — Required fix: AC-013에 (마) "상태 대역이 `failed`(사유 있음)를 돌려주면 진행 표시가 사라지고 버튼이 다시 활성이며 그 뒤 상태 조회 수가 늘지 않는다"를 더하거나, run이 판단하도록 둔다는 한 줄을 plan.md §9에 적는다.

R2. LINE-CITE-DRIFT — plan.md:202 — "건드리지 않는 것" 목록의 두 범위가 코드와 조금 어긋난다. `visibleRows`는 `StockExplorer.tsx:157`에서 정의되므로 `:163-171`이 아니라 `:157-171`, 이른 반환은 `:175-192`(닫는 중괄호가 192줄)다. 판정은 더하는 줄만 허용하는 재확인 명령(plan.md:203)이 맡으므로 결과에는 영향이 없다 — Severity: minor — Class: optional — [AUTHOR] — Required fix: 두 범위를 `:157-171`, `:175-192`로 고친다.

R3. STOCKTABLE-TEST-COUNT — plan.md:214 — "기존 `StockTable` 단위 시험 6개"는 `StockExplorer/__tests__` 안의 수다. `grep -rlE "<StockTable\b" frontend/src | grep __tests__` → 8개(`utils/__tests__/rsHeat.injected.test.tsx`, `common/__tests__/er2-screens.test.tsx` 포함). prop을 선택으로 두는 결론은 오히려 더 강해진다 — Severity: minor — Class: optional — [AUTHOR] — Required fix: "6개"를 "8개(다른 폴더 2개 포함)"로 고친다.

차단(blocking) 결함: 없음.

## 권고 (3회차)

통과. 근거: MP-1(16개 연속, spec.md:92-166), MP-2(16개 모두 GEARS, 예 spec.md:93·:148·:166), MP-3(12필드·lint 0), MP-5(retired/superseded 참조 없음), MP-6(`syscall` 0), MP-7(표지 0, 진입 점검 0·0)이 모두 실측으로 통과했고 종합 0.91이 Tier M 통과선 0.80을 넘는다. 잔여 R1~R3은 모두 선택 사항이라 판정을 바꾸지 않는다. R1은 run 착수 전에 한 줄로 메우는 편이 싸다(`[대조]`를 하나 더 쓰는 비용이 작고, 사용자가 실패를 화면에서 알아챌 수 있는지가 걸려 있다).

이번이 3회 상한의 마지막 회차이므로, 오케스트레이터는 판정과 함께 사용자에게 다음 단계를 묻는다. Implementation Kickoff Approval(plan→run 사람 승인)은 이 통과로 생략되지 않는다.

## 이번 회차에 실행한 명령 (모두 읽기 전용)

- `git log --oneline -5`, `git status --short`, `wc -l` (SPEC 파일·대상 코드 파일)
- `grep -rn '\[NEEDS CLARIF' plan.md research.md`, `grep -rn 조건부 …`, 진입 점검 두 명령, `moai spec lint spec.md`, `grep -n syscall …`
- `awk`로 `StockExplorer.tsx`·`StockTable.tsx`의 인용 줄 출력, `sed -n` `global.css:2295-2300`·`tsconfig.test.json:1-20`
- `diff <(git show HEAD:spec.md | grep -A1 "^#### REQ-TTG-010") <(grep -A1 … spec.md)`
- D7 루프(참조 SPEC의 `status:` 읽기), REQ·AC 번호 추출과 개수
- ALLOW 정규식에 허용 경로 22개·금지 경로 10개를 넣어 판정, §C.4 (3) 실행, plan §3.1과 acceptance §C.1 경로 열 `diff`
- `git diff --name-only 96fedf0 305fa9d | grep -v '^.moai/'`, `grep -rlE "<StockTable\b" frontend/src`
