# SPEC-SECTOR-SMALL-GROUPS-001 plan

## §A 목표, Tier, PRESERVE

### A.1 목표
`group_by=minor`의 `excluded[]` 항목(구성 5종목 미만 중분류)에 거래대금 그룹 지표 8개를 선택 키로 싣고, 제외 블록에 칩으로 보여 준다. (spec §3 REQ-SSG-001~011)

### A.2 Tier
Tier M (영향 파일 약 8~10개, LOC 300~1000 미만 예상). 산출물 3개(spec/plan/acceptance) + research.md·progress.md. REQ 12, AC 16 (상한 16 이내).

### A.3 접근 (권장안 기준, 결정 D1~D4 승인 가정)
1. `_apply_tv_fields`(`sector_ranking_service.py:62-91`)가 **이미 계산한 같은 스냅숏**의 `group_metrics`에서 `excluded[]`(사유 `insufficient_members`) 이름에 해당하는 항목을 모아, 응답 모델의 직렬화되지 않는 보조 필드(pydantic `exclude=True`)로 붙인다. 서비스 반환 타입은 바꾸지 않는다(직접 호출 시험 다수 — §C-2 목록). 스냅숏을 두 번째로 계산하지 않는다(`compute_tv_snapshot` 호출 횟수 1 유지, AC-SMG-011).
2. 라우터는 `group_by == "minor"`일 때만 `payload["excluded"]` 각 항목에 그 값을 합친다(`parent_major` 주입 선례, `routers/sectors.py:76-84`). 기본 응답 경로는 건드리지 않는다.
3. 프런트: `ExcludedSector` 타입에 선택 필드 추가, `SectorRankingTable` 제외 블록에 칩 렌더. 기존 텍스트 노드는 유지.
4. 문서: README-AI.md, CHANGELOG.md.

### A.4 PRESERVE (건드리지 않는다)
- `my_chart/analysis/sector_metrics.py` 전체(AG-4/AG-5, `compute_*`, `_rank_sectors`)
- `my_chart/analysis/trading_value_metrics.py`(읽기만)
- `backend/services/stage_service.py`, stage 응답, `backend/services/sector_detail_service.py`
- 대분류 응답 경로, `tests/fixtures/golden/**`(읽기만 — 키 집합 변경 금지)
- `.claude/settings.json`, 운영 DB, 테마 캐시, `.moai/state/session-memo.md`

## §B 위험 (spec §6 요약)
R1 소표본 오독 / R2 기본 키 집합 / R3 TV_STRIP_KEYS / R4 t51·t52 병합 이동 / R5 칩 폭.

## §C-2 서비스 직접 호출 시험 (반환 타입·스냅숏 호출 횟수에 민감, 수정 금지)

`tests/test_sector_group_by.py`(AC-SMG-011 `counts == {"map":5,"agg":2,"tv":1}` 156-179행, AC-SMG-023 50-75·190-202행), `backend/tests/test_stage_30w_api.py:356`, `tests/test_response_contract.py:272`, `tests/test_sector_metrics.py:22`, `tests/test_rsr_m4_rs_med.py`, `tests/test_period_returns.py`, `tests/test_consumer_dates.py`, `tests/test_ac_sag_037_endpoint_date_consistency.py`. 구현은 이 시험을 수정 없이 통과해야 한다.

## §C 수정 예정 파일 (main 4a23a86 기준, t51/t52 겹침 표시)

| # | 파일 | 변경 | t51 겹침 | t52 겹침 |
|---|---|---|---|---|
| 1 | `backend/services/sector_ranking_service.py` | 스냅숏에서 제외 항목용 값 모으기(`_apply_tv_fields` 인접) | 없음 | 없음(stage_service와 별개 파일) |
| 2 | `backend/routers/sectors.py` | minor일 때 `excluded[]`에 값 주입 | 없음 | 없음 |
| 3 | `backend/schemas/envelope.py` | 직렬화 제외 보조 필드를 `ExcludedSectorModel` 쪽이 아니라 `EnvelopeMixin`(envelope.py)에 둔다(`SectorRankingResponse`는 `schemas/sector.py:71`이라 허용 밖) | 없음 | **확인 필요**: t52가 `schemas/stage`를 만지지만 envelope은 별개 파일. M0에서 diff 확인 |
| 4 | `frontend/src/types/market.ts` | `ExcludedSector` 선택 필드 | 없음 | **확인 필요**: t52 "types"가 이 파일을 가리키면 같은 파일 편집 — M0에서 병합본 확인 |
| 5 | `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | 제외 블록 칩 | 없음(t51은 SectorAnalysis/MarketContext) | 없음 |
| 6 | `frontend/src/components/SectorAnalysis/SectorAnalysis.tsx` | **권장안에서는 수정 없음**(excluded 배열을 그대로 통과). 시험만 추가 | **겹침 가능**(t51 로딩 게이트가 같은 파일) — 소스 수정이 없으므로 충돌 낮음 | 없음 |
| 7 | `README-AI.md` | `excluded[]` 설명 갱신 | 없음 | 없음 |
| 8 | `CHANGELOG.md` | 항목 추가 | 없음 | 없음(다른 카드와 같은 파일 줄 충돌 가능, 병합 시 해소) |
| 9 | 새 시험: `backend/tests/test_sector_small_groups_api.py`, `frontend/.../SectorRankingTable.smallgroups.test.tsx`, `.../SectorAnalysis.smallgroups.test.tsx` | 신규 | 없음 | 없음 |

## §D 마일스톤

- **M0 — 병합본 재확인 (선행 조항)**: 먼저 백엔드 가상환경(`.venv`)과 프런트 `node_modules`가 이 워크트리에 없으므로 둘 다 준비한다(백엔드는 기준 체크아웃의 `.venv/bin/python`을 절대 경로로 쓴다). 병합 직후 main 끝(t51·t52 포함)의 SHA를 progress.md에 기록해 AC-013·016의 비교 기준으로 쓰고, 그 main에서 백엔드 실패 집합을 다시 기록한다. 또한 `npm --prefix frontend ci`(또는 기준 체크아웃의 node_modules 연결)로 프런트 시험 환경을 갖추고 기준선(tsc 0, vitest 1154)을 **재측정**한다. 이 plan 단계에서는 pytest·vitest·tsc를 돌리지 않았으므로 기준선 수치는 리더 인계값이다(미검증). run은 t51·t52 병합 뒤에 시작하므로, 이 plan의 모든 파일·줄 번호·함수 이름·키 이름을 **병합된 main에서 다시 읽고** 어긋나면 SPEC 본문 갱신을 blocker 보고로 올린다. 특히: `_apply_tv_fields`(sector_ranking_service.py:62-91, `_apply_group_metrics` 46-59), 라우터 minor 주입(sectors.py:76-84), `ExcludedSectorModel`(envelope.py:140-145), `SectorRankingTable.tsx` 제외 블록(458-475), `TV_STRIP_KEYS`(test_value_leaders_api.py:56-67), 골든 `default-keysets.json`. 기준선 파일: 이 SPEC 폴더의 `baseline-fail-set-4a23a86.txt`(리더 원본 `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t50-fail-set.txt`의 사본 56줄: 실패 4 + 오류 52). 비교는 정렬한 node-id 집합 기준.
- **M1 — 백엔드 RED**: AC-SSG-001~007 시험을 먼저 쓰고 실패를 관측(합성 DB로 작은 그룹 포함 minor 응답).
- **M2 — 백엔드 GREEN**: 서비스·라우터·(필요 시) envelope 보조 필드. 되돌림 RED 확인.
- **M3 — 프런트 RED/GREEN**: 타입, 제외 블록 칩, 부모 컨테이너 렌더 시험(SectorAnalysis → 표).
- **M4 — 문서·검증**: README-AI, CHANGELOG, tsc 2종, 백엔드 실패 집합 비교, vitest, 운영 DB 읽기 전용 프로브(AC-SSG-014).

M별 3개 이상 파일 수정 구간(M2, M3)은 파일 단위로 나눠 보고한다.

## §E~§F

해당 없음(plan 단계 산출물에 별도 §E·§F 섹션을 두지 않는다).

## §G 결정과 사용자 질문

### G.1 M0 재확인 조항
위 M0. 재확인 결과 구조 차이로 방식이 바뀌면(예: 보조 필드 방식) plan 본문 갱신 후 진행한다.

### G.3 사용자 결정 대기 항목 (worker_done 질문으로 전달)
- D1 위치: (가) data[] null / **(나) excluded[] 키 추가(권장)** / (다) 별도 배열. 전제: aside가 키 추가에 안 깨짐.
- D2 지표·최소 표본: **8개 전부·1종목 포함(권장)** / 3개만 / 등가중 포함 · 최소 2·3종목. 전제: 소비자가 count·single_member를 함께 읽음.
- D3 표본 표시: **count 재사용(권장)** / 새 키.
- D4 화면: **제외 블록 칩(권장)** / 표 행 편입.
