# SPEC-VALUE-LEADERS-001 구현 계획

> 이 문서는 계획이다. **run(구현) 단계는 이 SPEC 작성 범위 밖이며, 코드는 변경하지 않았다.** 구현은 plan-audit, "결정이 필요한 질문"(§G) 해소, Implementation Kickoff Approval 이후 `/moai run SPEC-VALUE-LEADERS-001`에서 수행한다.
>
> Tier L(0.2.0부터, 현재 0.2.1). 코드·DB 조사 근거와 측정 명령 원문은 `research.md`, 계산 흐름·응답 필드 배치·전환 알림 기준 설계는 `design.md`에 있다. 이 문서는 순서·파일·위험·결정만 다룬다.

## §A. 맥락

### A.1 조사 요약 (근거는 research.md)

- **결함**: `detect_sector_transitions`의 거래대금 조건은 1029행 `prev_tv_by_name = current_tv_by_name` 때문에 어떤 입력에서도 신호를 내지 않는다(코드 판독, research.md §1.2). 실행 확인은 run 단계 재현 테스트(AC-VLD-014)가 맡는다.
- **원천 불일치**: 전환 알림은 주봉 `Close * Volume`(원)을, 섹터 표는 일봉 `VolumeWon`(억원)을 쓴다(research.md §1.3).
- **소속 불일치**: 섹터 표와 종목 표는 레지스트리 대분류를 쓴다. 그러나 섹터 표만 유효 유니버스로 거른다(research.md §1.4). 이 차이 때문에 화면 유니버스 U(m)을 spec.md §1.4에 정의했다.
- **API 표면**: 종목 표 API는 `market`만 받는다(research.md §1.5).
- **프론트 테스트 명령**: `npm --prefix frontend run test -- <필터>` 형식을 쓴다. `--root frontend`를 덧붙이면 안 된다(research.md §1.6).
- **작업 환경**: `.venv`와 `frontend/node_modules`가 없다. 따라서 이번 plan 단계에서는 테스트를 실행하지 않았다.

### A.2 기준일 t의 결정 규칙

섹터 표·종목 표는 주봉 격자 기준일(as_of)을 쓴다. 이 SPEC의 일봉 창은 거래일 달력에서 as_of 이하인 가장 최근 거래일을 t로 쓴다(spec.md §1.4). 주봉 기준일이 미완성 주여도 일봉 t는 실제 거래일이므로 창 정의가 흔들리지 않는다.

## §B. 방법론과 수정 예정 파일

### B.1 개발 방법론

`.moai/config/sections/quality.yaml`의 `development_mode: "tdd"`(관측), `test_coverage_target: 85`. 사이클은 RED-GREEN-REFACTOR, cycle_type=tdd. 결함 수정(M3)은 재현 테스트를 먼저 작성한다. 현재 코드에서 **의도한 이유로** 실패함을 관측한 뒤 고친다(Reproduction-First, acceptance.md AC-VLD-014).

### B.2 수정 예정 파일

| 구분 | 경로 | 한 줄 목적 | 마일스톤 |
| --- | --- | --- | --- |
| 신규 | `my_chart/analysis/trading_value_metrics.py` | 거래일 달력 창, 종목별 `avg5`·`avg60`·`r5`·상승/하락 대금비, 그룹별 비중·대장·쏠림·동반 상승·배수·액션, 섹터 비중 주간 변화 계산 (순수 계산 층 + 일봉 DB 조회 1곳) | M4 |
| 수정 | `my_chart/analysis/sector_metrics.py` | U(m) 산출(레지스트리 매핑 + 유효 유니버스 + 기준일 스냅숏 + 시장 필터)을 종목 표 경로와 전환 알림이 부를 수 있게 공개 함수로 노출. 기존 집계 결과는 불변 | M4 |
| 수정 | `my_chart/analysis/sector_advanced.py` | `detect_sector_transitions` 조건 4를 D-13 결정대로 재구성(권장안 A: 일봉 `VolumeWon` 주 창 일평균, 직전 4주 평균 기준, 섹터 표 소속). 예외는 경고 로그로 남기고 건너뜀. `compute_sector_bubble` docstring의 소비처 문구 갱신(D-10 A) | M3 |
| 수정 | `backend/schemas/sector.py` | `SectorRankItem`에 그룹 지표(`{value, reason}`) 필드 추가 | M5 |
| 수정 | `backend/schemas/envelope.py` | 응답 메타에 적용 기준값·창 길이(`tv_thresholds`, `tv_windows`) 추가 (기존 필드 불변) | M5 |
| 수정 | `backend/services/sector_ranking_service.py` | 섹터 표 응답에 그룹 지표 배선 | M5 |
| 수정 | `backend/schemas/stage.py` | `Stage2Candidate`에 종목 지표 필드 추가 | M5 |
| 수정 | `backend/services/stage_service.py` | 종목 표 응답에 종목 지표와, 섹터 표와 같은 U(m) 기준 그룹 내 비중·순위·대장 배선(design.md §2 방안 1) | M5 |
| 수정 | `backend/schemas/screen.py` | `ScreenRequest`에 5일 평균 거래대금 하한(억원, 선택, 음수 거부) 추가 | M5 |
| 수정 | `backend/services/screen_service.py` | 하한이 있을 때만 W(t,5) 평균 조건 적용, 없으면 기존 SQL 그대로 | M5 |
| 수정 | `frontend/src/types/market.ts` | `SectorRankItem` 타입 확장 | M6 |
| 수정 | `frontend/src/types/stage.ts` | `Stage2Candidate` 타입 확장 | M6 |
| 수정 | `frontend/src/types/filter.ts` | `ScreenRequest`·`DEFAULT_SCREEN_REQUEST`에 하한 필드 추가 | M6 |
| 수정 | `frontend/src/presets/utils.ts` | `isEqualScreenRequest`에 하한 필드 비교 추가(REQ-VLD-013) | M6 |
| 수정 | `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | 그룹 액션·쏠림·대금비중 변화 열 (D-8) | M6 |
| 수정 | `frontend/src/components/StockExplorer/StockTable.tsx` | 5일 대금·거래대금비중(대장 표시)·상승/하락 대금비 열 (D-8) | M6 |
| 수정 | `frontend/src/components/StockExplorer/stockTableColumns.ts` | 새 열의 접기 순서 등록 | M6 |
| 신규 | `frontend/src/components/FilterBar/LiquidityFilter.tsx` | 5일 평균 거래대금 하한 입력 | M6 |
| 수정 | `frontend/src/components/FilterBar/FilterBar.tsx` | `LiquidityFilter` 배치 | M6 |
| 신규 | `tests/test_trading_value_metrics.py` | AC-VLD-001~010 단위 테스트 (픽스처 F1, 임시 일봉 DB) | M4 |
| 신규 | `tests/test_sector_transition_tv_baseline.py` | AC-VLD-014·015 재현·회귀 테스트 (픽스처 F2, 현재 코드에서 실패해야 함) | M3 |
| 신규 | `backend/tests/test_value_leaders_api.py` | AC-VLD-004d·011·012·013·016 응답 계약 테스트, 기준선 비교(`VLD_BASELINE_DIR` 미설정 시 이유와 함께 건너뜀). 기준선을 쓰지 않는다 | M5 |
| 신규 | `scripts/spec_checks/capture_value_leaders_baseline.py` | AC-VLD-013 기준선 캡처 전용 스크립트. 경로 고정·운영 경로 차단·HTTP 200 단언, 기존 디렉터리 덮어쓰기 거부 | 사전 단계 |
| 수정 | `frontend/src/presets/__tests__/filter-presets.test.ts` | AC-VLD-011d 프리셋 동등성 테스트 추가 | M6 |
| 신규 | `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTableTv.test.tsx` | 섹터 표 새 열 표시·"—" 툴팁 | M6 |
| 신규 | `frontend/src/components/StockExplorer/__tests__/StockTableTv.test.tsx` | 종목 표 새 열·대장 표시·접기 | M6 |
| 신규 | `frontend/src/components/FilterBar/__tests__/LiquidityFilter.test.tsx` | 하한 입력 → 요청 필드 | M6 |
| sync | `CHANGELOG.md` | sync 단계에서 manager-docs가 작성 | sync |

코드 파일 19개(신규 2), 테스트 파일 7개(신규 6, 수정 1), 기준선 캡처 스크립트 1개(신규), sync 문서 1개로 모두 28개다. Tier L 안내(15개 초과)에 해당하므로 0.2.0에서 Tier L로 올렸다(감사 D8). 요구사항 16개·수용 기준 16개는 Tier L 상한(25/25) 안이다.

`sector_metrics.py` 수정은 0.1.0 계획에 없었다. 종목 표 대장 표시를 섹터 표와 일치시키는 요구(REQ-VLD-005)에서 새로 생겼다. run 단계에서 기존 비공개 함수를 그대로 불러 해결할 수 있으면 이 파일은 고치지 않아도 된다. 허용 목록에 있다는 사실이 수정 의무를 뜻하지는 않는다.

D-2가 "`sector_minor`도 이번 SPEC"으로 결정되면 `backend/services/sector_detail_service.py`, `frontend/src/components/SectorAnalysis/SectorDetailPanel.tsx`와 테스트 1개가 더해진다. 이때 `SubSectorItem`(`backend/schemas/sector.py`)도 확장한다.

### B.3 응답 필드

필드 배치와 제안 이름은 design.md §3에 있다. 이름은 D-7, 화면 위치는 D-8에서 확정한다.

## §C. 마일스톤 (우선순위 순, 시간 추정 없음)

아래 번호는 **검토 순서**다. 바뀔 가능성이 큰 결정(지표 정의·기준값·전환 알림 기준, 이름·화면 배치)을 앞에, 기계적 배선을 뒤에 두었다. 실제 실행 순서는 §C.1에 따로 적었다.

- **M1 (Priority High) — 지표 정의와 기준값 확정**: θ 값, 거래정지일 처리, 결측 표시, 60일 창 겹침, Nud, I10 창, 전환 알림 기준(D-1, D-3, D-4, D-5, D-6, D-11, D-13). 결정은 run 진입 전에 오케스트레이터가 사용자에게 받는다. 바뀌면 spec.md §1.5 표, REQ-VLD-014·015, acceptance.md 기대값만 고친다.
- **M2 (Priority High) — 이름·화면 배치·필터 기본값 확정**: D-2, D-7, D-8, D-9, D-10, D-12. 사용자에게 보이는 결정이라 변경 가능성이 크다.
- **M3 (Priority High) — 전환 알림 결함 수정 (REQ-VLD-014·015)**: 다른 마일스톤과 독립이다. 재현 테스트를 먼저 쓴다.
- **M4 (Priority High) — 계산 엔진과 화면 유니버스 (REQ-VLD-001~011)**: 새 모듈, U(m) 노출, 단위 테스트. 일봉 DB 조회는 W(t,60)·W(t,Nud)·W(t5,5)를 덮는 한 번의 날짜 범위 조회로 묶는다.
- **M5 (Priority Medium) — API 배선 (REQ-VLD-012·013·016 백엔드)**: 섹터 표, 종목 표, 스크린 요청. 기존 필드 값 불변을 스냅숏 비교로 확인한다. **여기까지가 중간 병합 가능 지점**이다(화면 변화 없이 API만 늘어남).
- **M6 (Priority Medium) — 화면 표시, 하한 필터, 프리셋 동등성 (REQ-VLD-016 프론트, REQ-VLD-013 UI)**.
- **M7 (Priority Low) — 회귀·범위 점검**: 전체 테스트, 타입, 린트 기준선 대비, 범위 점검(acceptance.md §5).

### C.1 실행 순서 (TDD)

0. **사전 단계 (환경·기준선)**:
   - 가상환경과 프론트 의존성을 준비한다(이 워크트리에 없음).
   - 기준 SHA(`git rev-parse HEAD`)를 기록한다.
   - 변경 전 기준선을 `progress.md` §E.2에 원문으로 남긴다. 대상 명령은 `pytest tests -q`, `pytest backend/tests -q`, `npm --prefix frontend run test`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`이며, 종료 코드와 통과/실패 수를 적는다.
   - `npm --prefix frontend run test` 출력 첫 줄의 작업 디렉터리와 수집된 테스트 파일 수도 기록한다. `frontend/` 밖 테스트가 수집되지 않았는지 확인하는 근거다.
   - 기준선 캡처 스크립트 `scripts/spec_checks/capture_value_leaders_baseline.py`를 run 단계의 첫 파일로 작성한다. 다른 운영 파일을 고치기 전에, `git status --short`의 운영 코드 변경이 0줄인 상태에서 한 번 실행한다.
     - 명령: `.venv/bin/python scripts/spec_checks/capture_value_leaders_baseline.py --out .moai/state/verify/<session>/value-leaders-baseline`
     - 경로 고정 목록, 운영 경로 차단 단언, HTTP 200 단언, 덮어쓰기 거부는 acceptance.md AC-VLD-013을 따른다.
     - 비교 테스트(`backend/tests/test_value_leaders_api.py`)와 파일이 분리되어 있으므로, 변경 후 pytest 실행이 기준선을 다시 쓰지 않는다.
1. **M3 RED → GREEN**:
   - `tests/test_sector_transition_tv_baseline.py`를 작성한다.
   - 현재 코드에서 두 출력을 §E.2에 원문으로 남긴다. 하나는 안내 테스트(`test_fixture_reaches_tv_block`) 통과, 다른 하나는 재현 테스트가 "섹터는 목록에 있으나 거래대금 신호가 없음"으로 실패한 출력이다.
   - 수정한 뒤 통과를 확인한다. 기존 `tests/test_sector_transitions_rank_alignment.py`도 계속 통과해야 한다.
2. **M4 RED → GREEN → REFACTOR**: 손 계산 픽스처 F1(acceptance.md §1)로 AC-VLD-001~010을 먼저 실패시킨 뒤 구현한다.
3. **M5**: 응답 계약 테스트 RED → 배선 → 기존 필드 스냅숏 동일성과 섹터 표·종목 표 대장 일치(AC-VLD-004d)를 확인한다.
4. **M6**: 컴포넌트 테스트와 프리셋 동등성 테스트 RED → 표시 구현. 열 접기 순서를 갱신한다.
5. **M7**: 전체 검증과 범위 점검.

### C.2 검증 명령 (run 단계에서 실행)

```
.venv/bin/pytest tests/test_trading_value_metrics.py tests/test_sector_transition_tv_baseline.py -q
.venv/bin/pytest tests/test_sector_transitions_rank_alignment.py -q
.venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs
VLD_BASELINE_DIR=.moai/state/verify/<session>/value-leaders-baseline .venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs -k "existing_fields_unchanged or filter_off"
.venv/bin/pytest tests -q
.venv/bin/pytest backend/tests -q
npm --prefix frontend run test
npm --prefix frontend run test -- SectorRankingTableTv StockTableTv LiquidityFilter filter-presets
npm --prefix frontend run typecheck
npm --prefix frontend run lint
```

- `.venv/bin/pytest`는 프로젝트 관례 경로다. 가상환경 위치가 다르면 사전 단계에서 정한 경로로 바꿔 §E.2에 기록한다.
- 프론트 테스트는 `npm --prefix frontend run test`로 실행한다. 이 스크립트는 `frontend/`에서 `vitest run`을 실행한다(research.md §1.6).
  - `--root frontend`를 덧붙이면 `frontend/frontend`를 가리키므로 쓰지 않는다.
  - 저장소 루트에서 vitest를 직접 돌리면 `.claude/worktrees`의 테스트까지 수집된다. 가짜 실패가 난 전례가 있으므로 루트에서 직접 실행하지 않는다.
- 테스트는 운영 DB를 열지 않는다. 임시 DB 픽스처와 동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/`만 쓴다. API 테스트의 경로 고정 목록과 `sqlite3.connect` 감싸기 단언은 acceptance.md AC-VLD-013에 있다.
- 기준선 비교 테스트는 `VLD_BASELINE_DIR`이 없으면 이유와 함께 건너뛴다. 그래서 기본 실행(`pytest backend/tests -q`)에서는 실패하지 않는다. 비교의 증거는 환경 변수를 넣은 두 번째 명령뿐이며, 그 출력의 건너뛴 수가 0이어야 한다.

## §D. 위험과 대응

| ID | 위험 | 대응 |
| --- | --- | --- |
| R1 | **응답 지연**: 섹터 표 요청마다 2,537종목 × 60거래일(+Nud) 조회가 늘어난다. 종목 표는 U(m) 산출도 더한다 | 날짜 범위 조회 1회로 묶고 요청 안에서 한 번만 계산한다. 변경 전후 응답 시간을 같은 픽스처로 측정해 §E.2에 남긴다. 날짜 범위 조회에 쓸 색인이 있다(research.md §2 #20) |
| R2 | **섹터 표와 종목 표의 종목 집합 차이**: 종목 표는 유효 유니버스로 거르지 않는다 | 그룹 지표는 U(m) 하나로 계산하고 두 응답이 같은 결과를 쓴다(spec.md A4-1, design.md §2). U(m) 밖 종목은 `not_in_group_universe`로 표시한다. AC-VLD-004d로 일치를 확인한다 |
| R3 | **알림 개수 변화**: 결함을 고치면 조건 4가 처음으로 성립해, 시장 개요의 강세·약세 전환 목록이 늘거나 바뀐다 | 의도된 동작 변화다. 변화 폭은 D-13 선택에 따라 다르다. CHANGELOG에 "거래대금 조건이 실제로 판정되기 시작함"을 적는다. 기존 정렬·최대 5개 규칙은 그대로다 |
| R4 | **강세장에서 동반 상승 비율 포화**: 12-01 기준 2,537 중 1,444(57%)가 5일 +5% 이상이다. θb가 50%면 대부분 그룹이 동반 상승 조건을 넘는다 | 그룹 액션은 배수 조건(θx)과 함께 판정한다. θb·θx는 D-1에서 확정하며, 화면은 플래그만이 아니라 비율·배수 값을 함께 보여 준다 |
| R5 | **대분류 수준에서 쏠림 경고가 거의 안 나옴**: `stock_meta` 기준 미리보기로 29개 중 0개다 | D-2에서 하위 업종 수준 도입 시점을 정한다. 값(1위 비중)은 항상 보이므로 경고가 없어도 정보는 남는다 |
| R6 | **거래정지 집중 구간**: 2026-04~05월에는 하루 약 159개 종목이 거래정지 봉이다. 그 구간을 60일 창이 덮으면 해당 종목 `avg60`이 낮아져 배수가 커진다 | 거래정지일을 0으로 넣는 규칙(D-3)의 의도된 결과다. 현재 t(12-01)의 60일 창(09-03~)은 그 구간을 덮지 않는다. 5일 창 전부 거래정지인 종목은 동반 상승 판정에서 빠진다(REQ-VLD-007) |
| R7 | **종목 표 폭**: 열 3개를 더하면 좁은 화면에서 기존 열이 밀린다 | 새 열을 접기 순서(`COLLAPSE_ORDER`) 앞쪽에 둔다. 불변 열(`INVARIANT_COLUMN_KEYS`)은 바꾸지 않는다 |
| R8 | **테스트가 운영 자원을 건드림**: 과거 lifespan 테스트가 실제 하네스를 덮어쓴 사고가 있었다 | API 테스트는 `TestClient(app)`를 `with` 없이 만들어 lifespan을 돌리지 않는다(기존 관용, research.md §1.5). 모든 DB 경로를 동결 픽스처로 패치한다 |
| R9 | **기준일 엇갈림**: 주봉 as_of와 일봉 최신일이 다를 수 있다 | §A.2 규칙(as_of 이하 최근 거래일)을 따른다. 응답 메타에 실제 쓴 t를 남긴다(`tv_windows` 안) |
| R10 | **전환 알림 소속과 거래대금 소속 차이**: 순위는 섹터 표 소속을, 거래대금은 지금 주봉 `stock_meta` 소속을 쓴다 | D-13 권장안 A는 순위와 같은 소속을 쓴다(REQ-VLD-014). 소속 차이를 드러내는 픽스처 변형으로 확인한다(AC-VLD-014d). D-13에서 D안을 고르면 이 위험은 남는다 |
| R11 | **예외 삼킴**: 전환 알림은 순위·RRG·거래대금 예외를 기록 없이 삼킨다 | 거래대금 경로만 경고 로그로 바꾼다(REQ-VLD-015). 재현 테스트는 안내 테스트로 거래대금 경로까지 예외 없이 도달함을 먼저 보인다(AC-VLD-014) |

## §E. 다른 카드와 겹칠 수 있는 파일

| 경로 | 이 SPEC | 카드 t35 (일봉 지수 저장) 등 | 판단 |
| --- | --- | --- | --- |
| `my_chart/db/daily.py` | 수정 안 함 (가정 A2) | t35가 수정할 가능성이 높음 | 겹치지 않게 설계함 |
| `tests/conftest.py` (일봉 `stock_prices` 스키마 픽스처, 168행 부근) | 수정 안 함 (로컬 픽스처 사용) | t35가 일봉 스키마를 바꾸면 수정 가능 | 겹치지 않게 설계함 |
| `tests/test_daily.py` | 수정 안 함 | t35 가능 | 겹치지 않음 |
| `frontend/src/types/market.ts` | `SectorRankItem` 확장 | t35가 시장 개요에 지수를 추가하면 같은 파일의 다른 타입을 고칠 수 있음 | **겹침 후보** — 같은 파일 다른 블록. 병합 시 충돌 확인 |
| `backend/services/market_service.py`, `backend/schemas/market.py` | 수정 계획 없음(전환 알림 호출 서명 불변) | t35가 시장 개요에 일봉 지수를 넣으면 수정 가능 | 이 SPEC이 수정하게 되면 겹침. 수정이 필요해지면 run 단계에서 차단 보고 |
| `my_chart/analysis/sector_advanced.py` | 수정 (전환 알림) | 보고서상 S4(F08)도 이 파일 | t35와는 무관. S4와 같은 차수에 넣지 않는다 |
| `my_chart/analysis/sector_metrics.py` | 필요 시 U(m) 공개 함수 추가 | 보고서상 다른 묶음의 섹터 집계 변경 가능 | 추가 전용으로 기존 함수 본문은 건드리지 않는다 |
| `CHANGELOG.md` | sync에서 추가 | 모든 카드의 sync가 추가 | 일상적 병합 충돌 후보 |

`git diff --stat` 같은 실제 겹침 측정은 하지 않았다. t35 브랜치가 없기 때문이다. 위 표의 t35 쪽 칸은 두 가지에 근거한 추정이다. 하나는 카드 설명("일봉 지수 저장")이고, 다른 하나는 보고서 §3 "파일 겹침과 의존"(`my_chart/db/daily.py`: S3, S7)이다.

## §F. SPEC 분할안

이 SPEC은 파일 28개로 Tier L이다. 요구사항·수용 기준 수는 Tier M 상한 안이지만 파일 수가 Tier를 정한다. 두 가지 길이 있다.

- **안 1 (권장): 단일 Tier L SPEC 유지, M5 뒤 중간 병합 가능**.
  - 계산 엔진·결함 수정·API는 M3~M5, 화면은 M6이다.
  - M5까지만 병합해도 기존 화면은 그대로이므로 안전한 중간 지점이 생긴다.
  - 정의·기준값 결정(D-1 등)은 백엔드와 화면에 동시에 걸린다. 그래서 한 SPEC에서 한 번에 확정하는 편이 일관성이 좋다.
  - plan-auditor 통과 기준은 Tier L의 0.85다.
- **안 2: 둘로 나눔 — 각각 Tier M**.
  - `SPEC-VALUE-LEADERS-001` (이 문서를 축소)
    - 범위: 계산 엔진, U(m), 전환 알림 결함, API 필드, 스크린 하한 요청 필드
    - 요구사항: REQ-VLD-001~015와 REQ-VLD-016의 응답 부분
    - 파일 약 15개(코드 11, 테스트 3, CHANGELOG)이며 M3~M5다.
  - `SPEC-VALUE-LEADERS-002` (신규)
    - 범위: 섹터 표·종목 표 열, 하한 입력 UI, 프리셋 동등성
    - D-2에 따라 하위 업종 수준 그룹 지표(섹터 상세 패널의 하위 업종 목록)도 이 SPEC에 들어간다.
    - 파일 약 12개이며 M6과 하위 업종 작업이다.
  - 두 SPEC 모두 Tier M으로 돌아가며, 이 문서와 acceptance.md를 축소 개정해야 한다.
- 어느 안이든, D-2가 "이번 SPEC"으로 정하지 않으면 하위 업종 수준은 후속 SPEC(`SPEC-VALUE-LEADERS-002` 또는 별도 번호)으로 간다.

## §G. 결정이 필요한 질문

run 진입 전에 오케스트레이터가 사용자에게 묻는다. 각 항목의 첫 번째 안이 권장안이다. 답이 정해지면 spec.md §1.5·§1.4·§3과 acceptance.md 기대값을 고친다.

### D-1 기준값과 대장 자격 [NEEDS CLARIFICATION: 그룹 액션·쏠림·유동성 기준값과 대장 자격 조건]

잠정치: θr5 = +5%, θb = 50%, θx = 1.3배, θc = 80%, L = 50억(50.0).
- (A, 권장) 잠정치를 그대로 확정한다. "대장" 표시는 1위이면서 `avg5 ≥ L`인 종목에만 붙인다(REQ-VLD-005 현재 문안). 보고서가 대장과 유동성 하한을 한 줄에 묶었기 때문이다.
- (B) 잠정치를 그대로 확정하되 대장 자격에 L을 적용하지 않는다(1위면 무조건 대장).
- (C) 값을 바꾼다(예: θc 70%, θb 60%). 사용자 지정 값으로 spec.md §1.5를 고친다.
- 참고: 12-01 기준 5일 +5% 종목이 57%라 θb 50%는 강세장에서 쉽게 넘는다(위험 R4).

### D-2 그룹 수준 [NEEDS CLARIFICATION: "그룹"이 레지스트리 대분류인가 하위 업종인가]

- (A, 권장) 이번 SPEC은 레지스트리 대분류(섹터 표·종목 표 소속)만 다룬다. 하위 업종은 바로 뒤 후속 SPEC에서 섹터 상세 패널의 하위 업종 목록에 붙인다. 단점: 대분류 수준에서 쏠림 경고는 미리보기상 29개 중 0개다.
- (B) 대분류만 하고 하위 업종은 계획하지 않는다.
- (C) 둘 다 이번 SPEC에 넣는다. 파일 3~4개가 늘어난다(이미 Tier L). 하위 업종 수준에서는 `stock_meta` 미리보기상 160개 그룹 중 20개가 쏠림 80% 이상이다.
- (D) 하위 업종만 한다. 섹터 표 행과 단위가 맞지 않아 섹터 표에는 표시할 곳이 없다.

### D-3 거래정지일 처리 [NEEDS CLARIFICATION: VolumeWon = 0 행을 평균에 넣는가]

측정: `VolumeWon`이 NULL·음수인 행은 0개다. 0인 54,339행은 전부 `Volume = 0`·평탄 봉(거래정지)이다.
- (A, 권장) 0으로 평균에 넣는다. 거래가 실제로 없던 날이므로 유동성을 정직하게 낮춘다. 5일 전부 정지면 `avg5 = 0`이고 하한 필터에서 빠진다. 행 자체가 없는 날은 종목 단위 지표에서는 결측이고, 그룹 합계 지표에서는 0이다(spec.md §1.4).
- (B) 거래가 있던 날만으로 평균을 낸다. 정지 직후 종목이 실제보다 유동적으로 보인다.
- (C) 창에 정지일이 하루라도 있으면 결측으로 본다. 현재 하루 100여 종목이 결측이 된다.

### D-4 60일 분모가 없을 때의 표시 [NEEDS CLARIFICATION: avg60·배수가 결측일 때 화면 표시]

측정: 현재 유니버스 2,537 중 7종목이 60거래일 미만(신규 상장)이다. 보고서의 "생명보험 -배" 사례가 이 경우다.
- (A, 권장) "—"를 표시하고 툴팁에 이유("상장 N거래일, 60일 미만")를 보인다. 섹터 봉투의 기존 3상태 관례와 같다.
- (B) 칸을 비운다.
- (C) 있는 날만으로 부분 평균을 내고 "*"를 붙인다. 판정 기준(1.3배)과 비교하는 값이 다른 정의가 되어 오해 위험이 있다.

### D-5 60일 창과 5일 창의 겹침 [NEEDS CLARIFICATION: 배수 분모를 최근 60일(겹침)로 할지 직전 60일(비겹침)로 할지]

- (A, 권장) W(t, 60). 최근 5일을 포함한다. 화면의 "60일 평균" 값과 배수 분모가 같은 숫자라 사용자가 손으로 검산할 수 있다. 다만 급증이 분모에도 조금 들어가 배수가 약간 낮게 나온다(5일이 평소의 1.3배면 배수 약 1.27).
- (B) W(t5, 60). 최근 5일 직전 60일이다. 급증을 더 순수하게 잡지만, "60일 평균" 표시값과 분모가 달라지고 65거래일 이력이 필요하다.

### D-6 상승일/하락일 거래대금 비의 창 길이 Nud [NEEDS CLARIFICATION: I07 계산 창]

보고서는 창 길이를 주지 않았다.
- (A, 권장) 50거래일. 미국 IBD의 Up/Down Volume Ratio 관례(50일)에 맞추면 해석 기준(1.0 위·아래)을 빌려 쓸 수 있다. 이 관례는 이번 실행에서 웹으로 확인하지 않았다.
- (B) 20거래일. 스윙 보유 기간에 더 민감하다.
- (C) 10거래일.

### D-7 지표 이름 [NEEDS CLARIFICATION: 거래대금 비중 지표의 화면 이름과 필드명]

기존 "섹터비중"은 시가총액 기준이라 같은 이름을 쓸 수 없다.
- (A, 권장) 화면 이름은 "거래대금비중", 필드는 `tv_share_in_group`. 그 밖의 이름은 design.md §3 제안표대로 한다.
- (B) 화면 이름은 "대금비중", 필드는 같다. 짧지만 "대금"이 무엇인지 덜 분명하다.
- (C) 화면 이름은 "TV비중". 영문 약어라 한국어 화면에서 낯설다.

### D-8 화면 배치 [NEEDS CLARIFICATION: 어느 화면의 어느 열·머리글에 보일지]

- (A, 권장)
  - 섹터 분석 탭 > 섹터 순위 표: 열 3개.
    - "그룹액션": ✓/✗/—, 툴팁에 동반 상승 %·배수 ×
    - "쏠림": 대장 이름 + 1위 비중 %, θc 이상이면 ⚠
    - "대금비중Δ": %p
  - 종목 탐색 탭 > 종목 표: 열 3개. "5일대금(억)", "거래대금비중"(대장이면 ★), "상승/하락 대금비". 좁은 화면에서는 새 열부터 접는다.
  - 차트 그리드 탭 > 필터 막대: "5일 평균 거래대금 하한(억)" 입력 1개.
- (B) 섹터 순위 표에는 "그룹액션" 열 1개만 두고, 나머지(쏠림·종목 지표)는 섹터 상세 패널에 모은다. 표가 덜 넓어지지만 종목 표에서 대장을 바로 볼 수 없다.
- (C) (A)에 더해 종목 탐색 탭에도 하한 필터를 둔다. 같은 필터가 두 곳에 생겨 상태 동기화 범위가 늘어난다.

### D-9 유동성 하한 필터 기본값 [NEEDS CLARIFICATION: 필터를 기본으로 켤지]

- (A, 권장) 기본 꺼짐. 켜면 입력 기본값은 50억이다. 기존 스크린 결과와 프리셋 칩 동작이 그대로다(REQ-VLD-013).
- (B) 기본 켜짐(50억). 화면에 보이는 종목이 2,537에서 387 안팎으로 줄어든다(12-01 측정). 기존 사용 습관이 바뀐다.
- (C) 입력칸 없이 프리셋 칩 하나로만 제공한다.

### D-10 SectorBubble.trading_value의 의미 [NEEDS CLARIFICATION: 주봉 Close*Volume 필드를 바꿀지]

- (A, 권장) 값과 함수는 그대로 둔다. 결함 수정 후 전환 알림은 이 값을 쓰지 않는다. 함수 docstring(`sector_advanced.py:561-562`)의 "삭제 금지 — `detect_sector_transitions`가 소비" 문구만 사실에 맞게 고친다. 폐기 예정 표시가 이미 있으므로 함수 정리는 후속 작업이다.
- (B) `VolumeWon` 기반으로 재정의한다. 이 함수를 쓰는 테스트(`backend/tests/test_sector_advanced.py:275-300`)가 바뀐다.
- (C) 함수를 삭제한다. 범위가 커지고 다른 테스트 정리가 따라온다.

### D-11 섹터 거래대금 비중 주간 변화의 창 [NEEDS CLARIFICATION: I10을 일봉 5거래일로 할지 주봉 격자 1W로 할지]

- (A, 권장) 일봉 5거래일 창 두 개(W(t,5) vs W(t5,5))를 쓴다. 이 SPEC의 다른 지표와 같은 달력이다. 툴팁에는 "주간"이 아니라 "5거래일 변화"라고 밝힌다. 분모는 U(m) 전체이며 "기타"와 구성종목 5개 미만 섹터를 포함한다(REQ-VLD-010).
- (B) 섹터 표의 기존 1W 창(`anchor(t, 7)`)을 재사용해 그 이전 주와 비교한다. 섹터 표 1W 거래대금과 숫자가 맞지만, 미완성 주에서는 창 길이가 달라진다.

### D-12 SPEC 분할 [NEEDS CLARIFICATION: 단일 Tier L SPEC으로 갈지 둘로 나눌지]

- (A, 권장) §F 안 1. 단일 Tier L SPEC(산출물 5개)이며 M5 뒤 중간 병합이 가능하다. plan-auditor 통과 기준은 0.85다.
- (B) §F 안 2. 001(백엔드)·002(화면)로 나누고 각각 Tier M이다. 이 문서·acceptance.md를 축소 개정하며, design.md·research.md는 001에 남긴다.

### D-13 전환 알림 거래대금 조건의 기준 [NEEDS CLARIFICATION: 결함 수정 시 "4주 평균"을 무엇으로 정의하고 원천·소속을 무엇으로 할지]

현재 코드의 신호 문구는 "거래대금 4주 평균 대비 1.5배 이상"이다. 하지만 기준값이 현재 값과 같아 신호가 나오지 않는다. 고칠 방법이 여러 가지라 사용자 결정이 필요하다. 설계 차이는 design.md §4에 있다.

- (A, 권장) 직전 4주(현재 주 제외)의 주별 일평균 거래대금의 산술 평균을 기준으로 삼는다.
  - 원천은 일봉 `VolumeWon`이고, 소속은 순위 조건과 같은 섹터 표 소속 U(all)이며 다섯 창 모두 현재 구성원으로 고정한다.
  - 주봉 격자 날짜가 6개 필요하다. 현재 코드는 5개(`grid.dates[-5:]`)만 쓴다.
  - 문구의 "4주 평균"과 뜻이 그대로 맞고, 단위·소속이 섹터 표와 같아진다.
  - 단점: 격자 이력 6주가 없으면 조건 4를 건너뛴다(REQ-VLD-015).
- (B) 현재 주를 포함한 최근 4주 평균을 기준으로 삼는다(원천·소속은 A와 같다).
  - 격자 날짜 5개로 충분하다.
  - 현재 주가 기준에 섞여, 1.5배 신호는 현재 주가 나머지 3주 평균의 2배 이상일 때만 나온다. 감도가 낮아진다.
- (C) 4주 전 한 주와 비교한다. 순위·RS·Stage 2 조건이 쓰는 비교 시점(`prev_date = all_dates[0]`, `sector_advanced.py:1004`)과 같은 구조다.
  - 한 주의 우연한 급증·급감에 민감하다.
  - 문구 "4주 평균"과 맞지 않아 문구를 바꿔야 한다.
- (D) 원천과 소속은 주봉(`Close * Volume`, `stock_meta.sector_major`) 그대로 두고, 직전 4주 주봉으로 기준만 고친다.
  - 변경 범위가 가장 작다.
  - 단위(원)·소속이 섹터 표와 계속 다르다(위험 R10 유지).
  - AC-VLD-003 두 번째 grep을 적용하지 않는다.

어느 안이든 다음 셋은 바꾸지 않는다.
- 거래대금 조건의 1.5배·0.5배 기준
- 다른 네 조건
- "3개 이상 충족"·최대 5개 규칙

spec.md REQ-VLD-014·015와 acceptance.md AC-VLD-014·015는 A안 기준으로 쓰였다. 다른 안이 선택되면 이 셋을 개정한다.

## §H. 하지 않는 일 (계획 수준)

- run 단계, 코드 변경, 커밋, 푸시는 이 문서 작성 범위 밖이다.
- 사용자에게 묻는 일은 오케스트레이터 몫이다. §G의 질문은 run 진입 전에 해소되어야 한다.
- 시간 추정은 쓰지 않는다.
- 운영 DB에 쓰지 않는다. 이번 조사도 읽기 전용(`mode=ro`, `immutable=1`)으로만 열었다.

## §I. 참조

- `my_chart/analysis/sector_advanced.py` 62-91행(데이터클래스), 547-629행(`compute_sector_bubble`), 658-782행(`compute_stock_bubble`), 924-966행(`_transition_rankings`), 969-1129행(`detect_sector_transitions`)
- `my_chart/analysis/sector_metrics.py` 160-176행(`_Member`), 222-255행(`compute_trading_value_by_period`), 669-712행(소속·유효 유니버스), 806-829행(구성원·AG-5)
- `my_chart/db/daily.py` 150-152행(`VolumeWon` 산식)
- `backend/services/stage_service.py` 56-126행, 158-190행
- `backend/services/screen_service.py` 75-88행, 147-210행
- `backend/services/market_service.py` 160-165행
- `backend/routers/sectors.py` 43-46행, `backend/routers/stage.py` 14-17행, `backend/routers/screen.py` 16행, `backend/main.py` 98-106행
- `backend/schemas/envelope.py` 33-37행, 79-110행, 140-154행
- `backend/schemas/sector.py` 26-48행, `backend/schemas/stage.py` 58-59행, `backend/schemas/screen.py` 26-44행
- `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` 45-58행, `frontend/src/components/StockExplorer/StockTable.tsx` 168-193행, `frontend/src/components/StockExplorer/stockTableColumns.ts` 9-28행
- `frontend/src/components/FilterBar/FilterBar.tsx` 31-142행, `frontend/src/types/filter.ts` 26-75행, `frontend/src/presets/utils.ts` 112-130행
- `tests/test_sector_transitions_rank_alignment.py`, `tests/test_sector_history_rank_alignment.py` 96-124행(픽스처)
- `backend/tests/test_bubble_ranking_parity.py` 44-58행(동결 픽스처 TestClient 관용)
- `.moai/config/sections/quality.yaml`, `.claude/rules/moai/development/spec-frontmatter-schema.md`
