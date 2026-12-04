# t58 — 40주 Stage 판정: 기울기 빈 종목을 분류 불가로 (progress)

- 워크트리: /Users/byunjungwon/orca/workspaces/my_chart/t58 (브랜치 WT-null-slope-unclassified, main 70481f4 기점)
- 커밋: 5a01457 (pre-commit 가드 통과, main 70481f4 직후 단일 커밋)
- 결정 D1: 기울기(SMA40_Trend_4M)가 NULL이면 분류 불가(30주와 같은 규칙). 짧은 기간 기울기로 대체하지 않고 0으로 접지 않는다.
- 결정 D2: 종목 판정 + 섹터 쪽(sector_metrics·sector_advanced) 함께. 섹터는 SMA10·SMA40 결측의 기존 다룸과 똑같이 — sector_metrics는 stage2=None(Stage 2 % 분모 제외, t54 맞춤 유지), sector_advanced는 stage=None.
- 결정 D3: SPEC 없이 카드 지시로 구현.

## 코드 조사 (고치기 전)

- 종목 로더: my_chart/analysis/stage_classifier.py:260 `slope = float(r[4] or 0.0)` — NULL→0 접기(유일한 종목 40주 접기).
- classify_stage_or_none(stage_classifier.py:196-211): SMA10·SMA40·SMA40_slope 중 하나라도 None이면 (None, None). 30주 경로에서 이미 None 기울기를 받는다.
- 섹터 SMA10·SMA40 결측의 기존 다룸(섹터 쪽 규칙의 근거 — D2):
  - sector_metrics.py:341-342 _build_member — SMA10/SMA40 NULL → stage2=None → Stage 2 % 분모 제외(AC-SAG-026). 기울기 NULL 종목도 이 규칙을 따르게 했다.
  - sector_advanced.py — SMA10/SMA40을 0.0으로 접는 별개 로더(240행 부근). 버블(789행)·트리맵(887행) classify_stage 직접 호출. StockBubble.stage·TreemapNode.stage는 `int | None`(90·120행) — None 허용이라 스키마 변경 불필요.
- 호출부 확인 결과(카드 지시의 "확인만" 항목):
  - stage_service.py:352(distribution)·448(all_stocks) — classify_stage_or_none 사용 ✓ (로더만 고치면 stage null + stage_missing_reason "insufficient_history":519행 자동)
  - screen_stage2_entry → _screen_from_stocks(stage_classifier.py:358) — SMA40_slope None이면 후보 제외 ✓ (40주 로더가 None을 넘기면 그대로 작동)
  - classify_all(stage_classifier.py:312) — classify_stage 직접 호출. classify_stage 내부 88행의 None→0.0 접기로 죽지 않음. 호출부는 scripts/rs_eval/stage2_ratio_eval.py(바꾸지 않음) — 스크립트 동작 유지를 위해 classify_stage 내부 접기는 건드리지 않음.
  - my_chart/analysis/price_badges.py:215-234 — `slope_decimal = row.get("SMA40_slope")`에 None 검사 이미 있음 ✓
  - backend/services/market_service.py:102 — 지수 기울기 `float(row[3] or 0.0)`. 지수에는 NULL이 없으므로 바꾸지 않음(카드 지시 대로).
  - scripts/ 백테스트·평가 스크립트 — 바꾸지 않음.
  - 프런트엔드 — t49의 '—' 표시(분류 불가)를 이미 갖고 있어 변경 없음. 이 카드에서 frontend 파일 미변경.

## 수정 내역 (3개 소스 파일)

1. my_chart/analysis/stage_classifier.py:260 — `slope = r[4]`(NULL 유지). classify_stage 자체는 건드리지 않음.
2. my_chart/analysis/sector_metrics.py:103 — `sma40_trend_ratio = r[4]`(NULL 유지) + _build_member를 classify_stage_or_none 위임으로(SMA10·SMA40·기울기 결측 모두 stage2=None). import도 classify_stage → classify_stage_or_none.
3. my_chart/analysis/sector_advanced.py:240 — `sma40_trend_ratio = r[5]`(NULL 유지) + 버블(789행)·트리맵(887행) classify_stage_or_none 위임 → stage=None·stage_detail=None.

## 기준선 (직접 재측정, main 70481f4)

- backend/tests: `4 failed, 810 passed, 8 skipped, 52 errors` (95.7s) — 실패·오류 56줄 = 카드 지시 기준선(실패 4·오류 52)과 일치. 실패 집합: .moai/state/verify/t58/baseline-backend.log
- tests: `1383 passed, 1 skipped, 95 deselected, 1 xpassed` (150.0s) — 카드 기준선(1,383 통과 근처) 일치. baseline-tests.log
- vitest: `1176 passed (1176)` (39.7s) — 기준선 1,176 일치, e2e/preset-flow 수집 실패 1은 전체 런에 미포함 확인. baseline-vitest.log
- tsc: app 0 오류 · test 0 오류
- 측정 명령: `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) .venv/bin/python -m pytest backend/tests -q` (tests도 같은 형식), `npm --prefix frontend run test`, `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json / tsconfig.test.json`

## 재현 시험 (고치기 전 RED — 관측 기록)

- 신규 시험: tests/test_stage_null_slope_t58.py(6개), backend/tests/test_stage_null_slope_t58_api.py(5개)
  - 픽스처: SMA10·SMA40 있고 SMA40_Trend_4M만 NULL인 종목 2(종가<40주선 "아래종목", 종가>40주선·진입 6조건 통과 "위종목") + 대조군 2(기울기 0.02 "정상상승", 기울기 정확히 0·거래정지 "거래정지")
- 고치기 전 RED 관측(출력 끝부분):
  - `아래종목: 로더가 기울기 NULL을 0.0 로 접었다` / `아래종목: 분류 불가가 아니라 (4, 'Stage 4 Late') 로 판정됐다`
  - `위종목: 기울기 NULL 종목이 진입 후보에 들어 있다(고치기 전 동작)`
  - `아래종목: 섹터 멤버 stage2가 None이 아니라 False 다`(Stage 2 % 분모 포함 관측)
  - API: `아래종목: stage가 None이 아니라 4 다`(Stage 4 Late) / 버블·트리맵 `stage가 None이 아니라 4 다`
  - 단위 5 failed + 가드 1 passed / API 4 failed + 가드 1 passed (red-units.txt)
- 수정 후: 단위 6·API 5 전부 PASS. 가드(대조군)는 RED·GREEN 모두 통과 — 기울기 0.02는 Stage 2 Strong, 정확히 0(거래정지)은 Stage 2 Early 유지(NULL과 실제 0의 구분).

## 되돌림 RED (핵심 변경 3곳 각각 1줄 실제 되돌려 관측, 복원 후 git diff 원상태 확인)

- A. stage_classifier 로더 1줄(`r[4]`→`float(r[4] or 0.0)`): 단위 시험 **3 failed** — 로더·판정·후보 시험이 붉어짐(섹터 시험은 무관해 통과 — 접기가 독립적임이 같이 확인됨)
- B. sector_metrics 로더 1줄: t58 단위+ t54 tests **5 failed** — 섹터 멤버 stage2·Stage 2 % 분모 시험 붉어짐
- C. sector_advanced 로더 1줄: API t58 + t54 backend **4 failed** — 버블·트리맵 stage=None 시험 붉어짐
- 복원 확인: `grep -n "되돌림 RED" my_chart/analysis/*.py` → 0건, git diff로 최종 상태 확인

## 기존 시험 수정 (카드 지시가 허용한 "NULL 기울기 0 접기를 단언하는 시험" 3개 — 각 한 줄씩)

1. tests/test_stage_early_slope.py AC-ESL-012 — `assert row40["SMA40_slope"] == 0.0  # 40주 NULL 접힘(불변)` → `is None` + 40주도 (None, None) 단언 추가(30주 비대칭 메모 갱신).
2. tests/test_sector_stage2_slope_ratio_t54.py — 신규상장 비율 0.0→None, truth를 classify_stage_or_none 기준, snapshot 단언 None 분기, member.stage2 분류 불가 None 단언. 주석 헤더 "NULL 접기 유지" → "t58 NULL 유지" 갱신.
3. backend/tests/test_sector_slope_ratio_t54.py — 위와 같은 구조 변경(동시에 classify_stage → classify_stage_or_none 비교로 바꿔 섹터 경로가 실제 위임 경로와 일치하도록).
- 이 외 기존 시험은 수정·삭제·약화 없음.

## 운영 DB 읽기 전용 실측 (12-03 기준일, 복사본 DB, 서버 기동 없음)

- 방법: 복사본 weekly·daily DB(모두 12-03 최신)에 대해 서비스 함수 직접 호출. "전" 코드는 main 70481f4를 before-code/에 archive해 PYTHONPATH로 분리(실행 로그에 `my_chart from:`로 임포트 원천 확인 — before 실행은 before-code/my_chart, after 실행은 워크트리 my_chart). measure_t58.py / before.json / after.json
- 40주 distribution·진입 후보 (전 → 후):

| 항목 | 전 | 후 | 차 |
|---|---|---|---|
| stage1 | 42 | 42 | 0 |
| stage2 | 316 | 315 | −1 |
| stage3 | 40 | 39 | −1 |
| stage4 | 2117 | 2095 | −22 |
| unclassified | 22 | 46 | +24 |
| total | 2537 | 2537 | 0 |
| 진입 후보 | 20 | 20 | 0 |

- 변화 구성이 카드 배경 실측(Stage 4 Late 22·Stage 3 1·Stage 2 Early 1 = NULL 종목 24)과 정확히 일치. 진입 후보 변화 0 — NULL 접기 종목 중 6조건을 통과하던 종목은 운영 DB에서 없었다(픽스처 "위종목"은 통과했으므로 픽스처 재현·로직 가드는 유지됨).
- 30주 응답: 전/후 완전 동일(stage1 42·stage2 307·stage3 23·stage4 2140·unclassified 25·candidates 16) — 불변 확인.
- 섹터 Stage 2 %가 바뀐 섹터: 대분류 17/29, 중분류 26개. 방향 대부분 +pP(Stage 2가 아닌 NULL 종목이 분모에서 빠짐), 화장품 −1.58pP·화장품_브랜드 −2.96pP(Stage 2였던 NULL 종목이 빠짐). 최대 항공 +5.45pP. 전체 목록: before.json/after.json의 sector_stage2_pct 대조.
- t54 맞춤(섹터 Stage 2 % vs 종목 Stage 섹터별 묶음 — all_stocks에서 같은 단위 직접 집계): 대분류 29개 평균 0.0725→**0.0** pP·최대 0.6091→**0.0** pP, 중분류 149개 평균 0.0853→**0.0** pP·최대 5.4545→**0.0** pP — 완전 수렴(줄었음). 참고: t54 때는 평균 0.03pP·최대 0.28pP였다.
- (측정 방법 비고) by_sector는 group_by와 무관하게 major 단위 고정이라, 중분류 묶음은 all_stocks의 sector_minor로 직접 집계해 비교했다(스크립트 _bundle_stage2_ratios).

## 종료 후 전체 검증

- pytest backend/tests+tests 한 번에(절대 경로): `6 failed, 2202 passed, 9 skipped, 95 deselected, 1 xpassed, 52 errors` (235.9s) — final-pytest.log
  - 오류 52·실패 4(bubble_empty_date_edge 1 + minervini 3)는 기준선과 동일 집합. 최종 실행에 tests/test_registry.py 2개가 추가로 붉어졌으나 공통 규칙의 병렬 부하 흔들림 케이스 — 단독 재실행 `25 passed, 1 warning in 9.84s` 통과 확인. 기존 시험은 하나도 새로 붉어지지 않았다.
  - 통과 2202 = 기준선 합계 2193 + 신규 시험 11(단위 6 + API 5) − 흔들림 2
- vitest 재실행: `Test Files 1 failed | 146 passed (147)`, `Tests 1176 passed (1176)` — 기준선과 동일(수집 실패 1은 기존 e2e/preset-flow)
- tsc: `tsconfig.app.json` 0 오류 · `tsconfig.test.json` 0 오류 (기준선과 동일)

## 확인하지 못한 것 / 미관측

- "전"의 t54 미세 차이(평균 0.07pP)의 정확한 원인 메커니즘은 규명하지 못했다 — 후에 0으로 완전 수렴된 것과 30주 불변·distribution 정합은 관측됐다.
- 프런트 화면 표시는 서버 기동 금지 규칙으로 미관측 — 리더 병합 뒤 화면 확인 몫. 스키마상 stage가 이미 `int | None`이라 t49 '—' 표시가 그대로 적용될 것으로 본다.
- scripts/rs_eval/stage2_ratio_eval.py(classify_all 경로)는 바꾸지 않았고 그 경로의 NULL 접기(classify_stage 내부) 동작은 유지된다 — 스크립트 응답은 이 카드와 무관하게 유지.
