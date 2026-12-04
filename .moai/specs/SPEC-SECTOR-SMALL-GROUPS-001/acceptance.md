# SPEC-SECTOR-SMALL-GROUPS-001 acceptance

## 1. 인수 기준 (16개)

각 AC에 "되돌림 RED"(한 줄을 되돌리면 실패해야 하는 구체적 방법)를 둔다. 게이트형 AC(013)는 되돌림 RED 대신 측정 명령을 둔다. 백엔드: 레포 루트에서 `.venv/bin/python -m pytest …`(HOME·`AI_REPORT_GOOSE_HARNESS_DIR` 격리). 프런트: `npm --prefix frontend run test -- <파일>`.

- **AC-SSG-001 (REQ-001)**: 합성 DB(구성 3종목 그룹 포함)로 `GET /api/sectors/ranking?group_by=minor` 응답의 `excluded[]`(사유 `insufficient_members`) 항목에 tv 키 8개가 모두 있고 값이 `compute_tv_snapshot().group_metrics[그룹]`과 같다. 되돌림 RED: 라우터의 `excluded` 주입 한 줄 삭제 → 키 부재로 실패.
- **AC-SSG-002 (REQ-002)**: 기본 응답 `excluded[]`가 비어 있지 않은 픽스처에서 `excluded[0]` 키 집합이 `default-keysets.json`의 `excluded_item_keys`와 같다(비어 있으면 실패 처리 — 공허 통과 방지). 되돌림 RED: `ExcludedSectorModel`에 `tv_multiple_5d_60d` 필드를 기본값으로 추가 → 실패.
- **AC-SSG-003 (REQ-003)**: minor 응답의 `data[]`·`sectors[]` 항목 키 집합이 변경 전과 같고 `data[]` 항목 `member_count >= 5`이며, `compute_tv_snapshot` 호출 횟수가 기존 시험(AC-SMG-011 `{"map":5,"agg":2,"tv":1}`)과 같다. 되돌림 RED: 제외 항목용으로 `compute_tv_snapshot`을 한 번 더 호출 → AC-SMG-011 실패. (작은 그룹을 `data[]`에 넣도록 분기를 바꾸면 AC-SMG-004 단언도 실패.)
- **AC-SSG-004 (REQ-004)**: minor `excluded[]`에서 `insufficient_members` 항목의 키 집합은 정확히 `{sector, reason, count}` ∪ tv 키 8개, 그 외 사유 항목은 `{sector, reason, count}`이다(허용 목록 단언 — `rank`, `composite_score`, `returns`, `excess_returns`, `cap_weighted_available`, `rs_avg`, `stage2_pct`, `nh_pct` 부재 포함). 되돌림 RED: 주입 dict에 `rank: None` 한 줄 추가 → 실패.
- **AC-SSG-005 (REQ-005)**: 1종목 그룹은 `tv_single_member == true`이고 `count == 1`, 2종목 그룹의 `tv_breadth_5d` 값은 0/50/100 중 하나, 모든 항목에서 `count`가 구성 종목 수와 같고 `tv_sample_n` 같은 새 표본 키가 없다. 되돌림 RED: `tv_single_member` 주입을 `False`로 고정 → 실패.
- **AC-SSG-006 (REQ-007)**: 대장 칸이 사유인 그룹(합성 DB: 1위 5일 평균 거래대금 50억 미만)의 `tv_leader_name`이 사유 상태로 전달된다(빈 값 아님). 되돌림 RED: 주입 시 `tv_str_metric_model` 값 대신 `.value`만 복사 → 실패.
- **AC-SSG-007 (REQ-006, REQ-012)**: ① `no_members` 항목 ② `excess_return_missing` 항목(5종목 이상, `data[]`에 `rank: null`로도 존재) ③ `daily_db_path=None` ④ 스냅숏 계산 예외 픽스처 모두에서 응답이 200이고 해당 항목에 tv 키가 없으며 기존 `excluded[]` 필드가 같다. 되돌림 RED: 수집 코드(서비스의 제외 항목 값 모으기)에서 `reason == "insufficient_members"`·스냅숏 존재 가드를 삭제 → ①·②에서 실패.
- **AC-SSG-008 (REQ-008)**: `SectorRankingTable` 제외 블록 렌더 시험: 생명보험 항목(배수 1.45, 대장 삼성생명, 동반 100%, 그룹 액션 참, count 3)에 `excluded-sector-tv-chips` 안의 `excluded-tv-multiple`="1.45배", `excluded-tv-leader`="삼성생명", `excluded-tv-breadth`="동반 100%", `excluded-tv-action`="액션", `excluded-tv-sample`="n=3"이 있다. 되돌림 RED: 칩 렌더 JSX 삭제 → 실패.
- **AC-SSG-009 (REQ-008)**: 1종목 항목에 `excluded-tv-single`(텍스트 "단일")이 있고, 대장이 사유(`below_liquidity_floor`)인 항목의 `excluded-tv-leader`에 사유 문구('1위 종목이 유동성 하한 미달', 기존 사유 맵 `SectorRankingTable.tsx:98` 재사용)가 보이며, `hoverOnlyElements`(title 전용 정보)가 없다(M7.perf-mobile 방식). 되돌림 RED: `tv_single_member` 분기 삭제 → 실패.
- **AC-SSG-010 (REQ-008, REQ-009)**: tv 키가 없는 `excluded` 항목은 칩 영역이 렌더되지 않고, 기존 `excluded-sector-meta` 텍스트(`— {reason} (n={count})`)가 그대로이며 기존 `SectorRankingTable.m4.test.tsx`·`M7.regression-gate.test.tsx`가 수정 없이 통과한다. 되돌림 RED: 칩 렌더에서 키 존재 가드 제거 → undefined 표시로 실패.
- **AC-SSG-011 (REQ-009)**: 메타 텍스트 보존. 되돌림 RED: 메타 템플릿에서 `(n={count})`를 지우면 기존 m4 시험이 실패한다(AC-SSG-010의 기존 시험 통과가 곧 이 AC의 증거).
- **AC-SSG-012 (REQ-010)**: 부모 컨테이너 렌더 시험: `SectorAnalysis`를 minor ranking 응답(tv 키 포함 `excluded[]`)으로 렌더하면 표 제외 블록에 칩(`excluded-tv-multiple`)이 나타난다. 되돌림 RED: `SectorAnalysis.tsx:359` 부근의 `excluded` prop 전달을 `[]`로 바꾸면 실패(소스 수정 없는 확정안에서는 이 시험이 배선 회귀 감시자다).
- **AC-SSG-013 (게이트)**: ① (비교 기준은 M0에서 기록한 병합 후 main 끝) `frontend/`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`, `-p tsconfig.test.json` 오류 0건(M0에서 node_modules 준비 후 기준선 0 재측정). ② 백엔드 `backend/tests`+`tests` 실패 집합이 `baseline-fail-set-4a23a86.txt`(실패 4/오류 52, M0에서 병합 후 main으로 재기록한 집합이 있으면 그것)와 같거나 작다(정렬한 node-id 집합 비교, 합집합이 기준선의 부분집합). ③ vitest 통과 수 ≥ 1154 + 신규, 기존 수집 실패 1건(`e2e/preset-flow.spec.ts`)만 남는다. 되돌림 RED 없음(게이트형).
- **AC-SSG-014 (REQ-001, 실데이터 읽기 전용)**: 운영 DB 사본(쓰기 없음)으로 minor 응답을 호출해 12개 작은 그룹 모두에 tv 키가 있다(필수). 같은 기준일이면 생명보험 배수 1.45(소수 둘째 자리)·대장 삼성생명·액션 참(research §3)도 일치(조건부). 되돌림 RED: 라우터 주입 삭제 → 12/12 키 존재 단언 실패.
- **AC-SSG-015 (REQ-011)**: `grep -c "t57\|SPEC-SECTOR-SMALL-GROUPS-001" CHANGELOG.md`가 1 이상(현재 0)이고 README-AI.md `excluded[]` 설명에 minor 확장 문장이 있다. 되돌림 RED: CHANGELOG 항목을 빼면 grep 횟수가 0.
- **AC-SSG-016 (범위)**: `git diff --name-only <M0에서 기록한 병합 후 main 끝 SHA>`가 허용 목록 밖 파일을 포함하지 않는다. 허용 목록 = §2.1 + §2.2 + 실제 쓴 §2.3 예외 + `.moai/specs/SPEC-SECTOR-SMALL-GROUPS-001/**`. 되돌림 RED: 허용 밖 파일(예: `sector_metrics.py`)을 건드리면 목록 검사 실패.

## 2. 변경 허용 파일

### 2.1 새 파일
- `backend/tests/test_sector_small_groups_api.py`
- `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTable.smallgroups.test.tsx`
- `frontend/src/components/SectorAnalysis/__tests__/SectorAnalysis.smallgroups.test.tsx`

### 2.2 수정 소스
`backend/services/sector_ranking_service.py`, `backend/routers/sectors.py`, `backend/schemas/envelope.py`(보조 필드가 필요할 때만), `frontend/src/types/market.ts`, `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx`, `README-AI.md`, `CHANGELOG.md`.

### 2.3 기존 시험 — 수정 없이 통과해야 하는 목록과 예외

수정 없이 통과해야 한다(걸리면 구현을 고친다): `tests/test_sector_group_by.py`(AC-SMG-011·023), `backend/tests/test_group_by_api.py`(131-147, 354-374, 415-420), `tests/test_response_contract.py`, `tests/test_sag_m6_router_wiring.py`, `tests/test_sector_ranking_sectors_unify.py`, `tests/test_sector_history_provisional.py`, `tests/test_sector_history_rank_alignment.py`, `tests/test_universe.py`, `backend/tests/test_stage_30w_api.py`, `tests/test_sector_metrics.py`, `tests/test_rsr_m4_rs_med.py`, `tests/test_period_returns.py`, `tests/test_consumer_dates.py`, `tests/test_ac_sag_037_endpoint_date_consistency.py`, 프런트 `SectorRankingTable.m4`·`M7.regression-gate`·`SectorAnalysis.*`·`BumpChart.m4`·`asof-screens`·`StockExplorer/M7.perf-mobile`.

수정이 허용되는 예외 후보:
| 시험 | 사유 |
|---|---|
| `backend/tests/test_value_leaders_api.py` `TV_STRIP_KEYS`(56-67) | minor `excluded[]`에 같은 이름의 tv 키가 생기면 불변 비교가 이 키를 벗기는 방식이라 통과할 가능성이 높다. 걸리면 벗기기에 `excluded[]` 항목 순회를 추가한다(M0에서 확인). |
| `backend/tests/test_group_by_api.py` 354-374 | 단언을 늘리는 것만 허용(삭제·완화 금지). |

## 3. 완료 정의 (DoD)

1. AC-SSG-001~016 전부 PASS(명령과 출력 원문을 progress.md §E.2에 기록).
2. 되돌림 RED가 있는 AC는 되돌림 → 실패 출력 → 복원 → 통과를 한 번씩 관측했다.
3. 게이트(AC-013) 통과, 허용 목록 밖 변경 없음, 운영 DB·테마 캐시 쓰기 없음, 개발 서버 기동 없음.
4. 확정 결정 D1~D4와 aside 회신용 계약 요약이 spec.md §5에 있다(2026-12-04 반영 완료).
5. 진행 기록(`progress.md §E.2`)과 결정 반영(`spec.md`)은 run 단계의 문서 갱신이며 AC-016 허용 목록(`.moai/specs/SPEC-SECTOR-SMALL-GROUPS-001/**`)에 포함된다.
