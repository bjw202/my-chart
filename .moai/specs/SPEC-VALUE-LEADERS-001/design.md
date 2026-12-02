# SPEC-VALUE-LEADERS-001 설계

> 요구사항(무엇·왜)은 `spec.md`가 기준이다. 이 문서는 run 단계가 따를 계산 흐름, 응답 필드 배치, 전환 알림 기준 설계를 적는다. plan.md §G의 결정 13건은 2026-12-02에 확정됐고(출처: 사용자 답변(리더 경유)), 이 문서는 그 확정안을 기술한다. 화면 이름 "거래대금비중"과 필드 `tv_share_in_group`(D-7), 화면 배치(D-8), 전환 알림 기준(D-13)은 확정값이다. 그 밖의 내부 함수 이름과 필드 이름은 run 단계가 다듬을 수 있는 제안이다.

## 1. 계산 흐름

```
요청(market m, as_of)
  ├─ 기준일 t = 거래일 달력에서 as_of 이하 최근 거래일
  ├─ 일봉 조회 1회: Date ∈ [W(t, max(60, Nud)) 첫 날, t]   (Name, Date, Close, Change, VolumeWon)
  │     └─ W(t5, 5)는 W(t, 60) 안에 들어가므로 추가 조회가 없다
  ├─ 종목 단위 지표 (REQ-VLD-001~004)
  │     avg5, avg60, r5, ud_ratio — 창에 행 결측이면 insufficient_history
  ├─ 그룹 단위 지표 (REQ-VLD-005~011) — 입력: U(m)의 종목→섹터 맵
  │     share/rank/leader, concentration, breadth, multiple, action, share Δ(I10)
  └─ 응답 배선
        섹터 표: 섹터별 그룹 지표
        종목 표: 종목 단위 지표 + 자기 그룹 안의 share/rank/leader
        스크린: avg5 하한 조건만 (그룹 무관)
```

- 일봉 조회는 요청마다 한 번이다. `stock_prices`에는 `PRIMARY KEY (Name, Date)`와 `idx_daily_date`가 있어 날짜 범위 조회가 색인을 탄다(research.md §2 #20).
- 새 모듈 `my_chart/analysis/trading_value_metrics.py`는 다음 두 층으로 나뉜다.
  - 일봉 DB를 한 번 읽는 함수
  - DB를 모르는 순수 계산 함수. 단위 테스트는 이 층을 직접 부른다.
- 종가×거래량 표현은 새 모듈에 없어야 한다(AC-VLD-003).

## 2. 화면 유니버스와 대장 일치

- U(m)는 섹터 표 집계가 받아들이는 구성원 집합이다(spec.md §1.4). 섹터 표 경로(`compute_sector_aggregates`)는 이미 이 집합을 만든다. 그러므로 그룹 지표는 그 경로에서 계산하고 결과를 넘긴다.
- 종목 표 경로(`get_stage_overview`)는 지금 U(m)을 만들지 않는다. 종목 표가 대장 표시를 섹터 표와 같게 하려면 둘 중 하나가 필요하다.
  - **방안 1 (채택)**: 섹터 표와 같은 U(m) 산출 함수(레지스트리 매핑 + 유효 유니버스 + 기준일 스냅숏 + 시장 필터)를 호출한다. 그 결과로 그룹 지표를 계산한 뒤 종목별로 조인한다.
  - 방안 2 (기각): 종목 표 자신의 종목 집합으로 그룹 지표를 계산한다. 이 경우 섹터 표와 대장이 달라질 수 있어 REQ-VLD-005의 일치 요구를 어기므로 쓰지 않는다.
- 종목 표에만 있고 U(m)에 없는 종목의 비중·순위는 결측이고, 이유는 `not_in_group_universe`다.
- 섹터 표에는 AG-5(구성원 5개 미만)로 빠진 섹터가 나타나지 않는다. 그러나 그 섹터 종목의 비중·대장은 종목 표에 나타날 수 있다. 같은 계산 결과를 쓰므로 모순이 없다.
- 섹터 거래대금 비중 변화(I10)의 분모는 U(m) 전체다. 여기에는 "기타"와 AG-5로 빠진 섹터가 포함되며, 섹터 표 벤치마크 유니버스 `all_members`와 같은 집합이다.

## 3. 응답 필드 배치 (D-7·D-8 확정)

| 수준 | 응답 | 필드 | 의미 |
| --- | --- | --- | --- |
| 종목 | 종목 표 `Stage2Candidate` | `avg_tv_5d`, `avg_tv_60d` | REQ-VLD-001 (억원, `{value, reason}`). `avg_tv_60d`는 API 전용(화면 자리 없음) |
| 종목 | 종목 표 | `tv_share_in_group`, `tv_rank_in_group`, `is_tv_leader` | REQ-VLD-005. `tv_rank_in_group`은 API 전용(화면 자리 없음) |
| 종목 | 종목 표 | `ud_tv_ratio` | REQ-VLD-004 |
| 그룹 | 섹터 표 `SectorRankItem`(sectors[]) **와** `SectorAggregateModel`(data[]) | `tv_leader_name`, `tv_top1_share`, `tv_concentrated`, `tv_single_member` | REQ-VLD-005·006 |
| 그룹 | 섹터 표 두 표면 모두 | `tv_breadth_5d`, `tv_multiple_5d_60d`, `group_action` | REQ-VLD-007·008·009 |
| 그룹 | 섹터 표 두 표면 모두 | `tv_share_change_1w` | REQ-VLD-010 (%p) |
| 메타 | 두 응답 공통 | `tv_thresholds`, `tv_windows`(실제 t 포함) | REQ-VLD-016. 화면 표시 없음, 프론트 타입에도 선언하지 않음(`market.ts` 블록 제한) |
| 요청 | `ScreenRequest` | `avg_tv_5d_min` | REQ-VLD-013 (억원, `None`이면 필터 없음, 음수 거부) |

- **run 단계 보정 (0.3.2)**: 그룹 필드는 섹터 표의 두 표면(`sectors[]` = `SectorRankItem`, `data[]` = `SectorAggregateModel`)에 **같은 값으로** 들어간다. 0.3.1까지는 `SectorRankItem`만 적었다. `data[]` 항목은 `aggregate_types.SectorAggregate` dataclass(허용 목록 밖, 수정 금지)에서 만들어지므로, 서비스가 응답 모델을 만든 뒤 모델 필드를 직접 채운다(`aggregate_model()` 변환 뒤). 두 표면의 값이 다르면 안 된다(AC-VLD-004d는 이를 검사한다).
- `tv_leader_name`은 값이 문자열(종목 이름)이므로 `MetricValueModel`(값이 float)에 담을 수 없다. 값이 `str | None`인 문자열용 `{value, reason}` 모델을 `backend/schemas/envelope.py`에 하나 더한다(예: `MetricValueStrModel`). 이유 코드는 문자열 모델도 `str | None`으로 받는다.

- 값 필드는 `MetricValueModel` 형태(`{value, reason}`)다. 플래그는 `true`/`false`/`null`(판정 불가)이다.
- 기존 필드는 이름·값·위치를 바꾸지 않는다(REQ-VLD-012). 봉투 공통 필드는 추가 전용이다(`backend/schemas/envelope.py` 하위 호환 방침).
- 프론트 `ScreenRequest` 타입과 `DEFAULT_SCREEN_REQUEST`에 `avg_tv_5d_min`(기본 `null`)을 더한다. `isEqualScreenRequest`에도 이 필드를 더한다(REQ-VLD-013).
- `tv_share_in_group`은 D-7 확정 이름이다. 나머지 필드 이름은 run 단계에서 기존 응답 명명 관례에 맞춰 다듬을 수 있으나, 기존 필드와 겹치거나 기존 "섹터비중"(`weight_in_sector`)과 혼동되는 이름은 쓰지 않는다.

### 3.1 화면 배치 (D-8·D-9·D-11 확정)

| 화면 | 위치 | 머리글·라벨 | 내용 |
| --- | --- | --- | --- |
| 섹터 분석 탭 | 섹터 순위 표 | "그룹액션" | ✓/✗/—, 툴팁에 동반 상승 %와 배수 × |
| 섹터 분석 탭 | 섹터 순위 표 | "쏠림" | 대장 이름 + 1위 비중 %, θc 이상이면 ⚠, 단일 종목 표지 |
| 섹터 분석 탭 | 섹터 순위 표 | "대금비중Δ" | %p, 툴팁·보조 라벨 "5거래일 변화" ("주간"이라고 쓰지 않음) |
| 종목 탐색 탭 | 종목 표 | "5일대금(억)" | `avg_tv_5d` |
| 종목 탐색 탭 | 종목 표 | "거래대금비중" | `tv_share_in_group` %, 대장이면 ★ |
| 종목 탐색 탭 | 종목 표 | "상승/하락 대금비" | `ud_tv_ratio` |
| 차트 그리드 탭 | 필터 막대(`FilterBar`) | "5일 평균 거래대금 하한(억)" | 기본 꺼짐, 켜면 50 (D-9) |

- 좁은 화면에서는 새 열부터 접는다.
- 이 표에 없는 `avg_tv_60d`·`tv_rank_in_group`과 응답 메타는 화면에 표시하지 않는다(spec.md REQ-VLD-016).
- 프론트 섹터 표 타입은 `frontend/src/types/market.ts`의 `SectorRankItem` 블록 안에서만 확장한다. `{value, reason}` 필드 타입은 그 블록 안에 인라인으로 쓴다(acceptance.md §5 블록 제한).
- 결측 칸은 "—"이고 `title` 툴팁에 이유 문장을 넣는다(D-4).

## 4. 전환 알림 거래대금 기준 (D-13 확정안)

### 4.1 창과 값

- 주봉 정규 격자 날짜를 G라 한다(`compute_weekly_grid(db_path).dates`). 주 창 k = 거래일 달력의 (G[−k−1], G[−k]] 구간이며, k=1이 현재 주, k=2..5가 기준 4주다.
- 섹터 s의 주 창 k 값은 일평균 거래대금 합이다. 식은 `V_k(s) = Σ_{구성원 i, 날짜 d ∈ 창 k} VolumeWon(i, d) ÷ (창 k의 거래일 수)`다. 행이 없는 (i, d)는 0을 기여한다.
- 기준값은 `B(s) = (V_2 + V_3 + V_4 + V_5) ÷ 4`, 비율은 `R(s) = V_1 ÷ B(s)`다.
- `R ≥ 1.5`이면 강세 신호 "거래대금 4주 평균 대비 1.5배 이상"이 나온다. `R ≤ 0.5`이면 약세 신호 "거래대금 4주 평균 대비 0.5배 이하"가 나온다. 문자열은 현재 코드와 같다.
- 구성원은 `_transition_rankings`가 쓰는 섹터 표 소속(U(all), 현재 기준일)이며, 다섯 창 모두 같은 집합을 쓴다.

### 4.2 건너뜀과 예외

- 다음 경우에는 조건 4를 평가하지 않는다. 신호도 없다.
  - G가 6개 미만이다.
  - 기준 창 중 하나에 거래일이 없다.
  - `daily_db_path`가 `None`이다.
  - `B(s) == 0`이다.
- 거래대금 계산이 예외를 내면 조건 4를 모든 섹터에서 건너뛴다. 이때 모듈 로거(`logging.getLogger(__name__)`, 신설)로 경고를 한 줄 남긴다. 순위·RRG 예외 처리는 바꾸지 않는다.
- 현재 격자 사용(`grid.dates[-5:]`)은 순위 비교용으로 그대로 둔다. 거래대금 조건만 `grid.dates[-6:]`을 따로 쓴다.

### 4.3 기각한 대안 (기록용)

D-13은 2026-12-02에 위 확정안으로 정해졌다. 아래 대안은 채택하지 않았으며 run 단계에서 구현하지 않는다.

| 기각안 | 채택했다면 바뀌었을 곳 |
| --- | --- |
| B (현재 주 포함 4주 평균) | 기준값을 `(V_1 + V_2 + V_3 + V_4) ÷ 4`로 바꾸고 필요한 격자 날짜를 5개로 줄인다. AC-VLD-014의 기대 비율이 달라진다 |
| C (4주 전 한 주와 비교) | 기준값을 `V_5`로 바꾼다. 다른 조건(순위·RS·Stage 2)과 같은 비교 구조가 된다 |
| D (주봉 원천 유지) | 원천은 주봉 `Close * Volume`을 유지하고, 직전 4주 주봉으로 기준값을 만든다. 소속도 주봉 `stock_meta`를 유지한다. 그 대신 AC-VLD-003의 두 번째 grep은 적용하지 않는다 |

## 5. 결측 이유 코드

| 이유 | 뜻 | 쓰는 곳 |
| --- | --- | --- |
| `insufficient_history` | 창의 어떤 날에 그 종목 행이 없거나 값이 NULL·음수다 | 종목 단위 지표, 배수의 V가 빈 경우 |
| `zero_denominator` | 분모가 0이다 | 비중, 쏠림, 배수, 비중 변화 |
| `no_valid_members` | 동반 상승 비율의 분모가 0이다 | 동반 상승 비율 |
| `no_down_days` | 하락일 합이 0이고 상승일 합이 0보다 크다 | 상승/하락 대금비 |
| `no_trades` | 상승일·하락일 합이 모두 0이다 | 상승/하락 대금비 |
| `below_liquidity_floor` | 1위 종목의 `avg5`가 L 미만이다 | 대장 이름 |
| `not_in_group_universe` | 종목 표 종목이 U(m)에 없다 | 종목 표의 비중·순위 |

- **run 단계 보정 (0.3.2)**: 위 이유 코드 7개는 새 모듈 `trading_value_metrics.py` 안의 별도 표현과 응답 모델에서만 쓴다. `aggregate_types.VALID_REASONS`(missing·insufficient·unavailable 3개)는 허용 목록 밖이라 고치지 않으며, 이 7개를 거기에 추가하지 않는다. `MetricValueModel.reason`과 새 문자열 모델의 `reason`은 `str | None`이라 임의 코드를 그대로 직렬화한다.

화면은 이유를 한국어 툴팁 문장으로 바꿔 보여 준다(예: `insufficient_history` → "상장 N거래일, 60일 미만"). 문장 목록은 run 단계에서 정한다.

## 6. 테스트 설계

- **계산 엔진**: acceptance.md §1의 손 계산 픽스처 F1(65거래일, 8종목, 4섹터)을 임시 SQLite로 만든다. 공용 `tests/conftest.py`는 고치지 않는다.
- **전환 알림**: acceptance.md AC-VLD-014의 픽스처 F2를 쓴다(격자 6주, 섹터 S·W·T).
  - `_transition_rankings`와 `compute_rrg_data`를 monkeypatch해, 거래대금 이외 신호 3개를 고정하고 RRG 신호는 없앤다.
  - 수정 전 코드에서는 섹터가 목록에 있으나 거래대금 신호가 없어 실패한다.
  - 같은 픽스처로 수정 전 `compute_sector_bubble`을 직접 불러 예외 없이 섹터 S를 돌려주는지 확인한다. 이로써 RED가 예외 삼킴 때문이 아님을 보인다.
- **API 보존**: 동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/`에 경로를 고정한 `TestClient(app)`를 쓴다. 생성은 `with` 없이 하여 lifespan을 돌리지 않는다. 섹터 표 9개, 종목 표 3개, 스크린 1개 응답의 기존 필드를 기준선 파일과 비교한다(acceptance.md AC-VLD-013).
  - 경로는 `backend.deps`가 아니라 각 라우터 모듈 속성(`sectors`·`stage`의 주봉·일봉, `screen`의 일봉)과 `sector_advanced.DEFAULT_DB_DAILY`, 레지스트리 경로를 패치해 고정한다. 라우터가 값을 import 시점에 복사하기 때문이다.
  - `sqlite3.connect`를 감싸 운영 경로(`Output/stock_data_*`)가 한 번도 열리지 않았음을 단언하고, 모든 응답이 HTTP 200임을 단언한다.
  - 기준선은 별도 스크립트 `scripts/spec_checks/capture_value_leaders_baseline.py`로 변경 전에 한 번만 만든다(덮어쓰기 거부). 비교 테스트는 `VLD_BASELINE_DIR`이 없으면 이유와 함께 건너뛰고, DoD에서 환경 변수를 넣어 한 번 명시 실행한다.
  - 시장 필터(AC-VLD-012)는 섹터마다 시장별 5종목 이상인 임시 픽스처 F3로 본다. AG-5(`MIN_SECTOR_MEMBERS = 5`)를 패치하지 않고도 섹터 행이 나오게 하기 위해서다.
- **프론트**: 컴포넌트 테스트는 `npm --prefix frontend run test -- <필터>`로 실행한다(research.md §1.6).
