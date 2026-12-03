# SPEC-SECTOR-MINOR-GROUPS-001 progress

> 카드 t48 (웨이브 6). run+sync 실행 기록. 세션 증거 디렉터리: `.moai/state/verify/t48/`(워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t48`, 브랜치 `WT-subsector-groups`).

## §E.1 Plan-phase Audit-Ready Signal

plan_status: audit-ready
plan_complete_at: 2026-12-03
plan_audit: iter-3 **PASS 0.885** (Tier L 기준 0.85, `.moai/reports/plan-audit/SPEC-SECTOR-MINOR-GROUPS-001-review-3.md` — PASS-with-debt, debt O1~O10 optional). iter-1 FAIL(0.79) → iter-2 FAIL(0.84) → iter-3 PASS.
사용자 결정 D1~D6: **사용자 확정 2026-12-03(권장안 A)** — spec.md v0.1.3 §2에 갈음 기록.

## §E.2 Run-phase Evidence

### M0 — 병합·기준선·키 집합 캡처 (2026-12-03)

**1) main 병합**

```
$ git merge main
  12 files changed, 599 insertions(+), 32 deletions(-)
  aab77a9 Merge branch 'main' into WT-subsector-groups   ← 머지 커밋
  수신 main: 7eb2796 (t43·t44·t45·t46 병합분). 충돌 없음.
```

**2) 회귀 기준선 (변경 전, aab77a9 기준)**

```
$ cd <워크트리> && HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) \
  /Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -m pytest backend/tests tests -q -p no:cacheprovider
6 failed, 2073 passed, 9 skipped, 95 deselected, 1 xpassed, 52 errors in 181.85s
실패·오류 목록: .moai/state/verify/t48/fail-baseline.txt (58줄)
```

리더 기준선(main 32c8772, `.moai/state/verify/9fda51a9-w6/t46-fail-set.txt`, 56줄, sha256 `22eb14f83e08faf71aa50f2860266db3b3685feff6578a8a329ba33bcbf903e8`)과 비교: 리더 목록의 모든 항목이 이번 기준선에 포함(`comm -23` 빈 출력), 차이는 **이 워크트리에서만 추가로 실패한 2건** — `tests/test_registry.py::TestGetStockRegistry::test_code_is_zero_padded_6_digits`, `tests/test_registry.py::TestSectorLookup::test_summary_contains_sector_hierarchy`. 두 시험은 단독 실행 시 통과를 직접 확인했다(`25 passed`, 같은 명령) — 전체 실행의 순서 의존 오염으로 판정되며 코드 변경 전 관측이므로 이 SPEC 변경과 무관. 끝 비교는 이 파일 기준(같거나 줄어듦)으로 하고 리더 목록 대비 2건 차이를 여기에 정직하게 적는다.

**3) 기본 응답 키 집합 캡처 (변경 전 코드, AC-SMG-008·024 기준)**

```
$ HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) <venv python> .moai/state/verify/t48/capture_keysets.py
written: tests/fixtures/golden/minor-groups/default-keysets.json
ranking root keys: 20 / data 18·sectors 16·excluded 2 (frozen aggregation-2026-08-11 픽스처, TestClient)
stage root keys: 24 / by_sector 18·stage2 11·all_stocks 297
```

캡처 커밋: `aab77a91e5d90e6f255db02a7782b5c5861b6c48`(골든 파일 `commit` 필드에 기록). 스크립트 원본: `.moai/state/verify/t48/capture_keysets.py`.

**4) D1 제외 수치 재측정 (운영 DB 읽기 전용)**

```
$ <venv python> -I .moai/state/verify/t48/d1_exclusion_numbers.py   (운영 주봉 DB file:…?mode=ro)
snapshot date 2026-12-02, registry∩snapshot 2537 / registry 2538
all     minor groups(with members) 161 / registry 161 <5: 12 members in <5: 33 zero-member: 0 []
KOSPI   minor groups(with members) 135 / registry 161 <5: 74 members in <5: 171 zero-member: 26 [...26개 목록은 증거 파일]
KOSDAQ  minor groups(with members) 145 / registry 161 <5: 44 members in <5: 107 zero-member: 16 [...]
```

판독: 전체(시장 필터 없음)는 5개 미만 12/161(7%)·0명 그룹 0. **KOSPI 필터 시 161개 중 5개 미만 74 + 0명 26 = 100개(62%)가 집계 제외**, KOSDAQ은 44 + 16 = 60개(37%). research §7의 상한 수치(74/135·44/145)와 일치하고, 0명 그룹은 plan-auditor O5 추정(≈26/≈16)과 정확히 일치. 수치는 registry∩주봉 스냅숏 기준 상한이며 유효 유니버스·일봉 행 조건을 적용한 실제 excluded는 더 적을 수 있다(AC-SMG-006 시험이 실측).

**5) plan.md 줄 인용 재확인 (병합 main aab77a9 기준)**

`grep`/`sed`로 §C.1·§G.2에 기록 — 전부 일치(상세는 plan.md §G.2). design.md의 두 인용만 갱신 필요 수준의 드리프트: `ChartGrid.tsx:496-506`(점프 select) → 실제 `:499-509`(data-testid `:500`), `SectorAnalysis.tsx:249-258`(market-toggle) → 실제 `:252-263`. design.md 본문은 manager-spec 경유로 고치지 않았고 이 기록으로 갈음한다.

**6) M0에서 확정한 사실 (구현에 반영)**

- 트리맵은 SectorAnalysis 서브탭이 아니라 **MarketOverview 소속**(TreemapHeatmap, `GET /api/market/treemap`)이고 group_by 전환 경로가 아예 없다. D5 비활성 대상은 SectorAnalysis의 **bubble·rrg·bump 3개 서브탭**이며, 트리맵은 애초 중분류 모드가 없어(대분류 전용 경로) 별도 비활성 대상이 아니다. AC-SMG-016의 시험 대상도 같은 3개 탭이다.
- 전환 컨트롤 위치: Sector Analysis는 `useAnalysisParams()`를 `SectorAnalysis.tsx:73`에서 읽고 시장 토글(`market-toggle`, `:252`)·기간 토글(`period-toggle`, `:237`) 옆에 둔다. Chart Grid는 props 전용(`AppContent.tsx:63-66`의 "컨텍스트 훅 미호용" 주석 확인) — `AppContent`가 `useAnalysisParams()`로 읽어 `groupBy`/`onGroupByChange` props로 내리고 도구줄 `sector-jump-select`(`ChartGrid.tsx:500`) 옆에 둔다.
- `SectorRankItem` 키 집합(골든 `sectors_item_keys` 24키) — minor 전용 키는 `parent_major` 1개이고 라우터가 minor일 때만 dict에 더한다(design §2.2.1).
- stage/overview 응답 루트 24키 — `group_by` echo는 minor일 때만 JSONResponse에 추가.

### M1 — 서버 (2026-12-03)

(아래에 M1 실행 증거를 적는다)

#### M1 응답 시간 측정 (AC-SMG-011)

(측정 후 기록 — 라이브 읽기 전용, 4회 연속 호출 후 첫 호출(콜드) 제외·3회 중앙값 비교)

## §E.3 Run-phase Audit-Ready Signal

(작성 예정)

## §E.4 Sync-phase Audit-Ready Signal

(작성 예정)

## §F Phase 4 Mode Selection

Mode Selection — 카드 t48은 Orca 리더가 "이 세션에서 직접 구현"(공통 규칙 7항, 하위 에이전트 사망 전례 회피)을 지시했다. Decision: **direct**(하위 에이전트 0회 — 리더 지시 작업자 직접 실행). serial/fanout/sweep 미선택: GLM 하위 에이전트 컨텍스트 사망 전례와 리더 지시에 근거.
