---
id: SPEC-VALUE-LEADERS-001
title: "거래대금으로 대장·그룹 판단 — 5일·60일 거래대금 지표, 그룹 액션, 쏠림, 유동성 하한, 전환 알림 결함 수정"
version: "0.3.3"
status: completed
created: 2026-12-02
updated: 2026-12-02
author: jw
priority: P1
phase: "v0.6.0 target"
module: "my_chart/analysis"
lifecycle: spec-anchored
tags: "trading-value, volumewon, sector, leader, group-action, concentration, liquidity-filter, sector-transition, defect"
issue_number: 0
tier: L
related_specs: [SPEC-SECTOR-AGGREGATION-001, SPEC-SECTOR-METRIC-UNIFY-001, SPEC-SECTOR-UX-001]
---

# SPEC-VALUE-LEADERS-001: 거래대금으로 대장·그룹 판단

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 내용 |
| --- | --- | --- | --- |
| 0.1.0 | 2026-12-02 | jw | 초기 SPEC 작성 (Tier M). 칸반 카드 t34, 묶음 S1 대응. development_mode: tdd. issue_number: 0 (GitHub integration OFF). 기준값·이름·화면 배치는 잠정치이며 plan.md "결정이 필요한 질문"에서 확정한다. |
| 0.2.0 | 2026-12-02 | jw | plan-audit 1회차(FAIL 0.80, `plan-audit.md`) 반영. D2: 전환 알림 기준 설계를 결정 D-13으로 분리. D3: 종목 단위 지표는 행 결측 → 결측, 그룹 합계 지표는 행 결측 → 0 기여로 구분. D4: §1.4에 화면 유니버스 정의, 섹터 표 대장과 종목 표 ★ 일치 요구(REQ-VLD-005). D5: AC-VLD-013 요청 목록·스냅숏 경로·비교 테스트 명시. D6: 프론트 테스트 명령 정정. D7: `frontend/src/presets/utils.ts` 범위 편입(REQ-VLD-013). D8: Tier L로 상향하고 design.md·research.md 추가. D9: 재현 테스트 구조 재설계와 예외 삼킴 금지(REQ-VLD-015). 선택 결함 D10·D11·D12·D13·D14·D16·D17 반영. D1(미해결 결정 표지)은 사용자 결정 대기로 유지. |
| 0.2.1 | 2026-12-02 | jw | plan-audit 2회차(FAIL 0.86, `plan-audit.md`) 반영. 고친 곳은 acceptance.md(plan.md·design.md 동기화). N1: AC-VLD-013에 경로 고정 목록(라우터 모듈 속성 `sectors`·`stage`·`screen`의 DB 경로, `sector_advanced.DEFAULT_DB_DAILY`, 레지스트리)과 운영 경로 차단·HTTP 200 단언 추가. N2: 기준선 캡처를 별도 스크립트 `scripts/spec_checks/capture_value_leaders_baseline.py`로 분리(덮어쓰기 거부), 비교 테스트는 `VLD_BASELINE_DIR` 미설정 시 이유와 함께 건너뛰고 DoD에 환경 변수를 넣은 명시 실행 1회 추가, 허용 목록 28개. N3: AC-VLD-012 픽스처 F3를 섹터마다 시장별 5종목 이상으로 바꾸고 기대값 재계산. N4: AC-VLD-014d에 종목 x의 주봉 행과 스냅숏 포함 명시. 요구사항 본문은 바뀌지 않았다. D-1~D-13은 사용자 결정 대기로 유지. |
| 0.3.0 | 2026-12-02 | jw | 사용자 결정 13건(D-1~D-13)을 모두 A안으로 확정(2026-12-02, 출처: 사용자 답변(리더 경유)). plan.md §G를 "확정된 결정"으로 다시 쓰고 미해결 결정 표지를 모두 없앴다. 조건부 문안을 확정안으로 정리했다: §1.4 "그룹"·"거래대금 비중", §1.5 확정값, 가정 A4, REQ-VLD-013·014·016, §4 Out of Scope. acceptance.md: AC-VLD-003의 D안 예외 문장 삭제, AC-VLD-016 (3)에 확정 배치(섹터 표 3열, 종목 표 3열, `FilterBar` 하한 입력 1개)와 (7)·(8) 추가, AC-VLD-016a에 이름 "거래대금비중" 명시, §5의 D-2 조건부 허용 파일을 금지 경로로 이동, DoD 첫 항목 완료. plan.md M1·M2를 확정됨으로 표시하고 §F를 단일 Tier L로 정리. design.md 권장안 표현을 확정안으로 바꾸고 D-13 대안 표를 기각안으로 표시. 수정 예정 파일 28개는 변동 없음. REQ 16개, AC 16개 유지 |
| 0.3.1 | 2026-12-02 | jw | plan-audit 3회차(PASS 0.92, `plan-audit.md`)의 선택 결함 O1~O4 반영. O1: REQ-VLD-016의 화면 표시 범위를 D-8에 자리가 있는 지표로 한정하고 `avg_tv_60d`·`tv_rank_in_group`을 API 전용으로 명시. O2: AC-VLD-013 경로 고정 표에 `my_chart.analysis.sector_metrics.SECTORMAP_PATH`(`_valid_universe`가 쓰는 import 시점 복사본, `sector_metrics.py:38`·`:709`)를 더하고, 캡처와 비교가 같은 고정 파일을 쓰도록 `pandas.read_excel` 감싸기 단언과 입력 파일 sha256(`MANIFEST.json`) 일치 전제를 추가. O3: AC-VLD-016에 (9) 그룹액션 툴팁 내용, (10) 쏠림 ⚠ 표지 단언 추가. O4: 인용 행 번호 정정(`sector_advanced.py:1090`, `sector_metrics.py:807-819`·`820`·`824-828`·`693-713`). 카드 지시 반영: acceptance.md §5 금지 경로에 `tests/test_daily.py` 추가, `frontend/src/types/market.ts`는 `SectorRankItem` 블록 안에서만 수정. REQ 16개, AC 16개, 수정 예정 파일 28개 유지 |
| 0.3.2 | 2026-12-02 | jw | run 단계 SPEC 보정(카드 t34 지시, docs 커밋으로 run 커밋과 분리). (1) 그룹 지표 필드의 응답 위치를 섹터 표 두 표면(`sectors[]` = `SectorRankItem` + `data[]` = `SectorAggregateModel`)으로 정정 — `data[]` 항목은 `aggregate_types.SectorAggregate`(허용 목록 밖)에서 만들어지므로 서비스가 응답 모델 생성 뒤 필드를 채운다. AC-VLD-004d도 두 표면 일치로 보강. (2) `tv_leader_name`은 값이 문자열이므로 `MetricValueModel`(float 값)에 담을 수 없음을 명시하고 문자열용 `{value, reason}` 모델을 `backend/schemas/envelope.py`에 추가하기로 함. (3) design.md §5에 새 이유 코드 7개는 새 모듈 별도 표현에서만 쓰고 `aggregate_types.VALID_REASONS`는 고치지 않음을 명시. REQ 16개, AC 16개, 수정 예정 파일 28개 유지 |
| 0.3.3 | 2026-12-02 | jw | 3-phase close(run M0·M3~M7 완료, sync 산출물). run: 계산 엔진 신설(M4), API 배선(M5), 화면·하한 필터·프리셋 동등성(M6), 전체 회귀·범위·커버리지 90%·기준선 동치(M7). AC-VLD-001~016 전부 PASS(증거는 progress.md §E.2와 `.moai/state/verify/cd65773c-t34/`). 리더 승인 아래 허용 목록 밖 파일 5개 갱신(날짜 관용구 가드 + 프론트 연쇄 테스트 4개 — docs 커밋 `92abaf3`·`be65a49`로 분리). GLM 세션에서 하위 에이전트 없이 직접 구현했다(카드 지시). 기존 결함(backend 4 failed + 58 errors, 프론트 e2e 수집 실패, lint 47건)은 범위 밖으로 유지. REQ 16개, AC 16개, 수정 예정 파일 33개 |

---

## 1. Environment (환경)

### 1.1 문제 정의

카드 원문: "[S1] 거래대금으로 대장·그룹 판단 — 일봉 VolumeWon 구간 계산으로 섹터·그룹 안 5일 평균 거래대금 비중(대장)과 1위 종목 쏠림(I15), 그룹 액션(5일 +5% 종목 비율·그룹 5일 거래대금 ÷ 60일 평균, I02), 섹터 거래대금 비중의 주간 변화(I10), 종목별 상승일/하락일 거래대금 비(I07), 5일 평균 거래대금 하한 필터(I01)를 계산해 보여 준다. 섹터 전환 알림의 거래대금 급증 조건이 절대 성립하지 않는 결함(sector_advanced.py:1027-1029, prev_tv_by_name = current_tv_by_name)도 고친다. 기준값은 스캔 보고서 잠정치(그룹 액션 50%·1.3배, 유동성 하한 50억, 쏠림 80%)를 출발점으로 SPEC에서 확정한다."

출처: `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/reports/swing-scan-feedback-2026-12-01.md` (이 워크트리 밖, 읽기 전용으로 확인). 같은 보고서의 "12-01 스캔 보고서가 준 판정 기준" 표가 이 SPEC 기준값의 출처이며, 값은 2026-12-02 사용자 결정으로 확정됐다(plan.md D-1).

스윙 투자 루틴의 핵심 판단(어느 종목이 그룹의 대장인가, 그룹 전체에 돈이 들어오는가, 한 종목만 튀는가)은 지금 앱에서 볼 수 없다. 거래대금 원천(`VolumeWon`)은 이미 일봉 DB에 있으나 5일·60일 구간 계산과 그룹 단위 판정, 화면 표시가 없다. 또한 섹터 전환 알림의 거래대금 조건은 이전 값을 현재 값으로 채워 넣어 절대 참이 될 수 없다.

### 1.2 관측된 현황 — 코드 (이 워크트리, HEAD `3a14f75`, 2026-12-02 직접 확인)

| 항목 | 관측 | 위치 |
| --- | --- | --- |
| `VolumeWon` 산식 | `HLC * Volume / 1_0000_0000` — 단위 억원. HLC = (고가+저가+종가)/3 | `my_chart/db/daily.py:150-152` |
| 종가×거래량 재계산 금지 규약 | 집계 경로는 `VolumeWon`만 원천으로 쓰고 종가×거래량 재계산을 금지한다는 `@MX:NOTE` | `my_chart/analysis/sector_metrics.py:222-225` |
| 기간별 거래대금 합계 | `compute_trading_value_by_period` — `(anchor_date, t]` 구간 `SUM(VolumeWon)`, 수익률과 같은 `anchor(t, N)` 창 | `my_chart/analysis/sector_metrics.py:226-255` |
| 섹터 표 거래대금 | 응답 `data[].trading_value`(기간별 `{value, reason}`), `trading_value_window_days` | `backend/schemas/envelope.py:93`, `:153` |
| 섹터 표가 읽는 항목 | `sectors[]`(`SectorRankItem`) — 열: Rank, Sector, 1W, 1M, 3M, RS Avg, RS Med, RS 80+ 비중, 52W High %, Stage 2 %, Composite. 거래대금 열 없음 | `backend/schemas/sector.py:26-41`, `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx:45-58` |
| 종목 표 "섹터비중" | `weight_in_sector` — **시가총액** 상한 재배분 가중치. 열 머리글 "섹터비중" | `backend/services/stage_service.py:99-126`, `frontend/src/components/StockExplorer/StockTable.tsx:192-193` |
| 종목 표의 미사용 거래대금 | `Stage2Candidate.trading_value` — 1W 창 `VolumeWon` 합. 프론트 타입(`types/stage.ts`)에 없음 | `backend/services/stage_service.py:77-93`, `backend/schemas/stage.py:59` |
| 종목 표 섹터 소속 원천 | 섹터 레지스트리(`get_sector_registry`) | `backend/services/stage_service.py:159` |
| 스크린(차트 그리드 탭) 필터 | `ScreenRequest` — 시총 하한·수익률·RS·패턴·시장·섹터. 거래대금 조건 없음 | `backend/schemas/screen.py:26-44`, `frontend/src/types/filter.ts:26` |
| 전환 알림 결함 | `prev_tv_by_name = current_tv_by_name`(1029행), `avg_tv = (cur_tv + prev_tv) / 2`(1053행)이므로 `avg_tv == cur_tv`. 조건 `cur_tv >= avg_tv * 1.5`(1082행)와 `cur_tv <= avg_tv * 0.5`(1111행)는 `cur_tv > 0`일 때 항상 거짓 | `my_chart/analysis/sector_advanced.py:1023-1053`, `:1081-1112` |
| 전환 알림 거래대금 원천 | `compute_sector_bubble`(폐기 예정 표시) — **주봉** 최신 1봉의 `Close * Volume`(원 단위). `SectorBubble.trading_value` 주석 "(Close * Volume)"은 이 생산자 기준으로 사실과 맞다 | `my_chart/analysis/sector_advanced.py:547-629`, `:68` |
| 전환 알림 호출처 | 시장 개요 서비스. 실패하면 `None` | `backend/services/market_service.py:160-165` |
| 개발 방법론 | `development_mode: "tdd"`, `test_coverage_target: 85` | `.moai/config/sections/quality.yaml` |

### 1.3 관측된 현황 — 일봉 DB (운영 DB 읽기 전용, 2026-12-02 직접 측정)

측정 명령은 research.md §2에 원문으로 남겼다. 아래 그룹 관련 두 행은 `stock_meta`의 업종 열로 계산한 미리보기이며, 화면이 쓰는 레지스트리 대분류와 같은지는 확인하지 않았다.

| 항목 | 값 |
| --- | --- |
| 거래일 달력 | 669일, 2024-03-04 ~ 2026-12-01 |
| 종목명 수 (전 기간) | 2,587 (상장폐지 포함) / 최신일 2026-12-01 행 2,537 = `stock_meta` 2,537행 |
| `VolumeWon` NULL | 0행 |
| `VolumeWon` 음수 | 0행 |
| `VolumeWon = 0` | 54,339행. **전부** `Volume = 0`이고 시가=고가=저가=종가(평탄 봉) — 거래정지일 행으로 판단된다 |
| 0 행 날짜 분포 | 월평균 하루 42~87행이던 것이 2026-04~05월에 하루 약 159행(최대 2026-04-29 222행)으로 늘었다. 원인은 이번에 조사하지 않았다(감사보고서 시즌의 거래정지 증가로 추정, 미검증) |
| 최신일 0 행 | 107행 / 최근 5거래일 전부 0인 종목 104개 |
| 60거래일 창 (2026-09-03 ~ 12-01) | 현재 유니버스 2,537 중 60행 모두 있는 종목 2,530, 부족 7(최소 10행, 신규 상장) |
| 5일 평균 거래대금 ≥ 50.0(50억) | 2,537 중 387 (최근 5거래일 2026-11-25 ~ 12-01) |
| 5일 수익률 ≥ +5% | 2,537 중 1,444 (2026-11-24 종가 대비 12-01 종가) |
| `stock_meta` 그룹 수 | `sector_major` 29개(단일 종목 그룹 0), `sector_minor` 161개(단일 종목 그룹 1, 2종목 이하 5) |
| 1위 종목 거래대금 비중 ≥ 80% 그룹 | `sector_major` 기준 0 / 29, `sector_minor` 기준(2종목 이상) 20 / 160 |
| `Change` 열 | 종가 전일 대비 변화율(%), 예: 1,111,000 → 1,249,000 = 12.42 |

### 1.4 용어 정의

| 용어 | 정의 |
| --- | --- |
| 거래일 달력 | 일봉 DB `stock_prices`의 서로 다른 `Date` 값을 오름차순으로 정렬한 목록. 전 종목 공통이며 종목별 행 수가 아니다 |
| 기준일 t | 거래일 달력에서 화면 기준일(섹터 표·종목 표가 쓰는 as_of. 없으면 최신 거래일) 이하인 가장 최근 거래일 |
| 창 W(t, N) | 거래일 달력에서 t로 끝나는 마지막 N개 거래일 |
| 거래정지일 | 그 종목의 `VolumeWon = 0`인 행 |
| 행 결측 | 창에 속한 어떤 거래일에 그 종목의 행이 없거나, `VolumeWon`이 NULL·음수인 경우. **종목 단위 지표**(`avg5`·`avg60`·`r5`·상승/하락 대금비)에서는 그 지표를 결측으로 만들고, **그룹 합계 지표**(섹터 거래대금 비중 변화, 전환 알림 거래대금 조건)에서는 그 종목·날짜가 0을 기여한다 |
| 화면 유니버스 U(m) | 시장 필터 m(`all`/`kospi`/`kosdaq`)에 대한 그룹 지표 계산 대상 종목 집합. 섹터 표 집계(`compute_sector_aggregates`)가 구성원으로 받아들이는 종목과 같다: 섹터 레지스트리 종목 ∩ 기준일 주봉 스냅숏 ∩ 유효 유니버스(일봉 DB 경로가 있을 때) ∩ 시장 필터, 지수 종목 제외(`sector_metrics.py:807-819`, 조건은 815-818행). 여기에 "t에 일봉 행이 있는 종목"이라는 조건을 더한다. 레지스트리 업종이 비어 있는 종목의 섹터는 "기타"이며 U(m)에 포함된다. 구성종목 5개 미만이라 섹터 표 `data[]`에서 빠지는 섹터(AG-5)의 종목도 U(m)에는 남는다 |
| 스크린 유니버스 | 차트 그리드 탭 필터(스크린)의 대상. 일봉 DB `stock_meta` 종목 ∩ 요청의 `markets` (`screen_service.py:147-160`). 유동성 하한(REQ-VLD-013)은 종목 단위 지표만 쓰므로 그룹 소속과 무관하다 |
| 5일 평균 거래대금 `avg5(s)` | W(t, 5)의 `VolumeWon` 합 ÷ 5 (억원) |
| 60일 평균 거래대금 `avg60(s)` | W(t, 60)의 `VolumeWon` 합 ÷ 60 (억원) |
| 5일 수익률 `r5(s)` | 종가(t) ÷ 종가(t5) − 1. t5는 거래일 달력에서 t보다 5칸 앞의 거래일 |
| 그룹 | 섹터 표·종목 표가 이미 쓰는 섹터 소속 단위 — 섹터 레지스트리의 대분류(`산업명(대)`, 비어 있으면 "기타")이다(`sector_metrics.py:686`, `stage_service.py:159-165`). 그룹 구성원은 그 섹터에 속한 U(m)의 종목이다. 하위 업종 수준은 후속 SPEC이다 (plan.md D-2) |
| 거래대금 비중 | 그룹 안에서 한 종목의 `avg5`가 차지하는 비율. 기존 "섹터비중"(시가총액 기준)과 다른 지표다. 화면 이름은 "거래대금비중", 응답 필드는 `tv_share_in_group`이다 (plan.md D-7) |
| 대장 | 그룹 안 거래대금 비중 1위 종목 |
| 쏠림 | 그룹의 대장 거래대금 비중 |
| 그룹 액션 | 동반 상승 비율과 거래대금 배수가 모두 기준 이상인 상태 |

### 1.5 기준값 (2026-12-02 확정 — plan.md D-1·D-6)

| 기호 | 의미 | 확정값 | 출처 |
| --- | --- | --- | --- |
| θr5 | 동반 상승으로 세는 5일 수익률 하한 | +5% (이상) | 스캔 보고서 |
| θb | 그룹 액션 동반 상승 비율 하한 | 50% (이상) | 스캔 보고서 |
| θx | 그룹 액션 거래대금 배수 하한 | 1.3배 (이상) | 스캔 보고서 |
| θc | 쏠림 경고 하한 | 80% (이상) | 스캔 보고서 ("80% 안팎") |
| L | 유동성 하한 (5일 평균 거래대금) | 50억원 = DB 값 50.0 (이상) | 스캔 보고서, 사용자 확정 |
| Nud | 상승일/하락일 거래대금 비 창 길이 | 50거래일 | 사용자 확정 (plan.md D-6) |

모든 비교는 "이상"(경계값 포함)이다. 요구사항과 수용 기준은 기호로 쓰고, 수용 기준의 기대값은 위 확정값으로 계산한다. 기준값을 사용자가 화면에서 바꾸는 기능은 없다(§4).

---

## 2. Assumptions (가정)

- A1. 거래대금 원천은 일봉 `stock_prices.VolumeWon`(억원) 하나다. 종가×거래량 재계산은 하지 않는다 (`sector_metrics.py:222-225` 규약 계승).
- A2. 새 값은 읽을 때 계산한다. 일봉 DB에 새 열을 저장하지 않으며 `my_chart/db/daily.py`는 바꾸지 않는다 (카드 t35와의 겹침 회피).
- A3. 거래정지일(`VolumeWon = 0`)은 실제로 거래가 없던 날이므로 평균에 0으로 들어간다. 행이 아예 없는 날(신규 상장 전, 상장폐지 후, 수집 누락)은 종목 단위 지표에서 0이 아니라 결측이다. 그룹 합계 지표에서는 구성원 집합을 현재 구성원으로 고정하므로, 행이 없는 날은 0을 기여한다 (plan.md D-3, §1.4 "행 결측").
- A4. 그룹은 섹터 레지스트리 대분류(섹터 표·종목 표 소속)이다. 하위 업종 수준은 후속 SPEC에서 다룬다 (plan.md D-2). §1.3의 쏠림 측정은 `stock_meta.sector_major`로 계산한 미리보기이며, 레지스트리 소속과의 차이는 측정하지 않았다(research.md §3).
- A4-1. 섹터 표와 종목 표는 같은 그룹 지표 계산 결과를 공유한다. 따라서 같은 시장 필터와 같은 기준일에서 섹터 표의 대장 이름과 종목 표의 대장 표시는 같은 종목을 가리킨다. 종목 표에만 있고 U(m)에 없는 종목(예: 유효 유니버스 밖)은 비중이 결측이며 이유는 `not_in_group_universe`다.
- A5. 60일 평균의 창은 W(t, 60)으로 5일 창과 겹친다 (plan.md D-5). 거래대금 배수 = Σ`avg5` ÷ Σ`avg60` = (5일 합 ÷ 5) ÷ (60일 합 ÷ 60)이며, "그룹 5일 거래대금 ÷ 직전 60일 동안의 5일 거래대금 평균"(= 60일 합 ÷ 12)과 같은 값이다.
- A6. 섹터 거래대금 비중의 주간 변화(I10)는 일봉 5거래일 창 두 개 W(t, 5)와 W(t5, 5)로 계산한다. 섹터 표의 기간 토글(1W/1M/3M)과 무관한 고정 창이다 (plan.md D-11).
- A7. 결측 값은 기존 섹터 봉투의 3상태 관례(`{value, reason}`, `backend/schemas/envelope.py:33-37`)를 따른다. 화면에서는 "—"와 이유 툴팁으로 보인다 (plan.md D-4).
- A8. 전환 알림의 거래대금 조건은 주봉 정규 격자의 주 경계를 그대로 쓰고, 주마다 거래일 수가 다를 수 있으므로 "주 안의 일평균 거래대금"으로 비교한다. 알림의 다른 네 조건(순위·RS·Stage 2·RRG)은 바꾸지 않는다.

---

## 3. Requirements (요구사항, GEARS)

### 3.1 종목 단위 거래대금

#### REQ-VLD-001 (Ubiquitous) — 5일·60일 평균 거래대금

The trading-value metric engine shall compute, for every stock that has a daily row on t within the applicable universe (U(m) for group metrics, the screen universe for the liquidity filter), `avg5` as the sum of daily `VolumeWon` over W(t, 5) divided by 5 and `avg60` as the sum over W(t, 60) divided by 60, using the daily DB trading calendar to define each window and using `VolumeWon` as the only trading-value source.

- 창은 거래일 달력 기준이다. 종목별 행 수로 창을 정하지 않는다.
- 단위는 억원이며 유동성 하한 50억은 DB 값 50.0이다.
- t에 행이 없는 종목(상장폐지 등)은 결과에 나타나지 않는다(§1.4 화면 유니버스).

#### REQ-VLD-002 (Ubiquitous) — 거래정지일과 비정상 값

The trading-value metric engine shall count a trading-halt row (`VolumeWon = 0`) as zero within any window, and shall treat a row whose `VolumeWon` is NULL or negative as a missing row.

#### REQ-VLD-003 (Event-driven) — 창 이력 부족 (종목 단위 지표)

When a stock has a missing row on any trading date of a window, the trading-value metric engine shall report each per-stock metric that depends on that window (`avg5`, `avg60`, `r5`, and the up/down trading-value ratio) as absent with the reason `insufficient_history` instead of zero or a partial-window value.

- 예: 상장 10거래일 종목은 `avg5`는 값이 있고 `avg60`은 결측이다.
- 이 규칙은 종목 단위 지표에만 적용된다. 그룹 합계 지표(REQ-VLD-010, REQ-VLD-014)에서는 행이 없는 종목·날짜가 0을 기여한다(§1.4 "행 결측").

#### REQ-VLD-004 (Ubiquitous) — 상승일/하락일 거래대금 비 (I07)

The trading-value metric engine shall compute, for every stock, the up/down trading-value ratio over W(t, Nud) as the sum of `VolumeWon` on days whose `Change` is greater than zero divided by the sum of `VolumeWon` on days whose `Change` is less than zero, excluding days whose `Change` equals zero.

- 하락일 합이 0이고 상승일 합이 0보다 크면 값은 결측, 이유 `no_down_days`(화면 표기 "하락일 없음")다.
- 두 합이 모두 0이면 값은 결측, 이유 `no_trades`다.
- 창에 행 결측이 있으면 REQ-VLD-003을 따른다.

### 3.2 그룹 단위 판정

#### REQ-VLD-005 (Ubiquitous) — 거래대금 비중과 대장

The group metric engine shall compute each stock's trading-value share in its group as its `avg5` divided by the sum of `avg5` over group members whose `avg5` is present, shall rank members by that share in descending order with ties broken by stock name in ascending order, and shall mark the rank-1 member as the group leader only when its `avg5` is at least L.

- `avg5`가 결측인 종목은 비중이 결측이고 분모에도 들어가지 않는다.
- 분모가 0이면(유효 구성원 전부 거래정지) 그룹의 모든 비중은 결측, 이유 `zero_denominator`다.
- 1위 종목의 `avg5`가 L 미만이면 그 그룹은 "대장 없음"이다(대장 이름은 결측, 이유 `below_liquidity_floor`). 비중과 순위는 그대로 보인다 (plan.md D-1).
- 그룹 구성원은 §1.4의 U(m)이다. 섹터 표 응답과 종목 표 응답은 같은 그룹 지표 계산 결과를 쓰므로, 같은 시장 필터와 같은 t에서 섹터 표의 대장 이름과 종목 표에서 대장 표시가 참인 종목은 같다(가정 A4-1). 종목 표에만 있고 U(m)에 없는 종목은 비중·순위가 결측이며 이유는 `not_in_group_universe`다.

#### REQ-VLD-006 (Ubiquitous) — 쏠림 (I15)

The group metric engine shall report each group's concentration as the trading-value share of its rank-1 member, and shall raise the concentration flag only when that share is at least θc and the group has at least two members with a present `avg5`.

- 유효 구성원이 1개이고 그 `avg5`가 0보다 크면 쏠림 값은 100%이고, 경고를 올리지 않으며 "단일 종목"으로 표시한다.
- 비중 분모가 0이면(REQ-VLD-005의 `zero_denominator`) 이 규칙이 단일 종목 규칙보다 우선한다. 쏠림 값은 결측(이유 `zero_denominator`)이고 경고는 거짓, "단일 종목" 표지도 붙지 않는다.

#### REQ-VLD-007 (Ubiquitous) — 동반 상승 비율 (I02)

The group metric engine shall compute each group's breadth as the number of members whose `r5` is at least θr5 divided by the number of members whose `r5` is present and that traded on at least one day of W(t, 5).

- W(t, 5) 다섯 날 모두 거래정지인 종목은 분자·분모에서 모두 빠진다.
- `r5`는 종가(t) 또는 종가(t5)가 없거나 0 이하이면 결측이다.
- 분모가 0이면 동반 상승 비율은 결측, 이유 `no_valid_members`다.

#### REQ-VLD-008 (Ubiquitous) — 그룹 거래대금 배수 (I02)

The group metric engine shall compute each group's trading-value multiple as the sum of `avg5` divided by the sum of `avg60`, both taken over the same member set V consisting of members whose `avg5` and `avg60` are both present.

- V가 비어 있거나 Σ`avg60`이 0이면 배수는 결측, 이유 `insufficient_history` 또는 `zero_denominator`다.
- 분자와 분모의 구성원 집합이 다르면 안 된다(신규 상장 종목이 분자에만 들어가 배수를 부풀리는 것을 막는다).

#### REQ-VLD-009 (Ubiquitous) — 그룹 액션 판정 (I02)

The group metric engine shall set the group-action flag to true when the breadth is at least θb and the trading-value multiple is at least θx, to false when both inputs are present and either is below its threshold, and to undetermined when either input is absent.

#### REQ-VLD-010 (Ubiquitous) — 섹터 거래대금 비중의 주간 변화 (I10)

The group metric engine shall compute each sector's trading-value share for a five-day window as the sector members' `VolumeWon` sum over that window divided by the same sum over every stock in U(m), counting a missing row of a member on a window date as a zero contribution, and shall report the weekly change as the share over W(t, 5) minus the share over W(t5, 5) in percentage points.

- 두 창 모두 현재 구성원 집합 U(m)을 쓴다(구성원 변경이 가짜 변화를 만들지 않게). 그 결과 과거 창에 행이 없는 신규 종목은 과거 창에 0을 기여한다.
- 분모는 U(m) 전체이며 "기타" 섹터와 구성종목 5개 미만 섹터의 종목도 포함한다. 따라서 같은 창에서 U(m)의 모든 섹터 비중의 합은 100%다. 섹터 표에는 `data[]`에 남은 섹터의 값만 보인다.
- 어느 창의 분모가 0이면 변화는 결측이다.

### 3.3 화면 유니버스와 기존 동작

#### REQ-VLD-011 (State-driven) — 시장 필터 연동

While the market filter is set to KOSPI or KOSDAQ, the group metric engine shall compute group membership, shares, denominators, breadth, multiples, and the weekly share change over the market-filtered universe only.

#### REQ-VLD-012 (Unwanted) — 기간 토글과 기존 값 보존

The sector ranking response for every combination of period (`1w`, `1m`, `3m`) and market (`all`, `kospi`, `kosdaq`), and the stage overview response for every market, shall not change any existing field value, including period returns, `trading_value`, `return_window_days`, `trading_value_window_days`, `weight_in_sector`, rank, and composite score.

- 새 지표의 창(5일·60일·Nud일)은 기간 토글과 무관한 고정 창이다. 토글을 바꿔도 새 지표 값은 같고, 기존 지표의 `anchor(t, N)` 창 정렬은 그대로다.
- 종목 표 API(`GET /api/stage/overview`)는 `market`만 받고 기간 파라미터가 없다(`backend/routers/stage.py:15-17`). 따라서 종목 표의 보존 대상은 시장 필터 3개 요청이다.

#### REQ-VLD-013 (Where) — 유동성 하한 필터 (I01)

Where the liquidity floor filter is enabled with a floor value L, the stock screen shall return only stocks whose `avg5` is present and at least L, and where the filter is disabled, the stock screen shall return exactly the same result as before this SPEC; the preset-equality comparison that derives the active preset shall treat two screen requests that differ only in the floor value as different requests.

- 기본 상태는 꺼짐이고, 켜면 입력 기본값은 50억(50.0)이다 (plan.md D-9).
- 프리셋 동등성 비교는 `frontend/src/presets/utils.ts`의 `isEqualScreenRequest`(112-130행)다. 이 함수는 필드를 하나씩 나열해 비교하므로, 하한 필드를 넣지 않으면 하한이 켜져 있어도 프리셋이 활성으로 보인다.

### 3.4 섹터 전환 알림 결함

#### REQ-VLD-014 (Ubiquitous) — 거래대금 조건의 기준값

The sector transition detector shall evaluate trading-value condition 4 by comparing each sector's average daily `VolumeWon` sum over the latest weekly-grid window with the arithmetic mean of the same quantity over the four immediately preceding weekly-grid windows, using the same sector membership for all five windows, and shall raise the strength signal at a ratio of at least 1.5 and the weakness signal at a ratio of at most 0.5.

- 기준은 plan.md D-13 확정안(직전 4주 평균, 일봉 `VolumeWon`, 섹터 표 소속)이다.
- 주 창 k는 주봉 정규 격자 날짜 G에 대해 거래일 달력의 (G[−k−1], G[−k]] 구간이다. 현재 = k=1, 기준 = k=2..5.
- 일평균 = 창 안 `VolumeWon` 합 ÷ 창 안 거래일 수. 짧은 주(공휴일)가 가짜 급감을 만들지 않게 한다.
- 구성원은 순위 조건과 같은 섹터 표 소속 U(all)이며 다섯 창 모두 현재 구성원으로 고정한다. 창 안에서 행이 없는 구성원·날짜는 0을 기여한다(§1.4 "행 결측").
- 거래대금 원천은 일봉 `VolumeWon`이다. 주봉 `Close * Volume`을 쓰지 않는다.

#### REQ-VLD-015 (Event-driven) — 기준 이력 부족과 예외

When fewer than six weekly-grid dates exist, when any baseline window contains no trading date, when the daily DB path is unavailable, when the baseline mean is zero, or when the trading-value computation raises an exception, the sector transition detector shall skip condition 4 for every affected sector, raising neither the strength nor the weakness trading-value signal, shall continue to evaluate the other four conditions unchanged, and in the exception case shall emit a warning-level log record that names the exception instead of discarding it silently.

- 현재 코드는 거래대금 계산 예외를 기록 없이 삼킨다(`sector_advanced.py:1030-1032`). 이 SPEC 이후에는 예외가 경고 로그로 남아 테스트에서 관측할 수 있어야 한다(AC-VLD-014, AC-VLD-015e).
- 순위 계산 실패 시 빈 알림을 돌려주는 기존 동작(`sector_advanced.py:1007-1011`)은 바꾸지 않는다.

### 3.5 응답과 표시

#### REQ-VLD-016 (Ubiquitous) — 응답 필드와 화면 표시

The sector ranking response, the stock table response, and the screen request shall expose every metric of REQ-VLD-001 to REQ-VLD-013 as a `{value, reason}` pair together with the applied thresholds and window lengths, and the frontend shall display, in the screen locations fixed by plan.md D-8 (three new columns in the sector ranking table, three new columns in the stock table, and one floor input in the chart-grid filter bar), each metric to which D-8 assigns a location, showing the present value or "—" with the reason as a tooltip for an absent value.

- 화면에 자리가 있는 지표(D-8): 섹터 순위 표 "그룹액션"(`group_action`, 툴팁에 `tv_breadth_5d` %와 `tv_multiple_5d_60d` ×), "쏠림"(`tv_leader_name`, `tv_top1_share`, `tv_concentrated` ⚠, `tv_single_member`), "대금비중Δ"(`tv_share_change_1w`). 종목 표 "5일대금(억)"(`avg_tv_5d`), "거래대금비중"(`tv_share_in_group`, `is_tv_leader` ★), "상승/하락 대금비"(`ud_tv_ratio`). 필터 막대 하한 입력(`avg_tv_5d_min`).
- API 전용 지표: `avg_tv_60d`와 `tv_rank_in_group`은 응답에만 있고 화면에 자리가 없다. 화면에 보이지 않는다는 사실은 이 REQ의 위반이 아니다. 응답 메타 `tv_thresholds`·`tv_windows`도 화면에 표시하지 않는다.
- 거래대금 단위는 억원으로 표시한다. 비중·비율은 %, 배수는 "×", 섹터 거래대금 비중 변화는 %p로 표시한다.
- 새 거래대금 비중 지표의 화면 이름은 "거래대금비중"이며 기존 "섹터비중"(시가총액)과 다르다 (plan.md D-7).
- 섹터 거래대금 비중 변화의 화면 라벨은 "5거래일 변화"이며 "주간"이라고 쓰지 않는다 (plan.md D-11).

### 3.6 요구사항-수용 기준 대응

| 요구사항 | 수용 기준 (acceptance.md) |
| --- | --- |
| REQ-VLD-001 | AC-VLD-001, AC-VLD-003 |
| REQ-VLD-002 | AC-VLD-001 |
| REQ-VLD-003 | AC-VLD-002 |
| REQ-VLD-004 | AC-VLD-010 |
| REQ-VLD-005 | AC-VLD-004 (004d: 섹터 표·종목 표 대장 일치) |
| REQ-VLD-006 | AC-VLD-005 |
| REQ-VLD-007 | AC-VLD-006 |
| REQ-VLD-008 | AC-VLD-007 |
| REQ-VLD-009 | AC-VLD-008 |
| REQ-VLD-010 | AC-VLD-009 |
| REQ-VLD-011 | AC-VLD-012 |
| REQ-VLD-012 | AC-VLD-013 |
| REQ-VLD-013 | AC-VLD-011 (011d: 프리셋 동등성) |
| REQ-VLD-014 | AC-VLD-014 |
| REQ-VLD-015 | AC-VLD-015 |
| REQ-VLD-016 | AC-VLD-016 |

---

## 4. Exclusions (What NOT to Build)

### Out of Scope — 저장과 수집

- 일봉 DB에 새 열(5일·60일 평균 등)을 저장하지 않는다. `my_chart/db/daily.py`와 DB 갱신 파이프라인은 바꾸지 않는다.
- `VolumeWon` 산식(HLC × 거래량)을 바꾸지 않는다.
- 거래정지 사유·시장경보(I16) 수집은 하지 않는다.

### Out of Scope — 다른 지표와 다른 묶음

- I03(일봉 지수), I05(분산일·팔로스루), I04·I14(가격 구조 배지), I09(약세·베이스 목록), I13(테마 태그)은 다루지 않는다. 각각 S2·S3·S8·S9 묶음 소관이다.
- 60일 신고가 종목 수(보고서 I02 "없는 것" 중 하나)는 이 SPEC에 넣지 않는다.
- 주봉 `volume_ratio`(Vol배)는 그대로 둔다. I07의 상승일/하락일 비는 별도 지표다.

### Out of Scope — 기존 값과 기존 함수

- 기존 "섹터비중"(`weight_in_sector`, 시가총액 기준)의 산식과 이름은 바꾸지 않는다.
- 섹터 표의 기간별 `trading_value`, 순위, composite 산식은 바꾸지 않는다 (REQ-VLD-012).
- `compute_sector_bubble`과 `SectorBubble.trading_value`의 의미(주봉 `Close * Volume`, 원)는 바꾸지 않으며 함수를 삭제하지 않는다 (plan.md D-10). 결함 수정 후 전환 알림이 이 함수를 더 이상 쓰지 않더라도 정리는 후속 작업이다. 다만 docstring의 "삭제 금지 — `detect_sector_transitions`가 소비" 문구(`sector_advanced.py:561-562`)는 사실과 달라지므로 소비처 문구만 갱신한다.
- 순위 계산 실패 시 빈 알림을 돌려주는 기존 예외 처리(`sector_advanced.py:1007-1011`)와 RRG 계산 예외 처리(1017-1021)는 바꾸지 않는다.
- 종목 버블 차트의 `StockBubble.trading_value`(주봉 1봉 `Close * Volume`, 원)도 바꾸지 않는다. 일봉 `VolumeWon`과 단위가 다르다는 관측만 기록한다.
- 전환 알림의 다른 네 조건, "3개 이상 충족" 규칙, 최대 5개 반환 규칙은 바꾸지 않는다.

### Out of Scope — 화면

- 기준값을 사용자가 화면에서 바꾸는 설정 UI는 만들지 않는다(유동성 하한 입력값 제외).
- 새 탭이나 새 차트는 만들지 않는다. 기존 표와 필터 막대에 열·입력만 더한다.
- 차트 셀(`ChartCell.tsx`) 머리글에 거래대금을 표시하지 않는다. 같은 파일을 여러 묶음(S2·S5·S9)이 건드리므로 이 SPEC에서 제외한다.
- `sector_minor`(하위 업종) 수준 그룹 지표는 다루지 않는다. 후속 SPEC 소관이다 (plan.md D-2).

---

## 5. 참조

구현 계획·수정 예정 파일·위험·확정된 결정은 `plan.md`, 코드·DB 조사 근거와 측정 명령은 `research.md`, 계산 흐름·응답 필드 배치·전환 알림 기준 설계는 `design.md`, 상세 Given/When/Then·엣지 케이스·범위 점검·완료 정의는 `acceptance.md`, 진행 기록은 `progress.md`를 본다. Tier L 산출물 5개(spec·plan·acceptance·design·research)와 progress.md로 구성된다. 실행(run) 단계는 이 SPEC의 작성 범위 밖이며 plan-audit와 Implementation Kickoff Approval 뒤에 진행한다.
