---
id: SPEC-STAGE-EARLY-SLOPE-001
title: "Stage 2 Early는 장기선이 가파르게 내려가면 Stage 2에서 뺀다 — 기본 분기 기울기 문턱"
version: "0.2.0"
status: in-progress
created: 2026-12-03
updated: 2026-12-04
author: jw
priority: P2
phase: "v0.6.0 target"
module: "my_chart/analysis/stage_classifier.py"
lifecycle: spec-anchored
tags: "stage, weinstein, stage2-early, slope, aside-I22, t56"
tier: M
---

# SPEC-STAGE-EARLY-SLOPE-001

## HISTORY

| 버전 | 날짜 | 변경 |
|---|---|---|
| 0.1.0 | 2026-12-03 | plan 초안. 카드 t56(웨이브 8, aside 12-03 I22). 결정 D1~D6은 작업자 권장안을 전제로 작성 |
| 0.2.0 | 2026-12-04 | 사용자가 D1~D6 전부 작업자 권장안으로 확정(리더 전달). 선택되지 않은 갈래(두 번째 문턱·경고 필드·Stage 1 이동·기울기 0 처리·응답 노출)를 요구사항·AC에서 정리 |

> 카드 t56. 출처: aside `MyChart스캔_2026-12-03.html` §8 (I22). 조사 근거는 `research.md`. 이 SPEC은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **상태**: 결정 D1~D6은 2026-12-04 사용자가 확정했다(§5). 미결정 항목 없음. run은 t52가 main에 병합된 뒤 리더가 따로 지시한다.

## 1. 배경과 목표

### 1.1 문제

`classify_stage`의 마지막 기본 분기는 `Close > 장기선`이기만 하면 기울기를 보지 않고 "Stage 2 Early"로 판정한다(`stage_classifier.py` 147-151행, research §1). 장기선이 내려가는 중이어도 종가가 선 위에 있으면 Stage 2다. 레인보우로보틱스 12-03은 30주선 16칸 기울기가 -21.2%인데 30주 기준 Stage 2 Early였다.

운영 DB 12-03 실측(research §4): 30주 Stage 2 571개 중 Early 472개, 그중 기울기 ≤ 0 이 407개(-5% 미만 343개). 40주는 393개 중 Early 279개, 기울기 ≤ 0 이 188개.

### 1.2 사전 조사가 정한 것

- 장기선이 반드시 올라야 Stage 2인 것은 아니다. 과거 성과(research §3)에서 30주 기준 기울기 -5%보다 완만한 Early는 정식 Stage 2와 성과가 같다(13주 초과 -0.3% vs -0.4%). 40주는 -0.6%·-1.0% 대 -0.0%로 약간 낮다. 사용자도 "반드시 올라야 한다"에 동의하지 않았다.
- -10%보다 가파른 Early는 하락 추세 안의 반등에 가깝다(13주 초과 -3.3% 이하, 13주 뒤 선이 오른 비율 47% 이하).
- 새 분기를 기본 분기 안에 두면 Stage 3·1 판정과 겹치지 않는다(research §1: 새 문턱이 Stage 3의 기울기 범위 ±2% 밖).
- 30주·40주는 분류기를 같이 쓰고 기울기 단위(비율)도 같다(research §2). 규칙 하나가 둘 다에 적용된다.

### 1.3 목표

기본 분기에서 `Close > 장기선` 이면서 16주 기울기가 문턱보다 가파르게 내려가는 종목을 Stage 2 Early에서 빼서 Stage 4(새 세부명)로 보낸다. 나머지는 지금과 같다. 한 곳(분류기)의 변경이 Stage 2 개수·섹터 Stage 2 %·진입 후보에 전파된다.

### 1.4 Out of Scope — 이 SPEC이 하지 않는 것

- 기울기 0(NULL 접힘 의심) 처리(결정 D5 — 리더가 별도 카드로 큐에 올림).
- 프런트 코드 변경, 새 응답 필드, 새 배지 색, 문턱 값의 응답 노출(결정 D6).
- 정식 Stage 2(우선순위 2)·Stage 3·Stage 1·Stage 4(우선순위 1) 조건 변경.
- Stage 3 근접 상수(주석 ±3% vs 코드 7%) 불일치 정리.

## 2. 용어

- **16주 기울기**: 장기선의 16칸(주) 변화율. 40주는 저장 열 `SMA40_Trend_4M`, 30주는 격자 16칸 전 SMA30 대비. 비율이다(-0.21 = -21%).
- **Rebound**: 종가가 장기선 위인데 장기선이 가파르게 내려가는 종목에 붙일 세부명(`Stage 4 Rebound`, 결정 D2).

## 3. 요구사항 (EARS)

- **REQ-ESL-001** — 기본 분기(우선순위 5)에서 `sma200_proxy > 0`·`close > sma200_proxy` 이고 `sma40_slope < _EARLY_REBOUND_SLOPE`(-0.10)이면, 분류기는 `stage=4`·`detail="Stage 4 Rebound"`를 반환한다.
- **REQ-ESL-002** — 같은 분기에서 `sma40_slope >= _EARLY_REBOUND_SLOPE`이면 분류기는 지금처럼 `stage=2`·`detail="Stage 2 Early"`를 반환한다. 경계값(= 문턱)은 Early다.
- **REQ-ESL-003** — 기울기 -10%~-5% 구간(결정 D1)은 Early를 유지한다(stage·detail이 현재와 같다). 문턱 상수는 `_EARLY_REBOUND_SLOPE = -0.10` 하나이고 -5% 문턱은 만들지 않는다.
- **REQ-ESL-004** — 우선순위 1~4(Stage 4·2·3·1)의 판정 입력과 결과는 변하지 않는다. 새 분기는 기본 분기 안에서만 작동한다.
- **REQ-ESL-005** — 기본 분기에서 `close <= sma200_proxy`(Stage 4 Late)이면 기울기와 무관하게 결과가 지금과 같다.
- **REQ-ESL-006** — 30주 입력(`ma_weeks=30`)과 40주 입력은 같은 `classify_stage` 경로를 지나 같은 문턱을 쓴다(결정 D4). 문턱은 모듈 상수 하나이며 주석에 근거(research §3)를 적는다.
- **REQ-ESL-007** — 진입 후보 선별(`screen_stage2_entry`, `_screen_from_stocks`)은 조건 1(`stage == 2`)에서 Rebound 종목을 제외한다. 별도 코드 변경 없이 성립해야 한다.
- **REQ-ESL-008** — 종목 분포(`/api/stage/overview`의 `distribution`, `by_sector`)와 `all_stocks`는 Rebound를 `stage=4`로 집계하고 `stage_detail`에 `"Stage 4 Rebound"` 문자열을 내린다.
- **REQ-ESL-009** — 섹터 Stage 2 비율(섹터 표·소분류 `stage2_pct`·섹터 고급·전환 감지의 Stage 2 비율)은 같은 분류기를 따라 Rebound를 Stage 2 분자에서 뺀다. 이 계층의 코드는 바꾸지 않는다.
- **REQ-ESL-010** — 분류 불가 판정(`classify_stage_or_none`: SMA10·SMA40 NULL, 30주 기울기 None)은 변하지 않는다.
- **REQ-ESL-011** — 프런트엔드는 코드를 바꾸지 않는다. `Stage 4 Rebound`(stage=4)는 `stage-badge--s4` 배지로 그려진다. `Stage 2 Early`(stage=2)의 배지는 이 SPEC 전후 같다: rs_12m이 60보다 크면 `stage-badge--s2-strong`, 이하면 `stage-badge--s2`다(세부명 `Stage 2 Early`에는 'entry' 문자열이 없어 `includes('entry')` 가지는 히트하지 않는다 — StockTable.tsx `getStageBadgeClass` 108-124행, 재감사 D1 반영). `includes('entry')` 판별이 Rebound를 오분류하지 않는다.
- **REQ-ESL-012** — 기울기 0.0·NULL 접힘 처리(40주 로더 `float(r[4] or 0.0)`)는 이 SPEC에서 바꾸지 않는다(결정 D5).
- **REQ-ESL-013** — 백엔드 응답 스키마는 `stage_detail`을 자유 문자열(`str | None`)로 받으므로 새 세부명 때문에 응답 검증이 실패하지 않는다. 응답 키 집합은 늘지 않는다.
- **REQ-ESL-014** — 이 변경은 기본 응답 의미를 바꾸므로, 변경 요약(Stage 2 개수 감소, 섹터 Stage 2 %, 진입 후보, 새 세부명)을 CHANGELOG와 aside 회신용 문구(plan §H)에 남긴다.

## 4. 사전 확인 요약 (research.md)

| 항목 | 결과 | 근거 |
|---|---|---|
| 새 분기 위치 | 우선순위 5 안. Stage 3(±2%)·1(<0.5%)과 겹치지 않음 | research §1 |
| 기울기 단위 | 30주·40주 모두 비율 | research §2 |
| 12-03 분포(확정안) 30주 | S2 571→307, S4 1876→2140, Early 472→208 | research §4 |
| 12-03 분포(확정안) 40주 | S2 393→316, S4 2040→2117, Early 279→202 | research §4 |
| 기울기 0·NULL | 12-03 Early 영향 1건. 별도 카드(결정 D5) | research §5 |
| 프런트 | 세부명 열거 없음, 색은 stage 정수 기준 | research §6 |

## 5. 확정된 결정 (2026-12-04, 사용자 → 리더 전달)

근거 수치는 모두 `research.md` §3·§4다.

| 결정 | 확정 내용 | 근거 |
|---|---|---|
| D1 | -10%~-5% 구간은 Stage 2 Early 유지. 문턱 상수는 -0.10 하나 | 13주 초과 -1.4%(정식 -0.4%), 13주 뒤 선 상승 58%, 정식 Stage 2 전환 21%(정식 31%). 기울기는 기존 `stage_basis.sma40_slope_pct`로 읽힌다 |
| D2 | -10% 미만은 Stage 4 + 세부명 `Stage 4 Rebound` | 12-03 기준 30주 Stage 4 +264, 40주 +77. 13주 초과 -3.3~-8.1% |
| D3 | 문턱 -10%, 경계(= 문턱)는 Early | -20~-10% 구간부터 13주 초과가 정식과 뚜렷이 갈린다 |
| D4 | 30주·40주 동시 적용 | 분류기가 단일 경로. 가파른 구간은 두 기준이 같은 모양 |
| D5 | 기울기 0·NULL 접힘은 이 SPEC에서 제외 | 리더가 별도 카드로 큐에 올림. 12-03 40주 NULL 24종목 중 Early는 1개 |
| D6 | 문턱 값은 응답에 노출하지 않음 | 응답 키 집합 불변, `stage_detail` 문자열로만 구분 |

이 결정으로 문서에서 뺀 것: -5% 두 번째 문턱 상수와 Stage 1 이동, `Early + 경고` 응답 필드, 기울기 0 처리 변경, 문턱의 `stage_basis` 노출.

## 6. 응답 계약 변경 (aside 회신)

기본 응답의 의미가 바뀐다. aside 회신용 변경 요약은 plan §H에 확정 결정(D1~D6) 기준으로 적었다. 요지: 종가가 장기선 위여도 16주 기울기가 -10%보다 가파르면 `stage=4`, `stage_detail="Stage 4 Rebound"`이고, 응답 키 집합은 늘지 않는다.

## 7. 비기능

- 한 번의 분류 호출 비용은 비교 한 번이 늘 뿐이다. 응답 키 집합은 늘지 않는다.
- 운영 DB·테마 캐시에 쓰지 않는다. 개발 서버를 띄우지 않는다.
