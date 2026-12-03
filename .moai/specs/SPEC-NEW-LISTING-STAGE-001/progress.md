# SPEC-NEW-LISTING-STAGE-001 — 진행 기록 (progress.md)

## §E.1 Plan-phase Audit-Ready Signal

plan 단계 기록(2026-12-03). 카드 t49(웨이브 6). 작업 위치: 워크트리 `t49`, 브랜치 `WT-new-listing-stage`, 출발 HEAD `32c8772`.

- 산출물: `research.md`, `spec.md`(v0.1.0, `status: draft`, Tier M), `plan.md`, `acceptance.md`, `progress.md`
- 요구사항 16개(REQ-NLS-001~016), 인수 기준 12개(AC-NLS-001~012)
- 이 단계에서 한 일: 운영 주봉·일봉 DB를 `mode=ro` URI로 읽기 전용 조회, 코드 줄 확인, 기존 시험 영향 `grep` 전수 조사. 서버 기동·운영 DB 쓰기·테마 캐시 쓰기·코드 수정은 하지 않았다.
- 잠정 결정: Q1~Q4(plan.md "결정이 필요한 질문")를 권장안으로 채택해 SPEC을 썼고 코디네이터 확인을 기다린다. spec.md `[잠정 결정 …]` 표시.
- plan_status: audit-ready
plan_complete_at: 2026-12-03

### 감사 결과 (plan-auditor, Claude 단독)

- iter1 FAIL 0.74 → iter2 FAIL 0.83(차단 N1·N2) → iter3 **PASS 0.89**(Tier M 기준 0.80). 조건부: N3(툴팁 문구 불일치)는 이후 수정함(delta 미검증).
- 보고서(git 미추적): `.moai/reports/plan-audit/SPEC-NEW-LISTING-STAGE-001-review-{1,2,3}.md`
- 잔여: Q1~Q4 사용자 확정은 run 착수 전 코디네이터 몫. 선택 지적(D8 요구사항 문구, AC-006 "맨 뒤쪽" 느슨함, AC-009(c) 자명 조건)은 미수정.

### 사전 확인 재현 명령 (research.md 증거)

- 분류 불가 집합: 주봉 DB `mode=ro`, 최신 `Date`에서 `SELECT Name,SMA10,SMA40,... FROM stock_prices WHERE Date=? AND (SMA10 IS NULL OR SMA40 IS NULL)` → 22행.
- 일봉 모집단: `SELECT count(*) FROM stock_meta` → 2,537.
- 시험 영향: `grep -rnE "unclassified|classify_stage_or_none|REQ-SAG-02[3-7]" backend/tests tests`, `grep -rln "stage_detail\|all_stocks\|StageStock" backend/tests tests`, `grep -rnE "all_stocks|allStocks" frontend/src`, `grep -rnE "\.stage\b|stage_detail|stage:" frontend/src`.

## §E.2 Run-phase Evidence

run 기록(2026-12-03). 워크트리 `t49`, 브랜치 `WT-new-listing-stage`, 병합 커밋 `f54eb0a`(main ae70232 수신 — t43·t44·t45·t46·t48). 증거 디렉터리: `.moai/state/verify/1ece9d36-t49/`. pytest·vitest·라이브 조회는 모두 `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR` 임시 격리, 운영 DB는 `mode=ro`만 사용했다. 서버 기동 없음.

### M0 — 기준선·재확인

- **spec.md 갱신**: `[잠정 결정(권장안 채택·확인 대기)]` 6곳을 `[사용자 확정 2026-12-03(권장안)]`으로 치환(Q1~Q4), HISTORY 0.1.1 한 줄, version 0.1.1. 요구사항 본문·기대값은 그대로다.
- **plan.md 줄 갱신**: 병합된 main 기준으로 파일·줄을 다시 읽어 갱신(위 plan.md "run M0 갱신" 표). 핵심 이동: 제외 분기 `:416-419` → `:429-431`, `getStageBadgeClass` `:99-110` → `:101-114`, Stage 칸 `:418` → `:417-424`, 정렬 `:250-256` → `:254-262`, `stage_detail` 접근 `:365` → `:370`.
- **t48 group_by=minor 경로**: 신규 상장주는 U(m) 스냅숏에 없으면 `_fill_stock_tv`(`stage_service.py:63-92`)가 `avg_tv_5d`·`avg_tv_60d`·`ud_tv_ratio`에 `insufficient_history` 결측, `tv_share_in_group`에 `not_in_group_universe` 결측 + rank·leader None — 예외 없이 3상태로 내려간다(자세한 것은 plan.md "t48 경로 확인" 절). 라이브 대조(M4)에서 daily DB까지 넣어 실증.
- **회귀 기준선 (병합 후 코드, 구현 전)**: `pytest backend/tests tests` → `6 failed, 2095 passed, 9 skipped, 52 errors`(217.9초). 실패 목록 `t49-fail-set.txt`(58줄). 리더 기준선 `t48-fail-set.txt`(56줄)와 비교: 56줄 전부 동일 + **초과 2건** `tests/test_registry.py::TestGetStockRegistry::test_code_is_zero_padded_6_digits`·`TestSectorLookup::test_summary_contains_sector_hierarchy`. 초과 2건은 레지스트리 코드 데이터 의존(`Code '0126Z0'` — isdigit 단언)이고, 같은 명령의 단독 재실행(`pytest tests/test_registry.py`)은 25 passed로 비재현. 본 카드 변경 파일과 무관한 순서 의존 flakiness로 판정 — M4 최종 회귀에서 재관측하고 재현되면 리더에게 ask.
- **vitest 기준선**: `npm --prefix frontend run test` → `Test Files 1 failed | 134 passed (135)`, `Tests 1125 passed (1125)`(수집 실패 1건 e2e/preset-flow.spec.ts — 기존). 리더 기준선과 일치. 로그 `baseline-vitest.log`.
- **tsc 기준선**: `tsconfig.app.json` 오류 0, `tsconfig.test.json` 오류 0.
- **라이브 재측정(독립 SQL, mode=ro)**: 최신 주차 `2026-12-02`. 주봉 전체 2,539행, 지수(KOSPI·KOSDAQ) 제외 모집단 A_exp **2,537**, 분류 불가 U_exp **22**(전원 SMA40 NULL, SMA10 NULL 6, CHG_1M NULL 3, RS_12M NULL 22, Volume>0 전원). 일봉 `stock_meta` M_exp **2,537**. `m0-live-sets.json` 저장. research R2·R3 수치(22·2,537)와 동일.
- **환경 변수**: `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 둘 다 unset — 환경변수 기준선 시험은 skip 경로(AC-NLS-004 (a)~(c) 대조가 REQ-NLS-014의 유일한 검증이 된다).
- **동결 픽스처 재측정**: `aggregation-2026-08-11/weekly.db` — `2026-08-11`, 323행 중 분류 불가 **24행**(research와 동일).

### M1 — 스키마·서버 [대조]

- **RED (구현 전)**: `test_ac_sag_026_new_listing_included_with_stage_none`(뒤집기) + AC-NLS-001·002·003 신규 시험 추가 후 `pytest backend/tests/test_stage_service.py` → **4 failed, 4 passed**(기존 불변 4개 GREEN, 새 4개 RED — 제외 분기가 아직 있어 분류 불가가 all_stocks에 없음). 로그 `m1-red-backend.log`.
- **구현**: `schemas/stage.py` StageStock 5필드 null 허용 + `stage_missing_reason` 필드(weak_base 블록 뒤 추가). `stage_service.py` 제외 분기 제거, sma50(SMA10)·sma200(SMA40)·chg_1m(CHG_1M)의 `None` 보존 매핑(분류 여부 무관 전 행 적용), `stage_missing_reason` 채움. `rs_12m`은 0.0 유지(REQ-NLG-006).
- **STRIP_KEYS**: `test_price_badges_api.py`·`test_value_leaders_api.py`의 마지막 `|=` 줄 뒤에 `PBG/TV_STRIP_KEYS |= {"stage_missing_reason"}` 추가(기존 줄 불변).
- **GREEN**: `pytest backend/tests/test_stage_service.py` → **8 passed**.
- **되돌림 RED**: (1) 제외 분기 복원 + (2) `sma200 = float(stock.get("SMA40", 0.0) or 0.0)` 복원 → **4 failed**(AC-NLS-001·002·003·sag_026 전부 RED — 로그 `m1-revert-red-backend.log`) → 복원 → 재실행 **8 passed**(구현 상태 복귀 증명).

### M2·M3 — 프런트 타입·표시·필터 [대조]

- **RED (구현 전)**: `StockExplorer.newListingStage.test.tsx`(신규, AC-NLS-005~007) 실행 → **6 failed, 6 errors** — `StockTable.tsx:370` `c.stage_detail.toLowerCase()` **TypeError 재현** + "Snull"·정렬·미분류 단언 실패. 로그 `m2-red-front.log`.
- **구현**: `types/stage.ts` 5필드 null 허용 + `stage_missing_reason` 추가. `StockTable.tsx`: `getStageBadgeClass` null → `stage-badge--unclassified`, Stage 칸 null → `—` + 툴팁("주봉 이력이 부족해 Stage를 분류할 수 없습니다"), `isEntry` optional chaining, 정렬 null 행 맨 뒤. `ChartGrid.tsx`: `stageMap`을 `Map<string, number | null>`로 + `stock.stage ?? null`. `global.css`: `stage-badge--unclassified` 클래스(s4 다음 줄 추가).
- **M3 확인(수정 없음)**: `stockFilter.ts`의 `isUnclassified`가 이미 `stage == null`을 통과시키고 정수 필터(`:53` `c.stage !== stageFilter`)는 null 행을 제외 — REQ-NLS-011과 현행 일치. `StockExplorer.tsx`는 `:191` all_stocks 통과·`:199` 푸터 게시가 이미 있어 REQ-NLS-012 수정 불필요. 컨테이너 시험(AC-NLS-007)이 "미분류" 막대 → 2행(전부 null), Stage 2 → 1행, 해제 → 5행·푸터 게시 동기화를 관측해 대신 검증한다.
- **GREEN**: 신규 시험 **6 passed**(컨테이너가 null 행을 실제 렌더 — `—` 배지·클래스·툴팁·Snull 부재·TypeError 부재·푸터 게시 == 표 행 수). 로그 `m2-green-front.log`.
- **되돌림 RED 4건**(순차 적용·복원):
  1. Stage 칸 `S{c.stage}` 복원 → AC-NLS-005 RED("Snull" 단언 실패) → 복원.
  2. `isEntry = c.stage_detail.toLowerCase()` 복원 → **TypeError로 6 failed**(AC-NLS-005·006·007 전파) → 복원 → 6 passed. 로그 `m2-revert-red-front1.log`.
  3. 정렬 null 분기 제거(`a[sortKey] ?? ''` 복원) → AC-NLS-006 Stage·1M% 2건 RED → 복원.
  4. `isUnclassified`를 `c.stage === 0`으로 복원 → AC-NLS-007 RED(미분류 막대 0행) → 복원 → `git diff stockFilter.ts` 0줄(복원 증명) → 6 passed. 로그 `m2-revert-red-front2.log`.

### AC-NLS-004 — 동결 픽스처 BASE/AFTER 대조

BASE 커밋 `f54eb0a` 코드로 임시 worktree(detach)에서 동결 픽스처 응답 캡처(`stage-overview-base.json`: all_stocks 297·total 321·unclassified 24), 변경 후 같은 픽스처로 캡처(`stage-overview-after.json`: all_stocks 321) 후 대조:

- **(a) 분류된 297종목**: `stage_missing_reason` 제외 모든 필드 차이 **0**, BASE에서 사라진 종목 **0**.
- **(b)** `stage2_candidates`는 `stage_missing_reason` 키 추가(전부 None — REQ-NLS-014 허용 변경) 외 차이 **0**·수 11 유지, `distribution`·`by_sector` **완전 동일**.
- **(c) 신규 24행**: 전부 `stage is None`·`stage_missing_reason == "insufficient_history"`·수 == `unclassified_count`(24 == 24).
- 임시 worktree·캡처 스크립트는 제거했다.

### AC-NLS-010 — 다른 소비처 null 견딤

`ChartGrid.tsx` `stageMap`을 null 허용으로 바꿨다(`:148` `Map<string, number | null>`·`:156` `stock.stage ?? null` — 읽는 곳 `:187` `?? stock.stage ?? null` 경로 유지). `SectorComparePanel`의 `compare` map은 이미 `stock.stage ?? null`(`:158`). 기존 ChartGrid 시험 + 타입 검사는 M4에서 실행.

### AC-NLS-011 — 타입·회귀 (M4)

M4에서 실행 — 아래 §E.3 전의 최종 회귀 기록 참조.

### M4 — 회귀·타입·라이브 (AC-NLS-008~011)

- **라이브 대조 (AC-NLS-008)** — 운영 DB의 임시 읽기 복사본(복사 원본은 읽기만 사용, `mode=ro`로 보존)으로 서비스 직접 호출. BASE 코드(f54eb0a, 임시 detach worktree)와 변경 후 코드로 각각 캡처(`live-base.json`·`live-after.json`):
  - **(a)** null-stage 종목 집합 == 독립 SQL의 U_exp — 양방향 차집합 **0/0**, 수 **22**.
  - **(b)** `all_stocks` 이름 집합 == 주봉 최신 주차(2026-12-02) ∖ 지수(KOSPI·KOSDAQ) — 차집합 **0/0**, 수 **2,537 == 2,537**.
  - **(c)** `distribution`·`by_sector`가 BASE 코드 결과와 **완전 동일**.
  - **관측**: `M_exp`(일봉 `stock_meta`) = **2,537** == `len(all_stocks)` 2,537(단언 아님 — 기록만).
- **응답 종목 수 (카드 지시)**: `/api/stage/overview` 종목 수 **2,515 → 2,537(+22)** — 카드 지시의 "2,537 근처"와 정확히 일치. 서버 기동 없이 서비스 함수 직접 호출로 측정.
- **AC-NLS-009 (null-stage 22종목)**: (a) `rs_missing_reason == "insufficient_history"` 22/22 — 불일치 0건. (b) `close > 0` 22/22. (c) `stage_basis` 전원 존재(사유 결측 0건)·`avg_tv_5d` 키 22/22.
- **t48 group_by=minor 경로 실증**: null-stage 22종목의 `tv_share_in_group` **사유 None(정상 값) 22/22**, `tv_rank_in_group` null 0/22, `is_tv_leader` null 0/22 — 예상(insufficient_history·not_in_group_universe 결측)과 달리 신규 상장주 22종목이 U(m) 스냅숏에 **포함**되어 거래대금 지표가 정상 계산됐다. 일봉 이력이 있는 신규 상장주는 그룹 유니버스에 들어간다는 뜻으로, `_fill_stock_tv`의 3상태 결측 경로(예비)는 이번 라이브에서 발동하지 않았다.
- **AC-NLS-011 — 타입·회귀**:
  - tsc `tsconfig.app.json`·`tsconfig.test.json` 오류 **0·0**(첫 검사에서 타입 완화 파급 오류 7건 — `ChartGrid` `useState` 타입·`computeChecklist` sma50/sma200 null·`chg_1m` narrow 3곳을 수정해 해소).
  - vitest 전체 **1,131 passed**(기준선 1,125 + 신규 6)·수집 실패 1건(e2e/preset-flow.spec.ts — 기존). 로그 `final-vitest2.log`.
  - pytest 전체(첫 run): `9 failed, 2095 passed, 52 errors` — 기준선 대비 **초과 실패 3건 + flakiness 2건**:
    1. `test_group_by_api.py::test_ac_smg_008_default_stage_overview_keys_equal_golden` — 골든 키 집합에 `stage_missing_reason` 미포함(예상된 깨짐). 갱신 후 단독 실행 **3 passed**(SMG-008·024 2개 포함).
    2. `test_sector_explore_api.py::test_ac_sex_011_drawdown_only_new_key_and_rounding` — `:146` 제외 집합에 `stage_missing_reason` 미포함(예상된 유형). 토큰 추가로 해소(아래 최종 회귀에서 재확인).
    3. `test_market_api.py::test_response_time_under_500ms` — **0.544s**(> 500ms). pytest·vitest·라이브 캡처가 병렬로 돌던 최종 run의 부하로 판단, 단독 재실행 **1 passed**. 22행 증가로 500ms 경계가 좁혀졌을 가능성은 남는다(잔여 위험 — 리더가 병합 뒤 CI에서 재확인 권장).
    4-5. `tests/test_registry.py` 2건 — M0 기준선에서도 나왔던 레지스트리 데이터 의존 flakiness(`Code '0126Z0'`), 단독 재실행 25 passed.
  - **바뀌는 단언 목록**(acceptance §C에 행 추가): 골든 `stage2_candidates_item_keys`·`all_stocks_item_keys`에 `stage_missing_reason` 각 1토큰 추가 / `test_sector_explore_api.py:146` 제외 집합에 `stage_missing_reason` 1토큰 추가. 이 외 키 집합 시험은 수정 없이 통과해야 하며(카드 지시), 최종 회귀에서 재확인한다.

### M4 최종 회귀 (키 집합 갱신 반영·단독 실행, 2026-12-03)

- **pytest 단독 최종**(키 집합 갱신 후, 병렬 부하 없는 조건): `6 failed, 2098 passed, 9 skipped, 52 errors`(220.8초). 실패 집합(`t49-final2-fail-set.txt`, 58줄) = 리더 기준선 `t48-fail-set.txt`(56줄) **전부 유지 + tests/test_registry.py flakiness 2건만 초과**. 
  - 초과 2건(`test_code_is_zero_padded_6_digits`·`test_summary_contains_sector_hierarchy`)은 M0 기준선 측정에서도 같게 나온 레지스트리 데이터 의존 실패(`Code '0126Z0'`) — 같은 명령 단독 재실행에서 25 passed로 비재현하는 순서 의존 flakiness다. 본 카드 변경 파일과 무관.
  - 첫 최종 run에서 나왔던 `test_market_api.py::test_response_time_under_500ms`(0.544s)는 단독 최종에서 **통과** — pytest·vitest·라이브 캡처가 병렬로 돌던 첫 run의 부하 실패로 판정. (잔여 위험: 22행 증가로 500ms 경계가 좁혀졌을 가능성은 배제할 수 없다 — 병합 뒤 CI에서 재확인 권장.)
  - `test_ac_smg_008`(골든)·`test_ac_sex_011`(sector_explore)은 갱신 후 통과.
- **동결 픽스처 영향 9개 시험**(acceptance §C 영향 대상) — 첫 최종 run에서 실패 0건(전원 통과): `all_stocks` 24행 증가를 기존 단언이 그대로 견뎠다. 행 수 좁히기·부분집합 변경은 불필요했다(관측).
- **vitest 단독 최종**: `Tests 1132 passed (1132)` + `Test Files 1 failed(수집 실패 e2e/preset-flow.spec.ts — 기존)`(기준선 1,125 + 신규 7: 컨테이너 6·ChartGrid 1). 로그 `final-vitest3.log`.
- **tsc 최종**: `tsconfig.app.json` **0**, `tsconfig.test.json` **0**.
- ** 커밋**: `3b25ece`(M1 백엔드+spec.md 전환), `ce717a0`(M2·M3 프런트).

### 확인 못 한 것 (Gaps)

- 화면 연결 시험은 컨테이너·통합 시험으로 관측했으나, 실제 브라우저 화면 확인(merge 뒤 리더 몫)은 하지 않았다 — 서버 기동 금지 규칙.
- `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 환경변수 기준선 시험은 unset이라 skip 경로였다 — AC-NLS-004 (a)~(c) BASE/AFTER 대조가 REQ-NLS-014의 검증을 대신했다.
- `test_market_api.py` 500ms: 병렬 부하 판정이지만 실서버 부하에서의 여유도(544→500ms 경계)는 미측정.
- `tests/test_registry.py` 2건의 원인(어느 시험 모듈이 레지스트리 캐시를 오염하는지)은 본 카드 범위 밖 — 원인 추적 안 함.

## §E.3 Run-phase Audit-Ready Signal

run_status: audit-ready
run_complete_at: 2026-12-03

## §E.4 Sync-phase Audit-Ready Signal

sync 단계(2026-12-03). CHANGELOG에 계약 변경 공지(spec §6 문안) 추가, SPEC-ID 1회 확인(`grep -c SPEC-NEW-LISTING-STAGE-001 CHANGELOG.md` == 1). PR 없음 — 카드 브랜치 WT-new-listing-stage에 커밋까지만 한다(push·main 병합은 리더 몫).
sync_commit_sha: pending-backfill-t49
