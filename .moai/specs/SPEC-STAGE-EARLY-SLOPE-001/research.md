# SPEC-STAGE-EARLY-SLOPE-001 research

> 카드 t56 (웨이브 8, aside 12-03 I22). 읽기 전용 조사다. 코드·운영 DB를 바꾸지 않았다. 기준: main `4a23a86`, 워크트리 `WT-stage2-falling-ma`. 명령은 모두 이 워크트리에서 실행했고 운영 DB는 `sqlite mode=ro`로만 열었다(운영 주봉 DB 경로 `Output/stock_data_weekly.db`, 기준일 2026-12-03).

## §1 원인 — classify_stage 판정 순서와 상수

`my_chart/analysis/stage_classifier.py` (4a23a86, 줄 번호는 이 파일):

| 우선순위 | 줄 | 조건 | 결과 |
|---|---|---|---|
| 1 Stage 4 | 86-96 | `SMA10>0 & Close<SMA10 & SMA40>0 & Close<SMA40 & slope < -0.01`(`_STAGE4_SLOPE_THRESHOLD`, 줄 23) | Stage 4 |
| 2 Stage 2 | 98-114 | `Close>SMA10 & Close>SMA40 & SMA10>SMA40 & slope > 0.005`(줄 24) | RS>60(줄 25) Strong, 아니면 Weak |
| 3 Stage 3 | 116-132 | `SMA40>0`, `abs(Close−SMA40)/SMA40 <= 0.07`(줄 26), `abs(slope) <= 0.02`(줄 27), `SMA10 < SMA40` | Stage 3 |
| 4 Stage 1 | 134-145 | `SMA40>0`, `abs(slope) < 0.005`(줄 28), 근접 `<= 0.05`(줄 29) | Stage 1 |
| 5 기본 | 147-151 | `SMA40>0 & Close>SMA40` | **Stage 2 Early** (기울기 무관) |
| 5 기본(else) | 같은 분기 | 그 외 | Stage 4 Late |

(줄 번호는 `grep -n` 출력 기준이며 4a23a86 이후 이 파일은 바뀌지 않았다. M0에서 병합 main으로 다시 확인한다.) `classify_stage` 독스트링의 우선순위 3 설명은 Stage 3 근접을 ±3%로 적었으나 코드 상수는 `_STAGE3_PROXIMITY = 0.07`이다 — 기존 불일치이며 이 SPEC 범위 밖이다.

핵심: 우선순위 1~4에 걸리지 않은 종목은 `Close > SMA40`이기만 하면 기울기와 무관하게 5번(Stage 2 Early)이다. 기울기가 -21%여도 Stage 3(|slope|≤2%)·Stage 1(|slope|<0.5%)에 안 걸리므로 5번으로 온다.

**새 분기를 5번 안에 두면 Stage 3·1과 겹치지 않는다.** 5번은 3·1 판정 뒤라서, 새 문턱(-5%, -10%)은 3·1이 이미 가져간 |slope|≤2% 구간 밖(slope < -2%)에서만 작동한다. 문턱 -5%는 Stage 3의 기울기 범위(-2%~+2%) 밖이다.

## §2 기울기 단위 (30주·40주 동일, 비율)

- 40주: 로더 `stage_classifier.py` 줄 229 `slope = float(r[4] or 0.0)` — 저장 열 `SMA40_Trend_4M`을 비율 그대로 쓴다. 이 열은 "40주선 16주 변화율"이다(SPEC-STAGE-MA-001 research §1.3, 운영 DB 실증).
- 30주: `my_chart/analysis/stage_ma.py` 줄 130 `slope = (float(sma30) - float(prev)) / float(prev)`, `SLOPE_PREV_GRID_STEPS = 16`(줄 29) — 비율. 결과를 `SMA40_slope` 키에 넣는다(줄 137).
- 응답 노출: `price_badges._stage_basis`는 `slope × 100`을 `sma40_slope_pct`로 내린다(줄 213-232). 즉 `-0.21`은 `-21`(%)이다.
- 검증: 아래 §4의 운영 DB 계산에서 "기울기 < -0.10"에 해당하는 Early가 30주 264·40주 77개로, 카드가 말한 "-5% 미만 343개(30주)"와 정확히 일치한다(§4, `Early slope<-5% 343`). 두 경로가 같은 단위(비율)라는 증거다.

## §3 과거 성과 조사 (리더 실행, 읽기 전용)

출처: 이 SPEC 폴더 `evidence/backtest_result-step4.txt`(원본은 기본 체크아웃 `.moai/state/verify/t56-backtest/result-step4.txt`, 스크립트 `evidence/t56_backtest.py`; 다시 돌리기 `.venv/bin/python .moai/state/verify/t56-backtest/t56_backtest.py 4`). 4주 간격 기준일 68개(2021-07-02~2026-08-21).

30주 기준 Early의 16주 기울기 구간별:

| 구간 | 표본 | 8주 초과(중앙) | 13주 초과(중앙) | 13주 초과>0 | 13주 뒤 선 상승 | 13주 뒤 정식 Stage 2 |
|---|---|---|---|---|---|---|
| < -20% | 1280 | -5.7% | -8.1% | 35% | 34% | 13% |
| -20~-10% | 5383 | -2.3% | -3.3% | 42% | 47% | 18% |
| -10~-5% | 6298 | -1.1% | -1.4% | 45% | 58% | 21% |
| -5~-1% | 6365 | -0.4% | -0.3% | 49% | 70% | 24% |
| -1~+0.5% | 1779 | +0.3% | +0.4% | 52% | 85% | 28% |
| 기울기 0(결측 의심) | 423 | -4.8% | -4.4% | 42% | 70% | 20% |
| (비교) 정식 Stage 2 | 19281 | -0.4% | -0.4% | 49% | 96% | 31% |

40주 기준: < -20% -9.3%, -20~-10% -4.2%, -10~-5% -2.2%, -5~-1% -0.6%, -1~+0.5% -1.0%, 정식 -0.0%(13주 초과 중앙). 선 상승 비율 24·36·49·65·85%, 정식 96%.

해석: 30주에서 -5%보다 완만한 Early는 정식 Stage 2와 성과가 같다(-0.3% vs -0.4%). 40주는 -5~-1% -0.6%, -1~+0.5% -1.0%로 정식(-0.0%)보다 약간 낮다 — 30주만큼 같지는 않다. -10~-5%는 정식보다 약하다(-1.4%, 정식 Stage 2 전환 21% vs 31%). -10%보다 가파르면 하락 추세 안 반등에 가깝다(-3.3% 이하, 13주 뒤 선이 오른 비율 47% 이하). 이 SPEC의 문턱 -5%·-10%는 이 표의 경계에서 왔다.

한계(리더 주의 그대로): 상장폐지 종목이 표본에서 빠졌고(생존 편향), 4주 간격·13주 창이라 표본이 서로 겹치며, 주봉 Close의 수정주가 여부는 확인하지 못했다. 이 표는 문턱을 정하는 참고 자료이지 통계적 검정이 아니다.

## §4 운영 DB 12-03 분포 — 권장안을 덧씌운 계산 (읽기 전용)

스크립트: `evidence/dist_overlay_12-03.py` (분류 결과 `classify_stage`에 규칙을 덧씌우는 계산. 코드를 고치지 않았다. 입력은 `_load_stocks_for_classification`이 만든 행이며, 30주는 `compute_weekly_grid` 격자로 로더를 호출했다). 실행 출력 원문:

```
latest 2026-12-03 grid n 362
rows 2539 SMA40 notnull & Trend NULL 24
== 30주 == classified 2512, slope None 제외 14
 base stage {1: 42, 2: 571, 3: 23, 4: 1876} Early 472 slope<=0 407 <-5% 343 <-10% 264 ==0 0
 안(가) Early유지+<-10%→S4: {1: 42, 2: 307, 3: 23, 4: 2140}  Early 남음: 208
 안(나) -10~-5→S1, <-10→S4: {1: 121, 2: 228, 3: 23, 4: 2140}  Early 남음: 129
== 40주 == classified 2515, slope None 제외 0
 base stage {1: 42, 2: 393, 3: 40, 4: 2040} Early 279 slope<=0 188 <-5% 126 <-10% 77 ==0 1
 안(가) Early유지+<-10%→S4: {1: 42, 2: 316, 3: 40, 4: 2117}  Early 남음: 202
 안(나) -10~-5→S1, <-10→S4: {1: 91, 2: 267, 3: 40, 4: 2117}  Early 남음: 153
```

카드의 숫자(30주 Stage 2 571·Early 472·기울기≤0 407·-5% 미만 343, 40주 393·279·188)가 모두 재현된다.

| 구분 | 30주 S1 | S2 | S3 | S4 | Early | 40주 S1 | S2 | S3 | S4 | Early |
|---|---|---|---|---|---|---|---|---|---|---|
| 현재 | 42 | 571 | 23 | 1876 | 472 | 42 | 393 | 40 | 2040 | 279 |
| 안(가): -5%이상 Early, -10~-5% Early 유지, < -10% → S4 Rebound | 42 | 307 | 23 | 2140 | 208 | 42 | 316 | 40 | 2117 | 202 |
| 안(나): -10~-5% → Stage 1, < -10% → S4 Rebound | 121 | 228 | 23 | 2140 | 129 | 91 | 267 | 40 | 2117 | 153 |

Stage 2 총수 변화: 30주 571 → 307(가) / 228(나), 40주 393 → 316(가) / 267(나). 30주가 더 많이 줄어든다(30주선이 빨리 꺾이는 종목이 더 많이 Early로 잡혀 있었다). 분류 불가(기울기 None 14, 30주만)는 두 안 모두 분모에서 빠지며 변하지 않는다.

주의: 계산에서 "Early 유지 + 경고"는 stage·detail이 현재와 같다(경고는 표시 계층 문제). 새 세부명은 계산에서 `Stage 4 Rebound`(가칭)다.

### §4.1 합계 근거 재측정 (2026-12-04, 읽기 전용)

스크립트 `evidence/row_counts_12-03.py`(운영 DB `mode=ro`, 기준일 2026-12-03) 출력 원문:

```
date 2026-12-03
30주 loaded=2537 SMA10/SMA40 None=11 slope None(SMA 있음)=14 분류대상=2512
40주 loaded=2537 SMA10/SMA40 None=22 slope None(SMA 있음)=0 분류대상=2515
```

`dist_overlay_12-03.py`를 같은 날 다시 실행해 §4의 분포 숫자(30주 S2 307·S4 2140, 40주 S2 316·S4 2117 등)가 그대로 재현됨을 확인했다. `classify_all`(`stage_classifier.py` 263-281행)은 로드된 모든 행을 `classify_stage`에 넣으므로 합계가 2537이다. 섹터 집계(`sector_metrics._build_member`)는 SMA10·SMA40이 있는 행만 분류하므로 30주 2526·40주 2515이며, 30주 기울기 None 14행은 `classify_stage`가 0.0으로 접어 분류한다.

## §5 부수 발견 — 기울기 0(결측 의심)

리더 가설: 40주 로더 `float(r[4] or 0.0)`(줄 229)이 NULL 기울기를 0.0으로 접어 "평평함(Stage 1)"으로 판정한다. 운영 DB 12-03 측정(`evidence/null_slope_12-03.py`):

```
NULL slope & SMA40 notnull: 24 {'Stage 4 Late': 22, 'Stage 3': 1, 'Stage 2 Early': 1}
slope exactly 0.0 stored: 38
slope==0.0 loaded (NULL 접힘 포함) 판정: {'Stage 1': 38, 'Stage 4 Late': 22, 'Stage 3': 1, 'Stage 2 Early': 1}
```

- 12-03의 NULL 기울기 24종목(SMA40은 있음)은 접히면서 대부분 Stage 4 Late(22)로 갔고 Early는 1개뿐이다. 저장된 정확한 0.0은 38개이고 전부 Stage 1이다(0.0 저장 = 장기선 변화 없음, 접힘이 아니라 실제 값).
- 30주는 NULL을 접지 않는다(`stage_classifier.py` 줄 177 `classify_stage_or_none`의 `SMA40_slope is None` 검사; `stage_ma.py` 줄 128).
- 백테스트의 "기울기 0인 Early" 423·408건(68개 기준일 합산, 기준일당 약 6건)은 12-03의 Early 1건과 규모가 다르다. 즉 과거에는 NULL 접힘이 더 잦았을 수 있으나, 어느 쪽(접힘/실제 0)인지는 이 조사로 가를 수 없다 — **미확인**.
- 결론(작업자): 현재 시점 영향은 Early 1건뿐이라 이 SPEC의 새 분기가 다루는 문제(내려가는 선 위의 Early)와 성격이 다르다. 이 SPEC에서는 제외하고, 별도 카드로 올리는 쪽을 권장한다(결정 D5).

## §6 Stage 값·세부명 소비처 전수 (grep)

명령: `grep -rnE "Stage 2 Early|Stage 4 Late|stage_detail" --include='*.py' --include='*.ts' --include='*.tsx'`, `grep -rnE "classify_stage|classify_all|screen_stage2_entry|classify_stage_or_none|_load_stocks_for_classification" --include='*.py'` (워크트리, `.claude/worktrees`·node_modules 제외).

| 소비처 | 위치 | 새 분기의 영향 |
|---|---|---|
| 분류기 본체·후보 선별 | `stage_classifier.py` `classify_all`·`_screen_from_stocks`(조건 1 `stage_result.stage != 2` 제외) | Rebound(stage 4)는 진입 후보에서 자동 제외. Early 중 -10% 미만 후보가 빠진다 |
| 종목 분포·`all_stocks` | `stage_service.py` 줄 351-359(`classify_stage_or_none`로 분포 집계), 줄 444-470(`StageStock.stage_detail`) | Stage 2 개수 감소·Stage 4 개수 증가. 계약 변경 |
| 섹터 Stage 2 % (표·상세) | `sector_detail_service.py` 줄 32-44 `_load_weekly_classification`, 줄 146-156 | 소분류 `stage2_pct` 감소 |
| 섹터 지표 | `sector_metrics.py` 줄 342 `classify_stage(...).stage == 2` | 섹터 Stage 2 비율 입력 변화 |
| 섹터 고급 | `sector_advanced.py` 줄 789·887 `classify_stage`, 줄 796·897 `stage=` | 섹터 Stage 2 비율·전환 감지(`stage2_delta`)가 함께 변한다 |
| 가격 근거 | `price_badges._stage_basis`(줄 203) | 분류와 무관(기울기 값만 내림). 변경 없음 |
| 평가 스크립트 | `scripts/rs_eval/stage2_ratio_eval.py` | `classify_stage` 호출 — 숫자가 달라짐(스크립트 시험 `tests/test_rsr_m3_stage2_ratio_eval.py`는 기울기 +1.0 고정 입력이라 영향 없음 예상) |
| 프런트 배지 | `frontend/src/components/StockExplorer/StockTable.tsx` 줄 106-122 `getStageBadgeClass` | 정수 `stage`로 분기. `stage===4` → `stage-badge--s4`. 새 세부명 `Stage 4 Rebound`는 별도 매핑 없이 s4 배지가 된다. 문자열 판별은 `includes('entry')` 하나뿐이라 `Early`/`Rebound`가 오분류되지 않는다 |
| 프런트 세부명 표시 | `StockBubbleChart.tsx` 줄 194(툴팁), `types/stage.ts`·`bubble.ts`·`sector.ts`(`string \| null`, 열거형 아님) | 타입 변경 불필요(자유 문자열). 새 세부명은 툴팁에 그대로 나온다 |
| 프리셋 필터 | `backend/services/screen_service.py`, `frontend/src/presets/*` | 분류기와 무관(SPEC-STAGE-MA-001 plan §A.3과 같음) |
| 약세·베이스 목록 | `stage_service.py` 줄 556-615 `judge_base_candidate` 입력 | 분류 결과가 아니라 `weekly30.slope_state`·낙폭 등을 읽는다. 영향 없음(M0에서 확인) |
| 골든 기준선 | `tests/test_golden_baseline.py`, `tests/fixtures/golden/` | 분포 숫자를 고정했다면 단언이 바뀔 수 있다(M0 확인) |

프런트에 Stage 세부명 문자열 열거 목록은 없다(`stage_detail?: string | null` 자유 문자열). 새 세부명을 색 매핑에 넣을 필요는 없다 — stage 정수가 색을 정한다.

## §7 t52와의 겹침

t52는 같은 파일 `stage_classifier.py`의 `volume_ratio`(줄 84 `volume_ratio = volume / max(volume_sma10, 1.0)`, 줄 342 `volume_ratio = volume / max(volume_sma10, 1.0)` — 본 워크트리 기준 줄)를 고친다. 이 SPEC의 수정 위치는 줄 147-151(기본 분기)과 상수 블록(줄 23-29)이라 hunk는 다르지만 같은 파일이다. run은 t52가 main에 병합된 뒤 시작하고, M0에서 병합 main으로 줄을 다시 읽는다. 시험 파일 겹침: `tests/test_stage_classifier.py`(양쪽이 건드릴 수 있음).

## §8 확인하지 못한 것

- 기울기 0 Early의 과거 원인(접힘/실제 0) 가르기.
- 주봉 `Close`의 수정주가 여부(백테스트 한계).
- `tests/test_golden_baseline.py`가 분포 숫자를 단언하는지(파일은 읽었으나 단언 줄은 M0에서 확인).
- 분류 후 기존 시험 전체 실행 — 코드를 고치지 않는 단계라 새 분기를 넣은 상태의 시험 결과는 없다. 영향 시험은 grep으로 추렸다(acceptance §3).
