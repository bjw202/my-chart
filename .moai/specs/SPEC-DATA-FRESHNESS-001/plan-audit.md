# SPEC Review Report: SPEC-DATA-FRESHNESS-001
Iteration: 1/3
Verdict: FAIL
Overall Score: 0.68 (Tier M 통과 기준 0.80)

> 작성자의 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 이 감사는 `spec.md`, `plan.md`, `acceptance.md`, `research.md`, `progress.md`, `evidence/`와 현재 트리(`WT-data-freshness`, HEAD `96fedf0`)만 근거로 한다. 감사 중 실행한 명령은 모두 읽기 전용이다. 운영 DB는 열지 않았고(증거 파일의 수치는 재측정하지 않음), 이 파일 외에는 아무것도 쓰지 않았다.

## 요약

조사의 바탕은 탄탄하다. 코드 인용 31곳을 HEAD에서 대조했고 29곳이 맞았다. F12 원인 조사, 정리 스크립트의 안전장치(기본 dry-run, 삭제 전 백업, 멱등, `--apply`일 때만 쓰기, 운영 DB 실행은 D4), 밀폐 검증 규칙, 결정 D1~D6의 선택지와 권장안도 갖추었다. 그러나 고쳐야 할 결함이 여섯 건 있다.

1. 1W 표면 목록이 불완전하다. 시장 개요의 기본 화면인 미니 히트맵("Sector Performance (1W)")과 섹터 버블이 목록, 변경 파일, 허용 목록에 모두 빠졌다.
2. A안(5거래일)의 창 길이가 문서마다 다르다. REQ-011과 AC-011은 t−4, plan §D 식과 12-01 측정은 t−5다.
3. "결정 무관"인 M1이 이벤트를 `refreshTick`으로 내면 D5=B 범위의 자동 재조회가 결정 전에 생기고 D5=C(REQ-016)와 충돌한다.
4. 테마 수집 시각은 이미 툴바에 보인다(`ThemeAnalysis.tsx:240`). "표시만 없다"는 주장이 틀렸고 AC-008(b)는 변경 없이도 통과한다.
5. AC-003의 "각 조회 함수 정확히 1회"는 `fetchStageOverview`를 세 화면이 공유하므로 올바른 구현에서도 실패한다.
6. 필터 바 1W(`ReturnFilter`)의 컨테이너 `FilterBar`를 렌더하는 AC가 없다.

`[NEEDS CLARIFICATION]` 6건(D1~D6)은 의도한 결정 질문이므로 문서 결함으로 세지 않았다. 결정 관문 설계 자체는 대체로 맞지만, 위 3번과 하위 결정 두 건(시장 폭, 차트 셀)이 관문을 새게 만든다.

## Must-Pass Results

- [PASS] MP-1 REQ 번호 일관성: `spec.md:85-121`에 REQ-DFR-001~016이 빈 번호와 중복 없이 있다. REQ-016은 §3.2(`spec.md:98`)에 놓였지만 번호는 연속이다. `acceptance.md`의 `### AC-DFR-` 머리글은 001~016, 16개다(직접 센 결과). Tier M 상한(각 16) 안이다.
- [PASS] MP-2 GEARS 형식 (요구사항 층에서 판정. Given/When/Then AC는 판정 대상에서 뺐다): 16개 모두 GEARS 형식이다. Ubiquitous(`:96` REQ-004 `shall not`, `:102`, `:110`, `:120-121`), Event(`:85`, `:87`), Where+When 복합(`:93`, `:97`, `:98`, `:105`), While(`:103`), Where+While(`:113`). `If…then` 형식은 없다(`grep -c DEPRECATED spec.md` → 0, `If … then the` 매치 0). 사소한 점: REQ 아래 한국어 규범 문장이 섞여 있다(`:86`, `:89`, `:95`) → MINOR D-12.
- [PASS] MP-3 YAML 머리말: `spec.md:2-13`에 필수 12개 필드가 정식 이름으로 있다. `version: "0.1.0"`(따옴표), `status: draft`, `created/updated: 2026-12-02`, `priority: P1`, `phase: "v0.6.0 target"`(릴리스 목표, 금지 값 아님), `lifecycle: spec-anchored`, `tags`는 쉼표 구분 문자열이다. 거부되는 snake_case 별칭은 없다. `tier: M`(`:14`)은 선택 필드다.
- [N/A] MP-4 언어 중립성: 이 저장소의 Python·TypeScript 코드에만 해당하며 여러 언어의 도구를 다루지 않는다.
- [PASS] MP-5 D7 교차 SPEC 대조: 본문이 참조하는 7개 SPEC을 모두 확인했다. `SPEC-SECTOR-GRID-001`, `SPEC-SECTOR-UX-001`, `SPEC-SECTOR-AGGREGATION-001`, `SPEC-DAILY-INDEX-001`, `SPEC-PRICE-BADGES-001`, `SPEC-TEST-HERMETIC-001`은 `status: completed`, `SPEC-NAVER-THEME-003`은 `status: Implemented`다. retired·superseded·archived는 없으므로 BLOCKING이 아니다.
- [PASS] MP-6 D8 플랫폼 간 규율: SPEC 파일 5개 모두 `grep -c syscall` → 0.
- [FAIL — 결정 게이트, 의도된 상태] MP-7 미해결 결정 표시: `plan.md:217,236,242,248,258,281`(D1~D6)에 `[NEEDS CLARIFICATION]`이 있다. `research.md`에는 없다. 카드 지시대로 넣은 사용자 결정 질문이므로 manager-spec이 고칠 결함은 아니다. 다만 규칙상 점수와 무관한 관문이므로, 오케스트레이터가 `AskUserQuestion`으로 D1~D6을 닫기 전에는 구현 착수 승인으로 넘어갈 수 없다.

## 코디네이터 필수 점검 (1~5)

- **1. 새 prop·응답 필드를 화면에 잇는 요구사항의 컨테이너 렌더 AC — FAIL.** 규칙 자체는 `acceptance.md:11`에 [HARD]로 있고, 대부분 AC가 "렌더 대상"을 적었다(앱 루트: AC-001~004, 006~009. 컨테이너: AC-010 `StockExplorer`·`MarketOverview`·`SectorAnalysis`, AC-011·013 `StockExplorer`). 빠진 곳이 셋이다.
  - (a) `spec.md:155`가 툴팁 대상으로 적은 "필터 바 1W"(`ReturnFilter`)의 컨테이너는 `FilterBar`(`FilterBar.tsx:131`)이고 차트 그리드 탭에 있다. AC-010의 렌더 대상(`acceptance.md:114`)에 없다 → D-6.
  - (b) 시장 개요 기본 화면의 미니 히트맵 1W와 섹터 버블 1W는 표면 목록 자체에 없다 → D-1.
  - (c) 종목 버블은 `SectorAnalysis`가 아니라 그 안의 `BubbleChart`(`BubbleChart.tsx:137`, `SectorAnalysis.tsx:353`의 `bubble` 하위 탭)가 `StockBubbleChart`에 넘긴다. AC-010은 하위 탭 전환과 `BubbleChart` 경유를 적지 않았다 → D-6.
- **2. 변경 허용 목록 ↔ plan.md 파일 목록 (양방향) — 문자 그대로는 PASS, 실질은 FAIL(D-1).** `CHANGELOG.md`는 표(`acceptance.md:189`)와 정규식(`:197`) 모두에 있다. plan §E의 파일(`plan.md:138-182`, 결정 무관 17묶음 + 결정 종속 + 새 테스트 8개)을 하나씩 대조했고 모두 허용 목록과 정규식에 있다. 역방향 비대칭 하나: `StockExplorer.tsx`는 허용 목록(`acceptance.md:192`)에만 있고 plan §E에는 없다(§F2 `plan.md:200`에만 언급) → MINOR D-11. 실질 결함: REQ-009를 만족하려면 바꿔야 하는 `MiniHeatmap.tsx`, `SectorBubbleChart.tsx`, (응답 수준 필드라면) `BubbleChart.tsx`가 두 목록 모두에 없다. 지금 계획대로면 run 단계는 REQ-009를 못 채우거나 범위 점검을 위반한다.
- **3. F12 정리 스크립트 — PASS.** REQ-DFR-015(`spec.md:121`)가 기본 dry-run, 삭제 전 백업, 판정 조건 행만 삭제, 멱등, 명시적 `--apply`를 모두 요구한다. 운영 DB 실행은 run 단계 검증에서 제외되고 D4로 넘어간다(`spec.md:122`, `:169`, `plan.md:88`, `:188`). AC-DFR-015는 픽스처 사본에서만 돌고(`acceptance.md:162`) 운영 경로 인자 금지를 grep으로 확인한다(`:165`). 판정 조건은 데이터만 쓰는 ①~④로 좁다(`spec.md:66`, `research.md:39-46`). 단, AC-014의 대조 단언은 교훈 #9 결함이 있다 → D-7.
- **4. `my_chart/db/weekly.py` 변경 — PASS(제안 없음).** 이 SPEC은 weekly.py를 바꾸지 않는다(`spec.md:123`, `:167`, `plan.md:28`). 바꾸는 선택지 D4b(b)는 "SPEC 개정 후에만"으로 막혀 있고, 테스트 영향(`tests/test_weekly_supersede.py`, 실재 확인)과 되돌리기(`git revert`)를 적었다(`plan.md:256`). 보완점: (b)는 적재 중 행을 물리 삭제하므로 `git revert`로는 지워진 행이 돌아오지 않는다. 적재 영향(업데이트 시 삭제 범위)도 적지 않았다 → MINOR D-10.
- **5. 밀폐 검증 — PASS(작은 공백 하나).** 픽스처만 쓰고 개발 서버를 띄우지 않는다(`acceptance.md:13`). 두 픽스처 디렉터리는 실재하고 `daily.db`·`weekly.db`·`registry.xlsx`가 모두 있다(`tests/fixtures/frozen/aggregation-2026-08-11/`, `weekly-2026-08-12/`). 프론트는 `npm --prefix frontend run test -- <패턴>`이다(`acceptance.md:15`). `frontend/package.json:12`의 `"test": "vitest run"`이 `frontend/`를 작업 디렉터리로 돌므로 루트가 `frontend`가 된다(`--root frontend`와 같은 효과, `frontend/vite.config.ts`에 `test:` 블록 있음). pytest는 `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR` 격리를 요구한다(`acceptance.md:15`, `plan.md:47`). 공백: AC-016의 전체 스위트(`acceptance.md:178`)에 `backend/tests/test_goose_screenshot_live.py`가 포함되는데 네트워크·실브라우저 의존 여부를 확인하지 않았다 → 미검증(Gaps).

## 결정 관문 판정

| 관문 | 판정 | 근거 |
|------|------|------|
| M0(기준선) 결정 무관 | 건전 | 캡처 스크립트를 먼저 단독 커밋하고 `git diff --quiet 96fedf0 -- backend my_chart frontend/src`로 미변경을 증명한다(`plan.md:93`, `acceptance.md:172-173`). 스크립트가 `scripts/`에 있어 증명 경로와 겹치지 않는다 |
| M1 결정 무관 | **새어 있음** | `plan.md:102`가 이벤트 수단으로 `refreshTick` 재사용을 권장한다. 그런데 `refreshTick`이 바뀌면 탑재된 모든 `useQuery`가 재조회하고(`DataLoadContext.tsx:33`, `:357`), `SectorAnalysis.tsx:100-110`과 `BumpChart.tsx:81-86`도 반응한다. 즉 M1만으로 D5=B ✱ 범위의 자동 재조회가 생긴다. D5=C의 "자동 재조회 없음"(REQ-016)과 정면 충돌한다 → D-3 |
| M2 ← D5 | 건전, 단 하위 결정 누락 | 차트 셀 범위가 "하위 결정 … 재탑재 여부 미검증"으로 남았고(`plan.md:273`) D5 선택지에 들어 있지 않다 → D-8 |
| M3 REQ-007 결정 무관, REQ-008 ← D6 | 건전 | 다만 REQ-007의 전제가 틀렸다 → D-4 |
| M4 REQ-009 결정 무관, 010~013 ← D1·D2·D3 | 건전, 단 하위 결정 누락 | 시장 폭 포함 여부가 "M0에서 확인 후 결정"(`plan.md:234`)이라 구현 착수 승인 뒤에 결정이 생긴다 → D-8. D1=A의 기존 테스트 영향도 결정 자료에 없다 → D-9 |
| M5 결정 무관 | 건전 | 절차만 만들고 운영 실행은 D4다 |
| 선택지·권장안 표기 | 충족 | D1~D6 모두 선택지, 작업자 권장, 근거, 성립 조건을 갖춘다(`plan.md:217-286`). "사용자 선호를 관측한 것은 아니다"라는 단서도 있다(`plan.md:215`) |

## 코드 인용 대조 (직접 실행, 31곳)

| 인용 | 결과 |
|------|------|
| `backend/schemas/db.py:8-15` `UpdateProgress` 필드 5개 | 맞음 |
| `backend/services/progress_store.py` `done`·`error` | 맞음(18-19, 45-46) |
| `db_service.py:26`, `:64`, 완료·오류 상태 | 맞음(97 `phase="complete" … done=True`, 102 `phase="error", progress=0.0 … error=str(exc)`) |
| `routers/db.py:20-33`, `:36-60`, `:63~` | 맞음(55 `done or error`면 중단, 73·75 `MAX(last_updated)`·`MAX(Date)`) |
| `analysis_service.py:4,11,18` TTLCache 300초 | 맞음 |
| `stage_service.py:164,186,358,403` CHG_1W, `:171-176` anchor 7 | 맞음 |
| `meta_service.py:209-222,338` | 맞음 |
| `screen_service.py:100-102` `chg_1w_min/100` | 맞음 |
| `my_chart/price.py:154-156` `pct_change(1)` 주봉 | 맞음 |
| `market_service.py:42-70` | 맞음(47, 62, 70) |
| `market_breadth.py:88,185-202` | 맞음 |
| `sector_advanced.py:537-548` `_get_chg_by_period` | 맞음 |
| `sector_advanced.py` "사용 596/615/664/733/795/840" | **부분 틀림.** 664·733은 `compute_stock_bubble`, 795·840은 `compute_treemap_data`로 맞다. 596·615는 `compute_sector_bubble`(552-641) 안이고, 이 함수는 운영 코드에서 호출되지 않는다(호출은 `backend/tests/test_sector_advanced.py:289-312`뿐). 운영 섹터 버블은 `compute_sector_aggregates`를 쓴다(`sector_advanced_service.py:42-60`) → MINOR D-13 |
| `sector_advanced.py:450-452` `COUNT(DISTINCT Date)` | 맞음(452) |
| `sector_metrics.py:73`, `:262-290`, `:828` | 맞음 |
| `weekly_grid.py:118-149`, `:162-172` | 맞음(127 `median * 0.5`, 162 `anchor`) |
| `my_chart/db/weekly.py:216-300` supersede, `@MX:WARN` | 맞음(211, 216) |
| `my_chart/registry.py:108` `header=8` | **틀림.** `header=8`은 `:48`이고 108은 `def get_stock_registry` → MINOR D-13 |
| `my_chart/db/daily.py:102-160` `index_prices` | 맞음 |
| `useDbUpdate.ts` `progress >= 100` | 맞음(36, 47 `'DB status stream error'`) |
| `MarketOverview.tsx:28-32` `fetchStageOverview` 1회 | 맞음(실제 29-33, 한 줄 차이) |
| `AppContent.tsx:65-93` CSS 표시 전환 | 맞음 |
| `DbUpdateButton.tsx:16-22`, `StatusBar.tsx:11-15`, `ChartGrid.tsx:100-112`, `ChartCell.tsx:213` | 맞음 |
| `DataLoadContext.tsx:66-69`, `:158-160`, `:227` | 맞음 |
| `MarketContext.tsx:7`, `:40`, `:99-101` | 맞음 |
| `TreemapHeatmap.tsx:169-182`, `:18` | 맞음 |
| `useStockMaster.ts:8,17` | 맞음 |
| `SectorAnalysis.tsx:100-110`, `:31`, `BumpChart.tsx:37`, `:81-86` | 맞음 |
| `ThemeAnalysis.tsx:19,25-29,31,49,97,220` | 맞음 |
| `ThemeAnalysis.tsx` "표시만 없다"(`research.md:126`) | **틀림.** `:239-242`가 기본 툴바에 `{data.metadata.collected_at} \| 테마 N개 \| N초`를 이미 렌더한다(2026-05-01 `12d81b1` 도입) → D-4 |
| `api/themes.ts:44-69` `collected_at` | 맞음(51, 63) |
| `SPEC-NAVER-THEME-003/spec.md:221,238` | 맞음(242에 REQ-NT3-016) |

## Category Scores (0.0-1.0, rubric-anchored)

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.60 | 0.50~0.75 | 핵심 정의 A의 창 길이가 문서마다 다르다(`spec.md:113`, `acceptance.md:125-127` t−4 대 `plan.md:69` t−5). AC-003의 호출 횟수 해석이 갈린다(`acceptance.md:45,47`). REQ-004는 조건이 없는데 AC-004는 D5=A/B 조건이다(`spec.md:96` 대 `acceptance.md:53`) |
| Completeness | 0.70 | 0.50~0.75 | 필수 절은 모두 있다(HISTORY `spec.md:22`, 문제 `:28`, 결정 `:68`, 요구사항 `:79`, 제외 항목 H3 4개 `:160,165,171,177`, 화면 매핑 `:146`). 그러나 1W 표면 목록이 미니 히트맵과 섹터 버블을 빠뜨렸고(`spec.md:155`, `research.md:64`), 허용 목록도 따라서 빠졌다(`acceptance.md:192`) |
| Testability | 0.60 | 0.50~0.75 | AC마다 실행 명령이 있다. 그러나 AC-003의 "정확히 1회"는 올바른 구현에서 실패하고(D-5), AC-008(b)는 변경 없이 통과하며(D-4), AC-014의 대조 단언은 RED가 될 수 없다(D-7). AC-011의 기대값은 plan §D 식과 맞지 않는다(D-2) |
| Traceability | 0.80 | 0.75~1.0 | REQ 16개가 모두 AC에 연결된다(`spec.md:127-144`). 다만 REQ-003 범위표의 차트 셀·종목 원장 캐시(`plan.md:273,275`)를 검증하는 AC가 없고, REQ-009의 "every screen"에 해당하는 미니 히트맵·섹터 버블 AC가 없다 |

산술 평균 0.675(반올림 0.68)는 Tier M 통과 기준 0.80에 못 미친다. 판정은 BLOCKING 결함 여섯 건 때문에도 FAIL이다.

## Defects Found (structured defect-list)

D-1. 1W-SURFACE — `spec.md:155`(§3.7), `research.md:64`(§3.2), `plan.md:150`(§E), `acceptance.md:192,197`(허용 목록), `acceptance.md:117`(AC-010 Then) — REQ-009는 "1W라고 표시된 값을 보여 주는 모든 화면"이 정의와 구간을 보여야 한다고 요구한다(`spec.md:110`). 그런데 (a) 시장 개요의 **기본 화면**인 미니 히트맵(`MarketOverview.tsx:27` `useState<HeatmapView>('mini')`)이 "Sector Performance (1W)"와 섹터 w1을 보인다(`MiniHeatmap.tsx:47,59`). (b) 섹터 버블(`SectorBubbleChart.tsx`, 섹터 1W `period_return`)은 REQ-012(`spec.md:115`)에는 있지만 §3.7 툴팁 목록, plan §E, 허용 목록에는 없다. 세 SPEC 문서 모두 `MiniHeatmap`을 0회 언급한다. 조사의 라벨 프로브가 `'1W'` 따옴표 형태만 봐서 `(1W)` 문자열과 `1주` 표기를 놓친 것으로 보인다(교훈 #10 프로브 축 오류) — Severity: BLOCKING — Class: blocking — Required fix: 두 축 이상의 프로브(`1W`를 포함하는 모든 문자열, `chg_1w`·`w1`·`returns.w1` 필드 소비처, `1주`)로 표면을 전수 조사해 research §3.2에 명령과 출력을 남긴다. `MiniHeatmap.tsx`, `SectorBubbleChart.tsx`(그리고 응답 수준 필드를 쓰면 `BubbleChart.tsx`)를 §3.7, plan §E, 허용 목록 표·정규식, AC-010 Then에 추가한다. 섹터 화면 쪽 표면이므로 D2(label/align) 적용 대상 목록에도 넣는다.

D-2. W1-DEF-A — `spec.md:113`(REQ-011), `acceptance.md:125-127`(AC-011), `plan.md:69`(§D), `research.md:69`, `evidence/f01_1w_definitions.py:16,23` — A안의 창 길이가 일관되지 않는다. plan §D는 식을 "종가(t)/종가(t−5거래일)"로 적고 12-01의 창을 11-24→12-01(5개 수익 구간)로 잰다. 그러나 REQ-011은 "기준일로 끝나는 다섯 거래일에 걸친 창"이라 적고, AC-011은 기준일 11-30에서 11-24를 기준으로 X=10.0%, Y=20.0%를 기대한다(11-24→11-30은 4개 구간, 즉 t−4). 일봉 날짜 목록에 `2026-11-23`이 있으므로(`f01_1w_definitions.txt:2`) t−5 정의라면 11-30의 기준은 11-23이다. 그 경우 AC-011 픽스처의 X·Y는 "5거래일 전 행 없음"으로 결측이 되어야 한다. 측정도 섞였다. 월요일 791은 `c1130/c1124`(t−4)이고 화요일 839는 `c1201/c1124`(t−5)인데, 둘 다 "A. 일봉 5거래일" 값으로 표에 실렸다(`plan.md:69`) — Severity: BLOCKING — Class: blocking — Required fix: t−5(5개 수익 구간)와 t−4(5일 포함 창) 중 하나를 정하고 REQ-011 문장, plan §D 식·표, AC-011 픽스처와 기대값(예: 11-23 행 추가)을 같은 정의로 맞춘다. 월요일 수치는 정한 정의로 다시 재고 명령과 출력을 evidence에 남긴다. "거래일"이 시장 달력인지 종목별 행인지도 REQ-011에 적는다(거래정지 종목에서 값이 갈린다).

D-3. M1-GATE-LEAK — `plan.md:102`(M1), `plan.md:146`(DataLoadContext 행), `acceptance.md:25`(AC-001 관측 지점) — M1은 "결정 무관"으로 분류됐는데(`plan.md:84`), 권장 이벤트 수단 `refreshTick`은 그 자체로 재조회를 일으킨다. `DataLoadContext.tsx:33`(주석: "refreshTick 이 바뀌면 마운트된 모든 useQuery 가 재조회한다"), `:357`(useQuery 의존성), `SectorAnalysis.tsx:100-110`, `BumpChart.tsx:81-86`, `RRGChart.tsx`가 모두 반응한다. 따라서 M1을 권장대로 구현하면 D5 결정 전에 D5=B ✱ 범위의 자동 재조회가 생긴다. D5=C가 채택되면 REQ-016("shall not re-query automatically", `spec.md:98`)을 이미 어긴 상태가 된다 — Severity: BLOCKING — Class: blocking — Required fix: M1의 데이터 갱신 이벤트를 아무 조회도 일으키지 않는 전용 신호(예: 별도 카운터나 이벤트)로 정의하고, 그 신호를 `refreshTick`/`refreshAll`에 잇는 일은 M2(D5 결정 후)로 옮긴다. AC-001의 관측 지점도 그 전용 신호로 바꾸고, "M1만 적용된 상태에서 조회 함수 추가 호출 0"을 대조 단언으로 넣는다.

D-4. THEME-BASETIME — `research.md:126`, `spec.md:153`(§3.7 "새로 생김"), `spec.md:103`(REQ-007), `acceptance.md:97-99`(AC-008) — "기준 시각에 필요한 값은 이미 있다. 표시만 없다"는 사실과 다르다. `ThemeAnalysis.tsx:239-242`가 툴바(갱신 버튼 바로 옆, 기본 진입 상태)에 `metadata.collected_at`을 원문 문자열로 이미 보인다. 조사의 프로브(`research.md:149`, `collected_at` 포함)는 이 줄을 잡았을 텐데 결론에 반영되지 않았다(교훈 #10). 그 결과 AC-008(b) "수집 시각이 보인다"는 `96fedf0`에서 변경 없이 통과하고, 대조 단언 "문구 렌더를 제거하는 되돌림"은 어느 렌더를 지우는지가 불분명해 RED를 보장하지 못한다(교훈 #9) — Severity: BLOCKING — Class: blocking — Required fix: research §5와 §3.7을 "수집 시각은 원문 문자열로 이미 보임. 저장 시각(`saved_at`)·출처 구분·지역 시간 표기는 없음"으로 고친다. REQ-007을 그 차이(저장 시각 표시, 캐시 출처 구분, 사용자 지역 시간 형식)로 다시 쓴다. AC-008은 `96fedf0`에 없는 것을 단언하게 바꾸고(예: (a)의 저장 시각 문구, 시간대를 고정한 지역 시간 문자열), 기준 트리에서 RED가 관측되는지를 판정 조건으로 둔다.

D-5. AC003-COUNT — `acceptance.md:45,47`(AC-003) — "각 조회 함수(… Stage 개요 … 차트 그리드 단계 …)가 정확히 1회 더 불린다". 그런데 `fetchStageOverview` 하나를 세 화면이 부른다: `MarketOverview.tsx:30`(Stage 2 수), `StockExplorer.tsx:42`(useQuery, 종목 표), `ChartGrid.tsx:101`(단계 표시). 범위 안 세 화면이 각자 다시 조회하는 올바른 구현은 그 감시 함수를 3회 부르므로 AC가 실패한다. 반대로 "1회"를 맞추려면 화면 하나만 갱신하는 틀린 구현이 통과한다 — Severity: BLOCKING — Class: blocking — Required fix: 기대 호출 수를 조회 함수 단위가 아니라 화면 단위로 적는다(예: `fetchStageOverview` +3 = 시장 개요·종목 탐색·차트 그리드 각 1회, 또는 호출 지점별 감시). REQ-003의 "같은 화면의 같은 조회 2회 이상 금지"(`spec.md:95`)와 같은 단위로 맞춘다.

D-6. CONTAINER-RENDER — `acceptance.md:114`(AC-010 렌더 대상), `spec.md:155` — 코디네이터 필수 점검 1. "필터 바 1W" 툴팁(`ReturnFilter`)의 컨테이너는 `FilterBar`(`FilterBar.tsx:131`, 차트 그리드 탭)인데 이를 렌더하는 AC가 없다. 종목 버블은 `SectorAnalysis` → `BubbleChart`(`SectorAnalysis.tsx:353`, `bubble` 하위 탭) → `StockBubbleChart`(`BubbleChart.tsx:137`)로 내려가는데, AC-010은 하위 탭 전환과 `BubbleChart` 경유를 명시하지 않는다. `StockBubbleChart`에 응답 수준 필드를 직접 넣는 자식 테스트로 "통과"할 여지가 남는다 — Severity: BLOCKING — Class: blocking — Required fix: AC-010 렌더 대상에 "앱 루트 → 차트 그리드 탭 → `FilterBar`"를 추가하거나, 필터 바 항목이 1W 값이 아니라 임계값 입력이므로 REQ-009 범위에서 빼는 이유를 §3.7에 적는다(어느 쪽이든 명시). 종목 버블·섹터 버블은 "`SectorAnalysis` 렌더 → `bubble` 하위 탭 선택"을 렌더 대상으로 적는다.

D-7. AC014-TAUTOLOGY — `acceptance.md:152,157`(AC-014) — 대조 단언 "조건 ③을 빼면 대조군이 나열되어 RED"는 성립하지 않는다. 대조군은 "최신 대표 날짜에 행이 있는 종목의 비대표 날짜 행"이다. 그 종목의 마지막 행은 최신 대표 날짜이므로 대조군 행은 조건 ④(그 종목의 마지막 행)로도 제외된다. ③을 빼도 ④가 막아 결과가 같다. 최신 대표 날짜보다 이른 행에서는 ④가 ③을 함의한다. 조사 자체가 "③④를 빼도 19행"(`research.md:46`)으로 ③의 비변별성을 보여 준다(교훈 #9 형태 3, 구조적 항진명제) — Severity: SHOULD-FIX — Class: blocking — Required fix: 대조 단언을 변별력 있는 조건으로 옮긴다. 예: ④ 고립 대조군 = 잔존 날짜에 있지만 그 뒤에도 행이 있는 종목의 중간 행. ② 고립 대조군 = 비대표이지만 행 수가 임계 이상인 날짜의 마지막 행. ③이 ④에 함의된다면 판정 조건에서 빼거나 함의 관계를 §1.4에 적는다.

D-8. OPEN-SUBDECISIONS — `plan.md:234`(시장 폭 "확인 필요 … M0에서 확인 후 결정"), `plan.md:273`(차트 셀 "하위 결정 … 재탑재 여부 미검증"), `acceptance.md:45`(AC-003 감시 목록) — 결정이 두 건 더 남아 있는데 D1~D6 질문에 들어 있지 않아 구현 착수 승인 뒤에 결정이 생긴다. 시장 폭 여부는 plan 단계에서 프로브로 답할 수 있다. AC-003의 감시 목록에는 D5=A 범위표에 있는 차트 셀(`fetchChartData`)과 종목 원장 캐시 초기화(`useStockMaster`)가 없다 — Severity: SHOULD-FIX — Class: blocking — Required fix: 시장 폭 상승·하락 수가 화면에 어떤 라벨로 보이는지 지금 프로브하고 D1 표에 결론을 적는다. 차트 셀 범위(보이는 셀만 / 전부 / 범위 밖)를 D5의 하위 선택지로 올린다. AC-003에 차트 셀과 종목 원장 캐시의 판정 문장을 넣거나 범위 밖이라고 명시한다.

D-9. D1-TEST-IMPACT — `plan.md:33`(§A.3 기존 테스트 수정 0), `plan.md:43`(B4), `plan.md:119`(M4 `stock_meta.chg_1w` 출처 변경), `plan.md:246`(D3 주석) — D1=A/B를 고르면 `stock_meta.chg_1w`의 출처를 바꾸므로(M4) 기존 값 단언과 충돌할 가능성이 크다. plan은 이를 run 단계 M0의 grep으로 미뤘다. 같은 grep(`plan.md:96`)을 지금 돌리면 테스트 파일 60개가 `chg_1w|CHG_1W|\bw1\b|excess_w1`를 참조한다(값 단언 여부는 미분류). 사용자는 이 비용을 모른 채 D1을 고르게 된다 — Severity: SHOULD-FIX — Class: blocking — Required fix: M0 grep을 plan 단계에서 실행해 "값이 바뀌는 단언" 수를 분류하고 D1·D3 결정 자료에 적는다. 또는 필드 전략(새 필드 추가 + 기존 `chg_1w` 유지 대 기존 필드 교체)을 D3과 함께 사용자 결정으로 올린다. 이 선택이 REQ-010의 "스크린 필터와 표시값이 같은 값"과 어떻게 맞물리는지도 적는다.

D-10. D4B-REVERT — `plan.md:256` — 선택지 (b)(적재 코드 변경)의 되돌리기를 `git revert`로만 적었다. (b)는 적재 중 행을 물리 삭제하므로 코드를 되돌려도 지워진 행은 돌아오지 않는다. 적재 영향(업데이트 한 번에 지워지는 범위, `_supersede_same_iso_week_rows`와의 관계)도 적지 않았다 — Severity: MINOR — Class: optional — Required fix: (b) 항목에 "데이터 복구는 적재 전 백업 필요, `git revert`는 코드만 되돌림"과 적재 영향 한 줄을 더한다(채택 시 SPEC 개정이 전제이므로 지금은 한 줄이면 충분하다).

D-11. ALLOWLIST-ASYM — `acceptance.md:192` 대 `plan.md:134-169` — `StockExplorer.tsx`가 허용 목록에만 있고 plan §E 파일 목록에는 없다(§F2에만 "코드 변경 없음 가능"). D-1 보완 시 함께 정리한다 — Severity: MINOR — Class: optional — Required fix: plan §E의 결정 종속 표에 `StockExplorer.tsx`를 조건과 함께 넣거나 허용 목록에서 뺀다.

D-12. REQ-PROSE — `spec.md:86,89,95,123`, `spec.md:96` 대 `acceptance.md:53` — REQ 아래에 한국어 규범 문장이 섞여 있다(예: "같은 업데이트에 대해 이벤트가 두 번 나가지 않는다"). 또 REQ-004는 조건 없는 Ubiquitous인데 AC-004는 "근거 결정: D5=A 또는 B"라서, D5=C의 "지금 갱신" 경로에서 필터 재사용이 검증되지 않는다 — Severity: MINOR — Class: optional — Required fix: 규범 문장을 GEARS 하위 절로 옮기거나 "(REQ 본문의 풀이)"로 표시한다. AC-004에 D5=C의 "지금 갱신" 경로를 한 줄 넣거나 REQ-004에 Where 조건을 붙인다.

D-13. CITATION — `research.md:24`(`registry.py:108` → 실제 `:48`), `research.md:56`(`sector_advanced.py` 596/615는 운영에서 호출되지 않는 `compute_sector_bubble` 안) — Severity: MINOR — Class: optional — Required fix: 두 인용을 고친다. 596/615는 빼거나 "테스트 전용 옛 경로"로 표시한다.

D-14. LIVE-ASOF — `acceptance.md:177`(AC-016 실데이터) — "D1=A/B면 월요일 기준 1W≥10% 집합과 1D≥10% 집합이 다르다"의 기준일이 없다. 운영 DB의 최신일은 화요일(12-01)이다 — Severity: MINOR — Class: optional — Required fix: 기준일(예: `2026-11-30`)을 명시하고 D-2에서 정한 정의로 계산한다고 적는다.

## Regression Check (Iteration 2+ only)

해당 없음(1회차).

## Recommendation

manager-spec이 고칠 순서(바뀔 가능성이 큰 것부터):

1. **D-2** A안 창 길이를 하나로 정하고 REQ-011, plan §D, AC-011 픽스처·기대값, 월요일 측정값을 맞춘다. 사용자가 D1을 고를 근거 표이므로 가장 먼저 고친다.
2. **D-3** M1의 이벤트를 조회를 일으키지 않는 전용 신호로 바꾸고 `refreshTick` 연결은 M2로 옮긴다. AC-001 관측 지점도 바꾼다.
3. **D-1, D-6** 1W 표면을 두 축 이상의 프로브로 전수 조사해 미니 히트맵·섹터 버블을 §3.7, plan §E, 허용 목록, AC-010에 넣는다. 필터 바와 버블의 컨테이너 렌더 경로를 AC-010에 적는다.
4. **D-4** 테마 수집 시각이 이미 보인다는 사실로 research §5, §3.7, REQ-007, AC-008을 다시 쓴다.
5. **D-5** AC-003의 호출 횟수를 화면 단위로 고친다.
6. **D-7, D-8, D-9** 대조 단언을 변별 조건으로 옮기고, 남은 하위 결정 두 건과 D1의 테스트 영향을 결정 자료로 올린다.
7. MINOR D-10~D-14는 같은 개정에서 함께 정리한다.

여섯 BLOCKING이 해소되면 Clarity·Testability가 0.75 이상으로 오를 여지가 있어 Tier M 기준(0.80)을 넘을 수 있다. MP-7(D1~D6)은 문서 개정과 별개로 오케스트레이터가 `AskUserQuestion`으로 닫아야 구현 착수 승인으로 갈 수 있다. 특히 D-2와 D-9를 고친 뒤에 D1을 물어야 사용자가 정확한 비교표를 보고 고른다.

## 미검증 (Gaps)

- 운영 DB 수치(F12 19행, 1W 집합 크기 139/791/839/813/244)는 재측정하지 않았다. 증거 스크립트의 소스와 출력이 서로 맞는지만 대조했다(D-2의 t−4/t−5 혼재는 소스에서 확인).
- `backend/tests/test_goose_screenshot_live.py`가 AC-016 전체 스위트에서 네트워크·브라우저 없이 건너뛰는지 확인하지 않았다.
- D-9의 테스트 파일 60개 중 실제로 값을 단언하는 파일 수는 분류하지 않았다.
- 시장 폭 상승·하락 수가 화면에 어떤 라벨로 보이는지(D-8) 직접 확인하지 않았다.
- 교차 모델 감사(codex/GLM, `mcp__moai__audit_multi`)는 돌리지 않았다. 이 판정은 Claude 단독 감사다.
- 테스트·린트·타입 검사는 실행하지 않았다(plan 단계, 코드 변경 없음).

---

# iter-2 — SPEC Review Report: SPEC-DATA-FRESHNESS-001
Iteration: 2/3
Verdict: FAIL (머스트패스 쪽 실패는 MP-7 결정 게이트 하나뿐이며 의도된 상태다. 그 밖의 남은 결함은 문서 수정으로 닫힌다)
Overall Score: 0.84 (Tier M 통과 기준 0.80, 1회차 0.68 대비 상승 — STOP 신호 없음)

> 작성자의 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 근거는 개정본(spec v0.1.1) `spec.md` 210행, `plan.md` 320행, `acceptance.md` 281행, `research.md` 261행, `progress.md`, `evidence/`와 현재 트리(`WT-data-freshness`, HEAD `96fedf0`, 애플리케이션 파일 무변경)다. 감사 중 명령은 모두 읽기 전용이었다. 운영 DB는 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -I`와 `mode=ro` URI로만 열었다. 이 절 외에는 아무것도 쓰지 않았다.

## iter-2 요약

개정은 1회차 결함 14건을 모두 다뤘다. 13건은 해소됐고 1건(D-9)은 측정과 공개까지는 됐으나 권장안의 전제에 새 문제가 드러났다(N-4). 새 증거 스크립트 4개를 다시 돌려 기록된 출력과 바이트 단위로 같음을 확인했고, A안 창 수치(967·839·791·139)는 별도로 짠 SQL로 다시 재서 같은 값을 얻었다. 점수는 0.84로 기준을 넘는다.

판정을 FAIL로 두는 이유는 두 가지다. 첫째, `plan.md`에 `[NEEDS CLARIFICATION]` 6개(D1~D6)가 그대로 있어 MP-7이 열려 있다. 이것은 사용자 결정 질문이므로 manager-spec이 고칠 결함이 아니고, 오케스트레이터가 사용자에게 물어 닫아야 한다. 둘째, 문서 수정으로 닫을 SHOULD-FIX 4건이 새로 나왔다.

- N-1: Bump 1W 툴팁의 응답 타입이 `frontend/src/api/history.ts`에 있는데, 이 파일이 변경 목록과 허용 목록에 없다.
- N-2: 테마 오래됨(D6)이 업데이트 직후 켜지는 경로가 정해지지 않았다. AC-009의 시각 형식도 운영 값과 다르다.
- N-3: 결정 자료의 "저장 `CHG_1W`" 수치 두 개가 실제로는 일봉으로 재구성한 값이다.
- N-4: D3b 권장안 (ii)의 "기존 단언 1건만 바뀐다"는 전제가 그 테스트의 픽스처와 맞지 않는다.

## iter-2 Regression Check — 1회차 결함 판정

| 결함 | 판정 | 근거 |
|------|------|------|
| D-1 1W 표면 누락 | RESOLVED | `spec.md:161-174`가 종목 4·섹터 5·임계값 1로 다시 나눴다. 미니 히트맵(`:172`), 섹터 버블(`:172`), 종목 버블(`:170`)이 들어갔다. `evidence/w1_surface_inventory.sh`를 다시 돌린 출력이 기록본과 같다(`diff` 무출력). 라벨·필드·생산자·기간 탭 네 축이다. 내가 따로 본 `DataStatusBar`·`ChartCell`에는 1W 값이 없다. 남은 문제는 표면 목록이 아니라 파일 범위(N-1)다. |
| D-2 A안 창 불일치 | RESOLVED | REQ-011(`spec.md:123`)이 "t−5 세션, 수익 구간 5개"로 고정했다. `plan.md:66-78`의 표, AC-011 픽스처(`acceptance.md:159-167`, 기준 11-23, t−4 되돌림 대조 ②), AC-016(`:226`, 11-30→11-23, 967)이 모두 같은 창이다. 내 독립 SQL로 다시 잰 값: 11-30 t−5(11-23) 967, t−4(11-24) 791, 1D 139. 12-01 t−5(11-24) 839. 기록과 같다. |
| D-3 M1이 D5를 앞지름 | RESOLVED | 용어(`spec.md:63`)와 REQ-001(`:91`)이 "전용 신호는 조회·캐시 비움·`refreshTick` 변경을 일으키지 않는다"로 고정했다. `plan.md:50`(B10), `:91`(M1 결정 관문 "없음"), `:108`이 같은 내용이다. AC-001에 M1 커밋 시점 단언과 대조 ③이 있다(`acceptance.md:26,29`). `BumpChart.tsx:81-86`, `RRGChart.tsx:151`, `DataLoadContext.tsx:32-33`의 인용도 HEAD와 맞다. |
| D-4 테마 수집 시각은 이미 보임 | RESOLVED | REQ-007(`spec.md:111-113`)이 "지역 시간 형식 + 캐시 저장 시각 + 출처"라는 실제 차이로 다시 쓰였다. AC-008(`acceptance.md:115-118`)은 원문 ISO가 화면에 없음을 단언하고, 기준 상태에서 RED가 먼저 나야 한다는 조건을 달았다. `ThemeAnalysis.tsx:238-243`, `:25-29`(`saved_at`), `naver_theme_v2/service.py:136,199`(`datetime.now(timezone.utc).isoformat()`)는 HEAD와 맞다. |
| D-5 `fetchStageOverview` 1회 | RESOLVED | AC-003 표가 호출 지점별로 센다(`acceptance.md:50-64`, `fetchStageOverview` 3 = `MarketOverview`·`StockExplorer`·`ChartGrid`). 근거 지도는 `research.md:172-193`. `MarketOverview.tsx:29-33`, `ChartGrid.tsx:100-112`는 HEAD와 맞다. 작은 빈칸은 N-6. |
| D-6 컨테이너 렌더 빈칸 | RESOLVED | AC-010 표(`acceptance.md:137-147`)가 `FilterBar → ReturnFilter`(앱 루트), `BubbleChart → SectorBubbleChart / StockBubbleChart`, `MarketOverview` Mini·Treemap 경로를 각각 렌더한다. 대조 단언에 `BubbleChart`·`FilterBar`가 들어갔다(`:153`). |
| D-7 AC-014 대조 무력 | RESOLVED | 대조를 ②와 ④로 옮겼고, ③은 ①④에서 따라 나온다고 적었다(`spec.md:71`, `acceptance.md:204`). `evidence/f12_criterion_ablation.py`를 다시 돌린 출력이 기록과 같다. 운영 DB에서는 어느 조건을 빼도 19행이라 변별되지 않고, 합성 DB에서는 ②를 빼면 C2가, ④를 빼면 C4가 더 잡힌다. AC-014 픽스처(`acceptance.md:194-199`)는 이 스크립트의 (나)에 R2를 더한 구성과 같다. 참고 O-1. |
| D-8 열린 하위 결정 | RESOLVED | 시장 폭은 "1W 표면 아님"으로 확정했다(`spec.md:191`). 인벤토리 P5에서 프론트 소비처는 `types/market.ts:40` 타입 선언뿐이다(재실행 확인). 차트 셀은 하위 결정 D5-셀로 올렸다(`plan.md:285-287`). AC-003에 `fetchChartData`·`fetchStockMaster` 행이 생겼다(`acceptance.md:62-63`). |
| D-9 D1 테스트 영향 | RESOLVED (측정과 공개) → 후속 N-4 | `evidence/d1_test_impact.py`의 재실행 출력이 기록과 같다(Python 26파일·단언 8, TS 22파일·단언 1). `plan.md:34`(§A.3 예외 1건), `:238`, D3b 표(`:263-266`)에 반영됐다. 골든 비교의 사각을 스스로 적었고(`research.md:139`), 내가 `tests/fixtures/golden/`을 찾아본 결과 종목 단위 1W 키를 담은 골든 파일은 없었다. 다만 권장안 (ii)가 기대는 "기대값 1건 변경"의 실제 모습은 N-4. |
| D-10 D4b 되돌리기 | RESOLVED | `plan.md:201`, `:279` — `git revert`는 코드만 되돌리고, 지운 행은 백업 파일로 복구한다. |
| D-11 `StockExplorer.tsx` 목록 불일치 | RESOLVED | `plan.md:161`(컨테이너), `:173`(D5=A/B)에 들어갔다. 양방향 대조는 아래에 적었다. |
| D-12 REQ 안 한국어 규범·REQ-004 조건 | RESOLVED | REQ 본문과 하위 줄이 영어 GEARS다. 한국어는 "(참고)" 풀이와 화면 문자열("상태 확인 불가")뿐이다. REQ-004는 `Where D5 is decided`로 조건이 붙었다(`spec.md:104`). |
| D-13 인용 정정 | RESOLVED | `research.md:24`가 `registry.py:48`이다. 596·615행은 테스트 전용 옛 경로라고 정정했다(`research.md:64`, `:246`). |
| D-14 AC-016 월요일 기준일 | RESOLVED | `acceptance.md:226`이 기준일 `2026-11-30`, t−5 `2026-11-23`, 참고값 967/139/848로 고정했다. |

정체(같은 결함이 고쳐지지 않고 반복) 없음.

## iter-2 Must-Pass Results

- [PASS] MP-1 REQ 번호: REQ-DFR-001~016 각 1개(직접 셈), AC-DFR-001~016 각 1개. 빈 번호와 중복이 없다.
- [PASS] MP-2 GEARS (요구사항 층에서만 판정): 16개 모두 GEARS다. 예: `spec.md:90` When, `:100` Where+When, `:111` While, `:119` Ubiquitous, `:123` Where+While, `:110` `shall neither…nor`. 한국어 규범 문장은 없어졌다(D-12).
- [PASS] MP-3 머리말: `spec.md:2-13`에 12개 필드가 있다. `version: "0.1.1"`, `updated: 2026-12-02`, `phase: "v0.6.0 target"`. 별칭은 없다. `tier: M`과 `related_specs`는 선택 필드다.
- [N/A] MP-4: 한 저장소의 Python·TypeScript만 다룬다.
- [PASS] MP-5 D7: 본문이 참조하는 SPEC 7개의 상태를 다시 읽었다. SECTOR-GRID-001·SECTOR-UX-001·DAILY-INDEX-001·SECTOR-AGGREGATION-001·TEST-HERMETIC-001·PRICE-BADGES-001은 `completed`, NAVER-THEME-003은 `Implemented`다. BLOCKING은 없다. 다만 SECTOR-GRID-001의 AC-SGR-006-A와 겹치는 문제는 N-4에 적었다.
- [PASS] MP-6 D8: `spec.md`·`plan.md`·`acceptance.md` 모두 `syscall` 0건.
- [FAIL — 결정 게이트, 의도된 상태] MP-7: `plan.md:230,250,256,271,281,307`에 `[NEEDS CLARIFICATION]` 6개, `research.md`에는 0개다. manager-spec이 고칠 결함이 아니다. 오케스트레이터가 `AskUserQuestion`으로 D1~D6과 하위 결정 D3b·D5-셀을 닫고 `plan.md` §G에 기록해야 이 항목이 풀린다. 점수와 무관한 관문이다.

## iter-2 코디네이터 필수 점검 (직접 재확인)

1. **컨테이너 렌더** — PASS. 머리말 규칙(`acceptance.md:11`)이 해당 AC를 001~004, 006, 008~011, 013으로 지정하고, 각 AC에 "렌더 대상" 줄이 있다. AC-010은 9개 표면을 모두 컨테이너 경로로 렌더한다. AC-012도 `MarketOverview`·`SectorAnalysis`를 렌더한다. 남은 빈칸은 D6의 업데이트 직후 전환으로, 렌더 경로가 아니라 시나리오가 빠진 것이다(N-2).
2. **허용 목록 ↔ plan §E 양방향** — 글자 그대로는 PASS, 실질은 FAIL(N-1). `plan.md:146-195`의 표 세 개에 나온 파일을 하나씩 `acceptance.md:236-245` 표와 `:248` 정규식에 대조했다. 한쪽에만 있는 파일은 없다. `CHANGELOG.md`도 양쪽에 있다. 그러나 REQ-009(결정 무관, M4에서 결정 전에 착수 가능)의 Bump 표면은 응답 타입이 `frontend/src/api/history.ts:5-37`(`SectorHistoryWeek`·`SectorHistoryResponse`)에 있다. plan은 새 필드 타입이 `frontend/src/types/*.ts`에 있다고 가정했다(`plan.md:163`). `BumpChart.tsx:7-8`은 이 타입을 `api/history`에서 가져온다. 따라서 Bump에 정의·구간 필드를 붙이려면 두 목록 어디에도 없는 파일을 고쳐야 한다.
3. **F12 정리 스크립트** — PASS. 기본 dry-run, `--apply`일 때만 쓰기, 쓰기 전 백업, 멱등, 조건이 정확히 맞는 행만 지운다(REQ-015, `spec.md:134-135`). 운영 DB 실행은 D4이며 run 단계 검증에 들어가지 않는다(`acceptance.md:212` 금지 확인 grep).
4. **`weekly.py` 변경 시 영향·되돌리기** — PASS. 바꾸지 않는다(`plan.md:28`, `spec.md:185`). D4b=(b)를 고를 때의 영향(`tests/test_weekly_supersede.py`, supersede 범위 확대)과 되돌리기(백업 필수)를 `plan.md:279`에 적었다.
5. **밀폐 검증** — PASS. 픽스처 DB와 합성 DB만 쓰고 개발 서버를 띄우지 않으며, 프론트 테스트는 `npm --prefix frontend run test`, pytest는 `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 격리한다(`acceptance.md:13-15`). 운영 DB는 AC-016의 `mode=ro` 확인에서만 연다.

## iter-2 새 증거 대조 (직접 재실행)

| 증거 | 재실행 결과 | 소스 ↔ 출력 일치 |
|------|-------------|------------------|
| `w1_surface_inventory.sh` | `bash …` 출력 → 기록본과 `diff` 무출력 | 일치. 다만 P1 축이 `1W|1주|'1w'|"1w"`라 라벨 없이 1W를 보이는 표면(지수 카드)은 P2 필드 축(`Chg1w`)으로 잡혔다. 두 축이 서로를 보완한다. |
| `f01_1w_window_t5.py` | 출력이 기록본 2행 이하와 같다 | 일치. 한 가지: `missing_base`는 "t−5 날 행이 없는 종목 수"인데 `plan.md:77-78`은 "기준일 행 없는 종목 0"으로 적었다(N-5). |
| `d1_test_impact.py` | 출력이 기록본과 같다 | 일치. 방법상 `assert` 문 안에 키 이름이 있어야 잡힌다(`tests/test_m6_gap_closure.py:208`처럼 튜플에 키를 담아 반복 단언하는 구조 단언은 빠진다. 구조 단언이라 결론은 안 바뀐다). |
| `f12_criterion_ablation.py` | 출력이 기록본 2행 이하와 같다 | 일치. |
| (독립) A안 창 SQL | 11-30: t−5 967 / t−4 791 / 1D 139. 12-01: t−5 839 | 기록 수치와 같다. |
| (독립) 저장 `CHG_1W` | 주봉 DB의 날짜는 `11-20, 11-27, 12-01`이다. 11-30 행은 이미 12-01로 대체되어 **없다**. 12-01 저장 `CHG_1W` ≥10%는 **230**이다 | 문서의 "저장 1W 244", "월요일 저장 1W 139 = 1D 집합"과 다르다(N-3). |

## iter-2 Category Scores

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.75 | 0.75 | REQ 문장과 결정 관문은 명확해졌다(`spec.md:86`, `plan.md:86-96`). 다만 D1 판단 자료의 "저장 `CHG_1W`" 두 수치가 재구성 값이다(`spec.md:47`, `plan.md:70`, `research.md:103-104`, N-3). A안의 "기준일"이 응답 기준일인지 일봉 최신일인지 정의되지 않았다(`spec.md:123`, N-7). |
| Completeness | 0.85 | 0.75~1.0 사이 | 필수 절과 머리말이 모두 있다. Out of Scope H3 5개(`spec.md:178,183,189,195,201`)에 항목이 있다. 변경 파일에서 `api/history.ts`가 빠졌다(N-1). |
| Testability | 0.80 | 0.75 | AC 16개 모두 명령과 판정 문장이 있고 흐릿한 표현이 없다. AC-009가 운영 형식이 아닌 시각 문자열을 쓰고, 업데이트 직후 전환을 다루지 않는다(N-2). AC-003에 `fetchStockBubble` 행이 없다(N-6). |
| Traceability | 0.95 | 1.0에 가까움 | `spec.md:140-157` 대응표로 REQ 16 ↔ AC 16이 빠짐없이 이어진다. 각 AC 머리글에 REQ 번호가 있다. AC-016의 "전체"는 의도된 보존 AC다. |

평균 0.8375 → 0.84. 1회차 0.68보다 높으므로 STOP 신호는 없다.

## iter-2 Defects Found (structured defect-list)

D2-0. MP-7 — `plan.md:230,250,256,271,281,307` — `[NEEDS CLARIFICATION]` 6개(D1~D6, 하위 결정 D3b·D5-셀 포함)가 열려 있다 — Severity: critical (결정 게이트, 의도된 상태) — Class: blocking (소유자: 오케스트레이터와 사용자, manager-spec 아님) — Required fix: 오케스트레이터가 `AskUserQuestion`으로 결정을 받아 `plan.md` §G에 기록하고 표시를 지운다. 결정 전에는 M2와 REQ-008·010~013에 착수하지 않는다(`plan.md:86-96`).

N-1. `plan.md:160-163`(1W 표시·응답·타입 파일), `acceptance.md:242,248`(허용 목록) — Bump 1W 툴팁(`spec.md:172`, AC-010 `acceptance.md:146`)의 응답 타입이 `frontend/src/api/history.ts:5-37`에 있다. `BumpChart.tsx:7-8`이 여기서 가져온다. plan은 타입이 `frontend/src/types/*.ts`에 있다고 가정했으며 두 목록 어디에도 이 파일이 없다. REQ-009는 결정 무관이라 M4에서 결정 전에 착수하므로, run 단계가 곧바로 범위 위반 또는 blocker를 만난다 — Severity: major (SHOULD-FIX) — Class: blocking (코디네이터 점검 2의 실질) — Required fix: `plan.md` §E "1W 응답 파일" 또는 "관련 프론트 타입" 행과 `acceptance.md` 허용 목록 표 프론트 줄, 정규식에 `frontend/src/api/history\.ts`를 넣는다. 같은 방식으로 다른 1W 응답의 타입 위치도 확인해 적는다(`api/` 아래 타입 선언 파일은 `history.ts`·`stocks.ts`·`themes.ts`뿐이다. `rg -n "^export interface" frontend/src/api`).

N-2. `spec.md:114-115`(REQ-008), `acceptance.md:122-130`(AC-009), `acceptance.md:60`(AC-003 `fetchLastUpdated` 행) — (a) 테마 탭은 탑재 때 한 번 조회된 채 숨어 있다(`spec.md:58`). 그래서 탭이 DB 마지막 업데이트 시각을 언제 다시 읽는지 정하지 않으면, 이 요구의 핵심 상황인 "업데이트 직후 옛 테마 데이터"에서 배지가 켜지지 않는다. 다시 읽으면 AC-003의 `fetchLastUpdated` 기대값 2(`StatusBar`·`DbUpdateButton`)가 3이 되어 AC끼리 어긋난다. AC-009는 고정값 세 개만 보고 데이터 갱신 신호 뒤의 전환을 판정하지 않는다. (b) AC-009의 `last_updated` 예시 `2026-12-01T07:05:02Z`는 운영에 없는 형식이다. 운영 값은 시간대 없는 지역 시각 `2026-12-01T16:05:02.746149`이다(`stock_meta` `MAX(last_updated)`를 `mode=ro`로 직접 읽음, `backend/routers/db.py:73`, `research.md:121`). 수집 시각은 UTC `+00:00` 형식이다. 따라서 문자열 비교로 구현해도 AC-009가 통과할 수 있다 — Severity: major (SHOULD-FIX, D6 종속) — Class: blocking (AC 간 내부 일관성) — Required fix: REQ-008에 "When the data-updated signal is raised, the theme tab shall re-evaluate staleness against the new DB update time without fetching theme data"를 추가한다. 전환에 쓰는 시각의 출처(신호와 함께 전달, 또는 테마 탭의 재조회)를 정하고, 그에 맞춰 AC-003 표에 `ThemeAnalysis` 행을 넣는다. AC-009에 (d) "신호 뒤 배지 켜짐"을 추가하고, Given을 운영 형식(`2026-12-01T16:05:02.746149`, `TZ=Asia/Seoul`)으로 바꾼다. 대조 사례도 하나 넣는다. 예: 테마 기준 시각 `2026-12-01T08:00:00+00:00`(KST 17:00, 업데이트 뒤)은 오래됨이 아니어야 하는데, 문자열 비교면 `"…T16:05…" > "…T08:00…"`이 되어 오래됨으로 잘못 나와 RED가 된다.

N-3. `spec.md:47`, `plan.md:70`, `research.md:102-104` — "월요일 11-30 저장 1W ≥10% 집합 = 1D 집합 139, 완전히 같음"과 "12-01 저장 `CHG_1W` ≥10% 244"는 저장 값의 관측이 아니다. `evidence/f01_1w_definitions.py`의 `mon_1w`는 **일봉** 종가 11-30/11-27로 계산했고, `b`는 일봉 `Change`다. 둘 다 1D이므로 같은 집합은 정의상 당연하다. 244는 일봉 종가 12-01/11-27의 2일 비율이다. 주봉 DB에는 11-30 행이 이미 없고(날짜 `11-20, 11-27, 12-01`), 12-01 저장 `CHG_1W` ≥10%는 230이다(`mode=ro` 직접 측정). 문서 스스로 저장 값과 일봉 2일 비율이 476종목에서 다르다고 적었다(`research.md:113`) — Severity: major (SHOULD-FIX) — Class: blocking (D1 결정 자료의 사실 주장, 교훈 #10) — Required fix: 두 수치를 "일봉 종가로 재구성한 값(저장 `CHG_1W`의 정의 `pct_change(1)`을 일봉에 적용)"으로 라벨을 바꾼다. 월요일 저장 행은 12-01 행으로 대체되어 DB에서 관측할 수 없다고 적는다. 12-01의 실제 저장 값 230을 따로 적는다. 측정 명령도 증거로 남긴다. 예: `select count(*) from stock_prices where Date='2026-12-01' and CHG_1W>=0.10`을 주봉 DB에 `mode=ro`로 실행. "월요일=1D"라는 결론은 정의상 성립하므로 바뀌지 않는다. 관측과 재구성의 구분만 고치면 된다.

N-4. `plan.md:261-268`(D3b 표·권장 (ii)), `plan.md:34`(§A.3), `acceptance.md:168` — 권장 (ii)의 비용 "`tests/test_consumer_dates.py:534` 기대값 1건 변경"이 그 테스트의 구조와 맞지 않는다. 이 단언은 SPEC-SECTOR-GRID-001 AC-SGR-006-A(A-6: `stock_meta.chg_1w`가 부분 주 행이 아니라 정규 대표 바에서 와야 함, 파일 머리말 `:1-11`)의 대조 가드다. 그런데 이 테스트의 일봉 픽스처는 종목당 날짜 **하나**(`_build_daily_db_for_meta`, `:104-122`, `DAILY_DATE` 한 행)뿐이다. D1=A, D3b=(ii)에서 `stock_meta.chg_1w`를 일봉 t−5로 바꾸면 REQ-011에 따라 값이 결측(None)이 된다. 그러면 "기대값을 새 정의로 바꾼다"는 말은 실제로 결측을 기대한다는 뜻이 되고, 부분 주 누출을 잡던 A-6 가드가 무의미해진다. 가드를 살리려면 일봉 픽스처 함수까지 고쳐야 하므로 "1건"이 아니다. 완료된 SPEC의 AC를 무력화한다는 점도 본문에 조정 기록이 없다 — Severity: major (SHOULD-FIX, D1·D3b 종속) — Class: blocking (권장안 전제의 정확성, 검증 무결성 §1.1 4번 면) — Required fix: D3b 표의 (ii) 행에 위 사실을 적는다. 바뀌는 것은 단언 1건과 일봉 픽스처 함수이며, AC-SGR-006-A의 의도를 새 정의에서 어떻게 보존하는지(예: t−5 세션을 갖춘 일봉 픽스처로 "부분 주 행이 아니라 정의된 창에서 왔다"를 대조)를 적는다. 그다음 (i)과 (ii)의 권장을 다시 판단한다. §A.3와 AC-011의 "그 밖의 기존 테스트 변경 0"도 이에 맞춘다. 판단을 위해 run 전에 다음 명령으로 픽스처 날짜 수를 확인할 수 있다: `grep -n "DAILY_DATE" tests/test_consumer_dates.py`.

N-5. `plan.md:77-78` — "기준일 행 없는 종목 0"은 증거 스크립트의 `missing_base`(t−5 날 행이 없는 종목)와 다른 말이다. `research.md:106-107`은 "기준 행 없음 0"으로 맞게 적었다 — Severity: minor — Class: optional — Required fix: "t−5 세션 행이 없는 종목 0"으로 고친다.

N-6. `acceptance.md:50-64`(AC-003 표) — `BubbleChart`는 `fetchStockBubble`도 부른다(`research.md:179`). 준비 조작에 섹터 클릭이 없어 기대값은 0일 것이지만 표에 행이 없다 — Severity: minor — Class: optional — Required fix: `fetchStockBubble | BubbleChart | 0(준비 조작에 섹터 클릭 없음)` 행을 더한다.

N-7. `spec.md:123`(REQ-011), `spec.md:68-70`(용어) — A안의 "reference date"가 응답 기준일(정규 대표 바, `as_of_date`)인지 일봉 DB 최신 날짜인지 정의되지 않았다. 두 날짜가 다르면 1W 구간 끝과 화면 기준일이 어긋난다 — Severity: minor — Class: optional — Required fix: 용어 절에 "기준일 = 그 응답의 `as_of_date`"(또는 의도한 다른 날짜)를 한 줄로 정의한다.

O-1. `spec.md:71`(잔존 행 조건 ①) — 대표 날짜를 ISO 주의 `MAX(Date)`로 정하므로, 어떤 주에 잔존 행 하나만 있으면 그 행이 그 주의 대표 날짜가 되어 ①을 통과하지 못한다(탐지 누락). 운영 DB의 15개 날짜는 모두 정상 대표 날짜가 있는 주에 있어(0/15) 지금은 문제가 없다 — Severity: minor — Class: optional — Required fix: 필요하면 엣지 케이스 절에 "주 전체가 희소한 경우"를 한 줄 적는다. 격자 CG-3 처리와 같게 둔다.

## iter-2 Recommendation

manager-spec이 고칠 것(문서 수정만, 코드 변경 없음):

1. N-1: `frontend/src/api/history.ts`를 `plan.md` §E와 `acceptance.md` 허용 목록 표·정규식에 함께 넣는다.
2. N-2: REQ-008에 신호 뒤 재판정 문장을 넣는다. AC-009에 전환 사례(d)와 운영 형식 시각, 문자열 비교 대조를 넣는다. AC-003 표의 `fetchLastUpdated`·`ThemeAnalysis` 기대값을 그 설계에 맞춘다.
3. N-3: "저장 `CHG_1W`" 수치 두 개를 재구성 값으로 라벨을 바꾼다. 실제 저장 값 230과 측정 명령을 더한다.
4. N-4: D3b (ii)의 비용을 픽스처 사실에 맞게 다시 쓰고, AC-SGR-006-A 의도의 보존 방법을 적은 뒤 권장을 다시 판단한다.
5. 선택: N-5~N-7, O-1.

오케스트레이터가 할 것: D1~D6과 D3b·D5-셀을 사용자에게 물어 닫는다(MP-7). N-4가 D3b 판단 자료를 바꾸므로, 사용자 질문은 N-4 수정 **뒤에** 하는 것이 맞다.

3회차는 위 결함(D2-0, N-1~N-4)만 다시 보는 범위 축소 감사로 충분하다. N-1~N-4가 닫히면 문서 품질 쪽 남은 결함은 선택 항목뿐이다. MP-7까지 닫히면 판정이 PASS로 바뀔 수 있다.

## iter-2 미검증 (Gaps)

- 개정본의 코드 인용은 17곳만 HEAD에서 대조했다(전부 맞음 또는 근소한 차이). 나머지 인용은 1회차 대조 결과를 그대로 믿었다.
- N-4의 "결측이 된다"는 REQ-011의 결측 규칙과 픽스처 구조에서 추론한 것이다. 테스트를 실행해 확인하지는 않았다(plan 단계, 코드 변경 없음).
- N-2(b)에서 문자열 비교 구현이 실제로 선택될지는 알 수 없다. AC가 그런 구현을 거르지 못한다는 점만 확인했다.
- 테스트·린트·타입 검사는 실행하지 않았다.
- 교차 모델 감사(codex/GLM)는 돌리지 않았다. 이 판정은 Claude 단독 감사다.

---

# iter-3 — SPEC Review Report: SPEC-DATA-FRESHNESS-001 (최종)
Iteration: 3/3
Verdict: FAIL (머스트패스 실패는 MP-7 결정 게이트 하나뿐이다. 의도된 상태이며 사용자 결정으로만 닫힌다. 그 밖에 문서 수정으로 닫을 blocking 결함 1건(N3-1, major)과 minor 2건이 새로 나왔다)
Overall Score: 0.86 (Tier M 통과 기준 0.80, 2회차 0.84 대비 상승 — STOP 신호 없음)

> 작성자의 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 근거는 개정본(spec v0.1.2) `spec.md` 215행, `plan.md` 323행, `acceptance.md` 290행, `research.md` 294행, `progress.md`, `evidence/`와 현재 트리(`WT-data-freshness`, HEAD `96fedf0`, `backend my_chart frontend scripts tests` 아래 변경 없음 — `git status --porcelain` 무출력)다. 감사 중 명령은 모두 읽기 전용이었다. 운영 DB는 증거 스크립트 재실행 때만 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -I`와 `mode=ro` URI로 열렸다. 합성 확인은 세션 스크래치 디렉터리의 임시 DB에서만 했다. 이 절 외에는 아무것도 쓰지 않았다.

## iter-3 요약

2회차 결함 8건(N-1~N-7, O-1)은 모두 해소됐다. 새 증거 스크립트 2개(`n3_stored_chg1w`, `o1_sparse_only_week`)를 다시 돌린 출력은 기록본과 같았고(머리줄 제외 `diff` 무출력), 2회차 증거 `f01_1w_window_t5`·`f12_criterion_ablation`도 여전히 같다. 허용 목록과 `plan.md` §E는 양방향으로 맞는다.

다만 D3b 권장안을 (i)로 뒤집은 근거, 즉 "(i)은 SQL 문자열 단언 1건만 바꾼다"가 사실과 다르다. 기존 테스트 `backend/tests/test_minervini_template.py`가 자기 `stock_meta` 표를 만든 뒤 `chg_1w_min` 필터로 스크린을 실행하는데, 필터 열을 새 열로 바꾸는 것을 흉내 내자 `OperationalError: no such column`으로 깨졌다(N3-1). 이 파일은 변경 목록에도 허용 목록에도 없다. 그 밖에 테마 오래됨 재판정이 D5=C와 부딪치는 문장(N3-2)과 테마 "기준 시각"이 두 필드 중 무엇인지 정하지 않은 점(N3-3)이 minor로 남는다.

## iter-3 Regression Check — 2회차 결함 판정

| 결함 | 판정 | 근거 |
|------|------|------|
| D2-0 MP-7 결정 게이트 | OPEN (의도된 상태) | `plan.md:232,252,258,273,283,309`에 `[NEEDS CLARIFICATION]` 6개가 그대로 있다(`grep -c` = 6, `research.md` 0). 사용자 결정 사항이라 manager-spec이 고칠 대상이 아니다. 세 회차 내내 같은 상태지만 "진전 없음" 정체가 아니라 설계상 열어 둔 질문이다. |
| N-1 `api/history.ts` 누락 | RESOLVED | `plan.md:160`에 행이 생겼고(M4, `SectorHistoryWeek`·`SectorHistoryResponse`, `history.ts:5-37`), 허용 목록 표(`acceptance.md` 프론트 행 `frontend/src/api/{themes,history}.ts`)와 정규식(`frontend/src/api/(themes|history)\.ts$`)에 들어갔다. `plan.md:165`가 `api/` 아래 응답 타입 파일 네 개 중 1W 타입은 `history.ts`뿐이라고 적었다. `types/chart.ts`(`plan.md:154`)는 `types/*.ts` 와일드카드와 정규식 `frontend/src/types/[A-Za-z]+\.ts$`로 덮인다. |
| N-2 테마 오래됨 경로·형식 | RESOLVED (파생 결함 N3-2, N3-3) | REQ-008 하위 줄(`spec.md:117-120`)이 ① 시점 비교(시간대 없는 값은 서버 지역 시각, 오프셋 있는 값은 그 오프셋), ② 신호 뒤 탭 가시성과 무관한 재판정(테마 조회 없음), ③ 읽기 실패 시 표시 없음을 정했다. 근거 인용 `meta_service.py:292` `datetime.now().isoformat()`, `naver_theme_v2/service.py:136,199`는 HEAD와 맞다. AC-009(`acceptance.md`)는 운영 형식 값과 `TZ=Asia/Seoul`로 (a)~(e)를 정했다. 손으로 검산: (a) 11-28 17:00 KST < 12-01 16:05 → 오래됨, (b) 11-27 16:00 < 11-28 17:00 → 아님, (d) 시점으로는 테마 12-01 17:00 KST가 업데이트 16:05보다 늦어 아님, 문자열로는 `"…T16:05…" > "…T08:00…"`라 오래됨 — 대조 ②가 실제로 (d)를 RED로 만든다. 대조 ①(방향 뒤집기)은 (a)(b)를, ③(구독 제거)은 (e)를 RED로 만든다. AC-003 `fetchLastUpdated` 행은 A 3(`StatusBar`·`DbUpdateButton`·`ThemeAnalysis`), B ✱2, D6 미채택 시 2/1로 고쳐졌고 AC-009(e)의 "추가 호출 1"과 맞는다. |
| N-3 저장 값 vs 재구성 | RESOLVED | `spec.md:48`, `plan.md:66-79`, `research.md:106-113`이 139·244를 "일봉 재구성"으로, 저장 값을 230으로 적었다. `evidence/n3_stored_chg1w.py`를 읽어 보니 (2)는 주봉 DB `CHG_1W` 열을 그대로 세고, (3)(4)는 일봉 종가 비율로 재구성한다 — 라벨과 코드가 맞다. 재실행 출력: 주봉 11-30 행 0, 저장 ≥10% 230/2537, 재구성 244, 11-30 재구성 139 = `Change` 139(집합 동일), 불일치 476(저장만 4, 재구성만 18). 기록본과 같다. "재구성이므로 같은 것이 당연하다"는 서술도 정직하다. 저장 정의 인용 `my_chart/price.py:154-156` `pct_change(p)`는 HEAD와 맞다. |
| N-4 D3b (ii) 비용 | RESOLVED (권장 뒤집기에서 새 결함 N3-1) | D3b 표(`plan.md:268`)의 (ii)가 픽스처 사실을 바로 적었다: 일봉 픽스처는 종목마다 `DAILY_DATE` 한 행뿐이고(`tests/test_consumer_dates.py:50`, `:118` 확인), 주봉 `_row`(`:80`)는 `CHG_1M` 0.05를 두 날짜에 같게 넣는다(확인). 가드 의도를 `chg_1m`으로 옮기는 방법과 대조 두 개(교훈 #9)도 적었다. `meta_service.py:339`가 `chg_1m`을 주봉에서 읽는 것도 맞다. §A.3(`plan.md:34`), AC-011 D3b 연결, AC-016 예외 문장이 (ii)의 "픽스처 함수 두 개"로 맞춰졌다. 그러나 새 권장 (i)의 비용이 틀렸다 → N3-1. |
| N-5 "기준일 행 없는 종목" | RESOLVED | `plan.md:76-77`이 "t−5 세션 행이 없는 종목 0"으로 바뀌었다. 옛 문구 `grep` 무결과. |
| N-6 `fetchStockBubble` 행 | RESOLVED | AC-003 표에 행이 생겼다. 기대값 0(A), 보조 상황 1. 근거 `BubbleChart.tsx:52-58`(`enabled: active && view === 'stock' && selectedSector !== null`)과 `:68`(`setView('stock')`)을 HEAD에서 확인했다. |
| N-7 기준일 정의 | RESOLVED | `spec.md` §1.4 "기준일(종목 1W, A안)" = 일봉 DB 시장 거래일 달력의 마지막 날짜, `as_of_date`와 다를 수 있고 그때 구간 날짜가 실제 종료일을 보인다. REQ-011 하위 줄(`spec.md:129`), `plan.md:128`, AC-011 "기준일" 줄과 보조 상황(`12-01` 행 추가)이 같은 정의다. |
| O-1 주 전체가 희소한 주 | RESOLVED | `spec.md` §1.4 잔존 행 정의, `plan.md:134`, `research.md:34,51`, 엣지 케이스(`acceptance.md:271`)가 "①의 대표 날짜 = CG-1 후보 전체(격자 날짜 + CG-3 배제 날짜), 그래서 그 행은 탐지되지 않고 지우지 않는다"로 정했다. `evidence/o1_sparse_only_week.py`는 저장소의 `compute_weekly_grid`를 그대로 import해 임시 DB에서 돌리며, 재실행 출력이 기록과 같다(①=False, 격자 배제 `('2026-10-28', 1)`, 대안 기준(격자 날짜만)이면 탐지됨=True). `weekly_grid.py:117-131`을 읽어 보니 `kept`(=`dates`)와 `exclusions`의 합이 정확히 `rep_sorted`(ISO 주별 `MAX(Date)` 전체)라 `plan.md:134`의 "합친 집합 = CG-1 후보 전체"가 성립한다. |

## iter-3 새 결함 탐색 (회귀)

### D3b 권장 (i) — 기존 테스트 비용 재측정 (N3-1)

SPEC은 (i)의 비용을 "`tests/test_screen_service.py:114` SQL 문자열 단언 1건"으로 적고, 자체 `stock_meta`를 만드는 테스트(`tests/test_screen_codes_filter.py:34`, `tests/test_api.py:73`)는 "`chg_1w_min`을 쓸 때만 영향 — 추정"이라고 했다(`plan.md:267`, `research.md:148,152`).

프로브:

```
grep -rln "chg_1w_min" tests backend/tests
→ tests/test_screen_service.py, backend/tests/test_minervini_template.py, backend/tests/test_screen_patterns_limit.py
```

`test_screen_patterns_limit.py:49`는 `None`을 넣을 뿐이고, SPEC이 이름 붙인 두 파일은 `chg_1w_min`을 쓰지 않는다(`grep` 무결과). 남는 것은 `backend/tests/test_minervini_template.py:668-681` `TestGroupD_Regression.test_existing_chg_filters_unchanged`다. 이 테스트는 `_create_full_meta_db`(`:73-82`, 고정 열 목록의 `CREATE TABLE stock_meta`)로 표를 만들고 `screen_stocks(ScreenRequest(chg_1w_min=1.0), db_path)`를 실제로 실행한다.

흉내 실험(저장소 무수정, 스크래치 임시 DB, `_build_where`의 반환 문자열만 `chg_1w >= ?` → `chg_1w_t5 >= ?`로 바꿈):

```
fixture has chg_1w: True | has chg_1w_t5: False
baseline: 10 items
D3b=(i) simulated: OperationalError no such column: chg_1w_t5
```

`screen_stocks`는 이 예외를 잡지 않는다. 따라서 (i)을 고르면 SPEC 밖의 기존 테스트 파일 하나가 더 바뀌어야 한다(픽스처 `_create_full_meta_db`에 새 열 추가). 이 파일은 `plan.md` §E 결정 종속 표에도, 허용 목록 표·정규식에도 없다. AC-016("기존 테스트는 수정 0, 예외는 D3b 표가 정한 파일 하나")과 §A.3도 이 경로에서 그대로는 지켜지지 않는다. §A.3의 "blocker로 보고하고 SPEC 개정"이 run 단계에서 잡아 주긴 하지만, 사용자에게 보여 줄 D3b 비교표의 비용이 틀린 것이 문제다. (i)과 (ii)의 실제 비용 차이는 SPEC이 말한 것보다 작다.

나머지 (i) 서술은 맞다. 화면 1W는 `stock_meta.chg_1w`가 아니라 주봉 DB `CHG_1W`를 직접 읽는다(`stage_service.py:181`, `sector_advanced.py:654`, `market_service.py:48-62`). 그래서 필터만 새 열로 옮기면 "기존 열은 어떤 화면·필터도 읽지 않는다"가 성립한다. 스크린 SELECT에 `chg_1w`가 없다는 것도 맞다(`screen_service.py:184-188`. `research.md:152`의 `:183-188`은 `query = f"""` 줄을 포함한 범위로 실질 차이 없음). D3=drop과 (i)은 충돌하지 않는다 — drop은 응답·화면의 이전 값을 없애는 것이고, (i)의 기존 열은 표시되지 않는 저장 열로만 남는다(`plan.md:263` "D3=drop이면 이전 값은 응답에 없다").

### 테마 재판정과 D5=C (N3-2)

REQ-008 둘째 하위 줄은 신호가 나면 테마 탭이 DB 업데이트 시각을 **자동으로** 다시 읽으라고 한다. 이 요구는 D6에만 걸려 있고 D5와 무관하다. 그런데 REQ-016(`spec.md`, D5=C)은 "D5=A와 같은 범위를 재조회하는 조작을 보이고 **자동으로는 재조회하지 않는다**"이고, v0.1.2에서 D5=A 범위(AC-003 표)에 `ThemeAnalysis`의 `fetchLastUpdated` 1회가 들어갔다. 용어 정의(`spec.md` §1.4 "데이터 갱신 신호")도 "재조회와의 연결은 결정 D5에 따른다"라고 한다. D5=C·D6 채택 조합에서는 두 요구가 서로 반대 방향이다. AC-003은 A·B 열만 있고 AC-004(c)는 C를 "지금 갱신 뒤 AC-003을 따른다"로만 적어, C에서 `fetchLastUpdated`가 신호 때 1인지, "지금 갱신" 뒤 1인지, 합해 2인지 정해지지 않는다.

### 테마 "기준 시각"의 필드 (N3-3)

§1.4는 "기준 시각(테마)"을 두 값, 캐시 저장 시각 `saved_at`과 수집 시각 `metadata.collected_at`으로 정의한다. REQ-008과 D6 규칙 (i), AC-009는 "테마 데이터의 기준 시각"과 비교하라고만 한다. `saved_at`은 브라우저가 캐시에 쓸 때의 `new Date().toISOString()`(`ThemeAnalysis.tsx:49`)이라, 업데이트 전에 수집됐지만 업데이트 뒤에 캐시에 저장된 데이터는 `saved_at` 기준으로는 신선하고 `collected_at` 기준으로는 오래됐다. 구현자에 따라 결과가 갈린다. AC-009 픽스처도 어느 필드에 값을 넣는지 말하지 않는다.

## iter-3 Must-Pass Results

- [PASS] MP-1 REQ 번호 일관성: REQ-DFR-001~016이 빠짐·중복 없이 있다(문서 순서는 001~005, 016, 006~015. 016이 D5 묶음 끝에 놓였을 뿐 번호는 연속). AC-DFR-001~016도 같다. (요구 계층에서 판정)
- [PASS] MP-2 GEARS 형식: REQ 16개가 모두 `Where … , when/while … the <subject> shall …` 또는 ubiquitous 형식이다. v0.1.2에서 바뀐 REQ-008 하위 줄(`spec.md:117-120`)과 REQ-011 하위 줄(`:129-130`)도 `The tab shall …`, `a stock … shall have …`, `A missing 1W shall …` 형식이다. 한국어는 "(참고)" 풀이뿐이다. AC는 Given-When-Then이며 이 항목에서 채점하지 않았다(요구 계층에서 판정).
- [PASS] MP-3 프런트매터: `spec.md:2-13` — `id`, `title`, `version: "0.1.2"`(따옴표 문자열), `status: draft`, `created`/`updated` `2026-12-02`, `author`, `priority: P1`, `phase`, `module`, `lifecycle: spec-anchored`, `tags`(쉼표 구분 문자열) 12개 모두 있다. `tier: M`. 거부되는 별칭 없음.
- [N/A] MP-4 언어 중립성: 단일 프로젝트(Python 백엔드 + TypeScript 프론트) 범위 SPEC이다.
- [PASS] MP-5 D7 교차 SPEC: 참조 SPEC의 상태는 2회차와 같다(SECTOR-GRID-001·SECTOR-UX-001·DAILY-INDEX-001·SECTOR-AGGREGATION-001·TEST-HERMETIC-001·PRICE-BADGES-001 completed, NAVER-THEME-003 Implemented). retired/superseded/archived 없음 — BLOCKING 없음.
- [PASS] MP-6 D8 교차 플랫폼: 본문에 `syscall` 없음.
- [FAIL] MP-7 결정 게이트: `plan.md`에 `[NEEDS CLARIFICATION]` 6개(D1~D6). **머스트패스 실패는 이것 하나뿐이다.** 의도된 상태이며 오케스트레이터가 사용자 결정으로 닫아야 한다.

## iter-3 코디네이터 필수 점검

1. 컨테이너 렌더 AC: 유지. AC 16개 중 "렌더 대상" 줄 14개, AC-010의 `FilterBar → ReturnFilter`·`BubbleChart` 경로도 그대로다. AC-009는 "앱 루트에서 테마 탭 진입", (e)는 숨은 채 탑재된 테마 탭을 전제로 한다.
2. 허용 목록 ↔ `plan.md` §E 양방향: §E 표에서 경로를 뽑아(72개 언급, 표 첫 열 48개) 허용 목록 표와 대조했다. 한쪽에만 있는 변경 파일은 없다. §E에만 보이는 `backend/services/progress_store.py`(`:108`)와 `scripts/spec_checks/capture_value_leaders_baseline.py`(`:102`)는 변경 대상이 아니라 근거 인용이다. `frontend/src/types/chart.ts`는 와일드카드로 덮인다. **양쪽 모두에 빠진 파일 하나**: D3b=(i)에서 바뀌어야 하는 `backend/tests/test_minervini_template.py`(N3-1).
3. F12 정리 스크립트: 유지. `plan.md:133`(기본 dry-run, `--apply`일 때만 쓰기, 쓰기 전 백업, 멱등), `:203`(run 단계에서 운영 DB 실행 없음, 백업으로 복구), D4 절차(`:276-278`).
4. `weekly.py` 변경 시 영향: 유지. `plan.md:28`(손대지 않음, D4b=(b)면 SPEC 개정 뒤), `:281`(`tests/test_weekly_supersede.py` 영향, 적재 영향).
5. 밀폐 검증: 유지. 프론트 검증 명령은 `npm --prefix frontend run test`(acceptance.md 16곳), 저장소 루트 `vitest` 없음. 새 AC-009는 `TZ=Asia/Seoul`로 시간대를 고정한다. 운영 DB는 `mode=ro`와 실행 전후 sha256 비교(AC-016).

## iter-3 새 증거 대조

| 증거 | 소스 ↔ 기록 | 재실행 |
|------|-------------|--------|
| `n3_stored_chg1w.py`/`.txt` | (1) 주봉 최신 날짜·11-30 행 수, (2) 주봉 `CHG_1W` 열 그대로, (3)(4) 일봉 종가 비율 재구성, (5) 불일치 수. 출력 라벨(`stored`, `reconstruction`)이 코드와 맞다. 지수 행 제외, 두 DB 모두 `mode=ro` URI | `diff` 무출력(머리줄 제외) |
| `o1_sparse_only_week.py`/`.txt` | 임시 디렉터리 합성 DB, 저장소 `compute_weekly_grid` import, ①~④를 `f12_criterion_ablation`과 같은 방식(CG-3 적용 전 대표)으로 계산 | `diff` 무출력(머리줄 제외, `pkg_resources` 경고 줄 포함 동일) |
| `f01_1w_window_t5`, `f12_criterion_ablation` (2회차) | — | 여전히 같음 |

## iter-3 Category Scores

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.80 | 0.75 | N-7(기준일)·O-1(대표 날짜 범위)이 정의됐다. 남은 모호함: 테마 기준 시각이 두 필드 중 어느 것인지(N3-3), D5=C에서 테마 재판정이 자동인지(N3-2). 합리적인 엔지니어가 다르게 구현할 수 있는 지점이 두 곳 |
| Completeness | 0.90 | 1.0에 근접 | 필수 절·프런트매터 완전, Out of Scope H3 5개 유지. 허용 목록에서 빠진 파일 1개(N3-1) |
| Testability | 0.85 | 0.75~1.0 | AC-009가 (a)~(e)와 대조 세 개로 이진 판정 가능해졌다. AC-003이 호출 지점별 계수를 유지한다. D5=C의 `fetchLastUpdated` 기대값이 없다(N3-2). (i) 경로에서 AC-016 "기존 테스트 수정 0, 예외 1파일"이 그대로는 성립하지 않는다(N3-1) |
| Traceability | 0.95 | 1.0에 근접 | REQ 16개 모두 AC가 있고, AC 16개 모두 존재하는 REQ를 가리킨다. REQ-008 ↔ AC-009 ↔ AC-003 `fetchLastUpdated` 행이 연결됐다 |

종합 0.86. 2회차 0.84보다 높아 STOP 신호는 없다. Tier M 기준 0.80을 넘는다. 판정이 FAIL인 이유는 MP-7 하나다.

## iter-3 Defects Found

D3-0. MP-7 — `plan.md:232,252,258,273,283,309` — `[NEEDS CLARIFICATION]` 6개(D1~D6, 하위 D3b·D5-셀 포함) — Severity: critical(결정 게이트, 의도된 상태) — Class: blocking — Required fix: 오케스트레이터가 사용자에게 묻고 결정값을 `plan.md` §G와 `progress.md`에 기록한 뒤 표시를 지운다. manager-spec의 문서 결함이 아니다.

N3-1. `plan.md:267`(D3b 표 (i) 행), `plan.md:270`(권장 근거), `spec.md:81`(D3 행 "기존 단언 1건 변경"), `research.md:148,152-153`, `plan.md:34`(§A.3), `plan.md:181`(결정 종속 표), `acceptance.md` 허용 목록 표·정규식, AC-011 D3b 연결 줄, AC-016 예외 문장 — D3b=(i)이면 `backend/tests/test_minervini_template.py:668-681`(`test_existing_chg_filters_unchanged`)이 자체 픽스처 `_create_full_meta_db`(`:73-82`)에 새 열이 없어 `OperationalError`로 깨진다(흉내 실험으로 관측). (i)의 비용은 "SQL 문자열 단언 1건"이 아니라 "단언 1건 + 다른 테스트 파일의 픽스처 함수 1개"다. 권장을 (ii)→(i)로 뒤집은 근거가 이 비용 비교였다 — Severity: major — Class: blocking — Required fix: (i) 행의 비용을 두 파일로 고치고 "추정" 문장을 이 관측으로 바꾼다. 권장을 다시 판단한다(비용 차이가 줄었음을 적는다). `backend/tests/test_minervini_template.py`를 `plan.md` §E 결정 종속 표, 허용 목록 표, 정규식에 "(i) 종속"으로 넣는다. §A.3, AC-011, AC-016의 "기존 테스트 파일 하나" 문장을 (i)에서 두 파일로 고친다. D3b 질문을 사용자에게 하기 **전에** 고쳐야 한다.

N3-2. `spec.md` REQ-008 둘째 하위 줄 ↔ REQ-016, §1.4 "데이터 갱신 신호" 정의, AC-003 표(C 열 없음), AC-004(c) — D5=C·D6 채택 조합에서 REQ-008은 신호 뒤 자동 재조회(`fetchLastUpdated`)를 요구하고, REQ-016은 D5=A 범위(이제 `ThemeAnalysis`의 `fetchLastUpdated` 포함)를 자동으로 재조회하지 말라고 한다. C에서의 기대 호출 수가 정의되지 않았다 — Severity: minor — Class: blocking(내부 일관성) — Required fix: REQ-016과 §1.4에 "테마 탭의 DB 업데이트 시각 재조회(REQ-008)는 D5와 무관하게 신호 때 한 번 일어난다"는 예외를 적고, AC-004(c) 또는 AC-003에 D5=C의 `fetchLastUpdated` 기대값(신호 때 `DbUpdateButton` 1 + `ThemeAnalysis` 1, "지금 갱신" 뒤 추가 몇 회)을 한 줄 적는다.

N3-3. `spec.md` §1.4 "기준 시각(테마)"(두 값), REQ-008 본문, `plan.md` D6 규칙 (i), AC-009 Given — 오래됨 판정에 쓰는 테마 기준 시각이 `metadata.collected_at`인지 `saved_at`인지 정해지지 않았다. 캐시 데이터에서는 두 값의 판정이 갈린다(`saved_at`은 `ThemeAnalysis.tsx:49` `new Date().toISOString()`) — Severity: minor — Class: blocking(단일 해석) — Required fix: REQ-008에 "기준 시각 = `metadata.collected_at`"(또는 의도한 필드)을 한 줄로 정하고, AC-009 Given에 그 필드 이름을 적는다. 원하면 캐시 저장 시각이 업데이트 뒤이고 수집 시각이 앞인 경우를 (f)로 더한다.

O3-1. `research.md:152` `screen_service.py:183-188` vs `plan.md:267` `:184-188` — 같은 SELECT의 인용 범위가 한 줄 다르다. 실질 차이 없음 — Severity: minor — Class: optional — Required fix: 하나로 맞춘다.

O3-2. REQ-008 첫째 하위 줄 — `2026-12-01T16:05:02.746149`처럼 소수점 6자리 시간대 없는 문자열은 브라우저 엔진에 따라 `Date` 파싱 결과가 다를 수 있다. 파싱 실패가 "읽을 수 없음"(표시 없음)으로 조용히 접히면 표시가 영영 켜지지 않는다 — Severity: minor — Class: optional — Required fix: 필요하면 AC-009에 "파싱 불가 문자열 → (c)와 같은 처리" 사례를 더하거나, 백엔드가 오프셋을 단 값을 내도록 run 단계 설계 메모로 남긴다.

## iter-3 결함 전체 이력 (3회 최종 에스컬레이션용)

| 회차 | 결함 | 결과 |
|------|------|------|
| 1 | D-1~D-14 (14건) | 2회차에 13건 해소, D-9 → N-4 |
| 1~3 | MP-7 결정 게이트 D1~D6 | 세 회차 모두 열림 — 의도된 사용자 결정 질문. 정체(진전 없음)로 보지 않는다 |
| 2 | N-1~N-4 (SHOULD-FIX), N-5~N-7·O-1 (minor) | 3회차에 8건 모두 해소 |
| 3 | N3-1 (major, blocking), N3-2·N3-3 (minor, blocking), O3-1·O3-2 (optional) | 열림 |

점수 추이: 0.68 → 0.84 → 0.86. 하락이 없어 STOP 신호는 내지 않는다.

## iter-3 Recommendation

3회차 한도에 닿았으므로 오케스트레이터가 사용자에게 다음 셋 중 하나를 묻는 것이 규칙이다.

1. **결함 수정 후 결정 질문(권장 순서)**: manager-spec이 N3-1~N3-3을 문서만 고쳐 닫는다(코드 변경 없음, 범위가 작다). 그 뒤 오케스트레이터가 D1~D6과 D3b·D5-셀을 사용자에게 묻는다. N3-1이 D3b 비교표를 바꾸므로 순서가 중요하다. 결정이 기록되면 MP-7이 닫힌다. 확인 감사는 N3-1~N3-3과 결정 기록 반영만 보는 범위 축소 감사로 충분하다(사용자가 4회차를 허용하는 경우).
2. **부채를 안고 통과(PASS-with-debt)**: 문서 품질 점수는 이미 기준을 넘는다. N3-1~N3-3을 부채로 기록하고 결정만 받아 run 단계로 간다. 이때 N3-1은 §A.3의 "blocker로 보고 후 SPEC 개정" 경로로 run 단계에서 다시 나타날 것이 예상된다.
3. **범위 축소**: 결정 없이도 진행 가능한 M1(신호·실패 문구)·M3 일부·M5(정리 스크립트)·REQ-009를 먼저 떼어 내는 방법이다. 결정 의존 부분이 많아 이 SPEC에는 이득이 작다.

## iter-3 미검증 (Gaps)

- N3-1은 `screen_stocks` 호출 경로를 흉내 낸 실험으로 관측했다. 실제 (i) 구현(새 열 이름, `meta_service`의 표 생성·이전 방식)에서 같은 실패가 나는지는 구현 전이라 확인하지 못했다. 다만 새 열을 필터가 읽는 한 고정 열 픽스처에서 실패하는 구조는 같다.
- (i)에서 `meta_service.rebuild_stock_meta`의 레거시 표 이전 테스트(`backend/tests/test_minervini_template.py:469-520`, `tests/test_meta_service.py`)가 새 열과 어떻게 맞물리는지는 보지 않았다.
- 개정본 코드 인용은 이번에 12곳을 HEAD에서 대조했다(`price.py:154-156`, `meta_service.py:292,339`, `BubbleChart.tsx:52-58,68`, `ThemeAnalysis.tsx:49,239-242`, `naver_theme_v2/service.py:136,199`, `test_consumer_dates.py:50,80,118`, `screen_service.py:100-102,184-188`, `weekly_grid.py:117-131`). 전부 맞았다. 나머지는 앞 회차 대조를 믿었다.
- 테스트·린트·타입 검사는 실행하지 않았다(plan 단계, 코드 변경 없음).
- 교차 모델 감사(codex/GLM)는 돌리지 않았다. 이 판정은 Claude 단독 감사다.

---

# iter-4 (범위 축소) — SPEC Review Report: SPEC-DATA-FRESHNESS-001
Iteration: 4 (사용자가 3회 상한을 넘겨 허용한 범위 축소 감사)
Verdict: FAIL (머스트패스 7개는 모두 통과하거나 해당 없음이다. MP-7은 이번에 닫혔다. 판정을 FAIL로 두는 이유는 문서 수정 두세 문장으로 닫히는 blocking 결함 N4-1(major) 하나다. 차트 셀 AC가 현재 코드의 재탑재 조회와 맞지 않는다)
Overall Score: 0.88 (Tier M 통과 기준 0.80, 3회차 0.86 대비 상승 — STOP 신호 없음)

> 작성자의 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 범위는 코디네이터가 정한 두 가지다: (a) 사용자 결정이 문서에 어떻게 반영됐는지, (b) 3회차 결함 N3-1~N3-3, O3-1, O3-2가 닫혔는지. 바뀌지 않은 내용은 다시 감사하지 않았다. 근거는 `git diff 848e84d -- .moai/specs/SPEC-DATA-FRESHNESS-001/`(5개 파일, +381/−324)로 본 v0.2.0 작업 트리, 현재 코드(HEAD `848e84d`, 애플리케이션 파일은 `96fedf0`과 같음), t38 plan(`/Users/byunjungwon/orca/workspaces/my_chart/t38/.moai/specs/SPEC-THEME-TAGS-001/plan.md`, 읽기만 함)이다. 명령은 모두 읽기 전용이었다. 증거 재실행은 임시 디렉터리만 썼고, 프로젝트 픽스처 DB는 `mode=ro`로만 열었다.

## iter-4 요약

사용자 결정 9개 항목(D1~D6, D3b·D4a·D4b·D5-셀)은 코디네이터가 전한 결정 문장과 어긋남 없이 기록됐다. `[NEEDS CLARIFICATION]`은 다섯 문서 모두에서 0개다. 고르지 않은 가지의 조건부 REQ·AC는 남아 있지 않고, 각 AC의 기대값은 하나다. 허용 목록 표·정규식과 `plan.md` §E는 양방향으로 같으며, 지운 파일 4개는 정규식에 걸리지 않는다. 3회차 결함 5건은 모두 닫혔다.

남은 문제는 하나가 크다. REQ-016과 AC-DFR-006 (a)는 "1페이지로 돌아온 뒤 셀마다 신호 이후 정확히 1회"를 요구한다. 그런데 그리드는 현재 페이지 셀만 그리고(`useChartGrid.ts:21` `flatStocks.slice`), 셀은 탑재될 때마다 차트를 조회한다(`ChartCell.tsx:213`, 효과 의존성 `[stock.code, timeframe]` `:281`, `api/chart.ts`에 캐시 없음). 그래서 페이지를 다녀오면 1페이지 셀은 다시 탑재되어 한 번 더 조회한다. 지금 문서대로라면 올바른 구현이 이 AC에서 실패하거나, 문서 어디에도 설계되지 않은 탑재 간 캐시를 새로 만들어야 한다(N4-1).

## iter-4 점검 1 — MP-7과 결정 기록

- `grep -rn "NEEDS CLARIFICATION" spec.md plan.md acceptance.md research.md progress.md` → 무출력. MP-7 PASS.
- 결정 문장 대조(코디네이터 전달 문장 → 문서 위치):

| 결정 | 문서 기록 | 판정 |
|------|-----------|------|
| D1=A `trading_days_5`(일봉), 지수 일봉 행 없으면 결측 | `spec.md` §2 D1 행, REQ-011 셋째 하위 줄과 (참고), `plan.md` §G D1 | 일치 |
| D2=label, `sector_metrics.py` 무변경 | §2 D2, REQ-012와 (참고), `plan.md` §A.3·§G D2, AC-012 `git diff --quiet BASE -- my_chart/analysis/sector_metrics.py` | 일치 |
| D3=drop | §2 D3, REQ-013, AC-013 | 일치 |
| D3b=(i), 승인 테스트 변경: `tests/test_screen_service.py` SQL 문자열 단언 + `backend/tests/test_minervini_template.py` 픽스처 열 | §2 D3b, `plan.md` §G D3b ①②(픽스처 `_create_full_meta_db`에 열 추가, 단언 변경 없음), AC-011 "D3b=(i) 연결", AC-016 예외 문장, 허용 목록 "기존 테스트(D3b=(i) 승인)" 행 | 일치 |
| D4a 스크립트만, 운영 실행 없음 | §2 D4a, REQ-015 하위 줄 "shall not be executed against the production database as part of this SPEC" | 일치 |
| D4b=(a) `weekly.py` 무변경 | §2 D4b, REQ-015 (참고), `plan.md` §G D4b, 정규식 비포함 확인 | 일치 |
| D5=A 테마 외 전부 | §2 D5, REQ-003 "every screen except the theme analysis tab", `plan.md` §G D5 표 | 일치 |
| D5-셀=(a) 보이는 셀만 | §2, §1.4 "보이는 차트 셀" 정의(`spec.md:68`), REQ-016 | 일치(숨은 셀 처리 추가는 점검 4-(i)) |
| D6 문구 + 조건부 배지, 규칙 (i) `last_updated` > `metadata.collected_at`, 파싱 실패 = 읽기 실패 | §2 D6, §1.4 "오래됨", REQ-008 둘째·여섯째 하위 줄("cannot be read, or … cannot be parsed … shall not show the staleness badge"), AC-009 (f) | 일치 |

- `progress.md` `decisions_resolved` 줄도 같은 값이다.

## iter-4 점검 2 — 고르지 않은 가지 제거

- `spec.md`·`acceptance.md`에서 `D1=B|D1=C|D5=B|D5=C|D2=align|D3=keep|D3b=(ii)|D4b=(b)|미채택|Where D|✱|안내 띠|지금 갱신`을 찾으면 HISTORY 행과 Out of Scope 문장(`spec.md:221-225`, 만들지 않는다는 서술)뿐이다. REQ 16개 중 `Where <결정>` 조건이 남은 것은 없다.
- `plan.md`에서는 §G "버린 것"과 §E "v0.1.3에서 지운 행" 표에만 남는다. `research.md`의 잔존 언급은 조사 당시 기록이며 머리말에 "결정 상태(0.2.0)" 문단이 더해졌다.
- AC 기대값: AC-003 표는 A 열 하나다. `fetchLastUpdated` 3(`StatusBar`·`DbUpdateButton`·`ThemeAnalysis`), `fetchChartData` 0(신호 시점 활성 탭이 섹터 분석이라 보이는 셀 없음, 셀 계수는 AC-006). "0 또는 1" 행(숨은 하위 탭)은 "활성화 뒤 누계 정확히 1"이라는 판정 규칙이 있어 결정적이다. AC-004는 D5=C 분기가 빠졌다. AC-009는 (a)~(i) 각 경우의 기대값이 하나다. AC-011·012·013·016에 B/C/align 분기가 없다.

## iter-4 점검 3 — 허용 목록 ↔ plan §E

- 방법: `plan.md` §E 확정 파일 표 + 새 테스트 표의 첫 열 경로(60개, `CHANGELOG.md` 포함)를 뽑아 `acceptance.md` 정규식에 하나씩 걸었다. 걸리지 않은 것은 와일드카드 문자열 `frontend/src/types/*.ts` 하나뿐이다(정규식은 `frontend/src/types/[A-Za-z]+\.ts$`로 이를 덮는다). 반대로 허용 목록 표를 펼친 집합과 §E 집합의 차이는 SPEC 디렉터리 행(허용 목록에만 있는 것이 맞다)과 `types/chart.ts`(와일드카드로 덮임)뿐이다. 양방향 일치.
- 지운 파일: `frontend/src/AppContent.tsx`, `frontend/src/components/common/DataUpdatedNotice.tsx`, `tests/test_consumer_dates.py`, `my_chart/analysis/sector_metrics.py`, 그리고 `my_chart/db/weekly.py` — 다섯 개 모두 정규식에 걸리지 않는다(`excluded ok`). 범위 점검의 추가 `grep`도 이 넷을 따로 막는다.
- `AppContent.tsx`를 뺀 것이 REQ-016 구현을 막는지 확인했다. 활성 탭은 `useTab()` 컨텍스트에서 오므로(`AppContent.tsx:26`) `ChartGrid`가 `AppContent`를 고치지 않고 읽을 수 있다. 막지 않는다.

## iter-4 점검 4 — 작성자의 해석 네 가지

| 해석 | 결정 문장과의 관계 | 시험 가능성 | 판정 |
|------|-------------------|-------------|------|
| (i) REQ-016을 차트 셀 규칙으로 바꾸고, 숨은 셀은 신호 뒤 처음 보일 때 1회 | 원래 선택지 (a)의 문장은 "보이는 셀만 재조회"였다(848e84d `plan.md` D5-셀). 숨은 셀의 지연 조회는 그 문장에 없지만, (c)를 버린 근거("차트와 표의 기준일이 어긋남")와 같은 방향이고, 같은 표의 "비활성 하위 탭은 다음 활성화 때 조회"와 같은 모양이다. REQ 번호를 바꾸지 않고 재사용해 번호 연속성은 지켰다 | AC-006 (b)와 대조 ①②③으로 이진 판정 가능 | 결정과 일관됨, 과잉 아님. 다만 사용자가 명시적으로 고른 것이 아니므로 Kickoff에서 한 줄로 알리는 것이 좋다(O4-2). **(a) 경우의 페이지 재탑재와 충돌 → N4-1** |
| (ii) D6 "문구" = 경과 시간("3시간 전"), AC-009 (i)와 대조 ⑥ | 원래 선택지 문장이 "문구('3시간 전' 같은 경과 시간 추가)"였으므로 그대로다. 분·시간·일 단위와 내림 규칙은 작성자가 더한 세부지만 결정의 범위 안이다 | (i) 손 검산: 현재 KST 12:00, 수집 09:00 → "3시간 전", `saved_at` 11:30 → "30분 전". 대조 ⑥이 실제로 (i)를 RED로 만든다. 분·일 단위와 내림 경계는 시험이 없다(O4-3) | 일관됨 |
| (iii) 기준 diff를 `96fedf0` 대신 `BASE`(t38 병합 직후 HEAD)로 | 병합 순서 변경의 직접 결과이며 필요하다. t38 변경을 범위 위반으로 세지 않으려면 기준을 옮겨야 한다 | 첫 진입 경로는 맞다. **run 도중 main을 다시 받으면 `BASE`를 새로 기록하라는 규칙이 이 카드 자신의 앞선 커밋을 기준선 안으로 넣어 버린다 → N4-2** | 원칙은 맞음, 재기록 규칙에 결함 |
| (iv) 지수 1W 결측 → REQ-011 하위 줄, AC-011 지수 결측 사례와 대조 ⑤ | 결정 문장("index 1W missing when no index_prices")과 같다. `market_service.py:62` `float(row[4] or 0.0)`가 지금은 0으로 접으므로 대조 ⑤가 겨누는 되돌림이 실제로 존재한다 | 응답 null + `MarketPhaseCard`가 `0.00%`가 아님 — 이진 판정 가능. "결측 표기"의 구체 문자열은 정하지 않았다(O4-4) | 일관됨 |

## iter-4 점검 5 — plan §F2와 t38 plan §3·§6 대조

- t38 §6.1(`StockExplorer.tsx`, `305fa9d` 기준 292줄)의 다섯 자리(`:15` 뒤 import 2줄, `:53` 뒤 훅, `:242`~`:244` 사이 수집 막대, `:287` 뒤 `themeTags` prop)와 §6.2(`StockTable.tsx`의 `:26` 뒤 import, `:42` 뒤 prop, `:128` 뒤 구조 분해, `:277-280` 이름 칸)가 §F2 표에 그대로 옮겨졌다. "건드리지 않는 것"(stage `useQuery` `:40-45`, 열 머리 `:189-241`)도 맞다.
- t38 §3.3의 "건드리지 않는 파일"(`ThemeAnalysis.tsx`, `ChartGrid.tsx`·`ChartCell.tsx`, `stage_service.py`·`schemas/stage.py`·`types/stage.ts`, `stockTableColumns.ts`, `db_service.py`, 그리고 t37 소유로 넘긴 `sector_advanced.py`)와 §F2의 "겹침 없음" 행이 맞는다. t38 §3.1 행 11(`api/themes.ts`)과 행 20(`global.css` `:2297-2298`)도 맞게 인용됐다.
- 인접 판정: `<StockTable` props 끝(`:287` 뒤)과 `StockTable.tsx` prop 인터페이스·구조 분해는 실제로 양쪽이 같은 자리에 줄을 더한다 — "인접(충돌 가능)"이 맞다. stage 묶음과 훅 자리는 t38 plan 스스로 "8줄 떨어뜨렸다"고 적었다. `global.css`는 현재 2924줄(`grep -c ""` 확인)이고 파일 끝에 두는 위치 규칙이면 `:2297`과 떨어진다.
- 현재 코드 대조: `StockExplorer.tsx:287` `pbgThresholds=…`, `StockTable.tsx:215` `<th data-col-key="chg_1w">1W%</th>` 확인. `git diff --quiet 96fedf0 305fa9d -- frontend/src backend my_chart` → 같음(재확인).
- 빠진 것: 두 카드 모두 `CHANGELOG.md`를 고친다(t38 §3.1 행 21 `[Unreleased]`, 이 SPEC M6). §F2 표에 이 행이 없다(O4-1, 충돌은 사소하지만 같은 절에 두 항목이 붙는다).
- D7: `SPEC-THEME-TAGS-001`은 이 워크트리의 `.moai/specs/`에 아직 없다(t38 브랜치에만 있음). D7-5 SHOULD("referenced SPEC not found")이며, 병합 순서상 t38이 먼저 main에 들어오면 해소된다. BLOCKING 아님.

## iter-4 점검 6 — 3회차 결함 판정

| 결함 | 판정 | 근거 |
|------|------|------|
| N3-1 D3b=(i) 비용 | RESOLVED | `plan.md` §G D3b ②, 확정 파일 표의 `backend/tests/test_minervini_template.py` 행, 허용 목록 표·정규식(`backend/tests/test_(data_freshness_api|minervini_template)\.py$`), AC-011·016. 근거 증거 `evidence/n3_1_option_i_fixture.py`를 다시 돌린 출력이 기록과 같다(머리줄 제외 `diff` 무출력, `OperationalError no such column: chg_1w_t5`). 인용 `_create_full_meta_db` `:72`, `screen_service.py:194-200`(Minervini 경로만 빈 응답, 그 밖은 다시 던짐)도 HEAD와 맞다 |
| N3-2 D5=C와 테마 재조회 | RESOLVED(문제 자체가 사라짐) | D5=A로 확정되어 C 가지가 없다. 그래도 §1.4 "데이터 갱신 신호"와 REQ-001 하위 줄, REQ-008 다섯째 하위 줄이 "메타데이터 읽기, 재조회 범위 밖, 신호 때 1회"로 같은 말을 한다 |
| N3-3 테마 기준 시각 필드 | RESOLVED | REQ-008 셋째 하위 줄("use the collection time … and shall not use the cache save time … also when the data was read from the local cache"), §1.4 "기준 시각(테마)", AC-009 머리말과 (g)·대조 ④ |
| O3-1 SELECT 인용 범위 | RESOLVED | `plan.md`·`research.md` 모두 `screen_service.py:184-188`(184행이 `query = f"""`) |
| O3-2 소수 6자리 파싱 | RESOLVED | REQ-008 넷째 하위 줄(밀리초 아래 버림, API 값 무변경)과 여섯째 하위 줄(파싱 실패 = 읽기 실패), AC-009 (f)·(h)와 대조 ⑤. (h)는 V8에서 되돌림 RED가 나지 않을 수 있다고 스스로 밝혔다 — 교훈 #9에 맞는 정직한 표기다 |

## iter-4 Must-Pass Results

- [PASS] MP-1: REQ-DFR-001~016, AC-DFR-001~016 빠짐·중복 없음. REQ-016은 번호를 유지한 채 내용만 바뀌었다(요구 계층).
- [PASS] MP-2: 바뀐 REQ(003·004·005·008·010·011·012·013·015·016)가 모두 GEARS 형식이다. 예: REQ-016 "When the data-updated signal is raised, each chart cell … shall …", REQ-013 "… shall not be displayed …". 조건부 `Where D…`가 사라져도 문장 구조는 유지된다(요구 계층).
- [PASS] MP-3: `version: "0.2.0"`, 12개 필드 유지(`spec.md:2-14`).
- [N/A] MP-4: 단일 프로젝트.
- [PASS] MP-5: 참조 SPEC 상태 — DAILY-INDEX-001·PRICE-BADGES-001·SECTOR-AGGREGATION-001·SECTOR-GRID-001·SECTOR-UX-001 completed, NAVER-THEME-003 Implemented. THEME-TAGS-001은 미존재(SHOULD, 위 점검 5). BLOCKING 없음.
- [PASS] MP-6: `syscall` 0건.
- [PASS] MP-7: `[NEEDS CLARIFICATION]` 0건.

**머스트패스 실패 없음.**

## iter-4 Category Scores

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.80 | 0.75 | 결정 반영 문장은 하나로 읽힌다. REQ-016 둘째 하위 줄과 (참고) 줄이 페이지 재탑재에서 서로 다른 결과를 낸다(N4-1) |
| Completeness | 0.95 | 1.0 | 결정 기록·버린 가지·허용 목록·t38 선행 조건이 모두 있다. §F2에 `CHANGELOG.md` 행 없음(O4-1) |
| Testability | 0.85 | 0.75~1.0 | AC 기대값이 모두 하나로 정해졌다. AC-006 (a)의 마지막 문장은 지금 코드 위의 올바른 구현이 통과할 수 없다(N4-1). `BASE` 재기록 경로에서 AC-016 기준선의 의미가 없어진다(N4-2) |
| Traceability | 0.95 | 1.0 | `spec.md` §3.6 표가 REQ 16개 ↔ AC 16개를 잇고, REQ-016 ↔ AC-006 재배정도 표에 반영됐다 |

종합 0.88. 3회차 0.86보다 높다.

## iter-4 Defects Found

N4-1. `spec.md:114-116`(REQ-016 본문, 둘째 하위 줄 `:115`, (참고) 줄 `:116`), `acceptance.md` AC-DFR-006 (a) Then 마지막 문장, `plan.md:123`(M2 차트 셀) — 그리드는 현재 페이지 셀만 그리고(`useChartGrid.ts:21` `flatStocks.slice(start, start + gridSize)`, 셀 키 `stock.code`), 셀은 탑재될 때마다 차트를 조회한다(`ChartCell.tsx:213`, 의존성 `[stock.code, timeframe]` `:281`, `api/chart.ts` 캐시 없음). 신호 뒤 2페이지로 갔다 1페이지로 돌아오면 1페이지 셀은 다시 탑재되어 한 번 더 조회한다(누계 2). REQ-016 둘째 하위 줄("shall not fetch again for the same signal when it becomes visible a second time")과 AC-006 (a)("셀마다 신호 이후 정확히 1회")는 1을 요구하고, 같은 REQ의 (참고) 줄은 "탑재 때 한 번 읽는 기존 동작… 이 요구사항이 두 번째 조회를 더하지 않는다"며 탑재 조회를 그대로 둔다. 문서대로면 올바른 구현이 AC에서 실패하거나, plan에 없는 탑재 간 캐시를 새로 만들어야 한다 — Severity: major — Class: blocking — Required fix: 둘 중 하나를 고른다. (권장) 계수를 "신호 때문에 생긴 조회"로 한정한다. REQ-016 둘째 하위 줄을 "a chart cell that stays mounted shall not fetch again for the same signal …; a fetch on (re)mount is the existing behavior and is not counted"로 고치고, AC-006 (a)의 마지막 문장을 "1페이지로 돌아오면 셀 4개가 다시 탑재되어 각 1회 조회한다(기존 탑재 조회). 신호 이후 누계는 셀마다 2다"로 바꾼다. 대안: 탑재 간 1회를 정말 원하면 그 캐시 설계를 `plan.md` M2에 적고 `ChartCell.tsx`의 바뀌는 동작(재탑재 시 조회 생략)을 §A.3 PRESERVE와 대조해 명시한다.

N4-2. `plan.md` §F2 선행 조건 끝 문장("run 도중 main을 다시 받아야 하면 `BASE`를 새로 기록하고 ②~④를 반복한다"), `acceptance.md` AC-016 기준선, 범위 점검 `git diff --name-only BASE...HEAD` — 이 카드가 커밋을 쌓은 뒤 main을 다시 받아 `BASE`를 새 병합 HEAD로 바꾸면, 이 카드의 앞선 변경이 `BASE` 안으로 들어간다. 그러면 범위 점검은 앞선 커밋의 파일을 보지 못하고, M0 재캡처의 `UNMODIFIED` 확인은 통과해도 기준선은 이미 바뀐 응답을 담는다(AC-016의 "기존 키 바이트 동일"이 무의미해짐) — Severity: minor(예외 경로) — Class: blocking(검증의 정확성) — Required fix: 기준을 둘로 나눈다. 기준선 캡처는 첫 `BASE`(t38 병합 직후, 이 카드 변경 전)에서만 하고 다시 잡지 않는다. 범위 점검은 이 카드 자신의 변경만 보도록 "마지막으로 받은 main"을 기준으로 한다(예: `git diff --name-only main...HEAD`, main을 받은 뒤의 merge-base가 main 끝이므로 이 카드 변경만 남는다). §F2와 AC-016·범위 점검 명령을 그에 맞춘다.

O4-1. `plan.md` §F2 겹침 표 — 두 카드 모두 `CHANGELOG.md` `[Unreleased]`에 항목을 더한다(t38 §3.1 행 21). 표에 행이 없다 — Severity: minor — Class: optional — Required fix: 한 행 추가("인접, 양쪽 항목 모두 남김").

O4-2. 점검 4-(i) — 숨은 셀의 "처음 보일 때 1회"는 사용자가 고른 선택지 문장에 없던 작성자 해석이다(결정 취지와는 일관됨) — Severity: minor — Class: optional — Required fix: Implementation Kickoff Approval 때 오케스트레이터가 이 해석을 한 줄로 알린다. 문서 변경은 필요 없다.

O4-3. REQ-008 첫째 하위 줄 — 분·시간·일 단위와 내림 규칙 중 AC-009는 시간 단위 하나만 시험한다. 수집 시각이 현재보다 늦은 경우(음수 경과)도 정하지 않았다 — Severity: minor — Class: optional — Required fix: 원하면 AC-009에 59분·1일 경계 사례와 음수 경과의 표시(예: "방금")를 한 줄씩 더한다.

O4-4. AC-011 지수 결측 — "결측 표기"의 구체 문자열을 정하지 않았다(판정은 "`0.00%`가 아님"으로 이진 가능) — Severity: minor — Class: optional — Required fix: 프로젝트의 기존 결측 표기(예: 공용 셀 컴포넌트의 표기)를 따른다고 한 줄 적는다.

## iter-4 Recommendation

1. manager-spec이 N4-1을 고친다(REQ-016 하위 줄 한 줄, AC-006 (a) 마지막 문장, `plan.md:123` 한 줄). N4-2는 §F2 끝 문장과 AC-016·범위 점검 명령의 기준을 둘로 나누는 수정이다. 둘 다 코드 변경이 없고 결정을 바꾸지 않는다.
2. 이 두 수정은 범위가 좁아 오케스트레이터가 diff로 확인하거나, 사용자가 허용하면 이 두 항목만 보는 확인 감사로 닫을 수 있다. 결함을 부채로 안고 Kickoff로 가는 경우, N4-1은 run 단계 AC-006에서 거의 확실히 다시 드러난다.
3. O4-1~O4-4는 선택 항목이다. O4-2는 Kickoff 때 알리기만 하면 된다.

## iter-4 Regression Check (3회차 결함)

N3-1, N3-2, N3-3, O3-1, O3-2 — 모두 RESOLVED(위 점검 6). 정체 없음. 이 범위 안에서 새로 나온 결함은 N4-1·N4-2(blocking)와 O4-1~O4-4(optional)다.

## iter-4 미검증 (Gaps)

- 범위 축소 감사라 바뀌지 않은 내용(F12 판정, 1W 수치, AC-001·002·005·007·008·010·014·015의 바뀌지 않은 부분)은 다시 보지 않았다.
- N4-1의 재탑재 조회는 코드 읽기(`useChartGrid.ts:21`, `ChartGrid.tsx:339,366`, `ChartCell.tsx:213,281`, `api/chart.ts`)로 확인했다. 앱을 띄우거나 시험을 돌려 관측하지는 않았다.
- t38의 실제 병합 결과(줄 위치·충돌 모양)는 t38 plan의 `305fa9d` 기준 서술만 읽었다. t38 브랜치 코드는 보지 않았다.
- 테스트·린트·타입 검사는 실행하지 않았다. 교차 모델 감사(codex/GLM)는 돌리지 않았다. 이 판정은 Claude 단독 감사다.

---

# iter-4b (재감사) — SPEC Review Report: SPEC-DATA-FRESHNESS-001
Iteration: 4b (4회차의 허용된 재시도 1회, 범위 축소 유지)
Verdict: FAIL (머스트패스 7개는 모두 통과하거나 해당 없음이다. 4회차 결함 N4-1·N4-2·O4-1·O4-3·O4-4는 모두 닫혔다. FAIL 사유는 O4-3을 고치면서 새로 생긴 blocking 결함 N4b-1 하나다. AC-DFR-009 (j)의 다섯 사례 중 두 개가 REQ-008의 배지 규칙과 반대 결과를 요구한다. 값 하나를 바꾸면 닫힌다)
Overall Score: 0.91 (Tier M 통과 기준 0.80, 4회차 0.88 대비 상승 — STOP 신호 없음)

> 작성자의 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 범위는 코디네이터가 정한 것만 봤다: 4회차 결함 N4-1, N4-2, O4-1, O4-4, O4-3의 수정, 그리고 MP-7과 허용 목록 양방향 일치의 회귀 여부. 근거는 `848e84d` 위의 미커밋 작업 트리(v0.2.1, `spec.md:4` `version: "0.2.1"`)와 현재 코드다. 명령은 모두 읽기 전용이었고, 시각 계산은 임시 파이썬 한 줄(`python -I`, 파일·DB 접근 없음)로 했다.

## iter-4b 요약

4회차에서 지적한 다섯 건은 모두 의도대로 고쳐졌다. REQ-016은 "신호 때문에 생긴 조회"만 세고, 재탑재 조회는 기존 동작으로 빼서 세지 않는다. AC-DFR-006의 종목별 누계를 손으로 다시 셈해 보니 현재 코드의 재탑재 동작과 맞는다. `BASE`는 기준선과 AC-016 값 비교에만 쓰이고, "이 카드가 바꿨는가"는 모두 `main...HEAD`로 잰다. `[NEEDS CLARIFICATION]`은 여전히 0개이고 허용 목록도 양방향으로 같다.

새로 생긴 문제는 하나다. O4-3을 닫으려고 더한 AC-009 (j)는 `last_updated`를 (i)와 같은 값(KST 12-01 16:05)으로 둔 채 "배지는 없다"고 적었다. 그런데 (j3)·(j4)의 수집 시각은 KST 12-01 12:00으로 그보다 이르다. REQ-008 규칙("수집 시각이 최신 DB 업데이트보다 이르면 배지")대로라면 두 사례에서 배지가 떠야 한다. 지금 문서대로면 올바른 구현이 이 AC에서 실패한다(N4b-1).

## iter-4b 점검 1 — N4-1 (차트 셀 계수)

- `spec.md` REQ-016 본문: "each chart cell that is visible at that moment (§1.4) shall fetch its chart data exactly once because of the signal, and the signal shall cause at most one fetch per chart cell." 첫째 하위 줄은 숨은 탭 셀의 지연 1회와 "shall not fetch again for the same signal on any later return to visibility"를 정한다. 둘째 하위 줄은 "A fetch made when a cell mounts or re-mounts … is the existing mount behavior, is not caused by the signal, and shall neither be suppressed nor counted"를 정한다. 4회차 지적(재탑재 조회와 "정확히 1회"의 충돌)이 해소됐다.
- §1.4 "보이는 차트 셀"(`spec.md:69`): 활성 탭이 차트 그리드이고 현재 페이지에 속한 셀. 숨은 탭의 탑재된 셀과, 탑재되지 않은 다른 페이지 셀을 구분한다.
- 코드 대조: `sed -n 65p frontend/src/AppContent.tsx` → `{/* Tab content panels - all mounted, visibility toggled via CSS */}`, `sed -n 79p` → `<div className="tab-content" style={{ display: activeTab === 'chart-grid' ? 'flex' : 'none' }}>`. 탭 전환은 셀을 내리지 않고 숨기기만 한다는 (참고) 줄의 주장이 맞다.
- AC-DFR-006 누계 손 검산(6종목, 그리드 4):
  - (a) 신호 직후 A~D 각 1(신호 조회), E·F 0 → 2페이지로 넘기면 E·F 탑재 조회로 각 1 → 1페이지로 돌아오면 A~D 재탑재 조회로 각 2. 합계 4+2+4 = 10. 문서의 "총 호출 10"과 같다.
  - (b) 신호 때 탭이 숨어 있어 0 → 첫 복귀에서 A~D 각 1(지연된 신호 조회), E·F는 탑재되지 않아 0 → 두 번째 복귀에서 추가 0. 문서와 같다.
- 대조 5개 손 검산: ① 보임 판정 제거 → (b) 신호 직후 A~D 1 ≠ 0, RED. ② 지연 1회 제거 → (b) 첫 복귀 A~D 0 ≠ 1, RED. ③ 보일 때마다 조회 → (b) 두 번째 복귀 A~D 2 ≠ 1, RED. ④ 탑재 때 "신호 뒤 미조회" 표시를 새로 세움 → (a) A~D 1(신호)+1(재탑재 조회)+1(재탑재 때 신호 재이행) = 3, E·F 1+1 = 2, RED. ⑤ 신호 미연결 → (a) 신호 직후 A~D 0, RED. 다섯 개 모두 기대값과 다른 값을 만들어 교훈 #9의 "되돌림 RED" 조건을 형식상 갖춘다(실제 관측은 run 단계).
- 탑재 간 캐시를 더하는 구현이 이 AC에서 실패한다는 문장도 REQ-016 둘째 하위 줄("shall neither be suppressed")과 맞다. `plan.md:124` M2 차트 셀 줄과 §G(`:326`, `:340`)도 같은 규칙으로 바뀌었다. AC-003 표의 `fetchChartData` 행은 "0(신호 시점 활성 탭이 섹터 분석이라 보이는 셀이 없다. 셀 계수는 AC-DFR-006이 판정)"으로 REQ-016과 맞는다.
- 판정: **RESOLVED**.

## iter-4b 점검 2 — N4-2 (`BASE`와 `main...HEAD`)

- `grep -n "BASE\|main\.\.\.HEAD"`로 다섯 문서를 훑었다. `BASE`가 나오는 곳은 정의(`acceptance.md:17` (1), `plan.md:52` B11, `plan.md:56` §C 머리말, `plan.md:252` §F2 ②③)와 기준선(`plan.md:100` M0, `:110`, `acceptance.md:239-241` AC-016 기준선, `acceptance.md:293` DoD 선행 조건)뿐이다. 각 위치가 "한 번 기록, 재기록 없음"을 말한다(`acceptance.md:17` "다시 기록하지 않는다", `:241` "기준선은 이 한 번만 캡처하고 다시 잡지 않는다", `plan.md:253` "`BASE`와 기준선은 그대로 둔다").
- "이 카드가 바꿨는가" 판정은 모두 `main...HEAD`다. AC-008 RED 선행(`acceptance.md:124`), AC-011 승인 테스트 diff(`:188`), AC-012 `sector_metrics.py` 무변경(`:197`), 범위 점검(`:269`), 지운 파일 추가 확인(`:272`), §C 다섯째 명령(`plan.md:63`). `BASE...HEAD`는 더 이상 없다(grep 0건).
- 세 점 diff의 의미 확인: 이 브랜치가 main을 병합한 뒤에는 merge-base가 main 끝이므로 `main...HEAD`는 main에 없는 이 카드의 커밋만 보여 준다. main 병합 전에 쌓은 이 카드의 커밋도 main에 없으므로 그대로 보인다. run 도중 main을 다시 받아도 t38이나 다른 카드의 변경이 섞이지 않는다는 `acceptance.md:17` (2)와 `plan.md:253`의 설명이 맞다. 충돌 해결 줄은 병합 커밋의 일부로 보이지만 그 파일(`CHANGELOG.md`, `StockExplorer.tsx`, `StockTable.tsx`)은 모두 허용 목록에 있다.
- `progress.md:9` `run_precondition`도 "BASE를 한 번 기록한다(재기록 없음). 이 카드 변경 판정은 main...HEAD"로 같다.
- 판정: **RESOLVED**.

## iter-4b 점검 3 — O4-1, O4-4, O4-3

- **O4-1 RESOLVED**: `plan.md:268` §F2 표에 `CHANGELOG.md` 행("M6: `[Unreleased]`에 이 SPEC 항목 추가 | t38 §3.1 행 21 | **인접**… 양쪽 항목을 모두 남긴다")이 있고, `:270` 대응 문장도 `CHANGELOG.md`의 `[Unreleased]`를 인접 덩어리로 든다.
- **O4-4 RESOLVED**: REQ-011 하위 줄 "When an index 1W is missing, the market overview index card shall show "—" in the change position with a tooltip stating the reason (지수 일봉 데이터 없음), without the positive or negative change color, and shall not show a number." AC-011 지수 결측(`acceptance.md:184`)이 같은 것을 단언하고, 대조 ⑤(`:186`)가 `+0.0%`를 겨눈다. `MarketPhaseCard.tsx:23-26` `formatChange`는 `chg >= 0 ? '+' : ''`와 `toFixed(1)`이므로 0은 `+0.0%`가 된다. 현재 백엔드는 `market_service.py:62` `float(row[4] or 0.0)`로 결측을 0으로 접으므로 대조 ⑤의 되돌림이 실제로 존재한다. 색 판정도 `MarketPhaseCard.tsx:57` `kospiChg1w >= 0 ? 'var(--positive)' : 'var(--negative)'`라서 0이면 양 색이 칠해진다 — "색 없음" 단언이 뜻을 가진다. (참고) 줄의 기존 결측 표기 인용(`utils/priceBadges.ts:30,59`, `SectorRankingTable.tsx:69`, `StockTable.tsx:94`, `types/stage.ts:51`, `MarketPhaseCard.tsx:79`)은 `sed -n`으로 모두 맞는 줄임을 확인했다. `MarketPhaseCard.tsx`는 허용 목록 정규식에 걸린다(`OK`).
- **O4-3 PARTIAL → 새 결함 N4b-1**: REQ-008 첫째·둘째 하위 줄(`spec.md:128-129`)은 "방금"(1분 미만), 분·시간·일 내림, 음수 경과는 "방금"을 정했다. AC-009 (j)는 다섯 경계값을 더했고, AC 수는 16 그대로다(`grep -c "^### AC-DFR-"` → 16, REQ도 16). 경과 문구 기대값은 손 검산과 같다 — 현재 `2026-12-02T03:00:00Z` 기준 경과 초는 (j1) 3540 → `59분 전`, (j2) 3600 → `1시간 전`, (j3) 86399 → `23시간 전`, (j4) 86400 → `1일 전`, (j5) −300 → `방금`. 대조 ⑦(`<`→`<=`이면 j2가 `60분 전`), ⑧(반올림이면 j3이 `24시간 전`)도 맞다. 그러나 배지 기대값이 틀렸다(아래 N4b-1). 또 대조 ⑨는 구현 모양에 따라 RED가 나지 않을 수 있다(아래 O4b-1).

## iter-4b 점검 4 — 회귀 (MP-7, 허용 목록)

- `grep -c "NEEDS CLARIFICATION"` → `spec.md:0`, `plan.md:0`, `acceptance.md:0`, `research.md:0`, `progress.md:0`. MP-7 PASS 유지.
- 허용 목록: 4회차와 같은 방법으로 `plan.md` §E("### 예상 변경 파일"부터 "#### v0.1.3에서 지운 행" 앞까지) 첫 열 경로 + `CHANGELOG.md`를 다시 뽑았다. 4회차 목록과 `diff` 무출력(`PLAN_LIST_UNCHANGED`). 정규식은 이제 `git diff --name-only main...HEAD | grep -v -E '…'` 줄에서 뽑았고, 걸리지 않는 항목은 와일드카드 문자열 `frontend/src/types/*.ts` 하나뿐이다(정규식의 `types/[A-Za-z]+\.ts$`가 덮는다). 반대 방향(허용 목록 표 → §E)도 바뀐 행이 없다. 지운 파일 다섯 개(`AppContent.tsx`, `DataUpdatedNotice.tsx`, `test_consumer_dates.py`, `sector_metrics.py`, `weekly.py`)는 정규식에 걸리지 않는다. 양방향 일치 유지.

## iter-4b Must-Pass Results

- [PASS] MP-1: REQ-DFR-001~016, AC-DFR-001~016. 바뀐 것은 REQ-008·011·016의 내용과 AC-006·009·011이며 번호는 그대로다(요구 계층 + 검증 계층 번호).
- [PASS] MP-2: 바뀐 REQ 세 개 모두 GEARS다 — REQ-016 "When the data-updated signal is raised, each chart cell … shall …", REQ-008 "While theme data is displayed, the theme analysis tab shall …", REQ-011 "While the latest weekly bar is a partial week, the stock-level 1W shall not …". 하위 줄도 "When …, the … shall …" 형식이다(요구 계층에서 판정. AC의 Given-When-Then은 검증 계층이라 여기서 보지 않았다).
- [PASS] MP-3: `spec.md:4` `version: "0.2.1"`, 12개 필드 유지.
- [N/A] MP-4: 단일 프로젝트.
- [PASS] MP-5: 참조 SPEC 목록에 변화 없음. BLOCKING 없음(THEME-TAGS-001 미존재는 4회차와 같은 SHOULD).
- [PASS] MP-6: `syscall` 0건.
- [PASS] MP-7: `[NEEDS CLARIFICATION]` 다섯 문서 0건.

**머스트패스 실패 없음.**

## iter-4b Category Scores

| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.90 | 0.75~1.0 | REQ-016이 신호 조회와 탑재 조회를 나눠 하나로 읽힌다(`spec.md` REQ-016 둘째 하위 줄). `BASE`/`main...HEAD` 역할이 둘로 갈렸다(`acceptance.md:17`). AC-009 (j) Given의 "(배지 없음)"이 REQ-008과 어긋난다(N4b-1) |
| Completeness | 0.95 | 1.0 | §F2 `CHANGELOG.md` 행(`plan.md:268`), 지수 결측 표기(REQ-011), 경과 시간 경계 규칙(REQ-008)이 채워졌다 |
| Testability | 0.85 | 0.75~1.0 | AC-006 누계와 대조 5개는 손 검산으로 맞다. AC-009 (j3)·(j4)의 배지 단언은 올바른 구현에서 실패한다(N4b-1). 대조 ⑨는 구현 모양에 따라 공허할 수 있다(O4b-1) |
| Traceability | 0.95 | 1.0 | REQ 16 ↔ AC 16 유지, 새 사례 (j)와 대조 ⑦⑧⑨는 REQ-008 하위 줄에 묶인다 |

종합 0.91. 4회차 0.88보다 높다.

## iter-4b Defects Found

N4b-1. `acceptance.md:144`(AC-DFR-009 (j) Given "현재 시각은 (i)와 같고 `last_updated`도 (i)와 같다(배지 없음)"), `acceptance.md:146`(Then "(j) 배지는 없고") — (j)의 `last_updated`는 (i)와 같은 `2026-12-01T16:05:02.746149`(KST 12-01 16:05:02)다. (j3) `2026-12-01T03:00:01+00:00`와 (j4) `2026-12-01T03:00:00+00:00`는 KST 12-01 12:00:01과 12:00:00으로 그보다 이르다. REQ-008 본문("when that collection time is earlier than the latest DB update time, the tab shall show a staleness badge")대로면 (j3)·(j4)에서 배지가 떠야 한다. 시점 비교 결과(`python -I`, KST 오프셋 고정): j1 no_badge, j2 no_badge, **j3 stale_badge, j4 stale_badge**, j5 no_badge. 이 AC를 그대로 시험으로 옮기면 올바른 구현이 (j3)·(j4)의 "배지 없음" 단언에서 실패한다 — Severity: major — Class: blocking(REQ와 AC의 내부 모순) — Required fix: (권장) (j)의 `last_updated`를 (b)의 값 `2026-11-27T16:00:00.000000`(KST 11-27 16:00)으로 바꾸고 "(배지 없음)"은 그대로 둔다. 다섯 수집 시각이 모두 그보다 늦어 배지가 없고, 경과 문구 기대값과 대조 ⑦⑧⑨는 바뀌지 않는다. 대안: `last_updated`를 그대로 두고 Then을 "(j1)(j2)(j5) 배지 없음, (j3)(j4) 배지 있음"으로 고친다.

O4b-1. `acceptance.md:148` 대조 ⑨("음수 경과를 막지 않는 되돌림에서 (j5) RED(`-5분 전`)") — "방금" 판정을 `경과 < 60초`로 구현하면 음수 경과도 저절로 "방금"이 되어 별도의 음수 처리가 없다. 그런 구현에서는 "음수를 막지 않는 되돌림"이 가리킬 코드가 없어 RED가 나지 않는다. (h)처럼 구현 의존을 밝히지 않았다 — Severity: minor — Class: optional — Required fix: 되돌림을 구현과 무관한 모양으로 적는다(예: "'방금' 판정을 `0 ≤ 경과 < 60초`로 좁히고 음수를 분 단위로 내려 보내는 되돌림"). 아니면 (h)처럼 "구현이 음수를 1분 미만 판정으로 흡수하면 이 대조는 성립하지 않는다"고 적는다.

O4-2(4회차, 범위 밖이라 이번에 보지 않음). 숨은 셀의 지연 1회 해석을 Kickoff에서 알리는 것은 문서 변경이 필요 없는 항목이다. 오케스트레이터 몫으로 남는다.

## iter-4b Recommendation

1. N4b-1은 값 하나(`acceptance.md:144`의 (j) `last_updated`)를 바꾸면 닫힌다. 결정·REQ·다른 AC는 건드리지 않는다. 고친 뒤 `(j3)`·`(j4)` 수집 시각이 새 `last_updated`보다 늦은지만 확인하면 된다.
2. 이번이 4회차의 마지막 허용 재시도이므로, 반복 상한 규칙에 따라 오케스트레이터가 사용자에게 다음 중 하나를 묻는다: (a) 이 값 하나를 고치고 오케스트레이터가 diff로 확인해 진행, (b) N4b-1을 부채로 기록하고 Kickoff 진행(run 단계에서 AC-009 (j) 시험을 쓰는 순간 드러난다), (c) 추가 감사.
3. O4b-1과 O4-2는 선택 항목이다.

## iter-4b Regression Check (4회차 결함)

| 결함 | 판정 | 근거 |
|------|------|------|
| N4-1 차트 셀 재탑재 계수 | RESOLVED | 점검 1. REQ-016 본문·하위 줄, `spec.md:69` §1.4, `plan.md:124`, AC-006 누계(합계 10)와 대조 5개 손 검산, `AppContent.tsx:65,79` 확인 |
| N4-2 `BASE` 재기록 | RESOLVED | 점검 2. `BASE`는 기준선·AC-016 값 비교 전용, 재기록 없음. 범위 판정은 모두 `main...HEAD`(`acceptance.md:124,188,197,269,272`, `plan.md:63`) |
| O4-1 §F2 `CHANGELOG.md` | RESOLVED | `plan.md:268`, `:270` |
| O4-3 경과 시간 경계 | PARTIAL | 규칙과 경계 사례는 더해졌으나 (j)의 배지 기대값이 REQ-008과 어긋난다(N4b-1) |
| O4-4 지수 1W 결측 표기 | RESOLVED | REQ-011 하위 줄, AC-011 `:184`, 대조 ⑤와 `formatChange`(`MarketPhaseCard.tsx:23-26`) 일치 |

정체 없음. 4회차 blocking 두 건은 닫혔고, 이번에 나온 blocking은 O4-3 수정에서 생긴 N4b-1 하나다.

## iter-4b 미검증 (Gaps)

- 범위 축소 감사라 이번에 바뀌지 않은 부분은 다시 보지 않았다.
- AC-006 누계와 AC-009 경계값은 손 검산과 임시 파이썬 계산으로만 확인했다. 앱을 띄우거나 시험을 돌려 관측하지 않았다. 대조 RED는 모두 run 단계 관측이 필요하다.
- `main...HEAD`의 동작은 git의 세 점 diff 정의(merge-base 기준)로 판단했다. 실제 병합 이력 위에서 실행해 보지는 않았다(t38은 아직 병합 전).
- 테스트·린트·타입 검사와 교차 모델 감사(codex/GLM)는 하지 않았다. 이 판정은 Claude 단독 감사다.
