# SPEC-SECTOR-MINOR-GROUPS-001 설계

> 조사 증거는 `research.md`. 이 문서는 구조 결정만 적는다. 사용자 결정 D1~D6은 `spec.md` §2 — 아래는 권장안 기준.

## 1. 한 줄 요약

그룹 키를 만드는 함수 하나(`_load_registry_mapping`)에 "단위" 인자를 주고, 요청이 단위를 정하며(쿼리 매개변수 `group_by`, 기본 `major`), 화면은 전역 상태 하나로 그 매개변수를 정한다. 집계 알고리즘·벤치마크·응답 스키마의 기존 필드는 건드리지 않는다.

## 2. 서버

### 2.1 단위 선택자 (REQ-SMG-002)

```
_load_registry_mapping(registry_path=None, level="major")   # "major" | "minor"
  → ({그룹이름: [종목]}, {종목: 시장})                     # level 에 따라 산업명(대) 또는 산업명(중) 사용
```

- **공유 입력도 단위를 받는다(감사 D1)**: `build_shared_inputs(weekly_db, daily_db, as_of, group_level="major")`가 `registry_mapping=_load_registry_mapping(None, level=group_level)`로 만들도록 바꾼다(`sector_metrics.py:753`). 이 함수는 기간(`period`)을 지정한 표 경로 — 라우트 기본값 `period="1m"` — 에서 항상 쓰이고(`sector_ranking_service.py:173`), `compute_group_universe`(`:775-776`)·`_compute_sector_aggregates_core`(`:860-861`)는 `shared`가 있으면 단위 인자를 보지 않고 `shared.registry_mapping`을 쓴다. `get_sector_ranking`은 세 집계 호출과 `build_shared_inputs`에 같은 `group_level`을 넘긴다. 모듈 캐시(`get_sector_registry`)와 기본값 `"major"`는 그대로. `_SharedInputs`에는 `group_level: str = "major"` 필드를 더한다(기본값이 있어 `_SharedInputs(...)`를 직접 만드는 `sector_metrics.py:1095-1098`·`sector_advanced.py:997-1000`은 인자 변경 없음). `compute_group_universe`·`_compute_sector_aggregates_core`는 `shared.group_level != group_level`이면 `ValueError`를 낸다 — 한 단위로 만든 공유 입력이 다른 단위 호출과 섞이는 일을 관측 가능하게 한다. `_load_registry_mapping` 호출 지점: `sector_metrics.py:753/776/861/1098`, `sector_advanced.py:1000`(가격지수 경로, 대분류 유지).
- `compute_sector_aggregates`·`compute_group_universe`·`compute_tv_snapshot`에 `group_level: str = "major"` 인자를 더해 `_load_registry_mapping(…, level=group_level)`로 전달한다. 이름 외에 집계 내부는 그대로(키는 불투명한 문자열).
- 벤치마크: `all_members`는 그룹 합집합이라 `group_level` 불변(research §2). AC-SMG-003이 대분류/중분류에서 벤치마크 수익률이 같음을 단언한다.
- 5개 미만(D1=A): 코드 변경 없음. `apply_min_members=True`가 기본이라 중분류도 `ExcludedSector(name, "insufficient_members", n)`로 `excluded[]`에 들어간다.

### 2.2 엔드포인트별 변경 (D4=A)

| 엔드포인트 | 변경 | 기본 응답 |
|---|---|---|
| `GET /api/sectors/ranking` | `group_by: str = Query("major", pattern="^(major\|minor)$")` → `get_sector_ranking(group_by=…)` → `build_shared_inputs`·집계·`compute_group_universe`·`apply_sector_rs_1m`·`_apply_tv_fields`에 같은 단위를 전달. `minor`일 때만 응답에 `group_by`·각 항목 `parent_major` 추가(아래 §2.2.1) | 불변(새 키 없음) |
| `GET /api/stage/overview` | `group_by` 동일. `minor`일 때 `_apply_tv_fields`의 `compute_tv_snapshot(group_level="minor")` → 종목별 `tv_*` 3필드가 중분류 기준. `by_sector`·`sector_major`·`weight_in_sector`는 대분류 유지 | 불변 |
| `GET /api/sectors/{name}/detail` | `group_by=minor`이면 `WHERE sector_minor = ?`, `sub_sectors=[]`, 상위 종목 5개 | 불변 |
| `POST /api/screen` | `ScreenRequest.sector_minors: list[str] = []` → `sector_minor IN (…)` (`sectors`와 AND) | 불변(빈 목록은 조건 없음) |

#### 2.2.1 기본 응답 키 불변 메커니즘 (감사 D3)

응답 모델(`SectorRankItem`·`SectorAggregateModel`·`StageOverviewResponse` 등)은 선택 필드를 값이 없어도 `null` 키로 내보낸다(`exclude_none`이 없다). 그래서 모델에 `parent_major: str | None = None`을 더하면 기본 응답에도 `null` 키가 생겨 키 집합 시험이 깨진다. 따라서 **기본 응답 모델 클래스는 필드를 새로 선언하지 않는다.** `group_by=minor`일 때만 라우터가 기본 모델의 `jsonable_encoder` 결과 dict에 `group_by`와 항목별 `parent_major`(서비스가 `{중분류: 대분류}` 사전으로 돌려준다)를 더해 `JSONResponse`로 반환한다. `response_model=`은 기본 모델 그대로(OpenAPI 문서에는 minor 전용 키가 안 보인다 — 허용). 전역 `exclude_none`은 쓰지 않는다(기존 null 키 `weak_base` 등이 사라지기 때문). 기본 경로 불변은 AC-SMG-024(원 JSON 키 집합을 골든과 비교)가 증명한다. 기존 STRIP_KEYS 시험은 수정하지 않는다.

`parent_major` 공급(감사 D3): `get_sector_ranking`의 반환형(`SectorRankingResponse`)은 바꾸지 않는다(기존 시험 7개 파일이 호출). 대신 별도 함수 `get_group_parent_map(level)`(레지스트리에서 `{중분류: 대분류}`를 만드는 읽기 전용 함수, 모듈 캐시 레지스트리 사용)를 `sector_ranking_service.py`에 두고, `group_by=minor`일 때 라우터가 호출한다. 라우터의 `jsonable_encoder`+`JSONResponse` 조립은 기존 503 `try`(`sectors.py:55-68`) 안에 둬서 실패가 기존 오류 응답으로 이어지게 한다. 중분류↔대분류는 N:1이다(research §1 "여러 대분류에 걸친 중분류 0개").

### 2.3 성능 (REQ-SMG-009)

- 요청당 계산은 한 단위만. 기본 경로는 코드 경로가 새로 늘지 않는다(`level="major"` 분기만 추가).
- 중분류 경로의 추가 비용: `_aggregate_members` 호출 29→161회(종목 합계 동일, 종목당 일은 같음), `rank_change`용 기준일 재집계도 같은 단위로 1회. 병목은 주봉·일봉 읽기(종목 수 비례)라 대분류와 같은 규모일 것으로 가정한다(측정 전, R1).
- `apply_sector_rs_1m`의 `weak_base.sector_rs_1m_fields`는 `members_by_sector` 이름 키만 쓰므로 변경 없음.

### 2.4 이름 충돌

중분류 7개가 대분류와 같은 이름(PCB·방산·전문서비스·조선·지주사·철강·통신). 한 응답은 한 단위만 담으므로 서버에서 충돌이 없다. 프론트는 단위별 응답을 따로 보관하고(캐시 키에 단위 포함) 전환 시 선택 상태를 초기화한다(REQ-SMG-014).

## 3. 프론트엔드

### 3.1 전역 상태 (REQ-SMG-011, D3=A)

`AnalysisParamsContext`에 `groupBy: 'major' | 'minor'`(기본 `'major'`)와 `setGroupBy`. `MarketContext`가 market·period처럼 ref로 읽어 단위 변경 시 `fetchSectorRanking(market, period, groupBy)`를 다시 부른다. 읽기전용 계약 필드(`asOfDate` 등)는 건드리지 않는다. 컨트롤 위치(감사 D5, 코드로 확인한 사실): 시장·기간 토글은 Sector Analysis 탭 안에만 있다(`SectorAnalysis.tsx:73/200/237/249-258`). `ChartGrid`는 `sectorRanking`을 prop으로만 받고(`ChartGrid.tsx:96/533`, `AppContent.tsx:128`) 토글이 없다. 그래서 전환 컨트롤은 **두 곳**에 두고 같은 전역 상태에 묶는다: Sector Analysis 컨트롤 줄(시장·기간 옆, 이 컴포넌트는 `useAnalysisParams()`를 직접 읽는다)과 Chart Grid 도구줄(`sector-jump-select` 옆, `ChartGrid.tsx:496-506` 근처). **Chart Grid는 props만 쓴다(감사 D5)**: `AppContent.tsx:63-66`이 "ChartGrid는 `useMarket()`/`useAnalysisParams()`/`useScreen()`을 호출하지 않는다"(공급자 없이 렌더하는 기존 시험이 throw하지 않게)고 못박았고 `ChartGrid`는 `React.memo`다. 따라서 `AppContent`가 `useAnalysisParams()`로 `groupBy`와 `setGroupBy`를 읽어 `groupBy`(원시값)와 안정적인 콜백 `onGroupByChange`를 `ChartGrid` props로 내려준다. 두 prop은 선택이며 기본값은 `'major'`/no-op이라 공급자 없는 기존 시험은 그대로 통과한다. `ChartGrid.tsx:133` 조회 effect는 `groupBy` prop에 의존한다.

### 3.2 API 층 (REQ-SMG-013)

`fetchSectorRanking`·`fetchStageOverview`(지금은 인자 없음, `api/stage.ts:7`)·`fetchSectorDetail`에 선택 인자 `groupBy`.


**소비자별 처리(감사 D4)**:

| 소비자 | 처리 |
|---|---|
| `ChartGrid.tsx:133` 원시 `useEffect` 조회(비교 표 `tvShareInGroup` 등) | `groupBy`를 넘기고 effect 의존성에 추가(`dataVersion`과 함께) |
| `StockExplorer.tsx:44-49` `useQuery(buildQueryKey('stage-overview', {}))` | 키를 `{ groupBy }`로 바꾸고 `groupBy`를 넘긴다 |
| `MarketOverview.tsx:35` | `distribution.stage2`만 읽으므로 변경 없음 |
| `SectorDetailPanel.tsx:75-77` `buildQueryKey('sector-detail', { sector: sector.name })` | 키를 `{ sector: sector.name, groupBy }`로 바꾼다(대·중 이름 충돌 7개) |
| `MarketContext.tsx` | `fetchSectorRanking(market, period, groupBy)` 재조회 effect에 `groupBy` 의존성 |

`'major'`/미지정이면 쿼리에 싣지 않는다(기존 URL 그대로). `ScreenRequest`에 선택 필드 `sector_minors`(빈 목록이면 전송 생략).

### 3.3 Sector Analysis (REQ-SMG-012, D5=A)

- 순위 표·상세 패널: 응답이 이미 단위 중립 형태(`name`, 지표)라 행 렌더링은 거의 그대로. 중분류 모드에서 이름 옆에 `parent_major`를 흐린 글씨로 붙인다.
- RRG·섹터 버블·트리맵·Bump: 중분류 모드에서 비활성+"대분류 전용" 안내(숨기지 않아 전환 이유가 보이게 한다).

### 3.4 Chart Grid (REQ-SMG-015~017)

핵심은 `sectorSegments.ts`의 키 함수 하나다.

```ts
export type GroupLevel = 'major' | 'minor'
export function sectorKeyOf(stock, level: GroupLevel = 'major'): string  // minor: stock.sector_minor || '기타'
deriveSectorSegments(stocks, level = 'major')
deriveSectorJumpOptions(stocks, level = 'major')
```

- 기본 인자 `'major'`로 기존 시험·호출 불변. `ChartGrid`가 `groupBy`를 받아 `deriveSectorSegments`·`deriveSectorJumpOptions`·비교 행 필터(`ChartGrid.tsx:295`)에 넘긴다.
- 띠 칩 지표: `ranking.sectors.find(name)` 조인은 그대로이고, 중분류 모드에서는 상위가 **중분류 랭킹 응답**을 `sectorRanking` prop으로 내려준다. 조인 실패(5개 미만으로 제외된 중분류) 칩은 기존 "—"+툴팁 경로를 쓰되 사유 문구를 "구성종목 5개 미만"으로(D1=A).
- `SectorComparePanel`은 `sector` 문자열과 행만 받으므로 변경 없음(캡션에 단위가 드러나게 호출부에서 이름만 전달).
- t43 보존: `jumpedSector`·페이지 ref는 대분류 모드에서 지금과 같다. 단위 전환 때만 `useEffect([groupBy])`로 초기화(REQ-SMG-014).
- 필터("섹터만 보기"): `onSectorFilter(sector)` → 상위에서 단위에 따라 `selectedSector`(대분류 이름) 또는 중분류 필터 상태를 정한다. `stockFilter.ts`에 `sectorLevel` 인자 추가(기본 `'major'`), `StockTable`에 선택 prop `sectorLevel`. 서버 요청은 `sector_minors`.
- 구간 연속성의 출처(감사 D2): Chart Grid가 그리는 종목 목록은 `useScreen().results`(`AppContent.tsx:31`, `/api/screen`)다. `screen_service.py:247-252`가 행을 `bucket = "대 > 중"`(`:247-248`)으로 묶어 `sorted(sector_map.items())`로 내보내고, 프론트가 `results.sectors.flatMap(s => s.stocks)`(`AppContent.tsx:54`)로 펼친다. 중분류는 한 대분류에만 속하므로(research §1) 각 중분류는 구조상 연속하다. SQL `ORDER BY sector_major, sector_minor, market_cap DESC`(`:193`)는 버킷 안 순서만 정한다. `/api/stage/overview`(`stage_service.py`)에는 정렬이 없고 Chart Grid는 그 응답을 코드별 map으로만 쓴다. AC-SMG-012가 버킷 키를 시험한다(R5).

### 3.5 `by_sector`가 대분류로 남는 결과

`StockExplorer.tsx:148-149`는 `by_sector.find(s => s.sector === sectorFilter)`로 헤더 분포를 읽는다. 중분류 이름은 여기서 못 찾으므로 중분류 모드에서는 이 조회를 건너뛰고 필터된 행 수로 대체한다(REQ-SMG-016). `by_sector`의 중분류화는 범위 밖.

## 4. 대안과 기각 이유

| 대안 | 기각 이유 |
|---|---|
| 두 단위 값을 항상 함께 응답(D4=B) | 랭킹 요청당 계산 약 2배(≈8초 vs 4초), `/api/stage/overview` 4.4MB에 종목당 필드 추가, 키 집합 단언 시험 4종과 aside 스킬 응답이 바뀐다 |
| 화면별 독립 전환(D3=B) | 띠 지표(랭킹)와 표(종목) 단위가 어긋날 수 있고, 한 화면의 두 컨트롤을 사용자가 따로 맞춰야 한다 |
| 5개 미만을 대분류로 합침(D1=C) | 합쳐진 그룹은 "중분류 순위"에서 의미가 없는 혼합 그룹이 되어 이 카드가 풀려는 혼합 문제를 되살린다 |
| 5개 미만도 표시하되 지표 결측(D1=B) | 순위(rank) 대상이 아닌 행이 표에 섞이고 정렬·대장 마커 규칙이 달라진다. 대분류와 다른 규칙을 새로 만들어야 한다 |
| RRG·버블·트리맵 중분류 계산(D5=B) | 가격지수 경로가 따로라 계산·검증 범위가 이 카드의 두 배 이상. 후속 카드로 분리 |

## 5. 위험 요약

R1 응답 시간(측정 전), R2 시장 필터에서 5개 미만 비율(KOSPI 55%), R3 같은 웨이브 병합 충돌(`stage_service.py`), R4 이름 충돌 7개, R5 구간 연속성(`/api/screen` 버킷) — `spec.md` §6.
