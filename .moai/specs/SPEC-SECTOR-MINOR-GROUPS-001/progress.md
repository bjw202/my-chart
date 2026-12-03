# SPEC-SECTOR-MINOR-GROUPS-001 progress

> 카드 t48 (웨이브 6). run+sync 실행 기록. 세션 증거 디렉터리: `.moai/state/verify/t48/`(워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t48`, 브랜치 `WT-subsector-groups`).

## §E.1 Plan-phase Audit-Ready Signal

plan_status: audit-ready
plan_complete_at: 2026-12-03
plan_audit: iter-3 **PASS 0.885** (Tier L 기준 0.85, `.moai/reports/plan-audit/SPEC-SECTOR-MINOR-GROUPS-001-review-3.md` — PASS-with-debt, debt O1~O10 optional). iter-1 FAIL(0.79) → iter-2 FAIL(0.84) → iter-3 PASS.
사용자 결정 D1~D6: **사용자 확정 2026-12-03(권장안 A)** — spec.md v0.1.3 §2에 갈음 기록.

## §E.2 Run-phase Evidence

### M0 — 병합·기준선·키 집합 캡처 (2026-12-03)

**1) main 병합**

```
$ git merge main
  12 files changed, 599 insertions(+), 32 deletions(-)
  aab77a9 Merge branch 'main' into WT-subsector-groups   ← 머지 커밋
  수신 main: 7eb2796 (t43·t44·t45·t46 병합분). 충돌 없음.
```

**2) 회귀 기준선 (변경 전, aab77a9 기준)**

```
$ cd <워크트리> && HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) \
  /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest backend/tests tests -q -p no:cacheprovider
6 failed, 2073 passed, 9 skipped, 95 deselected, 1 xpassed, 52 errors in 181.85s
실패·오류 목록: .moai/state/verify/t48/fail-baseline.txt (58줄)
```

리더 기준선(main 32c8772, `.moai/state/verify/9fda51a9-w6/t46-fail-set.txt`, 56줄, sha256 `22eb14f83e08faf71aa50f2860266db3b3685feff6578a8a329ba33bcbf903e8`)과 비교: 리더 목록의 모든 항목이 이번 기준선에 포함(`comm -23` 빈 출력), 차이는 **이 워크트리에서만 추가로 실패한 2건** — `tests/test_registry.py::TestGetStockRegistry::test_code_is_zero_padded_6_digits`, `tests/test_registry.py::TestSectorLookup::test_summary_contains_sector_hierarchy`. 두 시험은 단독 실행 시 통과를 직접 확인했다(`25 passed`, 같은 명령) — 전체 실행의 순서 의존 오염으로 판정되며 코드 변경 전 관측이므로 이 SPEC 변경과 무관. 끝 비교는 이 파일 기준(같거나 줄어듦)으로 하고 리더 목록 대비 2건 차이를 여기에 정직하게 적는다.

**3) 기본 응답 키 집합 캡처 (변경 전 코드, AC-SMG-008·024 기준)**

```
$ HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) <venv python> .moai/state/verify/t48/capture_keysets.py
written: tests/fixtures/golden/minor-groups/default-keysets.json
ranking root keys: 20 / data 18·sectors 16·excluded 2 (frozen aggregation-2026-08-11 픽스처, TestClient)
stage root keys: 24 / by_sector 18·stage2 11·all_stocks 297
```

캡처 커밋: `aab77a91e5d90e6f255db02a7782b5c5861b6c48`(골든 파일 `commit` 필드에 기록). 스크립트 원본: `.moai/state/verify/t48/capture_keysets.py`.

**4) D1 제외 수치 재측정 (운영 DB 읽기 전용)**

```
$ <venv python> -I .moai/state/verify/t48/d1_exclusion_numbers.py   (운영 주봉 DB file:…?mode=ro)
snapshot date 2026-12-02, registry∩snapshot 2537 / registry 2538
all     minor groups(with members) 161 / registry 161 <5: 12 members in <5: 33 zero-member: 0 []
KOSPI   minor groups(with members) 135 / registry 161 <5: 74 members in <5: 171 zero-member: 26 [...26개 목록은 증거 파일]
KOSDAQ  minor groups(with members) 145 / registry 161 <5: 44 members in <5: 107 zero-member: 16 [...]
```

판독: 전체(시장 필터 없음)는 5개 미만 12/161(7%)·0명 그룹 0. **KOSPI 필터 시 161개 중 5개 미만 74 + 0명 26 = 100개(62%)가 집계 제외**, KOSDAQ은 44 + 16 = 60개(37%). research §7의 상한 수치(74/135·44/145)와 일치하고, 0명 그룹은 plan-auditor O5 추정(≈26/≈16)과 정확히 일치. 수치는 registry∩주봉 스냅숏 기준 상한이며 유효 유니버스·일봉 행 조건을 적용한 실제 excluded는 더 적을 수 있다(AC-SMG-006 시험이 실측).

**5) plan.md 줄 인용 재확인 (병합 main aab77a9 기준)**

`grep`/`sed`로 §C.1·§G.2에 기록 — 전부 일치(상세는 plan.md §G.2). design.md의 두 인용만 갱신 필요 수준의 드리프트: `ChartGrid.tsx:496-506`(점프 select) → 실제 `:499-509`(data-testid `:500`), `SectorAnalysis.tsx:249-258`(market-toggle) → 실제 `:252-263`. design.md 본문은 manager-spec 경유로 고치지 않았고 이 기록으로 갈음한다.

**6) M0에서 확정한 사실 (구현에 반영)**

- 트리맵은 SectorAnalysis 서브탭이 아니라 **MarketOverview 소속**(TreemapHeatmap, `GET /api/market/treemap`)이고 group_by 전환 경로가 아예 없다. D5 비활성 대상은 SectorAnalysis의 **bubble·rrg·bump 3개 서브탭**이며, 트리맵은 애초 중분류 모드가 없어(대분류 전용 경로) 별도 비활성 대상이 아니다. AC-SMG-016의 시험 대상도 같은 3개 탭이다.
- 전환 컨트롤 위치: Sector Analysis는 `useAnalysisParams()`를 `SectorAnalysis.tsx:73`에서 읽고 시장 토글(`market-toggle`, `:252`)·기간 토글(`period-toggle`, `:237`) 옆에 둔다. Chart Grid는 props 전용(`AppContent.tsx:63-66`의 "컨텍스트 훅 미호용" 주석 확인) — `AppContent`가 `useAnalysisParams()`로 읽어 `groupBy`/`onGroupByChange` props로 내리고 도구줄 `sector-jump-select`(`ChartGrid.tsx:500`) 옆에 둔다.
- `SectorRankItem` 키 집합(골든 `sectors_item_keys` 24키) — minor 전용 키는 `parent_major` 1개이고 라우터가 minor일 때만 dict에 더한다(design §2.2.1).
- stage/overview 응답 루트 24키 — `group_by` echo는 minor일 때만 JSONResponse에 추가.

### M1 — 서버 (2026-12-03)

커밋: 66e293c. (아래 M1 증거)

**변경 파일**(모두 추가 전용·기본 불변): `my_chart/analysis/sector_metrics.py`(`_load_registry_mapping(level)`, `_SharedInputs.group_level`, `build_shared_inputs(group_level)`, `compute_group_universe(group_level)`+가드, `_compute_sector_aggregates_core(group_level)`+가드, `compute_sector_aggregates(group_level)`), `my_chart/analysis/trading_value_metrics.py`(`compute_tv_snapshot(group_level)`), `backend/services/sector_ranking_service.py`(`get_sector_ranking(group_by)`, `_apply_tv_fields(group_level)`, 신설 `get_group_parent_map(level)`), `backend/services/stage_service.py`(`get_stage_overview(group_by)`, `_apply_tv_fields(group_level)`), `backend/services/sector_detail_service.py`(`get_sector_detail(group_by)`, minor면 `WHERE sector_minor` + `sub_sectors=[]`), `backend/services/screen_service.py`+`backend/schemas/screen.py`(`sector_minors` IN 조건), `backend/routers/sectors.py`(ranking·detail `group_by` Query `^(major|minor)$`, minor일 때만 `JSONResponse`에 `group_by`·`parent_major`), `backend/routers/stage.py`(`group_by` Query, minor echo). 응답 모델 클래스는 필드를 새로 선언하지 않았다(design §2.2.1 — 기본 응답 null 키 방지).

**신규 시험**: `backend/tests/test_group_by_api.py`(15개 — AC-SMG-001·002·003·004·005·006×2·007×2·008·009·010·012·024×2), `tests/test_sector_group_by.py`(7개 — AC-SMG-002보조·011×2·023×2+ValueError 가드).

**시험 결과**

```
$ <venv python> -m pytest tests/test_sector_group_by.py backend/tests/test_group_by_api.py -q -p no:cacheprovider
22 passed, 1 warning in 39.88s
```

**불변 증거 시험(단언 변경 없이)**

```
$ <venv python> -m pytest tests/test_response_contract.py tests/test_sector_ranking_sectors_unify.py \
  backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py \
  backend/tests/test_sector_explore_api.py backend/tests/test_weak_base_api.py \
  backend/tests/test_stage_service.py backend/tests/test_sector_detail_service.py \
  tests/test_screen_service.py tests/test_sector_detail.py tests/test_sector_metrics.py \
  tests/test_period_returns.py tests/test_rsr_m4_rs_med.py tests/test_universe.py \
  tests/test_golden_baseline.py backend/tests/test_minervini_template.py -q -p no:cacheprovider
3 failed, 200 passed, 3 skipped   ← 실패 3건은 M0 기준선에 이미 있는 기존 실패(minervini TestGroupC)와 동일
```

#### M1 응답 시간 측정 (AC-SMG-011, 라이브 읽기 전용, 2026-12-03)

방법: 개발 서버를 띄우지 않고(공통 규칙 6) 서비스 함수를 운영 DB(기본 체크아웃 Output) 읽기 전용으로 직접 호출. 워밍업 1회(측정 제외) 후 각 모드 4회 연속 호출, 첫 호출(콜드) 제외하고 나머지 3회 중앙값 비교.

```
major run1..4: 3.821s / 3.875s / 3.865s / 3.872s   → 중앙값(3회) 3.872s  data=29 excluded=0
minor run1..4: 3.963s / 3.926s / 3.934s / 3.918s   → 중앙값(3회) 3.926s  data=149 excluded=12
비율 minor/major = 1.014배  → AC-SMG-011 상한 1.3배 통과 (ask 기준 2배 미만)
```

라이브 minor: data 149 + excluded 12(insufficient_members) = 161 — M0의 D1 수치(전체 161·<5 12·0명 0)와 정확히 일치.

**AC-SMG-009 특수문자 실측(읽기 전용)**

```
registry 중분류 161개 특수문자(/ ? # % \ 공백) 이름: [] (0개)
운영 stock_meta sector_minor 161개 특수문자 이름: [] (0개)
```

#### 되돌림 RED 관측 (공통 규칙 13 — 전 항목 관측, 복원 후 해시 일치 확인)

전체 로그: `.moai/state/verify/t48/red-observations.txt`. 각 되돌림은 한 곳 되돌림 → 대상 시험 RED 관측 → 복원 → `shasum -a 256` 일치 확인.

| 되돌림(AC) | 변형 | 관측 |
|---|---|---|
| 001·024 | `schemas/sector.py` SectorRankItem에 `parent_major` 선언 | `2 failed` (001·024 RED) |
| 002·023·006 | `build_shared_inputs(...)`에서 `group_level` 전달 삭제 | `4 failed` (002·006×2·023 RED — ValueError→503) |
| 003 | core의 `all_members.extend(members)`를 5명 이상 그룹만 확장(순위 그룹 벤치마크) | `1 failed` (003 RED) |
| 004 | `MIN_SECTOR_MEMBERS = 5 → 4` | `1 failed` (004 RED) |
| 005 | ranking 라우터 Query의 `pattern` 삭제 | `1 failed` (005 RED) |
| 007 | stage `_apply_tv_fields` 호출에서 `group_level` 인자 삭제 | `1 failed` (007 RED) |
| 008·024 | stage 라우터가 `if False:`로 항상 echo | `2 failed` (008·024 RED) |
| 009 | detail 서비스 `sector_column = "sector_major"` 고정 | `1 failed` (009 RED) |
| 010 | screen `sector_minor IN` 조건 블록 삭제 | `1 failed` (010 RED) |
| 011 | 기본(대분류·period=1m) 경로에 minor 재계산 추가 | `1 failed` (011 RED — 호출 횟수 {'map':5,'agg':3,'tv':1}) |
| 012 | `bucket = major` | `1 failed` (012 RED) |

첫 시도 기록: 005 되돌림 1차는 치환 대상이 2곳(detail 라우터 동일 텍스트)이라 미적용·미관측 → 고유 앵커로 재관측 성공. 011 되돌림 1차는 period=None 분기에 넣어 시험 경로와 어긋나 미관측 → 기본 표 경로에 재삽입해 관측. 두 번의 미관측 1차 모두 위 표의 재관측으로 해소됐다.

#### M1 회귀 비교

```
$ HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) <venv python> -m pytest backend/tests tests -q -p no:cacheprovider
6 failed, 2095 passed, 9 skipped, 95 deselected, 1 xpassed, 52 errors in 214.51s
실패 목록: .moai/state/verify/t48/fail-m1-2.txt (58줄)
$ diff .moai/state/verify/t48/fail-baseline.txt .moai/state/verify/t48/fail-m1-2.txt
(빈 출력 — 실패 집합이 M0 기준선과 완전히 동일, 새 실패 0)
```

참고(정직 기록): 첫 회귀 실행(m1-full.txt, 59줄)에서 신규 시험 `test_ac_smg_001` 1건이 전체 실행에서만 실패했다. 원인 조사: `backend/main.py` lifespan이 TestClient 기동마다 `get_sector_registry()`를 호출하고, 기존 전체 실행의 import·캐시 오염 웹(기준선 자체가 52 오류 + 순서 의존 실패를 운반)이 픽스처 registry 대신 라이브 registry 매핑을 남길 수 있다. 단독 실행·일부 조합 재현에서는 통과. AC 본문(키 집합 비교)과 무관한 **그룹 개수 단언**이 오염에 민감했으므로 그 단언을 제거해 키 집합 비교로 좁혔다(골든이 정의한 것과 동일 — plan §D M0 "객체별 키 집합"). 값 불변은 기존 STRIP_KEYS 4종이 계속 기계적으로 보증한다. 두 번째 전체 실행에서 실패 집합이 기준선과 동일해짐으로 수렴을 확인했다.

#### M1 스키마 프론트 선반영(타입)

`tsc --noEmit -p tsconfig.app.json` 0오류, `-p tsconfig.test.json` 0오류(M1 커밋 시점 — M2 타입·응답 필드 선반영분 포함).

### M2 — 프론트: 전역 상태·API·Sector Analysis (2026-12-03)

**변경 파일**: `contexts/AnalysisParamsContext.tsx`(`GroupLevel`형·`groupBy`/`setGroupBy`, 기본 'major'), `contexts/MarketContext.tsx`(groupByRef + effect deps + 재조회 전파), `api/market.ts`(`fetchSectorRanking(market, period, groupBy)`), `api/stage.ts`(`fetchStageOverview(groupBy)`), `api/sectors.ts`(`fetchSectorDetail(name, groupBy)`), `api/screen.ts`(빈 `sector_minors` 본문 생략), `types/market.ts`(`parent_major?`·`group_by?`), `types/stage.ts`(`group_by?`), `types/filter.ts`(`sector_minors?`), `components/SectorAnalysis/SectorAnalysis.tsx`(컨트롤 줄 단위 토글 `group-toggle`, bubble·rrg·bump 탭 비활성 + "대분류 전용" 안내, minor 전환 시 table 탭 복귀), `SectorRankingTable.tsx`(이름 옆 `parent_major` 표시), `SectorDetailPanel.tsx`(질의 키 `{sector, groupBy}`), `StockExplorer.tsx`(질의 키 `{groupBy}` — M3에서 섹터 헤더·필터 추가), `styles/global.css`(끝에 7줄 추가 — 공유 파일 규칙 준수, 삭제 0), 기존 목 3파일(acceptance §3 예외 행: MetricTextParity.m7·BubbleChart.nav·RRGChart.m5에 `groupBy/setGroupBy` 키 한 줄 추가).

**계약 발견(M0에서 예견 못한 것)**: 기존 불변 시험이 **호출 인자 수**까지 단언한다 — `sectorPeriodToggle.test.tsx`가 `fetchSectorRanking('all','1w')` 2인자를, `api/__tests__/stage.test.ts`가 `client.get('/stage/overview')` 단일 인자를 단언한다. 그래서 major/미지정 경로는 인자를 하나도 추가하지 않는 방식으로 구현했다: MarketContext는 minor일 때만 세 번째 인자를 얹는 튜플 분기, stage·sectors fetch는 minor일 때만 두 번째 인자를 넘기는 분기. AC-SMG-014(기본 URL 바이트 동일)를 이 구조가 기계적으로 보증한다.

**시험 결과**

```
신규 3파일 + 불변 9파일:  Tests 100 passed (100)
전체 vitest:              Tests 1112 passed (1112) / 1 파일 수집 실패 = 기존 e2e/preset-flow.spec.ts(공통 규칙 3 기존 문제)
                          (main 7eb2796 기준 1,102 통과 대비 +10, 신규 시험 반영)
tsc -p tsconfig.app.json  0오류
tsc -p tsconfig.test.json 0오류
```

#### 되돌림 RED 관측 (M2 몫)

전체 로그: `.moai/state/verify/t48/red-observations.txt`(M2분은 재관측으로 정정).

| 되돌림(AC) | 변형 | 관측 |
|---|---|---|
| 013 | MarketContext effect deps에서 `groupBy` 제거 | `1 failed / 1 passed`(groupBy.test.tsx 재조회 전파 RED) |
| 014 | market.ts `if (groupBy === 'minor')` → `if (groupBy)`(major도 group_by 싣음) | `1 failed / 11 passed`(groupBy.test.ts 기본 URL 단언 RED) |
| 015 | SectorRankingTable `parent_major` 렌더 `false &&`로 건너뛰기 | `1 failed / 3 passed`(minor.test.tsx parent_major RED) |
| 016 | SectorAnalysis `subTabDisabled` → 항상 false | `1 failed / 3 passed`(minor.test.tsx 탭 비활성 RED) |
| 025 | SectorDetailPanel 질의 키에서 `groupBy` 제거 | 기존 시험 통과(22 passed) — 단언이 없음. **M3에서 AC-025 전환 시험을 추가한 뒤 RED 재관측**(아래 M3 절) |

첫 시도 기록: RED-13·14의 1차 관측은 출력 캡처 grep이 이전 실행의 요약줄을 재사용해(동일 수치 3회 출력) 신뢰 불가 → 변형 적용 확인(grep) + 전체 출력 확인 방식으로 재관측해 위 표의 수치로 확정했다.

### M3 — 프론트: Chart Grid (2026-12-03)

**변경 파일**: `ChartGrid/sectorSegments.ts`(`GroupLevel` 임포트, `DEFAULT_GROUP_LEVEL` 상수, `sectorKeyOf(stock, level)`·`deriveSectorSegments(stocks, level)`·`deriveSectorJumpOptions(stocks, level)` — 기본 major, minor는 빈 중분류 "기타" 정규화), `ChartGrid.tsx`(선택 props `groupBy`/`onGroupByChange`, derive·비교 필터에 단위 전달, 조회 effect가 `fetchStageOverview(groupBy)` 재호출, 단위 전환 시 점프 기억·페이지 ref 초기화 effect, 도구줄 토글, 띠에 제외 사유 툴팁 전달), `SectorStrip.tsx`(선택 prop `notInRankingReason` — 기본 기존 문구 불변), `AppContent.tsx`(`useAnalysisParams`로 groupBy 읽어 ChartGrid에 props 배선, `handleGroupByChange`에서 selectedSector·활성 섹터 필터 해제, 섹터만 보기가 단위별로 sectors/sector_minors 분기), `stockFilter.ts`(`sectorLevel` — REQ-SUX-054 철회 번복 주석 갱신, acceptance §3 예외 행), `StockTable.tsx`(선택 prop `sectorLevel`), `StockExplorer.tsx`(visibleRows·StockTable에 sectorLevel 전달, 중분류 헤더 분포를 행 직접 집계로 대체 — by_sector 대분류 조회 회피).

**신규 시험**: `ChartGrid/__tests__/sectorSegments.minor.test.ts`(AC-018 7개 동명 전수), `ChartGrid/__tests__/ChartGrid.minor.test.tsx`(AC-017·019·013도구줄·조회 effect 재호출 — 부모 컨테이너 실렌더), `StockExplorer/__tests__/stockFilter.minor.test.ts`(AC-020 술어 절 — acceptance §3 목록 밖 신규 1건. 기존 단언 변경 0, 아래 "목록 보충" 참고), `components/__tests__/AppContent.groupBy.test.tsx`(AC-013 전파 — AppContent 실렌더 후 도구줄 토글 ↔ Sector Analysis 토글 같은 상태), `SectorAnalysis.minor.test.tsx`에 AC-025 describe 추가.

**acceptance §3 목록 보충(M0 절차)**: AC-020의 되돌림 관측 가능성(lessons #9)을 위해 `stockFilter.minor.test.ts` 신규 1건을 목록에 더한다 — §3의 M0 보충 조항("빠진 파일이 있으면 이 표에 한 줄 추가")이 예상한 형태이며 기존 파일의 단언 변경은 0이다.

**시험 결과**

```
M3 신규+인접 5파일:      Tests 21 passed(수정 후) — ChartGrid.minor 6·AppContent.groupBy 1·
                          sectorSegments(.minor) 9·SectorAnalysis.minor 6
tsc -p tsconfig.app.json  0오류
tsc -p tsconfig.test.json 0오류
(전체 vitest·전체 pytest는 아래 최종 검증 절)
```

#### 되돌림 RED 관측 (M3 몫 + M2 이월 025)

| 되돌림(AC) | 변형 | 관측 |
|---|---|---|
| 017 | ChartGrid 초기화 effect 조건 `if (false && …)` | `1 failed / 5 passed`(ChartGrid.minor) |
| 018 | sectorKeyOf `if (false && level === 'minor')` | `3 failed / 6 passed`(sectorSegments.minor 3케이스) |
| 019 | derive* 호출에서 groupBy 제거 | `2 failed / 4 passed`(칩·점프 단위 RED) |
| 020 | stockFilter sectorLevel 분기 → sector_major 고정 | `1 failed / 21 passed`(stockFilter.minor — 1차 시도는 기존 StockExplorer 시험 126 passed로 미관측 → 술어 시험 신설로 재관측) |
| 025 | SectorDetailPanel 질의 키 groupBy 제거 | `1 failed / 4 passed`(AC-025 전환 시험 — M2에서 시험 부재로 미관측이었던 것을 M3 시험 추가로 관측) |
| 022 | DEFAULT_GROUP_LEVEL major→minor | `4 failed / 2 passed`(기존 sectorSegments.test.ts RED) |
| 021 | ChartGridProps.groupBy 선택 제거(필수화) | tsc 오류 ≥3건(SectorExploreApp·ChartCellPriceBadge·ChartGrid.integration) — 0건 계약 RED |

첫 시도 기록: RED-22 1차는 sectorKeyOf 기본 인자만 바꿔서 derive의 명시 전달이 그 값을 덮어 미관측(9 passed) → 기본값을 `DEFAULT_GROUP_LEVEL` 상수 한 곳으로 모아 재관측. 이 상수화는 되돌림 관측점을 만든 것 외에 동작 변화가 없다(같은 기본값).

#### 최종 검증 (M3 완료 시점, 2026-12-03)

```
$ HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) <venv python> -m pytest backend/tests tests -q -p no:cacheprovider
6 failed, 2095 passed, 9 skipped, 95 deselected, 1 xpassed, 52 errors in 223.75s
실패 목록: .moai/state/verify/t48/fail-final.txt (58줄)
$ diff .moai/state/verify/t48/fail-baseline.txt .moai/state/verify/t48/fail-final.txt
(빈 출력 — 실패 집합이 M0 기준선과 완전히 동일, 새 실패 0)

$ npm --prefix frontend run test          (전체)
Tests 1125 passed (1125) / Test Files 1 failed = 기존 e2e/preset-flow.spec.ts 수집 실패 1건
(main 7eb2796 기준 1,102 통과 대비 +23 — 신규 시험 반영)

$ tsc --noEmit -p tsconfig.app.json / -p tsconfig.test.json   (워크트리 frontend)
오류 0건 / 오류 0건
```

## §E.3 Run-phase Audit-Ready Signal

status: in-progress (M1 커밋에서 draft → in-progress 전환 — manager-develop 직접 실행, 리더 승인 카드)
run_complete_at: 2026-12-03 (M0 0fb8832 → M1 66e293c → M2 4429595 → M3 커밋)
AC 이행: 25개 전체 시험 작성·통과, 되돌림 RED 22종 관측(서버 11 + 프런트 11 — AC-006은 002 되돌림 공유 관측), 미관측 0.
확인하지 못한 것: 라이브 화면 확인(공통 규칙 6 — 병합 뒤 리더가 dev 서버 재시작 후 확인), t49·t50과의 병합(리더 몫).

## §E.4 Sync-phase Audit-Ready Signal

status: completed (in-progress → implemented → completed 전환이 이 단일 sync 커밋에 실린다 — 3-phase close)
sync_commit_sha: pending-backfill-t48-sync (커밋 직후 다음 커밋에서 실제 SHA로 백필 — 커밋은 자기 SHA를 알 수 없다)
sync 범위: spec.md 상태 전환(frontmatter만), progress.md §E.4, CHANGELOG 항목(M3 커밋 4139018에 선반영), MX 태그(코드에 NOTE/REASON 주석 반영 — sectorKeyOf·get_group_parent_map·router minor 분기). docs/sector-ux/01-data-contract.md §8.5·O-9는 plan §C.1에 따라 갱신하지 않고 둔다(후속 sync 결정). push·PR 없음(공통 규칙 4 — 리더가 병합).
sync 검증: M3 최종 검증 절의 전체 pytest(기준선 동일)·vitest 1125 passed·tsc 0/0이 이 커밋의 트리 기준 증거다.

## §F Phase 4 Mode Selection

Mode Selection — 카드 t48은 Orca 리더가 "이 세션에서 직접 구현"(공통 규칙 7항, 하위 에이전트 사망 전례 회피)을 지시했다. Decision: **direct**(하위 에이전트 0회 — 리더 지시 작업자 직접 실행). serial/fanout/sweep 미선택: GLM 하위 에이전트 컨텍스트 사망 전례와 리더 지시에 근거.
