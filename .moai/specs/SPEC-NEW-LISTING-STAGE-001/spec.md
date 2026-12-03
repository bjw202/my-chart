---
id: SPEC-NEW-LISTING-STAGE-001
title: "신규 상장주 포함 — 40주선이 없는 종목을 종목 응답에 넣고 Stage만 미분류(null)로 둔다"
version: "0.1.1"
status: in-progress
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v0.6.0 target"
module: "backend/services/stage_service.py, backend/schemas/stage.py, frontend/src/components/StockExplorer, frontend/src/types/stage.ts"
lifecycle: spec-anchored
tags: "new-listing, stage, unclassified, api-contract, nullable, stock-table"
tier: M
depends_on: [SPEC-NEW-LISTING-GAP-001, SPEC-SECTOR-AGGREGATION-001]
related_specs: [SPEC-SECTOR-UX-001, SPEC-PRICE-BADGES-001, SPEC-WEAK-BASE-LISTS-001]
---

# SPEC-NEW-LISTING-STAGE-001 — 신규 상장주 포함

> 칸반 카드 t49(웨이브 6, aside 리뷰 I21). 40주선(SMA40)이 없어 Stage를 분류할 수 없는 신규 상장 22종목이 `/api/stage/overview`의 `all_stocks`에서 통째로 빠져 있다. 거래대금·낙폭·과열 같은 다른 값은 계산되는데도 보이지 않는다. 이 SPEC은 그 종목을 목록에 넣고 **Stage만 비운다(null)**. API의 `stage` 형식(정수 → 정수 또는 null)이 바뀌는 계약 변경이다. 근거는 `research.md`.

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 |
|---|---|---|---|
| 0.1.0 | 2026-12-03 | jw | 초안. 사전 확인(research.md R1~R8). 사용자 결정 Q1~Q4가 plan.md "결정이 필요한 질문"에 열려 있고, 이 문서의 요구사항은 작업자 권장안을 전제로 쓰였다. 전제가 바뀌면 `[잠정 결정(권장안 채택·확인 대기)]` 표시된 요구사항만 바뀐다. |
| 0.1.1 | 2026-12-03 | jw | 사용자가 Q1~Q4를 권장안으로 확정(2026-12-03). `[사용자 확정 2026-12-03(권장안)]` 표시를 `[사용자 확정 2026-12-03(권장안)]`으로 갱신. 요구사항 본문·기대값은 그대로다. |

## 1. 배경과 문제

### 1.1 사전 확인으로 확정된 사실 (research.md)

1. 제외 지점은 `backend/services/stage_service.py:416-419`(`classify_stage_or_none`이 None이면 `continue`)다. 이유는 SPEC-SECTOR-AGGREGATION-001 REQ-SAG-023 시점의 스키마 제약("`StageStock.stage`가 필수 정수")이다(R1).
2. 운영 DB(주봉 2026-12-02)에서 분류 불가는 22종목이다. 전원 `SMA40` NULL, 16개만 `SMA10` 있음, 19개만 `CHG_1M` 있음, 22개 모두 `RS_12M` NULL + 거래량 > 0(R2).
3. 하단 "2537개 종목 검색됨"은 `/api/screen`(일봉 `stock_meta` 2,537행)의 모집단이고 `all_stocks`는 2,515다. 차이 22 = 이 22종목(R3).
4. 서버 분모(`distribution.total`, `by_sector[].total`, `stage2_pct`)는 분류 불가를 이미 올바르게 다루며 `all_stocks`와 무관하다. 포함해도 바뀌지 않는다(R6.3).
5. 종목 탐색 "미분류 22" 막대를 눌러도 표가 비어 있다(코드 추론, R4). 이 SPEC이 함께 해소한다.
6. 프런트에는 `stage_detail`이 null이면 TypeError(`StockTable.tsx:365`), `stage`가 null이면 "Snull"(`:418`) 같은 위험이 있다(R6.2).
7. RS 결측 사유(`rs_missing_reason`)는 t41이 이미 다룬다. 22종목은 전원 `insufficient_history`로 자동 분류되며 새 판정 코드가 필요 없다(R5).

## 2. 범위

### 2.1 In Scope

- `all_stocks`에서 분류 불가 종목 제외 분기 제거(후보 `stage2_candidates`는 해당 없음 — Stage 2 진입 조건이 분류를 전제).
- `StageStock.stage`·`stage_detail`을 null 허용으로, 새 선택 필드 `stage_missing_reason` 추가.
- 분류 불가 종목에서 거짓 0이 되는 `sma50`·`sma200`·`chg_1m`을 null로 내보내도록 완화.
- 프런트 타입, `StockTable`의 Stage 칸 표시·정렬, null 안전 처리.
- 계약 변경 공지(CHANGELOG, aside 연계 문구).

### 2.2 Out of Scope — 이 카드가 하지 않는 것

- Stage 분류기(`classify_stage`, `classify_stage_or_none`)와 판정 기준 변경. 40주선이 없으면 분류 불가라는 정의는 그대로다.
- 섹터 Stage 2 비율·시장 집계·`distribution`·`by_sector` 계산 변경(분모 불변이 요구사항이다).
- 섹터 평균 RS·버블·테마 표(t41의 알려진 제약 그대로).
- 30주선 Stage(t50), 중분류 그룹(t48). 같은 `stage_service.py`를 건드릴 수 있어 run 순서 t48 → t49 → t50(plan.md 수정 예정 파일 표 참조). **제약:** t50은 `classify_stage_or_none`의 null 규칙을 바꾸지 않는다. 바꾸면 이 SPEC의 사유·툴팁·`U_exp` 정의를 그 카드에서 다시 다룬다.
- 운영 DB·테마 캐시 쓰기, 서버 기동.

## 3. 요구사항 (GEARS)

### 3.1 서버·응답

- **REQ-NLS-001** The `all_stocks` 생성 shall 분류 불가(`classify_stage_or_none`이 `(None, None)`) 종목도 목록에 넣는다. 제외 분기(`stage_service.py:418-419`)를 제거한다. `stage2_candidates`는 바꾸지 않는다.
- **REQ-NLS-002** The 분류 불가 종목 shall `stage: null`, `stage_detail: null`로 내려간다. 0·빈 문자열·임의 Stage로 채우지 않는다.
- **REQ-NLS-003** The `StageStock` shall 선택 필드 `stage_missing_reason: Literal["insufficient_history"] | None`(기본 `null`)을 가진다. 분류 불가 종목(`SMA10` 또는 `SMA40` NULL)은 `insufficient_history`(주봉 이력 부족)이고 분류된 종목은 `null`이다. 값 집합은 후속 확장을 위해 Literal로 둔다. **[사용자 확정 2026-12-03(권장안) Q3]**
- **REQ-NLS-004** The `StageStock` 스키마 shall `stage: int | None`, `stage_detail: str | None`(기본값 없음 — 항상 명시), `sma50: float | None`, `sma200: float | None`, `chg_1m: float | None`으로 선언한다. 분류된 종목의 값은 지금과 같고, 분류 불가 종목만 값이 없을 때 `null`이다(`sma50`=10주선 값이 있으면 그 값, 없으면 null; `sma200`=null; `chg_1m`=`CHG_1M`이 NULL이면 null — 이 매핑은 분류 불가·분류 종목 구별 없이 모든 행에 적용하며, 2026-12-02 측정에서 분류된 종목 중 `CHG_1M` NULL은 0건이라 분류된 종목의 응답은 바뀌지 않는다). `rs_12m`은 t41 결정(Q5)대로 0.0을 유지한다. **[사용자 확정 2026-12-03(권장안) Q4]**
- **REQ-NLS-005** The 포함된 종목 shall `rs_missing_reason`(t41), 거래대금 지표·가격 구조 배지·약세·베이스 필드를 같은 주입 경로(`_apply_*`)로 받는다. 새 사유 판정 코드를 만들지 않는다.
- **REQ-NLS-006** The 변경 shall `distribution`·`by_sector`의 모든 값(`stage1..4`, `unclassified_count`, `total`)과 `stage2_pct`를 바꾸지 않는다. 불변식 `stage1+..+stage4+unclassified_count == total`은 유지된다. **[사용자 확정 2026-12-03(권장안) Q1: 분모 처리]**
- **REQ-NLS-007** The 시장 필터(`market=kospi|kosdaq`) shall 신규 상장 종목을 자기 시장 응답에만 포함한다. 응답 종목 수는 분류 가능 수 + `unclassified_count`와 같다.

### 3.2 프런트 계약·표시

- **REQ-NLS-008** The 프런트 타입 `Stage2Candidate` shall `stage: number | null`, `stage_detail: string | null`, `sma50`·`sma200`·`chg_1m: number | null`, 선택 필드 `stage_missing_reason?: 'insufficient_history' | null`을 가진다. "API always returns integer" 주석을 갱신한다.
- **REQ-NLS-009** The 종목 표 Stage 칸 shall `stage`가 null이면 `S{n}` 대신 `—`를 `stage-badge--unclassified` 클래스로 그리고, `title` 툴팁에 "주봉 이력이 부족해 Stage를 분류할 수 없습니다"를 단다(`SMA10`만 없는 행도 같은 문장으로 충분하다). "Snull"이 화면에 나오지 않는다. `★`(진입) 표지와 `stage_detail` 접근에서 TypeError가 나지 않는다. **[사용자 확정 2026-12-03(권장안) Q2]**
- **REQ-NLS-010** The 종목 표 정렬 shall Stage 열과 `chg_1m` 열 기준 정렬에서 값이 null인 행을 오름·내림 어느 방향에서도 **맨 뒤**로 보낸다(현행은 `a[sortKey] ?? ''`가 null을 0처럼 비교한다). 기본 정렬 키 `rs_12m`에서는 22종목이 `rs_12m = 0.0`(t41 유지)이라 내림차순 기본 화면의 맨 뒤쪽에, 오름차순에서는 맨 앞쪽에 모인다 — 이 값은 null이 아니므로 규칙 대상이 아니고 `rs_missing_reason` 칸이 사유를 보여 준다. **[사용자 확정 2026-12-03(권장안) Q2]**
- **REQ-NLS-011** The Stage 필터 shall 정수 필터(1~4)는 null 행을 제외하고, `'unclassified'`(분포 막대 "미분류")는 null 행만 통과시키며, 필터 없음은 모두 보인다. 현행 `stockFilter.ts` 술어를 바꾸지 않고 22행이 들어오는 것으로 "미분류" 막대가 비지 않게 된다. **[사용자 확정 2026-12-03(권장안) Q2]**
- **REQ-NLS-012** The `StockExplorer` 컨테이너 shall 응답의 `stage: null`·`stage_missing_reason`을 자르거나 바꾸지 않고 `StockTable`에 넘기고, 푸터·표 행 수가 응답 종목 수(분류 가능 + `unclassified_count`)와 일치하게 된다. 컨테이너를 그리는 시험이 확인한다.
- **REQ-NLS-013** The `ChartGrid`·`SectorComparePanel` 등 `all_stocks`의 `stage`를 읽는 다른 소비처 shall null을 받아도 tsc 오류 없이 기존 "—"/null 처리 경로로 동작한다.

### 3.3 불변·검증·공지

- **REQ-NLS-014** The 분류된 종목 응답 shall `stage_missing_reason: null` 추가 외에는 바뀌지 않고, 그 종목의 표 렌더(Stage 칸·배지·정렬 순서)는 바뀌지 않는다. 동결 픽스처(`tests/fixtures/frozen/aggregation-2026-08-11/weekly.db`)에는 분류 불가 24행이 있어 `all_stocks`가 24행 늘어난다. 그러므로 전 종목 순회·행 수·키 집합을 단언하는 기존 시험은 **분류된 종목 부분집합**(`stage is not None`)으로 좁히거나 24행을 허용하도록 변경 허용 목록(acceptance §C)에 올려 고친다. 동결 기준선을 응답 전체로 비교하는 시험(`PBG_STRIP_KEYS`·`TV_STRIP_KEYS`)은 새 키 제외 한 줄 추가에 더해 기준선에 없는 신규 포함 행을 비교에서 제외한다.
- **REQ-NLS-015** The 변경 shall 읽기 전용 라이브 대조(`mode=ro`)로 `all_stocks` 종목 집합 == 독립 SQL의 최신 주차 종목 집합(일봉 `stock_meta` 행 수와의 일치는 관측으로만 기록), `distribution`·`by_sector` 변경 전후 동일, `null`-stage 종목 집합 == 독립 SQL이 만든 분류 불가 집합(차집합 = ∅)을 확인한다. 개수(22, 2,537)는 DB 갱신으로 달라지므로 시험은 **집합 동치·불변식**을 단언한다.
- **REQ-NLS-016** The 변경 shall `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json` 오류 0건을 유지하고, 실패 집합이 회귀 기준선(실패 4·오류 52)과 같거나 줄어든다. API 계약 변경 공지로 CHANGELOG에 "`/api/stage/overview` `all_stocks[].stage`·`stage_detail`·`sma50`·`sma200`·`chg_1m` null 허용, `stage_missing_reason` 추가"를 적는다(sync 단계).

## 4. 확정된 결정 (사용자, 2026-12-03 — plan.md "결정이 필요한 질문")

| 번호 | 결정 | 작업자 권장안 |
|---|---|---|
| Q1 | 포함 종목이 섹터·시장 집계 분모에 들어가나 | 현행 유지: 분포·섹터 `total`은 이미 포함, Stage 2 비율은 분류 가능 종목만 분모. 서버 집계 값 불변 |
| Q2 | 화면 표시·정렬·필터 | "—" + 툴팁, Stage 정렬은 항상 맨 뒤, 정수 필터는 제외·"미분류" 막대는 해당 행만 |
| Q3 | 사유 필드 추가 여부·이름 | `stage_missing_reason` 추가(Literal 1값) |
| Q4 | 분류 불가 종목의 `sma50`·`sma200`·`chg_1m` | 거짓 0 대신 null (타입 `float | None` 변경) |

## 5. 위험

1. **API 계약 변경**: `stage`·`stage_detail`이 null이 될 수 있다. 정수를 가정하는 외부 소비자(aside 스킬, 사용자 스크립트)가 깨질 수 있다. aside는 `stage: null`(t49 이후)을 이미 기록했다(research.md R6.1). 공지는 CHANGELOG + 이 SPEC §6.
2. **프런트 TypeError**: `StockTable.tsx:365`가 가장 위험하다. 컨테이너를 그리는 시험이 null 행을 실제로 렌더해야 막힌다(acceptance §A.4).
3. **동결 픽스처·기준선 비교**: 동결 픽스처에 분류 불가 24행이 있어 `all_stocks`를 읽는 시험 9개(research R7 정정)가 영향을 받는다. `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 비교는 환경 변수가 있을 때만 돌고 skip은 통과로 세지 않는다(plan.md R-3, AC-NLS-004).
4. **같은 파일 겹침**: t48·t50이 `stage_service.py`를 건드린다. run 직렬 순서 t48 → t49 → t50, M0에서 병합된 main 기준으로 줄을 다시 읽는다.

## 6. 알려진 제약과 공지 문안

- 섹터 평균 RS·버블·테마 표는 이 종목을 새로 포함하지 않는다(해당 화면은 다른 API 경로). t41의 "RS 0 계산" 제약이 커지지 않는다.
- **공지 문안(CHANGELOG·aside 전달용):** `/api/stage/overview`의 `all_stocks`가 신규 상장 종목(40주선 없음)을 포함한다. 해당 종목은 `stage: null`, `stage_detail: null`, `stage_missing_reason: "insufficient_history"`이며 `sma50`/`sma200`/`chg_1m`은 값이 없으면 `null`이다. `distribution.unclassified_count`(= null-stage 종목 수)와 일치한다. 정수 Stage를 가정한 코드는 null 처리가 필요하다.
