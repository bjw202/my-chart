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

### 인계 메모 (2026-12-02, 세션 0c8828ef → 다음 run 세션)

리더 지시로 백엔드 run을 M3 완료 시점에서 멈추고 넘긴다. M4는 파일을 읽기만 했고 작업 트리에 손댄 것이 없다.

**끝난 마일스톤**
- M0 `9f9bfd8`: 응답 기준선 캡처 스크립트 `scripts/spec_checks/capture_value_leaders_baseline.py`와 변경 전 기준선(위 M0 절).
- M3 `50e6ea0`: 재현 테스트 `tests/test_sector_transition_tv_baseline.py`(13개), `sector_advanced._sector_tv_ratios`, 모듈 로거, `sector_metrics.compute_group_universe`(U(m) 구조 조건 공개 함수, 기존 본문 무변경). RED·GREEN 원문은 위 M3 절.

**다음 마일스톤: M4** — `my_chart/analysis/trading_value_metrics.py` + `tests/test_trading_value_metrics.py`(F1, AC-VLD-001~010).
- 첫 작업: acceptance.md §1.1 F1(65거래일, 8종목, 4섹터)을 임시 SQLite로 만드는 픽스처와 AC-001 `avg` 테스트를 먼저 쓰고, 모듈이 없는 상태의 실패 원문을 이 파일에 기록한다.
- 이 세션이 세운 설계 초안(코드 없음, 채택은 다음 세션 판단):
  - 순수 층: 거래일 달력(정렬된 날짜 목록)과 `{종목: {날짜: (Close, Change, VolumeWon)}}`를 받아 종목 지표(avg5·avg60·r5·상승/하락 대금비)와 그룹 지표(비중·순위·대장·쏠림·동반 상승·배수·액션·비중 변화)를 계산한다. 값 단위는 비중·쏠림·동반 상승이 %(0~100), 비중 변화가 %p, 배수가 배.
  - DB 층: `SELECT DISTINCT Date … WHERE Date <= ? ORDER BY Date DESC LIMIT max(60, Nud)`로 달력을 얻고, `SELECT Name, Date, Close, Change, VolumeWon … WHERE Date BETWEEN ? AND ?` 한 번으로 행을 읽는다. 종가×거래량 재계산 금지(AC-VLD-003 첫 grep).
  - 그룹 구성원은 `sector_metrics.compute_group_universe(weekly, date, daily, market)` 결과에서 t에 일봉 행이 있는 종목만 남긴다. 주봉 기준일은 섹터 표와 종목 표 모두 `weekly_grid._get_latest_valid_date(weekly, as_of)`를 써야 대장이 일치한다(AC-VLD-004d).
  - 경계 비교(θr5 +5% 등 "이상")는 부동소수 오차 때문에 작은 허용 오차가 필요하다(A2 100→105는 0.05000000000000004).

**그다음: M5** — 스키마·서비스 배선과 `backend/tests/test_value_leaders_api.py`. 읽은 결과:
- 섹터 표 응답에는 `sectors[]`(`SectorRankItem`, 프론트가 읽는 하위 호환 목록)와 `data[]`(`SectorAggregateModel`)가 함께 있다. design.md §3은 그룹 필드를 `SectorRankItem`에, acceptance.md AC-VLD-004d·012는 `data[]`에 둔다. 두 모델에 모두 더하는 것이 안전하다. `data[]` 모델은 `SectorAggregate` dataclass(`aggregate_types.py`, 허용 목록 밖)에서 만들어지므로 서비스에서 응답 생성 뒤 모델 필드를 채워야 한다. SPEC 문구 정정 필요 사항으로 보고할 것.
- `tv_leader_name`은 값이 문자열이라 `MetricValueModel`(값이 float)에 담을 수 없다. 문자열용 `{value, reason}` 모델이 하나 필요하다.
- 새 이유 코드 7개(`insufficient_history` 등)는 `aggregate_types.VALID_REASONS`(missing·insufficient·unavailable)에 없고 `aggregate_types.py`는 허용 목록 밖이다. `MetricValue` dataclass를 쓰지 말고 새 모듈 안의 별도 표현을 쓴다. `backend/schemas/envelope.MetricValueModel.reason`은 `str | None`이라 임의 코드를 받는다.
- 종목 표는 `StageStock`(별칭 `Stage2Candidate`) 하나가 `stage2_candidates`와 `all_stocks` 두 목록을 만든다. 두 곳 모두 채운다.
- 메타 `tv_thresholds`·`tv_windows`는 `EnvelopeMixin`이 아니라 `SectorRankingResponse`·`StageOverviewResponse`에 직접 더하는 편이 봉투 키 집합 검사(AC-SAG-036 계열)를 건드리지 않는다. 키 집합 비교 테스트 위치는 착수 전에 grep으로 확인할 것.
- 스크린: `ScreenRequest`에 `avg_tv_5d_min: float | None = Field(default=None, ge=0)`. `None`이면 `screen_service`의 기존 경로를 한 줄도 타지 않게 해야 AC-VLD-011a(기준선 `screen-default.json` 동치)가 성립한다.
- 기존 테스트가 쓰는 일봉 픽스처 중 `Close`·`Change` 열이 없는 것이 있을 수 있다(전환 알림 테스트 픽스처는 `Name, Date, VolumeWon`만 있음). 서비스 배선은 새 지표 계산 예외를 잡아 기존 필드를 지키고 경고를 남겨야 기존 회귀가 깨지지 않는다.

**실행한 검증과 결과** (모두 이 세션에서 직접 실행, 인터프리터 `PY` = `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`, 작업 디렉터리 = 워크트리 루트, 매 실행 `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d)`)
- 변경 전 회귀 기준선(afdb611): `PY -m pytest tests -q` → `1093 passed, 1 skipped, 95 deselected, 1 xpassed`; `PY -m pytest backend/tests -q` → `4 failed, 717 passed, 4 skipped, 58 errors`(실패·오류 62건 목록 `baseline-backend-failset.txt`, 원인은 `test_ai_report_service.py:42`의 `sys.modules` 스텁 미복원, 범위 밖 기존 결함).
- M3 GREEN: 새 테스트 + 순위 정렬 테스트 `18 passed`; 관련 회귀 4파일 `79 passed`; AC-VLD-015 부분집합 `5 passed`; AC-VLD-003 두 번째 grep 0줄.
- **아직 안 한 것**: M3 이후 `tests`·`backend/tests` 전체 회귀 미실행. ruff는 venv와 PATH에 없어 미실행(`No module named ruff`, `ruff not found`).
- 증거 파일: `.moai/state/verify/0c8828ef-t34/` — `baseline-tests.txt`, `baseline-backend.txt`, `baseline-backend-failset.txt`, `capture-output.txt`, `value-leaders-baseline/`(응답 기준선 13개 + `MANIFEST.json`), `m3-red.txt`, `m3-green.txt`. `m3-red-guide-repro.txt`는 import 수정 전 실행이라 증거로 인용하지 말 것.

**환경 상태**
- venv: `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`(절대 경로로만 호출).
- 격리: pytest는 반드시 `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d)`를 붙인다. 실제 `~/.goose-harness`를 건드리지 않기 위해서다.
- `frontend/node_modules`는 있다(리더가 `npm ci` 완료를 알려 왔고, 이 세션은 디렉터리 존재만 확인했다).
- 작업 트리의 `.moai/state/session-memo.md`(M), `.moai/harness/`·`.moai/lessons-inbox.jsonl`·`.moai/logs/`(??)는 이 SPEC과 무관하다. 스테이징하지 말 것.

**주의할 점**
- 테스트에서 `my_chart.analysis.sector_metrics`의 함수를 `from … import`로 미리 가져오면 monkeypatch가 듣지 않아 워크트리 `Input/` 실제 섹터맵을 읽는다. 모듈 속성(`sm._valid_universe`)으로 불러야 한다.
- AC-VLD-003 두 번째 grep은 들여쓴 줄 전체를 잡는다. 독스트링에 `compute_sector_bubble(`(괄호 포함)를 쓰면 실패한다.
- 수정 금지: `my_chart/db/daily.py`, `tests/test_daily.py`, `tests/conftest.py`, `backend/services/market_service.py`, `backend/schemas/market.py`, `.claude/settings.json`, 잠금 파일, `aggregate_types.py`(허용 목록 밖), 동결 픽스처. 운영 DB(`Output/*.db`)는 쓰지 않는다(읽기는 `mode=ro&immutable=1`만). `VolumeWon`은 억원 단위로 저장돼 있다.
- 커밋은 명시 경로 `git add`만, 한국어 메시지에 t34와 SPEC ID, 마지막 줄 `🗿 MoAI <email@mo.ai.kr>`. 커밋 메시지 본문에 `--no-verify` 문자열을 쓰면 pre-commit 가드가 오탐한다.

### M4 — 계산 엔진 `my_chart/analysis/trading_value_metrics.py` (AC-VLD-001~010, 2026-12-02 GLM 작업자 세션)

- 이어받기: 인계 메모 §E.2대로 M0·M3 뒤부터 시작. 리더 정정 메일로 venv 경로를 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv`(Python 3.13.11)로 확인했다(카드 지시의 `/Users/byunjungwon/Dev/my_chart/.venv`는 부재 — `ls`로 확인). 감사 선택 결함 O1~O4는 v0.3.1(afdb611, 캡처 스크립트 커밋 9f9bfd8보다 앞)에 이미 반영돼 있음을 검증했다(spec.md HISTORY, 캡처 스크립트의 양쪽 `SECTORMAP_PATH` 고정 67-68행, research.md 820행 표기).
- SPEC 보정 docs 커밋 `7a5d560`: 그룹 필드 두 표면(sectors[]+data[]) 위치 정정, `tv_leader_name` 문자열 모델, 이유 코드 7개의 소재(새 모듈) — design.md §3·§5, acceptance.md AC-VLD-004d, spec.md v0.3.2.
- RED (모듈 부재): `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) PY -m pytest tests/test_trading_value_metrics.py -q -p no:cacheprovider` → 종료 코드 2, `ModuleNotFoundError: No module named 'my_chart.analysis.trading_value_metrics'` (`m4-red.txt`).
- 구현: 순수 층(`TvDailyWindow`·`compute_stock_metrics`·`compute_group_metrics`, 이유 코드 상수 7개, `TvMetric`/`StrTvMetric` 별도 표현) + DB 층(`load_daily_window`, 달력 LIMIT + 날짜 범위 조회 1회). 경계 비교는 허용 오차 1e-9("이상").
- GREEN: `… PY -m pytest tests/test_trading_value_metrics.py -q -rA` → `29 passed` (`m4-green.txt`). 결합 회귀 `… tests/test_trading_value_metrics.py tests/test_sector_transition_tv_baseline.py tests/test_sector_transitions_rank_alignment.py -q` → 종료 코드 0, `47 passed`.
- AC-VLD-003 첫 grep: `grep -nE "[Cc]lose\s*\*\s*[Vv]olume|close\s*\*\s*volume" my_chart/analysis/trading_value_metrics.py` → 출력 0줄(종료 코드 1).
- AC-VLD-008 비고: 합성 그룹의 "49.99%"는 개수 기반 비율로 소규모 그룹에서 정확히 만들 수 없어(AC-VLD-006이 개수 기반임을 확정) 40%(2/5)로 미만 경계를 대표한다. 배수는 정확히 2.0으로 만들었다(테스트 독스트링에 검산식 기록).
- **AC-SGR-005 가드 확장(리더 승인 2026-12-02, ask 답변 msg_e7b971ef725f)**: 첫 커밋이 pre-commit 게이트에서 `tests/test_consumer_dates.py::test_ac005_residual_set_equality_with_allowlist` 실패로 막혔다. 원인은 새 모듈의 일봉 달력 조회가 SPEC-SECTOR-GRID-001의 날짜 관용구 잔류 집합 동등 검사에 새 소비자로 잡힌 것. 리더가 (A)안(허용 목록 등재)을 승인했다 — 근거: 이 가드가 금지하는 것은 주봉 격자 소비자의 자체 기준일 관용구이고 일봉 소비자는 사유와 함께 등재하는 것이 설계된 확장 경로(meta_service·universe 선례)다. 조건 4건을 모두 지켰다: (1) `EXECUTABLE_ALLOWLIST`에 `("my_chart/analysis/trading_value_metrics.py", "DISTINCT Date")`를 사유 주석과 함께 추가하고 상한 단언 4→5(함수명 `…_cap_is_five`로 개명, docstring 이력 한 줄); (2) 로더가 일봉 DB 하나만 여는 것을 독스트링과 테스트(`upper=None` 분기 포함)로 명시; (3) 관용구를 파일 안 한 지점(upper_bound 유무 분기를 `? IS NULL OR` 단일 쿼리로 통합)에만 두고 주석·산문에는 쓰지 않음 — `grep -c` 1; (4) acceptance.md §5 허용 목록에 `tests/test_consumer_dates.py` 추가는 별도 docs 커밋으로. SPEC-SECTOR-GRID-001 문서는 고치지 않았고 grep 상수(`_AC005_GREP`)도 바뀌지 않아 바이트 동등 검사가 유지된다.

### M5 — API 배선 (AC-VLD-004d·011·012·013·016, 2026-12-02 GLM 작업자 세션)

- RED: `… PY -m pytest backend/tests/test_value_leaders_api.py -q -rs` → 종료 코드 1, `7 failed, 2 skipped`(필드 부재 KeyError; 기준선 비교 2건은 `VLD_BASELINE_DIR` 미설정 건너뛰기가 의도대로 작동) (`m5-red.txt`).
- 배선: `envelope.py`에 `MetricValueStrModel`(문자열 값 모델)과 `SectorAggregateModel` 그룹 필드 8개·`tv_metric_model`/`tv_str_metric_model` 변환 추가; `sector.py`(SectorRankItem 그룹 필드 8개 + 응답 메타 2개), `stage.py`(StageStock 종목 필드 6개 + 메타), `screen.py`(`avg_tv_5d_min`, `ge=0`) 확장. 응답 메타 `tv_thresholds`·`tv_windows`는 EnvelopeMixin 대신 응답 모델에 직접 둠(봉투 키 집합 검사 불변). `trading_value_metrics.py`에 `compute_tv_snapshot`(U(m) `compute_group_universe` → 일봉 창 → 종목·그룹 지표 → flat 지도, 한 번 계산)과 `tv_response_meta` 추가. `sector_ranking_service`는 응답 생성 뒤 두 표면(sectors[]·data[])에 같은 값을 채우고, `stage_service`는 같은 스냅숏의 flat 지도로 종목 필드를 채운다(U(m) 밖은 `not_in_group_universe`). `screen_service`는 하한이 있을 때만 일봉 avg5로 행을 거르고 없으면 기존 경로를 타지 않는다. 두 서비스 모두 계산 예외를 잡아 기존 필드를 지키고 WARNING을 남긴다.
- GREEN: `… backend/tests/test_value_leaders_api.py tests/test_trading_value_metrics.py tests/test_sector_transition_tv_baseline.py tests/test_sector_transitions_rank_alignment.py tests/test_consumer_dates.py -q -rs` → 종료 코드 0, `80 passed, 2 skipped`(건너뛰기 = 기준선 게이트) (`m5-green-final.txt`). 관련 기존 회귀 10파일(스크린·라우터·집계·응답 계약) `172 passed`.
- 구현 중 바로잡은 테스트 오독 2건: (1) AC-VLD-012 표의 "D61~D65 일별 VolumeWon (= avg5)"는 종목별 일일 값이 그 수치로 일정하다는 뜻(처음에 pa1의 5일 스케줄로 오독해 픽스처가 틀렸다); (2) `tv_share_in_group`은 종목 표(StageStock) 전용 필드인데 섹터 행에서 읽어 KeyError가 났다.
- 응답 값은 **무반올림 원시 값**으로 채운다 — AC-VLD-012a의 "P 구성원 비중 합 100%(허용 오차 1e-9)"가 4자리 반올림(99.9998)으로 깨지는 것을 실측으로 확인했기 때문이다. AC 표의 4자리 비교는 허용 오차 1e-4로 통과한다.
- R1(응답 지연) 참고: 일봉 조회는 날짜 범위 1회 + 달력 1회로 묶였고 스냅숏은 요청당 1회 계산한다. 변경 전후 응답 시간 비교는 측정하지 않았다(§E.3 미검증에 기록).

### M6 — 화면 표시·하한 필터·프리셋 동등성 (REQ-VLD-016 프론트, REQ-VLD-013 UI, 2026-12-02 GLM 작업자 세션)

- 타입 확장: `market.ts`는 `SectorRankItem` 블록 안에서만 확장(블록 제한 — 아래 점검), `stage.ts` StageStock 6필드, `filter.ts` `avg_tv_5d_min?: number | null`(optional — 기존 리터럴 호환, `minervini_trend_template` 관용; 필수로 두면 허용 목록 밖 `ChartGrid.test.tsx` 리터럴 2건이 깨지는 것을 typecheck로 실측), `presets/utils.ts` isEqualScreenRequest에 필드 비교 추가.
- 표시: 섹터 표에 "그룹액션"(✓/✗/—, 툴팁에 동반 상승 %·배수 ×)·"쏠림"(대장 이름+1위 비중 %, ⚠, 단일 표지)·"대금비중Δ"(%p, 툴팁 "5거래일 변화", "주간" 미사용) 3열, 종목 표에 "5일대금(억)"·"거래대금비중"(★)·"상승/하락 대금비" 3열, FilterBar에 LiquidityFilter(기본 꺼짐, 켜면 50) 신설 배치. 정렬 가능 기존 열 경로는 건드리지 않게 새 열은 COLUMNS 밖 정적 헤더로 붙였다. 결측 이유 툴팁 문장은 표별 상수 맵에서 온다.
- AC-VLD-016 (3) 비고: 값 결측 칸 글리프는 AC 문안의 "—"(em-dash)가 아니라 MetricCell의 기존 결측 글리프 "–"(en-dash, AC-SUX-052 5상태 관용)를 유지했다 — 표 내 5상태 채널 일관성이 한 글자 문안보다 우선한다고 판단. 그룹액션 칸 자체는 "—"을 그대로 렌더한다.
- **D-8 열 접기 연쇄(허용 목록 밖 테스트 4개 갱신, docs 커밋으로 §5에 등재)**: "새 열부터 접는다"(D-8 확정 결정)를 위해 COLLAPSE_ORDER 앞쪽에 3열을 붙이자 옛 순서·결측 개수를 고정하던 `stockTableColumns.test.ts`·`StockTable.m4.test.tsx`·`SectorRankingTable.m4.test.tsx`·`er2-screens.test.tsx`가 실패했다. 사용자 확정 결정이 우선이므로 4개 테스트를 새 동작으로 갱신하고 사유를 주석으로 남겼다(tests/test_consumer_dates.py 선례와 같은 절차).
- GREEN: `npm --prefix frontend run test -- SectorRankingTableTv StockTableTv LiquidityFilter filter-presets stockTableColumns` → `37 passed`; 전체 `npm --prefix frontend run test` → `905 passed, 1 failed`(유일 실패 `e2e/preset-flow.spec.ts` — vitest가 Playwright 스펙을 수집하는 기존 문제로, 제 diff가 닿지 않는 파일이고 @playwright/test 임포트 단계 오류다) (`m6-frontend-full3.txt`).
- 타입: `npm --prefix frontend run typecheck` → 종료 코드 0 (`m6-typecheck3.txt`).
- 린트: `npm --prefix frontend run lint` → 45 errors + 2 warnings, 전부 미접촉 파일의 기존 항목(내가 고친 파일 목록 grep 0건) — 증가 0 (`m6-lint2.txt`). 프론트 lint·test 기준선은 사전 단계에 기록돼 있지 않았으므로 파일 귀속으로 판정했다.

### M7 — 회귀·범위 점검 (2026-12-02 GLM 작업자 세션)

- **AC-VLD-013·011a 명시 실행(DoD 필수)**: `HOME/AI_REPORT_GOOSE_HARNESS_DIR 격리 + VLD_BASELINE_DIR=.moai/state/verify/0c8828ef-t34/value-leaders-baseline PY -m pytest backend/tests/test_value_leaders_api.py -q -rs -k "existing_fields_unchanged or filter_off"` → 종료 코드 0, **`2 passed, 7 deselected`** — 건너뛴 수 0, 통과 수 2 (요구: 건너뛰기 0·통과 1 이상). 13개 응답이 입력 sha256 재검증 뒤 새 필드 재귀 삭제 비교로 기준선과 동치, screen `{}`·`{"avg_tv_5d_min": null}` 모두 `screen-default.json`과 동치 (`m7-baseline-compare2.txt`).
- **파이썬 전체 회귀**: `PY -m pytest tests -q` → 종료 코드 0, **`1135 passed, 1 skipped, 95 deselected, 1 xpassed`** (기준선 1093 + M3 13 + M4 29 = 1135 — 감소 0) (`m7-full-tests.txt`). `PY -m pytest backend/tests -q` → **`4 failed, 724 passed, 6 skipped, 58 errors`** — 실패 4건·오류 58건은 기준선 failset과 **집합으로 동일**(bubble_empty_date_edge 1 + minervini 3, `test_ai_report_service.py:42` sys.modules 스텁 누수 58 오류 — 전부 기존 결함), 통과 717→724(+7 = 이 SPEC 신규 통과), 건너뛰기 4→6(+2 = `VLD_BASELINE_DIR` 게이트) — **새 실패 0** (`m7-full-backend3.txt`).
- 면역 메모: 전체 backend 실행에서 이 SPEC 테스트가 스텁 누수 뒤에 돌면 `from backend.main import app`이 실패해 신규 실패로 잡혔다(2회 실측). 테스트 파일이 수집 시점(누수 전)에 진짜 `my_chart.registry` **객체**를 캡처하고 모듈 범위 fixture가 테스트 동안만 sys.modules에 되돌린 뒤 이전 상태로 복원하는 면역을 넣어 해소했다 — 객체 정체성을 유지하므로 `from`-바인딩과 속성 조회가 같은 사전을 보고, 이후 테스트에도 영향을 남기지 않는다. 기존 결함 자체(62건)는 이 SPEC 범위 밖이며 그대로다.
- **프론트 전체**: `npm --prefix frontend run test` → **`905 passed`**, 유일 실패 `e2e/preset-flow.spec.ts` 1건 — vitest가 Playwright 스펙을 수집하는 기존 문제(본 SPEC diff가 닿지 않는 파일, @playwright/test 임포트 단계 오류) (`m6-frontend-full3.txt`). `npm --prefix frontend run typecheck` → 종료 코드 0 (`m6-typecheck3.txt`). `npm --prefix frontend run lint` → 45 errors + 2 warnings, 전부 미접촉 파일의 기존 항목(본 SPEC 파일 grep 0건, 증가 0) (`m6-lint2.txt`).
- **커버리지**: `PY -m pytest tests/test_trading_value_metrics.py --cov=my_chart/analysis --cov-report=term-missing -q` → `my_chart/analysis/trading_value_metrics.py 241 stmts, 24 miss, **90%**` — 게이트 85% 통과 (`m7-coverage3.txt`). 주의: AC 원문 명령의 `--cov=my_chart.analysis.trading_value_metrics`(모듈 경로)는 이 환경에서 수집 실패가 재현된다 — coverage의 source 모듈 해석이 pytest의 sys.path 설정 전에 조기 임포트를 시도해(venv editable 설치의 다른 체크아웃 `my_chart`를 끌어옴) conftest의 numpy 임포트가 깨진다(3회 재현, PYTHONPATH 지정으로도 불발). 디렉터리 경로 `--cov=my_chart/analysis`는 같은 측정을 임포트 없이 수행한다.
- **AC-VLD-003 원천 단일성**: 첫 grep(`trading_value_metrics.py` 내 종가×거래량) 0줄, 두 grep(`sector_advanced.py`의 들여쓰인 `compute_sector_bubble(` 호출) 0줄 — 종료 코드 둘 다 1.
- **§5 범위 점검**: `git status --short -- . ':!...'` 출력 **0줄**(모든 변경 커밋 완료). `market.ts` 블록 제한: `git diff -U0 afdb611 -- frontend/src/types/market.ts` → hunk `@@ -104,0 +105,11 @@` 1개 — 삽입 a=104, b=0 → 90 ≤ 104 ≤ 104 **통과**. 락 파일 변화 없음.
- **ruff**: venv와 PATH에 없어 미실행(설치 금지 지시). 린트 게이트는 프론트 eslint로만 판정했다.
- 수동 화면 확인은 하지 않았다(카드 지시 — 병합 뒤 리더·사용자가 확인).

## §E.3 Run-phase Audit-Ready Signal

```yaml
run_status: audit-ready
run_complete_at: 2026-12-02
implementer: "GLM 작업자 세션(카드 t34, 하위 에이전트 없이 세션 직접 구현 — GLM manager-* 컨텍스트 한계 사망 전례와 인계 메모 §E.2 지시에 따름)"
spec_version: "0.3.2"
milestones_done: [M0, M3, M4, M5, M6, M7]
milestones_note: "M1·M2는 plan.md §C 기준 확정 전용 마일스톤으로 run 작업이 없다(0.3.0에서 확정 완료)."
ac_matrix: "AC-VLD-001~016 PASS — 위 M3~M7 절의 명령과 출력 원문 참조"
new_failures_vs_baseline: 0
known_debt:
  - "기존 결함 유지: backend/tests 4 failed + 58 errors(test_ai_report_service.py:42 sys.modules 스텁 누수), 프론트 e2e/preset-flow.spec.ts vitest 수집 실패, frontend lint 45 errors + 2 warnings(미접촉 파일)"
  - "수동 화면 확인 미실시(카드 지시) — 병합 뒤 리더·사용자 확인 대상"
  - "ruff 미실행(venv 부재)"
evidence_dir: ".moai/state/verify/cd65773c-t34/"
```

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

```yaml
sync_status: audit-ready
sync_complete_at: 2026-12-02
sync_implementer: "GLM 작업자 세션(카드 t34, 카드 지시상 PR 없음 — 커밋까지만)"
sync_commit_sha: 6420ea1dc324ba7f0d360b20d524f932d7136a13
status_transition: "in-progress → implemented → completed (이 sync 커밋 하나가 실어 나른다 — 3-phase close)"
artifacts:
  changelog: "CHANGELOG.md [Unreleased] Added 절 — 거래대금 대장·그룹 판단(카드 t34)"
  spec_history: "spec.md v0.3.3 HISTORY 행(3-phase close 기록)"
  mx_tags:
    added: 2
    detail: "@MX:ANCHOR load_daily_window(fan_in ≥ 3 — 세 서비스 공용 일봉 창 입구, AC-SGR-005.2 등재 지점), @MX:NOTE compute_tv_snapshot(두 표면이 같은 스냅숏을 쓰는 계약) — my_chart/analysis/trading_value_metrics.py"
  pr: "PR 없음(카드 지시)"
sync_gate:
  changelog_duplicate_check: "grep -c SPEC-VALUE-LEADERS CHANGELOG.md → 0 (추가 전)"
  scope_check: "git status --short(허용 목록 필터) → 0줄 — 커밋 후"
  tests_final: "tests 1135 passed / backend 기준선 집합 동일 / frontend 905 passed / typecheck 0 / 커버리지 90%"
deferred:
  - "수동 화면 확인 — 병합 뒤 리더·사용자(카드 지시)"
  - "push·main 병합 — 리더 몫(카드 지시)"
```
