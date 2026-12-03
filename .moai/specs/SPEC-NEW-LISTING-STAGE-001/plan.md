# SPEC-NEW-LISTING-STAGE-001 — 구현 계획 (plan.md)

> 배치 원칙: 뒤집힐 가능성이 큰 결정을 위로, 기계적 작업을 아래로. plan 단계 산출물(v0.1.0)이다. 코드는 건드리지 않았고 서버도 띄우지 않았다. 근거는 `research.md`, 요구사항은 `spec.md` §3, 인수 기준은 `acceptance.md`. 코드 줄 번호는 main `32c8772` 기준이고 run M0에서 병합된 main으로 다시 읽는다. 시간 예측은 쓰지 않는다.

---

## 결정이 필요한 질문

워커는 사용자에게 직접 질문할 수 없어(질문 통로는 코디네이터) 아래 4건을 **권장안으로 잠정 채택**하고 SPEC 본문을 그에 맞춰 썼다. 요구사항에 `[잠정 결정 …]` 표시를 달았다. 코디네이터가 다른 안을 고르면 각 항목의 "되돌림 조건"에 적힌 곳만 바뀐다. run 착수(Implementation Kickoff Approval) 전에 확정한다.

### Q1 [잠정 결정(권장안 채택·확인 대기)] 포함된 종목이 섹터·시장 집계의 분모에 들어가나

| 선택지 | 내용 | 영향 |
|---|---|---|
| (a) **현행 유지(권장)** | 분포·섹터 `total`은 이미 미분류를 포함, Stage 2 비율(`stage2_pct`)은 분류 가능 종목만 분모 | 서버 집계 값 불변(코드 근거: R6.3). 시험·화면 수치 변동 없음 |
| (b) 비율 분모에도 포함 | 신규 상장주를 "Stage 2 아님"으로 센다 | 섹터 Stage 2 %가 낮아진다. AC-SAG-026을 뒤집는 별도 SPEC 필요 |

권장 전제조건: "Stage를 모르는 종목을 비율에서 '아님'으로 세지 않는다"가 맞다고 볼 때. 되돌림 조건: (b)를 택하면 `sector_detail_service.py` 분모와 SPEC-SECTOR-AGGREGATION-001 AC-SAG-026 시험이 바뀐다.

### Q2 [잠정 결정(권장안 채택·확인 대기)] 화면 표시·정렬 위치·필터

| 항목 | 권장안 | 대안 |
|---|---|---|
| Stage 칸 | `—` + 툴팁("주봉 이력이 부족해 Stage를 분류할 수 없습니다"), 클래스 `stage-badge--unclassified` | 텍스트 "미분류" 배지 |
| Stage 정렬 | 오름·내림 모두 맨 뒤 | 오름차순에서 맨 앞/뒤를 방향 따라 뒤집기 |
| 필터 | 정수 필터(1~4)는 제외, "미분류" 막대는 해당 행만, 필터 없음은 전체 | 정수 필터에서도 포함 |

권장 전제조건: 기존 `SectorComparePanel`의 "—" 선례와 분포 막대 "미분류" 용어를 따른다. 되돌림 조건: 문구·클래스만 바뀌고 계약은 영향 없음.

### Q3 [잠정 결정(권장안 채택·확인 대기)] 사유 필드(`stage_missing_reason`) 추가 여부

(a) **추가(권장)**: 선택 필드, 기본 `null`, Literal `"insufficient_history"` 1값. 표 툴팁·aside가 이유를 읽는다. `rs_missing_reason`과 짝. (b) 미추가: `stage == null`만으로 판단. 권장 전제조건: 후속에 사유가 더 생길 수 있다(예: 거래정지). 되돌림: 필드 한 줄 삭제.

### Q4 [잠정 결정(권장안 채택·확인 대기)] `sma50`·`sma200`·`chg_1m`의 null 허용

(a) **null 허용(권장)**: 22종목 중 `sma50` 6개·`sma200` 22개·`chg_1m` 3개가 거짓 0이 된다(R2). 타입을 `float | None`으로 넓힌다. (b) 0.0 유지: 계약 변경이 `stage`·`stage_detail` 둘뿐이라 작지만 거짓 0이 화면·정렬에 남는다. 권장 전제조건: 소비처가 null을 이미 견딘다는 확인(R6.2: 타입 외 읽는 곳 없음, `chg_1m`은 `chgMissing` 처리 있음).

---

## 수정 예정 파일 (리더가 병합 순서를 정할 때 쓴다)

run 순서 전제: t48 → t49 → t50 직렬. ⚠ = 다른 같은 웨이브 카드와 겹칠 수 있음.

**[run M0 갱신]** — 아래 줄 번호는 병합된 main(t43~t48 포함, 워크트리 merge 커밋 `f54eb0a`) 기준으로 다시 읽은 값이다. t48 병합으로 stage_service.py·StockTable.tsx의 줄이 밀렸고 `_apply_tv_fields`(t48 신설)가 `all_stocks` 루프 뒤에 배선된다. 구현 전 기준 줄:

| 파일 | 변경 | 겹침 |
|---|---|---|
| `backend/services/stage_service.py` | `all_stocks` 루프(`:427-471`) 제외 분기(`:429-431`) 제거, `stage`·`stage_detail`·`sma50`·`sma200`·`chg_1m` null 처리, `stage_missing_reason` 채움. `stage2_candidates`(`:376` `screen_stage2_entry`, `:393-420` 구성)는 분류 전제라 그대로 | ⚠ **t48**(그룹 배선 `_apply_tv_fields` `:487-489`·`_fill_stock_tv` `:63-92` — 아래 "t48 경로 확인" 참조), ⚠ **t50**(30주선 Stage: Stage 분류 호출부) — 같은 함수 `get_stage_overview`(`:259`) |
| `backend/schemas/stage.py` | `StageStock`: `stage: int`(`:129`)·`stage_detail: str`(`:130`)·`chg_1m: float`(`:134`)·`sma50: float`(`:137`)·`sma200: float`(`:138`) 타입 완화, `stage_missing_reason` 필드 추가(`weak_base` 블록 뒤) | ⚠ t48(tv_share_in_group 등 `:148-153`·`weak_base` `:170` 이미 병합됨), ⚠ t50(30주 Stage 필드 추가 가능) — 같은 클래스 블록 |
| `frontend/src/types/stage.ts` | `Stage2Candidate` 타입 완화(`stage` `:31`·`stage_detail` `:32`·`chg_1m` `:34`·`sma50` `:37`·`sma200` `:38`)·필드 추가(`rs_missing_reason` `:68` 옆), 주석 갱신 | ⚠ t48(tv·weak_base 필드 `:52-71` 이미 병합됨)·t50 |
| `frontend/src/components/StockExplorer/StockTable.tsx` | Stage 칸 null 표시(`:417-424`), `getStageBadgeClass`(`:101-114`), `stage_detail` null 안전(`:370`), 정렬(`:254-262`) | ⚠ t48(빈 상태·collapsedSummary는 이미 병합됨)·t50(Stage 칸에 30주 표시 가능) |
| `frontend/src/components/StockExplorer/StockExplorer.tsx` | 변경 없음 — `:191` `data.all_stocks` 통과, `:199` 푸터 게시, `:155-167` minor 분포가 이미 null을 통과·세는 것을 확인 | — |
| `frontend/src/components/StockExplorer/stockFilter.ts` | 변경 없음 — `isUnclassified`(`:10-12`)가 `stage == null` 허용, 정수 필터(`:53`)는 null 행 제외 — REQ-NLS-011과 이미 일치 | — |
| `frontend/src/components/ChartGrid/ChartGrid.tsx` | `stageMap` 최소 수정 — `:116` `Map<string, number>`·`:156` `map.set(code, stock.stage)` → null 허용(`:148` 생성부·`:156` 세팅부) | — |
| `frontend/src/styles/global.css`(기존 `stage-badge` 클래스 `:2314-2320`) | `stage-badge--unclassified` 스타일(s4 다음 줄 추가) | 낮음 |
| `backend/tests/test_stage_service.py` | `:81-94` 단언 뒤집기(AC-SAG-026 번복) + 신규 시험(AC-NLS-001~003) | ⚠ t48·t50 시험 추가(파일 끝 추가라 충돌은 줄 위치뿐) |
| `backend/tests/test_price_badges_api.py`, `backend/tests/test_value_leaders_api.py` | `PBG_STRIP_KEYS`·`TV_STRIP_KEYS` 정의 다음 줄에 `\|= {"stage_missing_reason"}` 한 줄(`:46-51`·`:56-63`의 마지막 `\|=` 뒤) | ⚠ t48·t50도 새 키를 더하면 같은 위치(줄 추가만) |
| `frontend/src/components/StockExplorer/__tests__/*` (신규·수정) | 아래 acceptance §C — 이 카드는 `StockExplorer.newListingStage.test.tsx` 신규 | — |
| 동결 픽스처 사용 시험(research R7 정정, acceptance §C) | `all_stocks` 24행 증가(재측정: 2026-08-11, 323행 중 24행)에 맞춰 분류된 종목 부분집합으로 좁히거나 행 수 허용 — AC-NLS-004 BASE/AFTER 대조로 실증(변경 전·후 응답 캡처, 분류된 297종목 필드 차이 0) | — |
| `CHANGELOG.md` | sync가 쓴다(공지 문안은 spec §6) | ⚠ 다른 카드도 쓴다 |

### t48 경로 확인(group_by=minor와 신규 상장주)

`get_stage_overview`는 `group_by`를 `_apply_tv_fields(..., group_level=group_by)`(`:487-489`)로만 넘긴다. t48의 종목 단위 그룹 값(`tv_share_in_group`·`tv_rank_in_group`·`is_tv_leader`)은 `_fill_stock_tv`(`:63-92`)가 채우는데, 신규 상장주가 U(m) 스냅숏(`tvm.compute_tv_snapshot`, 일봉 기준)에 없으면 이미 3상태 결측으로 처리한다: `stock_metrics` 없음 → `avg_tv_5d`·`avg_tv_60d`·`ud_tv_ratio`에 `insufficient_history` 사유 결측, `per_stock` 없음 → `tv_share_in_group`에 `not_in_group_universe` 사유 결측 + `tv_rank_in_group`·`is_tv_leader`는 None. 즉 `all_stocks`에 22행이 늘어도 예외 없이 결측 사유로 내려간다. `_apply_price_badge_fields`(`:490-492`)도 `badges.get(name) or missing_badges(...)`라 같은 3상태다(AC-NLS-009의 (c) 경로). 프런트 ChartGrid·StockExplorer의 minor 모드(`:148-171`·`:154-170`)는 `stage ?? null` 경로라 null 행을 그대로 통과한다.

수정 금지: `my_chart/analysis/stage_classifier.py`(분류 정의 불변), `sector_detail_service.py`, `screen_service.py`, 운영 DB·`Output/*.db`, `.claude/settings.json`.

---

## 마일스톤

- **M0 기준선·재확인**(+ t50이 `classify_stage_or_none` null 규칙을 바꾸지 않았는지 확인): 병합된 main 기준으로 이 문서의 모든 파일·줄(`stage_service.py` 제외 분기, `schemas/stage.py` 선언, `StockTable.tsx:99,250,365,418`)을 **다시 읽어** 줄 번호를 갱신한다(t48이 먼저 병합되면 줄이 밀린다). 라이브 22종목 집합을 독립 SQL로 다시 만들고 증거 저장. 회귀 기준선(실패 4·오류 52, vitest 1078, tsc 0)을 측정. 분류 불가 입력 행이 있는 기존 시험을 `grep`으로 다시 확인(research R7). "미분류" 막대 클릭 시 빈 표인 현행 거동 관측. `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 존재 확인.
- **M1 스키마·서버 [대조]**: 먼저 RED(`test_stage_service.py`에 분류 불가 포함·null 단언 추가). 스키마 완화 → 제외 분기 제거 → null 처리 → `stage_missing_reason`. `PBG_STRIP_KEYS`·`TV_STRIP_KEYS` 한 줄 추가(키 추가 전 RED → 후 GREEN 관측).
- **M2 프런트 타입·표시 [대조]**: 타입, `getStageBadgeClass`, Stage 칸, `stage_detail` null 안전, 정렬. 컨테이너(`StockExplorer`)를 그려 null 행이 표에 나오는 시험.
- **M3 필터·푸터**: "미분류" 막대 → 22행, 푸터·표 행 수 일치 시험.
- **M4 회귀·타입·라이브**: 전체 시험, tsc 두 설정, 읽기 전용 라이브 대조(AC-NLS-008·009), 정리.

사용자 결정 Q1~Q4가 확정되기 전에는 run을 시작하지 않는다(Implementation Kickoff Approval).

---

## 위험과 대응

- **R-1 정수 가정 외부 소비자**: aside 스킬 등. 대응: CHANGELOG 공지 + 이 SPEC §6 문안. aside는 `stage: null`을 이미 전제로 기록(research R6.1).
- **R-2 프런트 TypeError/"Snull"**: 대응: AC-NLS-005·006이 컨테이너를 그려 null 행을 렌더, 되돌림 RED로 확인.
- **R-3 동결 픽스처·기준선(감사 D2)**: 동결 픽스처 `weekly.db`에 분류 불가 24행이 있어 이를 쓰는 시험(research R7)의 `all_stocks`가 24행 늘어난다. 대응: M0에서 해당 시험 파일을 변경 **전** 코드로 돌려 기준선 통과를 확인하고, M1 직후 돌려 RED 파일을 목록화해 acceptance §C에 줄 단위로 올린다(분류된 종목 부분집합으로 좁히기). `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 비교(환경 변수 있을 때만, `test_price_badges_api.py:142-144`)는 AC-NLS-004가 skip을 통과로 치지 않는다.
- **R-4 t48·t50 겹침**: 대응: 수정 예정 파일 표 ⚠, M0 재읽기, 직렬 순서.
- **R-5 시험 입력의 분류 불가 행**: `test_stage_service.py:81-92`는 직접 뒤집힌다. 다른 시험은 불변이지만 M0에서 입력 행을 다시 확인한다.
