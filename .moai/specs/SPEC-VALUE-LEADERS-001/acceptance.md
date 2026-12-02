# SPEC-VALUE-LEADERS-001 수용 기준

> Tier L SPEC(0.3.1)이며 이 파일이 수용 기준의 기준 문서다.
> - 요구사항은 `spec.md` §3(REQ-VLD-001~016)을 따른다.
> - 기준값 기호(θr5·θb·θx·θc·L·Nud)와 화면 유니버스 U(m)은 `spec.md` §1.4·§1.5를 따른다.
> - 기준값과 이름·화면 배치는 plan.md §G의 확정된 결정(2026-12-02, D-1~D-13)을 따른다. 아래 기대값은 그 확정값으로 계산했다.
> - AC-VLD-014·015는 plan.md D-13 확정안(직전 4주 일평균 대비, 일봉 `VolumeWon`, 섹터 표 소속)을 검증한다.
>
> 모든 테스트는 임시 SQLite 픽스처 또는 동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/`만 쓴다. 운영 DB(`Output/stock_data_daily.db`)는 열지 않는다.

## 1. 공용 픽스처

### 1.1 F1 (계산 엔진용, 손 계산 기대값)

- **달력과 창**: 거래일 달력은 D1~D65(65거래일)이다. t = D65, t5 = D60이다. 창은 W(t,5) = D61~D65, W(t5,5) = D56~D60, W(t,60) = D6~D65다.
- **거래정지 행**: `Volume = 0`, `VolumeWon = 0`이고 시가=고가=저가=종가다.
- **쓰임**: F1은 순수 계산 층 단위 테스트용이다. 구성종목 5개 미만 섹터를 표에서 빼는 규칙(AG-5)은 섹터 표 응답 단계 규칙이라 여기서는 적용하지 않는다. 그룹 유니버스는 F1의 8종목 전체다.

| 그룹 | 종목 | `VolumeWon` 배치 | 종가 (D60 → D65) | 기대 `avg5` | 기대 `avg60` |
| --- | --- | --- | --- | --- | --- |
| 섹터A | A1 | 매일 100 | 100 → 110 (+10%) | 100 | 100 |
| 섹터A | A2 | D1~D60 매일 10, D61~D65 매일 40 | 100 → 105 (+5% 정확히) | 40 | 12.5 |
| 섹터A | A3 | 매일 20, 단 D63·D64 거래정지(0) | 100 → 98 (−2%) | 12 | 19.3333 (=1160/60) |
| 섹터A | A4 | D56~D65만 행 존재(신규 상장), 매일 30 | 100 → 106 (+6%) | 30 | 결측 `insufficient_history` |
| 섹터B | B1 | 매일 60 | 100 → 100 | 60 | 60 |
| 섹터C | C1 | D1~D60 매일 30, D61~D65 매일 90 | 100 → 108 (+8%) | 90 | 35 |
| 섹터C | C2 | 매일 10 | 100 → 101 (+1%) | 10 | 10 |
| 섹터D | X1 | D1~D65 전부 거래정지 | 50 → 50 | 0 | 0 |

창별 `VolumeWon` 합 (AC-VLD-009 검산용):

| 섹터 | W(t,5) 합 | W(t5,5) 합 |
| --- | --- | --- |
| 섹터A | 910 (A1 500 + A2 200 + A3 60 + A4 150) | 800 (A1 500 + A2 50 + A3 100 + A4 150) |
| 섹터B | 300 | 300 |
| 섹터C | 500 (C1 450 + C2 50) | 200 (C1 150 + C2 50) |
| 섹터D | 0 | 0 |
| 합계 | 1710 | 1300 |

### 1.2 F2 (전환 알림용)

- **주봉 DB**: 정규 격자 날짜 6개 G1~G6(오름차순)를 둔다.
  - `stock_meta.sector_major`는 s1·s2가 "S", w1·w2가 "W", t1이 "T"다.
  - G1~G6 주봉 행이 있다(종가·거래량 > 0).
- **레지스트리**: 대분류는 s1·s2 = "S", w1·w2 = "W", t1 = "T"다. 주봉 소속과 이름이 같다.
  - 구성 방식은 기존 전환 알림 픽스처(`tests/test_sector_history_rank_alignment.py:114-119`)와 같다. `my_chart.registry._load_sectormap`을 DataFrame으로 monkeypatch하고, `my_chart.registry._df_sector`를 초기화한다.
  - 유효 유니버스 `my_chart.analysis.sector_metrics._valid_universe`는 `None`(제한 없음)으로 고정한다. 따라서 U(all)은 레지스트리 ∩ 기준일 주봉 스냅숏이다. 구현이 U(m) 산출을 새 함수로 옮기면 이 고정 지점도 그 함수에 맞게 바꾼다. 고정이 먹지 않아 U(all)이 비면 재현 테스트가 엉뚱한 이유로 실패하므로, 안내 테스트에 "U(all)에 s1·s2가 있다"는 단언을 함께 둔다.
- **일봉 DB**: 주 창 k = (G[−k−1], G[−k]]마다 거래일 5개를 둔다. 따라서 (G1, G6] 구간은 25거래일이다. 일봉 DB에는 `Name, Date, Close, Change, VolumeWon` 열을 둔다.
- **섹터별 일평균 `VolumeWon` 합**:

| 섹터 | 기준 4주 (G2·G3·G4·G5로 끝나는 주) | 현재 주 (G6로 끝나는 주) | 기대 비율 |
| --- | --- | --- | --- |
| S | 매일 100 (s1 60 + s2 40) | 매일 200 (s1 120 + s2 80) | 2.0 → 강세 신호 |
| W | 매일 100 (w1 50 + w2 50) | 매일 40 (w1 20 + w2 20) | 0.4 → 약세 신호 |
| T | 매일 100 | 매일 100 | 1.0 → 신호 없음 |

- **다른 신호 고정**: `monkeypatch.setattr(sector_advanced, "_transition_rankings", fake)`로 순위·RS·Stage 2 값을 고정한다.
  - S: 순위 8→2, `rs_avg` +15, `stage2_pct` +20. 강세 신호 3개가 나온다.
  - W: 순위 2→8, `rs_avg` −15, `stage2_pct` −20. 약세 신호 3개가 나온다.
  - T: 변화 없음.
  - 같은 방식으로 `compute_rrg_data`가 빈 목록을 돌려주게 해서 RRG 신호를 없앤다.
- **운영 경로 차단**: `my_chart.analysis.sector_advanced.DEFAULT_DB_DAILY`를 F2 일봉 DB 경로의 `.db` 앞부분으로 monkeypatch한다. `_load_stock_meta`(`sector_advanced.py:166`)는 주어진 DB에 `stock_meta`가 없을 때 이 기본 경로(운영 일봉 DB)로 물러나므로, 패치하지 않으면 F2 변형이 운영 DB를 읽을 수 있다.
  - 그 결과 S·W는 수정 전 코드에서도 신호 3개로 각 목록에 들어간다. 이로써 "목록에 들어갔지만 거래대금 신호가 없음"을 관측할 수 있다.

## 2. 시나리오

### AC-VLD-001 — 5일·60일 평균 거래대금 (REQ-VLD-001, REQ-VLD-002)

- **Given** 픽스처 F1이 있고
- **When** 계산 엔진이 t = D65로 종목 지표를 계산하면
- **Then** A1·A2·A3·B1·C1·C2·X1의 `avg5`, `avg60`이 §1.1 표의 기대값과 소수 넷째 자리까지 같다.
- **AC-VLD-001a (거래정지 0 포함)**: A3의 `avg5`는 12다(정지일 두 날이 0으로 들어감). 정지일을 빼고 평균하면 20이 되므로 두 값은 구별된다.
- **AC-VLD-001b (NULL·음수)**: F1 사본에서 A1의 D64 `VolumeWon`을 NULL로, B1의 D62 `VolumeWon`을 −1로 바꾼다. 그러면 두 종목의 `avg5`·`avg60`은 결측이고 이유는 `insufficient_history`다.
- 검증: `.venv/bin/pytest tests/test_trading_value_metrics.py -q -k "avg"`

### AC-VLD-002 — 이력 부족 (REQ-VLD-003)

- **Given** 픽스처 F1에서 A4는 D56~D65의 10거래일만 행이 있고
- **When** 종목 지표를 계산하면
- **Then** A4의 `avg5`는 30이다. `avg60`은 값이 `None`, 이유가 `insufficient_history`이며 0이 아니다.
- **AC-VLD-002a**: 같은 종목의 상승/하락 대금비(Nud ≥ 10)도 결측이고 이유는 `insufficient_history`다.
- **AC-VLD-002b (기준일 행 없음, REQ-VLD-001)**: F1에 D1~D64만 행이 있는 종목 Z(상장폐지)를 더해도, 종목 지표 결과 목록과 그룹 구성원에 Z가 나타나지 않는다.

### AC-VLD-003 — 거래대금 원천 단일성 (REQ-VLD-001, REQ-VLD-014)

- **Given** 변경이 적용된 작업 트리에서
- **When** 다음 두 명령을 실행하면

  ```
  grep -nE "[Cc]lose\s*\*\s*[Vv]olume|close\s*\*\s*volume" my_chart/analysis/trading_value_metrics.py
  grep -nE "^\s+[^#]*compute_sector_bubble\(" my_chart/analysis/sector_advanced.py
  ```

- **Then** 두 출력이 모두 0줄이다. 새 모듈에 종가×거래량 표현이 없고, 전환 알림이 주봉 `Close*Volume` 함수를 더 이상 호출하지 않는다는 뜻이다. 두 번째 grep은 행 시작이 `def`인 정의 줄을 잡지 않는다.

### AC-VLD-004 — 거래대금 비중과 대장 (REQ-VLD-005)

- **Given** 픽스처 F1이 있고
- **When** 그룹 지표를 계산하면
- **Then** 섹터A 결과는 다음과 같다.
  - 비중(분모 182): A1 54.9451%, A2 21.9780%, A4 16.4835%, A3 6.5934%
  - 순위: A1·A2·A4·A3
  - 대장: `avg5 = 100 ≥ L`인 A1만 대장이다.
- **AC-VLD-004a (동률)**: 별도 그룹에 `avg5`가 모두 70인 "가"·"나" 두 종목을 두면 "가"가 1위이고 대장이다.
- **AC-VLD-004b (하한 미달 1위)**: 1위 `avg5`가 30(< L)인 그룹은 대장이 없다.
  - 모든 종목이 `is_tv_leader = false`다.
  - 그룹의 대장 이름은 결측이고 이유는 `below_liquidity_floor`다.
  - 비중과 순위는 그대로 계산된다.
- **AC-VLD-004c (분모 0)**: 섹터D(X1만, `avg5 = 0`)의 비중은 결측이고 이유는 `zero_denominator`다.
- **AC-VLD-004d (섹터 표·종목 표 대장 일치)**
  - **Given** 동결 픽스처(§4 API 테스트 설정)가 있고
  - **When** 각 시장 m(`all`·`kospi`·`kosdaq`)에 대해 `GET /api/sectors/ranking?market=m&period=1m`과 `GET /api/stage/overview?market=m`을 요청하면
  - **Then** 두 방향이 모두 성립한다.
    - (1) 종목 표에서 `is_tv_leader`가 참인 모든 종목은, 섹터 표에 그 종목의 섹터가 있을 때 그 섹터의 `tv_leader_name` 값과 이름이 같다. 그룹 지표 필드는 섹터 표의 두 표면(`sectors[]` = `SectorRankItem`, `data[]` = `SectorAggregateModel`)에 같은 값으로 들어가며(design.md §3 run 단계 보정), 이 단계는 두 표면 모두에서 성립해야 한다.
    - (2) 섹터 표의 어떤 `tv_leader_name` 값과 이름이 같은 종목 표 종목은 모두 `is_tv_leader`가 참이다.
  - 종목 표 종목 중 U(m)에 없는 종목은 `tv_share_in_group`이 결측이고 이유는 `not_in_group_universe`다. 그 개수를 §E.2에 기록한다.
  - 검증: `.venv/bin/pytest backend/tests/test_value_leaders_api.py -q -k "leader_consistency"`

### AC-VLD-005 — 쏠림 (REQ-VLD-006)

- **Given** 픽스처 F1이 있고
- **When** 그룹 지표를 계산하면
- **Then** 섹터C 쏠림은 90%이고 경고가 참이다. 섹터A 쏠림은 54.9451%이고 경고가 거짓이다.
- **AC-VLD-005a (경계)**: 두 종목 `avg5`가 80·20인 그룹은 쏠림 80%이고 경고가 참이다(이상 비교).
- **AC-VLD-005b (단일 종목)**: 섹터B(B1만, `avg5 = 60`)는 쏠림 값 100%, 경고 거짓, 단일 종목 표지가 참이다.
- **AC-VLD-005c (분모 0 우선)**: 섹터D(X1만, `avg5 = 0`)는 다음과 같다.
  - 쏠림 값은 결측이고 이유는 `zero_denominator`다.
  - 경고는 거짓이고 단일 종목 표지도 거짓이다.
  - 유효 구성원이 1개여도 분모 0 규칙이 우선한다.

### AC-VLD-006 — 동반 상승 비율 (REQ-VLD-007)

- **Given** 픽스처 F1이 있고
- **When** 그룹 지표를 계산하면
- **Then** 섹터A 동반 상승 비율은 75%다(4종목 중 3).
  - 분자: A1 +10%, A2 정확히 +5%, A4 +6%
  - A3 −2%는 분모에만 들어간다.
- **AC-VLD-006a (전부 정지 제외)**: 섹터D의 X1은 W(t,5) 다섯 날 모두 정지라 분자·분모에서 빠진다. 따라서 동반 상승 비율은 결측이고 이유는 `no_valid_members`다.
- **AC-VLD-006b (종가 결측)**: D60 종가 행이 없는 종목은 `r5`가 결측이고 분모에 들어가지 않는다.

### AC-VLD-007 — 그룹 거래대금 배수 (REQ-VLD-008)

- **Given** 픽스처 F1이 있고
- **When** 그룹 지표를 계산하면
- **Then** 섹터A 배수는 1.1530(= (100+40+12) ÷ (100+12.5+19.3333), A4 제외)이고, 섹터C 배수는 2.2222(= 100 ÷ 45)다.
- **AC-VLD-007a (같은 구성원 집합)**: A4를 분자에 넣은 값 1.3805(= 182 ÷ 131.8333 = 1092 ÷ 791)가 나오면 실패다. 이 값은 θx(1.3)를 넘으므로, 구성원 집합 불일치가 판정을 뒤집는 사례다.
- **AC-VLD-007b (분모 0)**: 섹터D 배수는 결측이고 이유는 `zero_denominator`다.

### AC-VLD-008 — 그룹 액션 판정 (REQ-VLD-009)

- **Given** AC-VLD-006·007의 값이 있고
- **When** 그룹 액션을 판정하면
- **Then** 다음 진리표와 같다.

| 그룹 | 동반 상승 | 배수 | 기대 |
| --- | --- | --- | --- |
| 섹터C | 50% (경계, θb 이상) | 2.2222 | `true` |
| 섹터A | 75% | 1.1530 (θx 미만) | `false` |
| 합성 그룹 | 49.99% | 2.0 | `false` |
| 섹터D | 결측 | 결측 | `null` (판정 불가) |

### AC-VLD-009 — 섹터 거래대금 비중의 주간 변화 (REQ-VLD-010)

- **Given** 픽스처 F1이 있고 그룹 유니버스가 F1의 8종목 전체이며
- **When** W(t,5)와 W(t5,5) 두 창의 섹터 비중을 계산하면
- **Then** 각 섹터의 변화는 다음 값과 소수 넷째 자리까지 같다. 같은 창에서 네 섹터 비중의 합은 100%다(허용 오차 1e−9).

| 섹터 | W(t,5) 비중 | W(t5,5) 비중 | 기대 변화(%p) |
| --- | --- | --- | --- |
| 섹터A | 910/1710 = 53.2164% | 800/1300 = 61.5385% | −8.3221 |
| 섹터B | 300/1710 = 17.5439% | 300/1300 = 23.0769% | −5.5331 |
| 섹터C | 500/1710 = 29.2398% | 200/1300 = 15.3846% | +13.8552 |
| 섹터D | 0 | 0 | 0 |

- **AC-VLD-009a (분모 0)**: 모든 구성원이 한 창 전체에서 정지인 합성 유니버스에서는 변화가 결측이다.
- **AC-VLD-009b (행 결측은 0 기여, 구성원 고정)**: F1에 섹터C 종목 N1을 더한다. N1은 D61~D65에만 행이 있고 매일 `VolumeWon` 50이다. N1은 W(t5,5)에 행이 없으므로 그 창에서 0을 기여한다. 두 창의 구성원 집합은 같다.
  - 기대 변화: 섹터A −15.1099, 섹터B −7.7708, 섹터C +22.8807
  - 근거: W(t,5) 합계가 1960이고 섹터C가 750이다. W(t5,5) 합계는 1300으로 바뀌지 않는다.
  - N1 자신의 `avg60`은 결측이다(REQ-VLD-003, 종목 단위 지표).

### AC-VLD-010 — 상승일/하락일 거래대금 비 (REQ-VLD-004)

- **Given** W(t, Nud) 창(Nud = 50 기준)에 네 종목이 있고
  - U1: 상승일(`Change > 0`) 30일은 `VolumeWon` 20, 하락일(`Change < 0`) 20일은 `VolumeWon` 10
  - U2: 하락일이 없다
  - U3: 모든 날 `Change = 0`이고 `VolumeWon = 0`
  - U4: 상승일 30일은 `VolumeWon` 20, 하락일 10일은 `VolumeWon` 10, 보합일(`Change = 0`) 10일은 `VolumeWon` 999
  - Nud가 바뀌면 일수를 같은 비율로 줄인다.
- **When** 상승/하락 대금비를 계산하면
- **Then** 결과는 다음과 같다.
  - U1: 3.0(= 600 ÷ 200)
  - U2: 결측, 이유 `no_down_days`
  - U3: 결측, 이유 `no_trades`
  - U4: 6.0(= 600 ÷ 100). 보합일 거래대금을 분모에 넣은 값 0.0594(= 600 ÷ 10090)나 분자에 넣은 값이 나오면 실패다.

### AC-VLD-011 — 유동성 하한 필터 (REQ-VLD-013)

- **Given** 스크린 임시 DB에 `avg5`가 49.99, 50.0, 50.01인 종목 셋과, 최근 3거래일만 행이 있는 종목 하나가 있고
- **When** `POST /api/screen` 요청 본문에 하한 50을 넣으면
- **Then** 결과는 50.0·50.01 두 종목이다(경계 포함, 결측 종목 제외).
- **AC-VLD-011a (필터 꺼짐)**: 기준선 스냅숏과 비교한다.
  - 하한 필드가 없는 요청 본문 `{}`와 `null`인 요청 본문 `{"avg_tv_5d_min": null}`을 각각 `POST /api/screen`으로 보낸다.
  - 두 응답 JSON은 사전 단계에서 기준 SHA 코드로 저장한 `screen-default.json`(본문 `{}`)과 같다.
  - 비교 방법은 AC-VLD-013과 같은 동결 픽스처 설정에서 JSON 동치 비교다. 기준 SHA 코드는 `avg_tv_5d_min`을 알지 못하므로, `null` 본문의 기준선도 같은 파일이다.
  - 경로 고정 목록, 운영 경로 차단 단언, HTTP 200 단언, `VLD_BASELINE_DIR` 미설정 시 건너뛰기 규칙은 AC-VLD-013과 같다. 테스트 이름에 `filter_off`를 넣어 AC-VLD-013의 명시 실행 명령에 함께 잡히게 한다.
- **AC-VLD-011b (입력 검증)**: 음수 하한은 422로 거부된다.
- **AC-VLD-011d (프리셋 동등성)**: `isEqualScreenRequest`의 동작은 다음과 같다.
  - 다른 필드가 같고 `avg_tv_5d_min`만 `null`과 50으로 다른 두 요청에는 `false`를 돌려준다.
  - 두 요청이 모두 `null`이면 `true`를 돌려준다.
  - 검증: `npm --prefix frontend run test -- filter-presets`
- 검증: `.venv/bin/pytest backend/tests/test_value_leaders_api.py -q -k "liquidity"`

### AC-VLD-012 — 시장 필터 연동 (REQ-VLD-011)

- **픽스처 F3 (테스트 안에서 임시 SQLite로 생성)**: 섹터 P·R 두 개, 섹터마다 KOSPI 5종목 + KOSDAQ 5종목, 모두 20종목이다.
  - 시장별 구성원이 5종목이라 `MIN_SECTOR_MEMBERS = 5`(`sector_metrics.py:58`, AG-5)를 넘는다. 상수는 패치하지 않는다. 따라서 `kospi`·`kosdaq`(5종목)·`all`(10종목) 모두에서 P와 R이 섹터 표 `data[]` 행으로 나온다. 이 사실 자체를 먼저 단언한다.
  - 스키마는 동결 픽스처와 같다(주봉 `stock_prices`·`relative_strength`, 일봉 `stock_meta`·`stock_prices`). 주봉 행은 `period=1m` 계산에 필요한 주 수 이상을 정규 격자로 둔다.
  - 레지스트리·유효 유니버스 고정은 F2와 같다(`_load_sectormap` monkeypatch, `_df_sector` 초기화, `_valid_universe` → `None`). 레지스트리 시장구분과 일봉 `stock_meta.market`은 같은 값이다.
  - DB 경로 패치와 운영 경로 차단 단언은 AC-VLD-013의 목록을 그대로 쓴다(대상 경로만 F3 임시 파일).
  - 달력은 F1과 같다(D1~D65, t = D65, t5 = D60).

| 섹터·시장 | 종목 | D61~D65 일별 `VolumeWon` (= `avg5`) | D1~D60 일별 `VolumeWon` | `r5` (D60 → D65) |
| --- | --- | --- | --- | --- |
| P·KOSPI | pa1~pa5 | 100, 60, 20, 10, 10 | D61~D65와 같음 | +10%, +6%, −1%, −2%, +1% |
| P·KOSDAQ | pd1~pd5 | 40, 30, 10, 10, 10 | D61~D65의 절반 (20, 15, 5, 5, 5) | +8%, +6%, −4%, −1%, +5% |
| R·KOSPI | ra1~ra5 | 각 20 | 각 20 | 각 0% |
| R·KOSDAQ | rd1~rd5 | 각 20 | 각 20 | 각 0% |

- **When** `GET /api/sectors/ranking?market=m&period=1m`과 `GET /api/stage/overview?market=m`을 m = `kospi`·`kosdaq`·`all`로 요청하면
- **Then** 섹터 P의 값은 다음과 같다(소수 넷째 자리, 기준값은 spec.md §1.5 기본값 L = 50, θb = 50%, θx = 1.3).

| 항목 | `kospi` | `kosdaq` | `all` |
| --- | --- | --- | --- |
| 구성원 수 | 5 | 5 | 10 |
| 비중 분모(`avg5` 합) | 200 | 100 | 300 |
| 1위 종목·비중 | pa1 50.0000% | pd1 40.0000% | pa1 33.3333% |
| 대장 | pa1 | 없음, 이유 `below_liquidity_floor` (40 < L) | pa1 |
| 쏠림 | 50.0000% | 40.0000% | 33.3333% |
| 동반 상승 | 40% (2/5) | 60% (3/5) | 50% (5/10, θb 경계) |
| 그룹 거래대금 배수 | 1.0000 (200 ÷ 200) | 1.8462 (100 ÷ 54.1667) | 1.1803 (300 ÷ 254.1667) |
| 그룹 액션 | `false` | `true` | `false` |
| 주간 비중 변화(%p) | 0.0000 | +16.6667 | +4.4444 |

- 검산 근거:
  - `avg60`은 W(t,60) = D6~D65(55일 + 5일) 평균이다. P·KOSDAQ 종목은 v × (55 × 0.5 + 5) ÷ 60 = 0.541667v이고, 합은 54.1667이다. P·KOSPI는 값이 일정하므로 합이 200이다.
  - 주간 비중 변화의 일별 합은 다음과 같다. 분모는 U(m) 합(P + R)이다.
    - `kospi`: W(t,5) P 200·R 100, W(t5,5) P 200·R 100 → 66.6667% − 66.6667%
    - `kosdaq`: W(t,5) P 100·R 100, W(t5,5) P 50·R 100 → 50.0000% − 33.3333%
    - `all`: W(t,5) P 300·R 200, W(t5,5) P 250·R 200 → 60.0000% − 55.5556%
  - 같은 시장에서 섹터 R의 변화는 P의 부호를 바꾼 값이다(0, −16.6667, −4.4444).
- **AC-VLD-012a (종목 표 연동)**: 종목 표의 `is_tv_leader`는 `kospi`·`all`에서 pa1만 참이다. `kosdaq`에서는 P 구성원 모두 거짓이다. 각 시장에서 P 구성원의 `tv_share_in_group` 합은 100%다(허용 오차 1e−9).
- **AC-VLD-012b (시장 혼입 없음)**: `kospi` 응답의 P 값 어디에도 pd 종목이 기여하지 않는다. 위 표의 `kospi`·`kosdaq` 열이 서로 다르고 `all` 열과도 다르다는 점이 이를 보인다.
- 검증: `.venv/bin/pytest backend/tests/test_value_leaders_api.py -q -k "market_filter"`

### AC-VLD-013 — 기존 값 보존과 기간 토글 (REQ-VLD-012)

- **픽스처**: 동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/`(`weekly.db`, `daily.db`, `registry.xlsx`)를 쓴다. `TestClient(app)`는 `with` 없이 만든다(lifespan 미실행).
- **경로 고정 목록 (기준선 캡처와 비교 테스트가 똑같이 적용)**: 라우터는 `from backend.deps import DAILY_DB_PATH, WEEKLY_DB_PATH`로 값을 복사해 가지므로, `backend.deps`가 아니라 **각 라우터 모듈 속성**을 `unittest.mock.patch`(또는 pytest `monkeypatch.setattr`)로 바꾼다. FastAPI `dependency_overrides`는 쓰지 않는다. 경로가 `Depends`로 주입되지 않기 때문이다.

| 패치 대상 | 값 | 근거 |
| --- | --- | --- |
| `backend.routers.sectors.WEEKLY_DB_PATH` | 픽스처 `weekly.db` | `sectors.py:13`, `:63` |
| `backend.routers.sectors.DAILY_DB_PATH` | 픽스처 `daily.db` | `sectors.py:13`, `:63` |
| `backend.routers.stage.WEEKLY_DB_PATH` | 픽스처 `weekly.db` | `stage.py:7`, `:25` |
| `backend.routers.stage.DAILY_DB_PATH` | 픽스처 `daily.db` | `stage.py:7`, `:25` (기준 SHA에서 이미 읽음) |
| `backend.routers.screen.DAILY_DB_PATH` | 픽스처 `daily.db` | `screen.py:9`, `:27` (기준 SHA에서 이미 읽음) |
| `my_chart.analysis.sector_advanced.DEFAULT_DB_DAILY` | 픽스처 `daily.db`에서 `.db`를 뗀 경로 | `sector_advanced.py:166` 운영 일봉 물러남 경로 |
| `my_chart.registry.SECTORMAP_PATH` | 픽스처 `registry.xlsx` | `registry.py:16`·`:48`, `backend/tests/test_bubble_ranking_parity.py:56` |
| `my_chart.analysis.sector_metrics.SECTORMAP_PATH` | 같은 픽스처 `registry.xlsx` | `sector_metrics.py:38`(import 시점 복사), `:709`(`_valid_universe`가 `registry_path`가 `None`이면 이 값을 씀), `:790`(섹터 표 경로는 `registry_path`를 넘기지 않음) |
| `my_chart.registry._df_sector`, `my_chart.registry._df_stock` | `None` | 캐시 초기화 |

  - 변경 후 라우터·서비스가 새로 읽는 DB 경로나 기본 경로 상수가 생기면, 그 모듈 속성도 이 목록에 더한다. 목록을 고치면 캡처 스크립트와 비교 테스트를 함께 고친다.
  - `SECTORMAP_PATH`를 import하는 모듈은 2026-12-02 기준 `my_chart/config.py:37`(정의), `my_chart/registry.py:16`, `my_chart/analysis/sector_metrics.py:38` 세 곳뿐이다(`grep -rn SECTORMAP_PATH my_chart backend`, 테스트 제외). 변경 후 다른 모듈이 이 값을 import하면 그 모듈 속성도 이 목록에 더한다.
  - 캡처 스크립트와 비교 테스트는 이 표를 하나의 공용 정의로 함께 쓰거나, 같은 내용을 그대로 적용한다. 두 쪽이 서로 다른 레지스트리 파일을 읽는 구성은 허용하지 않는다.
  - **운영 경로 차단 단언**: 캡처와 비교 모두 요청 동안 `sqlite3.connect` 모듈 속성을 감싸 열린 경로를 기록한다. `my_chart`·`backend`에 `from sqlite3 import` 형태가 없으므로(2026-12-02 grep 0줄) 모든 연결이 이 감싸기를 지난다. 변경 후 그 형태가 생기면 감싸기 대상도 늘린다. 요청 13개를 마친 뒤, 기록된 경로 문자열 가운데 `str(my_chart.config.OUTPUT_DIR)`을 포함하거나 `stock_data_`를 포함하는 것이 0개여야 한다(URI 형식 `file:…?mode=ro`도 문자열 포함으로 잡힌다). 또 기록이 1개 이상이어야 한다(감싸기가 실제로 걸렸다는 증거). 1개라도 있으면 캡처는 아무것도 쓰지 않고 실패하고, 비교 테스트도 실패한다.
  - **레지스트리 읽기 고정 단언**: 섹터맵은 `my_chart/registry.py:48`의 `pd.read_excel`로만 읽힌다(2026-12-02 grep 기준, 운영 코드에서 섹터맵을 읽는 다른 호출 없음). 캡처와 비교 모두 요청 동안 `pandas.read_excel` 모듈 속성을 감싸 읽은 경로를 기록한다. 요청 13개를 마친 뒤 기록된 경로 가운데 `str(my_chart.config.SECTORMAP_PATH)`(워크트리 `Input/sectormap-original.xlsx`)와 같은 것이 0개이고, 픽스처 `registry.xlsx` 경로가 1개 이상이어야 한다. 어긋나면 캡처는 아무것도 쓰지 않고 실패하고, 비교 테스트도 실패한다.
- **요청 목록 (13개)**:
  - `GET /api/sectors/ranking?market={all|kospi|kosdaq}&period={1w|1m|3m}` — 9개
  - `GET /api/stage/overview?market={all|kospi|kosdaq}` — 3개. 이 API는 기간 파라미터가 없다.
  - `POST /api/screen` 본문 `{}` — 1개(AC-VLD-011a용)
- **HTTP 200 단언**: 캡처 시점과 비교 시점 모두 13개 응답의 상태 코드가 200이어야 한다. 하나라도 200이 아니면 캡처는 아무 파일도 쓰지 않고 0이 아닌 종료 코드로 끝난다. 비교 테스트는 실패한다. 503끼리 같다는 이유로 통과하는 일을 막는다.
- **기준선 캡처 (사전 단계, 별도 스크립트)**: `scripts/spec_checks/capture_value_leaders_baseline.py`(신규)로 한다. 비교 테스트 파일과 분리되어 있으므로, 변경 후 `pytest`를 실행해도 기준선이 다시 써지지 않는다.
  - 순서: 이 스크립트를 run 단계의 첫 파일로 만들고, 다른 어떤 운영 파일보다 먼저 실행한다. 실행 직전 `git status --short`의 운영 코드 변경이 0줄이고 HEAD가 기준 SHA임을 §E.2에 적는다.
  - 명령: `.venv/bin/python scripts/spec_checks/capture_value_leaders_baseline.py --out .moai/state/verify/<session>/value-leaders-baseline`
  - 스크립트는 자기 파일 위치에서 저장소 루트를 구해 `sys.path` 맨 앞에 넣는다. 그래서 작업 디렉터리와 관계없이 이 워크트리의 코드를 불러온다. 불러온 `backend` 패키지 경로를 출력해 이를 보인다.
  - `--out` 디렉터리가 이미 있고 비어 있지 않으면 아무것도 쓰지 않고 0이 아닌 종료 코드로 끝난다(덮어쓰기 금지).
  - 출력 파일: `sectors-ranking-<market>-<period>.json` 9개, `stage-overview-<market>.json` 3개, `screen-default.json` 1개, 그리고 `MANIFEST.json`(기준 SHA, 요청별 상태 코드 200, 파일 이름, 고정 입력 파일 3개 `registry.xlsx`·`daily.db`·`weekly.db`의 경로와 sha256) 1개.
  - 이 디렉터리는 git 추적 밖이며 §5 범위 점검에서 제외된다. 실행 명령과 출력(파일 목록)을 §E.2에 기록한다.
- **Given** 위 기준선 13개와 `MANIFEST.json`이 있고
- **When** 변경 후 코드에서 비교 테스트 `backend/tests/test_value_leaders_api.py::test_existing_fields_unchanged`를 환경 변수 `VLD_BASELINE_DIR`에 그 디렉터리를 넣어 실행하면
- **Then** 응답 13개 각각이 기준선과 같다. 단, 이 SPEC이 더한 필드(design.md §3 목록)는 비교 전에 응답에서 재귀적으로 지운다.
  - 기존 필드(`returns`, `trading_value`, `return_window_days`, `trading_value_window_days`, `weight_in_sector`, rank, composite 등)의 키 집합과 값이 기준선과 같아야 한다.
  - 실수는 정확히 같아야 한다.
  - `MANIFEST.json`의 상태 코드가 모두 200이고, 현재 응답도 모두 200이다.
  - **입력 불변 전제**: 비교 테스트는 요청 전에 고정 입력 파일 3개의 sha256을 다시 계산해 `MANIFEST.json`의 값과 비교한다. 하나라도 다르면(캡처와 비교 사이에 섹터맵이나 픽스처 DB가 바뀜) 건너뛰지 않고 실패하며, 실패 메시지에 달라진 파일 이름을 적는다. 이 전제가 맞아야 응답 차이를 코드 변경 탓으로 볼 수 있다.
- **환경 변수 미설정 시 동작**: `VLD_BASELINE_DIR`이 없으면 비교 테스트와 AC-VLD-011a 테스트는 `pytest.skip("VLD_BASELINE_DIR unset: 기준선 비교는 acceptance.md AC-VLD-013의 명시 실행 단계에서만 돈다")`로 건너뛴다. 실패로 끝나지 않는다. 그래서 기본 실행 `.venv/bin/pytest backend/tests -q`의 "새 실패 0" 게이트와 충돌하지 않는다.
  - 환경 변수가 있는데 디렉터리가 없거나, 파일 13개 또는 `MANIFEST.json`이 빠졌거나, `MANIFEST.json`에 입력 파일 sha256이 없으면 건너뛰지 않고 실패한다.
- **명시 실행 (DoD 필수)**: `VLD_BASELINE_DIR=.moai/state/verify/<session>/value-leaders-baseline .venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs -k "existing_fields_unchanged or filter_off"`를 한 번 실행한다. 출력의 건너뛴 수가 0이고 통과 수가 1 이상이어야 한다. 건너뛰기로 끝난 실행은 이 AC의 증거가 아니다. 명령과 출력 원문을 §E.2에 기록한다.
- **AC-VLD-013a**: 같은 시장 필터에서 기간 토글 세 값의 새 지표 값은 서로 같다(새 창은 토글과 무관).
- **AC-VLD-013b**: 기존 테스트 `tests/test_ac_sag_029_trading_value.py`, `tests/test_sector_transitions_rank_alignment.py`, `tests/test_m6_gap_closure.py`가 변경 전과 같이 통과한다.
- 검증: 위 명시 실행 명령

### AC-VLD-014 — 전환 알림 거래대금 조건 결함 수정 (REQ-VLD-014) — Reproduction-First

- **안내 테스트 (먼저 작성, 변경 전에 통과해야 함)**: `tests/test_sector_transition_tv_baseline.py::test_fixture_reaches_tv_block`
  - 픽스처 F2의 주봉 DB로 `compute_sector_bubble(weekly_db, period="1w")`를 직접 부른다.
  - 예외가 나지 않아야 한다. 결과에 이름이 "S"이고 `trading_value > 0`인 항목이 있어야 한다.
  - 이 테스트는 다음 사실을 보인다. 변경 전 코드에서 거래대금 블록(`sector_advanced.py:1024-1032`)이 예외 없이 섹터 S의 값을 얻는다. 그러므로 재현 테스트의 실패는 예외 삼킴이 아니라 결함(기준값 = 현재값)에서 온다.
- **재현 테스트 (먼저 작성, 변경 전에 실패해야 함)**: `tests/test_sector_transition_tv_baseline.py::test_tv_spike_raises_strength_signal`
  - **Given** 픽스처 F2가 있고(§1.2: 다른 신호 3개 고정, RRG 신호 없음)
  - **When** `detect_sector_transitions(weekly_db, daily_db_path=daily_db)`를 호출하면
  - **Then** 다음을 이 순서로 단언한다.
    - (1) 섹터 S가 `emerging_leaders`에 있다.
    - (2) S의 신호 목록에 정확한 문자열 "거래대금 4주 평균 대비 1.5배 이상"이 있다.
- **RED 증거 (§E.2에 원문 기록)**: 기준 SHA 코드에서 다음 두 가지를 관측해야 한다.
  - 안내 테스트는 통과한다.
  - 재현 테스트는 단언 (1)을 통과하고 단언 (2)에서 실패한다.
  - 이 모양("S는 있으나 거래대금 신호가 없음")이 아니면 결함을 의도한 이유로 잡지 못한 것이다. 이때는 수정에 들어가지 않고 픽스처를 고친다. 예를 들어 (1)에서 실패하면 다른 신호 고정이 잘못된 것이다.
- **GREEN 조건**: 변경 후 두 테스트가 통과하고, `caplog`에 `my_chart.analysis.sector_advanced` 로거의 WARNING 이상 기록이 없다. 거래대금 경로가 예외 없이 계산했다는 뜻이다.
- **AC-VLD-014a (약세)**: 같은 호출에서 섹터 W가 `weakening_sectors`에 있다. 그 신호 목록에 정확한 문자열 "거래대금 4주 평균 대비 0.5배 이하"가 있다(비율 0.4). 섹터 T의 신호에는 "거래대금"으로 시작하는 문자열이 없다.
- **AC-VLD-014b (경계)**: S의 현재 주 일평균 합을 바꿔 다음을 확인한다.
  - 150(비율 1.5)이면 강세 거래대금 신호가 있다.
  - 149(비율 1.49)이면 없다.
  - W의 현재 주가 50(비율 0.5)이면 약세 거래대금 신호가 있다.
- **AC-VLD-014c (짧은 주)**: F2 변형에서 G4로 끝나는 주가 3거래일이다. 매일 합이 100이라 주 합은 300으로 다른 주의 60%다. S의 현재 주는 매일 100이다. 이때 S에 어떤 거래대금 신호도 없다(일평균 비교라 짧은 주가 가짜 급감을 만들지 않음).
- **AC-VLD-014d (같은 소속, 블랙박스 관측)**: F2 변형에 종목 x를 더한다.
  - x의 주봉 `stock_meta.sector_major`는 "S", 레지스트리 대분류는 "T"다.
  - x는 s1·s2처럼 G1~G6 주봉 `stock_prices` 행이 있고(종가·거래량 > 0) 기준일 G6 주봉 스냅숏에 포함된다. 그래서 레지스트리 경로에서는 U(all)의 T 구성원이고, 주봉 `stock_meta` 경로에서도 가격 행 조건(`sector_advanced.py:604`의 `name not in price_data`)으로 빠지지 않는다.
  - x는 (G1, G6] 25거래일 모두 일봉 행이 있다. 현재 주에는 매일 `VolumeWon` 300, 기준 4주에는 매일 0이다(행 결측이 아니라 값 0).
  - S의 s1·s2는 모든 주에서 매일 합 100이다.
  - **Then** S의 신호 목록에 "거래대금 4주 평균 대비 1.5배 이상"이 없다.
  - 주봉 소속을 쓰는 구현이면 S의 비율이 (100 + 300) ÷ 100 = 4.0이 되어 신호가 나오므로, 이 단언이 소속 원천을 구별한다.
  - 레지스트리 소속을 쓰면 T의 비율이 (100 + 300) ÷ 100 = 4.0이 되어 T에 거래대금 강세 신호 1개가 붙는다. 그러나 T는 다른 신호가 없어 신호 3개 기준(`sector_advanced.py:1090`)에 못 미치므로 `emerging_leaders`에 들지 않는다. 이 AC는 S만 단언한다.
- 검증: `.venv/bin/pytest tests/test_sector_transition_tv_baseline.py -q`

### AC-VLD-015 — 기준 이력 부족과 예외 (REQ-VLD-015)

- **Given** AC-VLD-014 픽스처 F2의 변형들이 있고
- **When** 다음 각 경우에 `detect_sector_transitions`를 호출하면
  - (a) 격자 날짜 5개
  - (b) `daily_db_path=None`
  - (c) G3로 끝나는 기준 주에 거래일이 없음
  - (d) S의 기준 4주 일평균 합이 모두 0
- **Then** 네 경우 모두 해당 섹터(a·b·c는 모든 섹터, d는 S)에 거래대금 신호(강세·약세)가 없다. 순위·RS·Stage 2 조건으로 만든 나머지 신호는 F2 기본 경우와 같다. 예외가 호출자에게 전파되지 않는다.
- **AC-VLD-015e (예외는 기록)**: `daily_db_path`가 `stock_prices` 테이블이 없는 빈 SQLite 파일을 가리키면 결과는 다음과 같다.
  - 거래대금 신호가 어떤 섹터에도 없다.
  - S·W는 다른 신호 3개로 여전히 각 목록에 있다.
  - `caplog`에 `my_chart.analysis.sector_advanced` 로거의 WARNING 기록이 1개 이상 있다. 그 메시지에 예외 클래스 이름이 들어 있다.
- 검증: `.venv/bin/pytest tests/test_sector_transition_tv_baseline.py -q -k "insufficient or exception"`

### AC-VLD-016 — 응답 필드와 화면 표시 (REQ-VLD-016)

- **Given** 픽스처 응답과 프론트 컴포넌트 테스트가 있고
- **When** 섹터 표·종목 표 API를 호출하고 해당 컴포넌트를 렌더링하면
- **Then** 다음이 모두 성립한다.
  - (1) 새 값 필드는 모두 `{value, reason}` 객체이고, 플래그는 `true`/`false`/`null`이다.
  - (2) 응답 메타에 적용 기준값(θr5·θb·θx·θc·L), 창 길이(5·60·Nud), 실제 기준일 t가 있다.
  - (3) plan.md D-8의 확정 위치에 새 열과 입력이 보인다. 결측 값 칸은 "—"이고 `title`(툴팁)에 이유가 들어 있다.
    - 섹터 순위 표: 머리글 "그룹액션"·"쏠림"·"대금비중Δ" 열 3개
    - 종목 표: 머리글 "5일대금(억)"·"거래대금비중"·"상승/하락 대금비" 열 3개
    - 차트 그리드 탭 필터 막대(`FilterBar`): 라벨 "5일 평균 거래대금 하한(억)" 입력 1개
  - (4) 대장 종목의 "거래대금비중" 칸에 ★ 표시가 있다.
  - (5) 표시 단위: 거래대금은 억, 비중은 %, 배수는 ×, 비중 변화("대금비중Δ")는 %p다.
  - (6) 하한 입력에 50을 넣으면 스크린 요청의 하한 필드가 50이다.
  - (7) "대금비중Δ" 열의 툴팁 또는 보조 라벨은 "5거래일 변화"이며 "주간"이라는 낱말을 쓰지 않는다(D-11).
  - (8) 하한 입력의 첫 렌더 상태는 꺼짐이고 이때 스크린 요청의 하한 필드는 `null`이다. 켜면 입력 기본값은 50이다(D-9).
  - (9) "그룹액션" 칸의 `title`(툴팁)에 동반 상승 비율과 배수가 들어 있다(D-8). 컴포넌트 테스트에 `group_action` 참, 동반 상승 비율 60%, 배수 1.5인 행을 주면 그 칸의 `title`에 "60"과 "%", "1.5"와 "×"가 모두 있다. 동반 상승 비율이 결측(`no_valid_members`)인 행은 칸이 "—"이고 `title`에 그 이유가 있다.
  - (10) "쏠림" 칸의 ⚠ 표지는 `tv_concentrated`가 참일 때만 보인다(D-8). 컴포넌트 테스트에서 세 행을 비교한다: `tv_concentrated` 참(1위 비중 85%) 행은 ⚠가 있다. 거짓(1위 비중 40%) 행은 ⚠가 없다. `tv_single_member` 참(1위 비중 100%, `tv_concentrated` 거짓) 행은 ⚠ 없이 단일 종목 표지가 있다.
- **AC-VLD-016a (이름 구분)**: 새 거래대금 비중 열의 머리글은 "거래대금비중"이며 기존 "섹터비중"과 다르다(D-7). 응답 필드 이름은 `tv_share_in_group`이다.
- 검증: `.venv/bin/pytest backend/tests/test_value_leaders_api.py -q`, `npm --prefix frontend run test -- SectorRankingTableTv StockTableTv LiquidityFilter`

## 3. 엣지 케이스

| ID | 상황 | 기대 동작 | 관련 AC |
| --- | --- | --- | --- |
| E1 | 거래정지일(`VolumeWon = 0`) | 평균에 0으로 들어간다 | AC-VLD-001a |
| E2 | `VolumeWon` NULL·음수 (운영 DB에는 현재 0행) | 행 결측으로 보고 종목 단위 지표를 결측 처리한다 | AC-VLD-001b |
| E3 | 신규 상장(60거래일 미만, 현재 7종목) | `avg5`는 값, `avg60`·배수 기여는 결측이다. 그룹 합계 지표에서는 과거 창에 0을 기여한다 | AC-VLD-002, AC-VLD-007, AC-VLD-009b |
| E4 | 상장폐지(기준일에 행 없음) | 결과와 그룹 구성원에 나타나지 않는다 | AC-VLD-002b |
| E5 | 단일 종목 그룹 | 쏠림 100%, 경고 없음, 단일 종목 표지 | AC-VLD-005b |
| E6 | 그룹 전체 거래정지 | 비중·쏠림·배수는 `zero_denominator`, 동반 상승은 `no_valid_members`, 액션은 `null` | AC-VLD-004c, 005c, 006a, 007b, 008 |
| E7 | 정확히 기준값 (+5%, 50%, 80%, 50.0, 1.5, 0.5) | 모두 "이상/이하" 쪽에 포함 | AC-VLD-005a, 006, 008, 011, 014b |
| E8 | 시장 필터 KOSPI/KOSDAQ | 분모·구성원 모두 U(m) | AC-VLD-012 |
| E9 | 기간 토글 변경 | 기존 값 불변, 새 값도 토글과 무관 | AC-VLD-013 |
| E10 | 짧은 주(공휴일) | 일평균 비교라 가짜 신호 없음 | AC-VLD-014c |
| E11 | 격자 이력 6주 미만 / 일봉 경로 없음 / 계산 예외 | 거래대금 조건만 건너뛴다. 예외는 경고 로그로 남긴다 | AC-VLD-015, 015e |
| E12 | 1위 종목이 하한 미달 | 대장 없음, 비중·순위는 표시 | AC-VLD-004b |
| E13 | 동률 비중 | 종목명 오름차순 | AC-VLD-004a |
| E14 | 하락일 없음 / 거래 없음 | `no_down_days` / `no_trades` | AC-VLD-010 |
| E15 | 종목 표에만 있고 U(m)에 없는 종목 | 비중·순위 결측, 이유 `not_in_group_universe` | AC-VLD-004d |
| E16 | 레지스트리 소속과 주봉 소속이 다른 종목 | 전환 알림은 레지스트리(섹터 표) 소속을 쓴다 | AC-VLD-014d |

## 4. 품질 게이트

| 게이트 | 기준 | 명령 |
| --- | --- | --- |
| 새 단위 테스트 | AC-VLD-001~010 전부 통과 | `.venv/bin/pytest tests/test_trading_value_metrics.py -q` |
| 결함 재현·회귀 | RED 원문(안내 통과 + 재현 단언 (2) 실패) 기록 + 통과 | `.venv/bin/pytest tests/test_sector_transition_tv_baseline.py -q` |
| API 계약 | AC-VLD-004d, 011, 012, 016 통과 (기준선 비교 테스트는 이 실행에서 이유와 함께 건너뜀) | `.venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs` |
| 기준선 비교 | AC-VLD-011a·013 통과, 건너뛴 수 0, 통과 수 1 이상 | `VLD_BASELINE_DIR=.moai/state/verify/<session>/value-leaders-baseline .venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs -k "existing_fields_unchanged or filter_off"` |
| 파이썬 전체 회귀 | 통과 수가 기준선보다 줄지 않고 새 실패 0 (기준선 비교 테스트는 `VLD_BASELINE_DIR` 미설정으로 건너뜀 — 실패 아님) | `.venv/bin/pytest tests -q`, `.venv/bin/pytest backend/tests -q` |
| 프론트 테스트 | 기준선 대비 새 실패 0 | `npm --prefix frontend run test` |
| 타입 | 종료 코드 0 | `npm --prefix frontend run typecheck` |
| 린트 | 오류·경고 수가 기준선보다 늘지 않음 | `npm --prefix frontend run lint`, `.venv/bin/ruff check my_chart backend tests` |
| 커버리지 | 새 모듈 85% 이상 | `.venv/bin/pytest tests/test_trading_value_metrics.py --cov=my_chart.analysis.trading_value_metrics --cov-report=term-missing -q` |
| 원천 단일성 | AC-VLD-003 두 grep 출력 0줄 | AC-VLD-003 참조 |

## 5. 범위 점검 (변경 파일 허용 목록)

다음 명령의 출력에 나오는 경로는 모두 아래 허용 목록 안에 있어야 한다. 목록 밖 경로가 하나라도 있으면 미통과다. `.moai/state`(기준선 스냅숏 포함)는 제외 대상이다.

```
git status --short -- . ':!.moai/specs/SPEC-VALUE-LEADERS-001' ':!.moai/logs' ':!.moai/harness' ':!.moai/lessons-inbox.jsonl' ':!.moai/state' ':!.moai/reports'
```

허용 목록 (33개):

- `CHANGELOG.md` (sync 단계에서 manager-docs가 작성)
- `my_chart/analysis/trading_value_metrics.py` (신규)
- `my_chart/analysis/sector_metrics.py` (필요할 때만, U(m) 공개 함수 추가)
- `my_chart/analysis/sector_advanced.py`
- `backend/schemas/sector.py`
- `backend/schemas/envelope.py`
- `backend/schemas/stage.py`
- `backend/schemas/screen.py`
- `backend/services/sector_ranking_service.py`
- `backend/services/stage_service.py`
- `backend/services/screen_service.py`
- `frontend/src/types/market.ts` (`SectorRankItem` 블록 안에서만 수정, 아래 "블록 제한" 참조)
- `frontend/src/types/stage.ts`
- `frontend/src/types/filter.ts`
- `frontend/src/presets/utils.ts`
- `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx`
- `frontend/src/components/StockExplorer/StockTable.tsx`
- `frontend/src/components/StockExplorer/stockTableColumns.ts`
- `frontend/src/components/FilterBar/FilterBar.tsx`
- `frontend/src/components/FilterBar/LiquidityFilter.tsx` (신규)
- `tests/test_trading_value_metrics.py` (신규)
- `tests/test_sector_transition_tv_baseline.py` (신규)
- `tests/test_consumer_dates.py` (수정 — run 단계 보정 0.3.2: 새 모듈 `trading_value_metrics.py`의 일봉 달력 조회가 AC-SGR-005.2 날짜 관용구 잔류 집합 검사의 새 소비자가 되어, `EXECUTABLE_ALLOWLIST` 등재와 상한 4→5 확장이 필요했다. 리더 승인 2026-12-02(ask 답변), 일봉 소비자는 meta_service·universe 선례대로 사유와 함께 등재. grep 상수(`_AC005_GREP`)와 SPEC-SECTOR-GRID-001 문서는 바꾸지 않음)
- `backend/tests/test_value_leaders_api.py` (신규)
- `scripts/spec_checks/capture_value_leaders_baseline.py` (신규, AC-VLD-013 기준선 캡처 전용)
- `frontend/src/presets/__tests__/filter-presets.test.ts`
- `frontend/src/components/StockExplorer/__tests__/stockTableColumns.test.ts` (수정 — run 단계 보정 0.3.2: D-8 확정 결정 "새 열부터 접는다"로 COLLAPSE_ORDER 앞쪽에 거래대금 3열이 붙어, 옛 순서를 정확 일치 단언하던 이 테스트를 새 순서로 갱신. 리더 승인 선례(2026-12-02, tests/test_consumer_dates.py)와 같은 사유 명시 + docs 커밋 분리)
- `frontend/src/components/StockExplorer/__tests__/StockTable.m4.test.tsx` (수정 — 같은 연쇄: collapseLevel 1~3이 이제 거래대금 3열을 숨기고 가로 스크롤 표시는 6열 전부 접힌 단계에서 켜진다)
- `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTable.m4.test.tsx` (수정 — 같은 연쇄: 대금비중Δ 열 결측 셀도 "–"를 렌더해 rank_change 유지 단언을 클래스 쿼리로 좁힘)
- `frontend/src/components/common/__tests__/er2-screens.test.tsx` (수정 — 같은 연쇄: 결측 metric-cell 개수가 섹터 표 8→9, 종목 표 6→9)
- `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTableTv.test.tsx` (신규)
- `frontend/src/components/StockExplorer/__tests__/StockTableTv.test.tsx` (신규)
- `frontend/src/components/FilterBar/__tests__/LiquidityFilter.test.tsx` (신규)

반드시 나타나면 안 되는 경로:
- `my_chart/db/daily.py`
- `tests/conftest.py`
- `tests/fixtures/frozen/aggregation-2026-08-11/` 아래 모든 파일
- `backend/services/market_service.py`, `backend/schemas/market.py`
- `tests/test_daily.py`
- `frontend/package-lock.json`, `frontend/pnpm-lock.yaml`
- `frontend/src/components/ChartGrid/ChartCell.tsx`
- `backend/services/sector_detail_service.py`, `frontend/src/components/SectorAnalysis/SectorDetailPanel.tsx` (하위 업종 수준은 후속 SPEC, plan.md D-2)

이 중 하나를 고쳐야 할 필요가 생기면 run 단계에서 차단 보고를 하고 SPEC을 개정한다. `my_chart/db/daily.py`, `tests/test_daily.py`, `backend/services/market_service.py`, `backend/schemas/market.py`는 카드 지시로 고치지 않는 파일이다(카드 t35와의 겹침 회피).

블록 제한 — `frontend/src/types/market.ts`:
- 카드 지시에 따라 이 파일은 `export interface SectorRankItem {` 블록(기준 SHA에서 90-105행) 안에서만 고친다. 다른 타입(`SectorRankingResponse`, `ExcludedSector` 등)과 블록 밖 줄은 바꾸지 않는다.
- 점검 명령: `git diff -U0 <기준 SHA> -- frontend/src/types/market.ts`. 출력의 모든 hunk 머리글 `@@ -a,b +c,d @@`에서 기준 쪽 범위가 블록 안이어야 한다. 줄 삽입(`b = 0`)이면 90 ≤ a ≤ 104, 줄 수정·삭제(`b > 0`)이면 91 ≤ a이고 a + b − 1 ≤ 104다. 하나라도 벗어나면 미통과다.
- 결과적으로 `{value, reason}` 형태의 새 필드 타입은 블록 안에 인라인으로 쓴다. 블록 밖에 `import` 줄이나 공용 타입을 더하는 것도 블록 밖 수정이므로 허용하지 않는다. 응답 메타 `tv_thresholds`·`tv_windows`는 화면이 쓰지 않으므로 `SectorRankingResponse`에 선언하지 않는다.

## 6. 완료 정의 (Definition of Done)

- [x] plan.md §G의 결정(D-1~D-13)이 확정되어(2026-12-02, 사용자 답변(리더 경유)) spec.md §1.4·§1.5·§3과 이 파일의 기대값에 반영되어 있다 (plan-phase 0.3.0에서 완료)
- [ ] 사전 단계 기록이 `progress.md` §E.2에 원문으로 있다
  - 가상환경·프론트 의존성 준비
  - 기준 SHA
  - 변경 전 기준선: 파이썬·프론트 테스트 통과 수, 타입·린트 종료 코드와 오류 수
  - 응답 기준선 캡처 직전의 HEAD SHA와 `git status --short`, 캡처 명령(`scripts/spec_checks/capture_value_leaders_baseline.py`)과 출력(불러온 `backend` 경로, 파일 14개 목록, 13개 모두 200, `MANIFEST.json`의 고정 입력 파일 sha256 3개)
- [ ] `npm --prefix frontend run test`의 실제 출력(작업 디렉터리, 수집된 테스트 파일 수)이 §E.2에 있다. `frontend/` 밖 테스트가 수집되지 않았음을 보이는 근거다
- [ ] AC-VLD-014의 RED 원문 출력이 §E.2에 있다. 변경 전 코드에서 안내 테스트는 통과하고, 재현 테스트는 단언 (2)에서 실패해야 한다 (Reproduction-First 증거)
- [ ] AC-VLD-001~010 새 테스트가 구현 전에 실패한 RED 원문 출력이 §E.2에 있다 (test-first 증거)
- [ ] AC-VLD-001~016이 모두 PASS이고, 각 항목의 명령과 실제 출력이 §E.2에 있다
- [ ] 다음 명령이 모두 실행되어 결과가 기록되어 있다:
  - `.venv/bin/pytest tests/test_trading_value_metrics.py tests/test_sector_transition_tv_baseline.py -q`
  - `.venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs`
  - `VLD_BASELINE_DIR=.moai/state/verify/<session>/value-leaders-baseline .venv/bin/pytest backend/tests/test_value_leaders_api.py -q -rs -k "existing_fields_unchanged or filter_off"` — 건너뛴 수 0, 통과 수 1 이상이어야 한다
  - `.venv/bin/pytest tests -q`
  - `.venv/bin/pytest backend/tests -q`
  - `npm --prefix frontend run test`
  - `npm --prefix frontend run test -- SectorRankingTableTv StockTableTv LiquidityFilter filter-presets`
  - `npm --prefix frontend run typecheck`
  - `npm --prefix frontend run lint`
- [ ] §5 범위 점검 명령 출력이 허용 목록 안에 있고, 락 파일 변화가 없으며, `frontend/src/types/market.ts`의 `git diff -U0` 점검이 블록 제한을 통과한다
- [ ] 새 모듈 커버리지가 85% 이상이다 (명령 출력 기록)
- [ ] 수동 화면 확인을 마쳤다. 개발 서버를 재시작한 뒤 사람이 다음을 확인한다. 자동 판정이 불가능한 항목이라 병합 뒤 리더·사용자가 확인한다.
  - 섹터 표의 새 열
  - 종목 표의 대장 표시
  - 필터 막대의 하한 입력
  - 시장 개요의 전환 알림에 거래대금 신호가 나올 수 있음
- [ ] 확인하지 못한 항목은 `progress.md`에 미검증 사항으로 적었다
