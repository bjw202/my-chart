# SPEC Review Report: SPEC-PRICE-BADGES-001
Iteration: 1/3
Verdict: FAIL
Overall Score: 0.79 (Tier M 통과 기준 0.80)

> 작성자의 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 이 감사는 `spec.md`, `plan.md`, `acceptance.md`, `research.md`, `progress.md`와 현재 트리(`WT-price-badges`, HEAD `2e4e550`)만 근거로 한다. 감사 중 실행한 명령은 모두 읽기 전용이며, 이 파일 외에는 아무것도 쓰지 않았다.

## 요약

계획 자체는 탄탄하다. 코드 인용 15곳을 현재 트리에서 직접 대조했고 모두 맞았다. 저장과 요청 시 계산의 비교, 사용자 결정 질문 D1~D8, 변경 허용 목록의 `CHANGELOG.md`, 기존 Stage 값의 골든 비교 AC도 갖추었다. 다만 고쳐야 할 결함이 네 건 있다. 요구사항 두 개가 만료된 옛 표기를 쓴다. 미결정 값에 기대는 AC가 그 사실을 밝히지 않는다. "연장" 개수가 정의와 어긋난다. 실데이터 AC에는 실행할 수 있는 명령이 없다. 이 네 건을 고치면 다음 회차에서 통과할 수 있다. `[NEEDS CLARIFICATION]` 표시 8건은 의도한 결정 질문이므로 문서 결함이 아니다. 다만 구현 착수 승인 전에 사용자 답으로 닫아야 한다.

## Must-Pass Results

- [PASS] MP-1 REQ 번호 일관성: `spec.md:94-134`에 REQ-PBG-001~016이 빈 번호와 중복 없이 이어진다. `acceptance.md`의 `### AC-PBG-` 머리글은 16개로 001~016이다(직접 센 결과 16). Tier M 상한(REQ 16, AC 16) 안이다.
- [FAIL] MP-2 GEARS 형식 (요구사항 층에서 판정. Given/When/Then AC는 판정 대상에서 뺐다): 16개 중 14개는 GEARS 형식이다. 하지만 `spec.md:109` REQ-PBG-007(`If a component … cannot be computed …, then the system shall …`)과 `spec.md:132` REQ-PBG-015(`If the badge calculation raises …, then the system shall …`)는 옛 EARS의 `If…then` 형식이다. `[DEPRECATED]` 표시도 없다(`grep -c DEPRECATED spec.md` → 0). 하위 호환 기간은 2026-11-22에 끝났고 이 SPEC은 2026-12-02에 새로 만들어졌으므로 BLOCKING이다.
- [PASS] MP-3 YAML 머리말: `spec.md:2-13`에 필수 12개 필드가 모두 정식 이름으로 있다. `version: "0.1.0"`은 따옴표로 감쌌고 `status: draft`, `priority: P1`, `lifecycle: spec-anchored`다. `phase: "v0.6.0 target"`은 릴리스 목표로, 금지 값이 아니다. 거부되는 snake_case 별칭은 없다.
- [N/A] MP-4 언어 중립성: 이 저장소의 Python·TypeScript 코드에만 해당하는 SPEC이고 여러 언어의 도구를 다루지 않는다.
- [PASS] MP-5 D7 교차 SPEC 대조: 확인 명령을 실행했다. `SPEC-RS-REBALANCE-001`, `SPEC-SECTOR-AGGREGATION-001`, `SPEC-VALUE-LEADERS-001`은 모두 `status: completed`라서 BLOCKING이 아니다. `SPEC-THEME-TABLE-FIX-001`은 이 트리의 `.moai/specs/`에 없다. `WT-theme-table-fix` 브랜치에만 있으므로(`3fd6da4`) 권고(SHOULD) 수준이고, 본문(`plan.md:111`)이 그 사실을 이미 설명한다.
- [PASS] MP-6 D8 플랫폼 간 규율: SPEC 파일 5개 모두 `grep -c syscall` → 0이다.
- [FAIL — 결정 게이트, 의도된 상태] MP-7 미해결 결정 표시: `plan.md:127,135,142,157,163,168,173,178`(D1~D8)과 `research.md:115-118`에 `[NEEDS CLARIFICATION]`이 있다. 카드 지시대로 넣은 사용자 결정 질문이므로 manager-spec이 고칠 결함은 아니다. 다만 규칙상 점수와 상관없는 관문이다. 오케스트레이터가 `AskUserQuestion`으로 D1~D8을 닫기 전에는 구현 착수 승인으로 넘어갈 수 없다.

## 코디네이터 필수 점검 (R1~R4)

- **R1 (SMA30 기울기 저장과 요청 시 계산 비교)**: 대체로 충족하지만 보완이 필요하다. `plan.md:44-54` §D 표가 변경 파일, 운영 DB 위험, 되돌리기, 요청당 비용, 정확성을 비교한다. 저장안이 기존 적재에 주는 영향도 적었다. 필수 열이 빠지면 DROP 후 전체 재수집한다는 서술이며(`plan.md:49`), 실제 코드 `my_chart/db/weekly.py:78` `_REQUIRED_COLS`와 `:87-90` `DROP TABLE IF EXISTS stock_prices`로 확인했다. 픽스처 DDL 11개 파일 변경도 적었다(`plan.md:48`). 직접 센 결과도 11개다. 운영 DB에 쓰지 않는다는 원칙은 `plan.md:21`, `spec.md:166`, `research.md:3`(`mode=ro&immutable=1`)에 있다. 그러나 저장안의 **되돌리기 절차**는 "스키마·재수집 이력이 남는다"(`plan.md:50`)는 서술뿐이다. 수집 전 DB 백업, 실패 시 복원, 코드만 되돌렸을 때 남는 추가 열의 무해성 같은 구체 단계가 없다(→ D6).
- **R2 (사용자 결정 표시)**: 충족. D1(40주 유지와 30주 병기 대 기준 교체, `plan.md:127-133`), D3(세 성분 임계값 4안과 분포 근거, `plan.md:142-155`), D4(종목 표, 차트 셀, 둘 다, 섹터 패널까지, `plan.md:157-161`)가 모두 선택지, 맨 앞의 권장안, 근거를 갖춘다.
- **R3 (허용 목록의 CHANGELOG)**: 충족. 허용 목록 표(`acceptance.md:156`)와 범위 점검 정규식(`acceptance.md:167`의 `CHANGELOG\.md$`) 모두에 있다.
- **R4 (기존 Stage 값의 바이트 동일성)**: 충족하지만 실행 순서에 위험이 있다. AC-PBG-002(`acceptance.md:21-30`)가 변경 전 기준선과 바이트 단위로 비교하고, 건너뜀 0과 통과 1 이상을 판정 조건으로 걸었다. AC-PBG-016(라)는 실데이터 분포가 그대로인지 확인한다. 그런데 기준선을 캡처할 스크립트가 `2e4e550`에는 없고, 계획의 마일스톤 순서(M1 스키마 → M4 서비스 → M5 기준선)대로 하면 기준선이 변경 후 트리에서 캡처된다(→ D5).

## 코드 인용 대조 (직접 실행, 15곳)

| 인용 | 대조 결과 |
|------|-----------|
| `stage_classifier.py:18-29,32-45` | 맞음. 임계값 상수와 `StageResult` 필드(`sma50_proxy` = 주봉 SMA10, `sma200_proxy` = 주봉 SMA40) |
| `stage_classifier.py:182-223` | 맞음. `_load_stocks_for_classification`이 `Close, SMA10, SMA40, SMA40_Trend_4M`을 읽고 SMA30은 읽지 않음 |
| `my_chart/price.py:138,143` | 맞음. `SMA30` 롤링 30, `SMA40.pct_change(4*months)` |
| `my_chart/db/daily.py:233` | 맞음. `(Close-SMA50)/SMA50*100` |
| `my_chart/db/weekly.py:78` | 맞음. `_REQUIRED_COLS = {…"SMA30", "SMA40"}`, 주석 `:76-77`, DROP `:89-90` |
| `stage_service.py:320-321,340-342,365-366,317,362,43-45` | 모두 맞음. `sma50=SMA10`, `sma200=SMA40`, `chg_3m=_pct(...)` |
| `schemas/stage.py:38-70` | 맞음. 기울기와 이격 필드 없음 |
| `routers/stage.py:6-31` | 맞음. `WEEKLY_DB_PATH`·`DAILY_DB_PATH`를 모듈 속성으로 가져옴 |
| `chart_service.py:164,176` | 맞음. 두 쿼리 모두 `SMA30` 포함 |
| `weekly_grid.py:162,64-70` | 맞음. `anchor`는 일수 기준이고 `WeeklyGrid.dates/latest/history`가 있음 |
| `ChartCell.tsx:340-342` | 맞음. `stage-badge` |
| `ChartGrid.tsx:80-125` | 맞음. `stageMap`, `fetchStageOverview` 1회 |
| `StockTable.tsx:270-287`, `global.css:2301-2310` | 맞음 |
| `tests/test_consumer_dates.py:150-173` | 맞음. 실행 쿼리 허용 목록 상한 5 |
| `tests/test_response_contract.py:333` | 맞음. `/api/stage/overview` 최상위 키 4개 |

사소한 부정확 하나: `spec.md:46`은 `FromSMA50`이 "테스트 픽스처와 계획 문서 한 곳 외"에는 나오지 않는다고 썼다. 실제로는 문서 7곳 이상에 나온다(`SPEC-SMA5-FILTER-001/*`, `.moai/project/tech.md`, `stock-rl-plan/…` 등). 다만 "비테스트 실행 코드 중 읽는 곳은 없다"는 핵심 주장은 맞다(`daily.py`의 기록 경로만 있음) → D13.

## Category Scores (0.0-1.0, rubric-anchored)

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.75 | 0.75 | "연장" 개수의 정의 불일치(`plan.md:180`, `acceptance.md:146` 대 `spec.md:118`). AC-PBG-001의 기울기 출처가 모호함(`acceptance.md:15-17`). 나머지 REQ는 해석이 하나로 정해짐 |
| Completeness | 0.75 | 0.75 | 필수 절은 모두 있음(HISTORY `spec.md:23`, 문제 `:31`, 범위 `:88`, 제외 항목 H3 4개 `:159-176`). 결정 영향표에 D7·D8이 빠짐(`spec.md:78-86`). 저장안 되돌리기 절차 없음(`plan.md:50`) |
| Testability | 0.75 | 0.75 | AC 15개에는 실행 명령이 있음. AC-PBG-016과 AC-PBG-005의 실데이터 부분에는 실행 명령이 없음(`acceptance.md:146`, `:54`). 기준선 캡처 순서 위험(`acceptance.md:26`, `plan.md:84-87`) |
| Traceability | 0.90 | 0.75~1.0 사이 | REQ 16개가 모두 AC에 연결되고(`spec.md:138-155`) 모든 AC가 있는 REQ를 가리킴. 다만 REQ-PBG-015의 부속 조항(일괄 조회 횟수 제한, `spec.md:133`)을 검증하는 AC가 없음 |

산술 평균 0.79는 Tier M 통과 기준 0.80에 못 미친다. 판정은 점수와 별개로 MP-2 실패 때문에 이미 FAIL이다.

## Defects Found (structured defect-list)

D1. MP2-IF-THEN — `spec.md:109`, `spec.md:132` — REQ-PBG-007과 REQ-PBG-015가 만료된 옛 EARS `If…then` 형식이고 `[DEPRECATED]` 표시도 없다(하위 호환 기간은 2026-11-22에 끝났고 이 SPEC은 2026-12-02 작성). — Severity: BLOCKING — Class: blocking — Required fix: 두 REQ를 GEARS 사건 형식으로 바꾼다. 예: "When a component needed for a stock cannot be computed (…), the system shall return that component as a missing value with a reason code." 금지 조항은 별도 문장 "The system shall not fill zero, flat, or any default for a missing component."로 둔다. REQ-PBG-015는 "When the badge calculation raises an exception or its data source is unavailable, the system shall log the cause, …"로 바꾼다. REQ 번호는 유지한다.

D2. UNDECLARED-DECISION-DEPENDENCY — `spec.md:78-86`, `acceptance.md:9`, `acceptance.md:48-55`, `:57-63`, `:65-71`, `:73-80`, `:90-96`, `:108-122` — 미결정 값에 기대는 AC가 그 사실을 밝히지 않는다. 결정 영향표 §2.2에는 D7(FromSMA50 기준일)과 D8(단계 집계) 행이 없다. `acceptance.md:9`의 공통 가정 문장은 D3 수치만 말한다. 그 결과 다음 AC가 의존 결정을 표시하지 않는다: AC-PBG-008(D7, 같은 날짜 행), AC-PBG-010(D8 2단 집계, D3 수치), AC-PBG-012·013(D4 표시 면), AC-PBG-005·007(라)(D2 요청 시 계산), AC-PBG-006(D1 병기). AC-PBG-004만 "(D6 권장)"을 적었다. — Severity: BLOCKING (코디네이터 필수 점검) — Class: blocking — Required fix: (a) `spec.md` §2.2 표에 "D7 → REQ-PBG-008, AC-PBG-008"과 "D8 → REQ-PBG-011, AC-PBG-010·016" 행을 더한다. D3 행은 "AC-PBG-010 경계값, AC-PBG-011 프로브 리터럴, AC-PBG-016 관측값"으로 넓힌다. (b) 해당 AC마다 머리글 아래에 "의존 결정: Dn(권장안 가정)" 한 줄을 넣는다. (c) `acceptance.md:9`을 "D1~D8 권장안을 가정한다. 결정별 영향 AC는 spec.md §2.2"로 고친다.

D3. EXTENDED-COUNT-MISMATCH — `plan.md:180`, `acceptance.md:146`, `research.md:84` — REQ-PBG-011(`spec.md:118`)은 연장(extended)을 "정확히 1개 성분 도달"로 정의한다. 그런데 D8 권장안의 "138 / 48개"와 AC-PBG-016의 "연장 138, 과열 48"은 138(하나 이상)을 연장 수로 쓴다. 정의대로라면 연장은 138 − 48 = 90개이고, Stage 2 안에서는 94 − 41 = 53개다. 이 숫자로는 AC-PBG-016(나)의 불변식 `연장+과열+없음+결측 = 총수`를 맞출 수 없고(48개 이중 집계), 사용자 결정 D8에 잘못된 근거가 제시된다. — Severity: BLOCKING — Class: blocking — Required fix: `plan.md:180`을 "연장(정확히 1개) 90 · 과열(2개 이상) 48"로 고친다. `acceptance.md:146` 관측값도 "연장 90, 과열 48(하나 이상 138)"로 고친다. `research.md:84`의 라벨 "연장(30/15/50 중 1개+)"은 "하나 이상(1개+)"으로 바꾸고, 정의상 연장과 다르다는 주석을 단다.

D4. AC016-NO-RUNNABLE-COMMAND — `acceptance.md:141-147`, `acceptance.md:54`, `research.md:3` — AC-PBG-016의 검증은 "research.md §4~§5의 읽기 전용 스크립트 형태를 run 단계가 재현"이라는 서술뿐이다. 그 스크립트(`dist*.py`)는 세션 스크래치 디렉터리에 있고 산출물이 아니라고 스스로 밝혔다. 실행할 명령이 없다. AC-PBG-005의 실데이터 부분도 같다. — Severity: BLOCKING (코디네이터 필수 점검: 모든 AC에 실행 가능한 검증 명령) — Class: blocking — Required fix: 허용 목록 안의 경로(예: `scripts/spec_checks/check_price_badges_live.py`, 허용 목록과 범위 정규식에 추가)에 읽기 전용 점검 스크립트를 두기로 명시한다. 검증 줄에 실제 명령을 적는다. 예: `.venv/bin/python scripts/spec_checks/check_price_badges_live.py --weekly /Users/…/Output/stock_data_weekly.db --daily /Users/…/Output/stock_data_daily.db`(`file:…?mode=ro` 접속). 판정 조건 (가)~(라)와 AC-PBG-005의 최대 |diff| = 0을 그 출력 줄로 정의한다.

D5. BASELINE-CAPTURE-ORDER — `acceptance.md:21-30`, `plan.md:5`, `plan.md:84-87` — AC-PBG-002는 변경 전 트리(`2e4e550`)에서 기준선을 캡처하라고 요구한다. 그러나 캡처 스크립트는 `2e4e550`에 없는 새 파일이다(`ls scripts/spec_checks/` → `capture_value_leaders_baseline.py`, `as_of_none_scan.sh`만 있음). 마일스톤은 "결정 가능성 순"으로만 놓였고(`plan.md:5`) M5가 M1·M4 뒤에 있어, 그대로 따르면 기준선이 자기 자신과 비교된다. "같은 픽스처"가 어떤 픽스처인지도 정해져 있지 않다. — Severity: SHOULD-FIX — Class: blocking (R4의 실효성에 직접 영향) — Required fix: `plan.md` §E에 "실행 순서: M5 기준선 스크립트 작성과 캡처를 맨 먼저 하고, `stage_service.py`·`schemas/stage.py` 수정 전에 끝낸다"를 명시한다. 캡처 시점의 HEAD SHA와 대상 파일 무수정 확인 명령(`git diff --quiet 2e4e550 -- backend/services/stage_service.py backend/schemas/stage.py`)을 AC-PBG-002 판정에 넣는다. 사용할 픽스처(SMA30 열 포함 여부, 종목 구성)도 정의한다.

D6. R1-ROLLBACK-B — `plan.md:50` — 저장안(B)의 되돌리기 칸이 영향 서술뿐이고 절차가 없다. — Severity: SHOULD-FIX — Class: blocking (코디네이터 R1의 "how to roll back") — Required fix: B의 되돌리기 절차를 적는다. 예: (1) 재수집 전 `Output/stock_data_weekly.db`를 파일 단위로 백업한다. (2) 실패하거나 되돌릴 때는 백업 파일로 교체한다. (3) 코드만 되돌릴 때는 `_REQUIRED_COLS`에서 새 열을 빼면 DB에 남은 추가 열이 `issubset` 검사를 통과하므로 DROP이 다시 일어나지 않는다는 점(사실 여부는 run 단계 확인 대상)을 적는다. (4) 기존 테스트 영향: 필수 열이 바뀌면 SMA30·새 열이 없는 픽스처 11개로 `_ensure_stock_prices_table`을 거치는 테스트가 테이블을 DROP하게 된다.

D7. AC001-SLOPE-SOURCE — `acceptance.md:15-17` — Given에 "16주 전 SMA40 80"을 주고 기울기를 `(100-80)/80`으로 기대한다. 그런데 분류기는 막대에서 다시 계산하지 않고 저장 열 `SMA40_Trend_4M`을 읽는다(`stage_classifier.py:193,210`). 픽스처가 저장 열을 0.25로 두지 않으면 "분류기가 쓴 값"과 다른 값으로도 통과할 수 있다. — Severity: SHOULD-FIX — Class: blocking (REQ-PBG-001의 "분류기가 실제로 쓴 값" 조건) — Required fix: Given을 "주봉 행의 `SMA40_Trend_4M = 0.25`"로 바꾸고, Then을 "근거 기울기 25.0(%) = 저장 열 × 100"으로 고친다. 대조 단언은 저장 열 값을 바꾸면 근거 값도 따라 바뀌는지로 정한다.

D8. SCOPE-REGEX-CONDITIONAL — `acceptance.md:160` 대 `acceptance.md:167` — 허용 목록 표에는 조건부 파일 `tests/test_consumer_dates.py`가 있지만 범위 점검 정규식에는 없다. 리더가 허용 목록 갱신을 승인한 정당한 경우에도 범위 점검이 실패한다. — Severity: MINOR — Class: optional — Required fix: 정규식에 `|tests/test_consumer_dates\.py$`를 더하고, "리더 승인 기록이 progress.md에 있을 때만 허용"이라는 판정 문구를 단다.

D9. REQ015-QUERY-BOUND-UNTESTED — `spec.md:133` — "주봉 2회, 일봉 1회 날짜 단위 일괄 조회, 종목별 조회 금지"라는 규범 문장을 검증하는 AC가 없다. — Severity: MINOR — Class: optional — Required fix: AC-PBG-014나 새 AC 없이 AC-PBG-007의 API 테스트에 "연결 객체를 감싸 `execute` 호출 수가 종목 수와 무관한 상수(≤3)"라는 단언을 더하거나, 조항을 정보성 문장으로 낮춘다.

D10. OVERLAP-T14-T15-FILESET — `plan.md:105-114` — 겹침 절은 있고 결론도 맞다. 감사 중 `WT-theme-table-fix`의 `research.md`를 읽어 보니 t14·t15가 건드릴 파일은 `backend/services/naver_theme_v2/{parser,service,crawler}.py`, `backend/services/naver_theme/*`, `backend/routers/themes.py`, `frontend/src/api/themes.ts`, `ThemeRankingTable.tsx`, `ThemeAnalysis.tsx`였고, 이 SPEC의 허용 목록과 겹치는 파일은 없다. 다만 본문은 상대 카드의 파일 목록을 적지 않고 "우리 파일명이 그 문서에 0건"이라는 간접 근거만 쓴다. — Severity: MINOR — Class: optional — Required fix: §F2 t14·t15 행에 위 파일 목록과 "교집합 0"을 적는다. 공유 컴포넌트 `MetricCell`은 이 SPEC이 수정하지 않는다는 점도 덧붙인다.

D11. AC016-EXACT-VS-RANGE — `acceptance.md:145` 대 `:146` — (가)는 안랩 81.78을 정확값으로 요구하는데, 다음 줄은 DB가 갱신되면 "일치가 아닌 범위·불변식으로 판정"한다고 한다. — Severity: MINOR — Class: optional — Required fix: (가)를 "저장값과 최근 50개 일봉 종가 재계산이 소수 둘째 자리까지 같다"는 불변식으로 바꾸고, 81.78은 2026-12-01 참고값으로 표시한다.

D12. AC011-PROBE-WEAK — `acceptance.md:105` — 프로브 정규식 `(>=|>)\s*(30|15|50)\b`은 `const OVERHEAT = 30` 같은 상수 정의를 잡지 못한다. — Severity: MINOR — Class: optional — Required fix: `grep -rnE "\b(30|15|50)(\.0)?\b"`로 넓혀 해당 세 파일에서 판정 용도의 등장을 모두 나열하고 사람이 0건인지 확인하거나, 대조 단언(메타 변경 시 렌더 변화)을 1차 판정 근거로 삼는다.

D13. FROMSMA50-DOC-COUNT — `spec.md:46`, `research.md:19` — "계획 문서 한 곳"은 실제보다 적게 센 것이다. — Severity: MINOR — Class: optional — Required fix: "비테스트 실행 코드 중 읽는 곳 없음(문서·과거 SPEC 언급 제외)"으로 고친다.

D14. FRONTMATTER-OPTIONAL — `spec.md:14,16` — `issue_number: 0`은 스키마상 추적하지 않으면 생략하라는 필드다. `related_specs`는 선택 필드 표에 없다(`depends_on`이 정식). — Severity: MINOR — Class: optional — Required fix: `issue_number`를 지우거나 실제 번호를 넣는다. 의존이 아닌 참조라면 `related_specs`는 그대로 두어도 무방하다.

## Regression Check (Iteration 2+ only)

해당 없음(1회차).

## Recommendation

manager-spec에게 다음을 순서대로 고치도록 요청한다.

1. D1: `spec.md:109`, `:132`의 두 REQ를 `When …, the system shall …` 형식으로 바꾸고, 금지 조항은 `shall not` 문장으로 따로 둔다.
2. D2: `spec.md` §2.2에 D7·D8 행을 추가하고, 미결정에 기대는 AC마다 "의존 결정: Dn" 줄을 넣는다. `acceptance.md:9`도 D1~D8 전체를 가리키도록 고친다.
3. D3: `plan.md:180`, `acceptance.md:146`, `research.md:84`의 연장 수를 정의에 맞게 90(Stage 2 안에서 53)으로 고친다.
4. D4: AC-PBG-016과 AC-PBG-005의 실데이터 검증용 읽기 전용 스크립트 경로와 실행 명령을 정하고, 허용 목록과 범위 정규식에 그 스크립트를 넣는다.
5. D5·D6·D7: 기준선 캡처를 맨 먼저 하도록 실행 순서를 명시하고 픽스처를 정의한다. 저장안의 되돌리기 절차를 적는다. AC-PBG-001의 기울기 출처를 저장 열로 고정한다.
6. D8~D14는 선택 사항이다. 오케스트레이터 판단에 맡긴다.

MP-7 결정 관문은 SPEC 수정으로 닫히지 않는다. 문서 수정이 끝나 재감사를 통과하면, 오케스트레이터가 D1~D8을 `AskUserQuestion`으로 사용자에게 묻고, 답을 반영해 manager-spec이 `[NEEDS CLARIFICATION]` 표시를 닫은 뒤에만 구현 착수 승인으로 넘어간다. 결정이 권장안과 다르면 D2에서 보강할 §2.2 표를 따라 해당 REQ와 AC를 함께 고친다.

## 미검증 (Gaps)

- 이 감사는 테스트, 린트, 타입 검사를 실행하지 않았다. 계획 단계이며 코드 변경이 없다.
- 운영 DB를 다시 측정하지 않았다. research.md의 분포 수치는 문서 안에서 맞는지만 확인했다(교차표 합 2,515, Stage별 합, 142 + 4 = 147, 18 + 4 = 22를 손으로 검산해 일치).
- 프로젝트 설정에 `audit_model`이 없어 codex·GLM 교차 감사는 호출하지 않았다(Claude 단독 감사).
- 저장안에서 `_REQUIRED_COLS`를 되돌릴 때 DROP이 다시 일어나지 않는다는 추론(D6)은 코드를 읽고 한 추론이며 실행으로 확인하지 않았다.

---

# SPEC Review Report: SPEC-PRICE-BADGES-001 — Iteration 2
Iteration: 2/3
Verdict: FAIL — 결정 관문(MP-7)만 남음. 문서 수정은 더 필요 없다.
Overall Score: 0.94 (Tier M 통과 기준 0.80, 1회차 0.79에서 상승. 점수 하락이 아니므로 STOP 신호 없음)

> 작성자의 수정 요약은 근거로 쓰지 않았다. 이 회차도 M1 맥락 격리 원칙에 따라 다섯 파일을 다시 처음부터 읽고, 1회차 결함 D1~D14의 해소 여부를 파일:행으로 대조했다. 수정이 새로 들여온 사실 주장(동결 픽스처, `.venv` 부재, 운영 DB 경로, 문서 개수)은 트리에서 직접 확인했다.

## 요약

1회차의 저작 결함 14건 가운데 14건이 해소되었다. 차단(BLOCKING) 결함 4건과 권고 결함 3건은 모두 정확히 고쳐졌고, 고친 자리에서 새로 생긴 회귀도 없다. "연장 90 · 과열 48 · 해당 없음 2,393 · 결측 6 = 2,537"은 세 문서에서 같은 값으로 맞고, 범위 점검 정규식은 허용 파일 20개를 모두 통과시키고 금지 파일 5개를 모두 잡는다(직접 실행). 남은 것은 사소한 표기 4건(선택 사항)과, 카드 지시로 일부러 남긴 사용자 결정 표시 D1~D8이다. 판정이 FAIL인 이유는 이 결정 표시(MP-7) 하나뿐이다. 이것은 manager-spec이 문서를 고쳐서 닫을 수 있는 결함이 아니고, 오케스트레이터가 사용자에게 D1~D8을 물어 답을 받아야 닫힌다.

## Must-Pass Results (2회차)

- [PASS] MP-1 REQ 번호 일관성: `spec.md:96-138`에 REQ-PBG-001~016이 빈 번호 없이 있고, `acceptance.md`의 AC 머리글은 001~016으로 16개다. 상한(16/16) 안이다.
- [PASS] MP-2 GEARS 형식 (요구사항 층에서 판정): `If…then` 형식의 REQ가 0건이다(`grep -nE "REQ-PBG-[0-9]+\*\* — If "` → 일치 없음). REQ-PBG-007은 `spec.md:111` "When a component … cannot be computed …, the system shall return …"와 `:112` "The system shall not fill zero, flat, equal, or any other default …"로 바뀌었다. REQ-PBG-015는 `spec.md:135` "When the badge calculation raises …, the system shall …"와 `:136`·`:137`의 `shall`/`shall not` 문장으로 바뀌었다. 16개 모두 Ubiquitous 또는 Event-driven 형식이다.
- [PASS] MP-3 머리말: `spec.md:2-13`의 필수 12개 필드가 그대로 있다. `issue_number`는 지워졌다(`spec.md:14`는 이제 `tier: M`).
- [N/A] MP-4 언어 중립성: 이 저장소 전용 SPEC이다.
- [PASS] MP-5 D7 교차 SPEC 대조: 참조 SPEC 목록이 1회차와 같다. 완료 상태 3건, 다른 브랜치에만 있는 1건(SHOULD, 설명됨)이다.
- [PASS] MP-6 D8: `syscall` 등장이 0건이다.
- [FAIL — 결정 관문, 의도된 상태] MP-7: `plan.md:146,154,161,176,182,187,192,197`(D1~D8)과 `research.md:119-122`에 `[NEEDS CLARIFICATION]`이 남아 있다. 카드 지시대로 넣은 사용자 결정 질문이다. 규칙상 점수와 상관없는 관문이라 판정을 FAIL로 둔다. 하지만 **manager-spec에게 다시 돌려보낼 일이 아니다.** 오케스트레이터가 `AskUserQuestion`으로 D1~D8을 묻고, 그 답에 따라 표시를 닫아야 구현 착수 승인으로 넘어갈 수 있다.

## 1회차 결함 회귀 점검

- D1 (REQ-007·015의 `If…then`) — **해소.** 근거는 위 MP-2. 금지 조항이 별도 `shall not` 문장으로 분리되었다(`spec.md:112`, `:136`).
- D2 (미결정 값에 대한 의존 미표시) — **해소.** `spec.md:81-88`의 §2.2 표가 D1~D8 여덟 행을 모두 갖추고, 행마다 영향받는 REQ와 AC를 적었다. `acceptance.md:5`는 "D1~D8 권장안을 모두 가정"한다고 밝힌다. AC 16개 모두에 "의존 결정" 줄이 있다(`grep -c "^- 의존 결정:"` → 16). 예: AC-PBG-008의 D7은 `acceptance.md:92`, AC-PBG-010의 D3·D8은 `:111`, AC-PBG-012·013의 D4는 `:131`·`:140`, AC-PBG-005의 D2는 `:62`.
- D3 (연장 개수) — **해소.** `plan.md:199` "연장 90개 · 과열 48개(하나 이상 합계 138개 = 90 + 48) … Stage 2 안에서는 연장 53개 · 과열 41개", `acceptance.md:179` "연장 정확히 1개 90 = 138−48, 과열 48, 단계 결측 6, 해당 없음 2,393, 합 2,537", `research.md:88`의 라벨 주의 문단. 세 곳이 같은 값이다. 검산: 90 + 48 + 2,393 + 6 = 2,537. 해당 없음 2,393 = 2,537 − 138 − 6이고, 세 성분이 모두 결측인 6개(`research.md:92`)는 어느 성분도 도달할 수 없으므로 138과 겹치지 않는다. 파생 값이라는 표시도 붙었다(`plan.md:199`, `research.md:88`).
- D4 (AC-016·005에 실행 명령 없음) — **해소.** AC-PBG-005는 `acceptance.md:67`, AC-PBG-016은 `:171`에 실행 명령이 있다. 출력 판정 줄 형식(`PBG_LIVE …`)과 PASS 조건은 `:69`, `:173-178`에 있다. 스크립트 `scripts/spec_checks/check_price_badges_live.py`는 허용 목록(`:192`)과 정규식(`:200`)에 들어갔고, 언제 만드는지는 `plan.md:105`에 있다. 명령이 쓰는 `.venv`는 이 worktree에 없지만, 대체 규칙을 `acceptance.md:11`에 명시했다. 직접 확인한 결과 `ls .venv` → "No such file or directory", `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`은 존재, 운영 DB 두 파일도 그 경로에 존재한다.
- D5 (기준선 캡처 순서) — **해소.** `plan.md:7`에 "실행 순서(HARD)는 M0이 맨 먼저"를 적었고, `plan.md:69-74`에 M0을 새로 두었다. AC-PBG-002의 캡처 순서, 고정 픽스처, `UNMODIFIED` 확인 명령, 미충족 조건은 `acceptance.md:29-38`에 있다. 완료 정의에도 "기준선 선행" 행이 생겼다(`:215`). 새 주장도 확인했다. `tests/fixtures/frozen/aggregation-2026-08-11/`에는 `registry.xlsx`·`daily.db`·`weekly.db`가 있다. `capture_value_leaders_baseline.py:34,62-63`은 그 픽스처 경로와 `backend.routers.stage.WEEKLY_DB_PATH`·`DAILY_DB_PATH` 고정을 실제로 쓴다. 읽기 전용으로 연 `weekly.db`에는 `SMA30` 열이 없고(`False`), `SMA40_Trend_4M`은 있으며, 날짜는 385개(2020-01-03~2026-08-11)로 `research.md:20`과 일치한다.
- D6 (저장안 되돌리기 절차) — **해소.** `plan.md:58-65`에 4단계 절차가 있다. 백업과 행 수 기록, 복원과 행 수 대조, 코드만 되돌릴 때의 `issubset` 추론(미검증으로 표시), 기존 테스트 11개 파일에 대한 영향과 AC-PBG-015와의 충돌이다. 운영 DB를 건드리는 단계는 사용자 승인 뒤에만 한다고 적었다(`:62`).
- D7 (AC-001 기울기 출처) — **해소.** `acceptance.md:20`이 저장 열 `SMA40_Trend_4M=0.25`를 픽스처에 직접 두고, 막대 값을 일부러 다르게 둘 수 있게 했다. `:22`의 기대값은 "저장 열 × 100 = 25.0"이다. `:24`의 대조 단언은 저장 열만 바꾸면 근거 값이 따라 바뀌는지로 고정했다.
- D8 (정규식에서 조건부 파일 누락) — **해소.** `acceptance.md:200`에 `tests/test_consumer_dates\.py$`가 들어갔고, `:193`·`:197`에 리더 승인 조건이 있다. 정규식을 그대로 뽑아 시험했다(스크래치 디렉터리 파일 사용). 허용 경로 20개(CHANGELOG.md 포함)는 걸러지는 것 없이 통과했고, 금지 경로 5개(`stage_classifier.py`, `weekly.py`, `screen_service.py`, `tests/conftest.py`, `CHANGELOG.md.bak`)는 5개 모두 출력에 남았다.
- D9 (REQ-015 조회 횟수 조항에 AC 없음) — **해소.** 조항은 `spec.md:137`의 규범 문장이 되었고, AC-PBG-014 (나)(`acceptance.md:150-154`)가 종목 5개와 50개 픽스처에서 `execute` 호출 수(주봉 ≤2, 일봉 ≤1, 두 픽스처에서 같음)를 단언한다. 종목별 조회로 되돌리면 RED가 되는 대조 단언도 있다.
- D10 (t14·t15 파일 목록) — **해소.** `plan.md:130`의 파일 목록이 1회차 감사 때 `WT-theme-table-fix`의 research.md에서 직접 읽은 목록과 같다(`naver_theme_v2/{parser,service,crawler}.py`, `naver_theme/{analyzer,config,parser}.py`, `routers/themes.py`, `api/themes.ts`, `ThemeRankingTable.tsx`, `ThemeAnalysis.tsx`). 교집합 0과 `MetricCell` 미수정도 적었다.
- D11 (정확값과 불변식의 모순) — **해소.** `acceptance.md:173`이 "불변식·범위 방식 하나로만" 판정한다고 정했다. 81.78은 `:174`에서 판정에 쓰지 않는 참고값으로 표시했다.
- D12 (프로브 정규식) — **해소.** `acceptance.md:126`의 정규식이 상수 정의까지 잡는다. 직접 실행해 보니 `const OVERHEAT_FROM50 = 30`은 잡히고 `x=130`은 잡히지 않았다(macOS grep). 1차 판정 근거가 대조 단언이라는 점은 `:127`에 있다.
- D13 (FromSMA50 문서 개수) — **부분 해소 (MINOR 잔여).** `spec.md:45`, `research.md:19`가 "실행 코드 중 읽는 곳 없음"으로 핵심을 바로잡았다. 다만 "문서·과거 SPEC 8개 파일"은 여전히 적게 센 것이다. 같은 grep을 직접 돌리면 이 SPEC을 뺀 `.md` 파일이 10개이고, `.moai/project/tech.md`와 `stock-rl-plan/db-enhance-requirement.md`가 빠져 있다(아래 N3).
- D14 (머리말 선택 필드) — **해소.** `issue_number`가 지워졌다. `related_specs`는 참조 목록이라 그대로 두어도 무방하다.

## 코디네이터 지정 회귀 점검

- **REQ↔AC 추적성**: 유지. `spec.md:142-159`의 대응표가 1회차와 같고, REQ 16개 모두에 AC가 있다. REQ-PBG-015의 새 조회 횟수 조항도 AC-PBG-014 (나)가 덮는다.
- **개수 일관성 (90 / 48 / 2,393 / 6 = 2,537)**: 맞음. 근거는 위 D3.
- **GEARS 형식**: 맞음. 근거는 위 MP-2.
- **실행 명령**: AC 16개 모두에 `검증:` 명령이 있다. AC-PBG-016은 `When` 절 안(`acceptance.md:171`)에 있다.
- **M0 기준선 순서**: 맞음. `plan.md:7`, `:69-74`, `acceptance.md:29`, `:215`.
- **범위 정규식(CHANGELOG.md 포함)**: 맞음. `acceptance.md:200`에 `CHANGELOG\.md$`가 있고, 위 D8의 실행 시험을 통과했다.

## Category Scores (2회차)

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.90 | 0.75~1.0 사이 | 단계 정의와 개수가 세 문서에서 일치한다(`plan.md:199`, `acceptance.md:179`, `research.md:88`). AC-001의 기울기 출처가 고정되었다(`acceptance.md:20-24`). 남은 것은 AC-016 (나)의 `total` 모집단이 정해지지 않은 점(N2)과 용어 한 단어(N4) |
| Completeness | 0.95 | 1.0에 근접 | 필수 절이 모두 있다. §2.2가 D1~D8을 모두 덮는다(`spec.md:81-88`). 저장안 되돌리기 절차가 있다(`plan.md:58-65`). M0이 있다(`plan.md:69-74`) |
| Testability | 0.90 | 0.75~1.0 사이 | AC 16개 모두에 실행 명령과 이진 판정 조건이 있다. 실데이터 AC는 출력 줄 형식과 종료 코드로 판정한다(`acceptance.md:69`, `:173-178`). AC-016 (나)의 `total` 정의가 빠져 있다(N2) |
| Traceability | 1.00 | 1.0 | REQ 16개 모두 AC가 있고 모든 AC가 있는 REQ를 가리킨다(`spec.md:142-159`). REQ-015의 부속 조항도 AC-014 (나)가 덮는다. §2.2와 각 AC의 의존 결정 줄 사이에 사소한 불일치 1건이 있다(N1) |

산술 평균은 0.94로 Tier M 기준 0.80을 넘는다. 판정을 FAIL로 두는 근거는 점수가 아니라 MP-7 하나다.

## Defects Found (2회차, 남은 것)

D15. MP7-CLARIFICATION-GATE — `plan.md:146,154,161,176,182,187,192,197`, `research.md:119-122` — 사용자 결정 D1~D8의 `[NEEDS CLARIFICATION]` 표시 8개가 열려 있다. — Severity: BLOCKING (결정 관문, critical) — Class: blocking (점수와 무관) — Required fix: **manager-spec이 할 일이 아니다.** 오케스트레이터가 `AskUserQuestion`으로 D1~D8을 묻는다(질문은 4개씩 두 번, 권장안이 맨 앞). 답이 권장안과 같으면 manager-spec은 표시만 "결정됨: 1번(날짜)"으로 바꾼다. 답이 다르면 `spec.md` §2.2 표가 가리키는 REQ와 AC를 함께 고친다. 그 뒤의 3회차 감사는 표시가 닫혔는지와 결정 때문에 바뀐 부분만 본다.

N1. D5-MAPPING-MISMATCH — `spec.md:85` 대 `acceptance.md:62` — §2.2의 D5 행은 AC-PBG-005를 영향 대상으로 적었지만, AC-PBG-005의 의존 결정 줄에는 D2만 있다. — Severity: MINOR — Class: optional — Required fix: 둘 중 하나로 맞춘다. AC-PBG-005의 의존 결정 줄에 "D5(창이 늘면 같은 4칸 규칙을 16칸에도 적용)"를 더하거나, §2.2 D5 행에서 AC-PBG-005를 뺀다.

N2. AC016-TOTAL-POPULATION — `acceptance.md:175`, `:179`, `:208` — (나)의 `total`이 무엇인지 정해져 있지 않다. 참고값은 주봉 전체 2,537개를 모집단으로 쓰는데, 응답의 `all_stocks`는 분류할 수 없는 종목을 뺀 목록이고 그 종목에는 배지도 없다(`:208`). 합 불변식은 어느 모집단이든 성립하지만, run 단계가 참고값과 다른 total을 보고 의아해할 수 있다. — Severity: MINOR — Class: optional — Required fix: (나)·(다)에 "`total` = 개요 응답 `all_stocks`의 행 수"를 명시하고, 참고값의 2,537은 주봉 전체 모집단이라 이 total과 다를 수 있다고 한 줄을 덧붙인다.

N3. FROMSMA50-DOC-COUNT-RESIDUAL — `spec.md:45`, `research.md:19` — "문서·과거 SPEC 8개 파일"이라고 썼지만, 인용한 `grep -rl FromSMA50 --include='*.md' .`를 직접 실행하면 이 SPEC을 빼고 10개다(`.moai/project/tech.md`, `stock-rl-plan/db-enhance-requirement.md`가 빠짐). 핵심 주장(실행 코드 중 읽는 곳 없음)은 맞다. — Severity: MINOR — Class: optional — Required fix: "문서 10개 파일(과거 SPEC 8개, `tech.md`, `stock-rl-plan/` 1개)"로 고친다.

N4. TERM-EXCEED-VS-AT-LEAST — `spec.md:65` — 용어 정의가 "임계값을 **넘은** 성분"이라고 써서, 경계를 "이상(≥)"으로 정한 REQ-PBG-011(`spec.md:121,123`)과 표현이 어긋난다. — Severity: MINOR — Class: optional — Required fix: "임계값 이상에 도달한 성분"으로 고친다.

## Recommendation

1. 저작 결함은 모두 해소되었다. **manager-spec에게 다시 돌려보내지 말 것.** N1~N4는 선택 사항이며, D15를 처리하면서 함께 고쳐도 되고 그대로 두어도 된다.
2. 오케스트레이터는 D15에 따라 D1~D8을 사용자에게 묻는다. 근거 자료는 `plan.md:146-201`에 있고, D8의 개수는 이번에 바로잡힌 값(연장 90, 과열 48)을 그대로 쓰면 된다.
3. 답을 받아 표시를 닫은 뒤 3회차 감사를 요청한다. 범위는 표시 종료와 결정 때문에 바뀐 REQ·AC로 좁힌다. 모든 결정이 권장안과 같으면 3회차는 표시 종료만 확인하면 되고, 현재 점수 0.94 기준으로 PASS가 예상된다(예상이지 판정은 아니다).

## 미검증 (2회차 Gaps)

- 테스트, 린트, 타입 검사는 이번에도 실행하지 않았다(계획 단계).
- 운영 DB의 분포와 과열 개수는 다시 측정하지 않았다. 90·2,393 같은 파생 값은 산술로만 검산했다.
- 1회차 보고서의 미검증 항목에 적은 "142 + 4 = 147"은 오기이며, 바른 식은 교차표의 143 + 4 = 147이다(`research.md:49-50`). 결론은 바뀌지 않는다.
- 범위 정규식과 프로브 정규식 시험에 쓴 임시 파일은 세션 스크래치 디렉터리에 만들었다. 명령 하나가 실수로 `/tmp/allowed.txt`도 만들었는데, 즉시 지웠고 지워진 것을 확인했다. 프로젝트 파일은 이 보고서 외에 아무것도 쓰지 않았다.
- `audit_model` 설정이 없어 이번에도 codex·GLM 교차 감사는 호출하지 않았다.
