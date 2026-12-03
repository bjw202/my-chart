# SPEC-STAGE-EARLY-SLOPE-001 인수 기준 (acceptance)

> 요구사항은 `spec.md` §3, 계획은 `plan.md`. 결정 D1~D6은 2026-12-04 확정되었다(Early 유지 -10~-5%, `Stage 4 Rebound`, 문턱 -10%, 30주·40주 동시, 기울기 0 제외, 응답 노출 없음). 줄 번호·파일 사실은 병합 main 기준으로 M0에서 다시 확인한다(plan §G). 모든 AC는 "되돌림" 한 줄을 갖는다: run은 그 한 줄을 실제로 되돌려 시험이 **RED가 되는 것을 관측**한 뒤 복구하고 GREEN을 확인해 `progress.md` §E.2에 출력 원문을 남긴다(교훈 #9).
>
> 분류기 입력 키는 `SMA40_slope`다(30주도 같은 키에 16칸 기울기가 들어 있다). 합성 행의 기울기는 비율(-0.21 = -21%).

## §1 인수 기준 (16개)

### 엔진 (`tests/test_stage_classifier.py`, 합성 행)

**AC-ESL-001 — 가파르게 내려가는 선 위 종목은 Stage 4 Rebound** (REQ-ESL-001)
- Given `close=105`, `sma10=110`(Close > SMA40이라 우선순위 1 Stage 4 미충족, Close < SMA10이라 우선순위 2 Stage 2 미충족), `sma40=100`, `sma40_slope=-0.21`.
- Then `classify_stage(row)` = `(stage=4, detail="Stage 4 Rebound")`.
- 되돌림: 기본 분기의 새 조건 `sma40_slope < _EARLY_REBOUND_SLOPE`를 삭제해 기존 `Stage 2 Early`로 둔다 → RED.

**AC-ESL-002 — 문턱 경계는 Early** (REQ-ESL-002)
- Given 위와 같은 입력, `sma40_slope`를 `-0.10`, `-0.0999`, `-0.1001`로 바꾼다.
- Then `-0.10`과 `-0.0999`는 `(2, "Stage 2 Early")`, `-0.1001`은 `(4, "Stage 4 Rebound")`.
- 되돌림: 비교 `<`를 `<=`로 바꾼다 → `-0.10` 행이 RED.

**AC-ESL-003 — -10%~-5% 구간은 Early 유지 (결정 D1)** (REQ-ESL-003)
- Given 같은 입력, `sma40_slope=-0.07`.
- Then `(2, "Stage 2 Early")`.
- 되돌림: 문턱 상수를 `-0.05`로 바꾼다 → RED.

**AC-ESL-004 — 종가가 장기선 아래이면 기울기와 무관하게 기존 결과** (REQ-ESL-005)
- Given `close=95`, `sma10=90`, `sma40=100`(Close > SMA10이라 Stage 4 조건 미충족), `sma40_slope=-0.21`.
- Then `(4, "Stage 4 Late")`(Rebound 아님).
- 되돌림: 새 분기에서 `close > sma200_proxy` 가드를 제거한다 → `Stage 4 Rebound`가 나와 RED.

**AC-ESL-005 — 우선순위 1~4 결과 불변** (REQ-ESL-004)
- Given 우선순위별 대표 입력 6개(Stage 4, Stage 2 Strong, Stage 2 Weak, Stage 3, Stage 1, 기울기 -0.21이 아닌 기본 분기 Early).
- Then 각 결과가 변경 전 기준 값(시험에 상수로 고정)과 같다.
- 추가 입력: 우선순위 1 해당 행(`close=95`, `sma10=100`, `sma40=100`, `sma40_slope=-0.21`) → `detail`이 `"Stage 4"`(Rebound·Late 아님)로 고정.
- 되돌림: 새 조건을 우선순위 1 앞으로 옮기고 `close > sma200_proxy` 가드를 제거한다(`if sma40_slope < _EARLY_REBOUND_SLOPE: return Rebound`) → 우선순위 1 행이 `Stage 4 Rebound`가 되어 RED.

**AC-ESL-009 — 분류 불가 판정 불변** (REQ-ESL-010)
- Given (가) `SMA40` NULL, (나) 30주 `SMA40_slope=None`, (다) `SMA10` NULL.
- Then `classify_stage_or_none`이 모두 `(None, None)`.
- 되돌림: `classify_stage_or_none`의 `SMA40_slope is None` 검사를 제거한다 → (나) RED.

### 경로 (`tests/test_stage_early_slope.py`, 합성 주봉 DB)

**AC-ESL-006 — 30주·40주가 같은 문턱** (REQ-ESL-006)
- Given 종목 하나가 40주(저장 `SMA40_Trend_4M=-0.21`)와 30주(격자 16칸 전 대비 -0.21이 되도록 만든 SMA30) 양쪽에서 `close > 장기선`, `Close < SMA10`. 40주 `classify_all(db, d)`, 30주 `classify_all(db, d, ma_weeks=30)`(`tests/test_stage_ma.py`의 합성 DB 방식).
- Then 양쪽 결과 `Stage 4 Rebound`.
- 되돌림: 기본 분기의 새 조건을 삭제한다 → 30주·40주 두 행이 모두 `Stage 2 Early`가 되어 RED(두 경로가 같은 `classify_stage`를 지난다는 사실의 증거이므로 한쪽만 RED가 되지 않는다).

**AC-ESL-007 — 진입 후보에서 Rebound 제외** (REQ-ESL-007)
- Given 합성 종목 2개: 기울기 -0.21인 X와 -0.07인 Y. 둘 다 `Close > SMA10 > SMA40`, `volume_ratio ≥ 1.5`, `RS ≥ 70`, `CHG_1M > 0`. 기울기가 0.5% 이하라 우선순위 2(정식 Stage 2)에 걸리지 않고, |기울기| > 2%라 Stage 3·1에도 걸리지 않아 기본 분기까지 내려온다(변경 전에는 둘 다 Early·후보).
- Then `screen_stage2_entry(db, d)` 결과에 Y는 있고 X는 없다.
- 되돌림: `_screen_from_stocks`의 조건 1(`stage_result.stage != 2`)을 제거한다 → X가 후보에 들어와 RED.

### 서비스 (`backend/tests/test_stage_early_slope_api.py`, 합성 DB)

**AC-ESL-008 — 분포와 `all_stocks`가 Rebound를 stage 4로 집계** (REQ-ESL-008, 013)
- Given 합성 DB: Rebound 1·Early 1·정식 Stage 2 1·Stage 4 1.
- Then `/api/stage/overview` 응답에서 `distribution.stage2`=2, `stage4`=2, `all_stocks`의 해당 종목 `stage_detail`이 `"Stage 4 Rebound"`, 응답 최상위·`all_stocks` 항목의 키 집합이 변경 전과 같다(새 키 없음).
- 되돌림: 분류기를 Rebound 없이 복원한다 → `stage2`=3으로 RED.

**AC-ESL-010 — 섹터 Stage 2 %가 Rebound를 뺀다** (REQ-ESL-009)
- Given 같은 섹터에 종목 5개(정식 Stage 2 1, Early 완만 1, Rebound 1, Stage 4 1, SMA40 None 1), `get_sector_detail`(소분류 `stage2_pct`)과 `sector_metrics` 집계.
- Then `stage2_pct == 50.0`(분모 4, 분자 2). Rebound를 포함하면 75.0이다.
- 집계 경로: `_aggregate_members`(`sector_metrics.py` 370행)에 `_Member.stage2`(`_build_member`, 340-342행: SMA10·SMA40이 모두 있으면 `classify_stage(...).stage == 2`, 하나라도 None이면 `None`)를 넣는다. 기울기는 Early 완만 -0.07, Rebound -0.21. 단위 %, 0~100; 분모는 `stage2`가 None이 아닌 4개, 분자는 정식 Stage 2와 Early 완만 2개 — 정의는 `sector_metrics.py` 476행 `sum(True)/len(valid)*100`). 변경 전에는 Rebound도 Early라 3/4 = 75.0이다. SMA40 None 멤버가 분모에서 빠지는지(5로 나누면 40.0)도 같은 시험에서 단언한다.
- 되돌림: 분류기 복원 → 75.0이라 RED.
- 새 prop·새 응답 필드가 없으므로 부모 컨테이너 렌더 시험은 해당 없음(REQ-ESL-013).

### 프런트 (`frontend/src/components/StockExplorer/__tests__/StockTable.earlySlope.test.tsx`, 신규)

**AC-ESL-011 — Rebound 배지는 s4, Early 배지는 기존과 같음(s2·s2-strong)** (REQ-ESL-011, 재감사 D1 반영)
- Given `Stage2Candidate` 행 3개: `{stage:4, stage_detail:'Stage 4 Rebound', rs_12m:50}`, `{stage:2, stage_detail:'Stage 2 Early', rs_12m:50}`, `{stage:2, stage_detail:'Stage 2 Early', rs_12m:75}`를 `StockTable`에 넣어 렌더한다.
- Then 첫 행 배지 클래스에 `stage-badge--s4`가 있고 `s2`·`s2-entry`가 없다. 둘째 행(RS 50)에는 `stage-badge--s2`가 있고 `s2-entry`·`s2-strong`이 없다. 셋째 행(RS 75)에는 `stage-badge--s2-strong`이 있다. ('Stage 2 Early'에는 'entry' 문자열이 없으므로 s2-entry 가지는 히트하지 않는다 — `StockTable.tsx` `getStageBadgeClass`.)
- 되돌림: `getStageBadgeClass`의 `if (stage === 4) return 'stage-badge--s4'`를 삭제한다 → 첫 행이 s1 배지로 RED.

### 불변·운영 DB

**AC-ESL-012 — 기울기 0·NULL 접힘 불변 (결정 D5)** (REQ-ESL-012)
- Given 합성 40주 DB에서 `SMA40_Trend_4M` NULL인 종목(SMA10·SMA40 존재). 관측 지점은 `classify_all`이 아니라 로더 행과 `classify_stage_or_none`이다(`classify_stage` 안에서도 None이 0.0으로 접히므로 `classify_all` 결과는 로더 변경에 반응하지 않는다).
- Then `_load_stocks_for_classification`이 돌려준 행의 `SMA40_slope == 0.0`(40주 접힘). 같은 종목을 30주 로더로 읽으면 `SMA40_slope is None`이고 `classify_stage_or_none`이 `(None, None)`. (`tests/test_stage_ma.py` 338-350행의 비대칭 시험과 겹치는 characterization이며 이 SPEC의 변경이 이 비대칭을 건드리지 않음을 새 파일에서 한 번 더 못 박는다.)
- 되돌림: 40주 로더 `float(r[4] or 0.0)`(병합 main 35f864c 기준 235행 — plan §G, 재감사 D2 반영. 이 SPEC의 M2 편집 후 작업 트리에서는 249행)를 `r[4]`로 바꾼다 → 행의 `SMA40_slope`가 `None`이 되어 `== 0.0` 단언이 RED.

**AC-ESL-013 — 12-03 운영 DB 분포 재현 (run-time 증거 항목, repo 시험 아님)** (REQ-ESL-001, 006)
- 이 AC는 repo의 pytest 파일이 아니라 `progress.md` §E.2에 출력 원문을 남기는 측정이다. `tests/conftest.py`가 DB 경로를 존재하지 않는 임시 경로로 돌리고 워크트리에는 `Output/stock_data_weekly.db`가 없어서, 운영 DB를 읽는 시험은 hermetic 시험 규칙과 충돌한다.
- Given 기본 체크아웃의 운영 `stock_data_weekly.db`(`mode=ro`), 기준일 2026-12-03. 계산은 `evidence/dist_overlay_12-03.py`와 같은 루프(SMA10 또는 SMA40이 None인 행, 그리고 30주에서 SMA가 있으나 `SMA40_slope`가 None인 행은 건너뛰고 `classify_stage`를 호출, 규칙 덧씌우기 부분만 제거해 변경된 `classify_stage`를 그대로 사용)로 한다. `classify_all`은 로드된 모든 행(12-03 기준 30주·40주 모두 2537행)을 분류하므로 합계가 2512·2515와 다르다 — 쓰지 않는다. 2512·2515의 근거: 2026-12-03 로드 2537행 중 30주는 SMA10/SMA40 None 11 + 기울기 None(SMA 있음) 14를 빼 2512, 40주는 SMA None 22를 빼 2515(`evidence/row_counts_12-03.py` 출력, research §4.1).
- Then 30주: S1 42·S2 307·S3 23·S4 2140(Early 208), 40주: S1 42·S2 316·S3 40·S4 2117(Early 202). 합계는 변경 전 분류 종목 수와 같다(30주 2512, 40주 2515). 숫자는 research §4 출력과 같다.
- 되돌림: 문턱을 `-0.05`로 바꾼다 → 숫자가 달라져 불일치(측정형이라 RED 대신 "숫자 불일치"를 관측해 §E.2에 적는다).

### 품질 게이트

**AC-ESL-014 — 타입 검사 오류가 M0 기준선을 넘지 않는다** (프런트 시험 파일 추가분 포함)
- `cd frontend && ./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 및 `-p tsconfig.test.json` 오류 수가 M0에서 측정한 기준선 이하이고, 이 SPEC의 새 시험 파일이 오류를 하나도 더하지 않는다(단일 기준: 변경 후 ≤ M0 측정값, 새 오류 0). 카드 지시는 기준선 0건, 프로젝트 메모(2026-12-03)는 app 2·test 3으로 서로 다르므로 M0에서 두 설정을 직접 돌려 `progress.md`에 적는다.
- 되돌림: 새 시험 파일에서 `Stage2Candidate` 필수 필드를 하나 뺀다 → `-p tsconfig.test.json` 오류 → RED.

**AC-ESL-015 — 회귀 기준선** 
- backend/tests + tests 실패 집합이 `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t50-fail-set.txt`(실패 4·오류 52, 56줄)와 같거나 그 부분집합이다. vitest 1154 통과 이상(`e2e/preset-flow.spec.ts` 수집 실패 1건은 기존). 이 SPEC이 바꾼 시험(§3)을 제외하면 신규 실패 없음.
- 되돌림: 해당 없음(측정형 AC) — M0 기준선과 M5 결과를 `progress.md`에 나란히 남긴다.

**AC-ESL-016 — 변경 범위와 문서** (REQ-ESL-014)
- `git diff --stat <M0 기준>..HEAD`의 변경 파일이 §2 허용 목록 안이다. `CHANGELOG.md`에 `SPEC-STAGE-EARLY-SLOPE-001`이 정확히 1회 나오고 변경 요약(Stage 2 감소·Rebound·섹터 Stage 2 %)을 담는다.
- 되돌림: 허용 목록 밖 파일 하나를 건드린다 → 이 AC 점검이 RED.

## §2 변경 허용 목록

| 파일 | 변경 |
|---|---|
| `my_chart/analysis/stage_classifier.py` | 상수 1 + 기본 분기 조건 + 독스트링 |
| `tests/test_stage_classifier.py` | 신규 단위 시험 추가 |
| `tests/test_stage_early_slope.py` (신규) | AC-006·007·012 (AC-013은 repo 시험이 아니라 `progress.md` §E.2 run-time 증거 항목) |
| `backend/tests/test_stage_early_slope_api.py` (신규) | AC-008·010 |
| `frontend/src/components/StockExplorer/__tests__/StockTable.earlySlope.test.tsx` (신규) | AC-011 |
| `.moai/specs/SPEC-STAGE-EARLY-SLOPE-001/**` | progress.md 등 |
| `CHANGELOG.md` | sync가 한 항목 추가 (**예외 행**, sync가 쓴다) |
| §3의 기존 시험 파일 | 예외 행 — 아래 표의 단언만 |

## §3 기존 시험 영향 후보 (grep 기반, 미확정 — M0에서 확정)

조사: `grep -rln "classify_stage|classify_all|screen_stage2_entry|Stage 2 Early|stage_detail|stage2_pct" tests backend/tests frontend/src`(research §6). 새 분기는 `close > 장기선 AND slope < -0.10`인 입력에서만 결과를 바꾼다. 아래는 그 입력을 만들 수 있는 후보다. **M0에서 각 파일의 fixture를 읽어 해당 여부를 확정한다.**

| 파일 | 영향 가능성 | 바뀔 단언 (한 줄) |
|---|---|---|
| `tests/test_stage_classifier.py` | 신규 추가. 기존 `_make_stock_row` 기본값 slope = (sma40−83)/83 > 0 | 기존 단언 변경 없음 예상. 기본 분기를 단언하는 `test_stage*`가 slope<-0.10이면 `Stage 4 Rebound`로 |
| `tests/test_stage_ma.py` | 낮음 | 읽은 fixture A·B·C는 slope가 +5%·+3%·+1%·0 또는 close<장기선이라 영향 없음(줄 95-112). 나머지는 M0에서 |
| `tests/test_rsr_m3_stage2_ratio_eval.py` | 낮음 | `_EARLY`는 slope +1.0, `_DECLINE`은 close<장기선 — 영향 없음 예상 |
| `tests/test_sector_stage2_slope_ratio_t54.py`, `backend/tests/test_sector_slope_ratio_t54.py` | 중간 | 기울기 비율 fixture가 -10% 미만 Early를 가질 수 있음 → `stage2` 판정 단언 |
| `tests/test_sector_metrics.py`, `tests/test_sector_aggregation.py`, `tests/test_aggregation_fixture.py`, `tests/test_sag_m6_router_wiring.py` | 중간 | `stage2_pct`·`stage2` 비율 단언 |
| `tests/test_golden_baseline.py` | 중간 | 분포 숫자를 고정한 `stage-overview.json` 골든이 있다면 `stage2`·`stage4` 수 |
| `backend/tests/test_stage_service.py`, `backend/tests/test_stage_30w_api.py` | 중간 | `distribution`·`all_stocks[].stage_detail` 단언 |
| `backend/tests/test_stage_volratio_null_t52.py` (재감사 D3 추가 — t52 신규) | 없음(확인) | M0 전수 grep(83파일)에 포함돼 확인했다. fixture 기울기 0.01(양수)이라 새 분기 무영향 |
| `backend/tests/test_sector_detail_service.py`, `backend/tests/test_sector_explore_api.py`, `backend/tests/test_group_by_api.py`, `backend/tests/test_weak_base_api.py` | 낮음~중간 | 소분류 `stage2_pct`·`stage_detail` 단언. **응답 키 집합 단언은 키가 늘지 않으므로 영향 없음** (결정 D6) |
| `backend/tests/test_price_badges_api.py` (`PBG_STRIP_KEYS`) | 없음 | 새 키 없음(결정 D6) |
| `tests/test_market_api.py`, `tests/test_sector_transitions_rank_alignment.py` | 중간 | 둘 다 위 grep에 걸린다. 후자는 전환 감지(`stage2_delta`)·순위 정렬 단언이라 plan R2와 직결 — 새 규칙으로 기준일마다 재계산되는지 M0에서 확인 |
| `tests/fixtures/golden/minor-groups/*`, `tests/fixtures/golden/pre-sector-ux/*` | 중간 | 골든 JSON 안의 `stage`·`stage2_pct` 값. 파일명은 M0에서 확정 |
| `frontend/src/**/__tests__/*` (research §6의 목록) | 낮음 | 응답을 목킹한 시험이라 분류기 변경에 영향 없음 |

예외 행은 M0 실측 후 확정된 파일·단언만 남긴다(과다 면책 방지).

## §4 커버 매트릭스

| REQ | AC |
|---|---|
| 001 | 001, 013 |
| 002 | 002 |
| 003 | 003 |
| 004 | 005 |
| 005 | 004 |
| 006 | 006, 013 |
| 007 | 007 |
| 008, 013 | 008 |
| 009 | 010 |
| 010 | 009 |
| 011 | 011 |
| 012 | 012 |
| 014 | 016 |
| (REQ 없음, 품질 게이트) | 014, 015 |
