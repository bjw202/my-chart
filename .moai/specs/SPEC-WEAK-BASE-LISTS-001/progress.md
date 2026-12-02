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

