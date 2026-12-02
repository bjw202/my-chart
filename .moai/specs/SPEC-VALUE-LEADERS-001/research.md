# SPEC-VALUE-LEADERS-001 조사 기록

> 이 문서는 plan 단계 조사의 근거를 모은다. 코드는 워크트리 HEAD `3a14f75`(브랜치 `WT-value-leaders`)에서 읽었고, 운영 DB는 읽기 전용으로만 열었다. 요구사항은 `spec.md`, 계획은 `plan.md`, 설계는 `design.md`를 본다.

## 1. 코드 관측

### 1.1 출처 보고서

`/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/reports/swing-scan-feedback-2026-12-01.md`(이 워크트리 밖)를 읽기 전용으로 읽었다. 근거로 삼은 절은 "데이터 열 정정"(I01), "검토 중 찾은 결함", "12-01 스캔 보고서가 준 판정 기준", "기존 기능과 겹치는 부분"이다. 보고서 사례 수치(정보보안 2.83배 등)는 다시 계산하지 않았다.

### 1.2 섹터 전환 알림 결함 (코드 판독)

- 대상 함수: `my_chart/analysis/sector_advanced.py`의 `detect_sector_transitions`(969-1129행).
- 원천 호출: 1025행 `current_bubbles = compute_sector_bubble(db_path, period="1w")`.
- 결함 줄: 1029행 `prev_tv_by_name: dict[str, float] = current_tv_by_name  # 단순화된 근사`.
- 1050행 `prev_tv = prev_tv_by_name.get(sector_name, cur_tv)`와 1053행 `avg_tv = (cur_tv + prev_tv) / 2 if prev_tv > 0 else cur_tv` 때문에, 어느 분기로 가도 `avg_tv == cur_tv`다.
- 따라서 1082행 `cur_tv >= avg_tv * 1.5`와 1111행 `cur_tv <= avg_tv * 0.5`는 `cur_tv > 0`이면 거짓이다. `cur_tv == 0`이면 `avg_tv > 0` 가드에서 막힌다. 두 신호는 어떤 입력에서도 나오지 않는다. 실행으로 확인하는 일은 run 단계 재현 테스트(AC-VLD-014)가 맡는다.
- 예외 처리 위치:
  - 1007-1011행: 순위 계산이 예외를 내면 빈 알림을 돌려준다.
  - 1017-1021행: RRG 계산이 예외를 내면 빈 dict로 계속한다.
  - 1030-1032행: 거래대금 계산이 예외를 내면 빈 dict로 계속한다. 기록은 남기지 않는다.
  - 이 모듈에는 `logging` import나 `logger`가 없다(`grep -n "^import logging\|getLogger" my_chart/analysis/sector_advanced.py` 결과 0줄). 반면 `sector_metrics.py`는 11행에서 `import logging`, 41행에서 `logger`를 둔다.
- 다른 네 조건의 신호 문자열:
  - 순위: `f"순위 {rank_delta}단계 상승 ({prev_rank}위 → {cur_rank}위)"`, 조건 `rank_delta >= 3`
  - RS: `f"RS 평균 {rs_delta:.1f}pt 상승"`, 조건 `rs_delta >= 10`
  - Stage 2: `f"Stage 2 비율 {stage2_delta:.1f}%p 상승"`, 조건 `stage2_delta >= 10`
  - RRG: `"RRG Leading 사분면 진입"`, 조건 `cur_quadrant == "leading"`
  - 약세는 같은 구조이며, 조건 문자열은 "하락"·"Lagging"이다.
  - 신호가 3개 이상이면 목록에 들어간다. 정렬 기준은 `composite_score`이고 최대 5개다.
- 순위·RS·Stage 2 값은 `_transition_rankings(db_path, current_date, prev_date, daily_db_path=...)`가 준다. 기존 테스트(`tests/test_sector_transitions_rank_alignment.py`)는 이 함수를 monkeypatch한다. RRG는 `compute_rrg_data(db_path)`에서 온다.
- 격자: `grid.dates[-5:]`만 쓰므로 현재 코드는 날짜 5개로 동작한다. 직전 4주 창을 따로 계산하려면 날짜 6개가 필요하다(design.md §4).

### 1.3 거래대금 원천

- `VolumeWon` 산식: `my_chart/db/daily.py:150-152`, `HLC * Volume / 1_0000_0000`. 단위는 억원이다.
- `Change` 열: `daily.py:136`, 종가 전일 대비 변화율(%).
- `sector_metrics.py:222-225`의 `@MX:NOTE`는 집계 경로에서 종가×거래량 재계산을 금지한다.
- `compute_trading_value_by_period`(`sector_metrics.py:226-255`)는 `(anchor, t]` 구간 `SUM(VolumeWon)`만 돌려준다.
- `compute_sector_bubble`(547-629행, 폐기 예정 표시)은 주봉 최신 1봉의 `close * volume`(원)을 더한다(614행). docstring 561-562행에 "삭제 금지 — detect_sector_transitions가 소비"라고 적혀 있다.
- `compute_stock_bubble`(658-782행)도 주봉 `close * volume`(원)을 쓴다.
- 기존 거래대금 지표 검색: `grep -rniE "avg_tv|tv_share|up_down|updown|avg5|avg60" my_chart backend frontend/src`(py·ts·tsx 대상) 결과는 3줄이며, 모두 결함 부위(`sector_advanced.py:1053`, `:1082`, `:1111`)다.

### 1.4 소속과 유니버스

- 섹터 표: `compute_sector_aggregates`(`sector_metrics.py`).
  - 소속은 레지스트리 `산업명(대)`이고, 비어 있으면 `ETC_SECTOR = "기타"`(`universe.py:33`, `sector_metrics.py:686`)다.
  - 구성원은 807-819행에서 정한다(조건은 815-818행). 조건은 `name in snapshot`, 지수 종목 제외, `universe is None or name in universe`, 시장 일치다.
  - 유효 유니버스는 `_valid_universe`(693-713행)가 주며, 일봉 DB 경로가 없으면 `None`(제한 없음)이다. 레지스트리 경로는 인자 `registry_path`가 `None`이면 `sector_metrics`가 import 시점에 복사한 `SECTORMAP_PATH`(38행)를 쓴다(709행). 섹터 표 경로는 `registry_path`를 넘기지 않는다(790행).
  - 구성원 5개 미만 섹터는 `data[]`에서 빠지고 `excluded[]`로 간다(AG-5, 824-828행). 그래도 `all_members`(벤치마크 유니버스)에는 이미 들어가 있다(820행).
- 종목 표: `get_stage_overview`(`stage_service.py`).
  - 소속은 레지스트리 `산업명(대)`이며 비어 있으면 "기타"다(159-165행).
  - 종목 집합은 주봉 분류 대상 ∩ 레지스트리 시장 필터다(170-182행). 유효 유니버스 필터는 없다.
  - `weight_in_sector`는 `_weight_in_sector_map`(99-126행)이 시가총액으로 계산한다.
- 스크린: `screen_stocks`(`screen_service.py:147-210`). 대상은 일봉 `stock_meta`이고, `_build_where`(75-88행)가 조건을 만든다.

### 1.5 API 표면

- `GET /api/sectors/ranking`: `market`(`all|kospi|kosdaq`, 기본 `all`)와 `period`(`1w|1m|3m`, 기본 `1m`)를 받는다(`backend/routers/sectors.py:43-46`).
- `GET /api/stage/overview`: `market`만 받는다(`backend/routers/stage.py:15-17`). 기간 파라미터가 없다.
- 라우터 접두사는 `/api`다(`backend/main.py:98-106`).
- 기존 API 테스트 관용은 `backend/tests/test_bubble_ranking_parity.py:44-58`이다.
  - 동결 픽스처 경로와 레지스트리를 `patch`로 고정한다.
  - `TestClient(app)`를 `with` 없이 만든다. 따라서 앱 lifespan이 돌지 않는다.

### 1.6 프론트엔드

- `frontend/package.json` 스크립트: `"test": "vitest run"`, `"typecheck": "tsc -b"`, `"lint": "eslint ."`.
- `npm --prefix frontend run test -- <필터>`는 `frontend/`에서 `vitest run <필터>`를 실행한다. 감사 기록에 따르면 `npm --prefix frontend run env`의 작업 디렉터리는 `…/t34/frontend`였다. 따라서 `--root frontend`를 덧붙이면 존재하지 않는 `frontend/frontend`를 가리키게 된다.
- `frontend/src/presets/utils.ts:112-130`의 `isEqualScreenRequest`는 `ScreenRequest` 필드를 하나씩 나열해 비교한다. 활성 프리셋 판정에 쓰이며, 호출처는 `FilterBar.tsx`다. 테스트는 `frontend/src/presets/__tests__/filter-presets.test.ts`에 있다.
- 종목 표 "섹터비중" 열은 `StockTable.tsx:192-193`에 있다. 접기 순서는 `stockTableColumns.ts`의 `COLLAPSE_ORDER`다.

### 1.7 테스트 픽스처

- 기존 전환 알림 픽스처 `alignment_dbs`(`tests/test_sector_history_rank_alignment.py:96-124`)의 일봉 `stock_prices`는 `(Name, Date, VolumeWon)` 세 열뿐이다.
- 동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/`는 `weekly.db`, `daily.db`, `registry.xlsx`, `MANIFEST.md`, `build_fixture.py`로 구성된다.
  - `daily.db`는 65거래일(2026-05-08 ~ 2026-08-11), 329종목이며 `Close`·`Change`·`VolumeWon`·`Volume` 등 32열을 가진다(읽기 전용 조회).
  - 이 디렉터리에는 매니페스트가 있으므로 새 파일을 넣지 않는다.
- 작업 환경: 이 워크트리에는 `.venv`와 `frontend/node_modules`가 없다. `pyproject.toml`의 `testpaths = ["tests"]`이므로 `backend/tests`는 경로를 명시해야 한다.

## 2. 운영 DB 측정 (읽기 전용, 2026-12-02 실제 실행)

모든 명령의 대상은 `file:/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db?mode=ro`이다. 실행 도중 `mode=ro`만으로는 `unable to open database file (14)`가 나서 `&immutable=1`을 더해 다시 열었다(쓰기 없음, 원인 미상).

| # | 명령 (SQL) | 출력 |
| --- | --- | --- |
| 1 | `SELECT COUNT(DISTINCT Date), MIN(Date), MAX(Date), COUNT(DISTINCT Name) FROM stock_prices;` | `669\|2024-03-04\|2026-12-01\|2587` |
| 2 | `SELECT COUNT(*) FROM stock_prices WHERE VolumeWon IS NULL OR VolumeWon<=0;` | `54339` |
| 3 | `SELECT SUM(VolumeWon IS NULL), SUM(VolumeWon=0), SUM(VolumeWon<0) FROM stock_prices;` | `0\|54339\|0` |
| 4 | `SELECT SUM(Volume=0), SUM(Volume IS NULL), SUM(Volume>0), SUM(Close IS NULL) FROM stock_prices WHERE VolumeWon=0;` | `54339\|0\|0\|0` |
| 5 | `SELECT COUNT(*) FROM stock_prices WHERE VolumeWon=0 AND Open=High AND High=Low AND Low=Close;` | `54339` |
| 6 | `SELECT Date, COUNT(*) FROM stock_prices WHERE VolumeWon=0 GROUP BY Date ORDER BY 2 DESC LIMIT 8;` | `2026-04-29\|222`, `2026-05-04\|217`, `2026-04-28\|215`, `2026-04-30\|210`, `2026-05-06\|210`, `2026-04-27\|206`, `2026-05-07\|201`, `2026-04-24\|199` |
| 7 | 월별 `COUNT(*)/COUNT(DISTINCT Date)` (`VolumeWon=0`) | 2024년 42~61, 2025년 59~85, 2026-01~03 82~87, **2026-04 159.7, 2026-05 158.6**, 2026-06~12 104~121 |
| 8 | `SELECT COUNT(*) FROM stock_prices WHERE Date='2026-12-01' AND VolumeWon=0;` | `107` (최신일 행 2,537 중) |
| 9 | 현재 유니버스(2026-12-01 행 보유) × 최근 60거래일 행 수 | `2537\|2530\|7\|10` (전체, 60행, 60행 미만, 최소 행 수) |
| 10 | 최근 60거래일 창 시작일 / 5거래일 창 시작일 | `2026-09-03` / `2026-11-25` |
| 11 | 최근 5거래일 평균 `VolumeWon` ≥ 50 / ≥ 10 종목 수 | `387` / `741` (5행 보유 2,537 중) |
| 12 | 최근 5거래일 전부 `VolumeWon=0`인 종목 수 | `104` |
| 13 | `stock_meta`: 행 수, `sector_major` 수, `sector_minor` 수, 각 NULL·빈 값 수 | `2537\|29\|161\|0\|0` |
| 14 | `sector_major` / `sector_minor` 단일 종목 그룹 수 | `0` / `1` |
| 15 | `sector_major` 그룹(5일 평균 기준): 그룹 수, 단일, 1위 비중 ≥80%, ≥50% | `29\|0\|0\|4` |
| 16 | `sector_minor` 그룹: 그룹 수, 단일, 2종목 이하, (2종목 이상) 1위 비중 ≥80%, ≥50% | `161\|1\|5\|20\|71` |
| 17 | 5일 수익률(2026-11-24 → 12-01) 계산 가능 종목, ≥ +5% 종목 | `2537`, `1444` |
| 18 | `SK하이닉스` 최근 3행 `Close, Change` | `1263000, 1.12` / `1249000, 12.42` / `1111000, 5.31` → `Change`는 종가 변화율(%) |
| 19 | 최신일 `Change` NULL / 0 | `0` / `185` |
| 20 | `SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='stock_prices';` + `.schema` | `sqlite_autoindex_stock_prices_1`, `idx_daily_name(Name)`, `idx_daily_date(Date)`, `PRIMARY KEY (Name, Date)` |

동결 픽스처 조회(워크트리 안 파일, 읽기 전용): `SELECT group_concat(name) FROM pragma_table_info('stock_prices'); SELECT COUNT(DISTINCT Date), MIN(Date), MAX(Date), COUNT(DISTINCT Name) FROM stock_prices;` → 32열 목록, `65|2026-05-08|2026-08-11|329`.

## 3. 확인하지 못한 것

- 15·16번은 `stock_meta`의 업종 열로 계산한 미리보기다. 화면 소속(레지스트리 `산업명(대)`)과 이름·구성이 같은지는 측정하지 않았다. 레지스트리 기준 쏠림 분포는 run 단계 사전 단계에서 측정한다.
- 2026-04~05월에 0 행이 늘어난 원인(감사보고서 시즌의 거래정지로 추정)은 조사하지 않았다.
- IBD의 50일 Up/Down Volume Ratio 관례는 웹으로 확인하지 않았다. 창 길이 50거래일은 이 관례와 무관하게 사용자 결정으로 확정됐다(plan.md D-6, 2026-12-02).
- pytest·vitest·tsc·eslint는 이 워크트리에 실행 환경이 없어 실행하지 않았다. 프론트 테스트 명령 형식(§1.6)은 스크립트 정의와 감사 기록에 근거한 추론이며, run 사전 단계에서 실제 출력을 기록한다.
- 카드 t35의 실제 변경 파일은 알 수 없다(브랜치 없음). plan.md §E의 겹침 표는 추정이다.
