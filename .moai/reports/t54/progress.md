# t54 — 섹터 Stage 2 %의 40주선 기울기 입력 수정 (progress)

- 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t54` (브랜치 `WT-sector-slope-ratio`, main `ab7fabb`에서 시작)
- 작업일: 2026-12-03
- 명령·출력 원문: `.moai/state/verify/t54/`(git 무시) — 본 문서에는 명령과 출력 끝부분만 적음

## 1. 결함 요약

저장 열 `SMA40_Trend_4M`은 이미 "40주선의 16주 변화율" 비율이다(운영 DB 실측 재확인:
삼성전자 2026-12-03 바 SMA40=247,822.5, 저장값 0.18461998 — 리더 실측 0.184620과 일치).
종목 Stage 로더(`my_chart/analysis/stage_classifier.py:229`)는 이 비율을 기울기 입력으로
그대로 쓴다. 그런데 두 곳이 이 비율을 "16주 전 40주선 가격"으로 보고
`_compute_slope(sma40, 비율)` = `(sma40 − 비율)/비율`을 계산했다. 결과는 비율의 부호만
남은 거대한 값이라 기울기 기준(> 0.5%, < −1%, |x| < 0.5%)이 사실상 부호 판정이 됐다.

- `my_chart/analysis/sector_metrics.py:103` `_load_weekly_snapshot` — 섹터 Stage 2 %(섹터 순위 표·버블·트리맵의 집계)
- `my_chart/analysis/sector_advanced.py:240` `_get_price_on_date` — 종목 버블(compute_stock_bubble)·트리맵(compute_treemap_data)의 종목 Stage

수정: 두 곳 모두 `SMA40_slope`에 저장 비율을 그대로 넣고(종목 Stage 로더와 동일 입력),
`_compute_slope` import를 제거했다. 변수명도 `sma40_4w_ago`/`sma40_prev`(오해 유발)에서
`sma40_trend_ratio`로 바꿨다.

## 2. 조사 기록 (카드 지시 사항)

### 2-1. `"SMA40_Trend_4M"` dict 키를 읽는 소비자 — 없음

`sector_advanced._get_price_on_date`가 같은 dict에 `"SMA40_Trend_4M": sma40_prev`를
넣지만, `grep -rn '\.get("SMA40_Trend_4M")\|\["SMA40_Trend_4M"\]' --include="*.py"` 전역
검색 결과 **읽는 곳은 없다**(할당만 존재). 키는 원본 값 유지용으로 그대로 두고 소비자
없음을 코드 주석에 적었다.

### 2-2. SMA40_Trend_4M NULL(신규 상장 등) 처리 — 종목 Stage vs 섹터 집계

- 종목 Stage(40주 로더, `stage_classifier.py:229`): NULL → `float(r[4] or 0.0)`로 **0.0 접기**.
  `stage: null` + `stage_missing_reason: "insufficient_history"`(t49 계열)는 SMA10·SMA40·
  SMA40_slope가 None일 때(`classify_stage_or_none`, `backend/services/stage_service.py:493`)
  이며, 40주 로더는 NULL 기울기를 0.0으로 접으므로 **비율만 NULL인 종목은 stage 값이 나온다**
  (`stage_classifier.py:176` 주석도 "40주 로더는 NULL 기울기를 0.0으로 접어 이 검사에 걸리지
  않는다(기존 비대칭)"라고 명시).
- 섹터 집계(`_load_weekly_snapshot`): NULL → `float(r[4] or 0.0)` → 0.0 접기. `_build_member`는
  SMA10/SMA40이 None이면 `stage2=None`으로 분모 제외(stage 커버리지)한다.
- 결론: **NULL 비율 → 0.0 접기는 양쪽이 동일**하다. 섹터 집계의 NULL 처리는 이 카드에서
  바꾸지 않았고(지시 준수), 수정 후에도 NULL 종목의 섹터 기울기 입력은 0.0이다. 실측:
  스냅숏 2,539행 중 SMA40_Trend_4M NULL 46행.

### 2-3. 기울기가 섹터 순위(composite_score)나 다른 지표에 들어가는지

- **안 들어간다.** composite_score·rank는 기간 초과수익률(`excess_returns`, AG-8/AG-9)만으로
  계산된다(`sector_metrics.py` `_rank_sectors`, `_COMPOSITE_WEIGHTS`). 코드상 확인 + 실측 이중
  확인: 전후 29개 대분류 섹터의 rank·composite가 **1건도 불변**(아래 5절).
- `SMA40_slope`를 소비하는 곳: ① 섹터 집계 → `_build_member` → `classify_stage` →
  `stage2_pct`(+stage 유효 수 커버리지 — 값 불변, 분모만) ② `compute_stock_bubble`
  (stage·stage_detail) ③ `compute_treemap_data`(stage). RRG·섹터 버블·섹터 가격 지수는
  slope를 안 쓴다(sector_advanced 340·596행 호출부는 Close/Volume/CHG 계열만 사용).
- 그 밖의 `SMA40_Trend_4M` 사용처는 모두 저장 비율을 올바르게 쓰거나 단순 덤프라 영향 없음:
  `price_badges.py:215`(저장 비율 직접 사용 — t49 계열에서 이미 올바름),
  `screening/momentum.py:143`(엑셀 덤프 열 나열), `db/weekly.py`(저장 열 정의),
  `stage_ma.py`(30주 로더 — 격자 16칸 기울기 자체 계산, 무관).
  `backend/services/market_service.py`는 t53 소관이라 건드리지 않았다.

## 3. 회귀 기준선 (코드 수정 전 측정, 2026-12-03)

- `pytest tests -q`: **1346 passed, 1 skipped, 95 deselected, 1 xpassed**, exit 0
- `pytest backend/tests -q`: **4 failed, 785 passed, 8 skipped, 52 errors**, exit 1
- 실패·오류 56줄 집합이 리더 기준선(`.moai/state/verify/9fda51a9-w6/t50-fail-set.txt`)과
  **완전히 동일**(diff로 확인): `baseline-failed-backend.txt` 저장
- 이 카드는 서버(파이썬)만 고치므로 프런트 vitest·tsc 기준선은 대상 아님(공통 규칙 §2)

## 4. 재현 시험 → 수정 → GREEN → 되돌림 RED

### 재현 시험 (수정 전 RED — 2026-12-03 관측)

비율 0.02(상승)·−0.003(평탄)·−0.03(하락)+NULL 픽스처로 두 경로 각각 시험 작성:

- `tests/test_sector_stage2_slope_ratio_t54.py` (sector_metrics 경로, 4 시험)
- `backend/tests/test_sector_slope_ratio_t54.py` (sector_advanced 경로, 3 시험)

수정 전 실행 결과(관측):

```
7 failed, 1 warning in 9.80s
FAILED tests/...::test_snapshot_slope_is_stored_ratio
FAILED tests/...::test_sector_stage_judgment_matches_stock_stage
FAILED tests/...::test_member_stage2_flag_matches_stock_stage
FAILED tests/...::test_flat_ratio_stock_is_not_stage4
FAILED backend/...::test_price_row_slope_is_stored_ratio
FAILED backend/...::test_stage_judgment_matches_stock_stage
FAILED backend/...::test_flat_ratio_stock_is_not_stage4
```

핵심 관측(백엔드 파일 실패 메시지, 픽스처 평탄종목):

```
AssertionError: 평탄종목(비율 −0.003)이 Stage 4 로 판정됐다 — 부호만으로 판정한 결함의 재현
assert 4 == 1
 +  where 4 = StageResult(name='평탄종목', stage=4, ..., sma200_slope=-33334.333333333336, ...)
```

평탄 종목(비율 −0.003, 진짜 판정 Stage 1)이 부호만으로 Stage 4로 판정됐다.
참고: 첫 RED 실행에서 tests 쪽 판정 비교 2개 시험은 시험 자체 버그(스냅숏 dict에 `Name`
키 없음 — `_build_member`가 `{**row, "Name": name}`으로 보완하는 구조)로 KeyError가 섞여
실패했다. 시험을 고친 뒤 되돌림 RED(아래)에서 결함 기인 실패를 다시 관측했다. 첫 RED에서
나머지 5개(기울기 값 2개·평탄 Stage4 2개·백엔드 판정 비교 1개)는 결함 기인 실패였다.

### 수정 (GREEN)

- `sector_metrics.py`: `_compute_slope(sma40, sma40_4w_ago)` → 저장 비율 그대로, import 정리
- `sector_advanced.py`: `_compute_slope(sma40, sma40_prev)` → 저장 비율 그대로, import 정리

수정 후: **7 passed, 1 warning in 9.53s** (exit 0) — 종목 Stage(classify_stage) 판정과
섹터 경로 판정이 픽스처 4종(상승/평탄/하락/NULL) 전부 동일. (`green-after-fix.txt`)

### 되돌림 RED (핵심 줄 되돌려 실패 관측 → 복원 → git diff 확인)

- `sector_metrics.py`(`"SMA40_slope": _compute_slope(...)` 복원): **3 failed, 1 passed**
  — `평탄종목: 섹터 경로 판정(4/Stage 4) != 종목 Stage 판정(1/Stage 1)`,
  `상승종목: SMA40_slope 가 저장 비율(0.02)이 아니다 — got 4999.0` (`revert-red-sector_metrics.txt`)
- `sector_advanced.py`(동일 복원): **3 failed**
  — 같은 결함 메시지 재현 (`revert-red-sector_advanced.txt`)
- 복원 후 `git diff`에서 되돌림 흔적 0건(원상 확인)

## 5. 운영 DB 읽기 전용 실측 (서버 기동 없음, 임시 복사본 대상)

방법: 운영 DB(weekly 390MB·daily 533MB)를 임시 디렉터리로 복사해 `compute_sector_aggregates`
와 `get_stage_overview`를 직접 호출했다(공통 규칙 §5 — 운영 파일에 연결 자체를 안 함).
"고치기 전" 값은 고친 `_load_weekly_snapshot` 위에 결함 계산(`_compute_slope(sma40, 저장비율)`)
을 씌운 래퍼로 **같은 집계 경로**를 재현했다. 기준 바: 격자 최신 `2026-12-03`(진행 중 주 바,
is_partial_week=true — 화면 최신 바와 동일). registry는 운영 `Input/sectormap-original.xlsx`
(워크트리 것과 md5 동일 확인). 스크립트·전문: `.moai/state/verify/t54/measure_t54.py`,
`live-measurement.json`/`live-measurement.txt`.

### 대분류 섹터 Stage 2 % 전후 (29개 중 12개 변화, 전부 하향)

| 섹터 | 전(%) | 후(%) | 차(%p) |
|---|---|---|---|
| 비철금속 | 17.65 | 14.71 | −2.94 |
| 음식료 | 17.24 | 14.66 | −2.59 |
| 전자제품 | 24.73 | 22.58 | −2.15 |
| 화장품 | 28.85 | 26.92 | −1.92 |
| 에너지 | 6.56 | 4.92 | −1.64 |
| 방송미디어 | 20.97 | 19.35 | −1.61 |
| 통신 | 21.54 | 20.00 | −1.54 |
| 기계 | 16.05 | 14.81 | −1.23 |
| 석유화학 | 12.05 | 10.84 | −1.20 |
| 전문서비스 | 21.21 | 20.20 | −1.01 |
| 건설 | 15.75 | 14.96 | −0.79 |
| Auto | 10.29 | 9.56 | −0.74 |

12개 모두 하향(상향 0) — 결함이 0 < 비율 ≤ 0.5% 종목을 전부 Stage 2로 부풀렸다는 방향과 일치.

### 중분류(group_by=minor): 149개 중 **13개** 변화

### 섹터 순위·composite: 불변

29개 섹터의 rank·composite_score 전후 **0건 변화** — 기울기가 순위에 안 들어감을 코드와
실측으로 이중 확인했다. 섹터 순위 화면(표·Bump)은 이 수정의 영향이 없다.

### 섹터 Stage 2 % vs `/api/stage/overview` by_sector(종목 Stage)

종목 Stage 분포(불변 — 종목 경로는 원래 올바름): 1기 42 / 2기 393 / 3기 40 / 4기 2,040 /
미분류 22 / 총 2,537. 수정 후 섹터 Stage 2 %와 비교(29개 공통 섹터):

- **29개 전부 ±2%p 이내**, 평균 |차| **0.027%p**, 최대 **0.28%p**(인터넷), 조선 0.11,
  지주사 0.00 등.
- 남는 차이의 원인: ① 분모·유니버스 차이 — 섹터 집계는 유효 유니버스·AG-5(구성종목 5 미만
  제외)·시장 필터를 적용하고 SMA10/SMA40 결측 종목을 stage 분모에서 제외하는 반면,
  by_sector는 registry 스냅숏 전 종목(미분류 22 포함)이 분모다 ② 같은 원인의 소수 섹터
  종목 수 차이(둘 다 stage2_pct는 등가중). 결함이 있을 때와 달리 이제 두 화면이 같은
  종목 Stage 정의를 공유한다.

### 종목 버블·트리맵 경로

`_get_price_on_date` 경로 2,537종목 중 **43종목** Stage가 바뀐다(버블·트리맵 양쪽 같은
입력). 기울기 값 자체는 전 종목에서 부호만 남던 거대값 → 실제 비율(예: 4999.0 → 0.02).

## 6. 변경 파일 목록 (한 줄씩)

- `my_chart/analysis/sector_metrics.py` — `_load_weekly_snapshot` 기울기 입력을 저장 비율로(1줄 + 주석), `_compute_slope` import 제거
- `my_chart/analysis/sector_advanced.py` — `_get_price_on_date` 기울기 입력을 저장 비율로(1줄 + 주석), `_compute_slope` import 제거
- `tests/test_sector_stage2_slope_ratio_t54.py` — 신설(4 시험: 기울기 값·판정 일치·멤버 stage2 플래그·평탄 Stage1) — 기존 시험 수정 없음
- `backend/tests/test_sector_slope_ratio_t54.py` — 신설(3 시험: 기울기 값·판정 일치·평탄 Stage1) — 기존 시험 수정 없음
- 골든 파일·기존 시험 단언 갱신: **해당 없음** — 기존 시험 중 SMA40_slope 값이나 섹터 Stage 2 % 숫자를 고정해 둔 단언은 없었고, 키 집합 변화도 없다(값만 바뀜). 전체 회귀에서 신규 실패 0으로 확인(§7).

## 7. 수정 후 전체 회귀 + 검증 명령 원문

명령(공통 규칙 §1 — 절대 경로 venv·HOME/GOOSE 격리, 작업 디렉터리 = 워크트리 루트):

```
HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) \
  /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest tests -q
HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) \
  /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest backend/tests -q
```

- `pytest tests -q` (수정 후): **1350 passed, 1 skipped, 95 deselected, 1 xpassed**,
  exit 0 — 기준선 1346 + 신규 시험 4. **실패 0(기준선과 동일)**
- `pytest backend/tests -q` (수정 후): **4 failed, 788 passed, 8 skipped, 52 errors**,
  exit 1 — 기준선 785 + 신규 시험 3. FAILED/ERROR 56줄 집합이 기준선과
  **diff로 완전 동일**(`after-failed-backend.txt` vs `baseline-failed-backend.txt`) —
  **신규 실패 0**. 기준선 4 failed + 52 errors는 본 카드와 무관한 기존 문제다.
- 이 카드는 프런트를 고치지 않으므로 vitest·tsc 기준선은 측정 대상이 아니다(공통 규칙 §2
  서버 카드 기준). `tests/test_registry.py` 흔들림도 없었다(단독 재실행 불필요).

### 확인하지 못한 것 / 잔여

- 화면(브라우저) 전수 확인은 하지 않았다 — 공통 규칙 §5대로 병합 뒤 리더 몫이다.
- 첫 RED 실행에서 tests 쪽 판정 비교 2개 시험은 시험 자체 버그(KeyError — 스냅숏 dict에
  Name 키 없음)가 섞여 실패했다. 시험을 고친 뒤 되돌림 RED에서 결함 기인 실패를 각 파일별로
  재관측했으므로 RED 근거는 성립하지만, 첫 RED의 그 2개 실패는 결함 기인이 아니었다(§4 참조).
- `/api/stage/overview` by_sector와의 남는 차이(평균 0.027%p)의 원인을 분모·유니버스 차이로
  특정했으나, 종목별 레벨 대조까지는 하지 않았다(섹터 합계 레벨 실측만).
- `backend/services/market_service.py`(t53 소관)와의 상호작용은 검증하지 않았다 — t53이
  같은 계열 지수 기울기를 고치므로 병합 시 충돌 여부는 리더가 확인할 것(파일 자체는 안 겹침).
- 되돌림 RED는 각 파일당 핵심 줄 1줄 + 임시 import 1줄을 되돌리는 방식이었다(함수 참조
  유지를 위해 import도 함께). 복원 후 git diff로 되돌림 흔적 0건 확인했다.

### 임시 자원 정리

- 운영 DB 임시 복사본(`t54_measure_*`, ~900MB): 측정 후 삭제(§8 이전 완료)
- `/tmp/t54_dircheck.py`: 삭제 완료
- 증거 파일(`.moai/state/verify/t54/`): git 무시 영역 — 인용 근거로 보존
