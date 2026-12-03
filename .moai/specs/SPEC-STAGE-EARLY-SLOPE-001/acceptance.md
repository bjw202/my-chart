# SPEC-STAGE-EARLY-SLOPE-001 인수 기준 (acceptance)

> 요구사항은 `spec.md` §3, 계획은 `plan.md`. D1~D6이 사용자 확정 전이라 AC는 **작업자 권장안**(D1 (가) Early 유지, D2 `Stage 4 Rebound`, D3 -10%, D4 동시, D5 제외, D6 노출 안 함)을 전제로 쓰였다. 줄 번호·파일 사실은 병합 main 기준으로 M0에서 다시 확인한다(plan §G). 모든 AC는 "되돌림" 한 줄을 갖는다: run은 그 한 줄을 실제로 되돌려 시험이 **RED가 되는 것을 관측**한 뒤 복구하고 GREEN을 확인해 `progress.md` §E.2에 출력 원문을 남긴다(교훈 #9).
>
> 분류기 입력 키는 `SMA40_slope`다(30주도 같은 키에 16칸 기울기가 들어 있다). 합성 행의 기울기는 비율(-0.21 = -21%).

## §1 인수 기준 (16개)

### 엔진 (`tests/test_stage_classifier.py`, 합성 행)

**AC-ESL-001 — 가파르게 내려가는 선 위 종목은 Stage 4 Rebound** (REQ-ESL-001)
- Given `close=105`, `sma10=110`(Close < SMA10이라 Stage 2·4 우선순위 조건 미충족), `sma40=100`, `sma40_slope=-0.21`.
- Then `classify_stage(row)` = `(stage=4, detail="Stage 4 Rebound")`.
- 되돌림: 기본 분기의 새 조건 `sma40_slope < _EARLY_REBOUND_SLOPE`를 삭제해 기존 `Stage 2 Early`로 둔다 → RED.

**AC-ESL-002 — 문턱 경계는 Early** (REQ-ESL-002)
- Given 위와 같은 입력, `sma40_slope`를 `-0.10`, `-0.0999`, `-0.1001`로 바꾼다.
- Then `-0.10`과 `-0.0999`는 `(2, "Stage 2 Early")`, `-0.1001`은 `(4, "Stage 4 Rebound")`.
- 되돌림: 비교 `<`를 `<=`로 바꾼다 → `-0.10` 행이 RED.

**AC-ESL-003 — -10%~-5% 구간은 Early 유지 (D1 (가))** (REQ-ESL-003)
- Given 같은 입력, `sma40_slope=-0.07`.
- Then `(2, "Stage 2 Early")`. (D1이 (나)로 확정되면 이 AC를 `(1, "Stage 1")`로 바꾸고 두 번째 문턱 상수 AC를 추가한다 — manager-spec 재위임.)
- 되돌림: 문턱 상수를 `-0.05`로 바꾼다 → RED.

**AC-ESL-004 — 종가가 장기선 아래이면 기울기와 무관하게 기존 결과** (REQ-ESL-005)
- Given `close=95`, `sma10=90`, `sma40=100`(Close > SMA10이라 Stage 4 조건 미충족), `sma40_slope=-0.21`.
- Then `(4, "Stage 4 Late")`(Rebound 아님).
- 되돌림: 새 분기에서 `close > sma200_proxy` 가드를 제거한다 → `Stage 4 Rebound`가 나와 RED.

**AC-ESL-005 — 우선순위 1~4 결과 불변** (REQ-ESL-004)
- Given 우선순위별 대표 입력 6개(Stage 4, Stage 2 Strong, Stage 2 Weak, Stage 3, Stage 1, 기울기 -0.21이 아닌 기본 분기 Early).
- Then 각 결과가 변경 전 기준 값(시험에 상수로 고정)과 같다.
- 되돌림: 새 분기를 우선순위 2 판정 앞으로 옮기고 가드를 제거한다 → Stage 4 입력이 바뀌어 RED.

**AC-ESL-009 — 분류 불가 판정 불변** (REQ-ESL-010)
- Given (가) `SMA40` NULL, (나) 30주 `SMA40_slope=None`, (다) `SMA10` NULL.
- Then `classify_stage_or_none`이 모두 `(None, None)`.
- 되돌림: `classify_stage_or_none`의 `SMA40_slope is None` 검사를 제거한다 → (나) RED.

### 경로 (`tests/test_stage_early_slope.py`, 합성 주봉 DB)

**AC-ESL-006 — 30주·40주가 같은 문턱** (REQ-ESL-006)
- Given 종목 하나가 40주(저장 `SMA40_Trend_4M=-0.21`)와 30주(격자 16칸 전 대비 -0.21이 되도록 만든 SMA30) 양쪽에서 `close > 장기선`, `Close < SMA10`. 40주 `classify_all(db, d)`, 30주 `classify_all(db, d, ma_weeks=30)`(`tests/test_stage_ma.py`의 합성 DB 방식).
- Then 양쪽 결과 `Stage 4 Rebound`.
- 되돌림: `classify_stage`의 새 조건에 `ma_weeks` 같은 분기를 넣어 30주 입력만 제외한다(또는 기존 분기 복원) → 30주 행 RED.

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
- Given 같은 섹터에 종목 4개(정식 Stage 2 1, Early 완만 1, Rebound 1, Stage 4 1), `get_sector_detail`(소분류 `stage2_pct`)과 `sector_metrics` 집계.
- Then `stage2_pct`=50.0(4개 중 2개). Rebound를 포함하면 75.0이다.
- 되돌림: 분류기 복원 → 75.0이라 RED.
- 새 prop·새 응답 필드가 없으므로 부모 컨테이너 렌더 시험은 해당 없음(REQ-ESL-013).

### 프런트 (`frontend/src/components/StockExplorer/__tests__/StockTable.earlySlope.test.tsx`, 신규)

**AC-ESL-011 — Rebound 배지는 s4, Early는 s2-entry 유지** (REQ-ESL-011)
- Given `Stage2Candidate` 행 2개: `{stage:4, stage_detail:'Stage 4 Rebound', rs_12m:50}`, `{stage:2, stage_detail:'Stage 2 Early', rs_12m:50}`를 `StockTable`에 넣어 렌더한다.
- Then 첫 행 배지 클래스에 `stage-badge--s4`, 둘째 행에 `stage-badge--s2-entry`가 있다. `Rebound` 행에 `s2-entry`가 없다.
- 되돌림: `getStageBadgeClass`의 `if (stage === 4) return 'stage-badge--s4'`를 삭제한다 → 첫 행이 s1 배지로 RED.

### 불변·운영 DB

**AC-ESL-012 — 기울기 0·NULL 접힘 불변 (D5)** (REQ-ESL-012)
- Given 합성 40주 DB에서 `SMA40_Trend_4M` NULL인 종목(SMA10·SMA40 존재).
- Then 40주 `classify_all`이 NULL을 0.0으로 접어 분류한다(characterization — 현재 결과와 같음). 30주는 분류 불가.
- 되돌림: 40주 로더 `float(r[4] or 0.0)`를 `None` 전달로 바꾼다 → RED.

**AC-ESL-013 — 12-03 운영 DB 분포 재현 (읽기 전용)** (REQ-ESL-001, 006)
- Given 운영 `stock_data_weekly.db`(`mode=ro`), 기준일 2026-12-03, 변경 후 `classify_all`.
- Then 30주: S1 42·S2 307·S3 23·S4 2140(Early 208), 40주: S1 42·S2 316·S3 40·S4 2117(Early 202). 합계는 변경 전 분류 종목 수와 같다(30주 2512, 40주 2515). 숫자는 research §4 출력과 같다(D1~D3가 권장안일 때).
- 되돌림: 문턱을 `-0.05`로 바꾼다 → 숫자가 달라져 RED.

### 품질 게이트

**AC-ESL-014 — 타입 검사 오류 0건** (프런트 시험 파일 추가분 포함)
- `cd frontend && ./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 및 `-p tsconfig.test.json` 오류 0건(기준선 두 설정 모두 0).
- 되돌림: 새 시험 파일에서 `Stage2Candidate` 필수 필드를 하나 뺀다 → `-p tsconfig.test.json` 오류 → RED.

**AC-ESL-015 — 회귀 기준선** 
- backend/tests + tests 실패 집합이 `t50-fail-set.txt`(실패 4·오류 52)와 같거나 그 부분집합이다. vitest 1154 통과 이상(`e2e/preset-flow.spec.ts` 수집 실패 1건은 기존). 이 SPEC이 바꾼 시험(§3)을 제외하면 신규 실패 없음.
- 되돌림: 해당 없음(측정형 AC) — M0 기준선과 M5 결과를 `progress.md`에 나란히 남긴다.

**AC-ESL-016 — 변경 범위와 문서** (REQ-ESL-014)
- `git diff --stat <M0 기준>..HEAD`의 변경 파일이 §2 허용 목록 안이다. `CHANGELOG.md`에 `SPEC-STAGE-EARLY-SLOPE-001`이 정확히 1회 나오고 변경 요약(Stage 2 감소·Rebound·섹터 Stage 2 %)을 담는다.
- 되돌림: 허용 목록 밖 파일 하나를 건드린다 → 이 AC 점검이 RED.

## §2 변경 허용 목록

| 파일 | 변경 |
|---|---|
| `my_chart/analysis/stage_classifier.py` | 상수 1 + 기본 분기 조건 + 독스트링 |
| `tests/test_stage_classifier.py` | 신규 단위 시험 추가 |
| `tests/test_stage_early_slope.py` (신규) | AC-006·007·012·013 |
| `backend/tests/test_stage_early_slope_api.py` (신규) | AC-008·010 |
| `frontend/src/components/StockExplorer/__tests__/StockTable.earlySlope.test.tsx` (신규) | AC-011 |
| `.moai/specs/SPEC-STAGE-EARLY-SLOPE-001/**` | progress.md 등 |
| `CHANGELOG.md` | sync가 한 항목 추가 (**예외 행**, sync가 쓴다) |
| §3의 기존 시험 파일 | 예외 행 — 아래 표의 단언만 |

## §3 기존 시험 영향 전수 (예외 행)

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
| `backend/tests/test_sector_detail_service.py`, `backend/tests/test_sector_explore_api.py`, `backend/tests/test_group_by_api.py`, `backend/tests/test_weak_base_api.py` | 낮음~중간 | 소분류 `stage2_pct`·`stage_detail` 단언. **응답 키 집합 단언은 키가 늘지 않으므로 영향 없음** (D6 권장안 기준) |
| `backend/tests/test_price_badges_api.py` (`PBG_STRIP_KEYS`) | 없음 | 새 키 없음(D6). D6이 "노출"로 바뀌면 키 집합 단언이 바뀐다 |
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
