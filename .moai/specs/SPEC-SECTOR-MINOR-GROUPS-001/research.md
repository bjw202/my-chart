# SPEC-SECTOR-MINOR-GROUPS-001 사전 조사 (읽기 전용 증거)

> 카드 t48 (웨이브 6, aside 12-03 I17). 기준: 워크트리 `WT-subsector-groups`, main 32c8772 (t43·t45·t46 병합 후). 모든 명령은 읽기 전용이며 운영 DB는 `file:...?mode=ro`로만 열었다. 줄 번호는 이 HEAD 기준이고 run M0에서 병합 main 기준으로 다시 확인한다. 장부(`.moai/reports/aside-review-2026-12-03-plan.md` §6)의 줄 번호는 b1ebe89 기준이라 일부 파일 경로가 다르다(§2 정정표).

## 1. 중분류 출처와 규모 (명령으로 다시 측정)

명령(venv = 기본 체크아웃 `.venv`, `-I`):

```
load_sector_registry_with_diagnostics(SECTORMAP_PATH) → groupby("산업명(중)")
```

출력:

```
registry 중복 Code 감지 — 첫 행 유지, 이 행 drop: Code=052770 종목명=아이톡시
rows 2538
minor count 161  major count 29
size min/max/median 1 123 11.0
<5: 12 members in <5: 33
{'디스플레이_패널': 1, '비메모리_Foundry': 2, '배터리셀': 2, '메모리반도체': 2, '프랜차이즈': 2, '식자재_유통': 3, '생명보험': 3, '방사성의약품': 3, '라면': 3, '자동차부품_대형사': 4, '자동차부품_타이어': 4, '농기계': 4}
minor names mapped to >1 major: 0 {}
minor == 기타: 0
top 5 {'석유화학_중소형': 62, '제약_완제의약품': 68, '소프트웨어': 80, '지주사': 87, '자동차부품': 123}
distinct (major,minor): 161
minor names that equal a major name: ['PCB', '방산', '전문서비스', '조선', '지주사', '철강', '통신']
```

판독:

- 중분류 161개, 이름 중복 없음(한 중분류가 둘 이상의 대분류에 걸치지 않는다), 크기 1~123, 5개 미만 12개(33종목) — 장부 수치와 일치.
- **중분류 이름이 대분류 이름과 같은 경우가 7개**(PCB·방산·전문서비스·조선·지주사·철강·통신). 한 응답에 두 단위를 섞으면 이름 충돌이다. 응답을 한 단위로만 내리는 설계(design.md §3)와 전환 시 선택 초기화(REQ-SMG-014)의 근거.
- 운영 `stock_meta`: `(2537, 161, 0, 29)` = 종목 2537, 중분류 161종, 중분류 NULL/빈 값 0, 대분류 29종 → DB와 registry가 같은 161을 갖는다.

## 2. 대분류로 고정된 지점 (현재 main 재확인)

장부 목록은 `sector_metrics.py:686` 등 `backend/services/` 경로로 적혀 있으나 실제 위치는 아래다.

| 장부 표기 | 실제 위치(이 HEAD) | 하는 일 |
|---|---|---|
| `sector_metrics.py:686` | `my_chart/analysis/sector_metrics.py:686` `_load_registry_mapping` | registry → `{대분류: [종목]}` + 종목별 시장. **집계 진입의 단일 고정점** |
| `stage_service.py:287` | `backend/services/stage_service.py:287` | `sector_map[name] = 산업명(대)` — 종목 표 `sector_major`, `by_sector`, `weight_in_sector` 기준 |
| `sector_service.py:21` | `backend/services/sector_service.py:21` | `SELECT sector_major … GROUP BY` — `/api/sectors` 목록 |
| `screen_service.py:126` | `backend/services/screen_service.py:126` | `sector_major IN (…)` — `/api/screen` 섹터 필터 |
| `sector_advanced.py:292,710` | `my_chart/analysis/sector_advanced.py:292`(`_build_sector_stock_map`), `:710`(`compute_stock_bubble`) | 가격지수·RRG·버블·트리맵 경로(집계와 별개) |
| `market.py:37,109` | `my_chart/analysis/market.py:36,108` | 트리맵 `df_sector` |

집계 함수가 그룹 키와 무관함을 코드로 확인:

- `_compute_sector_aggregates_core`(`sector_metrics.py:830`)는 `sector_to_stocks.items()`를 돌며 `sector_name`을 문자열 키로만 쓴다(`:881-898`). 키가 대분류인지는 어디에도 쓰이지 않는다.
- **벤치마크는 그룹과 무관**: `all_members`는 모든 섹터 구성원의 합집합(`:894` `all_members.extend`, `:908` `_compute_benchmark(all_members…)`). 그룹 단위를 바꿔도 벤치마크 수익률은 변하지 않는다 → 초과수익률은 그룹 수익률만 달라진다.
- `compute_group_universe`(`:760`)도 `_load_registry_mapping(registry_path)`(`shared` 없을 때)이 만든 키를 그대로 쓴다. `compute_tv_snapshot`(`trading_value_metrics.py:443`)과 `apply_sector_rs_1m`(`:802`)은 `members_by_sector`를 받아 쓰는 키 무관 함수다.
- `MIN_SECTOR_MEMBERS = 5`는 `sector_metrics.py:58`, 적용은 `:898` (`apply_min_members and len(members) < MIN_SECTOR_MEMBERS` → `ExcludedSector(…, "insufficient_members", n)`).

결론: 서버 집계의 변경점은 **그룹 매핑을 만드는 한 함수(`_load_registry_mapping`)에 키 선택자를 주는 것**이 핵심이고, 집계 알고리즘은 그대로다.

## 3. 이미 있는 중분류 집계 (`sector_detail_service.py`)

`backend/services/sector_detail_service.py:53-175` `get_sector_detail`: 대분류 하나를 받아 `WHERE sector_major = ?`로 종목을 읽고 `sector_minor`로 묶어 **`rs_avg`(rs_12m 평균)와 stage1~4 개수·`stage2_pct`만** 계산한다(`SubSectorItem`). 수익률·초과수익률·순위·RS 1M 중앙값·거래대금 대장·쏠림은 없다. 시장 필터는 `UPPER(market)`. 즉 "대분류의 부속 표"이지 중분류 순위가 아니다. 이 함수는 새 전환에서 유지(대분류 모드의 상세 패널)하고 중분류 모드의 상세는 REQ-SMG-007이 따로 정한다.

## 4. REQ-SUX-054 원문과 철회 사유 (번복 근거)

원문 위치: `.moai/specs/SPEC-SECTOR-UX-001/spec.md` §3.7(`:588-608`), 이력 `:26`, 요약 `:108`, 범위 밖 `:622`, `progress.md:15·170`, `acceptance.md:504`, `plan.md:67`.

인용(`spec.md` §3.7):

> #### ~~REQ-SUX-054~~ — 종목 목록의 산업명(중) 필터 **[철회 — 구현하지 않는다]**
> **결정 (2026-08-12, 사용자): 필터를 구현하지 않고 계약을 구현에 맞춰 좁힌다.** … `01-data-contract.md §8.5`의 전송 필터 목록에서 `sector_minor`를 제거 … `StockTable.tsx:86`의 `sector_major`-only 술어는 그대로 둔다 …
> **중분류 드릴다운은 종목 버블에 이미 존재한다** — 색상 채널 + 범례(`SPEC-SECTOR-MINOR-COLOR-001`, `StockBubbleChart.tsx:32-61`). 종목 표의 중분류 필터는 그것의 필수 대응물이 아니다.
> **후속 과제로 유보**: `01 §10 O-9`로 등록. 도입하려면 "161개 중 현재 섹터 스코프 내부로 선택지를 좁히는" UI 규약이 필요하며 그 설계는 본 SPEC 범위 밖이다.
> **중분류 단위 집계**(중분류 순위·RRG·전용 서브탭)는 변함없이 범위 밖이다 — `01 §10 O-6` = `02 §13 O-7` = ②의 `O-A2`로 미결 유지.

철회 사유 정리: (1) 종목 버블이 이미 중분류 드릴다운을 제공, (2) 161개 선택지를 섹터 스코프 안으로 좁히는 UI 규약이 없었음, (3) 집계는 미결 항목(O-6/O-7/O-A2)으로 유보. 코드 흔적: `frontend/src/components/StockExplorer/stockFilter.ts:16` 주석("sector_major 만 비교(REQ-SUX-054 철회 — 중분류 산업명 분기 추가 금지)")과 `StockTable.tsx:138` 주석, `progress.md:170`의 `grep -cn "sector_minor" StockTable.tsx → 0행` 증거.

번복 근거(2026-12-03 aside 리뷰 I17): 대분류 하나(예: Auto 계열)가 너무 넓어 완성차와 자동차부품이 한 그룹으로 섞여 그룹 액션·대장·쏠림을 읽기 어렵다. 철회 당시의 이유 (2)는 이 SPEC이 "전환 + 현재 단위 안에서의 필터"로 풀고(중분류 이름은 대분류에 걸쳐 유일하므로 161개 목록 없이 띠 칩에서 직접 선택), 이유 (3)의 유보 항목 O-6/O-7/O-A2가 이번 결정으로 해소된다. 옛 SPEC은 완료본이라 수정하지 않고 이 SPEC의 HISTORY와 REQ-SMG-016이 번복을 기록한다.

## 5. t43이 바꾼 Chart Grid 섹터 띠·비교 보기 (위에 얹히는 방식)

읽은 파일: `frontend/src/components/ChartGrid/{sectorSegments.ts,ChartGrid.tsx,SectorStrip.tsx,SectorComparePanel.tsx}`.

- 단일 해당점: `sectorKeyOf(stock)`(`sectorSegments.ts:35`)가 구간 키를 만들고, `deriveSectorSegments`(`:41`)·`deriveSectorJumpOptions`(`:59`)·`ChartGrid.tsx:295` 비교 행 필터(`sectorKeyOf(stock) === compareSector`)가 모두 이 함수를 쓴다. 주석 `:7` "대 > 중 중분류에는 의존하지 않는다(대분류 단위)".
- t43(F20) 점프 섹터 기억: `ChartGrid.tsx:114` `jumpedSector` 상태 + `jumpedSectorPageRef`(`:115`), 칩 순서 맨 앞 고정(`:225-229`), `compareSector` 우선(`:278-280`). 키 공간이 대분류이므로 단위가 바뀌면 `jumpedSector`가 낡는다 → 전환 시 초기화 필요(REQ-SMG-014).
- t43(I18) 비교 표: `SectorComparePanel.tsx`는 `sector: string`과 행 배열만 받는다(`:38-41`) — 단위에 무관, 캡션 `"${sector} 종목 비교"`(`:182`). 행 필터만 바뀌면 된다.
- 띠 지표: `SectorStrip.tsx:115` `ranking.sectors.find((s) => s.name === chip.sector)`로 이름 조인 → 중분류 모드에서는 중분류 랭킹 응답과 조인해야 한다(대분류 응답에는 중분류 이름이 없다).
- 점프 드롭다운(`ChartGrid.tsx:496-506` `sector-jump-select`)은 `jumpOptions`(클라이언트 파생)를 쓰므로 키 함수가 바뀌면 자동으로 따라온다.
- 구간 연속성: Chart Grid의 종목 목록은 `useScreen().results`(`AppContent.tsx:31`)이고, `screen_service.py:247-252`가 행을 `bucket = "대 > 중"`로 묶어 `sorted(sector_map.items())`로 내보내며 프론트가 `AppContent.tsx:54`에서 `flatMap`으로 펼친다 → 중분류는 한 대분류에만 속하므로 구조상 연속한다. SQL `ORDER BY sector_major, sector_minor, market_cap DESC`(`:193`)는 버킷 안 순서만 정한다. `/api/stage/overview`(`stage_service.py`)에는 정렬이 없고 Chart Grid는 그 응답을 코드별 map으로만 쓴다(`ChartGrid.tsx:133-160`). 별도 재정렬 불필요.
- "섹터만 보기" 필터: `SectorStrip`의 `onSectorFilter` → 상위가 `filters.sectors=[sector]` → `stockFilter.ts:50` `c.sector_major !== sectorFilter`. 중분류 모드는 `sector_minor` 비교가 필요하고, 서버 `/api/screen`은 `sector_major IN`만 지원(`screen_service.py:126`, `schemas/screen.py:38`).
- 상태 소유: `AnalysisParamsContext`(`contexts/AnalysisParamsContext.tsx`)가 market/period를 전역으로 소유하고 `MarketContext`가 `fetchSectorRanking(market, period)`를 호출(`MarketContext.tsx:56`). 단위 전환 상태는 같은 자리가 자연스럽다. `SelectionContext.selectedSector`는 단일 전역 슬롯(이름만 저장).

## 6. 응답 시간 (대분류 기준 현재값, 읽기 전용 GET)

이미 떠 있는 서버(`127.0.0.1:8000`, pid 71555, 기본 체크아웃 코드)에 GET만 보냈다. 서버를 새로 띄우지 않았고 DB에 쓰지 않았다.

```
/api/sectors/ranking run1 200 8.244489s 75409B   (콜드)
/api/sectors/ranking run2 200 4.235227s 75409B
/api/sectors/ranking run3 200 4.127605s 75409B
/api/sectors/ranking?market=kospi run1..3 5.27s / 4.48s / 3.98s  70416B
/api/sectors/ranking?period=1m run1..3 3.93s / 4.01s / 3.87s  75409B
/api/stage/overview run1..3 1.09s / 1.05s / 1.04s  4459618B
```

판독: 랭킹은 약 4초(콜드 8초)로 이미 느리다. 비용은 종목 수에 비례하는 일(주봉 스냅숏·앵커 수익률·거래대금 창·`rank_change`용 기준일 집계 2회)이고 그룹 수에는 거의 무관하다 — 그룹 수 29→161은 `_aggregate_members` 호출 횟수만 늘린다(종목 합계는 같다). 그러나 **대분류+중분류 두 표를 한 응답에 항상 싣는 설계는 요청당 비용이 약 2배**(≈8초)가 된다. 이것이 쿼리 매개변수 설계(`group_by`, 기본 대분류, 요청한 단위만 계산)를 권장하는 측정 근거다. 중분류 요청의 실제 시간은 run M1에서 같은 방식으로 재고, AC-SMG-011이 "대분류 요청 대비 비율" 상한을 건다(절대 초 상한은 기계 편차 때문에 쓰지 않는다). 종합 비교용 `/api/stage/overview`는 4.4MB·1초로 별도 경로다.

## 7. 5개 미만 그룹 영향 (운영 DB, 기준일 2026-12-02, 주봉 스냅숏 ∩ 레지스트리)

```
all    minor groups 161 <5: 12 members in <5:  33 | major groups 29 <5: 0
KOSPI  minor groups 135 <5: 74 members in <5: 171 | major groups 29 <5: 2
KOSDAQ minor groups 145 <5: 44 members in <5: 107 | major groups 29 <5: 0
```

판독: 시장 필터 없이는 12/161개(7%)가 걸리지만 **KOSPI만 보면 135개 중 74개(55%), KOSDAQ은 145개 중 44개(30%)**가 5개 미만이다. "집계 제외"를 기본으로 하면 시장 필터 아래 중분류 표가 절반 가까이 줄어든다 — D1 결정에 반드시 함께 보여줄 수치다. (유효 유니버스·일봉 행 조건 전의 상한 수치이며 실제 구성원 수는 더 적을 수 있다.)

## 7.1 중분류 이름의 특수문자 실측

명령: 레지스트리 중분류 161개 이름에서 `/ ? # % \` 공백 포함 여부(운영 `stock_meta`, `mode=ro`) → 결과 `161 special-char names: []`(0개). 경로 조각 이스케이프 문제 없음.

## 8. 기존 시험 영향 전수 조사 (`grep -rlw`)

변경 함수·필드·컴포넌트별 영향 파일(backend/tests, tests, frontend/src; 정확한 단언 변경은 acceptance.md §3):

- `_load_registry_mapping`: `backend/tests/test_bubble_rs_missing_exclusion.py`, `tests/test_sector_transition_tv_baseline.py`, `tests/test_universe.py` — 시그니처 호환(새 인자는 기본값)이면 단언 변경 없음, 호출 형태 확인만.
- `compute_sector_aggregates`: 19개 파일(`tests/test_sector_metrics.py` 외) — 기본 인자 보존이면 불변. 변경 시도가 아닌 **특성화 기준선**으로 쓴다.
- `get_sector_ranking`: `tests/test_sector_metrics.py`, `test_period_returns.py`, `test_response_contract.py`, `test_rsr_m4_rs_med.py`, `test_sector_history_provisional.py`, `test_ac_sag_037_endpoint_date_consistency.py`, `test_sector_ranking_sectors_unify.py`.
- `get_stage_overview`: `backend/tests/test_sector_explore_api.py`, `test_stage_service.py`, `tests/test_period_returns.py`, `test_ac_sag_037…`, `test_universe.py`.
- 응답 키 집합 단언 시험: `backend/tests/test_price_badges_api.py`(PBG_STRIP_KEYS), `test_value_leaders_api.py`(TV_STRIP_KEYS), `test_sector_explore_api.py`, `test_weak_base_api.py` — 새 필드를 **기본 응답에 넣지 않으면** 불변. (D4 = 새 필드가 아닌 쿼리 매개변수 → 키 집합 단언 불변이 이 설계의 이점.)
- `tv_rank_in_group`·`is_tv_leader`·`tv_share_in_group`: `backend/tests/test_sector_explore_api.py`, `test_value_leaders_api.py`; 프론트 `StockTableTv.test.tsx`, `stockTableColumns.test.ts`, `StockTable.m4.test.tsx`, `SectorExploreApp.test.tsx`.
- `SectorRankItem`: 프론트 12개 시험(`SectorRankingTable*.test.tsx`, `SectorDetailPanel*.test.tsx`, `sectorPeriodToggle.test.tsx`, `rsDisplayConsistency.test.tsx` 외) — 타입에 선택 필드만 더하면 불변.
- `sectorKeyOf`(ChartGrid판)·`deriveSectorSegments`: `frontend/src/components/ChartGrid/__tests__/sectorSegments.test.ts` — 키 함수에 단위 인자를 추가하면 기본값 `'major'`로 기존 단언 불변. (StockList의 `sectorKeyOf`는 이름만 같은 별개 함수 — `StockList/__tests__/sectorKey.test.ts`·`StockList.grouping.test.tsx`는 영향 없음, 건드리지 않는다.)
- `stockFilter.ts:16` "중분류 분기 추가 금지" 주석과 이를 단언하는 시험이 있으면 번복 대상 — 정확한 파일은 M0에서 `grep -rn "sector_minor" frontend/src/components/StockExplorer/__tests__`로 확정(이 조사에서는 `StockExplorer.test.tsx` 등 `by_sector` 사용 시험 14개 파일이 함께 걸렸고 단언 변경은 없다고 판단).
- 골든 기준선 주의: `tests/fixtures/golden/pre-sector-ux/`는 2026-08-11 캡처(커밋 a000add, MANIFEST.md)라 `tv_*`·`weak_base`·`rs_missing_reason`·`pbg_thresholds` 등 이후 필드가 없고, 그것을 현재 응답과 비교하는 시험도 없다(`tests/test_golden_baseline.py`는 캡처 구조와 `as_of`만 본다). 그래서 기본 응답 불변의 기준으로 쓰지 않고, run M0가 변경 전 코드로 새로 캡처한 키 집합을 기준으로 한다.

## 9. 회귀 기준선 (리더 측정, 읽기 전용 인용)

main 32c8772: backend/tests + tests 합계 실패 4·오류 52(목록 `.moai/state/verify/9fda51a9-w6/t46-fail-set.txt`), vitest 1078 통과(`e2e/preset-flow.spec.ts` 수집 실패 1건은 기존), tsc(`tsconfig.app.json`·`tsconfig.test.json`) 오류 0. 이 SPEC은 실패 집합이 같거나 줄어드는 것을 AC로 둔다.

## 10. 확인하지 못한 것

- 중분류 요청의 실제 응답 시간(코드가 없다 — M1에서 측정).
- 유효 유니버스·일봉 조건을 적용한 실제 5개 미만 중분류 수(§7은 상한).
- 헤더 컨트롤(시장·기간 토글)의 정확한 컴포넌트 위치와 전환 컨트롤 배치 — run M0에서 `grep -rn "setPeriod" frontend/src --include=*.tsx`로 확정.
- RRG·섹터 버블·트리맵·Bump 경로의 중분류 적용 비용(범위 밖으로 권장, D5).
