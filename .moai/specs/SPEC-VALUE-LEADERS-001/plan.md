# SPEC-VALUE-LEADERS-001 구현 계획

> 이 문서는 계획이다. **run(구현) 단계는 이 SPEC 작성 범위 밖이며, 코드는 변경하지 않았다.** 구현은 plan-audit와 Implementation Kickoff Approval 이후 `/moai run SPEC-VALUE-LEADERS-001`에서 수행한다.
>
> Tier L(0.2.0부터, 현재 0.3.1). §G의 결정 13건은 2026-12-02에 모두 확정됐다. 코드·DB 조사 근거와 측정 명령 원문은 `research.md`, 계산 흐름·응답 필드 배치·전환 알림 기준 설계는 `design.md`에 있다. 이 문서는 순서·파일·위험·결정만 다룬다.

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
| 수정 | `my_chart/analysis/sector_advanced.py` | `detect_sector_transitions` 조건 4를 D-13 확정안대로 재구성(일봉 `VolumeWon` 주 창 일평균, 직전 4주 평균 기준, 섹터 표 소속). 예외는 경고 로그로 남기고 건너뜀. `compute_sector_bubble` docstring의 소비처 문구만 갱신(D-10, 값·함수는 그대로) | M3 |
| 수정 | `backend/schemas/sector.py` | `SectorRankItem`에 그룹 지표(`{value, reason}`) 필드 추가 | M5 |
| 수정 | `backend/schemas/envelope.py` | 응답 메타에 적용 기준값·창 길이(`tv_thresholds`, `tv_windows`) 추가 (기존 필드 불변) | M5 |
| 수정 | `backend/services/sector_ranking_service.py` | 섹터 표 응답에 그룹 지표 배선 | M5 |
| 수정 | `backend/schemas/stage.py` | `Stage2Candidate`에 종목 지표 필드 추가 | M5 |
| 수정 | `backend/services/stage_service.py` | 종목 표 응답에 종목 지표와, 섹터 표와 같은 U(m) 기준 그룹 내 비중·순위·대장 배선(design.md §2 방안 1) | M5 |
| 수정 | `backend/schemas/screen.py` | `ScreenRequest`에 5일 평균 거래대금 하한(억원, 선택, 음수 거부) 추가 | M5 |
| 수정 | `backend/services/screen_service.py` | 하한이 있을 때만 W(t,5) 평균 조건 적용, 없으면 기존 SQL 그대로 | M5 |
| 수정 | `frontend/src/types/market.ts` | `SectorRankItem` 타입 확장. 카드 지시에 따라 `SectorRankItem` 블록 안에서만 고친다(acceptance.md §5 블록 제한) | M6 |
| 수정 | `frontend/src/types/stage.ts` | `Stage2Candidate` 타입 확장 | M6 |
| 수정 | `frontend/src/types/filter.ts` | `ScreenRequest`·`DEFAULT_SCREEN_REQUEST`에 하한 필드 추가 | M6 |
| 수정 | `frontend/src/presets/utils.ts` | `isEqualScreenRequest`에 하한 필드 비교 추가(REQ-VLD-013) | M6 |
| 수정 | `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | "그룹액션"·"쏠림"·"대금비중Δ" 열 3개 (D-8) | M6 |
| 수정 | `frontend/src/components/StockExplorer/StockTable.tsx` | "5일대금(억)"·"거래대금비중"(대장 ★)·"상승/하락 대금비" 열 3개 (D-8) | M6 |
| 수정 | `frontend/src/components/StockExplorer/stockTableColumns.ts` | 새 열의 접기 순서 등록 | M6 |
| 신규 | `frontend/src/components/FilterBar/LiquidityFilter.tsx` | "5일 평균 거래대금 하한(억)" 입력 1개. 기본 꺼짐, 켜면 50 (D-8, D-9) | M6 |
| 수정 | `frontend/src/components/FilterBar/FilterBar.tsx` | 차트 그리드 탭 필터 막대에 `LiquidityFilter` 배치 (D-8) | M6 |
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

D-2 확정(레지스트리 대분류만)에 따라 하위 업종(`sector_minor`) 관련 파일은 이 SPEC의 계획에 없다. 하위 업종 수준 그룹 지표는 후속 SPEC이 다룬다.

### B.3 응답 필드

필드 이름과 화면 배치는 design.md §3에 있다. 이름(D-7)과 화면 위치(D-8)는 확정됐다.

## §C. 마일스톤 (우선순위 순, 시간 추정 없음)

아래 번호는 **검토 순서**다. 바뀔 가능성이 큰 결정(지표 정의·기준값·전환 알림 기준, 이름·화면 배치)을 앞에, 기계적 배선을 뒤에 두었다. 실제 실행 순서는 §C.1에 따로 적었다.

- **M1 (Priority High) — 지표 정의와 기준값 확정 — 확정됨 (2026-12-02)**: θ 값, 거래정지일 처리, 결측 표시, 60일 창 겹침, Nud, I10 창, 전환 알림 기준(D-1, D-3, D-4, D-5, D-6, D-11, D-13). 확정 내용은 §G에 있고 spec.md §1.5·§2·§3과 acceptance.md 기대값에 반영됐다. run 단계 작업은 없다.
- **M2 (Priority High) — 이름·화면 배치·필터 기본값 확정 — 확정됨 (2026-12-02)**: D-2, D-7, D-8, D-9, D-10, D-12. 확정 내용은 §G에 있고 design.md §3과 acceptance.md AC-VLD-016에 반영됐다. run 단계 작업은 없다.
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
| R3 | **알림 개수 변화**: 결함을 고치면 조건 4가 처음으로 성립해, 시장 개요의 강세·약세 전환 목록이 늘거나 바뀐다 | 의도된 동작 변화다. 변화 폭은 D-13 확정안(직전 4주 일평균 대비 1.5배·0.5배)이 정한다. CHANGELOG에 "거래대금 조건이 실제로 판정되기 시작함"을 적는다. 기존 정렬·최대 5개 규칙은 그대로다 |
| R4 | **강세장에서 동반 상승 비율 포화**: 12-01 기준 2,537 중 1,444(57%)가 5일 +5% 이상이다. θb가 50%면 대부분 그룹이 동반 상승 조건을 넘는다 | 그룹 액션은 배수 조건(θx)과 함께 판정한다. θb 50%·θx 1.3배로 확정했다(D-1). 화면은 플래그만이 아니라 비율·배수 값을 함께 보여 준다(D-8 "그룹액션" 툴팁) |
| R5 | **대분류 수준에서 쏠림 경고가 거의 안 나옴**: `stock_meta` 기준 미리보기로 29개 중 0개다 | 하위 업종 수준은 후속 SPEC으로 확정했다(D-2). 값(1위 비중)은 항상 보이므로 경고가 없어도 정보는 남는다 |
| R6 | **거래정지 집중 구간**: 2026-04~05월에는 하루 약 159개 종목이 거래정지 봉이다. 그 구간을 60일 창이 덮으면 해당 종목 `avg60`이 낮아져 배수가 커진다 | 거래정지일을 0으로 넣는 규칙(D-3)의 의도된 결과다. 현재 t(12-01)의 60일 창(09-03~)은 그 구간을 덮지 않는다. 5일 창 전부 거래정지인 종목은 동반 상승 판정에서 빠진다(REQ-VLD-007) |
| R7 | **종목 표 폭**: 열 3개를 더하면 좁은 화면에서 기존 열이 밀린다 | 새 열을 접기 순서(`COLLAPSE_ORDER`) 앞쪽에 둔다. 불변 열(`INVARIANT_COLUMN_KEYS`)은 바꾸지 않는다 |
| R8 | **테스트가 운영 자원을 건드림**: 과거 lifespan 테스트가 실제 하네스를 덮어쓴 사고가 있었다 | API 테스트는 `TestClient(app)`를 `with` 없이 만들어 lifespan을 돌리지 않는다(기존 관용, research.md §1.5). 모든 DB 경로를 동결 픽스처로 패치한다 |
| R9 | **기준일 엇갈림**: 주봉 as_of와 일봉 최신일이 다를 수 있다 | §A.2 규칙(as_of 이하 최근 거래일)을 따른다. 응답 메타에 실제 쓴 t를 남긴다(`tv_windows` 안) |
| R10 | **전환 알림 소속과 거래대금 소속 차이**: 순위는 섹터 표 소속을, 거래대금은 지금 주봉 `stock_meta` 소속을 쓴다 | D-13 확정안은 순위와 같은 소속(섹터 표 U(all))을 쓴다(REQ-VLD-014). 소속 차이를 드러내는 픽스처 변형으로 확인한다(AC-VLD-014d) |
| R11 | **예외 삼킴**: 전환 알림은 순위·RRG·거래대금 예외를 기록 없이 삼킨다 | 거래대금 경로만 경고 로그로 바꾼다(REQ-VLD-015). 재현 테스트는 안내 테스트로 거래대금 경로까지 예외 없이 도달함을 먼저 보인다(AC-VLD-014) |

## §E. 다른 카드와 겹칠 수 있는 파일

| 경로 | 이 SPEC | 카드 t35 (일봉 지수 저장) 등 | 판단 |
| --- | --- | --- | --- |
| `my_chart/db/daily.py` | 수정 안 함 (가정 A2) | t35가 수정할 가능성이 높음 | 겹치지 않게 설계함 |
| `tests/conftest.py` (일봉 `stock_prices` 스키마 픽스처, 168행 부근) | 수정 안 함 (로컬 픽스처 사용) | t35가 일봉 스키마를 바꾸면 수정 가능 | 겹치지 않게 설계함 |
| `tests/test_daily.py` | 수정 안 함 | t35 가능 | 겹치지 않음 |
| `frontend/src/types/market.ts` | `SectorRankItem` 블록 안에서만 확장 | t35가 시장 개요에 지수를 추가하면 같은 파일의 다른 타입을 고칠 수 있음 | **겹침 후보** — 같은 파일 다른 블록. 블록 밖 수정 금지(acceptance.md §5 `git diff -U0` 점검). 병합 시 충돌 확인 |
| `backend/services/market_service.py`, `backend/schemas/market.py` | 수정 계획 없음(전환 알림 호출 서명 불변) | t35가 시장 개요에 일봉 지수를 넣으면 수정 가능 | 이 SPEC이 수정하게 되면 겹침. 수정이 필요해지면 run 단계에서 차단 보고 |
| `my_chart/analysis/sector_advanced.py` | 수정 (전환 알림) | 보고서상 S4(F08)도 이 파일 | t35와는 무관. S4와 같은 차수에 넣지 않는다 |
| `my_chart/analysis/sector_metrics.py` | 필요 시 U(m) 공개 함수 추가 | 보고서상 다른 묶음의 섹터 집계 변경 가능 | 추가 전용으로 기존 함수 본문은 건드리지 않는다 |
| `CHANGELOG.md` | sync에서 추가 | 모든 카드의 sync가 추가 | 일상적 병합 충돌 후보 |

`git diff --stat` 같은 실제 겹침 측정은 하지 않았다. t35 브랜치가 없기 때문이다. 위 표의 t35 쪽 칸은 두 가지에 근거한 추정이다. 하나는 카드 설명("일봉 지수 저장")이고, 다른 하나는 보고서 §3 "파일 겹침과 의존"(`my_chart/db/daily.py`: S3, S7)이다.

## §F. SPEC 분할 (D-12 확정: 단일 Tier L)

이 SPEC은 파일 28개, 단일 Tier L SPEC으로 진행한다. plan-auditor 통과 기준은 Tier L의 0.85다.

- 계산 엔진·결함 수정·API는 M3~M5, 화면은 M6이다.
- **M5 뒤 중간 병합이 가능하다.** M5까지는 기존 화면이 그대로이고 API 필드만 늘어나므로 안전한 중간 지점이다.
- 정의·기준값(D-1 등)이 백엔드와 화면에 동시에 걸리므로, 한 SPEC에서 일관되게 다룬다.
- 하위 업종(`sector_minor`) 수준 그룹 지표는 후속 SPEC이다(D-2).

## §G. 확정된 결정

13건 모두 2026-12-02에 확정됐다. 출처는 모두 **사용자 답변(리더 경유)**이며, 각 결정은 이전 판에서 첫 번째로 제시한 안(A)이다. 확정 내용은 아래 "반영" 위치에 이미 들어가 있다.

### D-1 기준값과 대장 자격

- 결정: θr5 = +5%, θb = 50%, θx = 1.3배, θc = 80%, L = 50억(DB 값 50.0). 모든 비교는 "이상"이다. 대장 표시는 1위이면서 `avg5 ≥ L`인 종목에만 붙인다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md §1.5, REQ-VLD-005·006·009, acceptance.md AC-VLD-004·005·008·012
- 참고: 12-01 기준 5일 +5% 종목이 57%라 θb 50%는 강세장에서 쉽게 넘는다. 그룹 액션은 배수 조건과 함께 판정한다(위험 R4).

### D-2 그룹 수준

- 결정: 레지스트리 대분류(섹터 표·종목 표 소속)만 다룬다. 하위 업종(`sector_minor`)은 후속 SPEC이다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md §1.4 "그룹", 가정 A4, §4 Out of Scope, acceptance.md §5 "반드시 나타나면 안 되는 경로"

### D-3 거래정지일 처리

- 결정: `VolumeWon = 0`인 거래정지일은 평균에 0으로 넣는다. 행 자체가 없는 날은 종목 단위 지표에서는 결측이고, 그룹 합계 지표에서는 0을 기여한다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md §1.4 "행 결측", 가정 A3, REQ-VLD-002·003, acceptance.md AC-VLD-001a·002·009b

### D-4 결측 값 표시

- 결정: "—"를 표시하고 툴팁에 이유를 보인다(예: "상장 N거래일, 60일 미만"). 섹터 봉투의 3상태 관례와 같다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md 가정 A7, REQ-VLD-016, acceptance.md AC-VLD-016 (3)

### D-5 60일 창

- 결정: 배수 분모는 W(t, 60)이며 최근 5일을 포함한다. 화면의 "60일 평균" 값과 배수 분모가 같은 숫자다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md 가정 A5, REQ-VLD-001·008, acceptance.md AC-VLD-001·007·012

### D-6 상승일/하락일 거래대금 비의 창 Nud

- 결정: 50거래일.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md §1.5, REQ-VLD-004, acceptance.md AC-VLD-010
- 참고: IBD Up/Down Volume Ratio 관례(50일)는 웹으로 확인하지 않았다(research.md §3).

### D-7 지표 이름

- 결정: 화면 이름 "거래대금비중", 필드 `tv_share_in_group`. 그 밖의 필드 이름은 design.md §3 표대로 한다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md §1.4 "거래대금 비중", REQ-VLD-016, design.md §3, acceptance.md AC-VLD-016a

### D-8 화면 배치

- 결정:
  - 섹터 분석 탭 > 섹터 순위 표에 열 3개: "그룹액션"(✓/✗/—, 툴팁에 동반 상승 %·배수 ×), "쏠림"(대장 이름 + 1위 비중 %, θc 이상이면 ⚠), "대금비중Δ"(%p).
  - 종목 탐색 탭 > 종목 표에 열 3개: "5일대금(억)", "거래대금비중"(대장이면 ★), "상승/하락 대금비". 좁은 화면에서는 새 열부터 접는다.
  - 차트 그리드 탭 > 필터 막대(`FilterBar`)에 "5일 평균 거래대금 하한(억)" 입력 1개.
  - 이 배치에 자리가 없는 `avg_tv_60d`·`tv_rank_in_group`은 API 전용이다(0.3.1에서 REQ-VLD-016에 명시, 결정 내용 변경 아님).
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md REQ-VLD-016, design.md §3.1, §B.2 프론트 파일, acceptance.md AC-VLD-016 (3)·(9)·(10)

### D-9 유동성 하한 필터 기본값

- 결정: 기본 꺼짐. 켜면 입력 기본값은 50억(50.0)이다. 꺼져 있으면 기존 스크린 결과와 프리셋 칩 동작이 그대로다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md REQ-VLD-013, acceptance.md AC-VLD-011a·016 (6)·(8)

### D-10 SectorBubble.trading_value

- 결정: 값과 함수는 그대로 둔다. `sector_advanced.py:561-562` docstring의 "삭제 금지 — `detect_sector_transitions`가 소비" 문구만 사실에 맞게 고친다. 함수 정리는 후속 작업이다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md §4 Out of Scope "기존 값과 기존 함수", §B.2 `sector_advanced.py` 행

### D-11 섹터 거래대금 비중 변화의 창

- 결정: 일봉 5거래일 창 두 개(W(t,5)와 W(t5,5))를 비교한다. 화면 라벨은 "5거래일 변화"다("주간"이라고 쓰지 않는다). 분모는 U(m) 전체이며 "기타"와 구성종목 5개 미만 섹터를 포함한다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md 가정 A6, REQ-VLD-010·016, acceptance.md AC-VLD-009·016 (7)

### D-12 SPEC 분할

- 결정: 단일 Tier L SPEC(산출물 5개)이며 M5 뒤 중간 병합이 가능하다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: §F

### D-13 전환 알림 거래대금 조건의 기준

- 결정: 직전 4주(현재 주 제외)의 주별 일평균 거래대금을 산술 평균해 기준으로 삼는다.
  - 원천은 일봉 `VolumeWon`, 소속은 순위 조건과 같은 섹터 표 소속 U(all)이며 다섯 창 모두 현재 구성원으로 고정한다.
  - 주봉 격자 날짜가 6개 필요하다. 6개 미만이면 조건 4를 건너뛴다(REQ-VLD-015).
  - 1.5배·0.5배 기준, 다른 네 조건, "3개 이상 충족"·최대 5개 규칙은 바꾸지 않는다.
- 결정일: 2026-12-02 / 출처: 사용자 답변(리더 경유)
- 반영: spec.md REQ-VLD-014·015, design.md §4, acceptance.md AC-VLD-003·014·015

## §H. 하지 않는 일 (계획 수준)

- run 단계, 코드 변경, 커밋, 푸시는 이 문서 작성 범위 밖이다.
- 사용자에게 묻는 일은 오케스트레이터 몫이다. §G의 결정 13건은 2026-12-02에 모두 확정됐다.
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
