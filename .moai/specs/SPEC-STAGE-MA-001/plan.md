# SPEC-STAGE-MA-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. plan 단계 산출물이며 코드를 바꾸지 않았다. **결정 D1~D7은 사용자 확정 2026-12-03(권장안)이다(`spec.md` §5).** run은 같은 웨이브의 t48 → t49 병합 뒤에 한다(선행 의존은 카드 수준이라 frontmatter `depends_on`에 못 적는다 — 카드에 SPEC id가 없음). 모든 파일·줄 사실은 병합 main 기준으로 M0에서 다시 확인한다(§G.1).

## §A 맥락

### A.1 목표

`spec.md` §1.3 참조. 요약: 분류기가 SMA40 대신 SMA30(+격자 16칸 기울기)을 읽는 선택 경로를 만들고, `/api/stage/overview?stage_ma=`로 노출하고, 전역 토글 하나로 세 화면이 같은 기준을 쓴다.

### A.2 Tier 판단 — M

- 새 소스 1(`my_chart/analysis/stage_ma.py`), 새 시험 파일 7, 수정 소스 약 14, 기존 시험 수정 예외 행 약 8(acceptance §2.3). REQ 15개·AC 16개로 Tier M 상한(16) 안.
- 새 하위 시스템 없음. Tier L(design.md)은 과하다.

### A.3 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|------|------|
| `my_chart/db/weekly.py`, `my_chart/price.py`, 운영 DB·테마 캐시 | D1 권장안은 적재·스키마 무변경(읽기 전용 질의). 운영 DB는 쓰지 않는다 |
| `my_chart/analysis/price_badges.py` | `_stage_basis`·`compute_price_badges`에 `ma_weeks` 선택 인자 추가만 허용(§C 6행). 나머지 함수 수정 없음 |
| `my_chart/analysis/sector_metrics.py`, `sector_advanced.py`, `backend/services/sector_detail_service.py`, `sector_ranking_service.py` | D2(a): 섹터 계열은 40주 고정. 기존 기울기 불일치(research §4.2)도 건드리지 않는다 |
| `classify_stage`·`classify_stage_or_none` 시그니처 | 호출처 6곳·시험 다수. 입력 dict 키(`SMA40`·`SMA40_slope`)에 30주 값을 넣는 방식으로 매개변수화한다 |
| `backend/services/screen_service.py`, `frontend/src/presets/*` | 프리셋 경로는 분류기와 무관 |
| `.claude/settings.json` | 금지 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | t48·t49와 같은 파일 수정(§C) | run 순서 t48→t49→t50, M0 재조회, 줄 수 최소 변경 |
| B2 | `fetchStageOverview` 계수·모의 시험(`StockExplorer.test.tsx:102,:142`, AC-DFR-003 계수 3) | 인자 선택, 40이면 쿼리 없음, 새 API 함수 금지 |
| B3 | 응답 키 집합 시험(`PBG_STRIP_KEYS`, `BASE_KEYS`, `TV_STRIP_KEYS`) | 루트 `stage_ma`를 예외 행으로 올림(acceptance §2.3) |
| B4 | 새 prop(`stageMa`)을 자식에만 시험하고 부모 배선을 놓침(웨이브 3 선례) | AC-S30-012·013은 부모 컨테이너(`StockExplorer`·`ChartGrid`·`MarketOverview`) 렌더로 판정 |
| B5 | 격자 "16칸 전"을 일수로 구현 | AC-S30-001이 위치 기준 vs 일수 기준이 갈리는 합성 격자로 고정 |
| B6 | 프런트 시험을 저장소 루트에서 돌리면 워크트리 시험까지 모음 | `npm --prefix frontend run test -- <패턴>` / `--root frontend`만 사용 |
| B7 | pytest가 `~/.goose-harness`를 건드림 | `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리 |
| B8 | 루트 `tsc -p .`는 빈 통과 | `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`, 기준선 0건 |
| B9 | 새 워크트리에서 python 실행 시 시스템 python은 `mplfinance`가 없다 | `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python` |

## §C 수정 예정 파일 (다른 카드와의 겹침)

범례: ★t48 = 중분류 그룹 카드, ★t49 = 신규 상장주 Stage null 카드가 같은 파일을 건드릴 가능성(카드 지시·계획 문서 근거). run 순서 t48→t49→t50이므로 t50은 마지막에 얹는다.

| # | 파일 | 새 파일? | 변경 | 겹침 |
|---|------|----------|------|------|
| 1 | `my_chart/analysis/stage_ma.py` | 새 | `prev_n_grid_date`(위치 기준 N칸 전), `load_sma30_by_date`/16칸 기울기 일괄 조회, 30주 분류 입력 보정 | — |
| 2 | `my_chart/analysis/stage_classifier.py` | | `_load_stocks_for_classification(conn, date, ma_weeks=40, grid_dates=None)`, `classify_all`·`screen_stage2_entry`에 `ma_weeks` 선택 인자(기본 40 = 현재 동작) | ★t49 (분류 불가 처리 `classify_stage_or_none`) |
| 3 | `backend/services/stage_service.py` | | `get_stage_overview(..., stage_ma=40)`: loader·후보에 전달, 응답 `stage_ma` 채움, `stage_basis`/`sma200` 값 | ★t48 (`:287` 섹터 키), ★t49 (`:415-419` Stage 없는 종목 제외) |
| 4 | `backend/routers/stage.py` | | 쿼리 `stage_ma: str = Query(default="40", pattern="^(30|40)$")` 후 `int()` 변환(범위 밖 422). `Literal[30,40]`은 FastAPI 0.133.1·pydantic 2.12.5에서 `?stage_ma=30`도 422로 거절해 쓰지 않는다(감사 프로브), 서비스로 전달 | — |
| 5 | `backend/schemas/stage.py` | | 응답 루트 `stage_ma: int = 40`, `StageBasisModel.ma_weeks` | ★t49 (`:129-130` stage 선택화), ★t48 (그룹 필드) |
| 6 | `my_chart/analysis/price_badges.py` | | `_stage_basis`·`compute_price_badges`에 `ma_weeks: int = 40` 선택 인자를 더한다(기본 40이면 현재와 같은 출력). 그 밖의 함수는 수정 없음, `fetch_sma30_by_name`은 읽기 재사용 | — |
| 7 | `frontend/src/types/stage.ts` | | `StageOverviewResponse.stage_ma`, `StageBasis.ma_weeks?: 30 \| 40`(부재 시 40으로 취급) | ★t49 (`:31` stage null) |
| 8 | `frontend/src/api/stage.ts` | | `fetchStageOverview(groupBy?: string\|null, stageMa?: 30\|40)` — M0 재확인: t48(66e293c 이후)이 첫 인자 `groupBy`를 이미 받았다. REQ-S30-012의 "기존 호출·시험 보존"(`fetchStageOverview('minor')` 형태, `api/__tests__/groupBy.test.ts:50-54`)에 따라 stageMa는 **두 번째** 인자로 추가한다(30일 때만 `stage_ma` 쿼리). | ★t48 (groupBy 인자) |
| 9 | `frontend/src/contexts/AnalysisParamsContext.tsx` | | `stageMa`·`setStageMa`·localStorage 저장·복원 | — |
| 10 | `frontend/src/components/StockExplorer/StockExplorer.tsx` | | `useAnalysisParams().stageMa` → 쿼리 키·`fetchStageOverview(stageMa)`, 토글을 분포 막대에 전달 | ★t48 (그룹 필터), ★t49 (null 처리) |
| 11 | `frontend/src/components/StockExplorer/StageDistributionBar.tsx` | | 헤더에 40주/30주 토글(선택 prop, 없으면 숨김) | — |
| 12 | `frontend/src/components/ChartGrid/ChartGrid.tsx` | | `fetchStageOverview(stageMa)`, 의존 배열에 `stageMa` | ★t49 (`stageMap` stage null) |
| 13 | `frontend/src/components/MarketOverview/MarketOverview.tsx` | | `fetchStageOverview(stageMa)` | — |
| 14 | `frontend/src/utils/priceBadges.ts` | | 근거 문구의 "40주선"을 `ma_weeks`로 | — |
| 15 | `CHANGELOG.md` | | sync가 쓴다 | — |
| 16 | 새 시험 파일 7개 | 새 | acceptance §2.1 | — |

## §D 마일스톤

| M | 내용 | 산출 |
|---|------|------|
| M0 | 병합 main(t48·t49 포함) 재조회: §C의 줄 번호·심볼, `StageStock.stage` null 형식, 기준선 재측정. 이 워크트리에는 `frontend/node_modules`가 없으므로 `npm --prefix frontend ci`를 먼저 실행한다 | progress §E.2 |
| M1 | 엔진 `stage_ma.py` + `stage_classifier` 매개변수화 (REQ-001·004~006·008·010). 기본 호출은 바이트 동일 | AC-S30-001·002·005·008 |
| M2 | 서비스·라우터·스키마 (REQ-001~003·007·009·011) | AC-S30-003·004·006·007·009 |
| M3 | 프런트 API·컨텍스트·타입 (REQ-012·013) | AC-S30-010·011 |
| M4 | 토글·세 화면 배선·라벨 (REQ-014·015) | AC-S30-012·013·014 |
| M5 | 전체 회귀·타입 검사 (AC-S30-015·016) | progress §E.3 |

각 AC는 "되돌림" 한 줄을 갖고, run은 그 줄을 되돌려 RED를 직접 관측한 뒤 복구해 GREEN을 확인하고 원문을 `progress.md` §E.2에 남긴다(교훈 #9).

### D.3 기존 시험 영향 조사 방법 (plan에서 실행한 것)

`grep -rlE "classify_stage|_load_stocks_for_classification|get_stage_overview|stage_service|/stage/overview|stage_basis|classify_all|screen_stage2_entry" backend/tests tests` → 20개 파일, 프런트 `grep -rlE "fetchStageOverview|api/stage|stage_detail|stageFilter|classify" frontend/src --include='*.test.ts' --include='*.test.tsx'` → 35개 파일. 개별 분류는 acceptance §2.3.

## §G 결정과 근거

### G.1 M0 재확인 조항 (웨이브 직렬 전제)

run 첫 마일스톤 M0은 t48·t49가 병합된 main에서 다음을 다시 읽고 `progress.md` §E.2에 차이를 적는다. 읽기 전에는 코드를 고치지 않는다.

1. §C 표의 모든 파일·줄·심볼(특히 `stage_service.py`의 Stage 없는 종목 처리, `schemas/stage.py`의 `stage` 필드 형식, `types/stage.ts:31`).
2. `StageStock.stage`가 t49 이후 `int | null`인지, 분류 불가의 표현(null/사유 필드)이 무엇인지 — REQ-S30-006이 그 형식을 따른다.
3. t48이 `get_stage_overview` 시그니처나 `StockExplorer`의 쿼리 키를 바꿨는지.
4. 회귀 기준선 재측정(§acceptance AC-S30-016의 명령).
5. `weekly.py:76-78` 스키마 사실과 운영 DB SMA30 열 존재(읽기 전용)가 그대로인지.

### G.2 결정 근거 요약

- D1(a): 열 추가는 `_REQUIRED_COLS` 스키마 감지로 DROP→전체 재수집(research §2). 응답 단계 계산은 날짜 2회 조회(기준일·16칸 전)로 끝난다.
- D2(a): 분류 입력 loader가 3곳이고 섹터 계열은 기울기 식이 다르다(research §4.2, 46/2515). 전역 전환은 그 정리를 같이 요구한다.
- D3(a): 두 값 동시 응답은 분포·섹터별·후보·정렬·필터를 두 벌로 만든다.
- D4(a): 세 호출처가 같은 함수를 쓴다(research §4.3). 화면마다 다르면 차트 셀 배지와 표의 Stage가 어긋난다.
- D5(a): 한 벌 분류기 유지. 실측 +150 Stage 2는 사용자가 알아야 할 사실이라 spec §5에 적었다.
- D7(a): 30주 기울기는 상장 46주 이상이 필요해 3종목이 탈락하고(40주에서는 분류됨), SMA30만 있는 11종목은 어느 쪽이든 분류 불가다. 기울기 NULL을 0.0으로 접는 40주 쪽 비대칭(24종목)은 30주가 이어받지 않는다.

### G.3 사용자에게 필요한 결정 (worker_done 전달용)

spec §5의 D1~D7 표가 선택지·권장안·전제조건의 SSOT다.
