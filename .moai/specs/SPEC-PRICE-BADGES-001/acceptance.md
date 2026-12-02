# SPEC-PRICE-BADGES-001 인수 기준

> 이 문서는 검증 층이다. 각 항목은 `AC-PBG-###` 이름표가 붙은 Given/When/Then이며, 이진(통과·실패)으로 판정 가능한 명령을 갖는다. 요구사항 원문은 `spec.md` §3(GEARS). 아래 명령은 이 SPEC 작성 중 **실행하지 않았다**(미검증). run 단계가 실행하고 명령과 출력 원문을 `progress.md` §E.2에 기록한다.
>
> **의존 결정**: 이 문서는 plan.md §G의 D1~D8 **권장안을 모두 가정한다**. 어느 결정이 어느 REQ·AC를 바꾸는지는 `spec.md` §2.2 표에 있고, 결정에 기대는 AC는 머리글 아래 "의존 결정" 줄에 적었다. 결정이 권장안과 다르면 해당 AC의 값·경계·표시 면만 고친다.
>
> **대조 단언 규칙(교훈 #9)**: "대조 단언"이라 적은 항목은 작성했다는 사실이 아니라 **되돌렸을 때 RED가 관측되는지**로 판정한다. 되돌림 RED 관측은 run 단계에서 한다. 이 문서 작성 시점에는 미관측이다.
>
> **코드베이스 주장 규칙(교훈 #10)**: 코드베이스 주장을 포함하는 AC는 프로브 명령을 가진다. 아래 "검증:"이 그것이다.
>
> **명령 표기**: `.venv/bin/…`는 저장소 규약 표기다. 이 worktree에는 `.venv`가 없다(`ls .venv` 출력 없음, 관측). 그 경우 run 단계는 주 체크아웃의 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/…` 절대 경로로 바꿔 실행하고, 실제 쓴 명령을 §E.2에 적는다. 운영 DB 경로는 주 체크아웃의 `/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_{weekly,daily}.db`이며 읽기 전용(`file:…?mode=ro`)으로만 연다.

수치 가정(권장안): 과열 임계값 FromSMA50 ≥30, 주봉 SMA10 이격 ≥15, `chg_3m` ≥50(%).

## AC 목록 (16개, Tier M 상한 16)

### AC-PBG-001 — 판정 근거 노출 (REQ-PBG-001)

- 의존 결정: 없음.
- **Given** 주봉 픽스처에 종목 A의 행이 있다: `Close=120`, `SMA10=110`, `SMA40=100`, **저장 열 `SMA40_Trend_4M=0.25`**. 분류기는 기울기를 막대에서 다시 계산하지 않고 이 저장 열을 읽는다(`stage_classifier.py:193,210`). 그래서 픽스처가 이 열을 직접 정한다. `SMA40`의 16주 전 막대 값은 두지 않거나 일부러 이 열과 다른 값(예: 60)으로 둔다.
- **When** 종목 단계 개요를 요청한다.
- **Then** 종목 A의 판정 근거에 종가 120, SMA10 110, SMA40 100이 나오고, 기울기가 **저장 열 × 100 = 25.0**(%)로 나오며, 종가의 SMA10 대비 거리 `(120-110)/110*100 ≈ 9.09`, SMA40 대비 거리 20.0이 나온다. 같은 종목의 `stage`는 분류기 단독 호출 결과와 같다.
- 검증: `.venv/bin/pytest backend/tests/test_price_badges_api.py -q -k "stage_basis"`
- 대조 단언: 같은 픽스처에서 저장 열만 `0.10`으로 바꾸고 막대 값은 그대로 두면 근거 기울기가 10.0으로 따라 바뀌어야 한다(근거가 막대 재계산이 아니라 분류기가 읽는 열임을 고정). 근거를 막대에서 다시 계산하도록 바꾼 되돌림에서 RED가 되어야 한다(run 단계 관측).

### AC-PBG-002 — 기존 Stage 값 불변: 골든 비교 (REQ-PBG-002) **[HARD]**

- 의존 결정: D1(40주 분류 유지 가정). D1이 기준 교체로 정해지면 이 AC는 폐기되고 별도 SPEC이 대체한다.
- **캡처 순서 (HARD)**: 기준선은 **M0(맨 첫 단계)에서, `backend/services/stage_service.py`·`backend/schemas/stage.py`·`my_chart/analysis/stage_classifier.py`를 수정하기 전에** 캡처한다. 캡처 스크립트 `scripts/spec_checks/capture_price_badges_baseline.py`는 `2e4e550`에 없는 새 파일이므로 M0 커밋으로 먼저 추가하고, 그 직후 애플리케이션 파일이 기준 커밋과 같은 상태에서 실행한다. 별도 체크아웃을 만들지 않는다.
- **픽스처 (고정)**: `tests/fixtures/frozen/aggregation-2026-08-11/`의 `registry.xlsx`, `daily.db`, `weekly.db`. 경로 고정 방식·운영 경로 차단 단언은 `scripts/spec_checks/capture_value_leaders_baseline.py`(2e4e550에 있음)와 같은 정의를 재사용한다. 이 `weekly.db`에는 `SMA30` 열이 없다(관측, research.md §2 근거 프로브) — 그 상태가 곧 "SMA30 열 없음" 경로의 회귀 고정이다. 요청: `/api/stage/overview`의 시장 `all`·`kospi`·`kosdaq` 3건.
- **Given** 변경 전 응답 기준선이 위 방식으로 저장돼 있고, 캡처 직전 아래 두 명령이 기록돼 있다.
  - `git rev-parse HEAD` (캡처 HEAD SHA)
  - `git diff --quiet 2e4e550 -- backend/services/stage_service.py backend/schemas/stage.py my_chart/analysis/stage_classifier.py && echo UNMODIFIED` → 출력 `UNMODIFIED`
- **When** 변경 후 같은 픽스처·같은 경로 고정으로 같은 3건의 응답을 만든다.
- **Then** 기준선에 있던 모든 기존 키(`stage`, `stage_detail`, `close`, `sma50`, `sma200`, `rs_12m`, `rs_1m`, `chg_1w`, `chg_1m`, `chg_3m`, `volume_ratio`, `distribution`, `by_sector`, `stage2_candidates`의 순서와 구성, t34 거래대금 필드)의 값이 바이트 단위로 같다. 새 키만 추가되어 있다.
- 검증(기준선 캡처, M0): `.venv/bin/python scripts/spec_checks/capture_price_badges_baseline.py --out .moai/state/verify/<session>/price-badges-baseline`
- 검증(비교, DoD 명시 실행): `PBG_BASELINE_DIR=.moai/state/verify/<session>/price-badges-baseline .venv/bin/pytest backend/tests/test_price_badges_api.py -q -rs -k "existing_fields_unchanged"`
- 판정: 출력의 건너뛴 수 0, 통과 ≥1. `PBG_BASELINE_DIR` 미설정이면 이유를 적은 건너뛰기로 끝나며 이 AC의 증거가 아니다(기본 실행 `backend/tests -q`와 충돌하지 않게 하는 장치). 캡처 HEAD SHA와 `UNMODIFIED` 출력이 §E.2에 없으면 이 AC는 미충족이다.
- 대조 단언: 비교 테스트가 실제로 잡는지 — `stage_service`가 `stage` 값 하나를 바꾸게 만든 되돌림에서 RED가 관측되어야 한다(run 단계).
- 금지: 기준선을 변경 후 트리에서 캡처하면 자기 자신과 비교하게 된다.

### AC-PBG-003 — 30주선 위치 3상태 (REQ-PBG-003)

- 의존 결정: D1(30주 성분 병기).
- **Given** 종가·SMA30이 (105, 100), (100, 100), (95, 100)인 종목 3개.
- **When** 개요를 요청한다.
- **Then** 위치가 각각 위(above, +5.0%), 같음(equal, 0.0%), 아래(below, -5.0%)이다. 같음을 아래로 합치지 않는다.
- 검증: `.venv/bin/pytest tests/test_price_badges.py -q -k "sma30_position"`
- 대조 단언: `>`를 `>=`로 바꾼 되돌림에서 (100,100)이 위로 분류되어 RED가 되어야 한다(run 단계 관측).

### AC-PBG-004 — 30주선 4주 기울기 3상태와 ±1% 경계 (REQ-PBG-004)

- 의존 결정: D5(기울기 창 4주), D6(경계 포함). 값 ±1%는 카드·보고서 정의다.
- **Given** SMA30의 (4칸 전 → 기준)이 (100 → 101), (100 → 99), (100 → 100.99), (100 → 99.01), (100 → 100)인 종목들.
- **When** 기울기를 계산한다.
- **Then** 각각 상승(+1.0%), 하락(-1.0%), 보합(+0.99%), 보합(-0.99%), 보합(0.0%)이다. 경계는 포함이다(D6).
- 검증: `.venv/bin/pytest tests/test_price_badges.py -q -k "sma30_slope_state"`
- 대조 단언: 경계 비교를 `>=`→`>`로 되돌리면 (100→101)이 보합이 되어 RED. 부등호 방향이 반대인 경우도 한 쌍 포함. (RED 관측은 run 단계)

### AC-PBG-005 — 4칸 규칙과 부분 주 (REQ-PBG-005)

- 의존 결정: D2(요청 시 계산), D5(창 길이 4주). D2가 저장으로 정해지면 이 AC 대신 저장 열 값 검증으로 바뀐다. D5가 16주 병기로 정해지면 16주 창 오프셋 검증이 추가된다.
- **Given** (가) 최신 주가 미완성(부분)인 격자, (나) 최신 주가 완성된 격자를 가진 주봉 픽스처 두 개. SMA40이 있는 종목.
- **When** 같은 4칸 규칙으로 SMA40의 4주 변화율을 계산한다.
- **Then** 두 픽스처 모두에서 결과가 저장된 `SMA40_Trend_1M`과 같다(오차 0). 규칙은 일수 기준 `anchor(…, 28)`과 다르며 격자 위치 기준이다.
- 검증(픽스처): `.venv/bin/pytest tests/test_price_badges.py -q -k "four_bar_offset"`
- 검증(실데이터, 읽기 전용): `.venv/bin/python scripts/spec_checks/check_price_badges_live.py offset --weekly /Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db`
  - 스크립트 `scripts/spec_checks/check_price_badges_live.py`는 run 단계가 만든다(허용 목록에 포함). 주봉 DB를 `file:…?mode=ro`로만 열고, 격자에서 4칸 전 막대의 SMA40과 기준 막대의 SMA40으로 변화율을 계산해 저장 열 `SMA40_Trend_1M`과 비교한다.
  - 출력 판정 줄 형식: `PBG_LIVE offset n=<N> max_abs_diff=<x> PASS|FAIL`. **PASS 조건(범위)**: `N ≥ 1000` 그리고 `max_abs_diff ≤ 1e-9`. 종료 코드 0이 PASS다. 세션 중 관측은 N=2,513, 최대 차이 0이었으나 원문은 보존되지 않았다(미검증).
- 대조 단언: 4칸을 5칸으로 바꾼 되돌림에서 (가)와 실데이터 명령이 모두 FAIL이 되어야 한다.

### AC-PBG-006 — 40주 분류와 30주 성분의 병기, 구분 표시 (REQ-PBG-006)

- 의존 결정: D1(병기), D4(표시 면: 종목 표·차트 셀).
- **Given** Stage 2이면서 30주 기울기 하락인 종목(40주선 위, 저장 열 `SMA40_Trend_4M` +0.5% 초과, SMA30 4주 기울기 -1% 이하)을 가진 픽스처.
- **When** 종목 표 행과 차트 셀을 렌더링한다.
- **Then** Stage 배지는 `2`(변화 없음)이고, 30주 성분은 별도 라벨("30주")로 "하락"이 함께 보인다. 한 쪽이 다른 쪽을 대체하지 않는다.
- 검증: `npm --prefix frontend run test -- StockTablePriceBadges ChartCellPriceBadge`
- 대조 단언: 30주 성분 라벨이 Stage 배지와 같은 클래스·문구를 쓰면 RED가 되도록 두 요소의 텍스트·클래스를 각각 단언한다.

### AC-PBG-007 — 결측 3상태, 조용한 0 채움 금지 (REQ-PBG-007)

- 의존 결정: D2(요청 시 계산: 4칸 전 값·열 없음 결측 경로가 존재), D7(일봉 행 없음 결측).
- **Given** (가) SMA30이 NULL인 신규 상장 종목, (나) 4칸 전 막대의 SMA30이 NULL인 종목, (다) 4칸 전 막대가 격자에 없는 종목, (라) 주봉 테이블 정의에 `SMA30` 열이 없는 픽스처(기존 11개 파일의 모양, 동결 픽스처 `weekly.db`도 같음).
- **When** 개요를 요청한다.
- **Then** 각 경우에 해당 성분이 `{value: null, reason: <구분되는 이유 코드>}`이고, 다른 성분(예: 이격, `chg_3m`)과 기존 필드는 정상이다. 숫자 0, "보합", "같음"으로 채워지지 않는다. (라)에서 응답은 성공(200)이다.
- 검증: `.venv/bin/pytest tests/test_price_badges.py backend/tests/test_price_badges_api.py -q -k "missing"`
- 대조 단언: 결측을 0으로 채우도록 되돌리면 (가)에서 "보합"이 나와 RED가 되어야 한다. 이유 코드 4종이 서로 다름을 집합 크기로 단언한다.

### AC-PBG-008 — 일봉 FromSMA50 (REQ-PBG-008)

- 의존 결정: D7(주봉 기준일과 같은 날짜의 일봉 행). D7이 "최신 행"으로 정해지면 B 종목의 기대값(결측)이 바뀐다.
- **Given** 일봉 픽스처에 종목 A의 기준일 행 `FromSMA50 = 81.78`, 종목 B는 기준일 행 없음, 종목 C는 일봉 행은 있으나 `FromSMA50`이 NULL. 그리고 일봉 DB 경로 없음 호출 한 번.
- **When** 개요를 요청한다.
- **Then** A는 81.78(%), B·C는 서로 다른 이유의 결측, 일봉 DB 경로 없음이면 전 종목이 같은 이유의 결측이다. 일봉 값은 `FromSMA50`이 퍼센트 단위 그대로이며 100을 곱하거나 나누지 않는다.
- 검증: `.venv/bin/pytest tests/test_price_badges.py -q -k "from_sma50"`
- 프로브(코드베이스 주장): `grep -n "FromSMA50" my_chart/db/daily.py` → 233행 계산, 단위 %. 실행 코드 중 읽는 곳은 이 SPEC 이전에 없다.
- 대조 단언: 퍼센트를 소수로 오인하는 되돌림(×100)에서 A가 8178이 되어 RED.

### AC-PBG-009 — 이격과 3개월 등락률 (REQ-PBG-009, 010)

- 의존 결정: 없음(성분 정의는 카드 원문).
- **Given** 종가 130, SMA10 100이면 이격 `+30.0`(%). 같은 종목의 기존 `chg_3m`이 `55.12`(%).
- **When** 개요를 요청한다.
- **Then** 이격 값 30.0, 과열 성분의 3개월 값이 응답의 기존 `chg_3m` 필드 값과 같다(재계산하지 않고 같은 값). SMA10이 0 또는 NULL이면 결측(이유 코드), 0으로 나누기로 예외를 내지 않는다.
- 검증: `.venv/bin/pytest tests/test_price_badges.py -q -k "deviation or chg3m"`
- 대조 단언: 과열 성분이 `chg_3m`과 다른 값을 쓰면 RED가 되도록 두 필드를 같은 종목에서 직접 같다고 단언한다.

### AC-PBG-010 — 단계 집계와 경계 (REQ-PBG-011)

- 의존 결정: D3(임계값 30/15/50, 경계 "이상"), D8(2단 집계: 연장=정확히 1개, 과열=2개 이상). 값과 단계 이름은 이 결정들에 따른다.
- **Given** 성분 (FromSMA50, 이격, 3개월)이 다음인 종목들: (30.0, 0, 0)·(29.99, 0, 0)·(30, 15, 0)·(30, 15, 50)·(결측, 15.0, 결측)·(결측, 결측, 결측).
- **When** 단계를 계산한다.
- **Then** 연장(정확히 1개 도달, 평가 3/3)·없음·과열(2개)·과열(3개)·연장(평가 가능 성분 1개, 평가 1/3)·단계 결측(평가 0/3, 이유 코드) 순서다. 결측 성분은 도달로도 미도달로도 세지 않고 `evaluated` 개수로만 나타난다.
- 검증: `.venv/bin/pytest tests/test_price_badges.py -q -k "level"`
- 대조 단언: 경계 `≥`를 `>`로 되돌리면 (30.0,0,0)이 없음이 되어 RED. 결측을 0으로 취급하도록 되돌리면 (결측,15.0,결측)이 연장이 아니라 판정 불가가 되도록 구성한 경우의 RED를 포함한다. 연장을 "하나 이상"으로 되돌리면 (30,15,0)이 연장이 되어 RED.

### AC-PBG-011 — 임계값 단일 출처 (REQ-PBG-012)

- 의존 결정: D3(임계값 세 수치가 무엇이든 단일 출처 규칙은 같다. 프로브 리터럴만 D3 값에 따른다).
- **Given** 백엔드 임계값 상수 한 곳과 응답 메타 `pbg_thresholds`.
- **When** 상수를 테스트에서 바꿔(monkeypatch) 응답을 만들고 프론트 배지를 렌더링한다.
- **Then** 메타가 바뀐 값을 반영하고, 프론트 배지 경계는 메타를 따른다. 프론트 소스에 임계값이 배지 판정 용도로 박혀 있지 않다.
- 검증(백엔드): `.venv/bin/pytest backend/tests/test_price_badges_api.py -q -k "threshold_meta"`
- 검증(프론트): `npm --prefix frontend run test -- StockTablePriceBadges`
- 프로브(보조, 사람이 판독): `grep -nE "\b(30|15|50)(\.0)?\b|[A-Za-z_]*(OVERHEAT|THRESHOLD|EXTEND)[A-Za-z_]*\s*[=:]" frontend/src/utils/priceBadges.ts frontend/src/components/StockExplorer/StockTable.tsx frontend/src/components/ChartGrid/ChartCell.tsx` → 출력에 나온 줄 중 배지 판정에 쓰이는 것이 0건이어야 한다(관련 없는 숫자는 사유를 적는다). 상수 정의(`const X = 30`)와 비교식 둘 다 잡도록 넓혔다.
- **1차 판정 근거는 대조 단언이다**: 프론트가 자체 상수를 쓰면 메타를 바꿔도 렌더가 안 변해 RED가 된다. grep은 보조 증거다.

### AC-PBG-012 — 종목 표 표시 (REQ-PBG-013)

- 의존 결정: D4(종목 표가 표시 면에 포함), D8(배지 단계가 연장·과열 2종).
- **Given** 연장·과열·없음·결측 종목이 섞인 목록과 열 접기 단계 0~3.
- **When** 표를 렌더링한다.
- **Then** Stage 칸 옆에 연장/과열 배지가 보이고, 없음에는 배지가 없으며, 결측은 "—"와 이유 툴팁이다. 행 상세에 판정 근거와 30주 성분이 있다. 접기 단계 3에서도 Stage 칸과 배지는 사라지지 않고, 접힌 열이 있으면 행 제목 요약으로 이어진다.
- 검증: `npm --prefix frontend run test -- StockTablePriceBadges StockTable.m4 stockTableColumns`
- 대조 단언: 새 열을 `INVARIANT_COLUMN_KEYS`에 넣거나 빼는 되돌림에서 기존 `stockTableColumns` 테스트가 RED가 되는지 관측한다(교훈 #3).

### AC-PBG-013 — 차트 셀 표시 (REQ-PBG-014)

- 의존 결정: D4(차트 셀이 표시 면에 포함. D4가 "종목 표만"이면 이 AC와 REQ-PBG-014를 뺀다), D8.
- **Given** 배지 데이터가 있는 `StockItem`과 없는 `StockItem`.
- **When** 차트 셀 머리글을 렌더링한다.
- **Then** 있으면 `stage-badge` 옆에 연장/과열 배지와 30주 표지가 나오고 기존 요소(이름, 코드, 그룹, 등락, RS, Stage, 시총, 버튼)가 모두 남는다. 없으면 기존 머리글과 같다. 차트 셀 수만큼 추가 네트워크 요청이 없다(`fetchStageOverview` 호출 횟수 불변).
- 검증: `npm --prefix frontend run test -- ChartCellPriceBadge ChartCellRsBadge ChartGrid`
- 대조 단언: `ChartGrid`가 셀마다 추가 호출을 만들면 호출 횟수 단언이 RED.

### AC-PBG-014 — 계산 예외 격리와 조회 횟수 상한 (REQ-PBG-015)

- 의존 결정: D2(요청 시 계산이므로 조회 횟수 상한이 의미를 가짐), D7(일봉 1회).
- **Given** (가) 배지 계산 함수가 예외를 던지도록 만든 상태(monkeypatch). (나) 종목 수가 5개인 픽스처와 50개인 픽스처, 각각 `sqlite3` 연결을 감싸 `execute` 호출을 센다.
- **When** (가)(나) 각각 개요를 요청한다.
- **Then** (가) 응답은 성공이고 기존 필드가 AC-PBG-002와 같으며, 새 필드는 결측+이유 코드이고, 경고 로그가 남는다. (나) 배지 계산이 일으킨 `execute` 호출 수는 주봉 ≤2, 일봉 ≤1이고 두 픽스처에서 같다(종목 수와 무관한 상수).
- 검증: `.venv/bin/pytest backend/tests/test_price_badges_api.py -q -k "exception_isolated or query_count"`
- 대조 단언: `except`를 제거한 되돌림에서 (가)가 500이 되어 RED. 종목별 조회로 바꾼 되돌림에서 (나)의 두 픽스처 호출 수가 달라져 RED.

### AC-PBG-015 — 호환성 (REQ-PBG-016)

- 의존 결정: 없음.
- **Given** 기존 응답 키 집합 검사(`tests/test_response_contract.py:333` 근방)와 새 필드 없이 `StageStock`을 만드는 기존 테스트들.
- **When** 기존 테스트를 수정 없이 돌린다.
- **Then** 모두 통과하고, 최상위 키 집합이 바뀌지 않는다. 새 필드는 전부 기본값이 있다.
- 검증: `.venv/bin/pytest tests/test_response_contract.py backend/tests/test_stage_service.py tests/test_stage_classifier.py tests/test_consumer_dates.py -q` 및 `npm --prefix frontend run test -- StockTable stage`
- 판정: "새 실패 0". 기존 픽스처 파일 수정 0건(`git diff --stat`에 `tests/conftest.py` 등 기존 테스트 파일이 없다).
- 대조 단언: 새 필드를 필수로 만든 되돌림에서 기존 테스트가 RED.

### AC-PBG-016 — 실데이터 읽기 전용 확인 (전체)

- 의존 결정: D2(요청 시 계산), D3·D8(단계 이름·임계값. 판정은 값이 아니라 불변식·범위로 한다).
- **Given** 주 체크아웃의 운영 DB 두 개를 읽기 전용(`file:…?mode=ro`)으로 연다. 쓰기·개발 서버 기동은 없다.
- **When** 아래 명령으로 기준일 최신 주의 배지를 계산한다.
  `.venv/bin/python scripts/spec_checks/check_price_badges_live.py badges --weekly /Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db --daily /Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_daily.db`
  - 스크립트는 run 단계가 만든다(§범위 점검 허용 목록에 포함). 두 DB를 읽기 전용으로만 연다. 임포트가 작업 트리에 `Output/` 폴더를 만드는 부작용이 있는지는 run 단계가 확인한다(세션 중 `my_chart.config` 임포트에서 관측, 미검증). 있으면 환경변수나 파일 경로 로딩으로 피한다.
- **Then** 판정은 **불변식·범위 방식 하나로만** 한다(정확한 값 일치를 요구하지 않는다). 출력은 아래 줄이고 종료 코드 0이 전체 PASS다.
  - (가) `PBG_LIVE from_sma50 sample=<종목> stored=<a> recomputed=<b> PASS|FAIL` — 표본 종목의 저장값과 최근 50개 일봉 종가 재계산이 소수 둘째 자리까지 같다(불변식). 안랩 81.78은 2026-12-01 참고값이며 판정에 쓰지 않는다.
  - (나) `PBG_LIVE level_sum extended=<> overheated=<> none=<> missing=<> total=<> PASS|FAIL` — `extended + overheated + none + missing = total`(불변식). 연장은 정확히 1개 도달, 과열은 2개 이상이다. `total`은 기준일 주봉 `stock_prices`의 지수 제외 전체 종목 수다(응답 `all_stocks`는 분류 불가 종목을 빼므로 분모로 쓰지 않는다).
  - (다) `PBG_LIVE position_sum above=<> equal=<> below=<> missing=<> total=<> PASS|FAIL` — 합 = total(불변식).
  - (라) `PBG_LIVE stage_dist response=<s1,s2,s3,s4> direct=<s1,s2,s3,s4> PASS|FAIL` — 개요 응답의 40주 `stage` 분포가 `classify_stage_or_none`을 같은 DB에 직접 적용한 분포와 같다(불변식).
  - (마) `PBG_LIVE range flagged_share=<x> PASS|FAIL` — 하나 이상 도달 비율이 `0 < x < 0.20`(범위. 2026-12-01 관측은 5.4%).
- 참고용 2026-12-01 관측(판정 아님, 연장 정확히 1개 90 = 138−48, 과열 48, 단계 결측 6, 해당 없음 2,393, 합 2,537): 이 값들은 차감·합으로 계산한 파생 값이며, DB가 갱신되면 달라진다.
- 대조 단언: (나)(다)는 합 불변식이다. 한 종목을 이중 집계하는 되돌림(연장을 "하나 이상"으로 세는 것 포함)에서 (나)가 FAIL이 되어야 한다.

## 범위 점검 (변경 허용 목록)

`git diff --name-only 2e4e550...HEAD`의 결과가 아래 목록 안에 있어야 한다. 목록 밖 파일이 있으면 이 SPEC의 범위 이탈이다.

| 구분 | 경로 |
|------|------|
| SPEC | `.moai/specs/SPEC-PRICE-BADGES-001/**` |
| 문서 | `CHANGELOG.md` (sync 단계) |
| 백엔드 | `my_chart/analysis/price_badges.py`(신규), `backend/schemas/stage.py`, `backend/services/stage_service.py` |
| 프론트 | `frontend/src/types/stage.ts`, `frontend/src/types/stock.ts`, `frontend/src/components/StockExplorer/StockTable.tsx`, `frontend/src/components/StockExplorer/stockTableColumns.ts`(조건부), `frontend/src/components/ChartGrid/ChartGrid.tsx`, `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/styles/global.css`, `frontend/src/utils/priceBadges.ts`(신규) |
| 테스트·스크립트 | `tests/test_price_badges.py`, `backend/tests/test_price_badges_api.py`, `frontend/src/components/StockExplorer/__tests__/StockTablePriceBadges.test.tsx`, `frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx`, `scripts/spec_checks/capture_price_badges_baseline.py`, `scripts/spec_checks/check_price_badges_live.py` |
| 조건부(리더 승인 기록이 `progress.md`에 있을 때만) | `tests/test_consumer_dates.py` (날짜 관용구 가드가 새 조회를 잡는 경우의 allowlist 갱신, t34 선례) |

금지(수정되면 실패): `my_chart/analysis/stage_classifier.py`, `my_chart/price.py`, `my_chart/db/weekly.py`, `my_chart/db/daily.py`, `my_chart/analysis/weekly_grid.py`, `backend/services/screen_service.py`, 운영 DB 파일.

검증 명령(출력이 비어야 통과. 조건부 파일이 출력에 나오면 `progress.md`에 리더 승인 기록이 있는지 확인한다):

```bash
git diff --name-only 2e4e550...HEAD | grep -v -E '^(\.moai/specs/SPEC-PRICE-BADGES-001/|CHANGELOG\.md$|my_chart/analysis/price_badges\.py$|backend/schemas/stage\.py$|backend/services/stage_service\.py$|frontend/src/types/(stage|stock)\.ts$|frontend/src/components/StockExplorer/(StockTable\.tsx|stockTableColumns\.ts|__tests__/StockTablePriceBadges\.test\.tsx)$|frontend/src/components/ChartGrid/(ChartGrid\.tsx|ChartCell\.tsx|__tests__/ChartCellPriceBadge\.test\.tsx)$|frontend/src/styles/global\.css$|frontend/src/utils/priceBadges\.ts$|tests/test_price_badges\.py$|backend/tests/test_price_badges_api\.py$|scripts/spec_checks/(capture_price_badges_baseline|check_price_badges_live)\.py$|tests/test_consumer_dates\.py$)'
```

## 엣지 케이스

- 신규 상장(30주 미만): SMA30 NULL → `insufficient_history` 류 결측. SMA40이 있어 Stage가 있는 종목은 SMA30도 있으므로 실제로는 드묾.
- 휴장·결주로 4칸 전 막대가 격자에 없음: 결측(이유 구분).
- 일봉 DB가 없는 환경(합성 픽스처): 과열 성분 중 FromSMA50만 결측, 나머지 두 성분과 30주 성분은 정상.
- 분류 불가 종목(`stage` None): 기존대로 목록에서 제외되고 배지도 없다.
- 응답 크기: `all_stocks`가 약 2.5천 행이므로 필드 묶음은 숫자 중심. 크기 증가를 DoD에서 측정해 기록한다(기준선 대비).

## 품질 게이트와 완료 정의 (Definition of Done)

| 항목 | 기준 | 명령 |
|------|------|------|
| 기준선 선행 | M0에서 기준선 캡처 완료, 캡처 HEAD SHA와 `UNMODIFIED` 출력이 `progress.md` §E.2에 있음 | AC-PBG-002 |
| 새 단위 테스트 | AC-PBG-001, 003~005, 007~011 통과 | `.venv/bin/pytest tests/test_price_badges.py -q` |
| API 계약 | AC-PBG-001, 007, 011, 014 통과(기준선 비교는 이유와 함께 건너뜀) | `.venv/bin/pytest backend/tests/test_price_badges_api.py -q -rs` |
| 회귀 고정 | AC-PBG-002 명시 실행: 건너뜀 0, 통과 ≥1 | `PBG_BASELINE_DIR=… .venv/bin/pytest backend/tests/test_price_badges_api.py -q -rs -k existing_fields_unchanged` |
| 기존 테스트 | 새 실패 0, 기존 테스트 파일 수정 0 | `.venv/bin/pytest backend/tests tests -q` (출력은 파일로, 마지막 몇 줄만 인용) |
| 프론트 | 새 실패 0 | `npm --prefix frontend run test` (저장소 루트가 아니라 `--prefix frontend`, 교훈: 루트 실행은 워크트리 테스트를 모아 거짓 실패) |
| 타입 | 오류 0 | `npm --prefix frontend run typecheck` (스크립트 존재 여부는 run 단계가 `package.json`에서 확인, 미검증) |
| 범위 | 위 범위 점검 명령 출력 비어 있음 | 위 `git diff` 명령 |
| 실데이터 | AC-PBG-005·016의 `PBG_LIVE` 줄 출력 원문과 종료 코드 기록 | 두 AC의 검증 명령 |
| 문서 | `progress.md` §E.2에 각 AC의 명령·출력 원문·HEAD SHA | — |
| 화면 확인 | 수동 확인은 병합 후 리더·사용자가 한다(개발 서버 기동 금지, 카드 지시). 개발 서버 재시작 뒤 확인 필요(교훈: Fast Refresh) | — |
| 대조 단언 | AC-PBG-001~005·007·008·010·011·014의 되돌림 RED 관측을 §E.2에 원문으로 기록 | run 단계 |

미검증으로 남기는 것: ruff 등 린트 도구가 venv에 있는지, 타입 검사 스크립트 이름, 날짜 관용구 가드가 새 조회를 잡는지, 워크트리에 `.venv`가 없을 때의 명령 대체.
