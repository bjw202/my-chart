# SPEC-SECTOR-MINOR-GROUPS-001 인수 기준 (acceptance)

> 요구사항은 `spec.md` §3, 설계는 `design.md`, 계획은 `plan.md`. 사용자 결정 D1~D6 미확정 — 권장안 기준으로 쓰였다. 모든 AC는 "되돌림" 한 줄을 갖는다: run 단계는 그 한 줄을 실제로 되돌려 시험이 **RED가 되는 것을 관측**한 뒤 복구하고 GREEN을 확인해 `progress.md`에 명령·출력을 남긴다(작성만으로는 인정하지 않는다). 줄 번호는 병합 main 기준으로 M0에서 다시 확인한다(plan §G.1).
>
> 검증 명령(고정): Python `<venv>/bin/python -m pytest backend/tests tests -q` / 프론트 `cd frontend && ./node_modules/.bin/vitest run --root .` (루트에서 돌리면 `.claude/worktrees` 시험이 섞인다) / 타입 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 와 `-p tsconfig.test.json` (루트 `-p .`는 빈 통과).

## §1 인수 기준 (25개)

### 서버 — 엔진·API (Python)

**AC-SMG-001 — 기본 랭킹 응답은 불변** (REQ-SMG-001, 010)
- Given 합성 DB(대·중 키가 다른 소규모 유니버스), `group_by` 없이 `GET /api/sectors/ranking`
- Then 응답 키 집합과 값이 이 SPEC 이전 스냅숏과 같고(`group_by`·`parent_major` 키 없음), `tests/test_response_contract.py`·`tests/test_sector_ranking_sectors_unify.py`가 단언 변경 없이 통과한다.
- 되돌림: `_load_registry_mapping`의 기본 `level="major"`를 `"minor"`로 바꾼다 → 이 시험 RED.

**AC-SMG-002 — 중분류 랭킹은 중분류 키로 계산** (REQ-SMG-001, 004)
- Given 같은 합성 DB, `?group_by=minor`
- Then `data[].name`·`sectors[].name`이 중분류 이름이고 각 항목에 `parent_major`가 있으며 응답에 `group_by: "minor"`가 있다. 한 중분류의 `ret`·`excess`는 구성종목 수익률로 손계산한 값과 소수 둘째 자리까지 같다. `rs_1m_med`·대장·쏠림도 중분류 구성원 기준이다.
- 이 AC는 라우트 기본 기간(`period=1m`, `shared` 입력 경로)을 시험한다. 되돌림: `get_sector_ranking`의 `build_shared_inputs(…, group_level=…)` 호출에서 `group_level` 전달을 지운다 → 대분류 이름이 나와 RED(공유 입력 경로가 단위 인자를 무시하므로 `compute_sector_aggregates`의 kwarg를 지우는 되돌림은 이 경로에서 RED가 되지 않는다 — 그 경로는 AC-SMG-023의 `period=None`이 시험한다). 불일치 방지: `shared.group_level != group_level`이면 `ValueError`(별도 단언).

**AC-SMG-003 — 벤치마크는 단위와 무관** (REQ-SMG-002)
- Then `group_by=major`와 `minor` 응답의 벤치마크 수익률(`benchmark`)이 같다.
- 되돌림: `_compute_benchmark(all_members…)`를 현재 그룹 구성원 기준으로 바꾼다 → RED.

**AC-SMG-004 — 5개 미만 중분류는 제외 표시** (REQ-SMG-003, D1=A)
- Given 구성원 4개인 중분류와 5개인 중분류
- Then 4개짜리는 `data[]`·`sectors[]`에 없고 `excluded[]`에 `{name, reason:"insufficient_members", n:4}`로 있으며 5개짜리는 `data[]`에 있다. 대분류 요청의 `excluded[]`는 불변.
- 되돌림: `MIN_SECTOR_MEMBERS = 5`를 `4`로 바꾼다 → RED.

**AC-SMG-005 — 잘못된 `group_by`는 422** (REQ-SMG-005)
- Then `?group_by=foo`·`?group_by=MINOR`는 422이고 `major`·`minor`는 200이다.
- 되돌림: 라우터의 `pattern="^(major|minor)$"`를 지운다 → RED.

**AC-SMG-006 — 시장·기간 필터가 중분류에도 적용** (REQ-SMG-005)
- Then `?group_by=minor&market=kospi&period=1w`의 구성원 수·`excluded[]`가 KOSPI 종목만 기준이고, 기간별 `rank`·`rank_change`가 대분류 경로와 같은 규칙(기준일 재집계 포함)으로 나온다.
- 이 AC는 `period`를 지정한 요청(공유 입력 경로)의 기준일 재집계를 시험한다. 되돌림: 기준일 집계 호출에 넘기는 `shared`를 대분류로 만든 것으로 바꾼다(`build_shared_inputs`에 `group_level`을 넘기지 않는다) → `rank_change`가 어긋나 RED.

**AC-SMG-007 — 종목 표 대장·순위가 같은 단위 스냅숏을 따름** (REQ-SMG-006, D2=A)
- Given `GET /api/stage/overview?group_by=minor`
- Then 종목별 `tv_share_in_group`·`tv_rank_in_group`·`is_tv_leader`가 중분류 기준이고, `is_tv_leader == true`인 종목이 같은 단위 랭킹 `sectors[]`의 `tv_leader_name`과 일치한다(AC-VLD-004d 불변식). 응답에 `group_by`가 있다.
- 되돌림: `_apply_tv_fields`의 `compute_tv_snapshot(group_level=…)` 인자를 지운다 → 대분류 값이 나와 RED.

**AC-SMG-008 — 기본 종목 표 응답 불변** (REQ-SMG-006, 010)
- Then `group_by` 없는 `/api/stage/overview`는 run M0가 변경 전 코드로 캡처한 키 집합 `tests/fixtures/golden/minor-groups/default-keysets.json`과 키 집합이 같고(2026-08-11 `pre-sector-ux` 골든은 이후 필드가 없어 기준으로 쓰지 않는다 — research §8), `test_price_badges_api.py`(PBG_STRIP_KEYS)·`test_value_leaders_api.py`(TV_STRIP_KEYS)·`test_sector_explore_api.py`·`test_weak_base_api.py`의 키 집합 단언이 변경 없이 통과한다. `by_sector`·`sector_major`·`weight_in_sector`는 `group_by=minor`에서도 대분류 값 그대로.
- 되돌림: 기본 응답에 `group_by` 키를 항상 싣게 바꾼다 → 키 집합 시험 RED.

**AC-SMG-009 — 중분류 상세** (REQ-SMG-007)
- Then `GET /api/sectors/<중분류명>/detail?group_by=minor` 호출이 그 중분류의 상위 종목과 `as_of_date`를 주고 `sub_sectors == []`이며, 없는 이름은 오류가 아니라 빈 응답이다. 대분류 상세(`group_by` 없음)는 `test_sector_detail_service.py`·`tests/test_sector_detail.py`가 불변으로 통과.
- 운영 DB 실측(읽기 전용): 중분류 161개 이름에 `/ ? # % \` 공백이 하나도 없다(`special-char names: []`) → 경로 조각 이스케이프 문제 없음.
- 되돌림: 서비스에서 `WHERE sector_minor = ?`를 `WHERE sector_major = ?`로 되돌린다 → RED.

**AC-SMG-010 — `/api/screen`의 `sector_minors`** (REQ-SMG-008)
- Then `sector_minors=["A"]`는 중분류 A 종목만, `sectors=["X"]`와 함께 주면 두 조건의 교집합, 빈 목록·미지정은 조건 없음(기존 `tests/test_screen_service.py` 불변).
- 되돌림: `screen_service.py`에서 `sector_minor IN (…)` 조건 추가를 지운다 → RED.

**AC-SMG-011 — 성능과 기본 경로 비용** (REQ-SMG-009)
- Then 라이브 읽기 전용 측정(M1, 명령·출력을 `progress.md`에 기록): 같은 환경에서 `group_by=minor` 랭킹 시간 ÷ `group_by=major` 시간 ≤ 1.3. 각 모드 4회 연속 호출 후 **첫 호출(콜드)은 버리고** 나머지 3회 중앙값끼리 비교한다(콜드 8초 vs 웜 4초 혼동 방지). 시험으로는 기본 경로에서 `_load_registry_mapping`·집계 호출 횟수가 이 SPEC 이전과 같음을 호출 횟수 목킹으로 단언.
- 되돌림: 기본 경로에서 집계를 두 단위 모두 계산하게 바꾼다 → 호출 횟수 시험 RED.
- 이 AC의 시간 부분은 기계 편차 때문에 절대 초 상한을 쓰지 않고 비율로만 판정한다.

**AC-SMG-012 — `/api/screen` 결과의 중분류 구간 연속성** (REQ-SMG-015, R5)
- Given Chart Grid의 목록 출처는 `/api/screen`(`useScreen().results`, `AppContent.tsx:31`) — `/api/stage/overview`가 아니다. 같은 중분류에 종목이 여러 대분류 행 사이에 섞여 들어오는 합성 DB
- Then `POST /api/screen` 결과의 `sectors[].sector_name`이 `"대 > 중"` 버킷이고(중분류가 비면 대분류만), 각 버킷의 종목은 한 (대분류, 중분류) 쌍뿐이며, `sectors[].stocks`를 이어 붙인(프론트 `flatMap`과 같은 방식) 종목 목록에서 같은 중분류는 한 덩어리로만 나온다.
- 되돌림: `screen_service.py:247`의 `bucket = f"{major} > {minor}" if minor else major`를 `bucket = major`로 바꾼다 → 버킷 이름이 대분류뿐이라 첫 단언 RED.

**AC-SMG-023 — 기본 기간(period)·`period` 없음 모두 중분류 키** (REQ-SMG-001, 002; 감사 D1)
- Given 합성 DB, 라우트 기본값(`period=1m`, 기간 지정 → `build_shared_inputs` 경로)과 서비스 직접 호출 `period=None`(공유 입력 없는 경로) 두 가지
- Then 두 경우 모두 `group_by=minor`의 `data[].name`·`sectors[].name`·`rank_change` 계산이 중분류 키로 나온다(대분류 이름이 하나도 없다). `tv_leader`·`rs_1m_med`도 중분류 구성원 기준.
- 되돌림: `get_sector_ranking`에서 `build_shared_inputs(…, group_level=…)`의 `group_level` 전달을 지운다 → 기본 기간 경로가 대분류 이름을 내 RED.

**AC-SMG-024 — 기본 응답의 원 JSON 키 집합이 M0 캡처와 같다** (REQ-SMG-004, 006, 010; 감사 D3)
- Given `group_by` 없는 `GET /api/sectors/ranking`·`/api/stage/overview` 원 응답 바이트(HTTP 본문 JSON을 파싱, 모델을 거치지 않음)
- Then 모든 객체의 키 집합이 M0에서 변경 전 코드로 저장한 `tests/fixtures/golden/minor-groups/default-keysets.json`(랭킹·종목 표 두 응답)과 같고 `group_by`·`parent_major` 키(값이 null이어도)가 한 곳도 없다. `group_by=minor`에서는 `group_by`와 모든 `data[]`·`sectors[]` 항목의 `parent_major`가 있다.
- 되돌림: `schemas/sector.py`의 `SectorRankItem`에 `parent_major: str | None = None`을 선언한다 → 기본 응답에 null 키가 생겨 RED.

### 화면 — 전역 상태·Sector Analysis·Chart Grid (vitest)

**AC-SMG-013 — 전역 `groupBy` 상태와 전환 컨트롤** (REQ-SMG-011)
- Then `AnalysisParamsProvider`의 `groupBy` 기본값은 `'major'`이고 `setGroupBy('minor')` 후 `MarketContext`가 `fetchSectorRanking(market, period, 'minor')`를 다시 호출한다. 전환 컨트롤은 두 곳에 있다: Sector Analysis 컨트롤 줄(`SectorAnalysis`를 렌더한 상태)과 Chart Grid 도구줄(`ChartGrid`를 렌더한 상태, `sector-jump-select` 옆). Chart Grid의 컨트롤은 컨텍스트 훅 없이 props(`groupBy`, `onGroupByChange`)만 쓰며(`AppContent.tsx:63-66`), 부모 컨테이너는 `AppContent`다 — `AppContent`를 렌더해 Chart Grid 도구줄의 토글을 눌렀을 때 Sector Analysis 쪽 상태도 같이 바뀐다. 공급자 없이 `ChartGrid`를 렌더하는 기존 시험은 변경 없이 통과한다. 어느 쪽을 눌러도 같은 전역 상태가 바뀐다(자식만 단독 렌더하는 시험은 인정하지 않는다).
- 되돌림: `MarketContext`의 재조회 effect 의존성에서 `groupBy`를 뺀다 → RED.

**AC-SMG-014 — API 계층: 기본 요청 URL은 바이트 동일** (REQ-SMG-013)
- Then `groupBy`가 `'major'`/미지정이면 `fetchSectorRanking`·`fetchStageOverview`·`fetchSectorDetail`의 요청 URL·쿼리가 이 SPEC 이전과 같고(기존 `frontend/src/api/__tests__/stage.test.ts` 불변), `'minor'`이면 `group_by=minor`가 붙는다. `ScreenRequest`는 `sector_minors`가 빈 목록이면 본문에서 생략한다.
- 되돌림: `'major'`일 때도 `group_by=major`를 싣게 바꾼다 → 기존 URL 시험 RED.

**AC-SMG-015 — Sector Analysis 중분류 행** (REQ-SMG-012)
- Then `groupBy='minor'`로 `SectorAnalysis`(부모 컨테이너)를 렌더하면 순위 표 행에 중분류 이름과 `parent_major`가 보이고, 제외된 중분류는 기존 제외 안내 문구에 나온다. `groupBy='major'`는 기존 `SectorRankingTable*.test.tsx`·`sectorPeriodToggle.test.tsx`·`rsDisplayConsistency.test.tsx`가 불변으로 통과.
- 되돌림: 표가 `parent_major` 렌더를 건너뛰게 한다 → RED.

**AC-SMG-016 — 대분류 전용 뷰 비활성** (REQ-SMG-012, D5=A)
- Then `groupBy='minor'`에서 RRG·섹터 버블·트리맵·Bump 탭은 비활성이고 "대분류 전용" 안내가 보이며, 대분류 데이터를 중분류 라벨로 그리지 않는다(차트 컴포넌트가 호출되지 않음을 단언).
- 되돌림: 비활성 분기를 지운다 → RED.

**AC-SMG-017 — 전환 시 선택 상태 초기화** (REQ-SMG-014)
- Given `selectedSector='조선'`, Chart Grid `jumpedSector='조선'`, 섹터 필터 활성
- Then `groupBy`를 바꾸면 `selectedSector=null`, `jumpedSector=null`(페이지 ref 포함), 필터 해제.
- 되돌림: `useEffect([groupBy])` 초기화를 지운다 → RED.

**AC-SMG-018 — 이름 충돌 7개 전수** (REQ-SMG-014, 015, R4)
- Given 중분류 이름이 대분류와 같은 7개(PCB·방산·전문서비스·조선·지주사·철강·통신)
- Then 각 이름에 대해 대분류 모드의 구간·칩 지표와 중분류 모드의 구간·칩 지표가 서로 섞이지 않는다(`sectorKeyOf(stock,'major')`와 `(stock,'minor')`가 다른 종목 집합을 낸다).
- 되돌림: `sectorKeyOf`가 `level`을 무시하고 항상 대분류를 쓰게 한다 → RED.

**AC-SMG-019 — Chart Grid 중분류 띠·점프·비교** (REQ-SMG-015)
- Then `groupBy='minor'`에서 `ChartGrid`(부모 컨테이너) 렌더 시 섹터 띠 칩·점프 드롭다운·비교 행이 중분류 키이고, 칩 지표는 중분류 랭킹을 이름으로 조인한 값이며, 랭킹에 없는 중분류(제외)는 "—"와 툴팁 "구성종목 5개 미만"을 보인다. `sectorSegments.test.ts` 기존 단언은 불변(기본 인자 `'major'`).
- 되돌림: `ChartGrid`가 `deriveSectorSegments`에 `groupBy`를 넘기지 않게 한다 → RED.

**AC-SMG-020 — 중분류 섹터만 보기와 탐색기 헤더** (REQ-SMG-016, R6)
- Then `groupBy='minor'`에서 "섹터만 보기"는 `sector_minor`로 거르고(클라이언트 술어 + `sector_minors` 요청), `StockExplorer`의 섹터 헤더는 `by_sector`에서 중분류 이름을 찾지 않고 거른 행 수를 쓴다. 대분류 모드의 `stockFilter` 시험(`StockTable.test.tsx` "should filter by sector when sectorFilter is set" 등)은 불변.
- 되돌림: `stockFilter.ts`의 `sectorLevel` 분기를 지운다 → RED.

**AC-SMG-025 — 단위 전환 시 같은 이름 캐시 충돌 없음** (REQ-SMG-013, 014; 감사 D4)
- Given 대분류 "조선"과 중분류 "조선"(같은 이름 7개 중 하나)이 서로 다른 값을 돌려주는 목 API
- Then `SectorDetailPanel`(부모 `SectorAnalysis` 렌더)에서 major → minor → major로 전환하면 매번 해당 단위의 상세가 보이고(`group_by` 쿼리가 minor에만 붙는다), 질의 키가 `{sector, groupBy}`라 이전 단위 캐시를 재사용하지 않는다. `StockExplorer`의 `stage-overview` 질의 키와 `ChartGrid`의 조회 effect도 `groupBy`가 바뀌면 다시 호출한다.
- 되돌림: `SectorDetailPanel.tsx`의 질의 키에서 `groupBy`를 뺀다 → 전환 뒤 이전 단위 상세가 남아 RED.

### 보존·측정

**AC-SMG-021 — t43 동작 보존과 타입 검사** (REQ-SMG-017, 018)
- Then 대분류 모드에서 점프 섹터 기억(F20)·셀 머리글 두 줄·비교 표 열·정렬(I18) 관련 기존 시험이 단언 변경 없이 통과하고, 타입 검사 `tsc --noEmit -p tsconfig.app.json`·`-p tsconfig.test.json` 오류 **0건**(명령·출력 기록).
- 되돌림: 새 선택 prop을 필수로 바꾼다(`sectorLevel: GroupLevel` optional 제거) → tsc 오류 > 0으로 RED.

**AC-SMG-022 — 회귀 기준선과 CHANGELOG** (REQ-SMG-018)
- Then backend/tests + tests 실패 집합이 기준선(main 32c8772, 실패 4·오류 52, 목록은 **기본 체크아웃의 절대 경로** `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t46-fail-set.txt` — 이 워크트리에는 없다. M0에서 존재와 56줄(`wc -l`)을 확인하고 `shasum -a 256`을 `progress.md`에 남긴다)과 같거나 줄어들고(새 실패 0), vitest는 1078 이상 통과(`e2e/preset-flow.spec.ts` 수집 실패 1건은 기존), `CHANGELOG.md`에 이 SPEC 항목이 `grep -c SPEC-SECTOR-MINOR-GROUPS-001 CHANGELOG.md` ≥ 1.
- 되돌림: `frontend/src/components/ChartGrid/sectorSegments.ts`의 `sectorKeyOf` 기본 인자 `level = 'major'`를 `'minor'`로 바꾼다 → 기존 `sectorSegments.test.ts`가 새로 실패해 vitest 통과 수가 1078 아래로 내려가 RED(비교 명령은 §2).

## §2 측정 명령 (run이 그대로 실행)

```
# 실패 집합 비교 (기준선과 diff — 새로 실패한 항목이 0이어야 한다)
<venv>/bin/python -m pytest backend/tests tests -q -p no:cacheprovider 2>&1 | grep -E "^(FAILED|ERROR)" | sort > .moai/state/verify/<session>/fail-now.txt
comm -13 /Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t46-fail-set.txt .moai/state/verify/<session>/fail-now.txt   # 출력 비어야 PASS
# 프론트
cd frontend && ./node_modules/.bin/vitest run --root . 2>&1 | tail -8
cd frontend && ./node_modules/.bin/tsc --noEmit -p tsconfig.app.json && ./node_modules/.bin/tsc --noEmit -p tsconfig.test.json
```

## §3 기존 시험 변경 허용 목록 (예외 행)

이 설계는 추가 전용이라 **기존 단언을 바꾸는 시험은 0개**를 목표로 한다. 아래는 (a) 건드리지 않고 통과해야 하는 시험(불변 증거), (b) 신규 추가 가능 파일, (c) 변경이 허용되는 예외 행이다. 목록 밖 파일의 기존 단언을 바꿔야 하면 run은 멈추고 blocker로 보고한다(SPEC 수정은 manager-spec 경유).

| 구분 | 파일 | 허용 | 바뀌는 단언(한 줄) |
|---|---|---|---|
| 불변 증거 | `tests/test_response_contract.py`, `test_sector_ranking_sectors_unify.py`, `test_sector_metrics.py`, `test_period_returns.py`, `test_rsr_m4_rs_med.py`, `test_universe.py`, `test_golden_baseline.py` | 변경 금지 | 없음 |
| 불변 증거 | `backend/tests/test_price_badges_api.py`(PBG_STRIP_KEYS), `test_value_leaders_api.py`(TV_STRIP_KEYS), `test_sector_explore_api.py`, `test_weak_base_api.py`, `test_stage_service.py`, `test_sector_detail_service.py` | 변경 금지 | 없음 (키 집합 단언이 기본 응답 불변의 증거) |
| 신규 | `tests/fixtures/golden/minor-groups/default-keysets.json` (run M0, 변경 전 코드로 캡처) | 추가 | 해당 없음 |
| 불변 증거 | `tests/fixtures/golden/pre-sector-ux/*` | 변경 금지(기준으로 쓰지 않음) | 없음 |
| 불변 증거 | 프론트 `SectorRankingTable*.test.tsx`, `SectorDetailPanel*.test.tsx`, `sectorPeriodToggle.test.tsx`, `StockTable*.test.tsx`, `StockExplorer*.test.tsx`, `api/__tests__/stage.test.ts`(`toHaveBeenCalledWith('/stage/overview')`), `ChartGrid/__tests__/sectorSegments.test.ts` | 변경 금지 | 없음 |
| 불변 증거(M0 대조 대상) | `frontend/src/contexts/__tests__/MarketContext.test.tsx`(`toHaveBeenCalledTimes(1)`), `AnalysisParamsContext.test.tsx`(`Object.keys` 포함 단언), `ContextBar.test.tsx` | 변경 금지, 새 의존성 때문에 실패하면 blocker | 없음(기본 `groupBy`가 `major`라 호출 횟수·키 포함 단언은 유지되어야 한다) |
| 예외(목 확장) | `components/common/__tests__/MetricTextParity.m7.test.tsx:30`, `SectorAnalysis/__tests__/BubbleChart.nav.test.tsx:41`, `SectorAnalysis/__tests__/RRGChart.m5.test.tsx:58`(AnalysisParamsContext를 `vi.mock`) | 목 반환값에 `groupBy: 'major'`, `setGroupBy: vi.fn()` 한 줄 추가 허용 | 단언은 그대로, 목 객체에 키 추가만 |
| 신규 | `tests/test_sector_group_by.py`, `backend/tests/test_group_by_api.py`, 프론트 `contexts/__tests__/groupBy.test.tsx`, `ChartGrid/__tests__/sectorSegments.minor.test.ts`, `SectorAnalysis/__tests__/SectorAnalysis.minor.test.tsx`, `ChartGrid/__tests__/ChartGrid.minor.test.tsx` | 추가 | 해당 없음 |
| 예외(조건부) | `frontend/src/components/StockExplorer/stockFilter.ts` 주석("중분류 분기 추가 금지") | 주석 한 줄 수정 | 번복을 가리키도록 문구 변경(시험 아님, 소스 주석) |
| 예외 | `CHANGELOG.md` | 항목 추가 | 해당 없음 |

M0에서 `grep -rn "sector_minor" frontend/src/components/StockExplorer/__tests__ backend/tests tests`로 위 "불변 증거" 목록을 다시 대조하고, 빠진 파일이 있으면 이 표에 한 줄 추가한다(manager-spec 경유).

## §4 추적 (REQ → AC)

| REQ | AC |
|---|---|
| 001 | 001, 002, 023 |
| 002 | 002, 003, 023 |
| 003 | 004 |
| 004 | 002, 024 |
| 005 | 005, 006 |
| 006 | 007, 008, 024 |
| 007 | 009 |
| 008 | 010 |
| 009 | 011 |
| 010 | 001, 008, 024 |
| 011 | 013 |
| 012 | 015, 016 |
| 013 | 014, 025 |
| 014 | 017, 018, 025 |
| 015 | 012, 018, 019 |
| 016 | 020 |
| 017 | 021 |
| 018 | 021, 022 |

## §5 확인하지 못한 것

- AC-SMG-011의 실제 비율(코드 없음 — M1에서 측정).
- AC-SMG-009의 라우트 형태(이름에 슬래시가 없다는 가정, M1 라우터 읽기로 확정).
- 전환 컨트롤의 정확한 JSX 위치(Sector Analysis 컨트롤 줄·Chart Grid 도구줄은 확정, 줄 번호는 M0).
- 사용자 결정 D1~D6이 다르면 AC-SMG-004(D1)·007(D2)·013(D3)·014(D4)·016(D5)를 고친다.
