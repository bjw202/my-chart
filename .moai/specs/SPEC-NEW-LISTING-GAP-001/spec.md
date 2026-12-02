---
id: SPEC-NEW-LISTING-GAP-001
title: "신규 상장 결측 — 52주 고점·RS 등급이 비어 있는 종목에 값이 없는 사유를 종목 표에 보여 준다"
version: "0.2.0"
status: in-progress
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v0.6.0 target"
module: "backend/services/stage_service.py, backend/schemas/stage.py, frontend/src/components/StockExplorer, frontend/src/types/stage.ts"
lifecycle: spec-anchored
tags: "new-listing, missing-value, rs-rating, high52w, stage, stock-table, metric-cell"
tier: M
depends_on: [SPEC-RS-REBALANCE-001]
related_specs: [SPEC-SECTOR-UX-001, SPEC-PRICE-BADGES-001, SPEC-THEME-TAGS-001]
---

# SPEC-NEW-LISTING-GAP-001 — 신규 상장 결측

> 칸반 카드 t41(웨이브 5, 묶음 S7, 장부 F15·F16). 일봉 `High52W`와 주봉 RS 등급이 비어 있는 종목이 있다. 사전 확인(research.md)에서 이 결측은 "상장 1년 미만" 하나가 아니라 **원인이 셋(거래정지 105 · 이력 부족 37 · 적재 코드의 부수효과 9)** 임이 드러났다. 이 SPEC은 값을 억지로 채우지 않고, 값이 없는 **사유를 화면에 정확히 보여 준다**(계산해서 채우는 안은 2026-12-03에 기각 — §4).

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 |
|---|---|---|---|
| 0.2.0 | 2026-12-03 | jw | 사용자 결정 Q1~Q5 확정(리더 확정, 사용자 위임, 근거 = 작업자 권장안): Q1=사유만 표시, Q2=`dropna` 유지, Q3=3분류, Q4=종목 표 RS·52W고 칸만, Q5=`rs_12m` 0.0 유지 + `rs_missing_reason`. 선택되지 않은 가지 문구 정리. 동결 기준선과 응답을 비교하는 두 시험 파일의 제외 키 집합(`PBG_STRIP_KEYS`·`TV_STRIP_KEYS`)에 새 키가 필요함을 REQ-NLG-013에 명시. 웨이브 A 병합 겹침(t40) 반영. |
| 0.1.0 | 2026-12-03 | jw | 초안. 근거는 `research.md`(운영 DB 읽기 전용 재집계 + 코드 줄 확인). 사용자 결정 Q1~Q5가 plan.md "결정이 필요한 질문"에 열려 있다. 이 문서의 요구사항은 작업자 추천안(Q1=(a), Q2=(a), Q3=3분류, Q4=종목 표 RS·52W고 칸, Q5=`rs_12m` 유지 + 새 필드)을 전제로 쓰였고, 전제가 바뀌면 조건 표시가 붙은 요구사항만 바뀐다. |

## 1. 배경과 문제

### 1.1 사전 확인으로 바뀐 전제 (research.md)

| 카드의 말 | 확인한 사실 |
|---|---|
| 주봉 154종목이 relative_strength 행이 없다(상장 1년 미만) | 지금 153행(지수 2 포함, 종목 151). **거래정지 105 · 이력 부족(53주 미만) 37 · 적재 코드 `dropna` 부수효과 9.** 신규 상장은 37종목뿐이다. |
| 일봉 High52W NULL 41종목 | 지금 39종목. 전부 일봉 250봉 미만(10~247봉)이다. 코드가 `min_periods=250`으로 일부러 NaN을 낸다. 코드 결함이 아니다. |
| 적재 코드 문제인지 데이터가 없는 건지 가를 것 | 일봉 39 = 데이터 없음. 주봉 RS 중 9종목만 코드 부수효과(`SMA40_Trend_4M` NULL 때문에 `dropna`에 걸림)이고, 이는 SPEC-RS-REBALANCE-001 REQ-RSR-023이 **일부러 유지**한 거동이다. |
| 상장일로 판단 | 상장일 열이 어느 DB에도 없다. 봉 수로만 판별된다. |

### 1.2 화면에서 어떻게 보이나 (research.md R5)

- 종목 표 RS 칸은 `rs_12m`을 그리는데, 서비스가 결측을 **0.0으로 바꿔** 내보낸다(`stage_service.py:397`·`:412`). 같은 응답의 `rs_1m`은 결측을 `null`로 보존한다. 그래서 거래정지·신규 상장 종목이 "RS 0"으로 보인다.
- 52W고 칸은 `near_52w_high`가 `None`(주봉 `MAX52` NULL 34종목)인 것과 `False`(근접 아님)를 둘 다 `–`로 그린다.
- `MetricCell`(공용 칸 컴포넌트)의 `insufficient`/`missing` 상태는 자체 툴팁을 고정으로 가져 사유별 문구를 실을 수 없다. 그래서 사유 칸은 `StockTable.tsx` 안에서 작은 인라인 `<span>`으로 그리고, `MetricCell`은 수정하지 않는다.

## 2. 범위

### 2.1 In Scope

- 종목 표 응답(`StageStock`)에 값이 없는 사유 필드를 더하고(백엔드), 종목 표의 RS 칸과 52W고 칸에 사유를 보여 준다(프런트).
- 사유 판정은 백엔드 서비스 계층에서 하고, 적재 코드·DB는 바꾸지 않는다.

### 2.2 Out of Scope — 이 카드가 하지 않는 것

- 일봉·주봉 적재 코드(`my_chart/db/daily.py`, `my_chart/db/weekly.py`)와 `stock_meta` 적재(`backend/services/meta_service.py`)의 변경 — 바꾸려면 별도 적재 SPEC(plan.md 결정 기록).
- 운영 DB 쓰기·재생성, 테마 캐시.
- 차트 셀·섹터 화면·버블 차트의 결측 표시(t39·t40 영역). `rs_12m = 0.0`이 이들 화면에 흘러가는 문제는 알려진 제약으로 남긴다(§6).
- 일봉 필터(`daily_filters.py`)의 NULL `high52w` 처리.
- 상장일 열의 신설.

## 3. 요구사항 (GEARS)

번호는 `REQ-NLG-NNN`이다. 16개(Tier M 상한 16).

### 3.1 데이터·적재

- **REQ-NLG-001** The 구현 shall `my_chart/db/daily.py`, `my_chart/db/weekly.py`, `backend/services/meta_service.py`를 수정하지 않으며, 운영 DB(`stock_data_daily.db`, `stock_data_weekly.db`)와 테마 캐시에 쓰지 않는다. 검증용 DB는 임시 복사본 또는 `tmp_path` 픽스처만 쓴다.
- **REQ-NLG-002** The 서비스 shall `relative_strength` 행이 없어 `RS_12M_Rating`이 NULL인 종목("RS 등급 없음")에 대해서만 사유를 판정하고, RS 등급이 있는 종목(등급 값이 0.0이어도)의 사유는 `null`로 둔다. NULL과 0.0을 구별한다.
- **REQ-NLG-003** The 서비스 shall 사유를 아래 순서로 한 종목에 정확히 하나만 붙인다: (1) 주봉 `Volume = 0` → `halted`(거래정지), (2) 그렇지 않고 주봉 `RS_12M` 원시값이 NULL → `insufficient_history`(이력 부족, 주봉 53봉 미만), (3) 그 밖에 RS 행이 없는 종목 → `excluded`(순위 분모 제외 — 우선주·스팩·`1+RS<=0` 행·원시 열 NULL 등 `weekly.py` `_filter_rs_universe`가 빼는 나머지 전부. 2026-12-03 측정에서는 `SMA40_Trend_4M` NULL 부수효과 9종목뿐이고 우선주·스팩은 0건이다).
- **REQ-NLG-004** The 서비스 shall `_load_extended_weekly_fields`가 읽는 주봉 `stock_prices` 쿼리에 `Volume`과 `RS_12M` 원시값을 더해 사유 판정에 쓰되, 두 열이 테이블에 없으면(최소 열만 만드는 기존 시험 픽스처) 그 열을 빼고 읽는다(`meta_service.py`의 `sma5_select` 선례). 열이 없을 때 사유 판정은 `Volume`이 없으면 `halted`를 내지 않고, `RS_12M`이 없으면 `insufficient_history`를 내지 않는다(남는 결측은 `excluded`). 공유 함수 `_load_stocks_for_classification`(`my_chart/analysis/stage_classifier.py`)은 수정하지 않는다.

### 3.2 응답

- **REQ-NLG-005** The 종목 응답 `StageStock` shall 선택 필드 `rs_missing_reason: "halted" | "insufficient_history" | "excluded" | null`(기본 `null`)을 가진다. 기존 필드의 이름·타입·의미는 바뀌지 않는다.
- **REQ-NLG-006** The 서비스 shall 결측 종목의 `rs_12m`을 지금처럼 `0.0`으로 내보낸다(SPEC-RS-REBALANCE-001 REQ-RSR-014 "이름·의미 불변"을 지킨다).
- **REQ-NLG-007** The 서비스 shall 사유 필드를 종목 목록 응답(`all_stocks`)과 Stage 2 진입 후보 응답 양쪽에 같은 규칙으로 채운다.

### 3.3 화면

- **REQ-NLG-008** The 종목 표 RS 칸 shall `rs_missing_reason`이 있으면 값을 그리지 않고 사유를 그린다: `insufficient_history` → `<span data-testid="rs-reason-cell" data-reason="insufficient_history">` 텍스트 "계산 불가" + `title` 툴팁 "상장 후 주봉 이력이 53주 미만이라 RS 등급을 계산할 수 없습니다", `halted` → 같은 `<span>`(`data-reason="halted"`) 텍스트 `–` + `title` 툴팁 "거래정지 종목은 RS 순위에서 제외됩니다", `excluded` → 같은 `<span>`(`data-reason="excluded"`) 텍스트 `–` + `title` 툴팁 "RS 순위 계산 대상에서 제외됐습니다".
- **REQ-NLG-009** The 종목 표 52W고 칸 shall `near_52w_high`가 명시적 `null`이면 `<span data-testid="high52-reason-cell">` 텍스트 "계산 불가" + `title` 툴팁 "52주 이력이 부족합니다"를 그리고, `false`이면 지금처럼 `–`, `true`이면 `●`를 그린다. 필드가 없는(`undefined`) 행은 지금처럼 `–`로 둔다.
- **REQ-NLG-010** The 변경 shall 열기 배지(`rs-heat-badge`) 판정을 바꾸지 않는다. 배지는 `rs_1m`(`isRsHeat(c.rs_1m, …)`, `StockTable.tsx:350`)으로 정해지고 RS 행이 없는 종목은 이미 `rs_1m = null`이라 배지가 없다. 이 SPEC은 그 판정에 사유 필드를 끌어들이지 않는다(불변 요구).
- **REQ-NLG-011** The `StockExplorer` 컨테이너 shall 응답의 `rs_missing_reason`·`near_52w_high`를 자르거나 바꾸지 않고 `StockTable`에 넘긴다. 이를 컨테이너를 그리는 시험이 확인한다.
- **REQ-NLG-012** The 프런트 타입 `Stage2Candidate`(`frontend/src/types/stage.ts:24`, 백엔드 `StageStock`의 응답 짝) shall 선택 필드 `rs_missing_reason?: 'halted' | 'insufficient_history' | 'excluded' | null`을 더한다.

### 3.4 불변·검증

- **REQ-NLG-013** The 변경 shall 사유가 없는 종목(RS 등급이 있는 종목)의 응답을 `rs_missing_reason: null` 추가 외에는 바꾸지 않고, 그 종목의 종목 표 렌더(칸 텍스트·배지·정렬)를 바꾸지 않는다. 동결 기준선과 응답 전체를 비교하는 기존 시험(`backend/tests/test_price_badges_api.py`의 `PBG_STRIP_KEYS`, `backend/tests/test_value_leaders_api.py`의 `TV_STRIP_KEYS`)은 새 키를 제외 집합에 더해야 통과하므로, 두 파일에는 정의 다음 줄에 `<NAME> |= {"rs_missing_reason"}` 한 줄만 추가한다(기존 줄 불변).
- **REQ-NLG-014** The 변경 shall 종목 표 정렬(`rs_12m` 기준)·필터·Stage 판정(`classify_stage_or_none`)을 바꾸지 않는다.
- **REQ-NLG-015** The 검증 shall 읽기 전용 라이브 대조(`mode=ro`)로 사유별 개수의 합이 RS 행이 없는 종목 수와 같음(차집합 = ∅)을 확인한다. 라이브 측정값(2026-12-03: 105 / 37 / 9, 합 151)은 DB가 갱신되면 달라지므로 시험은 개수가 아니라 **합 = 결측 종목 수** 불변식을 단언한다.
- **REQ-NLG-016** The 변경 shall 타입 검사 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`에서 오류 0건을 유지한다.

## 4. 확정된 결정 (2026-12-03 리더 확정, 사용자 위임, 근거 = 작업자 권장안)

| 번호 | 결정 |
|---|---|
| Q1 | 52주 고점은 사유만 표시한다. 250봉 정의와 `daily.py`는 그대로다 |
| Q2 | `dropna` 9종목은 그대로 두고 `excluded`로 표시한다. REQ-RSR-023·AC-RSR-018 유지 |
| Q3 | 사유 3분류: 거래정지 / 이력 부족 / 집계 제외 |
| Q4 | 종목 표 RS 칸과 52W고 칸만. 차트 셀은 제외 |
| Q5 | `rs_12m`은 0.0 유지, 새 선택 필드 `rs_missing_reason` 추가 |

근거와 되돌림 조건은 plan.md "결정 기록".

## 5. 위험

1. `near_52w_high === null`을 "계산 불가"로 그리면 그 값이 `null`로 오는 모든 행의 표시가 바뀐다. `undefined`는 그대로 두는 것으로 기존 시험 픽스처의 파손을 막는다(research.md R7의 "기존 시험 영향" 참조, acceptance.md §C).
2. `rs_12m = 0.0`이 그대로 나가므로 사유 필드를 쓰지 않는 소비처(섹터 평균·버블)는 계속 0으로 계산한다(알려진 제약, §6).

## 6. 알려진 제약

- 섹터 평균 RS·버블·테마 표는 사유 필드를 읽지 않아 결측 종목의 RS를 여전히 0으로 계산에 넣는다. 이 SPEC은 종목 표만 바로잡는다. 해당 화면의 결측 처리는 후속 SPEC에서 정한다.
- "상장 1년 미만" 문구는 쓰지 않는다. 상장일을 알 수 없고(research.md R4), 결측의 69%는 거래정지다.
