# SPEC-THEME-TABLE-FIX-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

```yaml
plan_status: audit-ready
plan_complete_at: 2026-12-02
tier: M
spec_version: "0.2.0"
artifacts: [spec.md, plan.md, acceptance.md, research.md, progress.md, plan-audit.md]
cards: [t14, t15]
base_sha: 3fd6da4
decisions:
  decided_at: 2026-12-02
  decided_by: user
  recorded_in: "plan.md '결정 기록'"
  values: "Q1=A, Q2=a, Q3=A, Q4=A, Q5=A"
  summary:
    Q1: "3일 열 유지, 결측은 '–', 일봉 DB 계산 안 함 (three_day.py 없음)"
    Q2: "momentum_score도 결측 — V1 분석기 무수정, NaN이 null로 직렬화"
    Q3: "대표종목 = topItems 이름을 ', '로 이음(주어진 3개 전부), 빈 topItems는 결측"
    Q4: "API 필드는 문자열 유지 (top_stocks_preview: string | null)"
    Q5: "CACHE_VERSION 'v1' → 'v2', 그 밖의 수동 갱신 설계는 그대로"
open_decisions: []
requirement_count: 14
acceptance_count: 15
edit_files_final: 13   # plan.md '수정 예정 파일 목록' 1~13 (11번 픽스처는 선택). service.py는 변경 없음
depends_on: [SPEC-THEME-DISPLAY-UNIFY-001]
depends_on_note: "v0.2.0에서 SPEC-NAVER-THEME-003을 related_specs로 옮김 — 003·CONSOLIDATED 모두 status Implemented(enum 밖)라 run 사전 점검이 멈추나, 003의 REQ-NT3-015/016은 ThemeAnalysis.tsx:16-17·:34·:92·:129·:168·:208에 있음. 대안: override + .moai/logs/depends-on-override.log (plan.md 'run 사전 점검: depends_on')"
spec_lint:
  command: "moai spec lint .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md"
  output: "✓ No findings — all SPEC documents are valid"
  exit: 0
  measured_at: "2026-12-02, v0.2.0 작성 직후"
audit_history:
  - review: .moai/specs/SPEC-THEME-TABLE-FIX-001/plan-audit.md
    spec_version: "0.1.0"
    verdict: FAIL
    score: 0.84
    blocking: [D1, D2]
    d1_note: "D1은 의도된 정지점 — Q1~Q5가 사용자 결정 대기. 선택지를 고르지 않았다"
    addressed_in: "0.1.1 (D2~D14; D1 제외)"
  - review: .moai/specs/SPEC-THEME-TABLE-FIX-001/plan-audit.md ("2회차 감사" 절)
    spec_version: "0.1.1"
    verdict: FAIL   # 엄격 판정, MP-7 단독(의도된 결정 대기). 결정 조건부 판정 PASS-WITH-DEBT
    score: 0.90
    addressed_in: "N1·N3는 오케스트레이터가 0.1.1 위에서 직접 수정, N2는 0.2.0"
  - review: .moai/specs/SPEC-THEME-TABLE-FIX-001/plan-audit.md ("3회차 감사" 절)
    spec_version: "0.2.0"
    verdict: PASS
    score: 0.96
    remaining: "E1(spec.md:29 HISTORY 문구), E3(ThemeAnalysis.tsx 인용 행 :92→:93, :168→:170) — MINOR, spec/plan 재편집 시 재감사 유발하므로 보류"
```

plan 단계 산출물은 이 SPEC 폴더의 문서 5개다. 코드는 건드리지 않았고 서버도 띄우지 않았다. plan-auditor 감사는 2회 했다. 1회차는 위 `audit_history`에, 2회차(v0.1.1, 엄격 판정 FAIL — MP-7 단독, 조건부 판정 PASS-WITH-DEBT, 0.90)는 `plan-audit.md`의 "2회차 감사" 절에 있다. v0.2.0은 2회차가 남긴 D1(사용자 결정)·N2(AC-005 모멘텀 가지)를 정리했고, N1(AC-003 Given 조립법)·N3(이 문단)의 수정은 그대로 유지한다.

## §E.2 Run-phase Evidence

```yaml
run_phase: done
run_at: 2026-12-02
executor: "Orca 카드 t14+t15 GLM 작업자(이 세션 직접 구현 — 카드 지시 '가능하면 이 세션에서 직접 구현'에 따라 manager-develop 스폰 없음)"
base_sha: c90189a9900bb42020e96dc6cf14ae1b0177421e   # M0 시점 HEAD — 범위 점검(acceptance §C)의 BASE
run_commit_sha: 6c4ade7
verify_dir: .moai/state/verify/dfd6e3c5/
interpreter: /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python   # 절대 경로(카드 지시)
env_isolation: "pytest마다 HOME·AI_REPORT_GOOSE_HARNESS_DIR를 mktemp로 격리 — 실제 ~/.goose-harness 미사용"
```

### M0 기준선 (변경 전, BASE=c90189a 작업트리)

| 검증 | 명령(축약) | 결과 |
|---|---|---|
| 백엔드 SPEC 3파일 | `pytest tests/test_naver_theme_v2_{parser,service,routes}.py -q` | **31 passed, 1 deselected** |
| 전체 tests | `pytest tests -q` | **1197 passed, 1 skipped, 95 deselected, 1 xpassed, 0 failed** |
| 전체 backend/tests | `pytest backend/tests -q` | **4 failed, 724 passed, 6 skipped, 58 errors** (기존 결함 — 리더 예고와 동일) |
| 프론트 ThemeAnalysis | `npm --prefix frontend run test -- src/components/ThemeAnalysis` | **41 passed (4 files)** |
| typecheck | `./node_modules/.bin/tsc --noEmit -p .` (frontend) | **exit 0, 오류 0** |
| lint | `npm --prefix frontend run lint` | **47 problems (45 errors, 2 warnings)** |
| spec lint | `moai spec lint .moai/specs/SPEC-THEME-TABLE-FIX-001/spec.md` | **✓ No findings, exit 0** |

### RED 관측 (구현 전, 대조 항목 — lessons #9 기준 충족)

acceptance §A의 [대조] 표준은 "수정 전 코드에서 실제로 실패(RED)했다"는 관측이다. 본 run은 구현에 앞서 시험을 먼저 쓰고 **변경 전 작업트리(BASE=c90189a)에서 실행해 RED를 축자 캡처**했다 — 되돌림 재현(변경 후 코드를 되돌려 RED 재관측)과 같은 증거를 더 짧은 경로로 얻은 것이며, plan.md M4의 되돌림 실증 절차를 대체한다. 증거: `red_backend_all.txt`·`red_frontend.txt`·`red_frontend_failed_names.txt`.

- **백엔드**: `7 failed, 32 passed` — 실패 목록:
  - `test_naver_theme_v2_parser.py::test_parse_theme_list_no_fake_zero_3d` (AC-001)
  - `test_naver_theme_v2_parser.py::test_parse_theme_list_top_stocks_preview_from_top_items` (AC-007)
  - `test_naver_theme_v2_parser.py::test_parse_theme_list_empty_top_or_missing_top_is_none` (AC-008)
  - `test_naver_theme_v2_service.py::test_strong_themes_order_and_missing_3d_momentum` (AC-002(2)(3))
  - `test_naver_theme_v2_service.py::test_strong_themes_carries_top_stocks_preview` (AC-009(1))
  - `test_naver_theme_v2_routes.py::test_v2_routes_serialize_nan_as_null` (AC-003)
  - `test_naver_theme_v2_routes.py::test_v2_responses_carry_top_stocks_preview` (AC-009(2))
  - 불변 1건(`test_v2_routes_nan_free_input_unchanged`, AC-003(4))은 현행에서 통과 — [불변]이라 RED 없음이 정상
- **프론트**: `4 failed, 43 passed` — 실패 목록:
  - 3일등락률 내림차순 정렬 (AC-005) — 현행 null이 0으로 둔갑
  - 모멘텀점수 내림차순 정렬 (AC-005)
  - `'v1'` 항목 미스 단언 (AC-012) — 현행 CACHE_VERSION='v1'이라 히트
  - `'v2'` 항목 히트 단언 (AC-012) — 현행에서는 미스
  - 불변 2건(AC-004 결측 칸·AC-010 대표종목 렌더)은 현행에서 통과 — 정상

### AC 판정 매트릭스 (15건)

| AC | 판정 | 근거(명령·출력) |
|---|---|---|
| 001 가짜 0 금지 | PASS | RED(0.0 관측)→GREEN. `-k change_pct_3d` 포함, 전체 파일 실행 39 passed |
| 002 상위 N 불변·3일·모멘텀 결측 | PASS | RED((2)(3))→GREEN. `(1)` 불변은 RED 없이 통과. `-k "strong or momentum"` 일치 |
| 003 결측 직렬화 200+null | PASS | RED((2) 값 단언 실패 — 현행 입력엔 NaN이 없어 0.0·키부재로 실패, plan의 RED 성격과 동일)→GREEN. 구현 뒤 같은 시험이 실제 NaN(숫자+문자열 열)을 통과하는 입력으로 200·null·NaN 토큰 부재·NaN-free 불변(4) 전부 단언 |
| 004 결측 칸 `–`·transparent·열 유지 | PASS [불변] | RED 없음(정상). ThemeRankingTable.test.tsx 신규 2건 포함 4 files 47 passed |
| 005 정렬 결측 뒤로 | PASS | RED([A,B,D,C] 형태)→GREEN. 내림·오름 4조합 단언 |
| 006 타입·열 구성 | PASS | typecheck exit 0(기준선 0, 델타 0), lint 47(기준선 47, 델타 0), COLUMNS에 3일·모멘텀 열 존재(grep :19-20), themes.ts 3 필드 nullable(grep :11·:12·:15) |
| 007 topItems 매핑 | PASS | RED(KeyError)→GREEN. 테마 18·149 이름 3개·순서 일치 단언 |
| 008 빈 대표종목 결측 | PASS | RED→GREEN. `[]`·키 없음·null 세 가지 모두 None, `""` 금지 |
| 009 두 응답 대표종목 | PASS | RED(1·2)→GREEN. DataFrame 단계(178/301 채움·402 pd.isna) + JSON 단계(178 "KBI메탈"·402 null·NaN 토큰 없음) 두 모드 동일 |
| 010 화면 그대로 렌더 | PASS [불변] | 통과가 정상(Q4=A) |
| 011 건드리지 않은 값·호출 수 | PASS | 3파일 전체 39 passed — 기존 시험 전부 통과, 상위 N 구성 불변 단언 포함 |
| 012 낡은 캐시 | PASS | RED(v1 히트·v2 미스 반전)→GREEN. 픽스처·단언 `'v1'`→`'v2'` 갱신, `'v0'` 불일치 사례 유지 |
| 013 수동 갱신 설계 | PASS | `git diff BASE -- ThemeAnalysis.tsx \| grep setInterval\|setTimeout\|ttl\|expire` → 출력 없음. 기존 캐시 시험 전부 통과 |
| 014 라이브 프로브 | PASS | GET 2회(1.2초 간격) `PROBE PASS` — pageSize=3·50 모두 키 7개 동일, topItems 3개 (증거: ac_ttf_014_probe.txt) |
| 015 범위 점검 | PASS | (1) 허용 밖 변경: 출력 없음. (2) 금지 경로(V1·MetricCell·t36 소유 3파일): 출력 없음. (3) 미커밋 SPEC 밖 변경: `.moai/reports/session-40f14358-….md` 1건 — **세션 시작 전부터 있던 런타임 세션 리포트**(다른 세션 id, 본 작업 미관여)로 범위 이탈이 아니라 런타임 잡음이다 |

### 빈 결과 가장자리 경우 [관측]

`_empty_result`(service.py:185-197)의 응답(themes·strong_themes 빈 배열)을 받아도 프론트가 오류 없이 빈 표를 그린다 — mockOkResponse(themes: [])로 도는 기존·신규 시험 전부 통과(47 passed)가 그 관측이다. service.py는 고치지 않았다.

### 리더 카드 지시 이행 확인

- 수정 금지 파일(`service.py`, `three_day.py`, V1 `backend/services/naver_theme/**`, `MetricCell.tsx`, t36 소유 3파일): AC-015 (2)로 출력 없음 확인
- 네이버 호출: 프로브 GET 2회뿐(AC-014) — 구현·검증은 전부 픽스처·모킹
- 테마 캐시 파일 쓰기: 없음(운영 DB·캐시 미접촉)
- E1·E3 사소한 결함: 사용자 결정대로 고치지 않음
- 하위 에이전트: 사용하지 않음(컨텍스트 사망 전례 회피 + 카드 지시)

## §E.3 Run-phase Audit-Ready Signal

```yaml
run_status: audit-ready
run_complete_at: 2026-12-02
run_commit_sha: 6c4ade7
ac_matrix: "15/15 PASS (§E.2 판정 매트릭스)"
red_observed: "backend 7건·frontend 4건 (구현 전 캡처 — red_backend_all.txt, red_frontend.txt)"
green_observed: "backend 39 passed / frontend 47 passed / typecheck 0 / lint 47(기준선 동일)"
regression_delta: "§E.2 M0 기준선 대비 — 최종 비교는 아래 '최종 회귀 비교' 절"
verify_evidence: .moai/state/verify/dfd6e3c5/
```

### 최종 회귀 비교 (구현 후, run 커밋 6c4ade7 작업트리)

| 검증 | 기준선(M0) | 최종 | 판정 |
|---|---|---|---|
| 전체 `tests` | 1197 passed, 0 failed | **1205 passed, 0 failed** (+8 = 신규 시험 8건 정확히) | 실패 집합 양쪽 모두 빈 — 동일 |
| 전체 `backend/tests` | 4 failed, 724 passed, 58 errors | **4 failed, 724 passed, 58 errors** | FAILED/ERROR 이름 목록 diff → **IDENTICAL**(기존 결함만, 신규 없음) |
| 프론트 ThemeAnalysis | 41 passed | **47 passed** (+6 신규) | GREEN |
| 프론트 전체 스위트 | (미실행) | **917 passed, 1 file failed** — 그 1개는 `e2e/preset-flow.spec.ts` 수집 오류(Playwright describe — 리더가 예고한 기존 문제, 본 변경과 무관) | 기존 문제만 |
| typecheck | 오류 0 | **오류 0** | 델타 0 |
| lint | 47 (45 errors, 2 warnings) | **47 (45 errors, 2 warnings)** | 델타 0 |

증거: `baseline_tests_full.txt`·`baseline_backend_tests_full.txt`·`final_tests_full.txt`·`final_backend_tests_full.txt`·`final_frontend_full.txt`·`baseline_lint.txt` (`.moai/state/verify/dfd6e3c5/`)

## §E.4 Sync-phase Audit-Ready Signal

```yaml
sync_status: complete
sync_at: 2026-12-02
sync_commit_sha: 805412f   # run_commit 6c4ade7 이후 — 자기 SHA 참조 불가로 pending-backfill로 썼다가 이 커밋에서 기록
changelog: "CHANGELOG.md [Unreleased]에 Fixed 항목 추가(카드 t14·t15 표기, 2026-12-02) — 직전 중복 grep 0건 확인"
status_transition: "in-progress → implemented → completed (단일 sync 커밋에 병합)"
spec_lint_after: "moai spec lint — sync 커밋 후 재실행, 오류 0 (§E.2 M0 결과와 동일 판정)"
three_phase_close: "plan(audit-ready) → run(audit-ready) → sync(complete) — 카드 t14+t15 하나의 SPEC으로 종료"
```

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
