# SPEC-SECTOR-MINOR-GROUPS-001 실행 계획

> 요구사항은 `spec.md`, 설계는 `design.md`, 증거는 `research.md`, 인수 기준은 `acceptance.md`. 결정 D1~D6은 사용자 확정 전이며 아래는 작업자 권장안 기준이다.

## §A 맥락

### A.1 목표

그룹 단위(대분류 29 / 중분류 161)를 요청이 고르게 하고(`group_by`), 화면은 전역 상태 하나로 그 값을 정한다. 기본(대분류) 응답은 키·값 불변.

### A.2 Tier 판단 — L

서브시스템 3개(분석 엔진·백엔드 API·프론트 두 화면), 마일스톤 3개 이상, 변경 파일 10개 이상, 같은 웨이브 카드(t49·t50)와 파일이 겹침. 감사 통과선 0.85.

### A.3 PRESERVE (바꾸지 않는 것)

- 기본 요청의 응답 키·값(M0에서 변경 전 코드로 새로 캡처한 키 집합 `tests/fixtures/golden/minor-groups/default-keysets.json` + 키 집합 단언 시험 4종. 2026-08-11 캡처 `pre-sector-ux` 골든은 이후 추가된 필드가 없어 기준으로 쓰지 않는다).
- 집계 알고리즘 본체(`_compute_sector_aggregates_core`, `_aggregate_members`, `compute_group_metrics`, `apply_sector_rs_1m`) — 키 불투명성 유지.
- 벤치마크 계산(전체 유니버스).
- t43 동작(점프 섹터 기억 F20, 셀 머리글 두 줄, 비교 표 열·정렬 I18) — 대분류 모드에서.
- `by_sector`·`weight_in_sector`(대분류 유지), RRG·버블·트리맵·Bump 경로(`sector_advanced.py`).
- 옛 SPEC 문서(SPEC-SECTOR-UX-001 등) — 수정하지 않는다.
- 운영 DB·레지스트리·sectormap 데이터.

## §B 알려진 위험

| ID | 위험 | 대응 |
|---|---|---|
| R1 | 중분류 랭킹 응답 시간 미측정(대분류 약 4초) | M1에서 합성이 아닌 라이브 읽기 전용 측정, AC-SMG-011 상한 1.3배 |
| R2 | 시장 필터 시 5개 미만 중분류 비율(KOSPI 55%) | D1 결정에 수치 제시; 표 하단 "제외 N개" 안내 |
| R3 | t49·t50과 `stage_service.py` 등 병합 충돌 | run 직렬 t48→t49→t50, M0 재조회 조항(§G.1) |
| R4 | 대·중 이름 충돌 7개 | 단일 단위 응답 + 전환 시 선택 초기화, AC-SMG-018 |
| R5 | 중분류 구간 연속성은 `/api/screen`의 `"대 > 중"` 버킷(`screen_service.py:247-252`)과 `AppContent.tsx:54` 평탄화에 기댄다 | 버킷 키·연속성 단언 AC-SMG-012 |
| R6 | `StockExplorer.tsx` 섹터 헤더가 `by_sector`를 이름으로 조회 | 중분류 모드 분기, AC-SMG-020 |

## §C 수정 예정 파일 (다른 카드와의 겹침 표시)

겹침 열: ⚠ = t49(신규 상장주)·t50(30주선 Stage)도 만질 가능성이 높은 파일 / ○ = 가능성 낮음 / — = 이 카드만.

### C.1 표

| 파일 | 변경 | 마일스톤 | 겹침 |
|---|---|---|---|
| `my_chart/analysis/sector_metrics.py` | `_load_registry_mapping(level)`, **`build_shared_inputs`/`_SharedInputs`에 `group_level`**(`:753`, 감사 D1), `compute_sector_aggregates`·`compute_group_universe`에 `group_level` | M1 | ○ (t50이 Stage 계산을 바꾸면 인접) |
| `my_chart/analysis/trading_value_metrics.py` | `compute_tv_snapshot(group_level)` 전달 | M1 | — |
| `backend/services/sector_ranking_service.py` | `group_by`를 `build_shared_inputs`(`:173`)·집계 세 호출에 전달, `{중분류: 대분류}` 사전 반환 | M1 | ○ |
| `backend/services/stage_service.py` | `get_stage_overview(group_by)` → `_apply_tv_fields` 단위 전달 | M1 | ⚠ (t49·t50 모두 가능, 가장 위험) |
| `backend/services/sector_detail_service.py` | `group_by=minor` 분기 | M1 | — |
| `backend/services/screen_service.py` | `sector_minors IN` | M1 | — |
| `backend/routers/sectors.py`, `backend/routers/stage.py` | `group_by` 쿼리 매개변수, minor일 때만 `JSONResponse`에 `group_by`·`parent_major` 추가(design §2.2.1) | M1 | ⚠ (`stage.py`) |
| `backend/schemas/screen.py` | 선택 필드 `sector_minors`(요청 모델이라 응답 키 불변) | M1 | — |
| `backend/schemas/sector.py`, `backend/schemas/stage.py` | **변경 없음**(응답 모델에 새 필드를 선언하지 않는다 — 기본 응답에 null 키가 생기기 때문, design §2.2.1) | — | ⚠ (t49가 `stage.py` 변경) |
| `frontend/src/contexts/AnalysisParamsContext.tsx` | `groupBy`·`setGroupBy` | M2 | — |
| `frontend/src/contexts/MarketContext.tsx` | `groupBy` ref 재조회 | M2 | — |
| `frontend/src/components/StockExplorer/StockExplorer.tsx`(`:44-49` 질의 키) , `frontend/src/components/SectorAnalysis/SectorDetailPanel.tsx`(`:75-77` 질의 키) | 질의 키에 `groupBy` | M2·M3 | ⚠ (`StockExplorer.tsx`) |
| `frontend/src/api/market.ts`, `frontend/src/api/stage.ts`(및 detail·screen 호출부) | 선택 인자 `groupBy` | M2 | ⚠ (`stage.ts`) |
| `frontend/src/types/market.ts`, `types/stage.ts`, `types/filter.ts` | 선택 필드 추가 | M2 | ⚠ (`stage.ts`) |
| `frontend/src/components/SectorAnalysis/SectorAnalysis.tsx`, `SectorRankingTable.tsx`, 상세 패널, 탭 비활성 안내 | 중분류 행 표시 + 대분류 전용 뷰 비활성 | M2 | — |
| 전환 컨트롤: Sector Analysis 컨트롤 줄(`SectorAnalysis.tsx` 시장·기간 토글 옆)과 Chart Grid 도구줄 | 토글 2곳(같은 상태) | M2·M3 | — |
| `frontend/src/components/ChartGrid/sectorSegments.ts`, `ChartGrid.tsx`(`:133` 조회 effect·도구줄 토글·초기화), `SectorStrip.tsx` | `level` 인자, 상태 초기화, 칩 지표 조인 | M3 | ⚠ (`ChartGrid.tsx` — t49가 `stageMap` 값 타입 최소 수정 가능) |
| `frontend/src/components/StockExplorer/stockFilter.ts`, `StockTable.tsx`, `StockExplorer.tsx` | 중분류 필터·헤더 분기 | M3 | ⚠ (`StockExplorer.tsx`·`StockTable.tsx`, t49 열 추가 가능) |
| `frontend/src/AppContent.tsx` | `useAnalysisParams()`로 읽은 `groupBy`·`setGroupBy`를 `ChartGrid`에 props(`groupBy`, `onGroupByChange`)로 전달(ChartGrid는 컨텍스트 훅을 호출하지 않는다 — `AppContent.tsx:63-66`) | M3 | ○ |
| 시험 신규·수정(acceptance §3) + `CHANGELOG.md` | | M1~M3 | ⚠ (`backend/tests/test_price_badges_api.py`·`test_value_leaders_api.py`의 STRIP_KEYS는 t49가 한 줄 추가 — t48은 건드리지 않는다) |
| `docs/sector-ux/01-data-contract.md` §8.5·O-9 | 이 SPEC은 갱신하지 않고 낡은 채로 둔다(옛 SPEC 완료본과 같은 취급). 후속 sync에서 manager-docs가 결정 | — | — |

### C.2 run 순서

t48 → t49 → t50 직렬(같은 웨이브가 `stage_service.py`를 만짐). t48은 `stage_service.py`에 단위 전달 한 곳만 더해 충돌 면적을 줄인다. t50의 겹침 표시는 t50 SPEC이 아직 없어 **확인하지 못했다**(가능성 판단).

## §D 마일스톤

| M | 내용 | 독립 병합 | 선행 |
|---|---|---|---|
| M0 | 병합된 main 기준 파일·줄 다시 읽기, 응답 시간 기준선 재측정, 회귀 기준선 재측정(기본 체크아웃의 `t46-fail-set.txt` 존재·56줄·해시 기록), **변경 전 코드로 기본 응답 키 집합 캡처**(합성 DB 픽스처에서 `/api/sectors/ranking`·`/api/stage/overview` 두 응답의 객체별 키 집합을 `tests/fixtures/golden/minor-groups/default-keysets.json`에 저장 — AC-SMG-008·024의 기준) | — | — |
| M1 | 서버: `group_by`(ranking·overview·detail), `sector_minors`, 응답 필드, 시험 | 가능(추가 전용·기본 불변) | M0 |
| M2 | 프론트: 전역 상태·API·Sector Analysis 중분류 표·상세·대분류 전용 뷰 안내 | M1 병합 후 | M1 |
| M3 | 프론트: Chart Grid 띠·점프·비교·섹터만 보기·상태 초기화·필터 헤더 | M2 병합 후 | M2 |

각 마일스톤 끝에 타입 검사 두 설정 오류 0, 실패 집합 ≤ 기준선, 되돌림 RED 관측을 `progress.md`에 기록.

## §E 시험 전략 요약

- 서버: 합성 주봉·일봉 DB 픽스처(기존 `tests/test_sector_aggregation.py` 방식)로 대·중 키가 다른 소규모 유니버스를 만든다. 기본 응답 불변은 M0 캡처 키 집합과 기존 키 집합 시험이 기계적으로 보증.
- 프론트: `sectorSegments`는 순수 함수 시험, `ChartGrid`·`SectorAnalysis`는 부모 컨테이너 렌더 시험(새 prop을 연결한 부모를 실제로 렌더).
- 응답 시간: 라이브 읽기 전용 측정 값을 `progress.md`에 기록(시험 수치 아님, 비율 판정).

## §F 선행 조건

- 사용자 결정 D1~D6 확정(특히 D1 5개 미만, D2 단위 추종).
- t43·t45·t46 병합 상태(main 32c8772) 확인.

## §G 확정 결정

**사용자 확정 2026-12-03 — D1~D6 모두 권장안 A.**

- D1: 5개 미만 중분류 집계 제외 + `excluded[]` 사유 표시(AG-5 같은 규칙).
- D2: 종목 그룹 순위·대장이 `group_by` 전환을 따른다.
- D3: 전역 상태 하나(`AnalysisParamsContext`), 기본 대분류, 비저장.
- D4: `group_by=major|minor` 쿼리 매개변수, 기본 응답 키·값 불변.
- D5: RRG·섹터 버블·트리맵·Bump는 중분류 모드에서 비활성 + "대분류 전용" 안내.
- D6: M1 서버 → M2 Sector Analysis + 전역 상태 → M3 Chart Grid.

### §G.2 M0 병합 main 재확인 (2026-12-03, run 실행 기록)

병합 실행: `git merge main` → main **7eb2796**(t43·t44·t45·t46 병합분) 수신, 머지 커밋 **aab77a9**, 충돌 없음. 병합 main 기준으로 plan §C.1의 줄 인용을 재확인했다 — **전부 현재와 일치**(`sector_metrics.py:753/776/861/1095-1098`, `sector_ranking_service.py:173`, `sector_advanced.py:997-1000`, `ChartGrid.tsx:114/115/133/225-229/278-280/295/96/533`, `SectorStrip.tsx:115`, `SectorComparePanel.tsx:38-41/182`, `StockExplorer.tsx:44-49/148-149`, `SectorDetailPanel.tsx:75-77`, `AppContent.tsx:31/54/63-66/128`, `sectorSegments.ts:35/41/59`, `stockFilter.ts:16/50`, `stage_service.py:287`, `screen_service.py:193/247`). t44가 바꾼 `SectorRankingTable.tsx`는 plan이 줄 인용을 두지 않았다(인용 불필요 확인). 달라진 사실은 `progress.md`에 명령·출력으로 남긴다.

## §H 확인하지 못한 것

- 중분류 요청의 실제 응답 시간(M1 측정 전).
- 유효 유니버스 적용 후 5개 미만 중분류 수(research §7은 상한).
- 전환 컨트롤을 놓을 컴포넌트(M0에서 확정).
- t49·t50이 실제로 건드리는 줄(겹침 표시는 가능성 판단).
- 사용자 결정 D1~D6.
