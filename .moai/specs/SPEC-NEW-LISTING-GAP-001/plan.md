# SPEC-NEW-LISTING-GAP-001 — 구현 계획 (plan.md)

> 배치 원칙: **뒤집힐 가능성이 큰 결정을 위로, 기계적 작업을 아래로.** 맨 앞의 "결정 기록"이 사람의 판단이 들어간 부분이고, 마일스톤은 그 판단이 확정된 뒤의 실행 순서다.
> plan 단계 산출물(v0.2.0)이다. 코드는 건드리지 않았고 서버도 띄우지 않았다. 근거는 `research.md`, 요구사항은 `spec.md` §3, 인수 기준은 `acceptance.md`다. 시간 예측은 쓰지 않는다. 코드 줄 번호는 HEAD `eb55199` 기준이다.

---

## 결정 기록

2026-12-03 리더 확정(사용자 위임, 근거 = 작업자 권장안). 아래 다섯 결정은 모두 확정되어 열린 질문이 없다. 선택되지 않은 가지의 요구사항·인수 기준·파일은 이 문서 묶음에서 정리했다.

| 번호 | 결정 | 확정 내용 | 근거(확인한 사실) |
|---|---|---|---|
| Q1 | 일봉 52주 고점 | **사유만 표시**. 250봉 정의 유지, `daily.py` 불변 | 결측 39종목은 일봉 10~247봉이라 `min_periods=250`이 일부러 NaN을 낸다. 정의를 낮추면 `daily_filters.py`·`stock_meta.high52w`·Minervini 조건 결과가 바뀐다 |
| Q2 | `dropna` 9종목 | **유지**, `excluded`로 표시. REQ-RSR-023·AC-RSR-018 그대로 | 9종목은 주봉 53~55봉이라 56봉이 되면 자연 해소된다. 좁히면 전 종목 RS가 변해 DB 재생성이 필요하다 |
| Q3 | 사유 분류 | **3분류**: 거래정지(`halted`) / 이력 부족(`insufficient_history`) / 집계 제외(`excluded`). "상장 1년 미만" 문구는 쓰지 않음 | 결측의 69%가 거래정지이고 상장일 열이 DB에 없다 |
| Q4 | 표시 위치 | **종목 표 RS 칸 + 52W고 칸만**. 차트 셀 제외 | 차트 셀(`ChartCell.tsx`·`ChartGrid.tsx`)은 t39·t40 소관이다 |
| Q5 | `rs_12m` | **0.0 유지 + 새 선택 필드 `rs_missing_reason`** | `tests/test_rsr_m4_rs1m_responses.py:82-83`이 `rs_12m == round(rs12 or 0.0, 2)`를 고정하고 REQ-RSR-014가 이름·의미 불변이다 |

되돌림 조건(참고): Q1·Q2를 바꾸려면 별도 적재 SPEC이 필요하다(`daily.py`·`weekly.py`·`meta_service.py` 수정 + 사용자가 운영 DB를 재생성). Q5를 바꾸려면 `rs_12m` 소비처 전부(정렬·임계·섹터 평균·버블)를 함께 고치는 별도 SPEC이 필요하다.

---

## 수정 예정 파일 (리더가 병합 순서를 정할 때 쓴다)

웨이브 구성(리더 확정 2026-12-03): 웨이브 A = t39 + t40 + t41 동시 run(서로 다른 워크트리), 웨이브 B = t42(A가 main에 병합된 뒤 시작). t39는 stage 파일과 `ChartGrid.tsx`를 고치지 않는다. 겹치는 상대는 t40(`dd_52w_pct` 필드 추가)이다. 공유 파일은 **기존 줄을 바꾸지 않고 블록 끝에 추가만** 한다.

| 파일 | 변경 | 겹침(웨이브 A) |
|---|---|---|
| `backend/schemas/stage.py` | `StageStock` 필드 블록 끝에 `rs_missing_reason` 선택 필드 한 줄 추가 | **t40**(`dd_52w_pct` 추가) — 같은 블록 끝, 추가만이라 충돌은 줄 위치뿐 |
| `backend/services/stage_service.py` | `_load_extended_weekly_fields`에 `Volume`·`RS_12M` 읽기와 사유 판정 함수 추가(새 함수는 파일 끝 쪽), 두 `StageStock(...)` 생성부(`:367`·`:412`) 인자 끝에 `rs_missing_reason=` 추가 | **t40**(같은 생성부에 `dd_52w_pct=` 추가) |
| `frontend/src/types/stage.ts` | `Stage2Candidate` 끝에 `rs_missing_reason?` 한 줄 추가 | **t40** |
| `frontend/src/components/StockExplorer/StockTable.tsx` | RS 칸(`:347-348`)·52W고 칸(`:377-378`) 렌더에 사유 `<span>` 분기 추가 | t39는 이 칸을 고치지 않는다(차트 셀·표 외 영역). t40 변경 여부는 병합 때 확인 |
| `backend/tests/test_price_badges_api.py` | `PBG_STRIP_KEYS` 정의 **다음 줄에** `PBG_STRIP_KEYS \|= {"rs_missing_reason"}` 한 줄 추가(기존 줄 불변) | **t40**(같은 위치에 키 추가 가능 — 병합 때 두 줄을 모두 남긴다) |
| `backend/tests/test_value_leaders_api.py` | `TV_STRIP_KEYS` 정의 **다음 줄에** `TV_STRIP_KEYS \|= {"rs_missing_reason"}` 한 줄 추가 | **t40** |
| `frontend/src/components/common/MetricCell.tsx` | 변경 없음 — 툴팁을 바꿀 통로가 없어 사유 칸은 `StockTable.tsx` 인라인 `<span>`으로 그린다 | — |
| `backend/tests/test_stage_service.py` | 사유 판정 시험 함수 추가(파일 끝) | — |
| `frontend/src/components/StockExplorer/__tests__/StockTable.missingReason.test.tsx` (신규) | 사유별 렌더 | 신규 파일 |
| `frontend/src/components/StockExplorer/__tests__/StockExplorer.missingReason.test.tsx` (신규) | 컨테이너 렌더 시험 | 신규 파일 |
| `CHANGELOG.md` | sync가 `[Unreleased]` 블록 끝에 항목만 추가 | 모든 카드 |
| **건드리지 않는 파일** | `my_chart/db/daily.py`, `my_chart/db/weekly.py`, `backend/services/meta_service.py`, `my_chart/analysis/stage_classifier.py`, `frontend/src/components/ChartGrid/*` | — |

병합 순서: 웨이브 A 안에서는 어느 카드가 먼저든 된다. t40과 같은 줄 위치에 추가가 겹치면 두 추가 줄을 모두 남기면 된다(의미 충돌 없음). t42는 A가 모두 병합된 뒤 시작한다.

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
| t40과 `StageStock`·STRIP_KEYS 같은 위치 추가 | 모두 "끝에 추가만"이라 의미 충돌은 없다. 병합 때 두 추가 줄을 모두 남긴다. |
| 사유 필드를 쓰지 않는 소비처가 0을 본다 | spec.md §6 알려진 제약으로 명시. |
