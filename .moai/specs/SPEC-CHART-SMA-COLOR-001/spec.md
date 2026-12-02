---
id: SPEC-CHART-SMA-COLOR-001
title: "차트 셀 SMA200(일봉)·SMA40(주봉) 선 색상 가시성 개선"
version: "0.3.0"
status: completed
created: 2026-12-02
updated: 2026-12-02
author: jw
priority: P2
phase: "v0.5.1 target"
module: "frontend/src/components/ChartGrid"
lifecycle: spec-anchored
tags: "chart, sma, color, contrast, accessibility, frontend"
issue_number: 0
tier: S
---

# SPEC-CHART-SMA-COLOR-001: 차트 셀 SMA200(일봉)·SMA40(주봉) 선 색상 가시성 개선

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 내용 |
| --- | --- | --- | --- |
| 0.1.0 | 2026-12-02 | jw | 초기 SPEC 작성 (Tier S). 칸반 카드 t33 `[Q2]` 대응. development_mode: tdd. issue_number: 0 (GitHub integration OFF). |
| 0.2.0 | 2026-12-02 | jw | plan-audit review-1(FAIL 0.76) 반영. D1: 보라색 `rgba(108,92,231,0.5)`는 거래량 막대가 아니라 RS 선(lineWidth 2, 기본 표시)임을 바로잡고 A2·§1.3·위험·수동 확인 항목을 고침. D2: REQ-SMACOL-004의 선 굵기·시리즈 집합을 검증할 AC-7(diff 기반 이진 검사) 추가, AC-4는 색·키 집합 검증으로 한정, AC-5/AC-6에 대응 요구 연결. D3·D4·D7·D10(plan·acceptance), D8(§4 과거 SPEC 언급), D5(§1.4 한 문장) 반영. D6·D9는 적용하지 않음(acceptance.md는 요청에 따라 유지, issue_number는 형제 SPEC 관례 유지). |
| 0.3.0 | 2026-12-02 | jw | 사용자 결정 반영(카드 t33). 장기선 색을 `#c084fc`에서 `#e879f9`(밝은 자홍)로 교체: 대비비 6.93, 색상각 292, RS 선과 45도, 캔들과 69~74도, 이동평균선과 최소 68도. `#c084fc`는 RS 선과 색상각 차이가 23도뿐이라 폐기. 감사 부채 D11(DoD 변경 파일 확인 제외 경로 추가)·D12(AC-7에 기준 SHA 존재 선행 조건) 해소. `maColors.ts` 분리안 승인 확인. |

---

## 1. Environment (환경)

### 1.1 문제 정의

차트 셀(`ChartCell`)에서 일봉 SMA200 선과 주봉 SMA40 선의 색이 `#073b4c`(어두운 청록)로 지정되어 있다. 차트 배경이 `#1a1a2e`이므로 두 색의 WCAG 대비비가 1.41:1에 불과해 선이 배경에 묻혀 사실상 보이지 않는다. 카드 원문: "차트 셀 SMA200(일봉)·SMA40(주봉) 선이 배경에 묻혀 안 보인다 — ChartCell.tsx:42·49의 색 #073b4c 를 어두운 배경에서 보이고 다른 이평선과 구분되는 색으로 바꾼다. 출처: swing-scan 장부 F05 (.moai/reports/swing-scan-feedback-2026-12-01.md Q2)".

### 1.2 관측된 현황 (이 워크트리, 2026-12-02 직접 확인)

| 항목 | 값 | 위치 |
| --- | --- | --- |
| 일봉 MA 색 | ema10 `#ff6b6b`, ema20 `#ffd166`, sma50 `#06d6a0`, sma100 `#118ab2`, sma150 `#9ca3af`, sma200 `#073b4c` | `frontend/src/components/ChartGrid/ChartCell.tsx` 36-43행 `MA_COLORS_DAILY` |
| 주봉 MA 색 | sma10 `#06d6a0`, sma20 `#118ab2`, sma30 `#9ca3af`, sma40 `#073b4c` | 같은 파일 45-50행 `MA_COLORS_WEEKLY` |
| 차트 배경 | `#1a1a2e` | 같은 파일 142행 |
| `#073b4c` 사용처 | `ChartCell.tsx:42`, `:49` 두 곳뿐 (`frontend/src`, `backend` grep) | - |
| RS 선 | 색 `rgba(108, 92, 231, 0.5)`, `lineWidth: 2`, 별도 가격 스케일 `rs-line`(눈금 숨김, 세로 여백 위 0.1·아래 0.3이라 가격 영역과 겹침), 초기 표시 `showRsLine = true`, 토글 버튼 있음 | 같은 파일 202-210행(시리즈), 60행(초기값), 373행(토글 버튼) |
| 거래량 막대 | 상승 `#ef535055`, 하락 `#1565ef55` (빨강·파랑 반투명, 보라 아님) | 같은 파일 222-230행 부근 |
| 개발 방법론 | `development_mode: "tdd"`, `test_coverage_target: 85` | `.moai/config/sections/quality.yaml` |

### 1.3 색 대비 측정값 (배경 `#1a1a2e` 기준, WCAG 상대 휘도 공식, python으로 재계산)

| 색 | 대비비 | 색상각(hue) | 비고 |
| --- | --- | --- | --- |
| `#073b4c` (현재 sma200/sma40) | 1.41 | 195 | 기준 미달 |
| `#ff6b6b` ema10 | 6.15 | 0 | - |
| `#ffd166` ema20 | 11.83 | 42 | - |
| `#06d6a0` sma50 | 9.04 | 164 | - |
| `#118ab2` sma100 | 4.31 | 195 | 본 SPEC 범위 밖 (§4) |
| `#9ca3af` sma150 | 6.72 | 218 | - |
| `#e879f9` (채택) | 6.93 | 292 | 같은 맵 내 최소 색상각 차이: 일봉 68(ema10), 주봉 74(sma30) |
| `#c084fc` (폐기) | 6.46 | 270 | RS 선과 색상각 차이 23이라 사용자 결정으로 폐기 |
| RS 선 `#6c5ce7` (불투명 환산) | 3.51 | 247 | 이동평균이 아님. 채택색과 색상각 차이 45 |
| RS 선 알파 0.5를 배경에 합성한 색 `#433b8a` | 1.81 | 246 | 실제로 화면에 보이는 RS 선 색에 가깝다 |

### 1.4 대비 기준 선택 근거와 색상각 지표의 한계

WCAG 2.x 1.4.11(비텍스트 대비)의 최소치는 3:1이다. 그러나 이동평균선은 선 굵기가 1(`lineWidth: 1`)로 얇아 같은 대비에서도 식별이 더 어렵다. 따라서 본 SPEC은 3:1보다 엄격한 **4.5:1**을 채택한다. 채택색 `#e879f9`는 6.93:1로 여유가 있다.

색상각 차이(REQ-SMACOL-003)는 어디까지나 근사 지표다. 채도가 낮은 회색(`#9ca3af`, 채도 약 0.11)의 색상각은 계산값일 뿐 의미가 약하다. 최종 판단은 DoD의 사람 눈 확인이 맡는다.

---

## 2. Assumptions (가정)

- A1. 일봉 sma200과 주봉 sma40은 모두 "장기선"이므로 같은 색을 쓴다. 주봉 sma10/sma20/sma30이 일봉 색을 키만 달리해 재사용하는 기존 설계와 같은 방식이다. 따라서 색 유일성 검사는 **맵 내부**에서만 적용한다.
- A2. 캔들 색(상승 `#ef5350`, 하락 `#1565ef`)과 거래량 막대(`#ef535055`/`#1565ef55`)는 변경하지 않는다. 채택색 `#e879f9`(색상각 292)는 상승 캔들(색상각 1)과 69도, 하락 캔들(색상각 218)과 74도 떨어져 있다. **RS 선**(`rgba(108,92,231,0.5)`, 굵기 2, 기본 표시)도 변경하지 않으며, 이동평균 색 맵(`MA_COLORS_*`)에 속하지 않으므로 REQ-SMACOL-003의 대상이 아니다. 이 범위 결정은 아래 A5에서 위험과 함께 기록한다.
- A3. 카드 출처 보고서(`.moai/reports/swing-scan-feedback-2026-12-01.md`)는 이 워크트리에 존재하지 않는다 (`ls` 결과 "No such file or directory"). 카드 본문만을 근거로 삼으며 보고서 내용은 추정하지 않는다.
- A4. 릴리스 목표 라벨 `v0.5.1 target`은 형제 SPEC 중 하나가 쓰는 라벨을 따른 계획용 표기다. 확정 릴리스가 다르면 `phase`만 고치면 되며, 본문에는 영향이 없다.
- A5. **결정 기록 (RS 선과 채택색)**: 0.2.0까지의 제안색 `#c084fc`(색상각 270)는 RS 선(색상각 247)과 차이가 23도뿐이라 사용자 결정(2026-12-02)으로 `#e879f9`(밝은 자홍, 색상각 292)로 바꿨다. RS 선과의 차이는 45도로 벌어졌지만 둘 다 보라에서 자홍 사이의 따뜻한 쪽이라 완전히 분리되지는 않는다. RS 선은 알파 0.5로 배경에 섞여 실제 대비비가 1.81이라 6.93인 장기선보다 훨씬 흐리고, 토글 버튼으로 끌 수 있다. 그래도 RS 선은 굵기 2의 선이고 기본으로 켜져 있으며 이동평균선과 같은 가격 영역을 가로지르므로 교차 지점에서 헷갈릴 위험이 남는다. 이 위험은 자동 판정이 불가능해 DoD의 수동 확인(RS 선 켬/끔 비교)으로 남기며, 병합 뒤 리더와 사용자가 화면에서 확인한다. 혼동이 확인되면 색 결정(plan.md M1)을 다시 연다.

---

## 3. Requirements (요구사항, GEARS)

### 3.1 요구사항

#### REQ-SMACOL-001 (Ubiquitous) — 일봉 SMA200 가시성

The daily chart cell shall draw the SMA200 line in a color whose WCAG contrast ratio against the chart background `#1a1a2e` is at least 4.5:1.

#### REQ-SMACOL-002 (Ubiquitous) — 주봉 SMA40 가시성

The weekly chart cell shall draw the SMA40 line in a color whose WCAG contrast ratio against the chart background `#1a1a2e` is at least 4.5:1.

#### REQ-SMACOL-003 (Ubiquitous) — 이평선 간 구분

The moving-average color set of each timeframe shall give SMA200 (daily) and SMA40 (weekly) a hue that differs by at least 45 degrees from the hue of every other moving-average color in the same set.

- 45도 기준은 "다른 이평선과 구분되는 색"이라는 카드 요구를 측정 가능하게 만든 값이다. 채택색의 최소 차이는 일봉 68도, 주봉 74도이며, 기각 후보(`#f472b6` 31도, `#fb923c` 15도)와 비교된다 (plan.md §A).
- 대상은 이동평균 색 맵의 키뿐이다. RS 선·캔들·거래량은 이 요구의 대상이 아니다 (A2, A5).

#### REQ-SMACOL-004 (Unwanted) — 범위 보존

The chart cell shall not change the color, the line width, or the series set of any moving average other than SMA200 (daily) and SMA40 (weekly).

- 색과 키 집합은 AC-4(런타임 테스트)가, 선 굵기와 시리즈 생성 코드는 AC-7(diff 기반 이진 검사)이 검증한다.

### 3.2 수용 기준 (Tier S 인라인, 상세 G/W/T는 acceptance.md)

| ID | 대응 요구 | 판정 (이진) |
| --- | --- | --- |
| AC-1 | REQ-SMACOL-001 | 일봉 맵의 `sma200` 색 대비비가 4.5 이상이다 |
| AC-2 | REQ-SMACOL-002 | 주봉 맵의 `sma40` 색 대비비가 4.5 이상이다 |
| AC-3 | REQ-SMACOL-003 | 각 맵에서 장기선 색상각과 나머지 모든 키의 색상각 차이가 45도 이상이다 |
| AC-4 | REQ-SMACOL-004 | 일봉 5개(ema10/ema20/sma50/sma100/sma150)와 주봉 3개(sma10/sma20/sma30)의 색이 변경 전 값과 같고, 두 맵의 키 집합이 변경 전과 같다 |
| AC-5 | REQ-SMACOL-001, 002 | `frontend/src`에서 대소문자 구분 없이 `073b4c`를 grep하면 0건이다 (테스트 파일 포함) |
| AC-6 | REQ-SMACOL-004 | frontend `typecheck`, `lint`, 기존 ChartGrid 테스트가 변경 전 기준선과 같은 결과로 통과한다 |
| AC-7 | REQ-SMACOL-004 | 기준 SHA가 실제 커밋이다(`git cat-file -e <기준 SHA>^{commit}` 종료 코드 0). 그 위에서 `ChartCell.tsx`의 diff에 `lineWidth`, `addLineSeries`, `maSeries`를 포함한 추가·삭제 줄이 0건이다 |

---

## 4. Exclusions (What NOT to Build)

### Out of Scope — 다른 이동평균선 색

- sma100(일봉)·sma20(주봉)의 `#118ab2`는 대비비 4.31로 4.5에 약간 못 미치지만 이번 카드의 대상이 아니다. 관측만 기록하고 변경하지 않는다.
- ema10/ema20/sma50/sma150(일봉)과 sma10/sma30(주봉)의 색은 그대로 둔다.

### Out of Scope — 차트의 다른 시각 요소

- 캔들 색, 거래량 막대 색, 격자선·글자색, 차트 배경색은 변경하지 않는다.
- RS 선(`rgba(108,92,231,0.5)`, 굵기 2)의 색·굵기·토글 동작은 변경하지 않는다. 제안색과의 혼동 위험은 A5와 DoD 수동 확인으로만 다룬다.
- 이동평균선 굵기(`lineWidth: 1`)와 표시되는 이평선 집합은 변경하지 않는다 (AC-7이 확인한다).
- 범례, 툴팁, 색 선택 UI 등 새로운 UI는 추가하지 않는다.

### Out of Scope — 구조 개선

- 배경색 `#1a1a2e`를 상수로 승격하는 작업은 하지 않는다. 테스트가 같은 값을 복제해 쓰는 위험은 plan.md §D에 기록한다.
- 사용자 지정 색, 테마 전환, 라이트 모드 대응은 하지 않는다.
- 출처 보고서(`swing-scan-feedback-2026-12-01.md`)의 다른 항목(Q1, S1~S9 등)은 이 SPEC에서 다루지 않는다.

### Out of Scope — 과거 SPEC 문서 수정

- `SPEC-WEEKLY-CHART-001`은 `spec.md` 169행과 `acceptance.md` 146행에서 sma40을 `#073b4c`(어두운 파랑)로 못 박고 있다. 이 문서는 과거 시점의 기록으로 보고 이번 작업에서 수정하지 않는다. 이 SPEC은 그 문서의 sma40 색 결정만 뒤집으며, 그 문서의 상태 필드나 다른 내용은 건드리지 않는다.

---

## 5. 참조

구현 계획·변경 예정 파일·위험은 `plan.md`, 상세 Given/When/Then·엣지 케이스·완료 정의는 `acceptance.md`, 진행 기록은 `progress.md`를 본다. 실행(run) 단계는 이 SPEC의 작성 범위 밖이며 별도 승인 후 진행한다.
