# SPEC-VALUE-LEADERS-001 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

```yaml
plan_status: audit-ready
plan_complete_at: 2026-12-02
tier: L
spec_version: "0.3.1"
artifacts: [spec.md, plan.md, acceptance.md, design.md, research.md, progress.md]
card: t34
bundle: S1
base_sha: 3a14f75
open_decisions: []
resolved_decisions:
  ids: [D-1, D-2, D-3, D-4, D-5, D-6, D-7, D-8, D-9, D-10, D-11, D-12, D-13]
  choice: "A (all 13)"
  resolved_at: 2026-12-02
  source: "사용자 답변(리더 경유)"
  recorded_in: "plan.md §G 확정된 결정"
audit_history:
  - review: .moai/specs/SPEC-VALUE-LEADERS-001/plan-audit.md
    spec_version: "0.1.0"
    verdict: FAIL
    score: 0.80
    addressed_in: "0.2.0"
  - review: .moai/specs/SPEC-VALUE-LEADERS-001/plan-audit.md (2회차 절)
    spec_version: "0.2.0"
    verdict: FAIL
    score: 0.86
    addressed_in: "0.2.1"
  - review: .moai/specs/SPEC-VALUE-LEADERS-001/plan-audit.md (3회차 절)
    spec_version: "0.3.0"
    verdict: PASS
    score: 0.92
    minor_debts: [O1, O2, O3, O4]
    addressed_in: "0.3.1"
```

plan-audit 1회차는 0.1.0에 대해 FAIL(0.80)이었고 0.2.0에서 결함 D2~D17을 반영했다. 2회차는 0.2.0에 대해 FAIL(0.86)이었고 0.2.1에서 acceptance.md의 결함 N1~N4를 반영했다. 1회차 결함 D1(미해결 결정 표지)은 0.3.0에서 해소됐다. 2026-12-02 사용자 답변(리더 경유)으로 결정 13건(D-1~D-13)이 모두 A안으로 확정됐고, plan.md §G를 "확정된 결정"으로 다시 썼으며 spec.md·acceptance.md·design.md·research.md의 조건부 문안을 확정안으로 정리했다. 3회차는 0.3.0에 대해 PASS(0.92)였고 선택 결함 O1~O4를 남겼다. 사용자가 run 단계를 승인했다(리더 경유). 0.3.1에서 O1~O4와 카드 지시(수정 금지 파일, `market.ts` 블록 제한)를 반영했다. 3회차 판정은 0.3.0 문안에 대한 것이며, 0.3.1 변경분(spec.md REQ-VLD-016과 HISTORY, acceptance.md AC-VLD-013·016·§5, plan.md·design.md·research.md 문구)은 그 판정 뒤에 생겼다. 변경분만 범위로 하는 확인을 거치는 편이 안전하다. Tier L 통과 기준은 0.85다.

## §E.2 Run-phase Evidence

증거 원문 디렉터리: `.moai/state/verify/0c8828ef-t34/` (git 추적 밖). 인터프리터는 모두 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`(아래 `PY`), 작업 디렉터리는 워크트리 루트, `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`는 매 실행 `mktemp -d`로 격리했다.

### M0 — 회귀 기준선과 응답 기준선 (기준 SHA afdb611, 운영 코드 변경 0줄)

- 회귀 기준선 (`baseline-tests.txt`, `baseline-backend.txt`):
  - `PY -m pytest tests -q` → `1093 passed, 1 skipped, 95 deselected, 1 xpassed in 97.68s`
  - `PY -m pytest backend/tests -q` → `4 failed, 717 passed, 4 skipped, 1 warning, 58 errors in 33.26s`
    - 실패·오류 62건 목록은 `baseline-backend-failset.txt`. 오류 58건은 `backend/main.py:23`의 `ImportError: cannot import name 'get_sector_registry'`다. 원인은 `backend/tests/test_ai_report_service.py:42`가 `sys.modules["my_chart.registry"]`를 `SimpleNamespace` 스텁으로 바꾼 채 되돌리지 않는 것이다(기존 결함, 이 SPEC 범위 밖).
- 응답 기준선 캡처 직전 상태: `git rev-parse HEAD` → `afdb611bca573e266dcee86e190bc8d803b904d7`, `git status --short` → `.moai/state/session-memo.md`(M), `.moai/harness/`·`.moai/lessons-inbox.jsonl`·`.moai/logs/`(??), `scripts/spec_checks/capture_value_leaders_baseline.py`(??, 이 스크립트 자신). 운영 코드 변경 0줄.
- 명령: `PY scripts/spec_checks/capture_value_leaders_baseline.py --out .moai/state/verify/0c8828ef-t34/value-leaders-baseline` → 종료 코드 0 (`capture-output.txt`)

```
backend 패키지 경로: /Users/byunjungwon/orca/workspaces/my_chart/t34/backend
base_sha: afdb611bca573e266dcee86e190bc8d803b904d7
  200  screen-default.json
  200  sectors-ranking-all-1m.json
  200  sectors-ranking-all-1w.json
  200  sectors-ranking-all-3m.json
  200  sectors-ranking-kosdaq-1m.json
  200  sectors-ranking-kosdaq-1w.json
  200  sectors-ranking-kosdaq-3m.json
  200  sectors-ranking-kospi-1m.json
  200  sectors-ranking-kospi-1w.json
  200  sectors-ranking-kospi-3m.json
  200  stage-overview-all.json
  200  stage-overview-kosdaq.json
  200  stage-overview-kospi.json
  MANIFEST.json
  sha256 registry.xlsx: f2266584596f0f9768ad90aeaf8452aeb6f6cd16146ef832d43c7717a4351a98
  sha256 daily.db: 2ed65078be96dcad44f2cebd36b62e8f5ff9aa2e4b5babd9cd9568e8964b3692
  sha256 weekly.db: f89f027ab7ca748d380968abb83f83e7407951c13673e7ccf363e8cb0b2b4002
```

- 스크립트는 운영 경로 차단(`sqlite3.connect` 기록 중 `Output`·`stock_data_` 0건, 기록 1건 이상)과 레지스트리 고정(`pandas.read_excel` 기록 중 운영 섹터맵 0건, 픽스처 1건 이상)을 통과해야만 파일을 쓴다. 비교 테스트는 이 모듈을 파일 경로로 불러와 같은 경로 고정 목록·요청 목록·단언을 그대로 쓴다.

### M3 — 전환 알림 거래대금 조건 RED (AC-VLD-014·015, 수정 전 코드)

- 상태: HEAD `9f9bfd8`, 운영 코드 변경 0줄(`git status --short`에 새 테스트 파일 `tests/test_sector_transition_tv_baseline.py`만 추가).
- 명령: `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) PY -m pytest tests/test_sector_transition_tv_baseline.py -q -rA -p no:cacheprovider` → 종료 코드 1 (`m3-red.txt`)
- 재현 테스트 실패 원문 — 단언 (1)은 통과하고 (2)에서 실패한다. S는 다른 신호 3개로 목록에 있으나 거래대금 신호가 없다:

```
        assert "S" in strong, f"(1) S 가 emerging_leaders 에 없다: {strong}"
>       assert _STRONG in strong["S"], f"(2) S 신호에 거래대금 강세가 없다: {strong['S']}"
E       AssertionError: (2) S 신호에 거래대금 강세가 없다: ['순위 6단계 상승 (8위 → 2위)', 'RS 평균 15.0pt 상승', 'Stage 2 비율 20.0%p 상승']
```

- 요약 원문:

```
PASSED tests/test_sector_transition_tv_baseline.py::test_fixture_reaches_tv_block
PASSED tests/test_sector_transition_tv_baseline.py::test_tv_ratio_boundaries[ratio_1_49]
PASSED tests/test_sector_transition_tv_baseline.py::test_short_week_makes_no_fake_signal
PASSED tests/test_sector_transition_tv_baseline.py::test_membership_follows_registry_not_weekly_meta
PASSED tests/test_sector_transition_tv_baseline.py::test_insufficient_grid_dates
PASSED tests/test_sector_transition_tv_baseline.py::test_insufficient_no_daily_db
PASSED tests/test_sector_transition_tv_baseline.py::test_insufficient_empty_baseline_week
PASSED tests/test_sector_transition_tv_baseline.py::test_insufficient_zero_baseline
FAILED tests/test_sector_transition_tv_baseline.py::test_tv_spike_raises_strength_signal
FAILED tests/test_sector_transition_tv_baseline.py::test_tv_drop_raises_weakness_signal
FAILED tests/test_sector_transition_tv_baseline.py::test_tv_ratio_boundaries[ratio_1_50]
FAILED tests/test_sector_transition_tv_baseline.py::test_tv_ratio_boundaries[ratio_0_50]
FAILED tests/test_sector_transition_tv_baseline.py::test_exception_is_logged_and_other_signals_kept
5 failed, 8 passed, 1 warning in 9.60s
```

- 해석: 안내 테스트는 통과한다(수정 전 블록이 `compute_sector_bubble`로 S의 값을 예외 없이 얻는다, U(all)에 s1·s2가 있다). 재현 테스트는 acceptance.md가 요구한 모양("S는 있으나 거래대금 신호가 없음")으로 실패한다. 원인은 기준값이 현재값과 같아(`prev_tv_by_name = current_tv_by_name`) 비율이 늘 1.0인 것이다. 015a~d와 014b(1.49)·014c·014d는 "신호가 없어야 한다"는 단언이라 수정 전에도 통과한다. 015e는 경고 로그가 없어 실패한다(모듈 로거 없음).
- 첫 실행에서 안내 테스트가 `_valid_universe`를 고정 전에 import해 워크트리 `Input/` 섹터맵을 읽은 것을 로그로 발견했다. 모듈 속성으로 부르도록 고친 뒤 위 실행의 포착 로그는 0건이다.

### M3 — 수정 후 GREEN

- 수정: `sector_advanced.py`에 모듈 로거와 `_sector_tv_ratios`(일봉 `Name, Date, VolumeWon`만 조회, 격자 `dates[-6:]`, 구성원 = `sector_metrics.compute_group_universe(…, G6)`)를 더하고 조건 4를 비율 R로 바꿨다. 순위 비교용 `grid.dates[-5:]`는 그대로다. `compute_sector_bubble` 독스트링 561-562행은 "전환 알림도 더 이상 쓰지 않음"으로 고쳤고 함수는 남겼다. `sector_metrics.py`에는 공개 함수 `compute_group_universe`만 더했다(기존 함수 본문 변경 0줄).
- 명령: `… PY -m pytest tests/test_sector_transition_tv_baseline.py tests/test_sector_transitions_rank_alignment.py -q -rA -p no:cacheprovider` → 종료 코드 0 (`m3-green.txt`): `18 passed, 1 warning in 9.98s`. 포착된 WARNING은 015e의 의도된 1건뿐이다: `WARNING  my_chart.analysis.sector_advanced:sector_advanced.py:1102 섹터 전환 알림 거래대금 조건을 건너뛴다 — OperationalError: no such table: stock_prices`
- AC-VLD-015 명령: `… -k "insufficient or exception"` → `5 passed, 8 deselected, 1 warning in 9.72s`
- AC-VLD-013b 일부와 관련 회귀: `… PY -m pytest backend/tests/test_sector_advanced.py tests/test_market_api.py tests/test_ac_sag_029_trading_value.py tests/test_m6_gap_closure.py -q` → `79 passed, 1 warning in 28.29s`
- AC-VLD-003 두 번째 grep: `grep -nE "^\s+[^#]*compute_sector_bubble\(" my_chart/analysis/sector_advanced.py` → 출력 0줄, 종료 코드 1

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
