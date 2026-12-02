---
id: SPEC-PRICE-BADGES-001
title: "가격 구조 배지 — 주봉 Stage 판정 근거 노출·30주 성분 병기·과열(연장) 배지"
version: "0.1.0"
status: draft
created: 2026-12-02
updated: 2026-12-02
author: jw
priority: P1
phase: "v0.6.0 target"
module: "my_chart/analysis, backend/services, backend/schemas, frontend/src/components"
lifecycle: spec-anchored
tags: "stage, price-structure, badge, sma30, overheat, swing-scan, F07, I04, I14"
tier: M
related_specs: [SPEC-VALUE-LEADERS-001, SPEC-RS-REBALANCE-001, SPEC-SECTOR-AGGREGATION-001]
---

# SPEC-PRICE-BADGES-001 — 가격 구조 배지

> 이 SPEC은 칸반 카드 t36 `[S2] 가격 구조 배지`의 plan 산출물이다. **코드는 변경하지 않았다.** 사용자 결정이 필요한 항목(D1~D8)은 `plan.md` §G에 번호 선택지·권장안·근거 데이터와 함께 있고, 이 문서는 그 권장안을 가정으로 쓴다. 가정이 바뀌면 영향받는 요구사항은 §2.2 표에 있다. 조사 명령과 측정 결과 원문은 `research.md`에 있다.

## HISTORY

| 버전 | 날짜 | 작성 | 내용 |
|------|------|------|------|
| 0.1.0 | 2026-12-02 | manager-spec | 최초 작성(draft). 카드 t36, 근거 장부 swing-scan-feedback-2026-12-01의 F07(=I04)·I14. |

## 1. 환경과 문제

### 1.1 문제

카드 원문 요지: 화면에는 종목의 Stage 숫자(1~4)만 나오고, 그 숫자가 어떤 종가·이동평균·기울기에서 나왔는지는 보이지 않는다. 스캔 보고서는 30주선 위·아래와 4주 기울기 ±1%를 기준으로 쓰는데, 화면의 분류는 40주선과 16주 기울기를 쓴다. 또 급등 뒤 이평선에서 멀리 벌어진 종목(연장·과열)을 가려내는 표시가 없다(보고서 I14: 안랩이 일봉 50일선 대비 +82%인데도 구분되지 않았다).

사용자가 얻을 것은 세 가지다. 첫째, Stage 판정의 근거 숫자를 화면에서 본다. 둘째, 보고서 기준(30주선 위·아래, 4주 기울기 ±1%)을 기존 분류 옆에서 함께 본다. 셋째, 과열 배지로 이미 많이 오른 종목을 한눈에 거른다.

### 1.2 관측된 코드 사실 (현재 트리 `2e4e550`, 직접 읽음)

| 항목 | 위치 | 사실 |
|------|------|------|
| 분류기 구성요소 | `my_chart/analysis/stage_classifier.py:32-45` | `StageResult`가 `sma50_proxy`(주봉 SMA10), `sma200_proxy`(주봉 SMA40), `sma200_slope`, `rs_12m`, `chg_1m`, `volume_ratio`, `close`를 가진다. |
| 분류 임계값 | `stage_classifier.py:18-29` | 기울기 -1%(Stage 4), +0.5%(Stage 2), 근접 ±7%·±5% 등이 모듈 상수다. |
| 기울기 창 | `my_chart/price.py:143`, `stage_classifier.py:182-223` | 기울기는 `SMA40.pct_change(16)`(=`SMA40_Trend_4M`), 16주 창이다. 분류기 입력은 Close·SMA10·SMA40·SMA40_Trend_4M 등이고 SMA30은 읽지 않는다. |
| 응답이 이미 주는 것 | `backend/schemas/stage.py:38-70`, `backend/services/stage_service.py:304-327,350-370` | `StageStock`은 `close`, `sma50`(=주봉 SMA10), `sma200`(=주봉 SMA40), `chg_1m`, `chg_3m`(이미 % 단위), `stage`, `stage_detail`을 준다. **기울기와 이평선 대비 거리는 주지 않는다.** `sma50`·`sma200`이라는 이름은 일봉 이평선처럼 보이지만 실제는 주봉 10주·40주선이다. |
| 주봉 DB의 SMA30 | `my_chart/price.py:138`, `my_chart/db/weekly.py` | 주봉 `stock_prices`에는 `SMA30` 열이 있다. **SMA30 기울기 열은 없다**(기울기 열은 SMA40용 `SMA40_Trend_1M~4M`뿐). |
| 일봉 DB의 `FromSMA50` | `my_chart/db/daily.py:233` | `(Close-SMA50)/SMA50*100`, 단위는 %. 실행 코드 중 읽는 곳이 없다(`daily.py`의 기록 경로만 있음, grep 확인. 문서·과거 SPEC 10개 파일(`.moai/project/tech.md`, `stock-rl-plan/db-enhance-requirement.md` 포함)의 언급과 테스트 픽스처는 제외). |
| 정규 주봉 격자 | `my_chart/analysis/weekly_grid.py:162` | `anchor(grid, t, days)`는 일수 기준이라, 미완성 최신 주에서는 "4칸 전"과 다르다. |
| 차트에는 이미 30주선이 있다 | `backend/services/chart_service.py:164,176`, 커밋 `fd5f11f` | 차트 셀은 주봉 SMA30 선을 그린다. 배지의 30주 성분은 사용자가 차트에서 이미 보는 선과 같은 선이다. |
| 표시 위치 | `StockTable.tsx:270-287`, `ChartCell.tsx:340-342`, `ChartGrid.tsx:80-125`, `global.css:2301-2310` | 종목 표의 Stage 칸·열기 배지, 차트 셀 머리글의 `stage-badge`, 차트 셀이 Stage를 받는 경로(`stageMap` 코드→stage), 배지 CSS. |

### 1.3 관측된 데이터 사실 (운영 DB 읽기 전용, 상세는 research.md)

- 기준일 2026-12-01, 주봉 종목 2,537개. 40주 분류와 30주 성분이 모두 계산되는 종목은 2,515개.
- 40주 분류는 Stage 4가 2,081개(82.7%), Stage 2가 349개다. 30주선 위이면서 4주 기울기 +1% 이상인 종목은 105개이고 **전부 Stage 2 안에 들어 있다**(30주 쪽에만 해당하는 종목 0개).
- Stage 2 349개 가운데 30주선 4주 기울기가 -1% 이하로 꺾인 종목이 147개, 30주선 아래가 18개, 종가가 30주선과 정확히 같은 종목이 4개다.
- 과열 후보 임계값(일봉 FromSMA50 ≥30%, 주봉 SMA10 이격 ≥15%, 3개월 등락률 ≥50%) 중 하나 이상 해당하는 종목은 138개(5.4%), 둘 이상은 48개(1.9%)다.
- 안랩: 주봉 Stage 2, 일봉 FromSMA50 +81.8%(저장값과 최근 50개 일봉 종가 재계산 모두 81.78) — 보고서의 +82%와 일치한다.

### 1.4 용어

- **판정 근거(stage basis)**: 분류기가 쓴 종가, 주봉 SMA10, 주봉 SMA40, SMA40의 16주 기울기와, 그로부터 계산한 이평선 대비 거리.
- **30주 성분**: 종가와 주봉 SMA30의 위치(위·같음·아래) 및 거리(%), SMA30의 4주 기울기(%)와 3상태(상승·보합·하락).
- **4주 기울기**: 정규 주봉 격자에서 기준 주봉보다 4칸 전 막대의 SMA30 대비 기준 막대 SMA30의 변화율. 저장된 `SMA40_Trend_1M`과 같은 4칸 규칙이다.
- **3상태 결측**: 값 `{value, reason}` 객체로, 값이 없으면 `value: null`과 이유 코드를 함께 준다. 0이나 빈 문자열로 채우지 않는다.
- **과열 성분 3개**: 일봉 `FromSMA50`(%), 주봉 SMA10 이격(`(종가-SMA10)/SMA10*100`, %), 3개월 등락률 `chg_3m`(%).
- **연장·과열 단계**: 임계값에 도달한(≥, 경계 포함) 성분이 1개면 `extended`(연장), 2개 이상이면 `overheated`(과열), 없으면 `none`.

## 2. 가정

### 2.1 설계 가정 (plan.md §G 권장안 기준)

1. (D1) 40주 분류는 바꾸지 않고, 30주 성분을 **병기**한다. `stage`·`stage_detail`·분포 집계는 그대로다.
2. (D2) SMA30 기울기는 DB에 저장하지 않고 **요청 시 계산**한다. 주봉·일봉 DB 쓰기와 스키마 변경은 없다.
3. (D3) 과열 임계값은 FromSMA50 ≥30%, 주봉 SMA10 이격 ≥15%, `chg_3m` ≥50%이고 백엔드 한 곳에 둔다.
4. (D4) 표시 면은 종목 표와 차트 셀 머리글이다.
5. (D5) 기울기 창은 카드대로 4주 하나다. (D6) 3상태 경계는 ±1%를 포함한다(≥+1% 상승, ≤-1% 하락). (D7) 일봉 값은 주봉 기준일과 같은 날짜의 일봉 행을 쓴다. (D8) 단계는 2단(연장·과열)이다.

### 2.2 가정이 바뀔 때 영향받는 요구사항

| 결정 | 다른 선택 시 영향 |
|------|------------------|
| D1 기준 변경 선택 | REQ-PBG-002·006 재작성, AC-PBG-002·003·006 폐기·재작성. 분포·섹터 집계·Stage 2 후보 목록의 골든 값 전면 변경(별도 SPEC 권장) |
| D2 저장 선택 | REQ-PBG-005 재작성, AC-PBG-005·007·014·016 재작성. 주봉 DB 필수 열 변경으로 전체 재수집 위험(plan.md §D) |
| D3 임계값 변경 | REQ-PBG-011·012의 수치, AC-PBG-010 경계값, AC-PBG-011 프로브 리터럴, AC-PBG-016 범위 (마)의 상한만 바뀐다 |
| D4 표시 면 변경 | REQ-PBG-013·014 가감, AC-PBG-006·012·013 가감 |
| D5 기울기 창 | REQ-PBG-004 창 길이(4주 외에 16주 추가 시 REQ·AC 1쌍 추가), AC-PBG-004·005 |
| D6 ±1% 경계 | REQ-PBG-004 경계(≥ 대 >), AC-PBG-004 경계 사례 |
| D7 FromSMA50 기준일 | REQ-PBG-008(같은 날짜 행 대 최신 행), AC-PBG-007·008·014의 결측 사례 |
| D8 단계 집계 | REQ-PBG-011 단계 정의(2단 대 성분별 대 1단), AC-PBG-010·012·013·016 (나) 단계 이름과 합 불변식 |

## 3. 요구사항 (GEARS)

REQ 16개(Tier M 상한 16). 구현 방법(함수명·클래스·API 스키마)은 run 단계로 미룬다.

### 3.1 판정 근거 노출

- **REQ-PBG-001** — When the stage overview is requested, the system shall expose, for every classified stock, the stage basis: the close, the weekly 10-week average, the weekly 40-week average, the 16-week slope of the 40-week average (percent), and the distances of the close from each average (percent).
  - 분류기가 실제로 쓴 값과 같은 값이어야 한다. 화면에서 같은 종목의 Stage 숫자와 근거 숫자가 서로 다른 날짜의 값이 되면 안 된다.
  - 결측은 3상태로 준다(REQ-PBG-007 규칙).
- **REQ-PBG-002** — The system shall keep every existing value in the stage overview response byte-identical (stage, stage_detail, close, sma50, sma200, rs_12m, rs_1m, chg_1w, chg_1m, chg_3m, volume_ratio, distribution, by_sector, stage2_candidates order and membership, and all existing t34 trading-value fields); the new data is additive only.
  - 분류기(`classify_stage`)와 그 단일 입력 적재 함수는 수정하지 않는다.

### 3.2 30주 성분 병기

- **REQ-PBG-003** — When the stage overview is requested, the system shall expose per stock the position of the close relative to the weekly 30-week average (above, equal, or below) and the distance in percent.
  - "같음"은 실제로 존재한다(관측: 전체 68개, Stage 2 중 4개). 같음을 아래로 합치지 않는다.
- **REQ-PBG-004** — When the stage overview is requested, the system shall expose per stock the 4-week change rate of the 30-week average and its three-state class: rising when at least +1%, falling when at most -1%, flat otherwise.
- **REQ-PBG-005** — The system shall compute the 4-week change rate from the canonical weekly grid, taking the bar four grid positions before the reference bar, without writing to or altering the weekly or daily database and without adding a stored column.
  - 같은 4칸 규칙으로 저장된 `SMA40_Trend_1M`을 재현할 수 있어야 한다(방법의 타당성 근거).
  - 미완성 최신 주(부분 주)와 완성된 최신 주 모두에서 4칸 전 막대가 같은 규칙으로 정해져야 한다.
- **REQ-PBG-006** — The system shall present the 40-week classification as the primary stage and the 30-week components alongside it with distinct labels, so that a user can read both without one replacing the other.
- **REQ-PBG-007** — When a component needed for a stock cannot be computed (no weekly row, SMA30 absent, SMA30 four bars earlier absent or the grid bar missing, daily row absent, or the SMA30 column unavailable in the database), the system shall return that component as a missing value with a reason code.
  - The system shall not fill zero, flat, equal, or any other default for a missing component.
  - 이유 코드는 서로 구분된다(예: 이력 부족, 4칸 전 값 없음, 일봉 행 없음, 열 없음). 화면은 "—"와 이유 툴팁을 보인다.

### 3.3 과열(연장) 배지

- **REQ-PBG-008** — When the stage overview is requested and the daily database is available, the system shall expose per stock the daily `FromSMA50` (percent) at the same date as the weekly reference date.
  - 일봉 DB가 없거나 그 날짜 행이 없으면 REQ-PBG-007 결측이다.
- **REQ-PBG-009** — The system shall expose per stock the weekly 10-week average deviation, `(close - SMA10) / SMA10 * 100`, in percent.
- **REQ-PBG-010** — The system shall expose per stock the existing three-month change rate (`chg_3m`, percent) as the third overheat component, using the same value the existing field already carries.
- **REQ-PBG-011** — The system shall classify each stock as none, extended (exactly one evaluable component at or above its threshold), or overheated (two or more evaluable components at or above their thresholds), shall count a missing component as neither exceeding nor safe, and shall report how many of the three components were evaluable.
  - 평가 가능한 성분이 하나도 없으면 단계도 결측(이유 코드)이다. "없음"으로 채우지 않는다.
  - 임계값 경계는 "이상"(≥)이다.
- **REQ-PBG-012** — The system shall define the three overheat thresholds in a single backend location and return them in the response metadata, so that the frontend renders badge boundaries from the response and does not carry its own threshold literals.

### 3.4 표시 면

- **REQ-PBG-013** — When a stock row is displayed in the stock explorer table, the system shall show the overheat stage as a badge next to the existing stage badge, and shall show the stage basis and the 30-week components in a per-row detail (tooltip or expandable) with the missing-value reason when applicable.
  - 표의 열 접기 규칙에서 Stage 칸과 새 배지는 사라지지 않는다(불변 열 규칙, 교훈 #3). 새 표시가 폭 부족 때문에 접히면 행 제목의 접힘 요약으로 이어진다.
- **REQ-PBG-014** — When a stock is displayed in a chart cell header and badge data is available for it, the system shall show the overheat stage badge and the 30-week position/slope marker in the header without breaking the existing header elements.
  - 차트 셀이 Stage를 받는 기존 경로를 확장해 같은 응답 한 번으로 받는다. 차트 셀마다 추가 요청을 만들지 않는다.

### 3.5 오류 격리와 호환

- **REQ-PBG-015** — When the badge calculation raises an exception or its data source is unavailable, the system shall log the cause, return the existing stage overview fields unchanged, and return the new fields as missing values with a reason code, and the response shall remain successful.
  - The system shall not fail the whole stage overview request because of a badge calculation failure.
  - The system shall read the badge data in date-level batches (at most two weekly-database queries and one daily-database query per request) and shall not issue per-stock queries. 측정값은 research.md.
- **REQ-PBG-016** — The system shall add every new response field as optional with a default, so that existing clients, existing tests that build the response models without the new fields, and the top-level response key set continue to work unchanged.

### 3.6 REQ → AC 대응

| REQ | AC |
|-----|----|
| 001 | AC-PBG-001 |
| 002 | AC-PBG-002 |
| 003 | AC-PBG-003 |
| 004 | AC-PBG-004 |
| 005 | AC-PBG-005 |
| 006 | AC-PBG-006 |
| 007 | AC-PBG-007 |
| 008 | AC-PBG-008 |
| 009, 010 | AC-PBG-009 |
| 011 | AC-PBG-010 |
| 012 | AC-PBG-011 |
| 013 | AC-PBG-012 |
| 014 | AC-PBG-013 |
| 015 | AC-PBG-014 |
| 016 | AC-PBG-015 |
| 전체(실데이터 읽기 전용 확인) | AC-PBG-016 |

## 4. 제외 항목

### Out of Scope — 분류 기준 변경

- 40주 분류 자체(임계값 상수, 우선순위, `classify_stage`)를 바꾸지 않는다. 30주선으로 분류 기준을 교체하는 안(D1 선택지 2)은 이 SPEC 범위 밖이며, 선택될 경우 별도 SPEC으로 다룬다.
- 섹터 집계, Stage 분포, Stage 2 진입 후보(`screen_stage2_entry`), Minervini 템플릿 스크린의 판정 기준은 바뀌지 않는다.

### Out of Scope — 데이터 저장 계층

- 주봉·일봉 DB의 열 추가, 필수 열 목록 변경, 재수집, 운영 DB 쓰기를 하지 않는다. `my_chart/price.py`, `my_chart/db/weekly.py`, `my_chart/db/daily.py`는 수정하지 않는다.
- SMA30 기울기를 저장하는 안(D2 선택지 B)은 선택되지 않는 한 구현하지 않는다.

### Out of Scope — 필터·정렬·스크린

- 과열 단계·30주 성분으로 종목을 걸러내는 필터, 프리셋, 정렬 열, 스크린 API 조건은 추가하지 않는다(표시만 한다). 필요하면 후속 카드로 올린다.
- 섹터 상세 패널·트리맵·버블 차트의 배지 표시는 D4에서 선택하지 않는 한 포함하지 않는다.

### Out of Scope — 알림·매매 판단

- 과열 배지는 정보 표시이며 매수·매도 신호나 알림, 포지션 크기 계산(SPEC-RISK-SIZING 계열)과 연결하지 않는다.
- 일봉 기준 Stage 분류기는 부활시키지 않는다(SPEC-SECTOR-AGGREGATION-001 M5에서 단일화됨).

## 5. 참고

- 카드 t36 원문과 근거 장부 `swing-scan-feedback-2026-12-01.md`(F07=I04, I14).
- 구조 템플릿: `.moai/specs/SPEC-VALUE-LEADERS-001/`(결측 3상태, 응답 메타, 열 접기·행 제목 요약 패턴).
- 조사 근거와 측정 원문: `research.md`. 결정 질문: `plan.md` §G. 검증 시나리오: `acceptance.md`.
