---
id: SPEC-RS-READABILITY-001
title: "차트 셀 RS Line 판독성 개선 — 겹친 RS 선의 가독성·52주 고점선·AI용 RS 숫자"
version: "0.2.0"
status: in-progress
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P1
phase: "v0.6.0 target"
module: "frontend/src/components/ChartGrid + backend/services/chart_service"
lifecycle: spec-anchored
tags: "rs-line, chart-cell, readability, 52w-high, ai-readout, swing-scan"
tier: M
related_specs:
  - SPEC-SECTOR-EXPLORE-001
  - SPEC-NEW-LISTING-GAP-001
---

# SPEC-RS-READABILITY-001: 차트 셀 RS Line 판독성 개선

## HISTORY

| 버전 | 날짜 | 작성자 | 내용 |
|---|---|---|---|
| 0.1.0 | 2026-12-03 | jw | plan 단계 최초 작성(카드 t39, 개선 계획 웨이브 5의 S5). 사용자가 정해야 할 결정 5건은 plan.md의 결정 기록에 남겼고, 이 문서는 plan.md가 적은 권장안을 기준으로 쓴 것이다. |
| 0.1.1 | 2026-12-03 | jw | plan-audit review-1(`.moai/reports/plan-audit/SPEC-RS-READABILITY-001-review-1.md`) 반영: ID 접두를 REQ-RSRD-/AC-RSRD-로 변경(D2), RS 점·봉 단위와 1개월 기준점 정의(D4), 반올림·0 나눗셈(D16), 머리글 값 비우기(D5), import 시점 라이브러리 참조 금지(D6), 52주 선 대시선·RS 선 굵기 2 명시(D7·D8), 신고가 정의와 `scan.py` 차이(D10), 형제 SPEC 겹침 갱신(D12), `phase`를 형제 SPEC 표기에 맞춤(D15). Q1~Q5(D1)는 사용자 결정이 필요해 일부러 열어 두었다. REQ·AC 수는 16/16 그대로(새 요구는 기존 항목에 접어 넣음). |
| 0.2.0 | 2026-12-03 | jw | **결정 확정**(2026-12-03 리더 확정, 근거=작업자 권장안, 사용자 위임): Q1=B, Q2=C, Q3=B, Q4=A, Q5=A. 미결정 표지와 결정 대기 절을 모두 걷어내고 §2.1 확정 표로 바꿨다. 채택하지 않은 안은 §4.3에 제외로 옮겼다. 추가 확정 규칙: 머리글 글자 형식(D19, REQ-RSRD-014), 늦게 도착한 응답 버림(D23, REQ-RSRD-014), 차트가 다시 만들어진 뒤에도 RS 숨김 유지(D24, REQ-RSRD-013). plan-audit review-2 잔여 반영: 요구사항 어투 보강과 구현 세부 이동(D18, REQ-RSRD-002·004·009·015), 불투명도 읽는 법(D20, acceptance AC-RSRD-008), 리터럴 보강(D21, AC-RSRD-003·005), 줄 번호 정정(D22, plan §3). 공유 파일 정책 확정: `global.css`는 파일 끝에 추가만, CHANGELOG는 `[Unreleased]` 블록 끝에 추가만, stage 계열 파일·`ChartGrid.tsx`·`StockTable.tsx`는 건드리지 않음(plan §1). REQ 16·AC 16 유지. |

## 1. 배경

### 1.1 쉬운 말 요약

차트 한 칸에는 주가 위에 RS Line(그 종목이 KOSPI보다 얼마나 강한지를 나타내는 선)이 겹쳐 그려져 있다. 그런데 이 선이 옅은 보라색에 반투명이라 이동평균선과 헷갈리고, 일봉 화면은 9~10개월만 보여 줘서 "최근 한 달 동안 RS가 올랐는지 내렸는지"를 눈으로 읽기가 어렵다. 실제로 AI가 그림만 보고 RS 1개월 방향을 맞힌 것은 12건 중 7건뿐이었다(장부 F04). 또 일봉 화면이 1년이 안 돼서 52주 고점과 비교하는 것도 불가능하다(F18).

이 SPEC은 사용자가 정한 대로 **RS 선은 가격 차트 위에 겹쳐 그린 채** 세 가지를 바꾼다. (1) 선 색을 이동평균선과 확실히 구분되게 하고, RS가 52주 신고가이면 선 끝에 표지를 붙인다. (2) 52주 고점 가로선을 긋고 일봉 기본 화면을 1년으로 넓힌다. (3) 화면을 보지 않고도 AI가 RS 1개월 변화와 신고가 여부를 읽을 수 있게, 차트 응답에 숫자 묶음(`rs_summary`)을 추가하고 셀 머리글에도 같은 숫자를 글자로 적는다.

### 1.2 카드 원문 요지

- RS 1개월 방향이 차트 셀에서 안 읽힌다(F04: 9개월 축에 겹친 RS Line으로 12건 중 5건 오판독). 일봉이 약 9개월만 보여 52주 고점과 비교가 안 된다(F18).
- 전제(사용자 결정 2026-12-02): RS Line은 가격 차트에 겹쳐 둔다. 별도 패널·별도 칸은 만들지 않는다.
- AI에게 줄 값은 화면 변경이 아니라 숫자(RS 1개월 변화, RS 신고가 여부 등)로, 서버 응답 또는 셀 글자로 준다.
- SPEC이 정할 것: 겹친 RS 선의 가독성(색 대비·굵기·RS 신고가 표지), 52주 고점 가로선 또는 1년 보기 선택지, AI용 숫자의 이름과 위치.
- 이 카드는 `ChartCell.tsx`를 고치므로 같은 파일을 고치는 카드와 같은 웨이브에 두지 않는다(실행 순서는 plan.md).

### 1.3 확인한 사실 (근거: research.md R1-R8)

| # | 사실 | 증거 |
|---|---|---|
| F1 | 서버는 RS Line 시계열(`rs_line[]`)을 이미 준다. 일봉 최대 504개, 주봉 최대 200개. 서버는 최신순으로 읽은 행을 시간순으로 뒤집어 응답한다. | research.md R1, `backend/services/chart_service.py:33-40,79,162-168,190` |
| F2 | **RS 1개월 변화율과 RS 신고가 여부는 어느 응답에도 없다.** 가장 가까운 `rs_1m`은 0~100 등급이라 의미가 다르다. | research.md R1 (stage 응답 `rs_1m`) |
| F3 | AI는 지금 `swing-scan/scripts/scan.py`에서 DB를 직접 읽어 `rs1m=round((rs[-1]/rs[-22]-1)*100,1)`, `rs_vs_max=round(rs[-1]/rsmax,3)`을 계산한다. | research.md R2 |
| F4 | RS 선은 `rgba(108, 92, 231, 0.5)`, 굵기 2, 숨은 가격축에 자동 스케일. 이동평균선 색(`sma200 #e879f9`, `sma100 #118ab2`)과 같은 계열이다. | `ChartCell.tsx:226-239`, `maColors.ts` |
| F5 | 일봉·주봉 모두 `visibleBars = 200`. 일봉 200봉은 약 9~10개월이다. | `ChartCell.tsx:269-270` |
| F6 | 52주 고점 가로선은 없다. 앱의 일봉 52주 고점 정의는 `High` 250봉 롤링 최대(`HIGH_52W`, window=250)다. | `my_chart/db/daily.py:173`, research.md R3 |
| F7 | 현재 `setMarkers`·차트 셀의 `createPriceLine` 호출은 0건이다. `ChartCell.tsx`는 `lightweight-charts`에서 `createChart`만 가져온다(`:2`). 기존 시험의 `lightweight-charts` 모의 세 개는 `createChart`만 내보내고, `ThemeFreshness`의 모의는 `LineStyle: { Solid: 0 }`만 가진다. 그래서 새 호출은 `fetchChartData(...).then` 안에만 두고, 라이브러리 런타임 export는 import 시점에 참조하지 않는다(REQ-RSRD-015). `lightweight-charts`는 `^4.2.0`(`frontend/package.json:20`)이라 시리즈의 `setMarkers`가 있다. | research.md R4-R5, R7 |
| F8 | **신고가 정의가 AI의 현재 계산과 다르다.** `scan.py`는 최근 **260행**의 RS 최댓값에 **0.1% 허용 오차**를 둔다(`rs_newhigh = rs[-1] >= rsmax*0.999`, `rs_vs_max`도 260행 기준). 이 SPEC의 `rs_new_high_52w`는 최근 **250점**의 최댓값과 **정확 비교**(`>=`, 허용 오차 없음)다. 최댓값이 251~260행 전에 있거나 마지막 값이 최댓값의 0.1% 이내로 모자랄 때 두 값이 달라질 수 있다. `scan.py`는 최근 64행에 RS가 null이면 종목을 건너뛰므로 null 처리도 다르다. 이 SPEC은 앱의 `HIGH_52W` 250 규약에 맞춰 정확 비교를 쓴다(허용 오차는 임의 상수가 되고, 스킬 쪽에서 맞출 수 있다). 두 값 모두 참고용 표시이며 정렬·필터·알림에 쓰이지 않는다. `scan.py` 수정은 범위 밖이다(§4.1). | research.md R2·R7, `swing-scan/scripts/scan.py` |
| F9 | 응답 키 기준선을 비교하는 기존 시험 두 개(`PBG_STRIP_KEYS`, `TV_STRIP_KEYS`)는 차트 응답을 요청하지 않는다. 그래서 새 키(`rs_summary`)를 그 목록에 더할 필요가 없다. | research.md R8 |

### 1.4 Gaps (이 plan 단계에서 확인하지 못한 것)

- 워크트리에 `frontend/node_modules`와 `.venv`가 없어 tsc·vitest·pytest를 실행하지 못했다. "기준선 오류 0건"은 main `eb55199`에서 t37 마감 때 확인된 값이며 이번 plan에서 재측정하지 않았다. 모의 객체 동작(예: 모의에 없는 export를 읽으면 예외)은 정적 분석이며 run 단계 AC-RSRD-015·014가 확정한다.
- t40·t41·t42의 SPEC 본문은 형제 worktree(`../t40`, `../t41`, `../t42`의 `.moai/specs/`)에서 읽었고(2026-12-03 두 번, 두 번째는 결정 확정 시점), 그 plan들은 그 사이 개정되어 t39의 파일 범위에 대한 잘못된 가정이 정정되어 있다(plan §1.1). 이 worktree의 `.moai/specs/`에는 없으므로 `related_specs`가 가리키는 두 SPEC은 이 트리에서는 열리지 않는다. 형제 plan은 미병합 초안이라 다시 바뀔 수 있다.
- `setMarkers`는 이 저장소에서 한 번도 쓰인 적이 없어 실제 화면 모양은 run 단계에서 ego-browser로 확인해야 한다.
- 라이브러리가 `visible: false`인 시리즈의 표지도 함께 숨기는지(REQ-RSRD-013)는 라이브러리 동작 가정이다. run 단계 화면 확인(AC-RSRD-016(4))이 확정한다.

## 2. 가정과 확정된 결정

- A1. 개발 방식은 TDD(`quality.yaml: development_mode: tdd`). 모든 AC는 되돌렸을 때 빨간불(RED)이 나는 시험으로 증명한다(프로젝트 교훈 #9).
- A2. 사용자 결정 Q1~Q5는 아래 §2.1대로 확정되었다. 이 SPEC의 요구사항은 그 확정을 기준으로 쓰였다.
- A3. RS Line 원천(`stock_prices.RS_Line`)과 그 계산은 건드리지 않는다. 새 숫자는 응답을 만드는 시점에 이미 읽은 행에서 계산한다(추가 쿼리·DB 쓰기 없음).
- A4. 기본 화면에서 새 기능이 보여야 한다(교훈 #3): RS 선 표시는 기본 켜짐(현행 유지), 52주 선과 머리글 숫자는 사용자 조작 없이 보인다.
- A5. 이름 규칙: 새 필드는 등급 `rs_1m`과 혼동되지 않게 `rs_line_change_1m_pct`처럼 "선(line)"과 "단위(pct)"를 이름에 넣는다.

### 2.1 확정된 결정 (2026-12-03 리더 확정, 근거=작업자 권장안, 사용자 위임)

| Q | 주제 | 확정 | 반영한 요구사항 | 채택하지 않은 안(제외, §4.3) |
|---|---|---|---|---|
| Q1 | RS 선 가독성 수단 | **B** — 색·불투명도 + RS 신고가 표지 | REQ-RSRD-009, 010 | A(색만), C(RS 축 눈금 표시) |
| Q2 | AI용 숫자의 위치 | **C** — 서버 응답 `rs_summary`와 셀 머리글 글자 둘 다 | REQ-RSRD-001~008, 014 | A(응답만), B(머리글만) |
| Q3 | 52주 비교 수단 | **B** — 52주 고점 가로선 + 일봉 기본 252봉(1년 전용 토글 없음) | REQ-RSRD-011, 012, 013 | A(가로선만), C(1년 보기 토글 버튼) |
| Q4 | 52주 창 정의 | **A** — 일봉 최근 250봉 `High`, 주봉 최근 52봉 `High` | REQ-RSRD-003~005 | B(종가 기준 `MAX52`), C(252봉) |
| Q5 | "RS 1개월" 정의 | **A** — 일봉 21봉 전, 주봉 4봉 전 대비 변화율(RS 점 기준 `P[-22]`·`P[-5]`) | REQ-RSRD-002 | B(달력 30일 전) |

추가로 확정한 규칙(같은 날 리더 확정): 머리글 글자 형식(REQ-RSRD-014), 늦게 도착한 응답 버림(REQ-RSRD-014), 차트가 다시 만들어진 뒤 RS 숨김 유지(REQ-RSRD-013).

## 3. 요구사항 (GEARS)

**용어와 단위.**

- **RS 점**은 응답 `rs_line` 목록의 한 항목이다. 해당 봉의 `RS_Line`이 null이면 목록에 들어가지 않는다(`chart_service.py:118-119`, `:218-219`가 건너뛴다). 목록은 시간 오름차순이고 `P`로 쓴다. `P[-1]`은 마지막 점이다 — 마지막 *봉*의 RS가 null이면 그 앞의 마지막 점이다.
- **봉**은 `candles`의 한 항목이다.
- REQ-RSRD-002~004의 RS 계산은 `P`의 **점**만 센다. null 행은 점이 아니므로 "21점 앞"은 건너뛴 행을 세지 않고 `P` 안에서 21칸 앞이다(봉 간격과 다를 수 있다). REQ-RSRD-005의 가격 계산은 `candles`의 `High` **봉**을 센다.
- 창 길이는 일봉 기준이며 괄호 안이 주봉이다: 1개월 기준점 = `P[-22]`(주봉 `P[-5]`, 즉 마지막 점에서 21점(주봉 4점) 앞), 52주 창 = 마지막 250점·봉(주봉 52점·봉).
- 반올림은 Python 내장 `round(x, n)`을 쓴다(`scan.py`와 같은 함수라 같은 입력에서 같은 숫자가 나온다). 이 함수는 동률을 짝수 쪽으로 처리한다(half-away-from-zero가 아니다). 시험 리터럴은 동률이 없게 골랐다.
- **요청 키**는 종목 코드와 기간(일봉/주봉)으로 만든 값이다. 차트 셀이 가장 최근에 보낸 조회의 키가 **최근 요청 키**다.

### 3.1 서버 응답

- **REQ-RSRD-001** (Ubiquitous) `/api/chart/{code}` 응답은 일봉·주봉 모두 `rs_summary` 객체를 포함해야 한다(shall). 객체는 `rs_line_change_1m_pct`, `rs_new_high_52w`, `rs_vs_52w_max`, `high_52w_price` 네 필드를 가진다.
- **REQ-RSRD-002** (When) RS 점이 일봉 22개 이상(주봉 5개 이상)일 때, 서버는 `rs_line_change_1m_pct`를 `(P[-1] ÷ P[-22] − 1) × 100`(주봉 `P[-5]`)으로 `round(x, 1)`해 채워야 한다. 기준점 값이 0 이하이면 서버는 이 필드를 null로 응답해야 한다(0으로 나누지 않는다).
- **REQ-RSRD-003** (When) RS 점이 일봉 250개 이상(주봉 52개 이상)일 때, 서버는 `rs_new_high_52w`를 "`P[-1]`이 마지막 250점(주봉 52점)의 최댓값 이상(같은 값 포함, 허용 오차 없음)이면 true, 아니면 false"로 채워야 한다(F8).
- **REQ-RSRD-004** (When) 같은 조건에서, 서버는 `rs_vs_52w_max`를 `P[-1] ÷ 창 내 최대 RS`의 `round(x, 3)`으로 채워야 한다. 창 내 최대 RS가 0 이하이면 서버는 이 필드를 null로 응답해야 한다.
- **REQ-RSRD-005** (When) 봉이 일봉 250개 이상(주봉 52개 이상)일 때, 서버는 `high_52w_price`를 마지막 250봉(주봉 52봉)의 `High` 최댓값으로 채워야 한다. 창 밖의 더 높은 값은 쓰지 않는다. 이 값은 RS 점의 유무와 상관없이 봉 수만으로 정해진다.
- **REQ-RSRD-006** (When 자료가 모자라거나 RS 열이 없는 것이 감지될 때) 점·봉 수가 REQ-RSRD-002~005의 최소 개수에 못 미치거나 구버전 DB라 `rs_line`이 `[]`이면, 서버는 해당 필드를 0이나 false가 아니라 null로 응답해야 한다. `rs_summary` 객체 자체는 구버전 DB에서도 항상 있다(필드만 null). 구버전 DB에서 RS 세 필드(`rs_line_change_1m_pct`, `rs_new_high_52w`, `rs_vs_52w_max`)는 null이고, `high_52w_price`는 봉 수가 충분하면 REQ-RSRD-005대로 채워진다. 응답 자체는 200이며 `rs_line == []`도 유지된다.
- **REQ-RSRD-007** (Ubiquitous) 서버는 기존 응답 필드(`timeframe`, `candles`, `volume`, `ma`, `rs_line`)의 이름·값·순서 의미를 바꾸지 않아야 한다(추가만 한다).
- **REQ-RSRD-008** (Ubiquitous) `rs_summary`는 `rs_1m`·`rs_12m`처럼 등급을 가리키는 이름을 쓰지 않아야 하며, 네 필드 이름은 REQ-RSRD-001의 철자와 정확히 같아야 한다.

### 3.2 차트 셀 화면

- **REQ-RSRD-009** (Ubiquitous) 차트 셀의 RS 선은 차트 배경 `#1a1a2e` 대비 4.5 이상, 불투명도 0.9 이상이어야 하고, 같은 시간대(일봉/주봉)의 모든 이동평균선 색 및 양봉·음봉 색과 색상각 40도 이상 떨어져야 한다. RS 선의 굵기는 현행 값 2를 유지해야 한다.
- **REQ-RSRD-010** (When) 응답의 `rs_new_high_52w`가 true이고 응답에 RS 점이 하나 이상 있을 때(RS 선을 숨긴 상태 여부와 무관), 차트 셀은 RS 선의 마지막 점에 신고가 표지 하나를 붙여야 한다. 표지는 RS 시리즈 자체에 붙인다(REQ-RSRD-013). false나 null이면 표지를 붙이지 않는다.
- **REQ-RSRD-011** (When) 응답의 `high_52w_price`가 null이 아닐 때, 차트 셀은 캔들 시리즈에 그 가격의 가로선 하나를 그어야 한다. 선은 대시선(`lineStyle` 숫자값 2, lightweight-charts의 `LineStyle.Dashed`와 같은 값이며 점선 `1`이 아니다)이고 이름표는 `52주 고가`이다. null이면 선을 긋지 않는다.
- **REQ-RSRD-012** (Ubiquitous) 일봉의 기본 보이는 범위는 최근 252봉이어야 하고(봉이 그보다 적으면 전체), 주봉은 현재와 같이 최근 200봉이어야 한다.
- **REQ-RSRD-013** (While) 사용자가 RS 버튼으로 RS 선을 숨긴 동안에도, 52주 고점 가로선은 그대로 보여야 한다. 신고가 표지는 RS 시리즈에 붙어 있으므로 RS 선과 함께 숨고, RS를 다시 켜면 함께 돌아온다(토글이 표지를 지우거나 다시 만들지 않는다). 종목·기간 전환이나 재조회로 차트가 다시 만들어져도 RS 숨김 상태는 새로 만들어진 RS 선에 다시 적용되어야 한다.
- **REQ-RSRD-014** (When) 응답에 `rs_summary`가 있을 때, 셀 머리글은 `RS등급` 옆에 RS 선 1개월 변화를 글자로 적고, `rs_new_high_52w`가 true이면 `RS신고가` 배지를 함께 적어야 한다. 글자는 소수 1자리 퍼센트이며 양수는 `+5.6%`, 음수는 부호를 그대로 둔 `-3.2%`, 0은 부호 없는 `0.0%`다(예: `RS1M +5.6%`). 값이 null이면 해당 글자를 적지 않는다(0으로 대체하지 않는다). **While** 종목이나 기간(일봉/주봉)이 바뀌어 새 조회가 진행 중이거나 그 조회가 실패한 상태인 동안, 셀 머리글은 이전 응답에서 온 `RS1M`·`RS신고가` 글자를 적지 않아야 한다(새 조회를 시작하는 시점에 비운다). **When** 응답이 늦게 도착하면, 셀은 그 응답의 요청 키(종목 코드·기간)가 셀의 최근 요청 키와 같을 때만 반영하고 다르면 버려야 한다.
- **REQ-RSRD-015** (When 응답에 `rs_summary`가 없거나 null이거나, 캔들이 비었거나, 시리즈 객체에 표지 부착 기능이 없는 것이 감지될 때) 차트 셀은 예외를 내거나 오류 문구를 띄우지 않아야 한다. 또한 차트 셀과 RS 선 스타일 보조 코드는 `createChart` 외의 `lightweight-charts` 값을 불러오는 시점(import 시점)에 읽지 않아야 하며, `createChart`만 내보내는 `lightweight-charts` 모의에서도 불러오기가 성공해야 한다.

### 3.3 범위 보존

- **REQ-RSRD-016** (Ubiquitous) RS 선은 가격 차트와 같은 차트 객체 안의 겹친 시리즈로 유지되어야 하며, 별도 패널·별도 차트·새 축을 만들지 않아야 한다. RS Line 계산 로직, DB 열, 이동평균선 색(`maColors.ts`), 다른 카드(t40·t41·t42)의 화면은 바뀌지 않아야 한다(shall).

## 4. 제외 범위

### 4.1 Out of Scope — 이 SPEC이 만들지 않는 것

- 별도 RS 패널·RS 전용 차트·하위 창(pane) — 사용자가 2026-12-02에 겹침 유지로 결정했다.
- 새 DB 열, DB 쓰기, 마이그레이션. 새 숫자는 응답 시점 계산이다.
- RS Line·RS 등급(`rs_12m`, `RS_1M_Rating` 등) 계산식의 변경.
- t40(섹터 탐색: `ChartGrid.tsx` 툴바·섹터 띠), t41(신규 상장 결측 표시), t42(약세·베이스 목록의 RS 값 응답)의 범위. 그 카드가 같은 파일을 고쳐도 그 카드의 요구사항은 이 SPEC이 구현하지 않는다.
- 개발 서버 기동, 라이브 DB·`~/.goose-harness` 접촉. 시험은 모두 임시 DB·모의로 한다.
- `~/.aside/` 스킬 파일(`mychart`, `swing-scan`) 수정. AI가 새 필드를 쓰도록 스킬을 고치는 일, `scan.py`의 신고가 정의(260행·0.999)를 이 SPEC에 맞추는 일은 이 저장소 밖의 후속 작업이다.
- `maColors.ts`의 이동평균선 색 변경(RS 선 색만 바꾼다).
- 52주 고점 가로선의 사용자 설정 UI(켜고 끄기 버튼). 항상 보인다.
- `backend/schemas/__init__.py`·`ChartGrid.tsx`와 stage 계열 파일(`backend/schemas/stage.py`, `backend/services/stage_service.py`, `frontend/src/types/stage.ts`, `StockTable.tsx`)의 수정.
- 공유 파일의 기존 줄 변경. `global.css`와 `CHANGELOG.md`는 추가만 한다(plan §1).

### 4.2 Out of Scope — 후속으로 미룬 것

- RS 신고가 이력 전체(과거 신고가 시점마다 표지) 표시. 이 SPEC은 최신 점 하나만 표지한다.

### 4.3 Out of Scope — 확정으로 채택하지 않은 안 (2026-12-03 리더 확정)

- RS 축 눈금 표시(Q1의 C안). RS 축은 계속 숨긴다. 오른쪽 축이 둘이 되어 가격축과 헷갈릴 수 있고 셀 레이아웃이 달라지기 때문이다.
- 1년 보기 전용 토글 버튼(Q3의 C안). 일봉 기본 범위를 252봉으로 넓히는 것으로 대신한다. 기간 보기 선택 UI는 만들지 않는다.
- 52주 가로선만 있고 기본 범위는 그대로인 안(Q3의 A안)과 색만 바꾸는 안(Q1의 A안).
- 서버 응답만 또는 머리글 글자만 제공하는 안(Q2의 A·B안). 둘 다 제공한다.
- 종가 기준 52주 고점(주봉 DB `MAX52`)·252봉 창(Q4의 B·C안), 달력 30일 기준 1개월(Q5의 B안).
