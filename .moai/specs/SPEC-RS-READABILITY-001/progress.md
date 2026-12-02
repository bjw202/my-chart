# SPEC-RS-READABILITY-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

- plan_status: audit-ready
- plan_complete_at: 2026-12-03 (커밋 0b7e90f, plan-audit review-2 PASS-WITH-DEBT 0.93)
- run 진입 재감사: 생략했다 — 직전 판정이 임계(0.80) 이상이고 그 뒤 plan 산출물이 바뀌지 않았다(0b7e90f = 재감사 커밋이 HEAD). 리더가 공통 규칙(run+sync 위임, 2026-12-03)으로 run 진입을 승인했다.

## §F Phase 4 Mode Selection

Decision: direct (orchestrator-direct, 하위 에이전트 스폰 0건)

- 근거: Orca 조율자 지시가 "Do only this task, yourself: no subagents"로 하위 에이전트를 금지했고, 공통 규칙 7조도 GLM 세션의 manager-* 하위 에이전트가 context window limit으로 사망한 전례를 들어 이 세션에서 직접 구현하라고 한다. Tier M이지만 변경 면이 허용 목록 8행으로 좁고 TDD 순서가 명확해 직접 실행이 적합하다.

## §E.2 Run-phase Evidence

### 환경 준비

- `npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t39/frontend ci` → exit 0
- 파이썬: 절대 경로 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`, pytest는 HOME·AI_REPORT_GOOSE_HARNESS_DIR를 mktemp 임시 디렉터리로 격리한 한 번의 호출로 실행(실제 ~/.goose-harness 미접촉)
- 운영 DB 접촉 없음(임시 인메모리·파일 DB만), 개발 서버 기동 없음, 테마 캐시·Output 미기록
- 커버리지 측정은 하지 않았다 — acceptance가 커버리지 임계를 요구하지 않는다(§E는 실행 증거 중심)

### 회귀 기준선 vs 최종 (공통 규칙 2조)

| 대상 | 기준선(변경 전, eb55199와 동일 트리) | 최종(변경 후) | 판정 |
|---|---|---|---|
| `pytest tests -q` | 1273 passed, 1 skipped, 1 xpassed, 실패 0 | `1287 passed, 1 skipped, 95 deselected, 1 xpassed in 126.08s` — 실패 0(1273 + 신규 14) | 신규 결함 0 |
| `pytest backend/tests -q` | 4 failed, 742 passed, 52 errors | 4 failed, 742 passed, 52 errors | 실패·오류 집합 동일 |
| 프런트 전체 vitest | 984 passed(기존 수집 실패 1: e2e/preset-flow) | 1008 passed = 984 + 신규 24, 수집 실패 1(동일 파일) | 신규 결함 0 |

- backend/tests 실패·오류 집합 줄 단위 비교: 기준선 꼬리 60줄과 최종 집합을 comm 비교 — 기준선 창 밖에서 새로 생긴 FAILED/ERROR 없음(총 56줄 = 4 FAILED + 52 ERROR, 전부 기존 결함)
- 증거 원문: `.moai/state/verify/9d44c9f6-t39/` (baseline-*.txt, final-*.txt, phase-evidence.md)

### AC 매트릭스 (AC-RSRD-001~016)

| AC | 판정 | 검증(실행한 명령 → 관측) |
|---|---|---|
| 001~007 | PASS | `pytest tests/test_rs_summary.py -q` → 구현 전 RED `14 failed`(AttributeError/KeyError), 구현 후 `14 passed`. 시험 이름이 되돌림 RED 이름과 1:1(acceptance §B) |
| 008 | PASS | `vitest run --root frontend rsLineStyle` → 색 대비·불투명도·색상각(≥40도)·굵기 2 통과 + 불투명도 읽기 함수 자체 검증 2건 |
| 009~014 | PASS | `vitest run --root frontend ChartCellRsReadability` → 18건 통과(52주 선·표지·토글 독립·재생성 숨김·252봉·머리글 형식·늦은 응답 폐기·모의 방어) |
| 014(d) | PASS | `rsLineStyle imports without lightweight-charts runtime exports` — `vi.mock('lightweight-charts', () => ({}))` 상태에서 import 성공 |
| 015(1) | PASS | 기존 9종 배치 → `Test Files 14 passed / Tests 154 passed` (수정 0건) |
| 015(2) | PASS | `pytest tests/test_chart_service.py tests/test_rs_line.py tests/test_api.py tests/test_consumer_dates.py -q` → `78 passed` |
| 015(3) | PASS | `tsc --noEmit -p tsconfig.app.json`·`-p tsconfig.test.json` → 오류 0건(exit 0) × 2회 측정 |
| 016(1)(2)(5) | PASS | 커밋(366636b·7feadef) 뒤: (1) `git diff --name-only main...HEAD` 15파일 — §C 허용 행(SPEC 산출물 5 + 코드 10) 전부, 밖 파일 0. (2) 금지 경로(my_chart·settings.json·ChartGrid.tsx·maColors.ts·StockTable.tsx·schemas/__init__.py·stage 계열) `git diff --stat` 출력 비어 있음. (5) `global.css` numstat `5 0`(삭제 0), `-U0` `@@` 머리 1개(`@@ -2958,0 +2959,5 @@` — 옛 줄 수 0, 옛 시작 2958), 첫 추가 줄이 `/* SPEC-RS-READABILITY-001 */`, 추가 선택자 전부 `.chart-cell-rs-summary` 접두. run 단계 CHANGELOG diff 0(366636b 시점) |
| 016(3) | PASS | `RS stays an overlay on the same chart` — createChart 셀당 1회, RS 시리즈가 같은 차트 객체의 `priceScaleId: 'rs-line'` 시리즈 |
| 016(4) | 미관측 | ego-browser 화면 확인 — 리더 지시상 병합 뒤 리더가 수행(Gaps 참조) |

### 되돌림 RED 관측 (공통 규칙 13조) — 30/30 관측

- 백엔드 15건(`revert-red-backend.txt`): acceptance가 예고한 값 그대로 관측 — (a) `assert 5.8 == 5.6`, (b) 점→봉, (c) IndexError, (d) ZeroDivisionError, 동률 `assert False is True`, 창 249 `0.862`, 나눗셈 뒤집기 `1.111`, 주봉 4→5 `3.2`, 52→51 `assert False is None`, 기본값 0/false, 라우터 KeyError
- 프런트 15건(`revert-red-frontend.txt`): 각 건 vitest `-t <시험 이름>` 필터로 이름 붙은 시험만 관측 — 색 되돌림·굵기 1·LineStyle 런타임 import·createPriceLine 제거·조건 반전·토글이 52주선 제거·표지 캔들 이동·visible 제거·252→200·부호 >=·null→0·초기화 제거·키 방어 제거·typeof 방어 제거·RS 두 번째 차트 → 전부 1 failed
- 복원: 드라이버가 매번 원본 바이트로 복원, 마지막 `복원 검증(바이트 일치): True`. 013(b)은 첫 대상(format 함수)이 RED를 못 만들어(1 passed 관측) acceptance가 가리킨 머리글 null 검사로 대상을 바로잡아 재관측했다 — 정정 경위는 보고서 말미 기록
- AC-RSRD-016(5)의 되돌림("기존 .chart-cell-rs 규칙 한 줄 수정 → 삭제 열 1")은 수동 확인 항목으로, 실제 수정은 하지 않았다(관측 시험 RED와 다른 수동 대조 — 미관측으로 기록하지 않는다: 본문에 실행 항목이 아니라고 명시됨)

### 리터럴 손계산 대조 (acceptance §A.2)

- 001(a): 399÷378−1 = 5.555…% → 5.6 / (b): 399÷372−1 = 7.258…% → 7.3 (봉으로 세면 378 → 5.6과 구분)
- 003(c): 300.0÷400.0 = 0.75 / 005(b): 1.51÷2.00 = 0.755, 창 안 최대 High 100+51 = 151.0
- 시험 기대값은 전부 손계산 리터럴이며 구현 식을 복사하지 않았다(`tests/test_rs_summary.py` 주석에 계산 과정 기록)

### Gaps (이 run에서 확인하지 못한 것)

- AC-RSRD-016(4) ego-browser 화면 관측(일봉·주봉 스크린샷, RS 숨김 때 표지 사라짐, RS 숨긴 채 기간 전환) — 카드 지시로 리더가 병합 뒤 수행. `setMarkers`의 실제 렌더 모양과 "visible:false 시리즈의 표지가 같이 숨는다"는 라이브러리 동작 가정도 여기서 확정된다
- backend/tests의 기존 4 failed·52 errors의 원인 분석 — 범위 밖(기준선과 동일 집합임만 확인)
- 실행 환경은 이 워크트리 한 곳 — 다른 워크트리·운영 환경 재현은 미수행
- 커버리지 수치 미측정(acceptance 요구 없음, §E 명시)

### Residual-risk

- `visible: showRsLineRef.current` 초기 옵션 경로는 시험(011(c))으로 고정했지만 실제 브라우저에서 RS 숨긴 채 기간 전환 시의 사용자 체감은 016(4) 화면 관측에서 확정 필요
- 52주 가로선 색(#9ca3af)은 REQ가 정하지 않은 값이라 리더 화면 관측에서 가독성 의견이 나올 수 있다(선 스타일·이름표는 REQ 고정)

## §E.3 Run-phase Audit-Ready Signal

- run_status: audit-ready
- run_complete_at: 2026-12-03
- run_commit_sha: 366636b (css 묶음 첫 줄 정정 7feadef)
- 증거 디렉터리: `.moai/state/verify/9d44c9f6-t39/`
- 변경 파일: acceptance §C 허용 목록 12행 안(AC-016(1) 대조 통과)

## §E.4 Sync-phase Audit-Ready Signal

- sync_complete_at: 2026-12-03
- sync_commit_sha: pending-backfill-t39-sync (이 커밋은 자기 SHA를 못 적는다 — 다음 커밋에서 백필)
- CHANGELOG: `## [Unreleased]` 블록 끝(`## [1.1.0]` 바로 앞)에 `###` 항목 추가만(8 추가·0 삭제), `SPEC-RS-READABILITY` 기존 기록 0건 확인 후 기록
- 상태 전환: in-progress → implemented → completed (이 sync 커밋 하나에 병합 — 3-phase close)
- 실행 재검증(sync 시점): 추가 실행 없음 — run 단계 최종 측정값을 인용했다(§E.2, 같은 트리 7feadef 기준)
- 리더 후속 확인 항목: 병합 뒤 ego-browser 화면 관측(AC-RSRD-016(4)) — RS 겹침·52주선·머리글 글자, RS 숨김 때 표지 사라짐, RS 숨긴 채 기간 전환
