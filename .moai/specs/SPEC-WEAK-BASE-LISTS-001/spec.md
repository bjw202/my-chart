---
id: SPEC-WEAK-BASE-LISTS-001
title: "약세·베이스 목록 — 무너진 옛 주도주와 베이스 후보, 섹터 RS 1개월 방향"
version: "0.2.1"
status: completed
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v0.6.0 target"
module: "my_chart/analysis, backend/services/stage_service.py, frontend/src/components/StockExplorer"
lifecycle: spec-anchored
tags: "swing-scan, weak-base, collapsed-leader, base-candidate, sector-rs-1m, I09, S8, t42"
tier: M
---

# SPEC-WEAK-BASE-LISTS-001

> 카드 t42 (웨이브 5, 묶음 S8, 장부 I09). 출처: `.moai/reports/swing-scan-feedback-2026-12-01.md` v3 §3 S8. 조사 근거는 `research.md`. 이 SPEC은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **상태**: 결정 D1~D7은 2026-12-03 리더가 확정했다(§2). 웨이브 B(t39·t40·t41 병합 후 run).

## 1. 배경과 목표

### 1.1 문제

스윙 스캔에서 두 가지를 두 번 연속 직접 계산해야 했다(장부 I09).

- **무너진 옛 주도주**: 13주 전 RS 등급 85 이상이었다가 지금 60 미만으로 내려앉은 거래대금 큰 종목.
- **베이스 후보**: 하락 뒤 30주선이 평평해지고 13주 박스가 좁으며 RS가 되살아나는 종목.

이 둘을 볼 화면이 없다. 함께 **섹터별 RS 1개월 방향**(오르는 섹터인가)을 볼 자리도 없다.

### 1.2 사전 조사가 정한 것 (research.md §1~§3)

- 재사용: 5일 평균 거래대금(`avg_tv_5d`, 하한 50억 상수 `leader_floor`), 30주선 4주 기울기 3상태(`weekly30.slope_state`, S2).
- 새로 계산: 13주 전 RS 등급(저장은 있고 응답이 없다), 13주 박스 폭(저장 열 없음), 낙폭("하락 뒤" 정의 필요), RS 3개월 변화, 섹터 RS 1개월 집계와 방향.
- 프리셋(`FilterBar`)은 `ScreenRequest`→서버 `stock_meta`를 거치는 경로라 이 값들을 표현하지 못한다. 종목 탐색기 표(`/api/stage/overview`)는 프리셋을 쓰지 않는다.
- 운영 DB 마지막 날짜 기준 후보 수: 무너진 옛 주도주 43개(거래대금 조건 전), 베이스 후보 0~9개("하락 뒤"·"RS 3개월" 정의에 따라).

### 1.3 목표

1. 서버가 종목별로 두 목록의 판정값과 근거값(13주 전 RS, 박스 폭, 낙폭, RS 3개월 변화)을 기존 종목 표 응답에 선택 필드로 싣는다.
2. 종목 탐색기에서 두 목록을 고를 수 있다(D1=A: 목록 칩).
3. 섹터 순위 응답이 섹터별 RS 1개월 중앙값과 방향을 싣고, 화면이 그것을 보인다.
4. 기존 화면·기존 응답 소비자는 바뀌지 않는다(필드는 모두 선택, 기본값 있음).

### 1.4 비목표

- 알림·저장 목록·관심종목 연동(후속).
- 백테스트·후보 추적 이력.
- 정의 수치를 사용자가 화면에서 고치는 기능(D3 확정: 서버 상수 고정).
- 새 탭(D1에서 제외).
- S2(30주선 기울기 엔진) 변경: `price_badges.py`는 건드리지 않고 읽기만 한다.

## 2. 확정된 결정 (2026-12-03 리더 확정, 근거 = 작업자 권장안)

`plan.md` §G에 근거 수치가 있다. 선택받지 못한 가지는 이 SPEC에서 제외한다.

| ID | 확정 |
|----|------|
| D1 | A: 종목 탐색기 안의 목록 칩(서버는 종목 표 응답에 필드 추가) |
| D2 | A: 목록이 켜졌을 때만 기존 열 뒤에 새 열 — 무너진 2개(`RS 13주 전`·`낙폭`), 베이스 4개(`30주선 기울기`·`박스 폭`·`RS3M 변화`·`낙폭`). 현재 RS·5일대금·Stage는 기존 열 재사용 |
| D3 | A: 서버 상수 한 곳에 고정, 응답 메타로 내려 화면은 표시만 |
| D4 | 52주 고점 대비 낙폭 −20% 이하 |
| D5 | A: `RS_3M_Rating`이 13주 전보다 5포인트 이상 오름 |
| D6 | `RS_12M_Rating`(판정의 "지금" 값은 `relative_strength` 기준일 행) |
| D7 | A: 섹터 순위 표 열 추가(M5는 t40 병합 뒤) |

웨이브 B: t39·t40·t41 병합 main 기준으로 M0에서 파일·줄 사실을 다시 확인한다(`plan.md` §G.1).

## 3. 요구사항 (GEARS, 16개)

식별자 `REQ-WBL-###`. 임계값 숫자는 확정된 D1~D7 기준이며 코드에서는 상수 한 곳에만 둔다(REQ-WBL-008).

### 서버 — 판정값 계산

- **REQ-WBL-001** (응답 필드) 종목 표 응답(`/api/stage/overview`)의 종목 항목은 선택 필드 `weak_base`를 가진다. `weak_base`는 타입이 정해진 모델이다: 값 필드 6개(`rs_12m_13w_ago`, `box_width_13w_pct`, `drawdown_52w_pct`, `rs_3m_change`, 그리고 판정 2개 `collapsed_leader`·`base_candidate`) 모두 **3상태** `{value, reason}`이다(`value`는 수 또는 불리언 또는 null, 결측이면 `value: null` + `reason` 코드). 이 필드가 없는 응답을 받아도 기존 클라이언트는 기존과 같게 동작한다.
- **REQ-WBL-002** (13주 전·현재 RS 출처) 엔진은 `relative_strength.RS_12M_Rating`을 주봉 정규 격자의 기준일과 기준일보다 **13칸 앞선 날짜**(달력 91일이 아니다) 두 날짜에서 날짜 집합 단위의 일괄 질의(종목별 질의 아님)로 읽는다. `weak_base.rs_12m_13w_ago`는 그 13칸 전 값이다. **"현재 RS"의 출처도 이 질의의 기준일 값이다.** `StageStock.rs_12m`은 결측을 0.0으로 채워 내려보내므로(`stage_service.py:397` 부근 `or 0.0`) 판정 입력으로 쓰지 않는다. 어느 날짜든 행이 없거나 값이 결측이면 `value: null` + 이유다(0 대체 금지).
- **REQ-WBL-003** (무너진 옛 주도주) 종목은 `rs_12m_13w_ago ≥ 85` AND 기준일 `RS_12M_Rating < 60`(REQ-WBL-002 출처) AND `avg_tv_5d ≥ 50억`이면 `weak_base.collapsed_leader.value = true`다. 어느 입력이든 결측이면 `value: null` + 이유이며 `false`로 대체하지 않는다. 거래대금 하한은 `trading_value_metrics.TvThresholds.leader_floor`를 읽는다(새 상수를 만들지 않는다).
- **REQ-WBL-004** (13주 박스 폭) `weak_base.box_width_13w_pct`는 기준일을 포함한 격자 최근 13칸의 주봉 `High` 최댓값과 `Low` 최솟값으로 `(최고 − 최저) / 최저 × 100`이다. 13칸이 다 차지 않으면 결측이다.
- **REQ-WBL-005** (낙폭) `weak_base.drawdown_52w_pct`는 `(Close / MAX52 − 1) × 100`(음수)이다(D4). `MAX52`가 없거나 0이면 결측이다.
- **REQ-WBL-006** (RS 3개월 변화) `weak_base.rs_3m_change`는 같은 종목 `RS_3M_Rating`의 현재 값에서 격자 13칸 전 값을 뺀 포인트 차이다(D5). 둘 중 하나라도 결측이면 결측이다.
- **REQ-WBL-007** (베이스 후보) 종목은 `drawdown_52w_pct ≤ −20` AND `weekly30.slope_state == "flat"`(S2, ±1%·4칸) AND `box_width_13w_pct ≤ 30` AND `rs_3m_change ≥ 5`이면 `weak_base.base_candidate.value = true`다. 입력 하나라도 결측이면 `value: null` + 이유다. 모든 비교는 "이상/이하"이며 경계값은 포함한다.
- **REQ-WBL-008** (임계값 한 곳) 이 SPEC이 새로 정하는 임계값(85, 60, −20, 30, 5, 그리고 섹터 방향 경계 ±1.0)은 새 모듈 `my_chart/analysis/weak_base.py`의 상수 한 곳에만 있다. 거래대금 하한 50억은 새 상수가 아니라 `TvThresholds.leader_floor`를 읽어 메타에 **그대로 복사해 싣는다**(상수 두 곳 발산 방지). 응답 루트의 `weak_base_thresholds`가 이 값들을 내려보내고, 프론트는 이 메타로만 임계값을 안다(하드코딩하지 않는다).
- **REQ-WBL-009** (조회 규율) 계산이 일으키는 주봉 질의는 날짜 단위 일괄이며 종목 수와 무관하게 상수 횟수(전체 3회 이하: `RS_12M_Rating`과 `RS_3M_Rating`을 두 날짜(기준일·13칸 전)에서 각각 1회·13칸 `High/Low/Close/MAX52` 1회)다. 기울기 입력은 기존 응답 필드 `weekly30.slope_state`(S2)를 재사용하므로 새 `SMA30` 질의가 없고, `RS_1M_Rating` 질의는 섹터 집계(REQ-WBL-011)에만 있다. 종목별 질의는 없다.
- **REQ-WBL-010** (결측과 격리) 값이 없을 때는 REQ-WBL-001의 `{value: null, reason: <코드>}` 3상태이고 0·빈 문자열·`false`로 채우지 않는다. 계산 예외는 잡아서 기존 필드를 지키고 새 필드는 이유 코드 `calc_unavailable` 결측으로 채운다(REQ-PBG-015·REQ-VLD 관용과 같다).

### 서버 — 섹터 RS 1개월 방향

- **REQ-WBL-011** (섹터 집계) 섹터 순위 응답(`GET /api/sectors/ranking`)의 각 섹터 항목은 선택 필드 `rs_1m_med`(소속 종목 `RS_1M_Rating` 중앙값, 결측 제외, `rs_med`와 같은 규칙)와 `rs_1m_med_prev`(**직전 격자 날짜 = `grid.dates[-2]`**의 같은 값), `rs_1m_dir`(`up|flat|down`)을 가진다. 방향은 두 값의 차가 ±1.0포인트 경계 이내면 `flat`이다(경계 포함, 상수 한 곳). 유효 종목이 없으면 세 값 필드는 `null`이고 이유 코드는 형제 필드 `rs_1m_reason`(문자열 또는 null)에 둔다(기존 `rs_med`가 맨 `float | None`인 관례를 따라 래핑하지 않는다). `market` 쿼리는 섹터 소속 종목 집합을 기존 순위와 **같은 규칙으로** 거른다. `period` 쿼리는 이 세 필드에 영향이 없다(RS 등급은 기준일 값이다). 새 열은 ⓔ 배지(추정값 표시)를 달지 않는다 — 평범한 값과 방향 라벨뿐이다(`SectorRankingTable.m4.test.tsx:144-148`의 ⓔ 배지 5개 단언 보존). 새 열은 정렬 대상이 아니다. 새 주봉 질의는 두 날짜(`dates[-1]`, `dates[-2]`)의 `RS_1M_Rating`을 한 번에 읽는 일괄 1회이며 섹터 수·종목 수와 무관하다.

### 화면

- **REQ-WBL-012** (목록 선택과 배선) 종목 탐색기는 목록 선택 칩 두 개("무너진 옛 주도주", "베이스 후보")를 보인다(D1=A). 하나를 켜면 표는 기존 필터(Stage·섹터·시장)를 통과한 집합 중 해당 판정 `value`가 `true`인 종목만 보인다. 결과가 비면 빈 상태 문구가 막은 조건 이름을 보인다. 푸터 종목 수·빈 상태·표는 같은 술어를 통과한 같은 집합을 센다(기존 `filterCandidates` 단일 출처 원칙). 부모 `StockExplorer`가 응답의 `weak_base`와 `weak_base_thresholds`를 `StockTable`과 칩 바에 실제로 넘긴다.
- **REQ-WBL-013** (열 구성) 목록이 켜지면 표는 기존 열 뒤에 그 목록의 **새 근거 열**을 더한다(D2=A). 새 열: 무너진 옛 주도주 = `RS 13주 전`, `낙폭`(2개). 베이스 후보 = `30주선 기울기`(응답의 `weekly30.sma30_slope_4w_pct`와 `slope_state` 라벨을 보인다 — 현재 표에는 이 값을 보이는 열이 없고 Stage 칸의 툴팁에만 있다), `박스 폭`, `RS3M 변화`, `낙폭`(4개). **재사용하는 기존 열(새로 만들지 않는다)**: 현재 RS(`rs_12m` 열), 5일대금(`avg_tv_5d` 열), Stage 열. 근거값이 결측인 칸은 "—"이고 칸 설명(`title`)에 이유가 나온다.
- **REQ-WBL-014** (접기 동작) 목록이 켜져 새 근거 열이 더해진 상태에서 좁은 화면 접기(`COLLAPSE_ORDER`)는 **기존 열 순서 그대로** 먼저 접히고, 새 근거 열은 접히지 않는 열(목록 모드 한정)로 취급된다. `COLLAPSE_ORDER`와 `INVARIANT_COLUMN_KEYS` 상수 배열 자체는 바꾸지 않는다. 목록이 꺼지면 접기 결과는 이 SPEC 이전과 같다.
- **REQ-WBL-015** (섹터 표시) 섹터 순위 표는 `rs_1m_med`와 방향 표지(텍스트 라벨 포함)를 보인다(D7). 새 열의 위치는 `RS 80+ 비중` 열 **바로 오른쪽**이다(`RS Avg`·`RS Med`·`RS 80+ 비중` 세 열의 인접 관계를 보존한다 — `SectorRankingTable.rsMed.test.tsx`(인접 단언, 51-58행 부근)). 결측은 "—"와 이유 설명이다.

### 보존

- **REQ-WBL-016** (보존) 목록 칩을 하나도 켜지 않은 상태의 표·열·순서·푸터는 이 SPEC 이전과 같다. `price_badges.py`, `stage_classifier.py`, 주봉·일봉 DB 기록 경로, `FilterBar` 프리셋 3종과 개수는 바뀌지 않는다.

## 3.1 HISTORY

| 버전 | 날짜 | 변경 |
|------|------|------|
| 0.1.0 | 2026-12-03 | 초안(plan 단계) |
| 0.1.1 | 2026-12-03 | plan-auditor 1차(FAIL 0.71)·2차(FAIL 0.75) 결함 반영: 3상태 모델, 현재 RS 출처, 상수 정합, 접기 동작, 섹터 파라미터, 30주 기울기 신규 열, 추적표. 3차 PASS 0.86 |
| 0.2.0 | 2026-12-03 | 리더 확정(D1~D7, 근거=작업자 권장안) 반영, 미결 표시 해소, 웨이브 B 재확인 조항, 후보 수 M0 측정 |
| 0.2.1 | 2026-12-03 | run M0 개정: 병합 main(0eb7795) 재조회 사실 반영(t40 `dd_52w_pct` 정의 동일 재사용·t41 `rs_missing_reason` 재사용), 재감사 iter4 선택 결함 D3·D5~D11 처리(REQ-009 질의 목록 정리, 옛 문구 해소, HISTORY 순서) |

## 4. 인수 기준 요약

상세는 `acceptance.md`(AC-WBL-001~015, 15개). 요구사항↔인수 기준 대응은 `acceptance.md` §3 표.

### 4.1 Out of Scope — 이 SPEC이 하지 않는 것

- 알림·저장 목록·관심종목 연동
- 백테스트·후보 추적 이력
- 정의 수치 사용자 조정 UI
- 새 탭
- S2 엔진(`price_badges.py`) 변경

이유와 후속 후보는 §1.4.

## 5. 범위와 제약

- 새 응답 필드는 모두 선택이고 기본값이 있다.
- 운영 DB에 쓰지 않는다. 시험은 픽스처 DB(`tests/fixtures/frozen/…`)와 합성 DB만 쓴다.
- 새 API 함수를 `frontend/src/api/stage.ts`에 추가하지 않는다(15개 시험이 이 모듈만 모의한다). 응답 필드 추가로만 해결한다.
- 시험 설정: `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`, `-p tsconfig.test.json` 오류 0건(main 기준선 0건).

## 6. 열린 위험

| 위험 | 영향 | 대응 |
|------|------|------|
| 후보 수가 작다(베이스 0~9) | 목록이 비어 보일 수 있다 | 빈 상태 문구에 "조건 N개 중 무엇이 막았나"를 보인다(REQ-WBL-012 빈 상태). D4·D5 확정 값(−20, +5)이 수를 정한다. M0 실측: 최근 4개 격자 날짜에서 베이스 4~10개, 무너진 13~18개(progress.md §E.2) |
| `MAX52`가 주봉 고점이라 일중 고점보다 낮다 | 낙폭이 과소 | 정의를 "주봉 기준 52주 고점"으로 문서화 |
| 격자 13칸 전 날짜가 주중 휴장·부분 바로 어긋남 | 13주 전 RS 결측 | 정규 격자만 쓰고(`compute_weekly_grid`) 결측은 이유 코드로 드러낸다 |
