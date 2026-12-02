# SPEC-DAILY-INDEX-001 — 구현 계획

순서 원칙: 바뀔 가능성이 큰 결정(미결정 질문, 저장 구조, 사용자에게 보이는 흐름)을 앞에 두고, 기계적인 단계는 뒤에 둔다.

## A. 맥락

- 카드 t35(S3). 사전 검증은 끝났고 I05는 전체 범위다(`research.md` §1).
- 개발 방식은 TDD(`.moai/config/sections/quality.yaml` `development_mode: "tdd"`, 커버리지 목표 85).
- 현행 읽기·쓰기 근거는 `research.md` §3. 이 문서는 그 근거를 인용만 한다. 데이터 모델·모듈 경계·흐름·오류 처리는 `design.md`.

## B. 미결정 질문 (필수 Q1~Q3, 선택 Q4)

spec.md와 acceptance.md는 아래 권고 기본값으로 유효하다. 답이 다르면 해당 REQ·AC 리터럴만 고친다. Q4는 선택 항목이며, 답이 없으면 권고(함수 계약으로 이 SPEC에 둔다)로 진행한다.

### Q1. 코스닥 종목의 일봉 RS_Line 기준을 KOSPI에서 KOSDAQ으로 바꿀까? [NEEDS CLARIFICATION]

사실(직접 확인한 것):
- 등록부 2,538종목 중 KOSDAQ 1,715, KOSPI 823(2026-12-02 프로젝트 가상환경으로 직접 집계).
- 현행은 모든 종목을 KOSPI 종가로 나눈다(`daily.py:169-173`).
- 일봉 적재는 종목당 730일 창을 매번 다시 계산해 같은 (Name, Date) 키로 덮어쓴다(창 `daily.py:244`, 컬럼명 기반 INSERT OR REPLACE). 따라서 **교체하면 다음 적재 한 번에 KOSDAQ 종목 1,715개의 창 안 이력이 전부 새 값으로 바뀐다.**
- 주봉 RS_Line은 KOSDAQ 종목에도 KOSPI를 넘긴다(`weekly.py:355`). 일봉만 바꾸면 **일봉 선과 주봉 선의 기준이 달라진다.**
- 차트의 일봉 RS_Line 소비 경로: `chart_service.py:36` → `ChartCell.tsx:225-226`. 그 밖의 소비자는 확인하지 못했다(미확인).

| 옵션 | 내용 | 영향 |
| --- | --- | --- |
| A | 바꾸지 않는다(M4 삭제) | 변화 없음. 코스닥 종목 RS가 계속 KOSPI 상대값 |
| **B (권고)** | 새 열 `RS_Line_KOSDAQ`를 추가하고 `RS_Line`은 그대로 둔다 | 기존 값 변화 0, 화면 변화 0. `_DAILY_COLS` 32→33으로 `tests/test_daily.py` 열 수 단언과 열 순서 정합 주석(@MX:WARN) 갱신 필요 |
| C | KOSDAQ 종목의 `RS_Line`을 KOSDAQ 기준으로 교체 | 1,715종목 이력 전체 변경, 주봉과 불일치, 되돌리려면 재적재 |

권고 근거: B는 기존 값을 건드리지 않고, 바꿀지 말지를 화면에서 비교해본 뒤 정할 수 있다. 권고 조건: 소비 전환(어느 화면이 새 열을 쓰는가)을 후속 결정으로 미루는 데 동의할 때.

### Q2. 분산일·팔로스루 데이의 정의와 기준값 [NEEDS CLARIFICATION]

| 항목 | 권고 기본값 | 대안 |
| --- | --- | --- |
| 분산일 하락률 | 0.2% | 0.1% / 0.5% 등 |
| 분산일 창 | 25거래일 | 20 / 30 |
| 팔로스루 상승률 | 1.25% | 1.0% / 1.5% |
| 팔로스루 상승일 | 4~7일째 | 4~10일째 |
| 팔로스루 저점 | 25거래일 창의 종가 최저(REQ-DIX-010) | 별도 조정 시작점 규칙 |
| 압박 표시 | 분산일 5개 이상 | 4개 이상 / 표시 없음 |
| 조정 구간 고점 탐색 | 252거래일 | 120거래일 등 |
| 조정 중 판정 최소 낙폭(REQ-DIX-016, 1회차 감사 후 추가) | 5% | 3% / 10% 등 |

숫자의 출처는 작업자 권고이며 이번 실행에서 외부 자료로 검증하지 않았다. 권고 조건: 신고가 직후 조정 국면을 보는 스윙 투자 용도.

### Q3. 시장 판단을 어느 화면에 보일까? [NEEDS CLARIFICATION]

코드에 실재하는 후보(직접 읽음):

| 후보 | 위치 | 특성 |
| --- | --- | --- |
| **MarketPhaseCard (권고)** | `frontend/src/components/MarketOverview/MarketPhaseCard.tsx` | 시장 개요 탭 맨 위 카드. 이미 KOSPI·KOSDAQ 종가와 등락률, Bull/Sideways/Bear 배지를 그린다(`MarketOverview.tsx:58-65`). 순수 표시 컴포넌트 |
| ContextBar | `frontend/src/components/ContextBar/ContextBar.tsx` | 상단 한 줄(국면 배지, Choppy, 강약 섹터). 모든 탭에서 보이지만 공간이 좁다 |
| 신규 카드 | `MarketOverview.tsx`에 새 컴포넌트 | 변경 파일이 늘어난다 |

권고 근거: 지수별 숫자를 이미 다루는 곳이다. 권고 조건: 시장 개요 탭을 열어서 보는 흐름이면 충분할 때.

### Q4. (선택) 종목별 조정 구간 RS 변화·신고가 도달 순서(REQ-DIX-017·018)를 이 SPEC에 둘까? [NEEDS CLARIFICATION]

사실(직접 확인한 것):
- 두 요구는 종목 가격 시계열을 받는 순수 함수 계약이며 **이 SPEC 안에 소비자가 없다**(`spec.md` §2.4). 응답·화면에 내지 않는다.
- 배경 보고서는 I03을 "조정 구간 낙폭·RS 변화, 신고가 도달 순서"로 적는다(`swing-scan-feedback-2026-12-01.md:92`). 지수 쪽 낙폭·조정 중 판정(REQ-DIX-016)은 응답에 나가지만 종목 쪽 두 계산은 나가지 않는다.
- 범위 판단은 이미 `spec.md` §2.4에 적혀 있으나, Q1~Q3과 달리 사용자가 답할 기회가 없었다.

| 옵션 | 내용 | 영향 |
| --- | --- | --- |
| **A (권고)** | 이 SPEC에 함수 계약으로 둔다 | REQ 22건·AC 22건 유지. 후속 SPEC이 응답·화면 소비를 붙일 때 정의가 이미 시험으로 고정돼 있다 |
| B | 두 요구를 후속 SPEC으로 옮긴다 | REQ-DIX-017·018과 AC-DIX-016·017이 빠지고 이후 번호가 당겨진다. `market_regime.py`에서 종목 단위 함수와 M3의 해당 시험이 빠진다. Q1=A와 겹치면 REQ 16건·AC 17건(22−4−2, 22−3−2)이라 REQ는 Tier M 상한(16)과 같고 AC는 상한(16)을 하나 넘으므로 Tier는 그때 다시 판단한다. Q1=A 없이 B만이면 REQ 20건·AC 20건으로 Tier L 유지 |

권고 근거: 정의를 이 SPEC에서 시험으로 고정해 두면 소비 SPEC이 정의를 다시 논의하지 않는다. 권고 조건: 소비자 없는 코드가 잠시 남는 것을 감수할 때. 옵션 B는 지금 소비자가 없다는 이유로 범위를 줄이는 쪽이다.

## C. 저장 구조 결정 요약

(b) 별도 `index_prices` 테이블(`spec.md` §2.1, 대안 비교는 `design.md` §1). 권고이며, 사용자가 (a)를 원하면 REQ-DIX-004·005와 AC-DIX-004·005가 뒤집힌다.

테이블 열: Name, Date(`YYYY-MM-DD`), Open, High, Low, Close, Volume, 기본키 (Name, Date). 새 테이블이라 열 추가 마이그레이션은 필요 없고 `CREATE TABLE IF NOT EXISTS`로 멱등 처리한다. SMA5 선례(ALTER 가드 루프 `daily.py:89-95`)는 M4의 `RS_Line_KOSDAQ` 추가에만 적용한다.

## D. 변경 파일 (Tier L 근거: REQ 22건 — Tier M 상한 16 초과 — 과 마일스톤 4개. 변경 파일 13개는 Tier L 지침(15개 초과)에 못 미치므로 파일 수는 근거가 아니다)

| 구분 | 경로 | 마일스톤 | 내용 |
| --- | --- | --- | --- |
| 수정 | `my_chart/db/daily.py` | M1, M4 | 지수 테이블 생성·저장, KOSDAQ 수집, `RS_Line_KOSDAQ` 열(M4) |
| **신규** | `my_chart/analysis/market_regime.py` | M2, M3 | 분산일·팔로스루·조정 구간(지수), 종목 RS 변화·도달 순서(함수 계약) — 순수 함수 + 지수 시계열 읽기 함수 1개 |
| 수정 | `backend/services/market_service.py` | M2 | 시장 개요에 `regime` 추가(실패 격리) |
| 수정 | `backend/schemas/market.py` | M2 | `regime` 스키마 |
| 수정 | `frontend/src/types/market.ts` | M2 | 타입 |
| 수정 | `frontend/src/components/MarketOverview/MarketPhaseCard.tsx` | M2 | 표시(Q3 권고 기준) |
| 수정 | `frontend/src/components/MarketOverview/MarketOverview.tsx` | M2 | 속성 전달 |
| **신규** | `tests/test_index_prices.py` | M1, M4 | 적재·멱등·실패·오염 방지·`RS_Line_KOSDAQ`·`RS_Line` 불변(심볼 구분 가짜 사용) |
| **신규** | `tests/test_market_regime.py` | M2, M3 | 계산 정의 고정 |
| **신규** | `tests/test_market_regime_api.py` | M2 | 응답 가산성(`backend/tests/`가 아니라 `tests/` — `hermetic_db_paths` 적용 범위, `acceptance.md` 공통 규칙) |
| **신규** | `frontend/src/components/MarketOverview/__tests__/MarketPhaseCardRegime.test.tsx` | M2 | 표시·부재 |
| 수정 | `tests/test_daily.py` | M4 | 열 수 단언 32→33 한 줄(허용되는 기존 테스트 변경의 전부) |
| 수정(sync) | `CHANGELOG.md` | sync | 변경 기록 |

`tests/test_rs_line.py`는 수정하지 않는다(1회차 감사 D8 반영). 기존 테스트를 고치거나 지우지 않는 것은 `acceptance.md` AC-DIX-022 (3)이 명령으로 확인한다. SPEC 디렉터리 문서(`spec.md`, `plan.md`, `acceptance.md`, `design.md`, `research.md`, `progress.md`)는 위 표의 변경 파일 13개에 세지 않는다.

Q1=A이면 M4 관련 항목(`tests/test_daily.py` 수정, `daily.py`의 M4 부분, `tests/test_index_prices.py`의 M4 시험)과 REQ-DIX-019~022, AC-DIX-018~020이 빠지고, 그 뒤 AC-DIX-021·022는 AC-DIX-018·019로 번호가 당겨진다. Q3 답이 ContextBar면 `MarketPhaseCard.tsx`가 `ContextBar.tsx`로 바뀐다. Q4 답이 B(후속 SPEC으로 이동)이면 REQ-DIX-017·018과 AC-DIX-016·017이 빠지고 이후 번호가 당겨진다. 이때 `market_regime.py`의 종목 단위 함수와 `tests/test_market_regime.py`의 해당 시험도 빠진다. Q1=A와 겹칠 때의 개수와 Tier 재판단은 §B Q4에 있다.

## E. 영향 분석 (기존 적재·테스트)

적재 흐름: `db_service.py`의 `_run_update` 3단계 `price_daily_db(...)`(진행률 40~75)가 유일한 진입점이다. 4단계 `rebuild_stock_meta`는 `stock_prices` 최신일 행을 읽는다.

| 영역 | 영향 | 근거 |
| --- | --- | --- |
| DB 스키마 | (b): `stock_prices` 변화 없음, 새 테이블 1개. M4: 열 1개 추가(33번째) | `daily.py:59-96` |
| 행 수 | `stock_prices` 변화 0. `index_prices`는 2지수 × 거래일. 사전 검증에서 13개월이 266행이므로 730일 창이면 지수당 약 490행 안팎으로 추정(추정, 미측정) | `research.md` §1 |
| 일봉 작업 시간 | HTTP 호출이 KOSDAQ 1회 늘어난다. 종목 약 2,500개 수집이 지배적이라 영향은 작을 것으로 보지만 **측정하지 않았다** | 미확인 |
| 시장 개요 요청 시간 | `regime`은 `index_prices`의 두 지수 × 최대 약 490행만 읽는 순수 계산이라 추가 지연은 작을 것으로 **추정**(미측정). 종목 일봉은 읽지 않는다(`spec.md` §2.4). 종목 단위 계산을 요청 경로에 넣으면 약 64만 행(2,538종목 × 최대 252행, 추정)을 요청마다 읽게 된다. 회귀는 기존 500ms 응답 시간 시험(`tests/test_market_api.py:200`)이 계속 통과하는지로만 본다 | `design.md` §5 |
| `meta_service` | 순회 기준이 등록부 종목이라 지수 행이 `stock_prices`에 없으므로 영향 없음(M4 열 추가도 SELECT 열 목록에 없으면 무영향) | `meta_service.py:201,305` |
| 깨질 수 있는 테스트 | `tests/test_daily.py::TestDailyCols::test_daily_cols_has_32_elements`(M4, 의도된 변경, `test_daily.py:25-29`). **`tests/test_rs_line.py`의 `price_naver` 가짜는 확인했다**: L169, L189, L209, L244의 가짜는 `lambda *a, **kw: stock_df`라 KOSPI·KOSDAQ 심볼에도 종목 프레임을 돌려주고 예외를 던지지 않는다. 그러나 이 시험들은 `_fetch_daily_stock`을 직접 부를 뿐 적재 함수(`price_daily_db`)를 거치지 않아 지수 수집(M1)의 영향을 받지 않는다. M4가 `_fetch_daily_stock`에 코스닥 종가 인자를 더해도 그 인자가 선택이면 기존 호출(`kospi_close=…`만 넘김)이 그대로 통한다 | `test_rs_line.py:169,189,209,244`, `daily.py:122-125` |
| 새 시험의 가짜 | 적재 함수를 도는 새 시험(AC-DIX-001~006, 018, 019)은 **심볼 구분 가짜**가 필요하다. 심볼 비구분 가짜를 쓰면 종목 행이 지수 행으로 저장되고 `RS_Line_KOSDAQ`이 1.0이 된다. 1회차 감사가 확인한 사실이며 `acceptance.md` 공통 규칙에 명시했다. (구 plan의 "실패해도 try/except로 흡수되는지 run 첫 단계에서 실측" 열린 질문은 닫혔다) | 위 행 |
| 영향 없는 테스트 | `tests/test_db_service.py:177,201`은 `price_daily_db`를 통째로 패치한다. 행 수·Name 집계 테스트(`test_aggregation_fixture.py:246-274`)는 프로즌 DB를 읽으므로 적재 변경과 무관(후자는 미재확인) | 직접 읽음 |

## F. 마일스톤 (되돌리기 어려운 순)

1. **M1 지수 수집·저장** — 테이블 스키마와 저장 규칙. 이후 모든 것의 데이터 계약이라 가장 먼저 고정한다. 종료 조건: AC-DIX-001~006.
2. **M2 시장 국면 판단** — 계산 정의(Q2), 응답 추가 필드(`regime`), 화면(Q3). 사용자 가시 흐름. 종료 조건: AC-DIX-007~014.
3. **M3 조정 구간 지표** — 낙폭·조정 중 판정(지수), 종목 RS 변화·도달 순서(함수 계약, Q4 답이 B이면 종목 쪽은 이 SPEC에서 빠진다). 순수 계산. 종료 조건: AC-DIX-015~017.
4. **M4 코스닥 기준 RS_Line(선택)** — Q1 답에 따라 포함 여부 결정. 열 순서 정합(@MX:WARN)을 건드리므로 마지막에 둔다. 종료 조건: AC-DIX-018~020.
5. 공통 종료: AC-DIX-021(범위 점검, 변경 허용 목록)과 AC-DIX-022(기존 테스트·프론트 회귀 없음).

## G. 되돌리기 (롤백)

- 코드: 병합 커밋을 `git revert -m 1 <merge-sha>`로 되돌린다.
- 지수 테이블: 다른 코드가 참조하지 않으므로 `DROP TABLE IF EXISTS index_prices`로 안전하게 지울 수 있다. 되돌린 코드는 이 테이블을 읽지 않는다.
- `RS_Line_KOSDAQ` 열(M4): 되돌린 코드는 이 열에 값을 쓰지 않고 `INSERT`도 열 이름 기반이라 남아 있어도 해가 없다. 열 삭제는 SQLite 버전(3.35 이상 필요, 현재 버전 미확인)에 달려 있으므로 남겨두기를 권한다.
- 행: `index_prices` 행 삭제는 `DELETE FROM index_prices`로 충분하다.
- **권고(자동 수행 아님)**: run 단계에서 운영 DB에 적재하기 **전에** 운영 일봉 DB 파일(`my_chart/config.py:44`, `backend/deps.py:10`의 경로)을 복사해 백업한다. 이 SPEC은 지금 백업을 수행하지 않는다.

## H. 다른 카드와 겹침

카드 t34(`WT-value-leaders`, 거래대금) 작업 트리는 이 문서를 쓴 시점에 변경이 없었고(`git status` 깨끗, SPEC 디렉터리 없음) 파일 목록은 알 수 없다. 아래는 카드 문구와 코드 위치에서 **추정한** 겹침 후보다.

| 파일 | t35 | t34 후보 | 위험 |
| --- | --- | --- | --- |
| `my_chart/db/daily.py` | 수정(M1, M4) | 보고서가 daily.py를 S3·S7 소관으로 적음(`swing-scan-feedback-2026-12-01.md:160`). 거래대금 열을 더하면 겹칠 수 있음 | `_DAILY_COLS`·`_ensure_daily_table` 편집이 충돌 지점. M4는 t34 병합 뒤로 미루기를 권고 |
| `backend/services/market_service.py` | 수정 | 전환 알림 결함 수정(`market_service.py:165` `detect_sector_transitions` 호출부) | 같은 함수 `get_market_overview` 안. 병합 시 수동 해결 가능성 |
| `backend/schemas/market.py` | 수정 | 전환 알림 스키마 변경 시 | 낮음~중간 |
| `my_chart/analysis/sector_advanced.py` | 수정 안 함 | 수정 가능 | 없음 |
| `frontend/src/components/ChartGrid/ChartCell.tsx` | 수정 안 함 | 수정 가능 | 없음 |

## I. @MX 태그 계획 (주석은 `code_comments: ko`)

- `@MX:ANCHOR`(+`@MX:REASON`): 지수 시계열을 읽는 공용 함수. 시장 판단·조정 구간이 모두 쓰므로 fan_in 3 이상이 예상된다.
- `@MX:WARN`(+`@MX:REASON`): `daily.py` 열 순서 3곳 정합 주석을 M4에서 갱신. 새 열을 맨 끝에 두는 규칙을 적는다.
- `@MX:NOTE`: `market_regime.py` 기준값 상수(분산일 하락률 등)와 "거래량 단위 미확인, 일 대비 비교만 사용" 문구.
- `@MX:TODO`: 없음(run에서 남기면 GREEN 단계에서 제거).

## J. 위험

| 위험 | 대응 |
| --- | --- |
| 지수 거래량 단위가 바뀌는 날이 있으면 분산일 비교가 틀린다 | 비교는 인접일 값끼리라 단위가 일정하면 무관. 단위 변경 여부는 미확인(`research.md` §4) |
| 미래 날짜·휴장일에 API가 빈 응답 | 행이 없으면 저장하지 않고, 기존 실패 경로와 같은 경고로 처리 |
| 새 적재 시험이 심볼 비구분 가짜를 쓰면 거짓 통과 | `acceptance.md` 공통 규칙으로 심볼 구분 가짜를 요구, AC-DIX-018이 분모 오구현을 잡는다 |
| 종목별 계산(REQ-DIX-017·018)이 이 SPEC 안에서 소비자가 없다 | 의도된 함수 계약(`spec.md` §2.4). 후속 SPEC이 소비하기 전까지는 단위 시험만 있는 코드다. 소비를 원하지 않으면 두 REQ를 후속 SPEC으로 옮겨 REQ를 줄일 수 있다. 이 선택은 사용자가 답할 수 있도록 §B Q4(선택)로 올렸다 |
| 프론트 의존성이 이 작업 트리에 없어 프론트 시험을 plan 시점에 실행하지 못했다 | run 첫 단계에서 `npm --prefix frontend install` 후 AC-DIX-022 (2)를 기준선으로 한 번 실행한다 |
| Q2 기준값이 사용자 선호와 다름 | 상수 한 곳 + AC 리터럴 |

## K. 교차 참조

`SPEC-MARKET-BREADTH-001`(시장 개요 기존 구조), `SPEC-RS-LINE-001`(일봉 RS_Line 도입), `SPEC-SMA5-FILTER-001`(열 추가 선례와 열 순서 정합 위험), `SPEC-SECTOR-GRID-001`. 배경 보고서: `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/reports/swing-scan-feedback-2026-12-01.md`(S3 결정 항목 `:139`).
