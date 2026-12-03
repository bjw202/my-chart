---
id: SPEC-STAGE-MA-001
title: "Stage 30주선 기준 선택지 — 분류기 이동평균 기간 매개변수화, API 선택값, 화면 토글"
version: "1.0.0"
status: completed
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v0.6.0 target"
module: "my_chart/analysis/stage_classifier.py, backend/services/stage_service.py, frontend/src/components/StockExplorer"
lifecycle: spec-anchored
tags: "stage, weinstein, sma30, stage-ma, aside-F07, t50"
tier: M
---

# SPEC-STAGE-MA-001

## HISTORY

| 버전 | 날짜 | 변경 |
|---|---|---|
| 0.1.0 | 2026-12-03 | plan 초안. id를 이전 이름(30W 세그먼트 포함)에서 SPEC-STAGE-MA-001로 변경(숫자로 시작하는 도메인 세그먼트가 id 형식에 맞지 않음), plan-auditor 1차 감사(FAIL 0.69)·2차 감사(FAIL 0.88, AC-014 되돌림) 지적 반영 |
| 0.2.0 | 2026-12-03 | run M0 — D1~D7을 사용자 확정 2026-12-03(권장안)으로 갱신, `[NEEDS CLARIFICATION]` 표시 해제. status를 in-progress로 |
| 1.0.0 | 2026-12-03 | run 5마일스톤 완료 + sync — AC 16/16 PASS, 되돌림 RED 17건 관측·복원, 30주 분포 실측(S2 341→491). status를 completed로 |

> 카드 t50 (웨이브 6, aside 리뷰 F07). 출처: `.moai/reports/aside-review-2026-12-03-plan.md` §6. 조사 근거는 `research.md`. 이 SPEC은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **상태**: 결정 D1~D7은 사용자 확정 2026-12-03(권장안)이다. run 순서는 t48 → t49 → t50이다.

## 1. 배경과 목표

### 1.1 문제

앱의 Stage 분류는 주봉 40주선(SMA40)과 10주선(SMA10)으로 한다. 와인스타인 원전과 aside의 판단 기준은 30주선이다. 사용자가 30주선 기준 Stage를 골라 볼 수 없다.

### 1.2 사전 조사가 정한 것 (research.md)

- 분류기는 `SMA10`·`SMA40`·`SMA40_slope`(저장 열 `SMA40_Trend_4M`)만 읽는다(§1). 이 "4M" 열은 40주선의 **16주 변화율**이다(§1.3, 운영 DB 실증).
- 주봉 DB에는 `SMA30`이 있고(§2) `SMA30_Trend_*` 열은 없다. 열을 추가하면 운영 DB 전체 재수집이 필요하다(`weekly.py:76-78`). 응답 단계에서 격자 16칸 전 SMA30으로 계산하면 재생성이 필요 없다.
- 이미 있는 30주 표시값(`price_badges.weekly30`)은 4주 기울기라 분류에 재사용할 수 없다(§3). 일괄 조회 함수 `fetch_sma30_by_name`만 재사용한다.
- 운영 DB 실측(기준일 2026-12-02): 같은 임계값으로 30주 기준을 적용하면 2,512종목 중 225종목(9.0%)의 Stage가 바뀌고 Stage 2가 341→491개로 늘어난다(§5).
- Stage 값을 쓰는 곳은 `/api/stage/overview` 한 응답 계열(종목 표·분포·섹터별·후보·차트 셀 배지·시장 요약 숫자)과, 입력 loader가 따로 있는 섹터 순위·버블·트리맵·섹터 상세 계열로 나뉜다(§4). 후자는 같은 종목의 Stage가 앞쪽과 다른 기존 불일치가 있다(46/2515).

### 1.3 목표 (권장안 기준)

1. `/api/stage/overview`가 선택 매개변수 `stage_ma`(30|40, 기본 40)를 받아 해당 이동평균으로 분류한 결과를 같은 응답 모양으로 돌려준다.
2. 기본값은 40주이고 기본 응답의 값은 바뀌지 않는다(aside 스킬이 현재 `stage`를 읽고 있다).
3. 화면에 하나의 토글(전역 하나, 브라우저 저장)을 두고, 종목 탐색기·차트 그리드·시장 요약이 같은 기준을 쓴다.
4. 섹터 순위·버블·트리맵·섹터 상세·전환 감지는 이 SPEC에서 바꾸지 않는다(40주 고정).

### 1.4 Out of Scope — 이 SPEC이 하지 않는 것

- 섹터 집계·버블·트리맵·섹터 상세의 30주 전환, 그리고 두 loader 사이의 기존 기울기 불일치(§research 4.2) 정리 — 후속 SPEC.
- 주봉 DB 스키마 변경, 적재 파이프라인(`my_chart/db/weekly.py`) 변경, 운영 DB 재생성.
- 30주선 전용 임계값 보정(D5 권장안은 같은 임계값).
- 프리셋 필터(`ScreenRequest`/`screen_service`) 변경.
- `price_badges.py`의 `weekly30` 표시값 변경(읽기만 한다).

## 2. 전제 (다른 카드와의 관계)

| 전제 | 내용 | 확인 시점 |
|---|---|---|
| t49 이후 `StageStock.stage`/`stage_detail`은 `null` 허용 | 이 SPEC은 분류 불가를 그 형식(null)으로 표현한다 | run M0에서 병합 main 재확인 |
| t48 이후 `stage_service.py`·`StockExplorer`가 중분류 그룹 필드를 가질 수 있다 | 이 SPEC은 그 필드를 건드리지 않는다 | run M0 |
| 순서 | t48 → t49 → t50 직렬 | 리더 |

## 3. 요구사항 (EARS, 권장안 전제)

### 3.1 백엔드

- **REQ-S30-001** When 클라이언트가 `GET /api/stage/overview?stage_ma=30`을 호출하면, 서버는 30주선(SMA30) 기준으로 모든 종목을 분류한다. `stage_ma`가 없거나 `40`이면 현재와 같이 SMA40 기준이다. `30`·`40` 외 값은 422로 거절한다.
- **REQ-S30-002** The 응답 루트는 사용한 기준을 `stage_ma`(정수 30 또는 40)로 되돌려 준다.
- **REQ-S30-003** While `stage_ma`가 생략되거나 40이면, 응답의 모든 기존 필드 값은 이 SPEC 이전과 같다(새 루트 키 `stage_ma` 하나만 더해진다).
- **REQ-S30-004** When `stage_ma=30`이면 종목의 이동평균 기울기를 `SMA30[T]/SMA30[T−16] − 1`로 계산한다. `T−16`은 주봉 정규 격자의 **위치 기준 16칸 전** 날짜이며(저장 `SMA40_Trend_4M`을 재현하는 규칙, research §1.3·§3), 일수 기준(112일)이 아니다.
- **REQ-S30-005** The 분류 규칙·임계값은 40주 기준과 같은 `classify_stage`를 쓴다(D5 권장안). 30주 기준에서는 `SMA40` 자리에 SMA30 값이, 기울기 자리에 REQ-S30-004의 값이 들어간다. `classify_stage`·`classify_stage_or_none`의 시그니처와 반환형은 바뀌지 않는다.
- **REQ-S30-006** When 종목의 `SMA10` 또는 `SMA30`이 NULL이거나, 격자 16칸 전 날짜가 없거나, 그 날짜의 SMA30이 NULL이면, 서버는 그 종목을 분류 불가로 취급한다(기울기 NULL을 0으로 접지 않는다 — 40주 로더는 NULL 기울기를 0.0으로 접어 24종목을 분류하는 기존 비대칭이 있고, 30주에는 이를 이어받지 않는다; D7). 분류 불가의 표현은 t49가 확정한 형식을 따른다.
- **REQ-S30-007** The `distribution`, `by_sector`, `all_stocks`, `stage2_candidates`는 모두 같은 `stage_ma`로 계산된다(한 응답 안에서 섞이지 않는다).
- **REQ-S30-008** When `stage_ma=30`이면 Stage 2 진입 후보 선별(`screen_stage2_entry`)의 골든크로스 조건은 `SMA10 > SMA30`이다(나머지 5조건은 불변).
- **REQ-S30-009** The `StageStock.sma200`과 `stage_basis`의 장기선 값은 선택한 이동평균의 값을 담고, `stage_basis`는 사용한 기간을 `ma_weeks`(30|40)로 알린다(D6 권장안). 기존 필드 이름은 유지한다.
- **REQ-S30-010** The 30주 입력 조회(기준일 SMA30, 16칸 전 SMA30)는 날짜 단위 일괄 질의이며 종목 수에 따라 질의 수가 늘지 않는다.
- **REQ-S30-011** The `/api/stage/overview` 밖의 응답(섹터 순위·버블·트리맵·섹터 상세·전환 감지·`/api/screen`)은 이 SPEC 전후로 값이 같다.

### 3.2 프런트엔드

- **REQ-S30-012** The `fetchStageOverview`는 선택 인자 `stageMa`를 받아 30이면 `stage_ma=30`을 쿼리로 보내고, 40이거나 인자가 없으면 쿼리 매개변수 없이 호출한다(기존 호출·시험 보존).
- **REQ-S30-013** The `AnalysisParamsContext`는 사용자 제어 값 `stageMa`(30|40, 기본 40)와 `setStageMa`를 갖고, 값을 브라우저 `localStorage`에 저장·복원한다. 저장값이 30·40이 아니거나 접근이 불가하면 40이다.
- **REQ-S30-014** The 종목 탐색기 Stage 분포 막대 헤더에 40주/30주 토글을 둔다. 토글 값은 전역 하나이며 `StockExplorer`·`ChartGrid`·`MarketOverview`의 Stage 조회가 모두 같은 `stageMa`를 쓰고, 값이 바뀌면 다시 조회한다(쿼리 키에 포함).
- **REQ-S30-015** While `stageMa=30`이면 화면은 Stage 기준이 30주선임을 눈에 보이게 표시한다(토글 상태 라벨, 종목 근거 문구의 "40주선"→"30주선").

REQ 15개 (Tier M 상한 16 이내).

## 4. 영향 범위 요약

수정 예정 파일 표와 다른 카드와의 겹침은 `plan.md` §C. 시험 영향은 `acceptance.md` §2.3.

## 5. 사용자 결정 (사용자 확정 2026-12-03 — 권장안)

아래 표의 **작업자 권장안**이 사용자 확정값이다(2026-12-03). 근거는 `research.md`·`plan.md` §G.

| ID | 질문 | 선택지 | 작업자 권장안 | 권장이 성립하는 전제 |
|---|---|---|---|---|
| D1 | 30주 기울기 계산 방식 | (a) 응답 단계에서 격자 16칸 전 SMA30으로 계산 (b) 주봉 DB에 `SMA30_Trend_4M` 열 추가 + 적재 변경 | (a) | 운영 DB에 SMA30이 있다(2026-12-02 기준일 종목 행 2,539개 중 SMA30 NULL 11개뿐이며 지수 행 포함 여부는 M0에서 다시 센다). (b)는 `weekly.py` 스키마 변경으로 운영 DB 전체 재수집이 필요하다 |
| D2 | 기본값과 적용 범위 | (a) 기본 40주, 적용은 `/api/stage/overview` 계열만 (b) 기본 40주, 섹터 순위·버블·트리맵·상세까지 전역 (c) 기본 30주 | (a) | 섹터 계열은 입력 loader가 갈라져 있고 기존 불일치(46/2515)가 있어, 전역 전환은 그 정리까지 요구한다. 기본 30주는 aside 스킬이 읽는 기본 의미를 바꾼다 |
| D3 | API 계약 | (a) 쿼리 `stage_ma=30\|40` + 응답 `stage_ma` 에코 (b) 두 값을 한 응답에 함께 (`stage30` 등) | (a) | 분포·섹터별·후보·정렬·필터가 모두 Stage에 의존해 (b)는 이들을 두 벌로 만든다 |
| D4 | 토글 위치와 저장 | (a) 전역 하나, 종목 탐색기 분포 막대 헤더, `localStorage` 저장 (b) 화면별 독립 (c) 세션 메모리만 | (a) | 세 화면이 같은 `fetchStageOverview`를 쓰므로 한 기준을 공유해야 화면 사이 Stage 값이 어긋나지 않는다 |
| D5 | 30주 임계값 | (a) 40주와 같은 임계값·같은 16칸 기울기 (b) 30주 전용 보정 | (a) | 분류기를 한 벌로 유지한다. 단 실측상 같은 임계값은 Stage 2를 150개 늘린다(보정 여부는 사용자 판단) |
| D6 | `stage_basis`·`sma200` 의미 | (a) 선택한 이동평균 값을 담고 `ma_weeks`로 알림 (b) 40주 고정 유지 | (a) | 표에 보이는 Stage와 근거 수치가 같은 기준이어야 한다 |
| D7 | 30주 기준 분류 가능 집합과 NULL 기울기 정책 (30주 기울기는 상장 후 46주 이상이 필요: 30주선 형성 30주 + 16주 전 값). 실측: SMA30만 있고 SMA40이 없는 11종목도 16주 전 SMA30이 없어(0/11) 어느 쪽이든 분류 불가이고, 오히려 40주에서는 분류되던 3종목이 30주에서 분류 불가가 된다. 또 40주 로더는 NULL 기울기를 0.0으로 접어 24종목을 분류한다 | (a) 30주는 NULL 기울기를 분류 불가로 둔다(REQ-S30-006). 3종목 탈락을 받아들이고 t49 형식으로 표시 (b) 40주와 같이 NULL 기울기를 0.0으로 접어 분류 집합을 맞춘다 | (a) | 기울기 0.0 접기는 "기울기 정보 없음"을 "횡보"로 바꿔 Stage 1·3 오분류를 만든다. (b)는 40주와 집합 대칭이 목적일 때 |

## 6. 위험

| 번호 | 위험 | 대응 |
|---|---|---|
| R1 | t48·t49가 같은 `stage_service.py`·`schemas/stage.py`·`types/stage.ts`·`StockExplorer`를 먼저 바꾼다 | run M0 병합 main 재조회, §C 겹침 표 |
| R2 | `fetchStageOverview` 호출 횟수·모의를 단언하는 시험이 많다(AC-DFR-003 계수 3 등) | 인자는 선택, 40이면 매개변수 없음. 새 API 함수를 더하지 않는다 |
| R3 | 응답 키 집합 단언 시험이 루트 `stage_ma`에 깨진다 | acceptance §2.3 예외 행으로 처음부터 올린다 |
| R4 | 30주 기준 분포가 40주와 크게 달라(Stage 2 +150) 사용자가 값을 오해한다 | 토글 라벨·`stage_ma` 표시(REQ-S30-015), 기본 40 |
| R5 | 두 loader 사이 기존 불일치로 섹터 Stage 2 %와 표의 Stage가 다르다 | 비목표로 명시, 후속 SPEC 제안 |

## 7. 확인하지 못한 것

- aside가 말하는 "와인스타인 원전 30주선 기준"이 같은 임계값·16주 기울기를 뜻하는지(research §5 말미).
- 30주 기준 Stage 2 증가(+150)가 aside가 기대한 방향인지.
- t48·t49 병합 후의 실제 줄 번호(M0에서 재확인).
