# SPEC-WEAK-BASE-LISTS-001 progress

## §E.1 Plan-phase Audit-Ready Signal

- plan_status: audit-ready
- plan_complete_at: 2026-12-03
- 카드: t42 (웨이브 5, 묶음 S8, 장부 I09)
- 기준 커밋: eb55199 (main), 브랜치 WT-weak-base-lists
- Tier: M (REQ 16 / AC 15)
- 결정: D1~D7 2026-12-03 리더 확정(근거=작업자 권장안), spec v0.2.0. 웨이브 B(t39·t40·t41 병합 후 run), M0에서 병합 main 재조회
- 사전 조사 증거: research.md
- plan-auditor 보고서: 감사 후 `.moai/reports/plan-audit/`(git 미추적)에 기록
- plan-audit: iter1 FAIL 0.71 → iter2 FAIL 0.75 → iter3 PASS 0.86 (Tier M 0.80). 보고서: `.moai/reports/plan-audit/SPEC-WEAK-BASE-LISTS-001-review-{1,2,3}.md` (git 미추적)
- 재감사(결정 확정 후): iter4 PASS-WITH-DEBT 0.85 (review-4.md). D1(섹터 STRIP 키)·D2(rs_1m_reason)·D4(§C 표) 반영, 나머지 선택 결함 D3·D5·D6·D7·D9·D10·D11은 run M0 개정 때 처리
- run M0 개정(2026-12-03): D3·D5·D6·D7·D9·D10·D11 처리 완료(review-4의 D8 progress 갱신 포함). spec v0.2.1

## §E.2 Run-phase Evidence

### M0 — 병합 main 재조회·기준선·읽기 전용 측정 (2026-12-03)

**HEAD**: 0eb7795 (`merge(t42): main(t39·t40·t41 병합 완료)을 받아 run M0 기준을 맞춘다`), 브랜치 WT-weak-base-lists.

**1) 파일·줄·심볼 재조회** — 갱신 표는 `plan.md` §G.1.1(그 표가 현재 기준의 SSOT). 요지: plan 초안 대비 바뀐 것은 `stage_service.py:397`→424(rs 0.0 대체), `schemas/stage.py:99`→101·`:122`→118·weekly30 `:56-63`→71-79, `price_badges.py:100-125`→41·92-110, `weekly.py:46-51`→48-52·`:491-498`→491-502, `StockExplorer.tsx:42-46`→44 정도이고 나머지는 동일했다. 재사용 결정 2건:
- t40 `dd_52w_pct` 정의 동일 확인(`stage_service.py:205-207`, `(Close/MAX52−1)×100` 소수 둘째 자리) → `weak_base.drawdown_52w_pct`는 이 값을 재사용(계산 중복 없음, t40 필드 이름·정의 무변경).
- t41 `rs_missing_reason` 존재 확인(`stage.py:136`·`stage_service.py:454`·`types/stage.ts:68`·`StockTable.tsx:131`) → 결측 이유 코드 재사용.
- t39 `rs_summary`(차트 응답)와 t40 섹터 띠·비교(`ChartGrid/SectorComparePanel.tsx`·`sectorSegments.ts`)는 이 카드와 무관 — 확인만. t40은 `SectorRankingTable.tsx`를 건드리지 않았다(`git log 16cb8cb` 범위에서 이 파일 커밋 0건) → D7 열 추가(M5) 가능.

**2) 회귀 기준선 재측정** (코드 수정 전, 전부 리더 2026-12-03 측정과 동일):

- backend/tests: `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -B -m pytest backend/tests --tb=no -q` →
  ```
  4 failed, 746 passed, 8 skipped, 1 warning, 52 errors in 42.73s
  ```
  FAILED 4건: `test_bubble_empty_date_edge.py::test_bubble_empty_date_returns_200_empty_sectors`, `test_minervini_template.py::TestGroupC_ScreenService` 3건. 실패·오류 56줄 집합 기록: `.moai/state/verify/8d1258f6-3017-46f9-b0cb-8f1fc271a0e9/baseline-w5b/baseline-backend-failed-sorted.txt`
- tests: 같은 격리 방식 `pytest tests --tb=no -q` →
  ```
  1287 passed, 1 skipped, 95 deselected, 1 xpassed in 121.17s (0:02:01)
  ```
- vitest: `npm --prefix <워크트리>/frontend run test` →
  ```
  Test Files  1 failed | 121 passed (122)
       Tests  1047 passed (1047)
  ```
  실패 1개 파일은 `e2e/preset-flow.spec.ts` 수집 실패(기존 문제).
- tsc: `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json` → 둘 다 exit 0, 오류 0건.

**3) 읽기 전용 측정 (plan §G.3)** — 스크립트 `.moai/state/verify/8d1258f6-3017-46f9-b0cb-8f1fc271a0e9/baseline-w5b/measure_wbl_ro.py`, 실행 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -B measure_wbl_ro.py`. 운영 DB는 URI `mode=ro` + 순수 SELECT 헬퍼(`compute_weekly_grid`·`compute_tv_snapshot`·`compute_group_universe` — 읽기 전용 함수)만 사용. 판정은 `relative_strength` 기준일 행을 읽었다(SPEC 명시). 실행 후 DB mtime 무변경(2026-12-01 16:03/16:05 유지) — 쓰기 없음 확인. 출력 원문:

```
grid dates: 362 last5: ['2026-11-06', '2026-11-13', '2026-11-20', '2026-11-27', '2026-12-01']
date=2026-11-13 t13=2026-08-14 universe=2552 collapsed: true=13 false=2332 null=207 | base: true=10 false=2335 null=207
date=2026-11-20 t13=2026-08-21 universe=2553 collapsed: true=13 false=2331 null=209 | base: true=5 false=2339 null=209
date=2026-11-27 t13=2026-08-28 universe=2551 collapsed: true=16 false=2326 null=209 | base: true=6 false=2336 null=209
date=2026-12-01 t13=2026-09-04 universe=2551 collapsed: true=18 false=2327 null=206 | base: true=4 false=2341 null=206
sector rs_1m_dir distribution (latest 2026-12-01 vs prev 2026-11-27): {'up': 12, 'flat': 0, 'down': 17, 'null': 0} total_sectors=29
```

읽는 법(안정성 기준: 날짜별 개수 2배 이상 차이, plan §G.3 개정):
- 무너진 옛 주도주(거래대금 50억 조건 포함): 13→13→16→18개. 2배 미만, 0개 날짜 없음 — **기준 통과**. research §1.1의 43개(대금 조건 전)에서 대금 조건을 얹으면 이 수준이다.
- 베이스 후보: 10→5→6→4개. 11-13일 10개 대비 12-01일 4개로 2.5배 차이 — **수치 기준상 흔들림으로 관측**되나 절대수 4~10개는 spec §6 위험표 예상(0~9개)과 같은 크기이고 어떤 날짜도 0이 아니므로 목록이 비는 위험은 없다. 리더 판단용: 확정 D4(−20)·D5(+5) 값에서의 실제 규모이며, 튀는 11-13일 10개가 상단치다. 임계값 개정을 제안하지 않고 이 사실만 보고한다.
- 섹터 RS 1개월 방향(최신 2026-12-01 vs 직전 2026-11-27): up 12 / flat 0 / down 17 / null 0, 총 29 섹터. flat 0은 ±1.0 경계가 실제 분포에서 빈칸임을 뜻한다 — 값은 있으므로 D7 열은 그대로 구현하고 이 분포 사실만 기록한다.

**4) SPEC 개정 내역 (run M0)** — spec v0.2.1: REQ-009 질의 목록 정리(D5 — stock-side에서 `RS_1M_Rating`·SMA30 질의 제거, `weekly30.slope_state` 재사용 명시), 옛 문구 해소(D3 — spec §1.4·§6, research §1·§5), HISTORY 순서 정리+0.2.1 행(D7), plan §G.1 "무시한다" 문장 제거(D4 — 표는 이미 iter4 전에 고쳐져 있었다), plan §G.3 안정성 수치 기준 추가(D11: 2배 이상·0개 날짜), acceptance AC-013 grep을 두 패턴으로 분리(D9 — `\b(85|60|30)\b` + `[-−]20`), AC-010 되돌림에서 `weak_base_thresholds` prop 줄을 AC-013으로 이동·다른 AC 단언 인용에 "어느 AC 실행으로 관측하는지" 명시(D10), 예외 표 번호 간격 제거·row 1 인용 `:51-58`로 갱신(D6), 예외 표 10·10b에 STRIP RED 관측의 baseline 캡처+환경변수 절차 명시(D1).

### M1~M5 구현 증거 (2026-12-03)

**커밋**: c2b5fd1(M0 문서) → d74737c(M1 엔진+시험) → d3cc335(M2 서버 배선) → 3ad0279(M3+M4 프론트) → 485e512(M5 섹터 RS 1M).

**M1 엔진 시험**: `pytest tests/test_weak_base_engine.py -q --tb=short` → `21 passed, 1 warning in 9.37s` (AC-WBL-001~007, 경계 85/60/−20/30/5/±1.0 포함·미달, 12칸 결측, 질의 카운트 5/50종목 동일=2회, 되돌림 대조 단언)

**M2 API 시험**: `pytest backend/tests/test_weak_base_api.py backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py -q` → `16 passed, 3 skipped, 1 warning in 11.85s` (skip 3건은 PBG/VLD 기준선 환경변수 게이트 — 기존 동작). AC-WBL-008: 전용 빌더(16주 격자·RS 3열·종목별 모양·현재 RS 행 없는 N 종목·tmp_path), C 무너진 두 판정 true·N은 rs_12m=0.0 응답에도 판정 null·예외 패치 시 calc_unavailable·운영 DB connect 0건.

**M3+M4 화면 시험**: `npm --prefix frontend run test -- src/components/StockExplorer` → `Tests 123 passed (123)` — 새 부모 렌더 12건 + 칩 바 단위 8건(소스 리터럴 단언 포함) 포함. 부모가 `weak_base_thresholds`를 칩 바와 표에 실제로 넘긴다(AC-WBL-010·013), 푸터는 publishVisibleCount spy로 같은 집합 검증.

**M5 섹터 시험**: backend AC-WBL-009 3건(동결 픽스처·kospi 스코프·period 무관·골든 키 보존 — kospi 중앙값이 전체와 다른 섹터가 실제 관측됨) + frontend AC-WBL-014 4건(SectorAnalysis 부모 렌더, 조인 분기 통과). `pytest tests/test_sector_metrics.py tests/test_rsr_m4_rs_med.py tests/test_weak_base_engine.py -q` → `32 passed` (예외 행 8 — SectorAggregate 필드 추가는 기존 시험 무변경 통과). `npm --prefix frontend run test -- src/components/SectorAnalysis` → `Tests 320 passed (320)`.

## §E.3 Run-phase Audit-Ready Signal

- run_status: audit-ready
- run_complete_at: 2026-12-03
- AC 판정: AC-WBL-001~015 전 건 GREEN + 되돌림 RED 15 AC 관측(red-observations.md)
- 최종 회귀: tests 1308 passed·실패 0, backend 실패·오류 집합 기준선 동일(4 failed·52 errors), vitest 1071 passed, tsc 두 설정 0건
- M0 ro 실측: 무너진 13~18개·베이스 4~10개(4개 격자 날짜), 섹터 방향 up 12·flat 0·down 17/29 — 리더 보고 사항 포함(§E.2 M0 3항)

## §E.4 Sync-phase Audit-Ready Signal

- sync_commit_sha: acb435c (후속 백필 커밋에서 기록 — t40 선례 ec57010)
- sync-phase: CHANGELOG.md [Unreleased] 항목 추가, spec status draft → completed(3-phase close), push·PR 없음(공통 규칙 4)
- PR: 없음(워크트리 브랜치 WT-weak-base-lists, 리더가 병합)


### M6 — 되돌림 RED 관측 (교훈 #9)

15개 AC의 되돌림을 실제로 되돌려 RED를 관측했다. 전체 원문: `.moai/state/verify/8d1258f6-3017-46f9-b0cb-8f1fc271a0e9/red-observations.md`. 요약(각 항목: 되돌림 → RED 시험 → 복원 git diff 0줄):

| AC | 되돌림 | RED 관측 |
|----|--------|----------|
| 001 | dates[-14] → 달력 −91일 | engine `test_ac_wbl_001_grid_steps_not_calendar_days` FAILED |
| 002 | `>=85`→`>85`·`<60`→`<=60` | engine ac_wbl_002 FAILED; (서버 케이스) rs_now를 `stock.rs_12m` 0.0 채움 읽기로 → API ac008 FAILED |
| 003 | 소스에 `LEADER_FLOOR = 50.0` | engine 소스 단언 FAILED |
| 004 | 박스 분모 max(High) | engine ac_wbl_004 2건 FAILED |
| 005 | flat 검사 제거 | engine ac_wbl_005 2건 FAILED |
| 006 | 종목별 SELECT 루프 | engine ac_wbl_006 3건 FAILED(질의 수 종목 비례) |
| 007 | 경계 0·prev dates[-1] | engine ac_wbl_007 2건 FAILED(첫 시도는 함수 기본값만 바꿔 명시 인자 시험을 못 잡음 → 상수 되돌림으로 재관측) |
| 008 | try/except 제거 | API 예외 격리 FAILED(예외 전파) |
| 009 | dir 채움 줄 삭제·rs_top_pct 삭제 | API ac009 FAILED×2(시험에 방향 채움 단언을 먼저 보강 — 키 존재만 단언하던 갭 보완) |
| 010 | 목록 술어 줄 삭제 | 부모 시험 `4 failed | 8 passed` |
| 011 | 목록 술어 early return | 부모 시험 `1 failed | 11 passed` |
| 012 | 박스 폭 열 제거·COLLAPSE_ORDER에 새 열 | 부모+stockTableColumns `2 failed | 14 passed` |
| 013 | 칩 설명에 −20% 리터럴 / prop 끊기 | 소스 단언 FAILED / 부모 `9 failed | 3 passed` |
| 014 | 셀 렌더 제거 / spread에서 dir 덮기 | AC-014 시험 FAILED ×2 |
| 015 | 칩 기본 "켜짐" | 부모 `8 failed | 4 passed`(항목 4 RED) |

**STRIP 키 RED·GREEN 관측(예외 행 10·10b)**: capture_price_badges_baseline.py·capture_value_leaders_baseline.py로 baseline 캡처 → baseline JSON을 STRIP 키 전체로 재귀 제거해 "키 추가 전 응답" 시뮬레이션 → 새 키를 임시 제거하고 `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR`를 걸고 실행 → `test_existing_fields_unchanged` **FAILED**(RED 관측) → 키 복원 → **passed**(GREEN). 추가로 같은 응답에서 strip 유무만 교체한 격리 관측: strip 전체 True·weak_base 제거 False·red_state에서 weak_base만 지우면 동일 True(인과 확인). 임시 baseline은 verify 디렉터의 관측 아티팩트(git 미추적).

**RED 관측 중 발견·수정된 것**: (a) AC-013의 소스 grep 단언이 시험으로 존재하지 않아 `WeakBaseListBar.test.tsx`에 "소스에 임계값 리터럴" 시험을 추가 — 패턴은 `\b(85|60)\b`·`\b30\b(?!주선)`("30주선"은 이동평균 이름이라 임계값이 아니다 — grep -E는 lookahead가 없어 시험의 JS 정규식으로 수행)·`[-−]20`. acceptance AC-013도 이 절차로 개정. (b) AC-009 시험에 "방향이 실제로 채워지는 섹터가 있다" 단언 추가.


