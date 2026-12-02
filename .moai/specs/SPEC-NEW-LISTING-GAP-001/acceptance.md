# SPEC-NEW-LISTING-GAP-001 — 인수 기준 (acceptance.md)

> 검증 층이다. 각 항목은 `Given / When / Then`이고 명령 또는 관측으로 이진 판정한다. 요구사항은 spec.md §3 `REQ-NLG-NNN`이 가진다. 인수 기준 14개(Tier M 상한 16). 사용자 결정 Q1~Q5는 2026-12-03 확정되었다(plan.md 결정 기록).

---

## §A 읽는 법과 규칙

1. **실행 환경.** 백엔드: `PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"` 후 `"$PY" -m pytest <파일>`. 프런트: `npm --prefix frontend run <script> -- <경로>` 또는 `npx vitest --root frontend`(저장소 루트에서 `vitest`를 직접 부르면 `.claude/worktrees` 시험이 섞여 가짜 실패가 난다). 타입 검사는 `frontend`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `-p tsconfig.test.json`(루트 `-p .`는 빈 통과라 쓰지 않는다).
2. **`[대조]`.** 대조 대상 변경만 되돌린 코드에서 **실제로 RED가 관측돼야** 한다("시험을 썼다"가 아니라 "되돌렸을 때 RED를 봤다", lessons #9). 절차: 되돌림 한 줄 적용 → 해당 시험 실행·RED 출력 저장 → 복원 → GREEN → `git status --short`로 복원 증명. 기대값과 실제값을 같은 식에서 만들지 않는다. 가능하면 차집합 = ∅로 단언한다.
3. **`[불변]`.** 지금도 통과하고 수정 뒤에도 통과해야 하는 회귀 방지. RED가 없는 것이 정상이다.
4. **[HARD] 컨테이너 렌더 규칙.** 새 응답 값(`rs_missing_reason`, `near_52w_high === null`)을 화면까지 잇는 요구사항(REQ-NLG-008·009·011)은 **그 값을 실제로 받아 `StockTable`에 넘기는 부모 `StockExplorer`를 그려서** 확인한다. 대역으로 바꿔도 되는 것은 API 모듈(`api/stage`)과 컨텍스트(`TabContext`가 `activeTab: 'stock-explorer'`를 돌려주고 `SelectionContext`도 대역 — `StockExplorerPbgThresholds.test.tsx:14-24` 선례)뿐이다. `StockTable`·`MetricCell`은 대역으로 바꾸지 않는다. 자식에 prop을 직접 넘기는 단위 시험은 보조일 뿐 이 기준을 채우지 못한다.
5. **밀폐.** 백엔드 시험은 `tmp_path`의 임시 SQLite만 쓴다. 운영 `Output/*.db`는 열지 않는다(라이브 대조 AC-NLG-002만 `mode=ro` 읽기). 서버(`launch-dev.sh`·uvicorn·vite)를 띄우지 않는다.
6. **`[관측]`.** 현행 거동을 아직 읽지 못해 run 단계가 처음 관측해 기록한다. 기대와 다르면 코드 결함이 아니라 SPEC 전제의 변경으로 보고한다.
7. **증거 위치.** RED·되돌림·라이브 대조 출력은 `.moai/state/verify/<session>/`에 둔다(`/tmp` 금지). 기준 커밋 `BASE`는 M0 시점의 `git rev-parse HEAD`다. 증거는 요약만 복사한다(전체 복사 금지).

---

## §B 인수 기준

### AC-NLG-001 — 사유 판정이 네 종목군을 정확히 가른다 (REQ-NLG-002·003·007) `[대조]`

- **Given** 임시 주봉 DB 한 개(최소 열 픽스처가 아니라 `Volume`·`RS_12M` 열을 가진 것): 정상 종목(RS 행 있음) / 거래정지(`Volume=0`, RS 행 없음) / 이력 부족(RS 행 없음, `RS_12M` NULL, `Volume>0`) / 집계 제외(RS 행 없음, `RS_12M` 있음, `Volume>0`) 각 1종목 이상.
- **When** 종목 목록 응답(`all_stocks`)을 만든다.
- **Then** 정상 = `null`, 거래정지 = `halted`, 이력 부족 = `insufficient_history`, 집계 제외 = `excluded`. 한 종목에 사유가 둘 이상 붙지 않는다. Stage 2 진입 후보 응답의 같은 종목(`rs_missing_reason`)도 같은 규칙을 따른다(후보는 RS 임계를 넘어야 하므로 항상 `null`임을 함께 단언).
- **되돌림 한 줄:** `stage_service.py`의 사유 판정에서 `Volume == 0 → halted` 분기를 지운다(거래정지가 `insufficient_history`/`excluded`로 떨어짐). 기대: 거래정지 단언 RED.
- 시험 위치: `backend/tests/test_stage_service.py`(기존 파일에 함수 추가, §C 예외 행).

### AC-NLG-002 — 라이브 분류: 독립 SQL로 만든 기대 집합과 서비스 분류가 같다 (REQ-NLG-003·015) `[관측]` `[대조]`

- **Given** 운영 주봉 DB를 `file:...?mode=ro` URI로만 연 읽기 전용 연결(쓰기 없음). 시험이 아니라 run 단계 검증 스크립트이며 출력을 증거로 저장한다. **기대 집합은 서비스 코드와 별개인 SQL**로 만든다: `M` = 최신 주차 가격 행 중 `relative_strength` 행이 없는 종목(지수 제외), `H_exp` = `M ∩ {Volume IS 0}`, `I_exp` = `M ∩ {Volume IS NOT 0 AND RS_12M IS NULL}`, `E_exp` = `M ∩ {Volume IS NOT 0 AND RS_12M IS NOT NULL}`(REQ-NLG-003의 "그 밖"과 같은 정의).
- **When** 서비스의 사유 판정 함수(`_missing_reason`)가 `M` 각 종목에 낸 사유로 실제 집합 `H`·`I`·`E`를 만든다.
- **Then** `H == H_exp`, `I == I_exp`, `E == E_exp`(집합 동치), 서로 교집합 ∅, `H ∪ I ∪ E == M`. 측정일 2026-12-03 기준 기대값은 105 / 37 / 9, 합 151이지만 **개수가 아니라 집합 동치**를 단언한다. `E_exp`가 비지 않으면 그 종목의 비어 있는 열 이름을 증거에 적는다(현재 `SMA40_Trend_4M`).
- **되돌림 한 줄:** 서비스 사유 판정에서 `RS_12M IS NULL → insufficient_history` 분기를 지운다(이력 부족 37종목이 `excluded`로 떨어짐). 기대: `I != I_exp`, `E != E_exp`로 RED.

### AC-NLG-003 — `rs_12m` 값과 RS 보유 종목의 응답이 그대로다 (REQ-NLG-006·013) `[불변]`

- **STRIP_KEYS 관측 (REQ-NLG-013):** run M0·M6에서 `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR`이 가리키는 기준선이 있으면 `"$PY" -m pytest backend/tests/test_price_badges_api.py backend/tests/test_value_leaders_api.py`를 키 추가 전·후 모두 돌려 전 RED, 후 GREEN을 증거로 남긴다. 기준선이 없으면 skip 출력과 그 사실을 증거에 적는다(키 추가는 코드 근거로 유지).

- **Given** AC-NLG-001의 DB.
- **When** 응답을 만든다.
- **Then** 결측 종목의 `rs_12m == 0.0`이다. RS 보유 종목은 `rs_12m == round(RS_12M_Rating, 2)`이고 `rs_missing_reason is None`이다. `tests/test_rsr_m4_rs1m_responses.py`(82-83행 `rs_12m == round(rs12 or 0.0, 2)`)가 변경 없이 통과한다.

### AC-NLG-004 — 응답 스키마가 선택 필드 하나만 늘고 계약이 유지된다 (REQ-NLG-005) `[대조]`

- **Given** `StageStock` 모델(백엔드 `backend/schemas/stage.py`).
- **When** 필드 목록과 기본값을 읽고(`"$PY" -c "from backend.schemas.stage import StageStock; print(sorted(StageStock.model_fields))"` 출력을 BASE의 같은 명령 출력과 차집합 비교) `tests/test_response_contract.py`를 돌린다.
- **Then** 새 필드는 `rs_missing_reason`뿐이고 기본값 `None`이다. 기존 필드의 이름·타입은 그대로이며 응답 계약 시험이 통과한다.
- **되돌림 한 줄:** `schemas/stage.py`에서 `rs_missing_reason` 선언을 지운다. 기대: 위 필드 차집합 명령의 출력에서 `rs_missing_reason`이 사라지고 AC-NLG-001 시험이 RED.

### AC-NLG-005 — 종목 표 RS 칸이 사유별로 그려진다 (REQ-NLG-008) `[대조]`

- **Given** `StockTable`에 후보 3건: `rs_missing_reason: 'insufficient_history'`, `'halted'`, `'excluded'`(모두 `rs_12m: 0`).
- **When** 렌더한다.
- **Then** RS 칸에 `data-testid="rs-reason-cell"` 요소가 사유별로 나온다: `data-reason="insufficient_history"`는 텍스트 "계산 불가"·`title`에 "53주 미만", `halted`는 텍스트 `–`·`title`에 "거래정지", `excluded`는 텍스트 `–`·`title`에 "순위 계산 대상에서 제외". 세 행 모두 RS 칸(`td[data-col-key="rs_12m"]`) 안에 `metric-cell`이 없다.
- **되돌림 한 줄:** `StockTable.tsx` RS 칸 분기를 되돌려 항상 `<MetricCell value={c.rs_12m} …/>`만 그린다. 기대: 세 행이 모두 "0"으로 그려져 RED.
- 시험 위치: 신규 `frontend/src/components/StockExplorer/__tests__/StockTable.missingReason.test.tsx`(보조).

### AC-NLG-006 — 컨테이너 렌더: 응답의 사유가 `StockExplorer`를 거쳐 칸까지 간다 (REQ-NLG-011) `[대조]` `[HARD §A.4]`

- **Given** `api/stage`의 `fetchStageOverview` 대역이 사유 필드를 담은 후보 3건을 돌려주고, `TabContext`=`stock-explorer`, `SelectionContext` 대역. `StockExplorer`·`StockTable`·`MetricCell`은 진짜를 그린다.
- **When** `StockExplorer`를 `AnalysisParamsProvider`·`DataLoadProvider`로 감싸 그린다.
- **Then** 이력 부족 종목 행의 RS 칸에 "계산 불가"가, 거래정지 종목 행에 `–`와 거래정지 툴팁이 나온다.
- **되돌림 한 줄:** `StockExplorer.tsx`가 `StockTable`에 넘기는 후보를 `candidates.map(({ rs_missing_reason, ...rest }) => rest)`로 임시 매핑해 필드를 뺀다. 기대: 이 시험은 RED이고 AC-NLG-005(자식 단위 시험)는 GREEN으로 남는다 — 컨테이너 시험이 필요한 이유이며 두 결과를 증거에 함께 기록한다.
- 시험 위치: 신규 `frontend/src/components/StockExplorer/__tests__/StockExplorer.missingReason.test.tsx`.

### AC-NLG-007 — 52W고 칸: `null`은 계산 불가, `false`·`true`·`undefined`는 그대로 (REQ-NLG-009) `[대조]`

- **Given** 후보 4건: `near_52w_high: null` / `false` / `true` / 필드 없음.
- **When** `StockTable`을 렌더하고, 같은 `null` 행을 `StockExplorer` 컨테이너로도 렌더한다.
- **Then** `null` 행은 `data-testid="high52-reason-cell"` 요소에 텍스트 "계산 불가"와 `title` "52주 이력이 부족합니다", `false` 행은 `–`, `true` 행은 `●`, 필드 없는 행은 `–`.
- **되돌림 한 줄:** `StockTable.tsx:377-378`을 원래 `{c.near_52w_high ? '●' : '–'}`로 되돌린다. 기대: `null` 행 단언 RED.

### AC-NLG-008 — 사유 없는 종목의 렌더·정렬·배지가 그대로다 (REQ-NLG-010·013·014) `[불변]`

- **When** 기존 종목 표 시험 전부를 변경 없이 실행한다(`StockTable*.test.tsx`, `StockExplorer*.test.tsx`, `StockExplorer.m6`, `M7.perf-mobile`, `rsHeat.injected`, `er2-screens`).
- **Then** 전부 통과한다. 예외가 필요하면 §C 예외 행에 이미 적힌 파일의 적힌 단언만 바꾼다.
- **추가 단언 (REQ-NLG-010, 신규 시험):** 후보 한 건에 `rs_12m: 0`, `rs_1m: 90`, `rs_missing_reason: 'halted'`를 주고 렌더하면 `rs-heat-badge`가 나온다(배지는 `rs_1m`으로만 정해짐). **되돌림 한 줄:** 배지 조건에 `&& !c.rs_missing_reason`을 임시로 붙인다. 기대: 이 단언 RED.

### AC-NLG-009 — 적재 코드·운영 DB 불변 (REQ-NLG-001) `[불변]`

- **When** `git diff --stat BASE..HEAD`와 `git diff --name-only BASE..HEAD`를 본다. 운영 DB는 run 시작·끝에 `shasum -a 256`과 `stat -f %m`을 비교한다.
- **Then** 변경 파일에 `my_chart/db/daily.py`, `my_chart/db/weekly.py`, `backend/services/meta_service.py`, `my_chart/analysis/stage_classifier.py`, `frontend/src/components/ChartGrid/`가 없다. 두 운영 DB의 해시·수정 시각이 같다.

### AC-NLG-010 — dropna 거동 유지: AC-RSR-018이 그대로 통과 (Q2 확정, REQ-NLG-001) `[불변]`

- **When** `tests/test_rsr_m1_denominator.py`와 `tests/test_rsr_characterization.py`를 실행한다.
- **Then** 변경 없이 통과한다(`SMA40_Trend_4M=None` 종목은 등급이 없다).

### AC-NLG-011 — 누락 열이 있는 기존 시험 픽스처에서 쿼리가 깨지지 않는다 (REQ-NLG-004) `[대조]`

- **Given** `RS_12M` 열이 없는 최소 주봉 `stock_prices` 픽스처(예: `tests/test_universe.py:373`의 열 목록), 그리고 `Volume`·`RS_12M` 둘 다 없는 픽스처 하나(예: `tests/test_period_returns.py:107`을 기반으로 두 열을 뺀 임시 테이블).
- **When** `_load_extended_weekly_fields`(또는 이를 부르는 종목 응답)를 호출한다.
- **Then** 예외 없이 응답이 나오고 `rs_missing_reason`은 `null` 또는 `excluded`(열이 없어 `halted`·`insufficient_history`는 나오지 않음)다.
- **되돌림 한 줄:** 열 존재 확인을 지우고 `SELECT …, Volume, RS_12M`을 무조건 읽게 한다. 기대: §C의 기존 백엔드 시험(`test_universe.py` 등)이 `no such column`으로 RED.

### AC-NLG-012 — 타입 검사 오류 0건 (REQ-NLG-012·016) `[불변]`

- **When** `frontend`에서 `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json`과 `./node_modules/.bin/tsc --noEmit -p tsconfig.test.json`을 돌린다(루트 `-p .`는 빈 통과라 쓰지 않는다).
- **Then** 둘 다 **오류 0건**(main 기준선도 0건)이다. 출력은 `.moai/state/verify/<session>/`에 저장한다.

### AC-NLG-013 — 범위 점검 (변경 허용 목록) (REQ-NLG-001) `[불변]`

- **When** `git diff --name-only BASE..HEAD`를 §C-2 허용 목록과 대조한다.
- **Then** 허용 목록 밖의 변경 파일이 0건이다. `CHANGELOG.md`는 sync 단계에서만 바뀐다(run 단계에서는 0건).

### AC-NLG-014 — 라이브 화면 확인 (REQ-NLG-008·009, 리더, 병합 뒤) `[관측]`

- **Given** 병합 뒤 개발 서버를 리더가 띄운 상태(작업자는 띄우지 않는다).
- **When** 리더가 ego-browser로 종목 탐색 표를 열어 결측 종목(예: 거래정지 `KC그린홀딩스`, 이력 부족 `글로벌테크놀로지`)을 찾는다.
- **Then** RS 칸이 "0"이 아니라 각각 `–`(거래정지 툴팁)와 "계산 불가"(이력 부족 툴팁)로 보인다. 스크린샷을 증거로 둔다. (dev 서버 재시작 후 확인 — 프로바이더 낡은 effect 주의.)

---

## §C 기존 시험 영향 전수 조사와 변경 허용 목록

방법: 이 카드가 바꾸는 이름 — `StageStock`, `rs_12m`, `near_52w_high`, `_load_extended_weekly_fields`, `StockTable`의 RS 칸·52W고 칸 — 을 `grep -rn`으로 `backend/tests`, `tests`, `frontend/src`(`__tests__` 포함)에서 찾았다(2026-12-03, HEAD `eb55199`).

### C-1. 영향 분석

| 기존 시험 파일 | 영향 | 바뀔 수 있는 단언(한 줄) | 판정 |
|---|---|---|---|
| `backend/tests/test_stage_service.py` | 신규 시험을 **추가**하는 파일. 이 파일의 주봉 픽스처는 `Volume`·`RS_12M` 열을 가진다(`:25`·`:33`). | 기존 단언 변경 없음. 사유 판정 시험 함수 추가. | 예외 행(추가) |
| `backend/tests/test_price_badges_api.py` | 주봉 픽스처 열 목록에 `RS_12M`·`SMA50…`이 없다(`:166-172`: `Volume, VolumeSMA10, CHG_*, SMA10…, MAX52`). 새 쿼리가 열을 무조건 읽으면 `no such column`. | 열 존재 확인(REQ-NLG-004)이 있으면 단언 변경 없음. | `[관측]` M0, 변경 없을 것으로 예상 |
| `backend/tests/test_value_leaders_api.py` | 같은 이유(`_F3_WEEKLY_COLS`에 `RS_12M` 없음, `:377-378`). | 단언 변경 없음. | `[관측]` |
| `backend/tests/test_price_badges_api.py`, `backend/tests/test_value_leaders_api.py` | 동결 기준선(`tests/fixtures/frozen/aggregation-2026-08-11`)과 응답 전체를 비교한다(`:157`, `:179`·`:208`). 제외 집합 `PBG_STRIP_KEYS`(`:46`)·`TV_STRIP_KEYS`(`:56`)에 없는 새 응답 키는 "기존 필드가 바뀌었다"로 RED가 된다(캡처가 `/api/stage/overview`를 포함함을 `scripts/spec_checks/capture_price_badges_baseline.py`·`capture_value_leaders_baseline.py`의 요청 목록과 `capture_data_freshness_baseline.py:162`에서 확인). 단 이 비교는 `PBG_BASELINE_DIR`·`VLD_BASELINE_DIR` 환경 변수가 있을 때만 돌고, 없으면 skip이다. `rs_missing_reason`은 `all_stocks`에 새 키로 들어간다(값 `None`도 키 존재). | 제외 집합에 `rs_missing_reason`을 더한다 — 정의 **다음 줄**에 `PBG_STRIP_KEYS \|= {"rs_missing_reason"}`·`TV_STRIP_KEYS \|= {"rs_missing_reason"}` 한 줄 추가(기존 줄 불변, 줄 끝 추가 방식이 t40과 같은 줄에서 충돌하지 않도록). | **예외 행 확정**. 기준선 디렉터리가 있으면 run M0에서 키 추가 전 RED를 먼저 관측하고 추가 뒤 GREEN. 기준선 디렉터리가 없으면 skip이라 관측 불가 — 그 사실을 증거에 적고 위 코드 근거로 줄을 추가한다 |
| `tests/test_universe.py` | 주봉 픽스처가 `Volume, VolumeSMA10, MAX52`만 있다(`:373`). | 단언 변경 없음. | `[관측]` (AC-NLG-011) |
| `tests/test_period_returns.py` | 주봉 픽스처 두 곳(`:107`, `:252`) — 둘째는 `Name, Date, Close, Volume…, MAX52`뿐. | 단언 변경 없음. | `[관측]` |
| `tests/test_market_api.py` | 주봉 픽스처가 전체 열을 가진다(`:33-35`). 응답에 새 필드가 늘 뿐. | 정확 일치(`==`로 전체 딕셔너리 비교)가 있으면 새 키 때문에 바뀜. | `[관측]` M0에서 `==` 비교 유무 확인 |
| `tests/test_response_contract.py` | `StageStock` 직접 열거 없음(`MAX52`·`StageStock` 0건). 응답 형태 일반 검사(`:224` `{"value","reason"}` 봉투 탐색)는 문자열 필드라 영향 없음. | 단언 변경 없음. | `[불변]` |
| `tests/test_rsr_m4_rs1m_responses.py` | `rs_12m == round(rs12 or 0.0, 2)`(`:82-83`)·`rs_1m is None`(`:77`). Q5 확정(0.0 유지)으로 그대로 통과. | 변경 없음. | `[불변]` |
| `tests/test_sag_m6_router_wiring.py`, `tests/test_ac_sag_037_endpoint_date_consistency.py`, `tests/test_m6_gap_closure.py` | `/api/stage` 경로를 부르는 시험. 새 필드는 추가일 뿐. | 키 집합 정확 일치가 있으면 바뀜. | `[관측]` M0 |
| `tests/fixtures/golden/pre-sector-ux/stage-overview.json` + `tests/test_golden_baseline.py` | 골든은 `distribution`·`by_sector` 키 존재와 금지 문자열만 단언(`:177-211`). `all_stocks`의 새 필드는 영향 없음. | 변경 없음. | `[불변]` |
| `tests/test_rsr_m1_denominator.py`, `tests/test_rsr_characterization.py` | `weekly.py` 불변이라 통과해야 한다(AC-NLG-010). | 변경 없음. | `[불변]` |
| `frontend/src/components/common/__tests__/er2-screens.test.tsx` | `nullStock`이 `near_52w_high: null`(`:49`)이고 종목 표를 렌더한다(`:103-120`). 새 52W고 칸이 `null`을 "계산 불가"로 그린다. | `missing`(data-state) 셀 9개·텍스트 집합 `{'–'}` 단언(`:113-117`)은 52W고 칸이 `metric-cell`이 아니거나 `insufficient` 상태로 그려지면 영향 없음. 칸을 `metric-cell` `missing`으로 그리면 9→10으로 바뀐다. | `[관측]` M4. 구현은 `insufficient`/비 metric-cell로 해서 변경 없음을 목표. 변경이 필요하면 예외 행. |
| `frontend/src/components/StockExplorer/__tests__/StockTable.test.tsx`, `StockTable.m4`, `StockTable.rsHeat`, `StockTablePriceBadges`, `StockTableTv`, `StockTable.rsHeat`·`rsHeat.injected`(utils) | 사유 필드가 없는(`undefined`) 후보 → 새 분기를 타지 않는다. `near_52w_high`가 `null`인 후보는 위 `er2`뿐이다(`grep -rn "near_52w_high: null"` → `er2-screens.test.tsx:49` 1건). | 단언 변경 없음. | `[불변]` |
| `StockExplorer.test.tsx`, `.m6`, `.scroll`, `1WDefinition`, `ThemeTags`, `PbgThresholds`, `M7.perf-mobile` | `vi.mock('../../../api/stage', () => ({ fetchStageOverview: vi.fn() }))` 선례(`m6:11`). 새 호출을 추가하지 않으므로(응답 필드만 늘어남) 대역이 새 호출을 놓칠 일이 없다. | 단언 변경 없음. | `[불변]` |
| `frontend/src/types/__tests__/stage.test.ts`, `stock_stage.test.ts` | `StageStock` 타입 형태 시험. 선택 필드 추가는 영향 없음. tsconfig.test.json 오류 0건(AC-NLG-012). | 변경 없음. | `[불변]` |

| `StatusBar.visibleCount.test.tsx`, `stockTableColumns.test.ts`, `api/__tests__/stage.test.ts`, `DataFreshnessApp.test.tsx` | `rs_12m`·`near_52w_high` 이름이 들어 있어 grep에 걸렸으나 새 분기를 타지 않는 픽스처·타입 시험. | 단언 변경 없음. | `[불변]` (M0에서 실행 확인) |
| `backend/tests/test_data_freshness_api.py`, `tests/test_consumer_dates.py` | 주봉 픽스처 열이 최소(`RS_12M` 없음). `test_consumer_dates.py`는 `stage_service.py` 소스를 문자열로 훑는다(`:230`·`:352` 부근) — 쿼리 문자열 변경이 그 정적 단언에 걸리는지 확인 필요. | 단언 변경 없음 예상. | `[관측]` M0, 걸리면 예외 행 |

**모의(mock) 확인.** 이 카드는 새 API 호출·새 api 모듈 함수를 추가하지 않는다(응답 필드만 늘어난다). 따라서 `vi.mock('…/api/stage')`를 쓰는 시험이 "새 호출이 모의에 없어서" 깨질 일은 없다. 이 점을 M0에서 `grep -rn "vi.mock.*api" frontend/src/components/StockExplorer`로 한 번 더 확인해 기록한다.

### C-2. 변경 허용 목록 (범위 점검, AC-NLG-013)

| 파일 | 허용 변경 | 비고 |
|---|---|---|
| `backend/schemas/stage.py` | `StageStock.rs_missing_reason` 선택 필드 | |
| `backend/services/stage_service.py` | 확장 쿼리 열 추가, 사유 판정, 두 생성부 전달 | |
| `frontend/src/types/stage.ts` | 선택 필드 타입 | |
| `frontend/src/components/StockExplorer/StockTable.tsx` | RS 칸·52W고 칸 렌더 | |
| `backend/tests/test_price_badges_api.py` | **예외 행(확정)** — `PBG_STRIP_KEYS` 정의 다음 줄에 `PBG_STRIP_KEYS \|= {"rs_missing_reason"}` 한 줄 추가(추가만) | 웨이브 A에서 t40도 같은 위치에 키를 더할 수 있음 |
| `backend/tests/test_value_leaders_api.py` | **예외 행(확정)** — `TV_STRIP_KEYS` 정의 다음 줄에 `TV_STRIP_KEYS \|= {"rs_missing_reason"}` 한 줄 추가(추가만) | 같음 |
| `backend/tests/test_stage_service.py` | **예외 행** — 사유 판정 시험 함수 추가(기존 단언 변경 없음) | |
| `frontend/src/components/StockExplorer/__tests__/StockTable.missingReason.test.tsx` | 신규 | |
| `frontend/src/components/StockExplorer/__tests__/StockExplorer.missingReason.test.tsx` | 신규 | |
| `frontend/src/components/common/__tests__/er2-screens.test.tsx` | **예외 행(조건부)** — M4에서 52W고 칸 렌더가 `missing` 셀 수(9)를 바꿀 때만, 그 한 단언만 | 바뀌지 않도록 구현하는 것이 목표 |
| `tests/test_consumer_dates.py`·`tests/test_market_api.py` 외 §C-1에서 `[관측]`이 `==` 키 집합 비교를 드러낸 파일 | **예외 행(조건부)** — 새 키 하나를 기대 집합에 더하는 한 줄 | M0에서 발견되면 이 표에 파일·단언을 추가하고 리더에게 보고 |
| `CHANGELOG.md` | sync 단계가 항목을 쓴다(run 단계 변경 0건) | |
| `.moai/specs/SPEC-NEW-LISTING-GAP-001/**` | SPEC 문서·progress.md | |

허용 목록 밖: `my_chart/db/*.py`, `backend/services/meta_service.py`, `my_chart/analysis/stage_classifier.py`, `frontend/src/components/ChartGrid/*`, `.claude/settings.json`, 운영 DB·테마 캐시.

### C-3. 한 줄 요약 (리더용)

기존 시험 중 **실제로 깨질 가능성이 큰 것은 없다**. 추가 필드와 `=== null` 한정 분기로 설계했기 때문이다. 다만 두 곳은 M0/M4에서 관측해야 한다: ① 열이 부족한 기존 주봉 픽스처(`test_price_badges_api`·`test_value_leaders_api`·`test_universe`·`test_period_returns`)에서 새 열 읽기가 `no such column`을 내지 않는지(AC-NLG-011), ② `er2-screens.test.tsx`가 `near_52w_high: null` 픽스처의 `missing` 셀 수 9를 유지하는지.
