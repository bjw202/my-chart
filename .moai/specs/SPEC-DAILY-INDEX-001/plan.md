# SPEC-DAILY-INDEX-001 — 구현 계획

순서 원칙: 바뀔 가능성이 큰 결정(사용자 결정 기록, 저장 구조, 사용자에게 보이는 흐름)을 앞에 두고, 기계적인 단계는 뒤에 둔다.

## A. 맥락

- 카드 t35(S3). 사전 검증은 끝났고 I05는 전체 범위다(`research.md` §1).
- 개발 방식은 TDD(`.moai/config/sections/quality.yaml` `development_mode: "tdd"`, 커버리지 목표 85).
- 현행 읽기·쓰기 근거는 `research.md` §3. 이 문서는 그 근거를 인용만 한다. 데이터 모델·모듈 경계·흐름·오류 처리는 `design.md`.
- 0.4.0 개정: 사용자 결정 4건(§B)이 들어왔고 미결정 질문이 모두 닫혔다. M4(코스닥 기준 RS 선택 컬럼)가 사라져 마일스톤은 M1~M3 세 개다.

### A.1 Tier 판정 — Tier L (근거와 한계)

| 항목 | 값 | 출처 |
| --- | --- | --- |
| 요구사항(REQ) | **19건** (REQ-DIX-001~019) | `spec.md` §3 |
| 인수 기준(AC) | **23건** (AC-DIX-001~023) | `acceptance.md` |
| 마일스톤 | 3개(M1~M3) | §F |
| 변경 파일 | 12개 (코드 7 + 시험 4 + CHANGELOG 1, SPEC 문서 제외) | §D |

규칙 근거(직접 읽음, `.claude/rules/moai/workflow/spec-workflow.md` § SPEC Complexity Tier): 요구사항·인수 기준 상한은 Tier M이 각 16, Tier L이 각 25이며 두 상한은 **서로 독립**이다. REQ 19건과 AC 23건이 둘 다 Tier M 상한 16을 넘으므로 Tier M으로 내려갈 수 없다. 상한 초과는 "Tier를 올리거나 SPEC을 쪼개라"는 신호인데, 사용자가 REQ-DIX-017·018을 이 SPEC에 두기로 결정했으므로(Q4) 쪼개지 않고 Tier L로 둔다. 25건 상한 이내라 Tier L 안에서 유효하다. 파일 수 12개는 Tier M 지침 범위(5~15개)이므로 파일 수는 근거가 아니다. LOC는 추정하지 않았다.

0.3.0은 REQ 22건·AC 22건·마일스톤 4개·파일 13개였고 같은 Tier L이었다. 이번 개정에서 REQ는 22→19, AC는 22→20이 됐고 Tier L은 유지된다(두 수 모두 16 초과). run 단계에서 감사 4회차 선택 항목 D27~D29를 반영해 AC를 3건(AC-DIX-021~023) 덧붙여 23건이 됐으며 Tier L 상한 25 이내다.

Tier L 귀결(규칙에서 읽은 것): 산출물 5개(spec·plan·acceptance·design·research) + progress.md. plan-auditor 통과 기준 0.85. 경로는 Route B(PR 경로, `manager-git`이 단계별 PR). `manager-lead` 위임 기준(마일스톤 3개 이상 + 파일 10개 이상)은 사실로는 충족하지만 선택은 orchestrator의 몫이다. 프론트 화면 산출물(AC-DIX-014)과 Tier L + 프론트 모듈이 있어 `spec-workflow.md` § Conditional Design Route의 UI 경로(plan → design → run) 대상이 될 수 있으며, 적용 여부도 orchestrator가 정한다.

## B. 사용자 결정 기록 (Q1~Q4, 모두 DECIDED)

결정일 2026-12-02. 사용자 결정을 리더가 전달했다. 아래 네 항목의 미결정 표지는 모두 이 기록으로 대체됐다.

### Q1. 코스닥 종목의 일봉 RS_Line 기준을 KOSPI에서 KOSDAQ으로 바꿀까? — DECIDED: A (바꾸지 않는다)

- 결정: 일봉 RS_Line 기준을 바꾸지 않는다. 코스닥 종목의 일봉 RS_Line은 계속 KOSPI 기준이다. `RS_Line_KOSDAQ` 열을 만들지 않는다. 결정일 2026-12-02(사용자 결정, 리더가 전달).
- 근거로 남긴 사실(직접 확인): 등록부 2,538종목 중 KOSDAQ 1,715, KOSPI 823. 일봉 적재는 종목당 730일 창을 매번 다시 계산해 같은 (Name, Date) 키로 덮어쓰므로 교체하면 KOSDAQ 종목 1,715개의 창 안 이력이 한 번에 바뀐다. 주봉 RS_Line은 KOSDAQ 종목에도 KOSPI를 넘긴다(`weekly.py:355`).
- **일봉과 주봉의 RS 기준 불일치는 이 SPEC이 만들지 않는다.** 일봉도 주봉도 모든 종목에 KOSPI 기준이다.
- 채택하지 않은 안: B(새 열 `RS_Line_KOSDAQ` 추가), C(코스닥 종목 `RS_Line`을 KOSDAQ 기준으로 교체).
- 반영한 변경: M4 삭제. 옛 REQ-DIX-019~022, 옛 AC-DIX-018~020 삭제. `_DAILY_COLS`(32열)와 `tests/test_daily.py` 열 수 단언은 바뀌지 않는다. `tests/test_daily.py` 수정과 `daily.py`의 M4 부분(코스닥 종가 인자, 열 추가 가드, 열 순서 정합 갱신)이 빠진다. RS_Line 불변은 REQ-DIX-006과 AC-DIX-006·019로 확인한다.

### Q2. 분산일·팔로스루 데이의 정의와 기준값 — DECIDED: 아래 값 확정, 한 곳에서만 정의

결정일 2026-12-02(사용자 결정, 리더가 전달). 외부 자료로 검증한 값은 아니다.

| 기준값 | 확정값 |
| --- | --- |
| 분산일 | 지수 하락률 0.2% 이상 그리고 거래량이 직전 거래일보다 큼 |
| 분산일 집계 창 | 25거래일 |
| 압박 표시 | 분산일 5개 이상 |
| 팔로스루 데이 | 저점 뒤 상승 4~7일째에 상승률 1.25% 이상 그리고 거래량이 직전 거래일보다 큼 |
| 조정 중 | 고점 대비 낙폭 −5% 이하 |
| 조정 구간 고점 탐색 | 최근 252거래일 (직전 기본값 유지, 사용자가 별도 변경하지 않음) |

- 이 값들은 `market_regime.py` 안의 **한 곳**(상수 블록 또는 데이터클래스 하나)에서만 정의하고 시험이 매개변수로 덮어쓸 수 있어야 한다. 요구사항 REQ-DIX-019, 인수 기준 AC-DIX-018이다. 나중에 값을 조정해야 하면 그 한 곳과 AC-DIX-018의 기본값 단언만 고친다.
- 팔로스루 저점은 25거래일 창의 종가 최저로 둔다(REQ-DIX-010, 직전 기본값 유지).

### Q3. 시장 판단을 어느 화면에 보일까? — DECIDED: 시장 개요 탭의 `MarketPhaseCard`

- 결정: 시장 개요 탭의 `MarketPhaseCard`(`frontend/src/components/MarketOverview/MarketPhaseCard.tsx`)에 표시한다. 결정일 2026-12-02(사용자 결정, 리더가 전달).
- 이 카드는 시장 개요 탭 맨 위에 있고 KOSPI·KOSDAQ 종가와 등락률, Bull/Sideways/Bear 배지를 이미 그린다(`MarketOverview.tsx:58-65`). 순수 표시 컴포넌트다.
- 반영: REQ-DIX-015가 카드를 이름으로 지정하고 카드 밖 표시를 금지한다. AC-DIX-014는 `MarketPhaseCard`를 렌더링하고, AC-DIX-019 허용 목록은 이 카드 경로만 허용한다. `MarketOverview.tsx`는 속성 전달만 바꾼다.

### Q4. 종목별 조정 구간 RS 변화·신고가 도달 순서(REQ-DIX-017·018)를 이 SPEC에 둘까? — DECIDED: 둔다 (함수 계약)

- 결정: 이 SPEC에 함수 계약으로 유지한다(후속 SPEC으로 옮기지 않는다). 결정일 2026-12-02(사용자 결정, 리더가 전달).
- 두 요구는 종목 가격 시계열을 받는 순수 함수 계약이며 이 SPEC 안에 소비자가 없다. 응답·화면에 내지 않는다(`spec.md` §2.4). 후속 SPEC이 응답·화면 소비를 붙일 때 정의가 이미 시험(AC-DIX-016·017)으로 고정돼 있다.
- 영향: REQ·AC 수에 두 요구가 계속 포함돼 Tier L의 근거가 된다(§A.1).

## C. 저장 구조 결정 요약

(b) 별도 `index_prices` 테이블(`spec.md` §2.1, 대안 비교는 `design.md` §1). 작업자 권고이며 사용자가 따로 결정한 항목은 아니다. 사용자가 (a)를 원하면 REQ-DIX-004·005와 AC-DIX-004·005가 뒤집힌다.

테이블 열: Name, Date(`YYYY-MM-DD`), Open, High, Low, Close, Volume, 기본키 (Name, Date). 새 테이블이라 열 추가 마이그레이션은 필요 없고 `CREATE TABLE IF NOT EXISTS`로 멱등 처리한다. Q1=A로 `stock_prices`에 열을 추가하지 않으므로 SMA5 선례의 ALTER 가드 루프(`daily.py:89-95`)는 쓰지 않는다.

## D. 변경 파일 (Tier L 근거: REQ 19건·AC 23건이 모두 Tier M 상한 16 초과, §A.1. 변경 파일 12개는 Tier M 지침 범위라 파일 수는 근거가 아니다)

0.3.0은 13개였다. "이전 대비" 열이 0.4.0에서 바뀐 것을 표시한다.

| 구분 | 경로 | 마일스톤 | 내용 | 이전(0.3.0) 대비 |
| --- | --- | --- | --- | --- |
| 수정 | `my_chart/db/daily.py` | M1 | 지수 테이블 생성·저장, KOSPI·KOSDAQ 실행당 1회 수집, KOSPI 종가를 같은 응답에서 RS_Line 분모로 전달. **`_DAILY_COLS`·`stock_prices` 열·`_fetch_daily_stock` 시그니처·RS_Line 계산식은 건드리지 않는다** | M4 부분(코스닥 종가 인자, `RS_Line_KOSDAQ` 열, 열 순서 3곳 갱신) **제거** |
| **신규** | `my_chart/analysis/market_regime.py` | M2, M3 | 분산일·팔로스루·조정 구간(지수), 종목 RS 변화·도달 순서(함수 계약), **기준값 단일 정의 지점(REQ-DIX-019)** — 순수 함수 + 지수 시계열 읽기 함수 1개 | 기준값 상수 블록 추가 |
| 수정 | `backend/services/market_service.py` | M2 | 시장 개요에 `regime` 추가(실패 격리) | 변경 없음 |
| 수정 | `backend/schemas/market.py` | M2 | `regime` 스키마 | 변경 없음 |
| 수정 | `frontend/src/types/market.ts` | M2 | 타입. `regime`은 선택 필드(`regime?: RegimeData \| null`)로 둔다 — 기존 고정물(`market.test.ts`, `MarketContext.test.tsx`, `ContextBar.test.tsx`, `api/market.test.ts`)을 편집하지 않고 `tsc -b`가 통과하도록(감사 D31). 이 파일에서는 시장 개요 타입(`MarketIndexData`·`MarketOverviewResponse`)과 새 `regime` 타입만 바꾼다 | 선택 필드 명시(D31) |
| 수정 | `frontend/src/components/MarketOverview/MarketPhaseCard.tsx` | M2 | 표시(Q3 결정) | "권고 기준" 표현 → 확정 |
| 수정 | `frontend/src/components/MarketOverview/MarketOverview.tsx` | M2 | 속성 전달 | 변경 없음 |
| **신규** | `tests/test_index_prices.py` | M1 | 적재·멱등·실패·오염 방지·요청 횟수·`RS_Line` 불변(심볼 구분 가짜 사용) | M4 시험(`RS_Line_KOSDAQ`) 제거, `RS_Line` 불변 단언은 AC-DIX-006으로 이동 |
| **신규** | `tests/test_market_regime.py` | M2, M3 | 계산 정의 고정, **기준값 덮어쓰기 시험(AC-DIX-018)** | 덮어쓰기 시험 추가 |
| **신규** | `tests/test_market_regime_api.py` | M2 | 응답 가산성(`backend/tests/`가 아니라 `tests/` — `hermetic_db_paths` 적용 범위, `acceptance.md` 공통 규칙) | 변경 없음 |
| **신규** | `frontend/src/components/MarketOverview/__tests__/MarketPhaseCardRegime.test.tsx` | M2 | 표시·부재 | 변경 없음 |
| 수정(sync) | `CHANGELOG.md` | sync | 변경 기록 | 변경 없음 |
| ~~수정~~ | ~~`tests/test_daily.py`~~ | ~~M4~~ | ~~열 수 단언 32→33~~ | **삭제**: 수정하지 않는다 |

변경 없는 것(명시): `tests/test_daily.py`(열 수 단언 `== 32`가 그대로 통과), `tests/test_rs_line.py`(1회차 감사 D8 이후 계속 수정 안 함). 기존 테스트를 고치거나 지우지 않는 것은 `acceptance.md` AC-DIX-020 (3)이 명령으로 확인한다. SPEC 디렉터리 문서(`spec.md`, `plan.md`, `acceptance.md`, `design.md`, `research.md`, `progress.md`)는 위 표의 변경 파일 12개에 세지 않는다.

**`daily.py`에 `_DAILY_COLS` 변경이 필요 없다는 확인(직접 읽음)**: `_DAILY_COLS`는 `daily.py:37-47`의 32열 튜플이고 INSERT는 열 이름 기반이다(`daily.py:273-277`). 지수는 별도 테이블 `index_prices`로 가며 이 튜플·`stock_prices` CREATE 문·값 튜플을 거치지 않는다. 열 수 시험은 `tests/test_daily.py:27`의 `len(_DAILY_COLS) == 32`다. 따라서 `daily.py`의 변경은 지수 수집·저장(`price_daily_db`의 KOSPI 수집 자리 `daily.py:256-263`와 테이블 생성 보장)으로 한정된다.

## E. 영향 분석 (기존 적재·테스트)

적재 흐름: `db_service.py`의 `_run_update` 3단계 `price_daily_db(...)`(진행률 40~75)가 유일한 진입점이다. 4단계 `rebuild_stock_meta`는 `stock_prices` 최신일 행을 읽는다.

| 영역 | 영향 | 근거 |
| --- | --- | --- |
| DB 스키마 | `stock_prices` 변화 없음(32열 유지), 새 테이블 `index_prices` 1개 | `daily.py:59-96` |
| RS_Line | 값·기준 변화 없음(모든 종목 KOSPI). KOSPI 종가를 받는 응답이 저장용 응답과 같아질 뿐이다(REQ-DIX-006). AC-DIX-006이 값을 리터럴로 확인한다 | `daily.py:169-173`, `weekly.py:355` |
| 행 수 | `stock_prices` 변화 0. `index_prices`는 2지수 × 거래일. 사전 검증에서 13개월이 266행이므로 730일 창이면 지수당 약 490행 안팎으로 추정(추정, 미측정) | `research.md` §1 |
| 일봉 작업 시간 | HTTP 호출이 KOSDAQ 1회 늘어난다. 종목 약 2,500개 수집이 지배적이라 영향은 작을 것으로 보지만 **측정하지 않았다** | 미확인 |
| 시장 개요 요청 시간 | `regime`은 `index_prices`의 두 지수 × 최대 약 490행만 읽는 순수 계산이라 추가 지연은 작을 것으로 **추정**(미측정). 종목 일봉은 읽지 않는다(`spec.md` §2.4). 종목 단위 계산을 요청 경로에 넣으면 약 64만 행(2,538종목 × 최대 252행, 추정)을 요청마다 읽게 된다. 회귀는 기존 500ms 응답 시간 시험(`tests/test_market_api.py:200`)이 계속 통과하는지로만 본다 | `design.md` §5 |
| `meta_service` | 순회 기준이 등록부 종목이라 지수 행이 `stock_prices`에 없으므로 영향 없음 | `meta_service.py:201,305` |
| 깨질 수 있는 테스트 | **없다.** 열 수가 그대로라 `tests/test_daily.py::TestDailyCols::test_daily_cols_has_32_elements`(`test_daily.py:23-27`)가 수정 없이 통과한다. `tests/test_rs_line.py`의 `price_naver` 가짜(L169, L189, L209, L244)는 `lambda *a, **kw: stock_df`라 KOSPI·KOSDAQ 심볼에도 종목 프레임을 돌려주고 예외를 던지지 않지만, 이 시험들은 `_fetch_daily_stock`을 직접 부를 뿐 적재 함수(`price_daily_db`)를 거치지 않아 지수 수집(M1)의 영향을 받지 않는다. `_fetch_daily_stock`의 시그니처를 바꾸지 않으므로 기존 호출(`kospi_close=…`만 넘김)이 그대로 통한다 | `test_daily.py:27`, `test_rs_line.py:169,189,209,244`, `daily.py:122-125` |
| 새 시험의 가짜 | 적재 함수를 도는 새 시험(AC-DIX-001~006)은 **심볼 구분 가짜**가 필요하다. 심볼 비구분 가짜를 쓰면 종목 행이 지수 행으로 저장되고 RS_Line 분모가 종목 종가가 되어 1.0이 된다. 1회차 감사가 확인한 사실이며 `acceptance.md` 공통 규칙에 명시했다 | 위 행 |
| 영향 없는 테스트 | `tests/test_db_service.py:177,201`은 `price_daily_db`를 통째로 패치한다. 행 수·Name 집계 테스트(`test_aggregation_fixture.py:246-274`)는 프로즌 DB를 읽으므로 적재 변경과 무관(후자는 미재확인) | 직접 읽음 |

## F. 마일스톤 (되돌리기 어려운 순)

1. **M1 지수 수집·저장** — 테이블 스키마와 저장 규칙. 이후 모든 것의 데이터 계약이라 가장 먼저 고정한다. 종료 조건: AC-DIX-001~006, 023.
2. **M2 시장 국면 판단** — 계산 정의(Q2), 응답 추가 필드(`regime`), 화면(`MarketPhaseCard`, Q3). 사용자 가시 흐름. 종료 조건: AC-DIX-007~014, 021, 022.
3. **M3 조정 구간 지표** — 낙폭·조정 중 판정(지수), 종목 RS 변화·도달 순서(함수 계약, Q4), 기준값 단일 정의 확인(AC-DIX-018). 순수 계산. 종료 조건: AC-DIX-015~018.
4. 공통 종료: AC-DIX-019(범위 점검, 변경 허용 목록)와 AC-DIX-020(기존 테스트·프론트 회귀 없음).

옛 M4(코스닥 기준 RS_Line)는 Q1=A로 삭제됐다. 열 순서 정합(@MX:WARN) 갱신도 이 SPEC에서는 일어나지 않는다.

## G. 되돌리기 (롤백)

- 코드: 병합 커밋을 `git revert -m 1 <merge-sha>`로 되돌린다.
- 지수 테이블: 다른 코드가 참조하지 않으므로 `DROP TABLE IF EXISTS index_prices`로 안전하게 지울 수 있다. 되돌린 코드는 이 테이블을 읽지 않는다.
- 행: `index_prices` 행 삭제는 `DELETE FROM index_prices`로 충분하다.
- `stock_prices`는 바뀌지 않으므로 되돌릴 열·값이 없다(0.3.0의 `RS_Line_KOSDAQ` 열 처리 항목은 Q1=A로 사라졌다).
- **권고(자동 수행 아님)**: run 단계에서 운영 DB에 적재하기 **전에** 운영 일봉 DB 파일(`my_chart/config.py:44`, `backend/deps.py:10`의 경로)을 복사해 백업한다. 이 SPEC은 지금 백업을 수행하지 않는다.

## H. 다른 카드와 겹침

카드 t34(`WT-value-leaders`, `SPEC-VALUE-LEADERS-001`)의 plan 문서(0.3.0)를 2026-12-02에 직접 읽어 겹침을 갱신했다(`t34/.moai/specs/SPEC-VALUE-LEADERS-001/plan.md:145-154`와 `spec.md:118,281`). t34 작업 트리의 실제 코드 변경은 아직 없고(`git diff --name-only main...HEAD`가 SPEC 문서 7개뿐) 겹침 측정은 하지 않았다. 아래 t34 칸은 t34 plan의 선언이며 구현 결과가 아니다.

| 파일 | t35 | t34 선언 | 위험 |
| --- | --- | --- | --- |
| `my_chart/db/daily.py` | 수정(M1) | **수정 안 함**(t34 spec A2: `daily.py`와 DB 갱신 파이프라인을 바꾸지 않는다) | 낮음. 0.3.0이 걱정한 `_DAILY_COLS`·`_ensure_daily_table` 편집 충돌은 t35도 그 부분을 건드리지 않으므로 사라졌다 |
| `tests/test_daily.py` | **수정 안 함**(0.4.0) | 수정 안 함 | 없음 |
| `backend/services/market_service.py` | 수정 | 수정 계획 없음(전환 알림 호출 서명 불변. 수정이 필요해지면 run 단계에서 차단 보고) | 낮음. 같은 함수 `get_market_overview` 안이므로 t34가 건드리게 되면 수동 해결 |
| `backend/schemas/market.py` | 수정 | 수정 계획 없음 | 낮음 |
| `frontend/src/types/market.ts` | 수정(`regime` 타입 추가) | 수정(`SectorRankItem` 타입 확장) | **겹침 후보** — 같은 파일의 다른 블록. 병합 시 충돌 확인 |
| `CHANGELOG.md` | sync에서 추가 | sync에서 추가 | 일상적 병합 충돌 후보 |
| `my_chart/analysis/sector_advanced.py` | 수정 안 함 | 수정 | 없음 |
| `frontend/src/components/ChartGrid/ChartCell.tsx` | 수정 안 함 | 수정 안 함(t34 spec §제외) | 없음 |

## I. @MX 태그 계획 (주석은 `code_comments: ko`)

- `@MX:ANCHOR`(+`@MX:REASON`): 지수 시계열을 읽는 공용 함수. 시장 판단·조정 구간이 모두 쓰므로 fan_in 3 이상이 예상된다.
- `@MX:NOTE`: `market_regime.py` 기준값 정의 지점(REQ-DIX-019 — "기준값은 여기서만 정의, 시험은 매개변수로 덮어쓴다")과 "거래량 단위 미확인, 일 대비 비교만 사용" 문구.
- `@MX:WARN`: `daily.py`의 열 순서 정합 주석(`daily.py:32-36`)은 **갱신하지 않는다**(`_DAILY_COLS`를 바꾸지 않으므로). 지수 수집·저장 코드는 그 3곳 정합과 무관하다는 한 줄 NOTE만 지수 테이블 생성부에 둔다.
- `@MX:TODO`: 없음(run에서 남기면 GREEN 단계에서 제거).

## J. 위험

| 위험 | 대응 |
| --- | --- |
| 지수 거래량 단위가 바뀌는 날이 있으면 분산일 비교가 틀린다 | 비교는 인접일 값끼리라 단위가 일정하면 무관. 단위 변경 여부는 미확인(`research.md` §4) |
| 미래 날짜·휴장일에 API가 빈 응답 | 행이 없으면 저장하지 않고, 기존 실패 경로와 같은 경고로 처리 |
| 새 적재 시험이 심볼 비구분 가짜를 쓰면 거짓 통과 | `acceptance.md` 공통 규칙으로 심볼 구분 가짜를 요구, AC-DIX-006의 RS_Line 값 단언이 분모 오구현을 잡는다 |
| 종목별 계산(REQ-DIX-017·018)이 이 SPEC 안에서 소비자가 없다 | 의도된 함수 계약(`spec.md` §2.4, Q4 결정). 후속 SPEC이 소비하기 전까지는 단위 시험만 있는 코드다 |
| 프론트 의존성이 이 작업 트리에 없어 프론트 시험을 plan 시점에 실행하지 못했다 | run 첫 단계에서 `npm --prefix frontend install` 후 AC-DIX-020 (2)를 기준선으로 한 번 실행한다 |
| 기준값 단일 정의를 grep으로 확인하는 데 한계가 있다 | 소수 기준값(0.002·0.0125·0.05)만 grep으로 확인하고 정수 기준값(25·252·5·4~7)은 AC-DIX-018 덮어쓰기 시험이 대신한다. 정수가 다른 곳에 중복 정의돼도 덮어쓰기 결과가 틀리면 잡히지만, 값이 우연히 같은 중복은 놓칠 수 있다 |
| Tier L이 파일 수가 아니라 REQ·AC 개수에만 의존한다 | 두 상한 모두 16을 넘어 규칙상 Tier M 불가. 감사가 Tier L을 과하다고 보면 쪼개기(REQ-DIX-017·018 분리)가 정당한 대안이지만 Q4에서 사용자가 이미 유지로 결정했다 |
| 새 REQ-DIX-019·AC-DIX-018이 옛 번호(M4)와 같은 숫자를 재사용한다 | `spec.md` HISTORY·§4에 옛 번호 삭제와 새 의미를 명시했고, `.moai/reports/plan-audit/`의 옛 보고서가 말하는 019~022·018~022는 옛 번호임을 적었다. 감사 3회차 이후의 새 보고서는 새 번호 기준이다 |

## K. 교차 참조

`SPEC-MARKET-BREADTH-001`(시장 개요 기존 구조), `SPEC-RS-LINE-001`(일봉 RS_Line 도입, 이 SPEC은 그 기준을 바꾸지 않는다), `SPEC-SMA5-FILTER-001`(열 추가 선례와 열 순서 정합 위험 — 이번에는 열을 추가하지 않아 해당 위험을 건드리지 않는다), `SPEC-SECTOR-GRID-001`, `SPEC-VALUE-LEADERS-001`(카드 t34). 배경 보고서: `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/reports/swing-scan-feedback-2026-12-01.md`(S3 결정 항목 `:139`).
