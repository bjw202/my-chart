# SPEC-WEAK-BASE-LISTS-001 사전 조사 (research)

> 읽기 전용 조사다. 코드를 바꾸지 않았고 개발 서버를 띄우지 않았다. 운영 DB는 `mode=ro`로만 열었다(`Output/stock_data_weekly.db`). 명령과 출력 원문 중 길이가 긴 것은 요약하고 줄 번호를 남겼다. 기준 커밋: `eb55199`(main, 브랜치 `WT-weak-base-lists`). **줄 번호는 이 커밋 기준이며, 병합 main(0eb7795) 재조회 결과는 `plan.md` §G.1.1이 현재 기준이다.**

## §1 정의 두 개를 계산하는 데 필요한 값이 서버에 이미 있는가

보고서 정의(`swing-scan-feedback-2026-12-01.md:81-82`):

- 무너진 옛 주도주 = RS 등급 13주 전 85 이상 → 지금 60 미만, 거래대금 50억 이상.
- 베이스 후보 = 하락 뒤 30주선 평평, 13주 박스 폭 30% 이내, RS 3개월 +5% 이상.

| 필요한 값 | 서버에 있는가 | 근거 (명령 또는 코드 줄) | 판정 |
|---|---|---|---|
| 현재 RS 등급(12M) | 있음 | `StageStock.rs_12m` — `backend/schemas/stage.py:99`; 조립 `backend/services/stage_service.py:397,413` | 재사용 |
| RS 등급 13주 전 값 | 저장은 있고 응답에는 없음 | `weekly.relative_strength`는 날짜별 행을 가진다(운영 DB: 307개 날짜, 2021-01-22~2026-12-01, 최근 날짜 2,386행; 컬럼 `Name, Date, RS_12M_Rating, RS_6M_Rating, RS_3M_Rating, RS_1M_Rating` — `my_chart/db/weekly.py:46-51,491-498`). 응답 필드·질의는 없다(`grep -rn "relative_strength" my_chart backend`가 가리키는 읽기 질의는 모두 단일 날짜 `WHERE Date = ?`: `stage_classifier.py:196`, `sector_advanced.py:263`, `meta_service.py:240`) | **새로 계산** (날짜 1회 일괄 질의 추가) |
| 거래대금(5일 평균, 억원) | 있음 | `StageStock.avg_tv_5d` — `backend/schemas/stage.py:122`; 하한 상수 `TvThresholds.leader_floor = 50.0` — `my_chart/analysis/trading_value_metrics.py:57-65` | 재사용 (50억 하한은 같은 상수) |
| 30주선 기울기·평평 판정 | 있음 (S2, t36) | `Weekly30Model.sma30_slope_4w_pct`, `slope_state`(±1%·4칸) — `backend/schemas/stage.py:56-63`; 엔진 `my_chart/analysis/price_badges.py:100-125`(`SLOPE_FLAT_BAND_PCT = 1.0`) | 재사용 |
| 13주 박스 폭 | 없음 | 저장 열은 `High/Low`(주봉 `stock_prices`)와 `MAX10`(10주)·`MAX52`·`min52`뿐이다(`weekly.py:36-60` 컬럼 목록). 13주 창 열은 없다 | **새로 계산** (주봉 13칸 `High`/`Low`) |
| RS 3개월 변화(+5%) | 의미가 모호함 | 저장된 후보가 둘이다: ① 원시 3개월 상대수익률 `stock_prices.RS_3M`, ② 3개월 RS 등급 `relative_strength.RS_3M_Rating`(순위 백분위). 보고서 문구 "RS 3개월 +5% 이상"은 단위가 없다 | **확정** (D5): ② 등급 포인트 차, +5 이상 |
| "하락 뒤"(베이스 앞의 하락) | 정의 없음 | 보고서가 수치를 주지 않았다. 저장 열 `MAX52`, `Close`로 52주 고점 대비 낙폭을 계산할 수 있다 | **확정** (D4): 52주 고점 대비 −20% 이하 |
| 격자 날짜(13주 전) | 있음 | `compute_weekly_grid(weekly_db_path, date).dates` — 주 단위 정규 격자(`my_chart/analysis/weekly_grid.py`). 운영 DB에서 격자는 362개 날짜이고 끝은 `2026-11-20, 2026-11-27, 2026-12-01`. 주봉 날짜가 같은 주에 둘일 수 있으므로(11-27·12-01) "13주 전"은 달력 91일이 아니라 **격자 13칸 전**으로 정의해야 한다 | 재사용 |

### 1.1 정의를 운영 DB(읽기 전용)에 대 본 결과 — 후보 수

명령(요약): 주봉 DB를 `mode=ro`로 열어 격자 끝(`2026-12-01`)과 13칸 전(`d[-14]`)의 `RS_12M_Rating`을 비교, `SMA30`의 4칸 전 대비 ±1%, 13칸 `High/Low`, `MAX52`로 낙폭. 출력 원문:

```
collapsed leaders (RS12M 13w ago>=85, now<60): 43 universe 2386
sma30 flat(+-1%/4w): 213
box<=30% (high-low)/low: 459
RS_3M_Rating +5pt vs 13w ago: 1008
raw RS_3M>=5% : [(380,)]
flat&box: 130
drawdown>= 0.15 flat&box&dd: 45 +rawRS3M>=5%: 4 +rating+5: 9
drawdown>= 0.2 flat&box&dd: 30 +rawRS3M>=5%: 1 +rating+5: 4
drawdown>= 0.3 flat&box&dd: 23 +rawRS3M>=5%: 0 +rating+5: 0
```

읽는 법: 무너진 옛 주도주는 **거래대금 조건 적용 전** 43개다(거래대금 5일 평균은 일봉 DB가 필요해 이 확인에서 뺐다 — 미검증). 베이스 후보는 "하락 뒤"와 "RS 3개월"을 어떻게 정의하느냐에 따라 0~9개로 갈린다. 즉 이 두 정의가 결과 크기를 정한다. 사용자가 정해야 한다(D4·D5). 명령 한계: 운영 DB의 마지막 날짜 하나에서만 셌다(과거 날짜 재현성·안정성은 미검증).

### 1.2 거래대금 단위

`trading_value_metrics.py:57-65`의 `leader_floor = 50.0`은 일봉 `VolumeWon`(억원) 기준 하한이다. 보고서의 "거래대금 50억 이상"과 같은 값이다. 새 상수를 만들지 않고 이 값을 읽는 것이 맞다(상수 두 곳 발산 방지).

## §2 종목 표의 필터 프리셋은 어떻게 저장되고 적용되는가

| 항목 | 사실 | 근거 |
|---|---|---|
| 프리셋 기능 | 있다. 3종 고정(`minervini_full`, `breakout_init`, `stage1_accumulation`). 사용자 정의 프리셋은 없다 | `frontend/src/presets/filter-presets.ts:9-57`; `frontend/src/types/filter.ts` `PresetId` 합집합 타입 |
| 프리셋이 하는 일 | `ScreenRequest`의 일부 필드를 덮어쓰는 `patch`뿐이다. 필드는 `market_cap_min, chg_1d/1w/1m/3m_min, patterns(최대 5), rs_min, avg_tv_5d_min, minervini_trend_template…` | `types/filter.ts` `ScreenRequest` |
| 적용 경로 | 프리셋 → `FilterBar` → 백엔드 `/screen`(`screen_service.py`, 서버 SQL이 `stock_meta`를 읽음). 종목 탐색기(StockExplorer)의 표는 `/api/stage/overview`를 읽고 이 프리셋을 쓰지 않는다 | `frontend/src/components/FilterBar/PresetChips.tsx`, `FilterBar.tsx`; `StockExplorer.tsx:42-46`(`fetchStageOverview`) |
| 저장 | 프리셋 정의는 코드 상수다. 선택 상태의 영속화는 없다 | `filter-presets.ts` 전체 |
| 프리셋으로 두 정의를 표현할 수 있는가 | **못 한다.** `ScreenRequest`에는 "13주 전 RS", "13주 박스 폭", "30주선 기울기", "낙폭" 필드가 없다. 서버 `stock_meta` 테이블도 이 값을 갖지 않는다(`meta_service.py:40-53` DDL). 프리셋으로 두려면 `ScreenRequest`·`/screen`·`stock_meta` 세 곳을 모두 넓혀야 한다 | 위 근거 |
| 프리셋 개수를 고정하는 기존 시험 | `filter-presets.test.ts:11` `toHaveLength(3)`, `StockExplorer.m6.test.tsx:99` `labels toHaveLength(3)` | 아래 §5 |

이 사실이 D1(화면 형태) 선택지의 비용을 갈랐다.

## §3 섹터별 RS 1개월 방향을 이미 주는 응답이 있는가

| 응답 | 섹터 단위 RS 필드 | 1개월 방향 | 근거 |
|---|---|---|---|
| `GET /api/sectors/ranking` | `rs_avg`, `rs_med`(12M 중앙값), `rs_top_pct`(RS 80+ 비중) | 없음 (12M 기준뿐) | `backend/schemas/sector.py:40-43`; 빌더 `sector_ranking_service.py:105-106`, `sector_metrics.py:467-495` |
| `GET /api/sectors/rrg` | `rs_ratio`, `rs_momentum`(섹터지수/벤치마크지수 비율과 그 차분) | 있으나 **다른 지표**다. RS 등급(종목 순위)이 아니라 가격 비율이다 | `backend/schemas/sector_advanced.py:95-104`, `my_chart/analysis/rrg.py:174-206` |
| `GET /api/sectors/{name}/bubble`(종목 버블) | 종목 단위 `rs_1m`(주간 `RS_1M_Rating`) | 종목 값만, 섹터 집계·방향 없음 | `sector_advanced.py:71` |
| `GET /api/stage/overview` | 종목 단위 `rs_1m` | 종목 값만 | `stage.py:102` |

결론: 섹터 단위 RS 1개월 값과 그 **방향(이번 주 vs 이전 주)**은 새로 계산해야 한다. 재료(종목 `RS_1M_Rating`이 날짜별로 저장)는 있다. 집계 후보: 섹터 소속 종목 `RS_1M_Rating` 중앙값(결측 제외, `rs_med`와 같은 규칙)의 이번 격자 날짜 값과 직전 격자 날짜 값의 차.

## §4 겹침 지도 (다른 plan과)

| 카드 | 이 카드와 겹칠 수 있는 파일 | 사유 |
|---|---|---|
| t39 RS 가독성 | `backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/components/StockExplorer/StockTable.tsx`, `frontend/src/types/stage.ts`(RS 열·응답 필드) | 같은 응답 모델·RS 열 |
| t40 섹터 단위 탐색 | `frontend/src/components/StockExplorer/StockExplorer.tsx`, `stockFilter.ts`(섹터 필터), `backend/schemas/sector.py`, `sector_ranking_service.py`, `SectorRankingTable.tsx` | 섹터 필터·섹터 순위 표 |
| t41 신규 상장 결측 | `my_chart/db/weekly.py`(RS 등급 결측), `backend/services/stage_service.py`(`rs` 0.0 대체 `:397`) | RS 등급 결측 처리 |

## §5 기존 시험 영향 전수 조사

(이 카드가 바꾸는 이름: `StageStock`, `StageOverviewResponse`, `fetchStageOverview` 응답 모양, `filterCandidates`·`StockFilterState`, `StockExplorer` 필터 칩 영역, `StockTable` 열, `SectorRankItem`·`SectorAggregate`(섹터 RS 1M 필드), `FILTER_PRESETS`.)

실행한 명령과 출력 요지:

```
grep -rln "fetchStageOverview|api/stage" frontend/src backend/tests tests          → 25개 파일
grep -rln "StageStock|Stage2Candidate|stage_service|stage/overview" ...             → 33개 파일
grep -rn  "FILTER_PRESETS|PresetId|toHaveLength(3)" frontend/src tests backend/tests → 프리셋 관련 11개 파일
grep -rln "rs_top_pct" tests backend/tests frontend/src                              → 섹터 순위 필드 소비 20개 파일
```

판정은 acceptance.md §2 "변경 허용 목록"에 파일별로 옮겼다. 요지: 새 응답 필드를 **선택(optional)** 으로만 더하면 응답 키 집합을 `==`로 비교하는 시험이 없다는 것을 확인했다(`grep -n "set(\|keys()\|== {"` — 단언은 값 단위 `{"value","reason"}` 모양이거나 `pbg_thresholds` 딕셔너리 동등이다; 새 필드를 `StageStock` 최상위에 더해도 깨지지 않음). 깨질 수 있는 곳은 ① 섹터 순위의 골든 JSON·키 개수 단언(`tests/test_golden_baseline.py`, `tests/test_ac_sag_045_r1_r4_r5a.py`가 `ranking-current.json`을 읽음 — 구조 비교 방식은 run 단계가 첫 RED로 확인), ② 프리셋 개수 단언 2건(D1=A 확정 — 영향 없음), ③ 종목 탐색기 필터 칩 영역 렌더 시험(칩 개수·텍스트 쿼리), ④ `vi.mock('../../../api/stage')`로 `fetchStageOverview`만 내놓는 시험 15개(새 API 함수를 `api/stage`에 추가하고 컴포넌트가 그것을 부르면 모의에 없어 깨짐 — D1=A 확정 "기존 응답에 필드 추가"이므로 영향 0).

## §6 확인하지 못한 것

- 거래대금 5일 평균 조건을 얹은 최종 후보 수(일봉 DB 조회 미실행).
- 후보 수의 날짜별 안정성(마지막 날짜 하나만 셌다).
- `tests/test_golden_baseline.py`가 골든 JSON을 키 집합으로 비교하는지 값으로 비교하는지(코드 미정독 — run의 첫 확인 항목).
- 보고서의 "정의 확정"이 가리키는 RS 등급이 12M인지 3M·6M인지(표의 RS 열은 12M).
