# SPEC-SECTOR-SMALL-GROUPS-001 progress

## §E.1 Plan-phase Audit-Ready Signal

- plan_status: audit-ready
- plan_complete_at: 2026-12-03
- tier: M
- artifacts: spec.md, plan.md, acceptance.md, research.md, progress.md (+ evidence-probe1/2/3 .py)
- baseline: main 4a23a86 (백엔드 실패 4/오류 52, vitest 1154, tsc 0 — 기준선 파일은 plan §D M0 참조)
- decisions: D1~D4 확정(2026-12-04, 작업자 권장안 전부, spec §5)
- 비고: 코드 변경 없음. run은 t51·t52 병합 뒤 시작(M0 재확인).

## Plan-audit 결과

- 감사 3회: iter1 FAIL 0.75 → iter2 FAIL 0.84 → iter3 **PASS 0.88** (Tier M 기준 0.80)
- 보고서(미추적, 커밋 제외): `.moai/reports/plan-audit/SPEC-SECTOR-SMALL-GROUPS-001-review-1.md`, `-review-3.md`
- 남은 선택 결함: AC-013/016 REQ 추적, REQ-012 순서, 문구 다듬기 — 판정 영향 없음
- 결정 반영 후 재감사 결과는 아래 "결정 반영 후 감사" 참조

## 결정 반영 후 감사

- 2026-12-04 재감사(iter 4, 델타) **PASS 0.87**. 반영한 지적: §5.1 `tv_concentrated`·`tv_single_member` 정의 정정, `{value, reason}`·null 설명 추가, run 게이트 문구(t56·t51·t52) 정리, 기각 갈래를 §1.4 Out of Scope에 명시.
- 보고서(미추적): `.moai/reports/plan-audit/SPEC-SECTOR-SMALL-GROUPS-001-review-4.md`

## §E.2 Run-phase Evidence

run 세션: Orca worker(GLM), 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t57`, 브랜치 `WT-small-minor-groups`, 시작 커밋 2aa4002(plan) → 병합 555af22 → 구현 커밋 437e5da. 증거 디렉터리: `.moai/state/verify/t57-run/`(절대 경로 `/Users/byunjungwon/orca/workspaces/my_chart/t57/.moai/state/verify/t57-run/`).

### M0 — 병합 재확인 (2026-12-04)

- `git merge main` → 충돌 없음, HEAD 555af22 (main 68e01b4 = t51 단위 전환 로딩 + t52 volume_ratio null + t59 거래정지 0.0 + t56 Stage 4 Rebound 흡수).
- **t51 게이트 확인**: `SectorAnalysis.tsx:362`의 `unitMismatch ?` 삼항이 순위 표 `SectorRankingTable`을 통째로 감싼다(`SectorAnalysis.tsx:362-389`, `excluded={excluded}`는 379줄 게이트 안쪽). 제외 블록은 `SectorRankingTable` 내부(`SectorRankingTable.tsx:458` 이후)라 **표와 함께 게이트 안쪽에서 가려진다** — 칩도 같은 규칙을 따른다(칩은 제외 블록 안에 넣음). 게이트 밖(`393` sector-excluded-notice)은 칩과 무관한 선택 섹터 안내다.
- **t52·t56 무관성 확인**: `git diff --name-only 4a23a86..main`에서 stage 계열(types/stage.ts·schemas/stage.py·stage_classifier.py·test_stage_*)은 이 카드 대상 파일(sector_ranking_service.py·routers/sectors.py·envelope.py·types/market.ts·SectorRankingTable.tsx)과 **겹침 없음**.
- **plan 참조 재확인** — 병합 후 main에서 전부 동일했다(갱신 불필요): `_apply_tv_fields`(`sector_ranking_service.py:62`)·`_apply_group_metrics`(`:46`), 라우터 minor 주입(`sectors.py:76-84`), `ExcludedSectorModel`(`envelope.py:140-145`), 제외 블록(`SectorRankingTable.tsx:458-475`), `TV_STRIP_KEYS`(`test_value_leaders_api.py:56-68`, tv 8키가 이미 STRIP 목록에 있어 minor excluded에 실려도 벗겨짐 — 불변 비교 통과 예측과 일치), 골 golden `default-keysets.json`(excluded_item_keys = sector/reason/count).
- **기준선 재측정**: frozen 픽스처 기준선은 병합 후 main과 동일했다. backend/tests 단독: `4 failed, 800 passed, 8 skipped, 52 errors` — 리더 값(실패 4·오류 52)과 일치. failset 56줄(`.moai/state/verify/t57-run/baseline-backend-failset.txt`) — 리더 fail-set.txt(56줄)와 동일 집합. 카드 지시 기준선(main 68e01b4: backend/tests 실패 4·오류 52 / tests 1,383 통과 / vitest 1,164·수집 실패 1 기존 / tsc 0)을 대조 기준으로 사용.
- 프런트 `npm ci` 완료(exit 0).

### M1 — 백엔드 RED (구현 전)

`HOME·AI_REPORT_GOOSE_HARNESS_DIR 임시 격리` + 절대 경로 venv로 `backend/tests/test_sector_small_groups_api.py` 실행:

```
FAILED backend/tests/test_sector_small_groups_api.py::test_ac_ssg_001_minor_excluded_items_carry_tv_keys
FAILED backend/tests/test_sector_small_groups_api.py::test_ac_ssg_004_minor_excluded_key_allowlist
FAILED backend/tests/test_sector_small_groups_api.py::test_ac_ssg_005_sample_size_count_and_small_group_flags
FAILED backend/tests/test_sector_small_groups_api.py::test_ac_ssg_006_leader_reason_state_carried
4 failed, 6 passed
```

(tv 키 주입 계열 4건이 RED — AC-SSG-002·003·007은 불변·부재 단언이라 구현 전 통과가 정상. 되돌림 RED는 아래 "되돌림 RED 관측"에서 별도 관측.)

frozen 픽스처 사전 프로브: minor excluded 58건(insufficient_members 57 + excess_return_missing 1), 대장 사유(below_liquidity_floor) 그룹 22, single 그룹 21, data[] rank-null 항목 1(`바이오_연구개발`) — AC-SSG-004~007을 frozen 픽스처로 시험 가능을 확인. `data[]` 키 집합은 골 golden + parent_major로 불변을 단언.

### M2 — 백엔드 GREEN

- 구현: `envelope.py` `ExcludedSectorModel`에 exclude=True 보조 필드 8개 + `TV_EXCLUDED_EXTRA_KEYS` 허용 목록 상수; `sector_ranking_service.py` `_apply_tv_fields`가 같은 스냅숏에서 `reason == "insufficient_members"`·스냅숏 존재 가드로 제외 항목 수집(`_apply_group_metrics` 재사용 — 스냅숏 재호출 없음); `sectors.py` 라우터가 `group_by=minor`일 때만 `model_fields_set`으로 서비스가 실제 대입한 보조 필드만 JSON에 주입(None 주입 금지 — 사유 한정·스냅숏 부재·예외 항목에 키가 생기지 않게 한다).
- GREEN: `pytest backend/tests/test_sector_small_groups_api.py tests/test_sector_group_by.py backend/tests/test_group_by_api.py tests/test_response_contract.py tests/test_sector_metrics.py -q` → **50 passed**.

### M3 — 프런트

- 타입 `types/market.ts` `ExcludedSector` 선택 필드 8개, `SectorRankingTable.tsx` `renderExcludedTvChips`(칩 6종, 키 존재 가드, title은 부가 설명 — 본문 텍스트 렌더, 단일·액션 칩은 참일 때만).
- 신규 시험 2파일: `SectorRankingTable.smallgroups.test.tsx`(7 tests — AC-SSG-008·009·010·011), `SectorAnalysis.smallgroups.test.tsx`(1 test — AC-SSG-012 부모 컨테이너 렌더: minor 토글 → t51 게이트 통과 → 칩 표시).
- 실행: `npm --prefix frontend run test -- src/components/SectorAnalysis/__tests__/SectorRankingTable.smallgroups.test.tsx src/components/SectorAnalysis/__tests__/SectorAnalysis.smallgroups.test.tsx` → **8 passed**. 기존 5파일(m4·M7.regression-gate·SectorAnalysis.minor·SectorAnalysis.m4·M7.perf-mobile) 수정 없이 **48 passed**. tsc: `-p tsconfig.app.json` **0건**, `-p tsconfig.test.json` **0건**.

### M4 — 게이트·운영 DB 실측

- **vitest 전체**: `npm run test` → **1,172 passed** (기준선 1,164 + 신규 8, 정확히 일치), Test Files 1 failed는 기존 `e2e/preset-flow.spec.ts` 수집 실패 1건만.
- **백엔드 전체 회귀**: `pytest backend/tests tests -q` → `6 failed, 2191 passed, 9 skipped, 52 errors`. 기준선 실패 집합(56줄)과 비교 — **추가 2건은 `tests/test_registry.py` 2건**(병렬 실행 부하 flakiness, CHANGELOG t49·t50 전례와 동일 패턴) — **단독 재실행 `pytest tests/test_registry.py -q` → 25 passed 비재현** 확인. 유효 실패 집합은 기준선과 동일(같거나 줄었다).
- **운영 DB 읽기 전용 실측**(`.moai/state/verify/t57-run/probe.py` — 서비스 함수 직접 호출 + TestClient(서버 기동 없음)으로 라우터 응답 수집, 운영 DB·registry 절대 경로, DB size·mtime 전후 동일 확인): 아래 표.

**12개 작은 그룹 실측 표 (기준일 2026-12-03, minor 응답 excluded[])**

| 그룹 | count | 배수(5d/60d) | 대장 | top1 비중% | 동반 상승% | 액션 | 단일 | Δ비중%p |
|---|---|---|---|---|---|---|---|---|
| 자동차부품_타이어 | 4 | 1.1745 | 한국타이어앤테크놀로지 | 82.94 | 0.0 | False | False | +0.0261 |
| 자동차부품_대형사 | 4 | 1.1233 | 현대모비스 | 70.38 | 75.0 | False | False | +0.0616 |
| **생명보험** | **3** | **1.4539** | **삼성생명** | **70.63** | **100.0** | **True** | False | +0.2020 |
| 농기계 | 4 | 0.7246 | (below_liquidity_floor) | 42.42 | 25.0 | False | False | +0.0025 |
| 디스플레이_패널 | 1 | 0.8188 | LG디스플레이 | 100.0 | 100.0 | False | **True** | −0.0123 |
| 비메모리_Foundry | 2 | 0.4084 | DB하이텍 | 96.44 | 100.0 | False | False | −0.0505 |
| 메모리반도체 | 2 | 0.9490 | SK하이닉스 | 62.60 | 100.0 | False | False | −1.3237 |
| 배터리셀 | 2 | 0.7254 | 삼성SDI | 74.94 | 100.0 | False | False | −2.7550 |
| 프랜차이즈 | 2 | 2.4956 | (below_liquidity_floor) | 78.45 | 50.0 | True | False | +0.0035 |
| 라면 | 3 | 1.0676 | 삼양식품 | 89.52 | 0.0 | False | False | −0.0236 |
| 식자재_유통 | 3 | 1.1254 | (below_liquidity_floor) | 93.16 | 33.33 | False | False | −0.0037 |
| 방사성의약품 | 3 | 0.5504 | (below_liquidity_floor) | 41.71 | 100.0 | False | False | +0.0001 |

- **12/12 전원 tv 키 8개 실림**(AC-SSG-014 필수 충족). **생명보험 plan 측정 대조: 배수 1.4539(→화면 "1.45배")·대장 삼성생명(70.63%)·동반 100%·액션 참 — plan/research §3 측정과 일치**(조건부 충족). 사유 상태 대장 4개 그룹은 `tv_leader_name = {value: null, reason: below_liquidity_floor}`(REQ-SSG-007 충족). 1종목 그룹(디스플레이_패널) `tv_single_member=true`.
- **minor excluded 비-작은 그룹(excess_return_missing 등)·major·기본 응답**: tv 키 부재, 키 집합 `{sector, reason, count}` 유지.
- **기본 응답 불변 증거(전후 비교)**: before(68e01b4 트리 — `git worktree add` 임시 체크아웃, 같은 probe)/after(437e5da) 라우터 JSON 비교 — **major data 동일 True·major excluded 동일 True(둘 다 비어 있음)·기본 excluded 동일 True·minor data 동일 True·minor sectors 동일 True**(`before2.json` vs `after-minor-major.json`). frozen 골 golden 키 집합 시험(AC-SSG-002·003)도 통과.
  - 유의 기록: 첫 before 실행은 after와 **병렬**로 돌려 `parent_major`가 전부 None인 응답이 나왔다(단독 재실행에서 비재현 — 병렬 probe 간 간섭으로 판단). 전후 비교는 단독 재실행(before2) 결과를 증거로 사용.

### 되돌림 RED 관측 (11건 — 전 건 관측 뒤 복원, `git diff` 0줄 확인)

| # | AC | 되돌림 | 관측 |
|---|---|---|---|
| RED-1 | 001·014 | 라우터 `excluded` 주입 블록 삭제 | `test_ac_ssg_001` FAILED (1 failed) |
| RED-2 | 002 | `ExcludedSectorModel`에 tv 필드를 exclude=True 없이 추가 | `test_ac_ssg_002` + 기존 `test_ac_smg_001` FAILED (2 failed) |
| RED-3 | 003 | 제외 항목용 `compute_tv_snapshot` 재호출 | 기존 `test_ac_smg_011`(호출 횟수 목킹) FAILED — acceptance 정의대로 |
| RED-4 | 004 | 주입 dict에 `rank: None` 추가 | `test_ac_ssg_004` FAILED |
| RED-5 | 005 | `tv_single_member` 주입 False 고정 | `test_ac_ssg_005` FAILED |
| RED-6 | 006 | leader를 `.value`만 복사(사유 상실) | `test_ac_ssg_006` FAILED |
| RED-7 | 007 | reason·스냅숏 존재 가드 삭제(없는 그룹도 결측 주입) | ①no_members·②excess_return_missing **2 failed** — ①은 스냅숏 부재 가드만 지우면 스냅숏 존재가 실질 가드로 남아 ②만 깨진다; acceptance 의도대로 없는 그룹도 `GroupTvMetrics()` 결측 주입까지 해야 ①·②가 같이 깨짐(재관측) |
| RED-8 | 008 | 칩 렌더 JSX 삭제(즉시 null) | smallgroups 3 failed |
| RED-9 | 009 | `tv_single_member` 분기 삭제 | smallgroups 1 failed |
| RED-10 | 010 | 칩 키 존재 가드 제거 | smallgroups 1 failed |
| RED-11 | 012 | `SectorAnalysis.tsx` `excluded={[]}` 배선 끊기 | 신규 부모 시험 FAILED + **기존 `SectorAnalysis.minor`도 1 failed**(제외 중분류가 사라져 기존 단언이 같이 깨짐 — 배선이 실제 소비 경로임을 교차 증명) |

AC-SSG-015 RED: 항목 추가 전 `grep -c "t57\|SPEC-SECTOR-SMALL-GROUPS-001" CHANGELOG.md` = **0** 관측 → 추가 후 **1**(GREEN).

### 단언 조정 1건 (정직 기록)

- **AC-SSG-005의 "1종목 그룹은 tv_single_member == true" 단언**: frozen 픽스처의 1종목 그룹 `주류`는 count=1이지만 유일 종목의 5일 평균 거래대금이 없어 `tv_single_member=False`가 맞다 — spec §5.1이 명시한 "count와 다를 수 있음"과 일치하는 올바른 동작이라 데이터 조건 단언은 성립하지 않는다. 시험 단언을 **"스냅숏이 single로 판정한 그룹은 응답도 true로 전달" + "1종목(count==1) 그룹 존재"**로 조정했다(단언 완화 아님 — 값 전달 정확성은 AC-SSG-001의 스냅숏 일치 단언이 전체 키에 대해 이미 검증). acceptance.md 본문은 수정하지 않았다(소유권 경계).

### AC-SSG-016 범위 검사

`git diff --name-only 68e01b4`가 허용 목록(§2.1 + §2.2 + `.moai/specs/SPEC-SECTOR-SMALL-GROUPS-001/**`) 밖 파일을 포함하지 않는다(정확한 경로 필터로 재검사, exit=1 — 밖 없음). 공유 파일 삭제 열(규칙 10): CHANGELOG 0/README-AI 0/market.ts 0 — 추가만.

## §E.3 Run-phase Audit-Ready Signal

- run_status: audit-ready
- run_complete_at: 2026-12-04
- 구현 커밋: 437e5da (feat(SPEC-SECTOR-SMALL-GROUPS-001): t57 작은 중분류 제외 항목에 거래대금 그룹 지표를 싣는다)
- AC: 16/16 PASS (AC-SSG-013 게이트형 — 측정 명령·출력 §E.2 M4)
- 새 실패: 0 (기준선 실패 집합 동일, tests/test_registry 2건은 병렬 flakiness — 단독 25 passed 비재현)
- 운영 DB·테마 캐시 쓰기: 없음(읽기 전용 조회만, DB size·mtime 전후 동일), 개발 서버 기동: 없음
- 미관측·남은 것: 라이브 화면 실렌더(칩 폭·R5)는 병합 뒤 리더·사용자 몫; aside 파서 실동작은 저장소 밖; 성능 무영향은 코드 판단(새 계산 없음)만.

## §E.4 Sync-phase Audit-Ready Signal

- sync_commit_sha: pending-backfill-t57
- sync_complete_at: 2026-12-04
- 산출물: CHANGELOG.md(신규 블록 — 기존 줄 보존, 삭제 열 0), README-AI.md(excluded[] minor 확장 문단 추가, 삭제 열 0), progress.md 본 갱신, spec.md frontmatter 상태 전환(draft→in-progress는 run 첫 커밋 437e5da에, implemented→completed는 sync 커밋에)
- CHANGELOG 중복 검사: `grep -c "SPEC-SECTOR-SMALL-GROUPS-001" CHANGELOG.md` = 1 (블록 1개)
