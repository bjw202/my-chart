# SPEC-WEAK-BASE-LISTS-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. plan 단계 산출물이며 코드를 바꾸지 않았다. **결정 D1~D7은 2026-12-03 리더가 확정했다(§G).** 이 카드는 웨이브 B로, t39·t40·t41이 main에 병합된 뒤 run한다. 모든 파일·줄 사실은 병합 main 기준으로 M0에서 다시 확인한다(§G.1).

## §A 맥락

### A.1 목표

`spec.md` §1.3 참조. 요약: 종목 표 응답에 두 판정과 근거값을 더하고, 종목 탐색기에 목록 칩을 달고, 섹터 순위에 RS 1개월 방향을 더한다.

### A.2 Tier 판단 — M

- 새 소스 2(엔진 `weak_base.py`, 칩 바 `WeakBaseListBar.tsx`), 새 시험 5, 수정 소스 약 14, 기존 시험 수정 예외 행 약 10(acceptance §2.3). REQ 16개·AC 15개로 Tier M 상한(16) 안.
- 새 하위 시스템 없음(기존 응답 필드 추가 + 칩 하나). Tier L(design.md)은 과하다.

### A.3 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|------|------|
| `my_chart/analysis/price_badges.py` | S2(t36) 엔진. `weekly30.slope_state`를 읽기만 한다 |
| `my_chart/analysis/stage_classifier.py`, `my_chart/db/weekly.py`, `my_chart/db/daily.py` | 분류·적재 경로. 새 계산은 읽기 전용 질의 |
| `my_chart/analysis/trading_value_metrics.py` | `leader_floor` 상수를 읽기만 한다 |
| `frontend/src/presets/filter-presets.ts`, `PresetChips.tsx`  | 프리셋 3종 고정 시험(`toHaveLength(3)`) 보존 |
| `frontend/src/api/stage.ts` 함수 시그니처 | 15개 시험이 이 모듈을 모의한다. 새 함수를 더하지 않는다 |
| 운영 DB, `.claude/settings.json`, 테마 캐시 | 쓰기 금지 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | 후보 수가 작아 목록이 비어 보임(베이스 0~9) | 빈 상태에 막은 조건을 보인다. D4·D5 결정에 달림 |
| B2 | `vi.mock('../../../api/stage')` 시험 15개가 새 호출에 깨짐 | 새 API 함수 금지(§A.3). 응답 필드 추가만 |
| B3 | 응답 필드를 자식에만 시험하고 부모 배선을 놓침(웨이브 3 선례: `StockExplorer`가 `pbg_thresholds`를 `StockTable`에 안 넘김) | AC-WBL-010·011·012·013·014는 부모 컨테이너 렌더로 판정 |
| B4 | 임계값을 프론트에도 적어 두 곳이 어긋남 | REQ-WBL-008: 서버 상수 → 응답 메타 → 화면. 프론트 리터럴 금지, 되돌림 RED로 고정 |
| B5 | 격자 "13칸 전"을 달력 91일로 구현 | AC-WBL-001이 같은 주 두 날짜(11-27·12-01) 픽스처로 고정 |
| B6 | 다른 카드와 같은 파일 수정(§C) | run 순서 권고 §C.2 |
| B7 | pytest가 `~/.goose-harness`를 건드림(프로젝트 교훈) | `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출 |
| B8 | 프론트 시험을 저장소 루트에서 돌리면 워크트리 시험까지 모음 | `npm --prefix frontend run test -- <패턴>`만 사용 |
| B9 | 루트 `tsc -p .`는 빈 통과 | `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`. 기준선 두 설정 모두 0건 |

## §C 수정 예정 파일 (다른 카드와의 겹침 표시)

범례: ★ = 같은 웨이브 다른 plan이 같은 파일을 건드릴 가능성. t39 RS 가독성 / t40 섹터 단위 탐색 / t41 신규 상장 결측.

### C.1 표

| # | 파일 | 새 파일? | 변경 | 겹침 |
|---|------|----------|------|------|
| 1 | `my_chart/analysis/weak_base.py` | 새 | 판정·근거 계산 엔진, 임계값 상수, 섹터 RS 1M 집계 | — |
| 2 | `backend/schemas/stage.py` | | `WeakBaseModel`, `StageStock.weak_base`, 응답 루트 `weak_base_thresholds` | t39 겹침 없음(§G.1) (같은 `StageStock`·`rs_12m/rs_1m` 근처), ★ t41 (RS 결측 필드) |
| 3 | `backend/services/stage_service.py` | | 응답 조립 뒤 `_apply_weak_base_fields` 배선 (`_apply_price_badge_fields` 패턴) | t39 겹침 없음(§G.1), ★ t41 (`rs = ... or 0.0` 근처 `:397`) |
| 4 | `backend/schemas/sector.py` | | `SectorRankItem.rs_1m_med / rs_1m_med_prev / rs_1m_dir` | ★ t40 |
| 5 | `backend/services/sector_ranking_service.py` | | 위 필드 채움 | ★ t40 |
| 6 | `my_chart/analysis/sector_metrics.py` | | 섹터 `RS_1M_Rating` 중앙값 집계(직전 격자 포함) | ★ t40 |
| 7 | `my_chart/analysis/aggregate_types.py` | | `SectorAggregate`에 선택 필드 | ★ t40 |
| 8 | `frontend/src/types/stage.ts` | | `WeakBase` 타입, `weak_base_thresholds` | t39 겹침 없음(§G.1) |
| 9 | `frontend/src/types/market.ts` | | `SectorRankItem` 선택 필드 | ★ t40 |
| 10 | `frontend/src/components/StockExplorer/stockFilter.ts` | | `StockFilterState.weakBaseList` 추가 → `filterCandidates` | ★ t40 (섹터 필터 술어) |
| 11 | `frontend/src/components/StockExplorer/StockExplorer.tsx` | | 칩 상태·부모 배선 | ★ t40 |
| 12 | `frontend/src/components/StockExplorer/WeakBaseListBar.tsx` | 새 | 칩 두 개 + 빈 상태 문구 | — |
| 13 | `frontend/src/components/StockExplorer/StockTable.tsx` | | 목록별 근거 열 | ★ t39 (RS 열) |
| 14 | `frontend/src/components/StockExplorer/stockTableColumns.ts` | | 새 근거 열 키 상수 하나 추가(접기 비대상; 열 정의는 `StockTable.tsx`). `COLLAPSE_ORDER`·`INVARIANT_COLUMN_KEYS` 배열은 불변 | t39 겹침 없음(§G.1) |
| 15 | `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | | `rs_1m_med`·방향 열 | ★ t40 |
| 16 | `CHANGELOG.md` | | sync가 씀 | — |

새 시험 파일: `tests/test_weak_base_engine.py`, `backend/tests/test_weak_base_api.py`, `frontend/src/components/StockExplorer/__tests__/StockExplorerWeakBase.test.tsx`, `frontend/src/components/StockExplorer/__tests__/WeakBaseListBar.test.tsx`, `frontend/src/components/SectorAnalysis/__tests__/SectorRankingRs1m.test.tsx`.

### C.2 run 순서 (리더 확정: 웨이브 B)

1. 웨이브 A(t39+t40+t41)를 먼저 병합한다. t39는 stage 파일을 고치지 않으므로 stage 파일 충돌은 t40·t41과만 가능하다. 이 카드는 그 main을 받은 뒤 run.
2. t40(섹터 단위 탐색)과는 `StockExplorer.tsx`·`stockFilter.ts`·`SectorRankingTable.tsx`가 겹친다. 섹터 표시(M5)는 t40 병합 뒤다. 웨이브 A가 모두 병합된 뒤 시작하므로 M1~M5를 순서대로 run한다.
3. 같은 줄을 서로 고치는 충돌은 §C.1의 ★ 파일에서만 난다. 다른 파일은 독립이다.

## §D 마일스톤

| M | 내용 | 주요 파일 | 독립 검증 |
|---|------|-----------|-----------|
| M0 | **첫 작업**: 병합된 main을 재조회해 plan의 파일·줄·심볼 사실을 갱신(§G.1) → 기준선 재측정(`/api/stage/overview`·`/api/sectors/ranking` 응답 키, 기존 시험 전체, tsc 두 설정)을 `progress.md` §E.2에 기록 → §G.3 읽기 전용 후보 수·안정성 측정 | 없음 | 기존 시험 전체 통과(기준), 사실 갱신 기록 |
| M1 | 엔진 `weak_base.py`: 상수·순수 계산(13주 전 RS 판정, 박스 폭, 낙폭, RS3M 변화, 두 판정)·날짜 일괄 질의 | 1 | `tests/test_weak_base_engine.py` (합성 주봉 DB) |
| M2 | 서버 배선: 스키마 + `stage_service` `_apply_weak_base_fields` + 임계값 메타 | 2, 3 | `backend/tests/test_weak_base_api.py` (픽스처 DB, 운영 DB 경로 감시) |
| M3 | 프론트 데이터 경로: 타입, `filterCandidates` 확장, 칩 + 부모 배선 | 8, 10, 11, 12 | `StockExplorerWeakBase.test.tsx` (부모 렌더) |
| M4 | 목록별 근거 열 | 13, 14 | 같은 부모 렌더 시험 + `StockTable` 기존 시험 무변경 |
| M5 | 섹터 RS 1개월: 집계 + 응답 + 순위 표 열 (D7=A, t40 병합 뒤) | 4~7, 9, 15 | `SectorRankingRs1m.test.tsx`, `tests/test_weak_base_engine.py` 섹터 케이스 |
| M6 | 전체 회귀·타입 검사·되돌림 RED 관측·범위 점검 | — | `progress.md` §E.2 |

각 M 다음에 `git status --short`로 범위 밖 파일이 없는지 본다(범위 점검은 `acceptance.md` §2).

## §E 시험 전략 요약

- 엔진은 합성 주봉 DB(날짜 격자 포함)로 순수 계산·경계값(85/60/50억/−20/30/5 각각 경계 포함·미달)을 직접 시험한다.
- API는 픽스처 DB로 `/api/stage/overview` 전체를 호출하고 `weak_base` 필드 모양·결측 이유·메타를 단언한다. 운영 DB 경로를 여는 호출이 0임을 감시한다(기존 `test_price_badges_api.py:91` 방식).
- 화면은 **부모 `StockExplorer`를 렌더**한다(`vi.mock('../../../api/stage')`로 `fetchStageOverview`만 모의, 새 호출 없음). 칩 → 표 → 푸터를 한 흐름으로 단언한다.
- 되돌림 RED는 `acceptance.md` 각 AC의 "되돌림" 줄에 한 줄씩 적었다. run 단계가 되돌려 실제로 RED가 관측되는지 `progress.md` §E.2에 기록한다.

## §F 선행 조건

1. 결정 확정 완료(§G). 
2. 웨이브 A(t39·t40·t41)가 main에 병합된 뒤 시작한다. M0에서 병합 main을 재조회한다(§G.1).
3. 이 worktree에는 `.venv`가 없으므로 run 단계는 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/…` 절대 경로로 pytest를 돈다(`HOME`·`AI_REPORT_GOOSE_HARNESS_DIR` 격리).

## §G 확정된 결정 (2026-12-03 리더 확정, 근거 = 작업자 권장안)

사용자 위임으로 리더가 2026-12-03에 확정했다. 미결 표시는 모두 해소됐다. 선택받지 못한 가지(프리셋, 새 탭, 화면 입력 조정, 원시 수익률 RS3M, `RS_6M_Rating`, 종목 탐색기 섹터 토글)는 이 SPEC의 REQ·AC·파일에서 제외한다.

| ID | 확정 | 근거 수치 |
|----|------|-----------|
| D1 | A: 종목 탐색기 안 목록 칩. 서버는 `/api/stage/overview` 응답에 필드를 더한다 | 프리셋은 `ScreenRequest`→`stock_meta` 세 곳 확장이 필요하고 새 탭은 api 모의 시험 15개 위험 |
| D2 | A: 목록이 켜지면 기존 열 뒤에 새 열 — 무너진 2개(`RS 13주 전`·`낙폭`), 베이스 4개(`30주선 기울기`·`박스 폭`·`RS3M 변화`·`낙폭`). 현재 RS·5일대금·Stage는 기존 열 재사용 | 기존 열·접기 배열 불변 |
| D3 | A: 서버 상수 고정 + 응답 메타 `weak_base_thresholds` 노출. 화면은 표시만 | 보고서가 값을 확정 |
| D4 | 52주 고점 대비 낙폭 −20% 이하 | 박스·평평 130개 중 30개 |
| D5 | A: `RS_3M_Rating`이 13주 전 대비 +5포인트 이상 | 원시 수익률 ≥+5%는 후보 1개 |
| D6 | `RS_12M_Rating`. "지금" 값은 `StageStock.rs_12m`이 아니라 `relative_strength` 기준일 행(REQ-WBL-002) | 표 RS 열과 같은 컬럼, 13주 전 ≥85→지금 <60은 43개 |
| D7 | A: 섹터 순위 표 열 추가(`RS 80+ 비중` 오른쪽). 마일스톤 M5는 t40 병합 뒤 | t40이 같은 표를 다룬다 |

## §G.1 병합된 main 기준 재확인 조항 (웨이브 B)

[HARD] 이 카드는 웨이브 B다. 웨이브 A(t39·t40·t41)가 main에 병합된 뒤에 run한다. 이 plan의 모든 파일·줄 사실(`stage_service.py`, `schemas/stage.py`, `types/stage.ts`, `StockTable.tsx`, `stockTableColumns.ts`, `StockExplorer.tsx`, `stockFilter.ts`, 섹터 파일 `sector.py`·`sector_ranking_service.py`·`sector_metrics.py`·`aggregate_types.py`·`SectorAnalysis.tsx`·`SectorRankingTable.tsx`의 줄 번호와 심볼)은 eb55199 기준이며, run **M0의 첫 작업**은 병합된 main을 다시 조회해 줄 번호·심볼을 갱신하고 기준선(응답 키, 기존 시험 결과, tsc 두 설정)을 재측정하는 것이다. 사실이 달라졌으면 plan·acceptance를 개정한 뒤에만 M1로 간다. 공유 파일은 "기존 줄을 바꾸지 말고 블록 끝에 추가만" 한다(새 응답 필드는 모델·인터페이스 맨 끝, 새 열 키 상수는 파일 끝, 새 CSS·CHANGELOG 항목은 블록 끝).

### 웨이브 A 카드와의 재사용·충돌 회피 (한 줄씩)

- **t39**: stage 파일(`schemas/stage.py`, `stage_service.py`)과 `ChartGrid.tsx`를 고치지 않는다. 겹침이 남는 곳은 `StockTable.tsx`(RS 열) 정도이며 끝에 추가만 한다.
- **t40 `dd_52w_pct`**: 이 카드의 `weak_base.drawdown_52w_pct`와 정의(Close/주봉 MAX52 −1)가 같은지 M0에서 비교한다. 같으면 값을 재사용해 계산 중복을 없애고 이름은 `weak_base` 안에서 별칭 없이 유지한다. 다르면 별도 필드로 둔다. 어느 쪽이든 t40 필드 이름·정의를 바꾸지 않는다. **M0 확인: 정의 동일**(`stage_service.py:205-207`, 소수 둘째 자리 반올림 포함) — 재사용한다.
- **t40 섹터 띠·비교 패널**: 섹터 순위 표의 새 열(`rs_1m_med` 방향)은 `RS 80+ 비중` 오른쪽에만 더하고 띠·비교 패널 컴포넌트·선택 상태는 건드리지 않는다. **M0 확인**: t40이 `SectorRankingTable.tsx`를 건드리지 않았다(`git log` 확인). 열 헤더 정의는 `SectorRankingTable.tsx:56-61`(`RS Avg:56`·`RS Med:59`·`RS 80+ 비중:61`), 셀 렌더는 `:312-337`. t40의 띠·비교는 `ChartGrid/SectorComparePanel.tsx`·`sectorSegments.ts`다 — 건드리지 않는다.
- **t41 `rs_missing_reason`**: 현재 RS 결측의 이유 코드는 t41이 만든 `rs_missing_reason`을 우선 재사용하고, 병렬 이유 코드를 새로 만들지 않는다(없으면 이 plan의 `rs_missing` 계열 코드로 대체하고 M0에서 정리). **M0 확인: 존재**(`schemas/stage.py:136`, `stage_service.py:454`, `types/stage.ts:68`, `StockTable.tsx` `RS_REASON_TITLE:131`) — 재사용한다. `weak_base`의 RS 결측 칸 사유 표시는 t41이 RS·52W고 칸에 쓰는 같은 `title` 메커니즘을 따른다. RS·52W고 칸 자체는 건드리지 않는다.

### §G.1.1 M0 재조회 결과 (2026-12-03, HEAD 0eb7795 기준)

병합된 main을 재조회해 갱신한 파일·줄·심볼 사실이다(명령: `grep -n` 재조회, 원문은 progress.md §E.2).

| 파일 | 심볼/사실 | plan 초안 → 현재 |
|------|-----------|------------------|
| `backend/schemas/stage.py` | `StageStock`(91)·`rs_12m`(101)·`rs_1m`(103)·`avg_tv_5d`(118)·`weekly30`(127, `Weekly30Model` 71)·`dd_52w_pct`(132, t40)·`rs_missing_reason`(136, t41)·`StageOverviewResponse`(143) | :99→101, :122→118, weekly30 :56-63→71-79 |
| `backend/services/stage_service.py` | `_apply_price_badge_fields`(115)·`_load_extended_weekly_fields`(153)·`get_stage_overview`(253)·rs 0.0 대체(424)·stage2 조립(390)·all_stocks 조립(439)·`dd_52w_pct` 계산(205-207)·`rs_missing_reason`(405/454, `_missing_reason` 484) | :397→424 |
| `backend/schemas/sector.py` | `SectorRankItem`(33)·`rs_med`(42)·`rs_top_pct`(43)·`MetricValueModel` 계열(52-59) | :40-43→42-43 |
| `backend/services/sector_ranking_service.py` | `_rank_item`(87)·`rs_med` 조립(105)·`get_sector_ranking`(117) | :105-106→105 |
| `my_chart/analysis/sector_metrics.py` | `rs_med` 중앙값(467)·`SectorAggregate` 조립(494-495)·`compute_group_universe`(760) | 동일 |
| `my_chart/analysis/aggregate_types.py` | `SectorAggregate`(176) | 동일 |
| `frontend/src/types/stage.ts` | `rs_12m`(33)·`rs_1m`(49)·`avg_tv_5d`(52)·`weekly30`(60)·`dd_52w_pct`(64)·`rs_missing_reason`(68) | 동일 위치 확인 |
| `frontend/src/types/market.ts` | `SectorRankItem`(124)·`rs_med`(132)·`rs_top_pct`(133) | 동일 |
| `frontend/src/components/StockExplorer/stockFilter.ts` | `StockFilterState`(13)·`filterCandidates`(22)·`isUnclassified`(9) | 동일 |
| `frontend/src/components/StockExplorer/StockExplorer.tsx` | `fetchStageOverview`(44)·`StockTable` 렌더(284)·`pbgThresholds` prop(293) | :42-46→44 |
| `frontend/src/components/StockExplorer/StockTable.tsx` | 열 렌더 `rs_12m`(231/354)·`RS_REASON_TITLE`(131, t41)·`near_52w_high`(244/397)·`tvCellTitle`(115) | RS 열 확인 |
| `frontend/src/components/StockExplorer/stockTableColumns.ts` | `COLLAPSE_ORDER` 6개·`INVARIANT_COLUMN_KEYS` 6개·`hiddenColumnKeys`(collapseLevel 0..3→n=min(6,level)) | n=0..6 유효 |
| `frontend/src/components/SectorAnalysis/SectorAnalysis.tsx` | 기간 조인 spread(158)·`rs_top_pct` 정렬(53) | 동일 |
| `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | 열 헤더(56-61)·셀 렌더(312-337) — t40 미변경 | 동일 |
| `my_chart/analysis/price_badges.py` | `SLOPE_FLAT_BAND_PCT`(41)·`sma30_slope_4w_pct`(92)·`slope_state`(102) | :100-125→41·92-110 |
| `my_chart/analysis/trading_value_metrics.py` | `leader_floor`(52) | :57-65→52 |
| `my_chart/db/weekly.py` | `_STOCK_PRICES_COLS`(33)·`_RELATIVE_STRENGTH_COLS`(48)·relative_strength DDL(491-502) | :36-60→33-47, :46-51→48-52, :491-498→491-502 |
| `backend/tests/test_price_badges_api.py` | `PBG_STRIP_KEYS`(46, t40이 `dd_52w_pct` 원소 포함)·`|=` 추가(48, t41 `rs_missing_reason`)·baseline skip(139-141) | 추가만 방식 유효 |
| `backend/tests/test_value_leaders_api.py` | `TV_STRIP_KEYS`(56)·`|=` 추가(58)·baseline skip(161-163) | 동일 |
| 단일 날짜 RS 질의 | `sector_advanced.py:200/209/233/240` (`WHERE Date = ?`) | :263→240 |

t39 `rs_summary`(chart 응답, `schemas/chart.py:74`·`chart_service.py:139/240`·`rs_summary.py`)는 이 카드와 무관 — 확인만 했다.

## §G.2 작업자 기본값 (감사 D12)


- 5일 평균 거래대금은 기존 `avg_tv_5d`를 그대로 쓴다.
- 박스 폭 분모는 최저가(`min(Low)`)다. 바꾸면 AC-WBL-004를 개정한다.
- 낙폭은 주봉 `Close / MAX52`(주봉 기준 52주 고점)다.

## §G.3 M0 읽기 전용 측정 (run 첫 마일스톤)

거래대금 50억 조건을 건 최종 후보 수와 날짜별 안정성은 research.md §6의 미확인 항목이다. M0에서 운영 DB를 `mode=ro`로만 열어 최근 4개 격자 날짜 각각에 대해 (a) 무너진 옛 주도주(대금 조건 포함) (b) 베이스 후보 개수를 세어 `progress.md` §E.2에 명령과 출력 원문을 남긴다. 판정은 `relative_strength` 기준일 행을 읽는다(응답 `rs_12m`은 결측을 0.0으로 채우므로). 쓰기·개발 서버는 쓰지 않는다. 안정성 기준(수치): **같은 목록의 날짜별 개수가 2배 이상 차이 나거나 0개 날짜가 있으면 흔들림으로 보고 임계 정의 개정을 리더에 보고한다**(감사 D11).

## §H 확인하지 못한 것

- 거래대금 조건을 적용한 최종 후보 수.
- 후보 수의 날짜별 안정성.
- 13주 박스 폭 계산 시 `High/Low`가 부분 주 바(주 중 임시 행)에서 정규 대표 바만 오는지(`compute_weekly_grid` 정규 격자 날짜만 쓰므로 맞을 것으로 보나 질의로 확인하지 않았다).
- 골든 JSON 시험이 키 집합 포함 비교인지(읽은 범위에서는 포함 비교).
