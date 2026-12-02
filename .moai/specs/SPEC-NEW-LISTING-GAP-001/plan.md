# SPEC-NEW-LISTING-GAP-001 — 구현 계획 (plan.md)

> 배치 원칙: **뒤집힐 가능성이 큰 결정을 위로, 기계적 작업을 아래로.** 맨 앞의 "결정이 필요한 질문"이 사람의 판단이 들어갈 부분이고, 마일스톤은 그 판단이 확정된 뒤의 실행 순서다.
> plan 단계 산출물(v0.1.0)이다. `[NEEDS CLARIFICATION]` 표시는 조정자 지시에 따른 의도된 열린 결정이며, 사용자 답을 받은 뒤 결정 기록으로 바꾸고 표시를 지운다. 코드는 건드리지 않았고 서버도 띄우지 않았다. 근거는 `research.md`, 요구사항은 `spec.md` §3, 인수 기준은 `acceptance.md`다. 시간 예측은 쓰지 않는다. 코드 줄 번호는 HEAD `eb55199` 기준이다.

---

## 결정이 필요한 질문

[NEEDS CLARIFICATION] 다섯 건 모두 아직 사용자가 정하지 않았다. 추천안은 작업자 의견이며 spec.md는 추천안을 전제로 썼다.

### Q1 — 일봉 52주 고점: 가용 기간으로 계산할까, 사유만 표시할까 [NEEDS CLARIFICATION]

사실: 결측 39종목은 일봉 10~247봉뿐이고(250봉 미만), 코드는 `rolling(250, min_periods=250)`으로 일부러 NaN을 낸다(research.md R2).

| 선택지 | 바뀌는 것 | 위험 |
|---|---|---|
| (a) 사유만 표시 (추천) | `daily.py` 불변. 종목 표 52W고 칸이 "계산 불가"(툴팁 "52주 이력 부족")를 그린다. | 값은 계속 없다. |
| (b) 가용 기간으로 계산 | `daily.py:173-174`의 `min_periods`를 낮춰 신규 상장도 "지금까지의 최고가"를 낸다. 운영 DB 재생성이 따라온다(사용자 작업). | "52주 고점" 의미가 종목마다 달라진다. 일봉 필터(`daily_filters.py`)·`stock_meta.high52w`·Minervini 조건의 결과가 바뀌고, 10봉짜리 종목이 "52주 신고가"로 잡힐 수 있다. `daily.py`는 다른 카드와 겹칠 수 있다. |
| (c) (a) + 가용 기간 값을 별도 열로 | 새 DB 열 + 적재 변경 + 화면 열. | 범위가 이 카드를 넘는다. |

작업자 추천: **(a)**. 권장 전제조건: 52주 고점의 정의(250봉)를 지금 필터와 같게 유지하고 싶을 때. 신규 상장 종목의 신고가 판별이 실제로 필요해지면 (c)를 별도 SPEC으로 한다.

### Q2 — 주봉 RS `dropna` 부수효과 9종목을 고칠까 [NEEDS CLARIFICATION]

사실: 9종목은 RS 원시값 다섯 개가 모두 있는데 RS 계산에 쓰지 않는 `SMA40_Trend_4M`이 NULL이라 `weekly.py:416` `df.dropna()`에 걸린다. 주봉 53~55봉 종목이라 `SMA40_Trend_4M`이 채워지는 56봉이 되면 저절로 해소된다. 이 거동은 SPEC-RS-REBALANCE-001 REQ-RSR-023이 "현행 유지"로 못박았고 `tests/test_rsr_m1_denominator.py:262-276`(AC-RSR-018)이 단언한다.

| 선택지 | 바뀌는 것 | 위험 |
|---|---|---|
| (a) 유지, `excluded`로 표시 (추천) | `weekly.py` 불변. 9종목은 "집계 제외" 사유를 받는다. | 몇 주 동안 9종목의 RS가 없다. |
| (b) `dropna`를 RS 다섯 열로 좁힘 | `weekly.py` `_filter_rs_universe` 수정, AC-RSR-018 시험이 뒤집힌다(W 종목이 등급을 받음). 모든 날짜의 순위 분모가 달라져 전 종목 RS가 소폭 변하므로 `relative_strength` 재생성이 필요하다(사용자 작업, 사본 검증 후). | REQ-RSR-023 되돌림. 과거 RS 값 전체가 바뀐다. `weekly.py`는 다른 카드와 겹칠 수 있다. 이득은 9종목(0.4%)·몇 주분이다. |

작업자 추천: **(a)**. 권장 전제조건: 9종목이 56봉에 도달하면 스스로 해소된다는 점(53~55봉)이 유효할 때. (b)는 `SMA40_Trend_4M`이 더 긴 창으로 바뀌는 등 영구 결측이 생길 때 별도 SPEC.

### Q3 — 사유를 몇 갈래로, 어떤 문구로 [NEEDS CLARIFICATION]

사실: 결측 151종목 = 거래정지 105(69%) + 이력 부족 37(24%) + 집계 제외 9(6%). 상장일이 DB에 없다(research.md R4).

| 선택지 | 문구 |
|---|---|
| (a) 3분류 (추천) | 거래정지 / 이력 부족(주봉 53주 미만) / 집계 제외. "상장 1년 미만"이라는 말은 쓰지 않는다. |
| (b) 카드 원문대로 한 갈래 | "상장 1년 미만" 하나. — 105종목에 틀린 설명이 붙는다. |
| (c) 2분류 | 거래정지 / 그 밖(이력 부족+집계 제외). |

작업자 추천: **(a)**. 권장 전제조건: 거래정지와 이력 부족을 사용자가 구별해서 보고 싶을 때(매매 판단이 다르다). 구별이 필요 없으면 (c).

### Q4 — 표시 위치 [NEEDS CLARIFICATION]

| 선택지 | 비고 |
|---|---|
| (a) 종목 표 RS 칸 + 52W고 칸 (추천) | `StockTable.tsx` 두 칸. 사유 문구용 인라인 `<span>`을 쓰고 `MetricCell`은 고치지 않는다(자체 툴팁 고정). |
| (b) 종목 표 RS 칸만 | 52W고 칸의 `null`/`false` 혼동은 남는다. |
| (c) (a) + 차트 셀 | 차트 셀은 t39(RS 가독성)·t40(섹터 단위 탐색)이 고치는 파일(`ChartCell.tsx`·`ChartGrid.tsx`)이다. 같은 웨이브 병합 충돌 위험. |

작업자 추천: **(a)**. 권장 전제조건: t39·t40이 차트 셀을 먼저 바꾸는 중이라는 점. 차트 셀 표시는 그 카드가 끝난 뒤 한 줄 추가로 따로 한다.

### Q5 — `rs_12m`을 null로 바꿀까 [NEEDS CLARIFICATION]

사실: 서비스가 결측 `rs_12m`을 0.0으로 내보낸다. `tests/test_rsr_m4_rs1m_responses.py:82-83`이 `rs_12m == round(rs12 or 0.0, 2)`를 단언하고, SPEC-RS-REBALANCE-001 REQ-RSR-014가 "이름·의미 불변"이다. 응답 스키마 `rs_12m: float`는 비선택이고 프런트 `rs_12m: number`·정렬·임계 비교가 이 값에 기댄다.

| 선택지 | 바뀌는 것 | 위험 |
|---|---|---|
| (a) 0.0 유지 + `rs_missing_reason` 추가 (추천) | 기존 시험·소비처 불변. | 사유를 읽지 않는 화면은 계속 0을 본다(알려진 제약). |
| (b) `rs_12m`을 `null` 허용으로 | `schemas/stage.py`·`types/stage.ts`·정렬·임계 비교·섹터 평균·버블 등 소비처 전부와 위 시험을 고쳐야 한다. | 영향 범위가 크고 t39·t40·t42와 파일이 겹친다. |

작업자 추천: **(a)**. 권장 전제조건: 이 카드가 종목 표만 바로잡는다는 범위일 때. 모든 화면의 RS 결측을 한 번에 바로잡으려면 (b)를 별도 SPEC으로.

---

## 수정 예정 파일 (리더가 run 순서를 정할 때 쓴다)

추천안(Q1~Q5 모두 (a)/3분류/(a)) 기준이다. "겹침"은 같은 웨이브의 다른 카드가 고칠 수 있는 파일이다.

| 파일 | 변경 | 겹침 가능성 |
|---|---|---|
| `backend/schemas/stage.py` | `StageStock`에 `rs_missing_reason` 선택 필드 | **t42**(약세·베이스 목록이 `StageStock`에 필드를 더할 수 있음), t39 |
| `backend/services/stage_service.py` | `_load_extended_weekly_fields`에 `Volume`·`RS_12M` 읽기, 사유 판정 함수, 두 `StageStock(...)` 생성부(`:367`·`:412`)에 필드 전달 | **t42**, t39 (같은 `StageStock(...)` 생성부를 건드릴 수 있음) |
| `frontend/src/types/stage.ts` | `Stage2Candidate.rs_missing_reason?` 타입 | **t42**, t39 |
| `frontend/src/components/StockExplorer/StockTable.tsx` | RS 칸(`:347-348`)·52W고 칸(`:377-378`) 렌더 | **t42**(열·필터), **t39**(RS 칸) |
| `frontend/src/components/common/MetricCell.tsx` | (변경 없음 — 툴팁을 바꿀 통로가 없어 사유 칸은 `StockTable.tsx` 인라인 `<span>`으로 그린다) | — |
| `backend/tests/test_stage_service.py` | 사유 판정 시험 추가 | t42 |
| `frontend/src/components/StockExplorer/__tests__/StockTable.missingReason.test.tsx` (신규) | 사유별 렌더 | 신규 파일 |
| `frontend/src/components/StockExplorer/__tests__/StockExplorer.missingReason.test.tsx` (신규) | 컨테이너 렌더 시험 | 신규 파일 |
| `CHANGELOG.md` | sync가 쓴다 | 모든 카드 |
| **건드리지 않는 파일(추천안)** | `my_chart/db/daily.py`, `my_chart/db/weekly.py`, `backend/services/meta_service.py`, `my_chart/analysis/stage_classifier.py`, `frontend/src/components/ChartGrid/*` | Q1·Q2가 (b)이면 `daily.py`/`weekly.py`/`meta_service.py`가 들어오고 다른 적재 카드와 같은 웨이브 금지 |

run 순서 제안: 같은 `StageStock`·`StockTable.tsx`를 고치는 t42·t39와 **직렬**로 돈다(필드 추가 충돌). 이 카드는 서비스·타입이 작아 t39·t42 뒤에 두면 병합 충돌이 가장 적다.

---

## 마일스톤

시간은 적지 않는다. 우선순위와 순서만 적는다.

- **M0 (Priority High) 기준선 고정**: `BASE = git rev-parse HEAD`, 사유 판정 대상 종목 목록(105/37/9)을 `.moai/state/verify/<session>/`에 저장(`mode=ro`), 기존 시험 기준선(pytest 대상 파일, vitest `--root frontend`, tsc app/test) 실행·기록. 기존 시험 영향 목록(acceptance.md §C)의 "[관측]" 항목을 처음 읽어 기록.
- **M1 (Priority High) 백엔드 사유 판정 [대조]**: RED — 사유 판정 시험(픽스처 DB: 거래정지/이력 부족/집계 제외/정상 4종)을 먼저 쓴다. GREEN — `_load_extended_weekly_fields`에 `Volume`·`RS_12M` 추가, `_missing_reason(...)` 순수 함수, 두 생성부 전달. 되돌림 RED 관측(acceptance.md AC-NLG-001·002).
- **M2 (Priority High) 응답 스키마·계약**: `StageStock.rs_missing_reason` 선택 필드, `rs_12m` 값 불변 시험, 응답 계약 시험 통과.
- **M3 (Priority Medium) 프런트 타입·종목 표 RS 칸 [대조]**: RED — `StockTable.missingReason.test.tsx`. GREEN — `StockTable.tsx` RS 칸이 사유 분기. 되돌림 RED 관측.
- **M4 (Priority Medium) 52W고 칸 [대조]**: `near_52w_high === null` → "계산 불가". `undefined`/`false`/`true` 불변 시험.
- **M5 (Priority High) 컨테이너 렌더 시험 [대조]**: `StockExplorer`를 그려 응답 → 칸까지 확인(acceptance.md §A.4). 되돌림 RED 관측.
- **M6 (Priority High) 회귀·타입·라이브 대조**: pytest·vitest 대상, tsc app/test 오류 0건, 읽기 전용 라이브 불변식(합 = 결측 종목 수, 차집합 ∅), 범위 점검(`git diff --stat`에 적재 코드 없음).

## 위험과 대응

| 위험 | 대응 |
|---|---|
| `near_52w_high` null 표시가 기존 시험 픽스처를 깬다 | `=== null`만 "계산 불가". `undefined` 불변. AC-NLG-008이 기존 StockTable 시험 전수 통과를 요구한다. |
| 사유 필드를 `StageStock(...)` 두 곳 중 한 곳만 채움 | REQ-NLG-007 + AC-NLG-001이 두 경로를 각각 단언한다. |
| 라이브 개수(105/37/9)가 DB 갱신으로 변함 | 시험은 개수가 아니라 합 불변식을 단언한다(REQ-NLG-015). |
| t42·t39와 `StageStock` 필드 충돌 | 위 run 순서 제안. 필드는 선택 필드라 의미 충돌은 없고 텍스트 병합 충돌만 있다. |
| 사유 필드를 쓰지 않는 소비처가 0을 본다 | spec.md §6 알려진 제약으로 명시. |
