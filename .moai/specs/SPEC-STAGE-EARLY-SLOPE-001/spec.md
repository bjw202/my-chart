---
id: SPEC-STAGE-EARLY-SLOPE-001
title: "Stage 2 Early는 장기선이 가파르게 내려가면 Stage 2에서 뺀다 — 기본 분기 기울기 문턱"
version: "0.1.0"
status: draft
created: 2026-12-03
updated: 2026-12-03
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
| 0.1.0 | 2026-12-03 | plan 초안. 카드 t56(웨이브 8, aside 12-03 I22). 결정 D1~D6은 사용자 확정 전이며 작업자 권장안을 전제로 작성했다 |

> 카드 t56. 출처: aside `MyChart스캔_2026-12-03.html` §8 (I22). 조사 근거는 `research.md`. 이 SPEC은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **상태**: 결정 D1~D6은 `[NEEDS CLARIFICATION]`이다(§5). 권장안을 전제로 REQ·AC를 썼다.

## 1. 배경과 목표

### 1.1 문제

`classify_stage`의 마지막 기본 분기는 `Close > 장기선`이기만 하면 기울기를 보지 않고 "Stage 2 Early"로 판정한다(`stage_classifier.py` 155-158행, research §1). 장기선이 내려가는 중이어도 종가가 선 위에 있으면 Stage 2다. 레인보우로보틱스 12-03은 30주선 16칸 기울기가 -21.2%인데 30주 기준 Stage 2 Early였다.

운영 DB 12-03 실측(research §4): 30주 Stage 2 571개 중 Early 472개, 그중 기울기 ≤ 0 이 407개(-5% 미만 343개). 40주는 393개 중 Early 279개, 기울기 ≤ 0 이 188개.

### 1.2 사전 조사가 정한 것

- 장기선이 반드시 올라야 Stage 2인 것은 아니다. 과거 성과(research §3)에서 기울기 -5%보다 완만한 Early는 정식 Stage 2와 성과가 같다(13주 초과 -0.3% vs -0.4%). 사용자도 "반드시 올라야 한다"에 동의하지 않았다.
- -10%보다 가파른 Early는 하락 추세 안의 반등에 가깝다(13주 초과 -3.3% 이하, 13주 뒤 선이 오른 비율 47% 이하).
- 새 분기를 기본 분기 안에 두면 Stage 3·1 판정과 겹치지 않는다(research §1: 새 문턱이 Stage 3의 기울기 범위 ±2% 밖).
- 30주·40주는 분류기를 같이 쓰고 기울기 단위(비율)도 같다(research §2). 규칙 하나가 둘 다에 적용된다.

### 1.3 목표

기본 분기에서 `Close > 장기선` 이면서 16주 기울기가 문턱보다 가파르게 내려가는 종목을 Stage 2 Early에서 빼서 Stage 4(새 세부명)로 보낸다. 나머지는 지금과 같다. 한 곳(분류기)의 변경이 Stage 2 개수·섹터 Stage 2 %·진입 후보에 전파된다.

### 1.4 범위 밖

- 기울기 0(NULL 접힘 의심) 처리(D5).
- 프런트 코드 변경, 새 응답 필드, 새 배지 색(D6 권장안 기준).
- 정식 Stage 2(우선순위 2)·Stage 3·Stage 1·Stage 4(우선순위 1) 조건 변경.
- Stage 3 근접 상수(주석 ±3% vs 코드 7%) 불일치 정리.

## 2. 용어

- **16주 기울기**: 장기선의 16칸(주) 변화율. 40주는 저장 열 `SMA40_Trend_4M`, 30주는 격자 16칸 전 SMA30 대비. 비율이다(-0.21 = -21%).
- **Rebound**: 종가가 장기선 위인데 장기선이 가파르게 내려가는 종목에 붙일 세부명(가칭 `Stage 4 Rebound`, D2).

## 3. 요구사항 (EARS)

- **REQ-ESL-001** — 기본 분기(우선순위 5)에서 `sma200_proxy > 0`·`close > sma200_proxy` 이고 `sma40_slope < _EARLY_REBOUND_SLOPE`(권장 -0.10)이면, 분류기는 `stage=4`·`detail="Stage 4 Rebound"`를 반환한다.
- **REQ-ESL-002** — 같은 분기에서 `sma40_slope >= _EARLY_REBOUND_SLOPE`이면 분류기는 지금처럼 `stage=2`·`detail="Stage 2 Early"`를 반환한다. 경계값(= 문턱)은 Early다.
- **REQ-ESL-003** — 기울기 -10%~-5% 구간(D1)은 권장안에서 Early를 유지한다(stage·detail이 현재와 같다). D1에서 (나)가 선택되면 이 구간을 Stage 1로 보내는 두 번째 문턱 상수를 추가한다.
- **REQ-ESL-004** — 우선순위 1~4(Stage 4·2·3·1)의 판정 입력과 결과는 변하지 않는다. 새 분기는 기본 분기 안에서만 작동한다.
- **REQ-ESL-005** — 기본 분기에서 `close <= sma200_proxy`(Stage 4 Late)이면 기울기와 무관하게 결과가 지금과 같다.
- **REQ-ESL-006** — 30주 입력(`ma_weeks=30`)과 40주 입력은 같은 `classify_stage` 경로를 지나 같은 문턱을 쓴다(D4). 문턱은 모듈 상수 하나이며 주석에 근거(research §3)를 적는다.
- **REQ-ESL-007** — 진입 후보 선별(`screen_stage2_entry`, `_screen_from_stocks`)은 조건 1(`stage == 2`)에서 Rebound 종목을 제외한다. 별도 코드 변경 없이 성립해야 한다.
- **REQ-ESL-008** — 종목 분포(`/api/stage/overview`의 `distribution`, `by_sector`)와 `all_stocks`는 Rebound를 `stage=4`로 집계하고 `stage_detail`에 `"Stage 4 Rebound"` 문자열을 내린다.
- **REQ-ESL-009** — 섹터 Stage 2 비율(섹터 표·소분류 `stage2_pct`·섹터 고급·전환 감지의 Stage 2 비율)은 같은 분류기를 따라 Rebound를 Stage 2 분자에서 뺀다. 이 계층의 코드는 바꾸지 않는다.
- **REQ-ESL-010** — 분류 불가 판정(`classify_stage_or_none`: SMA10·SMA40 NULL, 30주 기울기 None)은 변하지 않는다.
- **REQ-ESL-011** — 프런트엔드는 코드를 바꾸지 않는다. `Stage 4 Rebound`(stage=4)는 `stage-badge--s4` 배지로 그려지고, `Stage 2 Early`(stage=2)는 `stage-badge--s2-entry`를 유지한다. `includes('entry')` 판별이 Rebound를 오분류하지 않는다.
- **REQ-ESL-012** — 기울기 0.0·NULL 접힘 처리(40주 로더 `float(r[4] or 0.0)`)는 이 SPEC에서 바꾸지 않는다(D5).
- **REQ-ESL-013** — 백엔드 응답 스키마는 `stage_detail`을 자유 문자열(`str | None`)로 받으므로 새 세부명 때문에 응답 검증이 실패하지 않는다. 응답 키 집합은 늘지 않는다.
- **REQ-ESL-014** — 이 변경은 기본 응답 의미를 바꾸므로, 변경 요약(Stage 2 개수 감소, 섹터 Stage 2 %, 진입 후보, 새 세부명)을 CHANGELOG와 aside 회신용 문구(plan §H)에 남긴다.

## 4. 사전 확인 요약 (research.md)

| 항목 | 결과 | 근거 |
|---|---|---|
| 새 분기 위치 | 우선순위 5 안. Stage 3(±2%)·1(<0.5%)과 겹치지 않음 | research §1 |
| 기울기 단위 | 30주·40주 모두 비율 | research §2 |
| 12-03 분포(안 가) 30주 | S2 571→307, S4 1876→2140, Early 472→208 | research §4 |
| 12-03 분포(안 가) 40주 | S2 393→316, S4 2040→2117, Early 279→202 | research §4 |
| 12-03 분포(안 나) 30주 | S1 42→121, S2 228, S4 2140 | research §4 |
| 12-03 분포(안 나) 40주 | S1 42→91, S2 267, S4 2117 | research §4 |
| 기울기 0·NULL | 12-03 Early 영향 1건. 별도 카드 권장 | research §5 |
| 프런트 | 세부명 열거 없음, 색은 stage 정수 기준 | research §6 |

## 5. 사용자 결정 후보 (`[NEEDS CLARIFICATION]`)

각 결정에 선택지·작업자 권장안·권장 전제조건·근거 수치를 둔다. 모든 수치는 research.md다.

### D1 [NEEDS CLARIFICATION] — 기울기 -10%~-5% 구간 처리

| 선택지 | 효과 (12-03 운영 DB) | 근거 |
|---|---|---|
| (가) Early 유지 (**권장**) | 30주 Stage 2 307 / 40주 316 | 13주 초과 -1.4%(정식 -0.4%), 13주 뒤 선 상승 58%, 정식 Stage 2 전환 21%(정식 31%). 약하지만 하락 추세 반등과는 다르다 |
| (나) Stage 1로 보냄 | 30주 S1 121 / S2 228, 40주 S1 91 / S2 267 | Stage 1 정의는 `|기울기|<0.5%`·근접 ±5%인데 이 구간은 선이 5~10% 내려가는 중이라 정의와 어긋난다. 30주 Stage 1이 42 → 121(2.9배)로 늘어 의미가 흐려진다 |
| (다) Early 유지 + 경고 표시 | (가)와 같은 분포 + 새 응답 필드·프런트 표시 필요 | 기존 `stage_basis.sma40_slope_pct`가 이미 기울기(%)를 내려 화면에서 읽을 수 있다. 새 필드는 계약 변경과 프런트 시험이 늘어난다 |

권장 전제조건: -10~-5% 구간에서 "정식 Stage 2보다 약하다"는 정보가 `sma40_slope_pct`로 이미 전달되고, Stage 1의 정의를 흐리지 않는 것을 우선할 때. (가)에서는 문턱 상수가 하나(-0.10)이고 -5% 상수는 정의하지 않는다(쓰이지 않는 상수는 만들지 않는다).

### D2 [NEEDS CLARIFICATION] — -10% 미만의 이동처와 세부명

| 선택지 | 효과 | 근거 |
|---|---|---|
| (가) Stage 4 + `Stage 4 Rebound` (**권장**) | 30주 S4 +264, 40주 S4 +77 | 선이 내려가는 중이라 Stage 4(하락) 구조다. 반등이라는 사실을 세부명으로 남긴다. 13주 초과 -3.3~-8.1%, 13주 뒤 선 상승 34~47% |
| (나) Stage 4 + 기존 `Stage 4 Late` | 같은 개수 | 세부명 변경이 없어 프런트·응답 문자열 변화가 없다. 단 `Stage 4 Late`는 "종가가 선 아래"라는 뜻(코드 156-158행)이라 의미가 섞인다 |
| (다) Stage 1 | 30주 S1 +264 | Stage 1 정의와 어긋난다(선이 -10% 이상 내려가는 중) |

권장 전제조건: aside가 "하락 추세 안 반등"을 구분해 읽고 싶을 때. 이름 후보: `Stage 4 Rebound`(권장) / `Stage 4 Bounce` / `Stage 4 Counter`. 프런트는 stage 정수로 색을 정하고 `includes('entry')`만 문자열을 보므로 이름 선택이 프런트 코드에 영향이 없다(research §6).

### D3 [NEEDS CLARIFICATION] — 문턱 값

| 선택지 | 효과 | 근거 |
|---|---|---|
| -10% (**권장**, D1 (가) 전제) | 30주 Early 472→208, 40주 279→202 | 표의 -20~-10% 구간부터 13주 초과가 -3.3%로 정식(-0.4%)과 뚜렷이 갈린다 |
| -5%·-10% 두 문턱 (D1 (나) 전제) | 30주 Early 472→129 | 위 (나)의 선택 시 필요 |
| -15% 등 더 가파른 값 | 이 SPEC은 -20%·-10% 구간 경계만 측정했다 | 15%는 표본 구간 사이라 근거가 없다 |

권장 전제조건: D1에서 (가)를 고를 때. 문턱은 상수 하나로 두고 경계(= 문턱)는 Early다.

### D4 [NEEDS CLARIFICATION] — 30주·40주 동시 적용

| 선택지 | 근거 |
|---|---|
| 동시 (**권장**) | 데이터가 같은 모양(40주 13주 초과 -9.3·-4.2·-2.2%). 분류기가 단일 경로라 추가 코드가 없다 |
| 30주만 | `classify_stage`에 기간 매개변수와 분기가 필요해 코드가 늘고 두 기준의 의미가 갈린다 |

권장 전제조건: 40주 사용자가 있는 현재 화면 토글(`stage_ma`)이 두 기준을 같은 의미로 보여야 할 때.

### D5 [NEEDS CLARIFICATION] — 기울기 0(NULL 접힘 의심)을 이 SPEC에 넣을지

| 선택지 | 근거 |
|---|---|
| 제외, 별도 카드 (**권장**) | 12-03 40주 NULL 기울기 24종목 중 Early는 1개(나머지 Stage 4 Late 22·Stage 3 1). 저장된 0.0은 38개이며 전부 Stage 1이라 접힘이 아니라 실제 값이다. 이 SPEC의 문제(내려가는 선 위 Early)와 성격이 다르다 |
| 포함 | 40주 로더를 30주처럼 None 처리로 바꾸면 24종목이 분류 불가가 되고 분포·응답 계약이 더 바뀐다 |

권장 전제조건: 이 SPEC의 변경 범위(분류기 기본 분기 한 곳)를 작게 유지할 때. 과거 백테스트의 "기울기 0 Early" 423·408건의 원인(접힘/실제 0)은 확인하지 못했다.

### D6 [NEEDS CLARIFICATION] — 문턱 값을 응답에 노출할지

| 선택지 | 근거 |
|---|---|
| 노출 안 함 (**권장**) | aside는 `stage_detail`로 Rebound를 읽고 기울기는 기존 `stage_basis.sma40_slope_pct`로 읽는다. 응답 키 집합이 늘지 않아 키 단언 시험(PBG_STRIP_KEYS 등)이 영향받지 않는다 |
| `stage_basis`에 문턱 필드 추가 | 문턱이 바뀌어도 aside가 자동으로 읽는다. 응답 키·타입·시험·프런트 타입이 모두 바뀐다 |

권장 전제조건: 문턱이 자주 바뀌지 않을 때.

## 6. 응답 계약 변경 (aside 회신)

기본 응답의 의미가 바뀐다. 변경 요약 문구는 plan §H에 미리 적었다.

## 7. 비기능

- 한 번의 분류 호출 비용은 비교 한 번이 늘 뿐이다. 응답 키 집합은 늘지 않는다.
- 운영 DB·테마 캐시에 쓰지 않는다. 개발 서버를 띄우지 않는다.
