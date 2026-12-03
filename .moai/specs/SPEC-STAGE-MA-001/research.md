# SPEC-STAGE-MA-001 사전 조사 (research)

> 카드 t50 (웨이브 6, aside 리뷰 F07). 읽기 전용 조사다. 코드·운영 DB를 바꾸지 않았다. 기준 커밋 7eb2796(main, t43~t46 병합), 워크트리 `.claude/worktrees` 아님 — `/Users/byunjungwon/orca/workspaces/my_chart/t50`. 운영 DB는 `file:...?mode=ro`로만 열었다(`Output/stock_data_weekly.db`, 마지막 기준일 2026-12-02, 832,847행).
> 파이썬은 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`(시스템 python3은 `mplfinance`가 없어 `import my_chart`가 실패 — 아래 §0 첫 실행 기록).

## §0 워크트리 확인

```
$ git rev-parse --show-toplevel
/Users/byunjungwon/orca/workspaces/my_chart/t50
$ git log --oneline -1
7eb2796 merge(t44): 시장·섹터·테마 표시 4건 — Breadth 현재값, ...
```

## §1 분류기가 읽는 입력과 판정 규칙 (`my_chart/analysis/stage_classifier.py`)

계획 문서의 줄 번호(76-78, 192-209)는 이 기준에서 그대로 맞다.

### 1.1 입력 (loader `_load_stocks_for_classification`, :186-232)

| 키 | 출처 | 줄 |
|---|---|---|
| `SMA10` | `stock_prices.SMA10` (주봉 10주 단순이동평균) | :193, :214 |
| `SMA40` | `stock_prices.SMA40` (주봉 40주) | :193, :215 |
| `SMA40_slope` | `stock_prices.SMA40_Trend_4M`를 **그대로** 비율로 쓴다 (:208 주석 "이미 비율로 계산됨") | :193, :209, :216 |
| `CHG_1M`, `Volume`, `VolumeSMA10`, `RS_12M_Rating`, `RS_1M_Rating` | 같은 쿼리 | :193-195 |

`classify_stage`는 `SMA10`을 `sma50_proxy`, `SMA40`을 `sma200_proxy`, `SMA40_slope`를 `sma200_slope`로 읽는다(:76-78). 이름이 "200일선 대용"이라 40주를 정한 것은 이 대응이다.

### 1.2 판정 규칙 (`classify_stage`, :55-158, 위에서 아래 우선순위)

상수(:23-29): Stage4 기울기 < −0.01, Stage2 기울기 > +0.005, Stage3 근접 ±0.07·기울기 ±0.02, Stage1 기울기 < 0.005(절댓값)·근접 ±0.05, Stage2 Strong RS > 60.

| 순위 | 조건 (SMA10=a, SMA40=b, 기울기=s) | 결과 | 줄 |
|---|---|---|---|
| 1 | a>0, 종가<a, b>0, 종가<b, s<−0.01 | Stage 4 | :87-96 |
| 2 | 종가>a, 종가>b, a>b, s>0.005 (RS>60이면 "Stage 2 Strong", 아니면 "Stage 2 Weak") | Stage 2 | :99-113 |
| 3 | b>0, \|종가−b\|/b ≤0.07, \|s\|≤0.02, a<b | Stage 3 | :118-131 |
| 4 | b>0, \|s\|<0.005, \|종가−b\|/b ≤0.05 | Stage 1 | :135-146 |
| 5 | b>0이고 종가>b → "Stage 2 Early", 아니면 "Stage 4 Late" | 2 / 4 | :150-158 |

`classify_stage_or_none`(:166-175)은 `SMA10` 또는 `SMA40`이 `None`이면 `(None, None)`(분류 불가). `screen_stage2_entry`(:238~)는 6조건 후보 선별이며 조건 3이 `SMA10 > SMA40`(골든 크로스)이다(:251, :290).

### 1.3 SMA40_Trend_4M의 실제 정의 (중요)

저장 열 이름은 "4M"이지만 **16주** 변화율이다. 적재 코드:

```
my_chart/price.py:141-145
    for months, label in [(1, "1M"), (2, "2M"), (3, "3M"), (4, "4M")]:
        price[f"SMA40_Trend({label})"] = price["SMA40"].pct_change(4 * months, fill_method=None)
```

운영 DB로 실증(삼성전자, 기준일 2026-12-02):

```
SMA40=247610.0  SMA40_Trend_4M=0.183604206500956
행 20개 중 [0]=2026-12-02 SMA40=247610.0, [16]=2026-08-14 SMA40=209200.0
SMA40[0]/SMA40[16]-1 = 0.183604206500956   ← 저장값과 일치(소수 15자리)
SMA40[0]/SMA40[4]-1  = 0.001516775537444115 ← 저장 SMA40_Trend_1M과 일치
```

따라서 30주 분류기가 40주와 같은 의미의 기울기를 쓰려면 `SMA30[t]/SMA30[t−16]−1`(격자 16칸 전)이 필요하다. 4칸(4주) 기울기가 아니다.

## §2 주봉 DB 열과 30주 값 (운영 DB 읽기 전용)

```
$ PRAGMA table_info(stock_prices)  (일부)
... 'SMA10','SMA20','SMA30','SMA40','SMA40_Trend_1M','SMA40_Trend_2M','SMA40_Trend_3M','SMA40_Trend_4M', ...
→ SMA30은 있고 SMA30_Trend_* 열은 없다(조사 때와 같다).
기준일 2026-12-02: 행 2539 / SMA30 NULL 11 / SMA40 NULL 22 / SMA40_Trend_4M NULL 46
지수 제외 종목: SMA30 비NULL 2526, SMA40 비NULL 2515, SMA30만 있고 SMA40은 NULL 11
```

- SMA30만 있고 SMA40이 없는 종목 11개는 16주 전 SMA30도 없어(감사 실측 0/11) 30주 기준에서도 분류 불가다. 반대로 40주에서 분류되던 3종목이 30주에서는 분류 불가가 된다(spec §5 D7). 40주 로더는 NULL 기울기를 0.0으로 접어(`stage_classifier.py:209`) 24종목을 분류한다 — 30주는 이를 이어받지 않는다.
- 줄 번호는 감사 확인 기준 근사치다: 로더 `:182-223`, `screen_stage2_entry` `:245`(조건 3 `:291`), `_CountingConn` `test_price_badges_api.py:398-420`. 위 표의 일부 인용은 몇 줄 어긋나며 run M0가 병합 main에서 다시 읽는다.
- 적재 코드 `my_chart/db/weekly.py:76-78`: `_REQUIRED_COLS` 주석 "SMA30 포함: 기존 주간 DB는 구 스키마로 감지돼 DROP 후 재생성 — 과거 값은 fetch 시점에 계산되므로 전체 재수집이 유일한 백필 경로다." → **열을 추가하면 테이블 정의가 바뀌어 운영 DB 전체 재수집이 필요하다**(`:80-95`의 구 스키마 감지 로직과 `:102-104` CREATE TABLE). 응답 단계 계산은 이 재생성이 필요 없다.

## §3 이미 있는 30주 표시값 (`my_chart/analysis/price_badges.py`) — 재사용 판단

| 항목 | 정의 | 줄 | 재사용 |
|---|---|---|---|
| `fetch_sma30_by_name(conn, date)` | 날짜 한 칸의 `{Name: SMA30}` 일괄 조회 | :168-174 | **재사용 가능** (같은 SQL을 16칸 전 날짜에도 쓸 수 있다) |
| `prev4_grid_date(grid_dates, ref_date)` | 정규 격자 위치로 **4칸** 전 날짜 | :150-163 | 4칸 고정이라 그대로는 불가 — 같은 규칙을 16칸으로 일반화한 새 함수 필요 |
| `sma30_slope_4w_pct` | `SMA30[T]/SMA30[T−4]−1` (%) | :93-100 | **재사용 불가** — 분류기 기울기는 16칸이다(§1.3) |
| `slope_state` | ±1% 3상태 | :102-111 | 표시용, 분류와 무관 |
| `_weekly30` | 표시 번들(sma30·position·거리·4주 기울기) | :232-278 | 표시용. Stage 판정 입력이 아니다 |

격자 위치 규칙의 근거: `prev4_grid_date` 독스트링(:152-157) "저장 SMA40_Trend_1M을 오차 0으로 재현하는 규칙". 16칸 전도 같은 규칙(격자 인덱스 −16)이 `SMA40_Trend_4M`을 재현함을 아래 §5 측정이 뒷받침한다(2026-08-14 = 격자 인덱스 361−16).

## §4 Stage 값을 쓰는 모든 곳 — 범위 분류

`grep -rnE "classify_stage|classify_all|_load_stocks_for_classification|screen_stage2_entry" --include='*.py' backend my_chart scripts` (테스트 제외) 결과와 `grep -rnEi stage`로 찾은 서비스·화면:

### 4.1 분류기 직접 호출 (백엔드)

| 호출처 | 입력 만드는 방식 | 응답/용도 |
|---|---|---|
| `backend/services/stage_service.py:295,326,364,417` | `_load_stocks_for_classification` + `classify_stage_or_none` + `screen_stage2_entry` | **`/api/stage/overview`** — 분포·섹터별·후보·전체 종목 |
| `backend/services/sector_detail_service.py:41-44` | 같은 loader + `classify_stage_or_none` | 중분류 `stage2_pct`, 상위 종목 `stage_detail` |
| `my_chart/analysis/sector_metrics.py:337` (`_build_member`) | **별도 loader** `_load_weekly_snapshot`(:76-110), 기울기 `_compute_slope(SMA40, SMA40_Trend_4M)` | 섹터 순위 `stage2_pct`, 섹터 집계 |
| `my_chart/analysis/sector_advanced.py:783, 881` | 별도 loader `_get_price_on_date`(:206-250), 같은 `_compute_slope` | 버블차트 `stage`, 트리맵 `stage`, 전환 감지(:965-1220) |
| `my_chart/analysis/price_badges.py:208` | `SMA40_slope` 행 값 재사용(`stage_basis` 근거) | 종목 표 배지 |
| `scripts/rs_eval/stage2_ratio_eval.py`, `scripts/spec_checks/check_price_badges_live.py` | 위 함수 직접 호출 | 평가·점검 스크립트 |

### 4.2 호출은 같아도 입력이 다른 곳 — 기존 불일치 (이 SPEC이 만든 것이 아니다)

`sector_metrics`와 `sector_advanced`는 `SMA40_slope`를 `_compute_slope(SMA40, SMA40_Trend_4M)` = `(SMA40 − Trend)/Trend`로 만든다. 그러나 `SMA40_Trend_4M`은 이미 변화율(§1.3)이라 이 식은 "이전 SMA40 값"을 가정한 것이다. 반면 `stage_service`·`sector_detail_service`는 저장값을 그대로 기울기로 쓴다. 같은 종목 같은 기준일에 두 경로의 Stage가 다를 수 있다. 측정(기준일 2026-12-02, SMA10·SMA40이 있는 지수 외 종목 2,515개):

```
stage_service식 기울기와 sector_metrics/advanced식 기울기로 각각 classify_stage 호출
→ Stage가 다른 종목: 46 / 2515
```

이 SPEC은 두 경로를 통일하지 않는다(범위 밖, spec §1.4). 그러나 "30주 선택을 섹터·버블까지 퍼뜨리는 전역 전환"이 이 불일치를 함께 안고 가야 함을 뜻하므로 결정 D2의 근거로 쓴다.

### 4.3 화면 소비 (프런트)

| 화면/모듈 | Stage를 얻는 경로 | 비고 |
|---|---|---|
| `StockExplorer.tsx:44-47` (+ `StageDistributionBar`, `StockTable`, `stockFilter.ts`) | `fetchStageOverview()` → `useQuery(buildQueryKey('stage-overview', {}))` | 쿼리 키에 매개변수가 없다 |
| `ChartGrid.tsx:133` (`ChartCell` 배지 `S{stage}`, `SectorStrip`, `SectorComparePanel` 비교 표) | `fetchStageOverview()` → `all_stocks`로 `stageMap` | 셀 배지·섹터 비교 표 |
| `MarketOverview.tsx:35` | `fetchStageOverview()` → `distribution.stage2`만 사용 | 시장 요약 카드 숫자 |
| 섹터 순위 `SectorRankingTable`(Stage 2 %) | `/api/sectors/ranking` → `sector_metrics` (§4.1 별도 경로) | 이 SPEC 기본 범위 밖 |
| `StockBubbleChart`, `TreemapHeatmap`, `SectorDetailPanel` | `/api/sectors/bubble`, treemap, `sector_detail_service` | 이 SPEC 기본 범위 밖 |
| 프리셋 필터(`filter-presets.ts` `stage1_accumulation`) | `ScreenRequest` → `screen_service`(`stock_meta`) — 분류기 경로가 아니다 | 이 SPEC 범위 밖. 참고: `screen_service.py:17,68`은 `stage_classifier._STAGE2_ENTRY_RS_MIN` 상수만 읽는다 |

`fetchStageOverview` 호출 지점은 정확히 3곳이다(StockExplorer·ChartGrid·MarketOverview). 시험이 이 호출 횟수를 단언한다: `StockExplorer.test.tsx:102`(1회), `:142`(4회), `FilterBar.tsx:18` 주석이 인용하는 AC-DFR-003("fetchStageOverview 계수 3").

시장 필터(`market`)는 `/stage/overview` 쿼리 매개변수이지만(`routers/stage.py:14-16`) 프런트는 보내지 않고 클라이언트에서 거른다(`StockExplorer.tsx:42` 주석). 따라서 이 SPEC이 추가할 `stage_ma`는 프런트가 처음 쓰는 쿼리 매개변수가 된다.

### 4.4 범위 구분 결론

- **국소(권장 기본)**: `/api/stage/overview` 한 응답이 만드는 값 — 종목 `stage`/`stage_detail`, `distribution`, `by_sector`, `stage2_candidates`, `stage_basis` — 과 그 소비 3화면.
- **전역(후속 또는 선택)**: 섹터 순위 `stage2_pct`·버블·트리맵·섹터 상세·전환 감지. 분류 입력 loader가 3곳(`stage_classifier`, `sector_metrics`, `sector_advanced`)으로 갈라져 있고 §4.2 불일치가 있다.

## §5 30주 기준과 40주 기준의 실측 차이 (운영 DB 읽기 전용, 프로토타입)

프로토타입(저장소에 두지 않음, 스크래치 스크립트): 격자 = KOSPI 행의 Date 정렬, 기준일 인덱스 361, 16칸 전 = 2026-08-14. 30주 기준은 `SMA40` 자리에 `SMA30`, 기울기 자리에 `SMA30[t]/SMA30[t−16]−1`을 넣고 **같은 임계값**으로 `classify_stage`를 호출했다.

```
SMA10·SMA40이 있는 종목 중 SMA30과 16칸 전 SMA30도 있는 종목 n=2512 (결측 3)
40주 분포: S1=43  S2=341  S3=43  S4=2085
30주 분포: S1=42  S2=491  S3=21  S4=1958
Stage가 달라진 종목: 225 / 2512 (9.0%)
전이: (1→2)3 (2→3)4 (2→4)23 (3→2)19 (3→4)13 (4→1)2 (4→2)155 (4→3)6
```

의미: 같은 임계값을 쓰면 30주 기준이 더 반응이 빠르고 Stage 2가 150개 늘어난다. 기본값을 40주로 유지해야 하는 이유(분포가 크게 바뀐다)와, 임계값을 따로 보정할지(D5)의 근거다.

주의: 이 프로토타입은 분류 규칙·임계값을 그대로 둔 단순 대입이며 aside가 말한 "와인스타인 원전의 30주선 기준"의 정확한 정의(예: 30주선 우상향 판정 기간)와 같다고 확인한 것은 아니다. 확인하지 못한 것으로 spec §7에 적는다.

## §6 병합 순서와 겹침 (같은 웨이브 t48 → t49 → t50)

이 카드 시점(main 7eb2796)에는 t48·t49가 병합되지 않았다. 둘이 먼저 바꿀 것으로 카드 지시·계획 문서가 적은 지점:

- t49(신규 상장주): `stage_service.py:415-419`(Stage 없는 종목 제외 제거), `schemas/stage.py:129-130`(`StageStock.stage`/`stage_detail` 선택화), `types/stage.ts:31`, `StockTable.tsx:418·:250`.
- t48(중분류 그룹): `stage_service.py:287`, `sector_service.py:21`, `screen_service.py:126`, `sector_advanced.py:292,710`, `market.py:37,109`, `sector_metrics.py:686`, `StockExplorer`/`stockFilter.ts`/`StockTable` 필터.

그래서 이 SPEC은 (a) `StageStock.stage`가 t49 이후 `int | null`임을 전제로 쓰고, (b) 같은 파일을 만지는 변경을 최소 줄 수로 두며, (c) run M0에서 병합 main으로 모든 줄 번호·심볼을 다시 읽는다(plan §G.1).

## §7 시험 영향 전수 조사

`grep -rlE "classify_stage|_load_stocks_for_classification|get_stage_overview|stage_service|/stage/overview|stage_basis|classify_all|screen_stage2_entry" backend/tests tests` 결과(20개)와 프런트 `fetchStageOverview|api/stage|stage_detail|stageFilter` 결과(35개)는 plan §D.3 표와 acceptance §2.3 예외 표에 개별 분류했다. 응답 키 집합 단언 시험: `test_price_badges_api.py:46`(PBG_STRIP_KEYS), `test_sector_explore_api.py:51`(BASE_KEYS), `test_value_leaders_api.py`(TV_STRIP_KEYS), `test_weak_base_api.py:299`(위 둘을 인용) — 응답 루트에 `stage_ma`가 더해지면 이 집합 비교가 깨질 수 있어 모두 예외 행으로 올렸다.
