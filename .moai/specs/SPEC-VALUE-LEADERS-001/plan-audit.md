# SPEC 감사 보고서: SPEC-VALUE-LEADERS-001

Iteration: 1/3
Verdict: FAIL
Overall Score: 0.80 (네 차원 조화평균 0.796, Tier M 통과 기준 0.80과 경계)

> 작성자 추론 맥락은 M1 맥락 격리 원칙에 따라 무시했다. 감사 입력은 `spec.md`, `plan.md`, `acceptance.md`, `progress.md`와 저장소 코드·운영 DB(읽기 전용) 관측뿐이다.
> 감사일 2026-12-02, 워크트리 HEAD `3a14f75`(브랜치 `WT-value-leaders`). 이 파일 외에는 아무것도 수정하지 않았다.

## 요약

판정은 **FAIL**이다. 실패의 직접 원인은 MP-7(미해결 `[NEEDS CLARIFICATION]` 표지)이다. plan.md §G의 결정 12건이 아직 열려 있어 run 진입 전에 사용자 답을 받아야 한다. 이는 계획대로 질문을 올바르게 표시한 결과이며, 결정을 몰래 정하지 않았다는 점은 오히려 강점이다.

그러나 표지 문제만 해소하면 통과하는 상태는 아니다. 내용 측면에서 **차단 결함 8건**이 따로 있다.

- 전환 알림 수정 방식의 설계 결정이 질문 목록에 빠져 있다.
- "화면 유니버스" 정의가 없다.
- 결측 행 처리 규칙이 REQ와 AC 사이에서 어긋난다.
- 종목 표 API에 없는 기간 토글을 전제한 AC가 있다.
- 프론트 테스트 명령이 잘못된 경로를 가리킬 가능성이 높다.
- 허용 목록에서 프리셋 비교 파일이 빠졌다.
- 파일 수가 Tier M 범위를 넘는다.
- 결함 재현 테스트의 RED가 결함 때문인지 구별되지 않는다.

코드 주장(결함 위치·`VolumeWon` 산식·호출 경로)과 운영 DB 측정값은 직접 확인한 범위에서 모두 맞았다.

## Must-Pass 결과

- [PASS] **MP-1 REQ 번호 일관성**: REQ-VLD-001(spec.md:L127)부터 REQ-VLD-016(L229)까지 16개가 빈 번호·중복 없이 세 자리 0채움으로 이어진다.
- [PASS] **MP-2 GEARS 형식** (요구사항 층 `REQ-XXX`에 대해서만 판정): 16개 모두 다섯 패턴 중 하나에 맞는다. Ubiquitous "The … engine shall …"(L129 등), Event "When …, … shall"(L140, L225), State "While …"(L199), Unwanted "shall not change"(L203), Where "Where the liquidity floor filter is enabled …"(L209). 수용 기준 층의 Given-When-Then은 정상 형식이라 이 항목에서 감점하지 않았다. 라벨 "Event-detected"(L138, L223)는 비표준 명칭이지만 문장 패턴은 맞다(D14, 선택 사항).
- [PASS] **MP-3 YAML 머리말**: 필수 12필드가 모두 있다(spec.md:L2-L13). `version: "0.1.0"`은 따옴표가 있고, `created`·`updated`는 ISO 날짜, `priority: P1`, `phase: "v0.6.0 target"`(생명주기 단계명이 아님), `lifecycle: spec-anchored`, `tags`는 쉼표 문자열이다. 거부 별칭(`created_at` 등)은 없다. `tier: M`은 선택 필드다. `related_specs`는 스키마에 없는 추가 필드지만 거부 대상도 아니다.
- [N/A] **MP-4 언어 중립성**: 이 저장소 전용(Python + TypeScript) 기능 SPEC이며 템플릿 대상 콘텐츠가 아니다.
- [PASS] **MP-5 D7 교차 SPEC 조정**: 참조 SPEC은 SECTOR-AGGREGATION-001, SECTOR-METRIC-UNIFY-001, SECTOR-UX-001이며 모두 `status=completed`다. retired·superseded·archived 상태는 없다. `SPEC-VALUE-LEADERS-002`(plan.md:L176)는 아직 없는데, §F의 분할 제안 속 미래 SPEC이므로 SHOULD 수준 정보다(D15).
- [PASS] **MP-6 D8 플랫폼 규율**: 세 문서의 `syscall` 등장 수는 0/0/0이다.
- [FAIL] **MP-7 명확화 게이트**: `grep -n '\[NEEDS CLARIFICATION' plan.md`에서 **12건**이 나왔다(D-1~D-12, plan.md:L183, L191, L198, L205, L212, L217, L224, L231, L240, L246, L252, L257). research.md는 Tier M이라 없다. 이 게이트는 점수와 무관하게 적용되며 D1(심각도 critical)로 기록했다.

## 차원별 점수 (0.0~1.0, 기준표 고정)

| 차원 | 점수 | 기준 구간 | 근거 |
|------|------|-----------|------|
| 명확성 | 0.75 | 0.75 | 대부분 REQ는 해석이 하나뿐이다(예: REQ-VLD-008 "same member set V", L178). 다만 "screen universe"가 정의되지 않았고(L129·L189·L209, §1.4 용어표 L79-93에 항목 없음), 결측 행 처리가 REQ-VLD-003(L140)과 AC-VLD-009b(acceptance.md:L105) 사이에서 충돌한다 |
| 완전성 | 0.80 | 0.75~1.0 | HISTORY(L21), 환경·문제(L29), 가정(L110), 요구사항(L123), 제외 범위(L259, `### Out of Scope — …` H3 4개와 `-` 항목), AC·엣지·게이트·범위·DoD(acceptance.md)가 모두 있다. 감점: 23파일 규모에 Tier M 산출물만 갖췄고(plan.md:L85), 허용 목록에서 `presets/utils.ts`가 빠졌으며, 스냅숏 저장 위치가 정해지지 않았다 |
| 검증 가능성 | 0.75 | 0.75 | F1 픽스처의 손 계산 기대값을 전부 재계산했고 모두 맞았다(아래 "검증한 사실"). 감점: AC-VLD-010 U4의 수치 기대값 없음, AC-VLD-013의 종목 표 기간 토글이 실제로 없음, AC-VLD-014 RED의 원인 구별 불가, 프론트 테스트 명령 경로 의심, AC-VLD-014d 관측 수단 미정 |
| 추적성 | 0.90 | 0.75~1.0 | spec.md §3.6(L238-254)에서 16개 REQ가 모두 AC에 대응하고, 모든 AC가 실재 REQ를 가리킨다. 감점: AC-VLD-002b(상장폐지 종목 제외)와 AC-VLD-014d(섹터 표와 같은 소속)의 행동이 REQ 본문에 명시되지 않았다 |

조화평균은 4 ÷ (1/0.75 + 1/0.80 + 1/0.75 + 1/0.90) = 0.796이다. Tier M 통과 기준(0.80)과 경계에 있으며, MP-7 실패만으로도 판정은 FAIL이다.

## 검증한 사실 (근거)

직접 실행하거나 읽어서 확인한 항목이다.

1. **전환 알림 결함(코드 판독)**: `my_chart/analysis/sector_advanced.py`에서 확인했다.
   - 1025행 `current_bubbles = compute_sector_bubble(db_path, period="1w")`
   - 1029행 `prev_tv_by_name: dict[str, float] = current_tv_by_name  # 단순화된 근사`
   - 1050행 `prev_tv = prev_tv_by_name.get(sector_name, cur_tv)`
   - 1053행 `avg_tv = (cur_tv + prev_tv) / 2 if prev_tv > 0 else cur_tv`
   - 1082행 `if avg_tv > 0 and cur_tv >= avg_tv * 1.5:`
   - 1111행 `if avg_tv > 0 and cur_tv <= avg_tv * 0.5:`

   `cur_tv > 0`이면 `avg_tv == cur_tv`이므로 두 조건은 항상 거짓이다. `cur_tv == 0`이면 `avg_tv > 0` 가드에서 막힌다. 따라서 spec.md:L52와 plan.md:L10의 주장은 코드상 정확하다. 실행으로 확인하는 일은 run 단계의 RED 테스트 몫이며, 이 감사에서는 실행하지 않았다.
2. **거래대금 원천 불일치**: `compute_sector_bubble`(547행)은 주봉 최신 1봉의 `close * volume`(614행)을 쓴다. `SectorBubble.trading_value`의 주석 "(Close * Volume)"(68행)도 확인했다. 함수 docstring(554-562행)에는 폐기 예정 표시와 "삭제 금지 — detect_sector_transitions가 소비"가 적혀 있다.
3. **`VolumeWon` 사실**: `my_chart/db/daily.py:150-152`의 산식은 `HLC * Volume / 1_0000_0000`이며 단위는 억원이다. `sector_metrics.py:222-225`의 `@MX:NOTE`는 종가×거래량 재계산을 금지한다. SPEC은 이를 가정 A1(L112), REQ-VLD-001("only trading-value source", L129), REQ-VLD-014(L221), AC-VLD-003의 grep 2종으로 이어받는다. AC-VLD-003의 두 번째 grep을 현재 트리에 실행하니 `1025: current_bubbles = compute_sector_bubble(...)` 1줄만 잡혔고 `def` 줄은 잡히지 않았다. 수정 전 RED, 수정 후 GREEN을 판별하는 검사로 작동한다.
4. **운영 DB 측정 재현** (`mode=ro&immutable=1`, 쓰기 없음):
   - 거래일·종목 수: `669|2024-03-04|2026-12-01|2587`
   - NULL·0·음수 행: `0|54339|0`
   - 최근 5거래일 평균 ≥ 50.0 종목 수: `387`

   spec.md §1.3과 일치한다. `Change` 열이 존재함도 `PRAGMA table_info`로 확인했다.
5. **F1 손 계산 재검산**: 모두 일치했다.
   - `avg5`·`avg60`: A2 750/60=12.5, A3 1160/60=19.3333, C1 2100/60=35
   - 섹터A 비중(분모 182): 54.9451 / 21.9780 / 16.4835 / 6.5934%
   - 섹터A 배수 152/131.8333=1.1530, A4를 잘못 포함하면 182/131.8333=1.3805(θx를 넘어 판정이 뒤집힘)
   - 섹터C 배수 100/45=2.2222, 섹터C 동반 상승 1/2=50%(경계), 섹터A 3/4=75%
   - U1 대금비 600/200=3.0
6. **계획 파일 경로**: 수정 예정 기존 파일 17개, 금지 목록 파일, 기존 회귀 테스트 3개, 조건부 파일 2개가 모두 존재한다. 신규 예정 5개(`trading_value_metrics.py`, `LiquidityFilter.tsx`, 테스트 3개)는 아직 없다(정상). 신규 프론트 테스트가 들어갈 `__tests__` 디렉터리 3곳도 이미 있다. `.venv`와 `frontend/node_modules`가 없다는 plan.md:L16의 주장도 사실이다.
7. **인용 행 번호**: `envelope.py:33-37`(MetricValueModel), `:93`(trading_value), `:153`(trading_value_window_days), `sector.py:26-41`, `stage.py:58-59`, `screen.py:26-44`, `market_service.py:160-165`, `StockTable.tsx:192-193`("섹터비중"), `quality.yaml`(`development_mode: "tdd"`, `test_coverage_target: 85`)이 모두 맞다.
8. **범위 점검**: acceptance.md §5 허용 목록 첫 줄(L206)에 `CHANGELOG.md`가 있다. 요청 조건을 충족한다.
9. **엣지 케이스 포함 여부**: NULL·0(E1·E2, AC-VLD-001a/b), 60봉 미만(E3, A4), 1종목 그룹(E5, 섹터B)이 모두 픽스처와 AC로 덮인다.
10. **사용자 결정 표시**: 기준값, 그룹 수준, 거래정지, 결측 표시, 창 겹침, Nud, 이름, 배치, 필터 기본값, SectorBubble, I10 창, 분할의 12건 모두에 `[NEEDS CLARIFICATION]`과 권장안(첫 번째 안)이 붙어 있다. spec.md도 이 값들을 "잠정치"로 명시한다(L25, L95). 다만 D2의 누락이 있다.

## 발견된 결함 (구조화 목록)

D1. MP-7 — plan.md:L183~L257 — `[NEEDS CLARIFICATION]` 표지 12건(D-1~D-12)이 열려 있다(명확화 게이트). 표지를 단 것 자체는 올바르다. — Severity: critical — Class: blocking — Required fix: 오케스트레이터가 D-1~D-12를 `AskUserQuestion`으로 해소한다(D2의 신규 D-13 포함). 그다음 manager-spec이 답을 spec.md §1.4·§1.5, 관련 REQ, acceptance.md 기대값, 허용 목록에 반영하고 표지를 제거한다. 이후 이 결함 목록 범위로 재감사한다.

D2. 결정 누락 — spec.md:L215-L225(REQ-VLD-014·015), plan.md:L153(R10) — 전환 알림 수정의 설계 결정이 §G 질문 없이 확정되어 있다. 확정된 내용은 다음과 같다. 사용자에게 보이는 알림 결과가 바뀌는 결정이다(R3).
   - (a) 기준값을 "직전 4주(k=2..5) 산술평균, 현재 주 제외"로 정의
   - (b) 주별 일평균으로 정규화
   - (c) 원천을 주봉 `Close*Volume`(원)에서 일봉 `VolumeWon`(억원)으로 교체
   - (d) 소속을 주봉 `stock_meta`에서 섹터 표 소속(레지스트리·유효 유니버스)으로 교체
   - (e) 격자 날짜 6개 미만이면 조건 4 생략

   — Severity: major — Class: blocking — Required fix: plan.md §G에 "D-13 전환 알림 거래대금 기준" 질문을 추가한다. 선택지 예: A(현 문안: 직전 4주 평균·일평균·일봉 원천·섹터 표 소속, 권장) / B(현재 주 포함 4주 평균) / C(다른 조건처럼 4주 전 한 주와 비교). (c)·(d)는 결함 수정에 필수인지 범위 확장인지 근거를 적고 같은 질문에 묶는다.

D3. 내부 불일치 — spec.md:L140(REQ-VLD-003) vs acceptance.md:L105(AC-VLD-009b) — REQ-VLD-003은 "창의 어느 거래일에 행이 없으면 그 창에 의존하는 지표는 결측"이라고 한다. 반면 AC-VLD-009b는 W(t5,5)에 행이 없는 신규 종목이 "과거 창에서 0을 기여"한다고 한다. REQ-VLD-010(L189) 본문은 이 처리를 말하지 않는다. REQ-VLD-014의 창 안 결측 행 처리도 정해지지 않았다. — Severity: major — Class: blocking — Required fix: REQ-VLD-003의 적용 범위를 "종목 단위 지표(avg5·avg60·r5·대금비)"로 한정한다. REQ-VLD-010·014에는 "그룹 합계 지표에서 행이 없는 종목·날짜는 0으로 기여한다"는 문장을 명시한다.

D4. 용어 미정의 — spec.md:L129, L189, L199, L209 / §1.4(L79-93) — "screen universe"(화면 유니버스)가 정의되지 않았다. 화면마다 실제 유니버스가 다르다.
   - 섹터 표: 레지스트리 ∩ 유효 유니버스(`sector_metrics.py:695-715` `_valid_universe`)
   - 종목 표: 레지스트리(`stage_service.py:159-165`)
   - 스크린: 일봉 DB `stock_meta`(`screen_service.py:147-160`)

   같은 섹터의 대금 비중·대장이 섹터 표와 종목 표에서 다르게 나올 수 있다. 대장 이름(섹터 표)과 ★(종목 표)이 일치해야 하는지도 정해지지 않았다. — Severity: major — Class: blocking — Required fix: §1.4에 "화면 유니버스"를 화면별로 정의한다. 섹터 표의 `tv_leader_name`과 종목 표의 `is_tv_leader`가 같은 종목을 가리켜야 하는지 결정하고, 일치해야 한다면 AC를 추가한다.

D5. 실행 불가 AC — acceptance.md:L129-L135(AC-VLD-013), L118(AC-VLD-011a), spec.md:L203(REQ-VLD-012) — 두 가지 문제가 있다.
   - 종목 표 API `/stage/overview`는 `market`만 받는다(`backend/routers/stage.py:15-17`). `period`·`as_of` 파라미터가 없으므로 "1W/1M/3M × all/kospi/kosdaq 9개 요청"은 종목 표에서는 서로 다른 요청 3개뿐이다.
   - "변경 전 스냅숏"의 캡처 방법(어떤 명령으로, 어디에 저장하고, 어느 테스트가 비교하는지)이 정해지지 않았다. 테스트 픽스처로 저장하면 허용 목록 밖 경로가 되고, `/tmp`에 두면 증거가 남지 않는다.

   — Severity: major — Class: blocking — Required fix: AC-VLD-013을 "섹터 표 9요청 + 종목 표 3요청(all/kospi/kosdaq)"으로 고친다. 스냅숏 저장 경로를 정한다(예: 범위 점검에서 제외되는 `.moai/state/verify/<session>/`, 또는 허용 목록에 추가한 커밋 대상 픽스처 경로). 비교 수단(테스트 함수 이름 또는 명령)도 명시한다.

D6. 검증 명령 경로 — acceptance.md:L161, L190, L247 / plan.md:L133 — `npm --prefix frontend run test -- --root frontend` 형식이 문제다. `npm --prefix frontend run env`로 관측하니 스크립트 작업 디렉터리가 `PWD=…/t34/frontend`였고, `frontend/frontend`는 존재하지 않는다. 따라서 `--root frontend`는 존재하지 않는 경로로 풀릴 가능성이 높다. 이는 추론이다. `node_modules`가 없어 실제로 실행해 보지는 못했다. 이전 SPEC의 증거는 `npm --prefix frontend run test`(--root 없음) 또는 저장소 루트에서 `vitest run --root frontend` 형식만 썼고, 두 형식을 합친 사례는 없다. — Severity: major — Class: blocking — Required fix: 세 곳 모두 `npm --prefix frontend run test -- <필터>`로 바꾼다(--root 제거). 사전 단계에서 이 명령의 실제 출력을 §E.2에 기록하도록 DoD에 한 줄 추가한다.

D7. 허용 목록 누락 — acceptance.md:L204-L229 / `frontend/src/presets/utils.ts:112-130` — `isEqualScreenRequest`는 `ScreenRequest` 필드를 하나씩 나열해 비교한다. 새 `avg_tv_5d_min`(plan.md:L100)을 여기에 넣지 않으면 프리셋 변경 감지(`activePresetId`)가 하한 값을 무시한다. 그러면 하한이 켜져 있어도 프리셋이 활성으로 표시된다. 반대로 고치면 허용 목록 밖 경로가 되어 범위 점검에 실패한다. — Severity: major — Class: blocking — Required fix: `frontend/src/presets/utils.ts`와 그 테스트를 허용 목록과 plan.md §B.2에 추가하고 프리셋 동등성 AC를 둔다. 또는 "하한은 프리셋 동등성에서 제외"를 D-9의 결정 항목으로 명시한다.

D8. Tier 규모 — spec.md:L15(`tier: M`), plan.md:L85, plan.md:L259(D-12 권장안 A) — 코드 17개와 테스트 6개, 합계 23개 파일은 Tier M 안내(5~15)를 넘고 Tier L 기준(>15)에 해당한다. REQ 16개와 AC 16개는 Tier M 상한과 정확히 같다. 그런데 권장안 A(단일 SPEC 유지)는 Tier를 올리지 않고 design.md·research.md도 없이 진행한다. — Severity: major — Class: blocking — Required fix: D-12 선택지 문안에 Tier 결과를 적는다. A를 고르면 Tier L로 올리고 design.md·research.md를 추가한다. B(분할)를 고르면 각 SPEC이 Tier M 범위에 들어온다. 또는 Tier M을 유지할 근거를 명시한다. 권장안을 B로 바꾸는 것도 검토한다.

D9. 재현 테스트의 원인 구별 불가 — acceptance.md:L137-L143(AC-VLD-014) — 픽스처는 순위·RS 신호 2개만 고정하므로, 수정 전에는 섹터 S가 강세 목록에 아예 없다. 그런데 `detect_sector_transitions`는 예외를 삼키고 빈 결과를 돌려준다(`sector_advanced.py:1007-1011` 랭킹 실패 시 빈 알림, 1030-1032 거래대금 실패 시 빈 dict). 그래서 픽스처가 깨져도 같은 "S 없음" 실패가 난다. RED가 결함 때문이라는 보장이 없다. — Severity: major — Class: blocking — Required fix: 거래대금 이외 신호 3개를 고정해 수정 전후 모두 S가 목록에 있게 한다. 그런 다음 "S의 signals에 '거래대금 4주 평균 대비 1.5배 이상'이 있다"를 단언한다. 수정 전 실패 메시지는 "S는 있으나 거래대금 신호 없음"이어야 한다. 약세 쪽(AC-VLD-014a)에도 같은 구조를 적용한다.

D10. 기대값 불완전 — acceptance.md:L109-L111(AC-VLD-010 U4), L60(AC-VLD-004c) — U4의 상승일·하락일 `VolumeWon` 값이 없어 수치 기대값을 계산할 수 없다. "Nud가 바뀌면 같은 비율로 축소"도 해석이 갈린다. 섹터D(구성원 1개, `avg5=0`)의 쏠림 값과 "단일 종목" 표지 기대값도 없다. REQ-VLD-006(L166)의 "유효 구성원 1개 → 100%"와 REQ-VLD-005(L159)의 `zero_denominator` 중 어느 쪽이 우선하는지 정해지지 않았다. — Severity: minor — Class: optional — Required fix: U4에 값을 준다(예: 상승일 20, 하락일 10 → 600/100=6.0). 섹터D의 쏠림이 "결측·`zero_denominator`, 경고 거짓"이라는 기대를 명시한다.

D11. 오라클 재구현 — acceptance.md:L103(AC-VLD-009) — 기대값을 "테스트 안에서 따로 계산한 값"으로 두면, 구현과 같은 오류를 공유할 수 있다. F1로 손 계산이 가능하다. W(t,5)는 A 910, B 300, C 500, D 0(합 1710)이고, W(t5,5)는 A 800, B 300, C 200, D 0(합 1300)이다. 따라서 변화는 A −8.3221%p, B −5.5330%p, C +13.8552%p, D 0이다. — Severity: minor — Class: optional — Required fix: 위 손 계산 값을 기대값으로 적는다.

D12. 관측 수단 미정 — acceptance.md:L147(AC-VLD-014d) — 거래대금 계산에 쓰인 구성원 집합은 내부 값이라 관측할 수단이 정해져 있지 않다. — Severity: minor — Class: optional — Required fix: 관측 수단을 명시한다(예: 소속 산출 함수에 대한 spy, 또는 소속 맵을 반환하는 내부 함수의 단위 테스트).

D13. 추적 공백 — acceptance.md:L39(AC-VLD-002b) — "기준일에 행이 없는 상장폐지 종목은 결과에 나타나지 않는다"는 행동이 REQ 본문에 없다. REQ-VLD-001은 "every stock in the screen universe"라고만 한다. — Severity: minor — Class: optional — Required fix: REQ-VLD-001 또는 D4의 유니버스 정의에 "t에 행이 있는 종목"이라는 조건을 넣는다.

D14. 라벨 — spec.md:L138, L223 — "Event-detected"는 GEARS 표준 명칭(Event-driven)이 아니다. 문장 패턴은 맞다. — Severity: minor — Class: optional — Required fix: "Event-driven"으로 바꾼다.

D15. D7-5 정보 — plan.md:L176 — `SPEC-VALUE-LEADERS-002`가 아직 없다. 분할 제안 속 미래 SPEC이므로 예상된 상태다. — Severity: minor — Class: optional — Required fix: D-12에서 분할이 결정될 때만 생성한다. 조치는 필요 없다.

D16. 낡게 될 주석 — `my_chart/analysis/sector_advanced.py:561-562`, plan.md:L248(D-10 A) — 수정 후에는 `compute_sector_bubble` docstring의 "삭제 금지 — `detect_sector_transitions`가 이 함수를 소비"가 사실과 달라진다. 이 파일은 허용 목록 안에 있다. — Severity: minor — Class: optional — Required fix: D-10 A안 문안에 "docstring의 소비처 문구를 갱신(삭제는 하지 않음)"을 넣는다.

D17. 사소한 묵시 결정 — spec.md:L146, L136, L156, L189 — 다음 항목은 질문 없이 확정되어 있다. 영향은 작다.
   - 대금비에서 `Change = 0`인 날을 제외(L146)
   - NULL·음수 1행이 창 전체 지표를 결측으로 만듦(L136)
   - 동률 시 종목명 오름차순(L156)
   - 주간 비중 분모에 '기타'(ETC) 섹터 포함 여부 미정(L189)

   — Severity: minor — Class: optional — Required fix: 이미 측정상 영향이 0이거나 관례인 항목은 그대로 두어도 된다. 다만 '기타' 섹터 포함 여부만은 D4 유니버스 정의에서 함께 정한다.

## 미검증 사항 (Gaps)

- 실행 검증은 하지 않았다. `.venv`와 `frontend/node_modules`가 없어 pytest·vitest·tsc·eslint를 실행할 수 없었다. 결함 재현(D9)과 명령 경로(D6)는 코드 판독과 `npm run env` 관측에 근거한 추론이다.
- 섹터 표 소속(레지스트리 ∩ 유효 유니버스)과 `stock_meta` 소속의 실제 차이는 측정하지 않았다. plan.md:L44도 같은 미검증을 스스로 밝히고 있다.
- 교차 모델 감사(codex·GLM)는 실행하지 않았다. 프로젝트 설정에 `audit_model`이 없고, 저장소 내용을 외부 백엔드로 보내지 않기 위해서다. 이 판정은 Claude 단독 감사다.
- spec.md §1.3의 DB 측정 19건 중 3건(거래일·종목 수, NULL·0·음수, 하한 이상 종목 수)만 재실행했다. 나머지는 재실행하지 않았다.

## 회귀 점검

1회차라 해당 없음.

## 권고 (manager-spec 수정 지시, 우선순위 순)

1. 오케스트레이터가 D-1~D-12와 신규 D-13(D2)을 `AskUserQuestion`으로 해소하게 하고, 답을 spec.md §1.4·§1.5·REQ·acceptance.md 기대값·허용 목록에 반영한 뒤 `[NEEDS CLARIFICATION]` 표지를 지운다(D1, D2).
2. D-12 선택지에 Tier 결과를 명시한다. 단일 SPEC이면 Tier L로 올리고 design.md·research.md를 추가하며, 분할이면 001과 002의 범위를 다시 나눈다(D8).
3. §1.4에 화면별 "화면 유니버스"를 정의하고, 대장 일치 여부를 결정한다(D4, D13, D17의 '기타' 섹터).
4. REQ-VLD-003의 적용 범위를 종목 단위 지표로 한정하고, REQ-VLD-010·014에 "행 없음 = 0 기여"를 명시한다(D3).
5. AC-VLD-013을 "섹터 표 9요청 + 종목 표 3요청"으로 고치고, 스냅숏 저장 경로와 비교 수단을 정한다(D5).
6. AC-VLD-014·014a를 "거래대금 이외 신호 3개 고정 + 거래대금 신호 문자열 단언" 구조로 바꾼다(D9).
7. 프론트 테스트 명령에서 `--root frontend`를 뺀다(acceptance.md:L161, L190, L247, plan.md:L133)(D6).
8. `frontend/src/presets/utils.ts`와 그 테스트를 허용 목록과 §B.2에 넣거나, 프리셋 제외를 D-9에서 결정한다(D7).
9. 선택 사항: D10·D11의 손 계산 기대값을 보강하고, D12의 관측 수단, D14의 라벨, D16의 docstring 갱신을 반영한다.

재감사(2회차)는 이 결함 목록 D1~D9를 범위로 하는 축소 감사로 진행한다. D10~D17은 선택 사항이라 판정에 영향을 주지 않는다.

---

# 2회차 재감사 (iter-2)

Iteration: 2/3
Verdict: FAIL
Overall Score: 0.86 (네 차원 조화평균 0.856, Tier L 통과 기준 0.85)
STOP 신호: 없음 (1회차 0.80 → 2회차 0.86, 점수가 올랐다)

> 작성자 추론 맥락(수정 요약 포함)은 M1 맥락 격리 원칙에 따라 무시했다. 입력은 `spec.md`(v0.2.0), `plan.md`, `acceptance.md`, `design.md`, `research.md`, `progress.md`와 코드·픽스처의 읽기 전용 관측뿐이다. Tier L이므로 다섯 산출물을 모두 읽었다.
> 감사일 2026-12-02, 워크트리 HEAD `3a14f75`(브랜치 `WT-value-leaders`). 이 절을 덧붙인 것 외에는 아무 파일도 고치지 않았고 커밋하지 않았다.

## 요약

1회차의 내용 결함 D2~D9는 **여덟 건 모두 해소되었다.** 개정 문안을 직접 읽고, 인용된 코드 위치와 파일 경로를 열어 대조했다. 선택 결함 D10~D17도 모두 반영되었다. 손 계산 기대값(AC-VLD-004·007·009·009b·010)은 다시 계산해 모두 맞았다.

판정은 여전히 **FAIL**이다. 원인은 두 갈래다.

- **사용자 결정 게이트(MP-7)**: plan.md §G의 `[NEEDS CLARIFICATION]` 13건(D-1~D-13)이 열려 있다. 이는 계획대로 사용자에게 넘긴 결정이며 문서 결함이 아니다. 오케스트레이터가 `AskUserQuestion`으로 해소할 차례다.
- **새 차단 결함 3건(N1~N3)**: 개정 과정에서 새로 들어온 수용 기준 문안이 실행 가능성과 내부 일관성을 깬다. 모두 acceptance.md 몇 줄을 고치면 해소되는 크기다.

**게이트를 빼고 보면 PASS인가?** 아니다. 게이트를 제외하면 나머지 must-pass 여섯 항목은 모두 통과하고, 점수 0.86도 Tier L 기준 0.85를 근소하게 넘는다. 그러나 N1~N3은 수용 기준이 적힌 대로 실행되지 않거나 서로 모순되는 결함이라 차단(blocking)으로 분류했다. 이 세 건을 고치면 PASS를 기대할 수 있다. 다음 재감사는 N1~N3과 결정 반영분으로 범위를 좁혀 진행하면 된다.

## Must-Pass 결과 (2회차)

- [PASS] **MP-1 REQ 번호 일관성**: `grep -c "^#### REQ-VLD-" spec.md` → 16. REQ-VLD-001(spec.md:L131)부터 REQ-VLD-016(L244)까지 빈 번호·중복이 없다.
- [PASS] **MP-2 GEARS 형식** (요구사항 층 `REQ-XXX`에만 적용): 16개 모두 다섯 패턴 중 하나다. 1회차 D14의 비표준 라벨은 사라졌다(`grep -c "Event-detected" spec.md` → 0). REQ-VLD-003(L143)·REQ-VLD-015(L235)는 "Event-driven" 라벨에 "When …, … shall" 문장이다. 수용 기준 층의 Given-When-Then은 정상 형식이므로 이 항목에서 감점하지 않았다.
- [PASS] **MP-3 YAML 머리말**: 필수 12필드가 spec.md:L2-L13에 있다. `version: "0.2.0"`(따옴표), `created`·`updated` ISO 날짜, `priority: P1`, `phase: "v0.6.0 target"`(생명주기 단계명 아님), `lifecycle: spec-anchored`, `tags` 쉼표 문자열이다. 선택 필드 `tier: L`(L15)로 상향되었다. 거부 별칭은 없다.
- [N/A] **MP-4 언어 중립성**: 이 저장소 전용(Python + TypeScript) 기능 SPEC이며 템플릿 대상이 아니다.
- [PASS] **MP-5 D7 교차 SPEC 조정**: 참조 SPEC 중 SECTOR-AGGREGATION-001, SECTOR-METRIC-UNIFY-001, SECTOR-UX-001은 모두 `status: completed`다(직접 grep). `SPEC-VALUE-LEADERS-002`는 아직 없다. plan.md §F 분할안 속 미래 SPEC이므로 SHOULD 수준 정보이며 차단이 아니다.
- [PASS] **MP-6 D8 플랫폼 규율**: 다섯 문서의 `syscall` 등장 수는 모두 0이다.
- [FAIL — 사용자 결정 대기] **MP-7 명확화 게이트**: `grep -n "NEEDS CLARIFICATION" plan.md research.md` → 13건, 모두 plan.md §G(L175, L183, L190, L197, L204, L209, L216, L223, L235, L241, L247, L252, L257)다. research.md·design.md·spec.md·acceptance.md에는 0건이다. 1회차 D2의 요구대로 D-13(전환 알림 기준)이 추가되었다. 각 항목에 권장안(첫 번째 안)과 근거가 붙어 있다. **문서 결함이 아니라 사용자 결정 게이트**이며, 점수와 무관하게 Implementation Kickoff Approval 전에 해소되어야 한다.

## 회귀 점검 (1회차 결함)

| 결함 | 판정 | 근거 |
| --- | --- | --- |
| D1 미해결 표지 | **사용자 결정 대기** | 표지 13건(D-1~D-13). 문서 쪽 조치는 완료, 결정만 남음 |
| D2 전환 알림 설계 결정 누락 | 해소 | plan.md:L257-L282에 D-13(A~D 네 안, 권장 A, 안별 득실·영향 범위)이 있다. REQ-VLD-014(spec.md:L229)와 acceptance.md:L7, design.md §4.3이 "A안 기준, 다른 안이면 개정"을 명시한다 |
| D3 결측 행 처리 불일치 | 해소 | §1.4 "행 결측"(spec.md:L86)이 종목 단위 지표는 결측, 그룹 합계 지표는 0 기여로 나눈다. REQ-VLD-003(L145-L148)은 종목 단위로 한정되었고, REQ-VLD-010(L197)과 REQ-VLD-014(L232)에 0 기여가 명시되었다. AC-VLD-009b(acceptance.md:L175-L178)와 일치한다 |
| D4 "화면 유니버스" 미정의 | 해소 | §1.4에 U(m)(spec.md:L87)과 스크린 유니버스(L88)를 정의했다. 정의가 코드와 맞는지 확인했다: `sector_metrics.py:807-819`의 구성원 조건(`name in snapshot`, 지수 제외, `universe is None or name in universe`, 시장 일치), `:686`의 "기타", `:824`의 AG-5. 대장 일치 요구는 REQ-VLD-005(L167)·A4-1(L119)·AC-VLD-004d(acceptance.md:L109-L116)로 추가되었다 |
| D5 실행 불가 AC-VLD-013 | 해소 (단, 새 결함 N1·N2 발생) | 요청 13개(섹터 표 9 + 종목 표 3 + 스크린 1, acceptance.md:L221-L224), 저장 경로 `.moai/state/verify/<session>/value-leaders-baseline/`(L225), 비교 테스트 이름(L230)이 정해졌다. `backend/routers/stage.py:15-17`이 `market`만 받는 것을 확인했다 |
| D6 프론트 테스트 명령 경로 | 해소 | `--root` 등장 3곳은 모두 "쓰지 말 것"이라는 설명(plan.md:L15, L115, research.md:L68)이다. 실행 명령은 모두 `npm --prefix frontend run test [-- <필터>]` 형식이다. 실제 출력 기록을 DoD(acceptance.md:L392)에 넣었다 |
| D7 허용 목록 누락 | 해소 | `frontend/src/presets/utils.ts`가 허용 목록(acceptance.md:L358), plan.md §B.2(L45), REQ-VLD-013(spec.md:L218-L221), AC-VLD-011d(acceptance.md:L205-L208)에 들어갔다. `utils.ts:112-130`의 필드 나열 비교와 `frontend/src/presets/__tests__/filter-presets.test.ts` 존재를 확인했다 |
| D8 Tier 규모 | 해소 | `tier: L`, design.md·research.md가 생겼다. 파일 수는 plan.md §B.2 기준 코드 19 + 테스트 7 + CHANGELOG 1 = 27개이며, 표를 직접 세어 일치를 확인했다. 허용 목록도 27줄이다. REQ 16·AC 16은 Tier L 상한 25/25 안이다 |
| D9 RED 원인 구별 불가 | 해소 | F2가 `_transition_rankings`와 `compute_rrg_data`를 monkeypatch해 다른 신호 3개를 고정한다(acceptance.md:L57-L62). 두 이름 모두 `sector_advanced` 모듈 수준에서 참조됨을 확인했다(1008행, 1018행; `compute_rrg_data`는 418행 정의). 안내 테스트(L241-L244)가 `compute_sector_bubble` 경로의 무예외 도달을 따로 보이고, 재현 테스트는 단언 (1) 통과·(2) 실패라는 RED 모양을 요구한다(L251-L254). 예외 삼킴과 결함을 구별한다 |
| D10 기대값 불완전 | 해소 | U4 값·기대 6.0(acceptance.md:L186, L193), AC-VLD-004c·005c, REQ-VLD-006의 우선순위(spec.md:L174) |
| D11 오라클 재구현 | 해소 | AC-VLD-009 표(acceptance.md:L167-L172)에 손 계산 값이 들어갔다. 재계산 일치(아래) |
| D12 관측 수단 미정 | 해소 (보완 권고 N4) | AC-VLD-014d가 블랙박스 관측으로 바뀌었다(L262-L267) |
| D13 추적 공백 | 해소 | REQ-VLD-001 둘째 항목(spec.md:L137), §1.4 U(m)의 "t에 일봉 행이 있는 종목" |
| D14 라벨 | 해소 | 위 MP-2 |
| D15 미래 SPEC | 정보 유지 | 조치 불필요 |
| D16 낡을 docstring | 해소 | spec.md:L292, plan.md:L34·L243. `sector_advanced.py:561-562` 문구 확인 |
| D17 사소한 묵시 결정 | 해소 | `Change = 0` 제외는 REQ-VLD-004 본문(L152), "기타" 포함은 U(m)·REQ-VLD-010(L200) |

1회차부터 그대로 남은 결함은 없다(정체 없음).

## 새로 발견한 결함

N1. 기준선 픽스처 패치 누락 — acceptance.md:L9, L220 (AC-VLD-013), L200-L203 (AC-VLD-011a) — AC-VLD-013은 패치 방식을 "`test_bubble_ranking_parity.py:44-58` 관용 + 변경 후 새로 읽는 DB 경로"로 정한다. 그런데 그 관용(`backend/tests/test_bubble_ranking_parity.py:51-58`)은 `backend.routers.stage.DAILY_DB_PATH`와 `backend.routers.screen.DAILY_DB_PATH`를 패치하지 않는다. 두 라우터는 **기준 SHA 코드에서 이미** 일봉 경로를 읽는다(`backend/routers/stage.py`의 `get_stage_overview(WEEKLY_DB_PATH, daily_db_path=DAILY_DB_PATH, …)`, `backend/routers/screen.py`의 `screen_stocks(req, DAILY_DB_PATH)`). `backend/tests/`에는 `tests/conftest.py`의 `hermetic_db_paths` 같은 자동 경로 대체가 없다(`backend/tests/conftest.py`에는 goose 네트워크 가드뿐). 따라서 문안대로 하면 기준선의 종목 표 3개와 스크린 1개가 운영 경로 `my_chart/config.py:44`의 `Output/stock_data_daily.db`를 읽는다. 이는 acceptance.md:L9의 "운영 DB는 열지 않는다"와 모순된다. 이 워크트리에는 `Output/`이 없으므로 스크린 기준선은 503 응답이 될 가능성이 높고(코드 판독 추론, 미실행), 503끼리의 비교는 회귀를 숨긴다. 다른 테스트(`tests/test_m6_gap_closure.py:39`, `tests/test_api.py:119`)는 이 두 경로를 직접 패치한다. — Severity: major — Class: blocking — Required fix: AC-VLD-013 픽스처 문단에 "기준선 저장과 비교 모두 `backend.routers.stage.DAILY_DB_PATH`, `backend.routers.screen.DAILY_DB_PATH`를 동결 픽스처 `daily.db`로 패치한다"를 명시한다. 동결 `daily.db`에 `stock_meta` 테이블이 있음을 확인했으므로 스크린 요청도 이 픽스처로 응답할 수 있다. 기준선 응답의 HTTP 상태가 200이어야 한다는 단언도 더한다.

N2. 기준선 환경 변수와 전체 회귀 게이트의 모순 — acceptance.md:L227, L234 vs L327, L400 — AC-VLD-013은 "기준선 디렉터리 환경 변수가 없으면 이 테스트는 실패해야 한다"고 한다. 그런데 품질 게이트 "파이썬 전체 회귀"(L327)와 DoD(L400)는 `.venv/bin/pytest backend/tests -q`를 환경 변수 없이 실행하면서 "새 실패 0"을 요구한다. 그 실행에는 `test_existing_fields_unchanged`가 수집되므로 두 기준을 동시에 만족할 수 없다. 또 저장 테스트와 비교 테스트가 같은 파일에 있고 "저장 디렉터리는 환경 변수로 받는다"(L227)고만 되어 있다. 변경 후 `pytest backend/tests/test_value_leaders_api.py -q`(L326, L398)를 실행하면 저장 테스트도 함께 돌아 기준선을 변경 후 응답으로 덮어쓸 수 있고, 그러면 비교가 항상 통과한다. — Severity: major — Class: blocking — Required fix: (a) 저장 테스트와 비교 테스트를 기본 수집에서 빼고 명시 선택할 때만 돌게 한다. 예: 전용 marker를 두고 `pyproject.toml`의 기존 `addopts`(`-m "not live and not slow"`) 관례처럼 기본 제외하거나, 명시 선택 시에만 동작하게 한다. 이때 "명시 선택했는데 환경 변수가 없으면 실패"를 유지한다. (b) 저장용과 비교용 환경 변수를 분리하거나, 저장 테스트가 기존 파일을 덮어쓰지 않게(파일이 있으면 실패) 한다. (c) 게이트 표 L326·L327과 DoD의 명령을 이 선택 방식에 맞춰 고친다. 새 marker를 `pyproject.toml`에 등록해야 한다면 허용 목록에 그 파일을 더해야 한다는 점도 함께 정한다.

N3. AC-VLD-012가 섹터 표에서 관측 불가 — acceptance.md:L213-L216 — 픽스처는 "한 섹터에 KOSPI 2 + KOSDAQ 2"이고, 시장 필터를 바꿔 **섹터 표**를 요청해 그 섹터의 쏠림·동반 상승·배수를 확인하라고 한다. 그러나 AG-5에 따라 구성원이 `MIN_SECTOR_MEMBERS = 5`(`sector_metrics.py:58`) 미만인 섹터는 순위 대상에서 빠진다(`:824`, `apply_min_members` 기본 `True`, `:885`). 2종목(`kospi`·`kosdaq`)이나 4종목(`all`)으로는 그 섹터가 섹터 표 행으로 나오지 않는다. 쏠림·동반 상승·배수는 섹터 표에만 있는 필드(design.md §3)이므로 AC가 적힌 대로 실행되지 않는다. spec.md:L87·L200과 design.md:L35는 AG-5 제외를 스스로 언급하고 있어, 이 AC는 문서 안에서 모순이다. — Severity: major — Class: blocking — Required fix: 픽스처를 시장별 5종목 이상(예: KOSPI 5 + KOSDAQ 5)으로 바꾸고 기대값을 다시 계산한다. 또는 AC-VLD-012를 계산 엔진 단위(`trading_value_metrics.py`의 그룹 지표 함수, U(m) 입력)와 종목 표 응답으로 나눠 관측 경로를 명시한다.

N4. AC-VLD-014d 픽스처 세부 누락 — acceptance.md:L262-L267 — 종목 x가 주봉 행(G1~G6)과 기준일 주봉 스냅숏을 갖는지 적혀 있지 않다. x에 주봉 행이 없으면 레지스트리 경로에서는 U(all)에서 빠지고, 주봉 `stock_meta` 경로에서도 `compute_sector_bubble`(`sector_advanced.py:604`의 `name not in price_data` 조건)처럼 가격 행을 요구하는 구현이면 빠진다. 그러면 두 구현 모두 S의 비율이 1.0이 되어 이 단언이 소속 원천을 구별하지 못한다. — Severity: minor — Class: optional — Required fix: "x는 s1·s2와 같이 G1~G6 주봉 행이 있고 기준일 스냅숏에 포함된다"를 픽스처에 적는다. 또 "레지스트리 소속 T 쪽 비율은 (100+300)/100 = 4.0이지만 T는 다른 신호가 없어 목록에 들지 않는다"는 관측도 함께 적으면 기대가 분명해진다.

## 차원별 점수 (2회차)

| 차원 | 점수 | 기준 구간 | 근거 |
|------|------|-----------|------|
| 명확성 | 0.85 | 0.75~1.0 | U(m)(spec.md:L87)·행 결측(L86) 정의로 1회차의 두 모호성이 사라졌다. REQ-VLD-005(L162-L167)와 REQ-VLD-014(L227-L233)는 해석이 하나다. 감점: AC-VLD-013 패치 범위(N1)와 환경 변수 역할(N2)이 두 갈래로 읽힌다 |
| 완전성 | 0.90 | 0.75~1.0 | Tier L 산출물 5개와 progress.md, HISTORY(L21-L26), 가정(L113-L123), 제외 범위(`### Out of Scope — …` H3 4개, L276-L302), 엣지 케이스 E1~E16, 품질 게이트, 허용 목록 27개(CHANGELOG.md 포함, acceptance.md:L344), DoD가 모두 있다. 감점: N2를 고칠 때 필요할 수 있는 `pyproject.toml` 경로가 허용 목록에 없다 |
| 검증 가능성 | 0.75 | 0.75 | 손 계산 기대값은 전부 재계산해 일치했고, RED 모양을 정확히 규정한다(AC-VLD-014). 감점: N1(기준선 비밀폐), N2(게이트끼리 모순), N3(관측 불가 AC) |
| 추적성 | 0.95 | 0.75~1.0 | spec.md §3.6(L253-L270)에서 REQ 16개가 모두 AC에 대응하고, AC 16개(`grep -o "^### AC-VLD-0[0-9][0-9]" acceptance.md \| sort -u` → 16)가 모두 실재 REQ를 가리킨다. 1회차의 행동-REQ 공백(D13·AC-VLD-014d)이 메워졌다. 감점: AC-VLD-013이 REQ-VLD-012 범위 밖인 스크린 요청(011a 기준선)까지 한 시나리오에 묶어 대응이 간접적이다 |

조화평균은 4 ÷ (1/0.85 + 1/0.90 + 1/0.75 + 1/0.95) = 0.856이다. Tier L 기준 0.85를 근소하게 넘지만, MP-7 게이트와 차단 결함 N1~N3 때문에 판정은 FAIL이다.

## 검증한 사실 (2회차, 직접 실행·판독)

1. **개수 일관성**: REQ 16(`grep -c "^#### REQ-VLD-" spec.md`), AC 16(위 grep), 허용 목록 27줄(awk로 L342-L371 사이 `- \`` 줄 계수), plan.md §B.2 표 27행(코드 19 = 신규 2 + 수정 17, 테스트 7 = 신규 6 + 수정 1, CHANGELOG 1)을 직접 셌다. 서로 일치하고, plan.md:L60의 서술과도 맞는다. Tier L(파일 15개 초과)과 frontmatter `tier: L`이 맞는다.
2. **손 계산 재검산** (`python3`): AC-VLD-009 변화 A −8.3221 / B −5.5331 / C +13.8552. AC-VLD-009b A −15.1099 / B −7.7708 / C +22.8807. 섹터A 배수 152/131.8333 = 1.1530, 오답 값 1092/791 = 1.3805. 모두 문서와 일치한다(1회차 보고서의 B −5.5330은 반올림이 아니라 절사로 적은 값이었고, 문서의 −5.5331이 맞다).
3. **코드 대조**: `detect_sector_transitions`(969-1129행)의 결함 줄 1029·1050·1053·1082·1111, 예외 삼킴 1007-1011·1017-1021·1030-1032가 문서 인용과 같다. 이 모듈에는 `logging` import가 없다(import 목록 7-17행). `_transition_rankings`(923-966행)가 `_valid_universe`를 함수 안에서 import하므로 F2의 `sector_metrics._valid_universe` 고정이 호출 시점에 먹는다. `compute_sector_bubble`(547-629행)은 주봉 `close * volume`(614행)을 쓴다.
4. **경로 존재**: AC-VLD-013b의 기존 테스트 3개, `sector_ranking_service.py`, `types/market.ts`·`types/stage.ts`, `stockTableColumns.ts`, `filter-presets.test.ts`가 존재한다. 동결 `daily.db`에는 `stock_meta`·`stock_prices` 테이블이 있다(`sqlite3 … mode=ro`).
5. **AG-5 상수**: `MIN_SECTOR_MEMBERS = 5`(`sector_metrics.py:58`), 적용 지점 824행, 기본값 `apply_min_members=True`(885행).
6. **테스트 밀폐 범위**: `tests/conftest.py:71-110`의 `hermetic_db_paths`는 `tests/`에만 적용된다. 저장소 루트 `conftest.py`는 없고, `backend/tests/conftest.py`에는 DB 경로 대체가 없다.

## 미검증 사항 (Gaps)

- pytest·vitest·tsc·eslint는 실행하지 않았다. `.venv`와 `frontend/node_modules`가 여전히 없다. N1의 "스크린 기준선이 503이 될 가능성"은 코드 판독에 근거한 추론이다.
- 레지스트리 기준 실제 U(m)과 `stock_meta` 소속의 차이, 레지스트리 기준 쏠림 분포는 측정하지 않았다(research.md §3이 같은 미검증을 밝히고 있다).
- 교차 모델 감사(codex·GLM)는 하지 않았다. `.moai/config/` 아래에 `audit_model` 설정이 없다(grep 0건). 이 판정은 Claude 단독 감사다.
- research.md §2의 DB 측정 20건은 이번 회차에 다시 실행하지 않았다(1회차에 3건 재현).

## 권고 (우선순위 순)

1. 오케스트레이터가 D-1~D-13을 `AskUserQuestion`으로 해소한다. 답에 따라 manager-spec이 spec.md §1.4·§1.5·§3, acceptance.md 기대값, 허용 목록을 고치고 표지를 지운다. D-12가 B(분할)로 정해지면 Tier·허용 목록·AC 수를 다시 맞춘다(MP-7).
2. AC-VLD-013 픽스처 문단에 종목 표·스크린 라우터의 `DAILY_DB_PATH` 패치와 200 상태 단언을 추가한다(N1).
3. 기준선 저장·비교 테스트를 기본 수집에서 분리하고, 덮어쓰기를 막고, 게이트·DoD 명령을 맞춘다(N2).
4. AC-VLD-012 픽스처를 시장별 5종목 이상으로 바꾸거나 관측 경로를 계산 엔진과 종목 표로 나눈다(N3).
5. 선택: AC-VLD-014d에 x의 주봉 행을 명시한다(N4).

3회차 재감사는 N1~N3의 해소와, 사용자 결정이 반영된 부분(바뀐 기준값에 따른 기대값, D-13이 A가 아닐 때의 REQ-VLD-014·015와 AC-VLD-014·015 개정, D-12 결과)만 범위로 하면 된다. 3회차가 상한이므로, 결정 반영과 N1~N3 수정을 한 번에 묶어 보내는 편이 좋다.

---

# 3회차 재감사 (iter-3)

Iteration: 3/3
Verdict: PASS
Overall Score: 0.92 (네 차원 조화평균 0.924, Tier L 통과 기준 0.85)
STOP 신호: 없음 (0.80 → 0.86 → 0.92, 점수가 계속 올랐다)

> 작성자 추론 맥락(오케스트레이터의 수정 요약 포함)은 M1 맥락 격리 원칙에 따라 무시했다. 입력은 `spec.md`(v0.3.0), `plan.md`, `acceptance.md`, `design.md`, `research.md`, `progress.md`, 그리고 코드의 읽기 전용 관측뿐이다. Tier L이므로 다섯 산출물을 모두 읽었다.
> 감사일 2026-12-02, 워크트리 HEAD `ce1c46f`(브랜치 `WT-value-leaders`). 0.2.1 문안은 이 커밋에 들어 있고, 0.3.0 변경은 미커밋 작업 트리 상태다(`git diff HEAD`로 변경분을 직접 읽었다). 이 절을 덧붙인 것 외에는 아무 파일도 고치지 않았고 커밋하지 않았다.

## 요약

판정은 **PASS**다. 2회차의 차단 결함 N1~N3과 선택 결함 N4가 모두 해소되었고, 1회차부터 남아 있던 명확화 게이트(MP-7)도 사용자 결정 13건이 반영되어 닫혔다. 결정이 여섯 문서에 일관되게 들어갔는지, 조건부 문안이 남았는지, 기대값 계산이 맞는지, 인용된 코드 위치가 실재하는지를 모두 직접 확인했다.

새로 찾은 결함은 선택(optional) 4건뿐이다. 판정을 바꾸지 않으며, run 단계 전에 고쳐도 되고 그대로 진행해도 된다. 3회차가 상한이지만 PASS이므로 상한 도달에 따른 사용자 에스컬레이션은 필요 없다.

## Must-Pass 결과 (3회차)

- [PASS] **MP-1 REQ 번호 일관성**: `grep -c "^#### REQ-VLD-" spec.md` → 16, 중복 검사(`sort | uniq -d`) 출력 0줄. REQ-VLD-001(spec.md:L133)부터 REQ-VLD-016(L246)까지 빈 번호가 없다.
- [PASS] **MP-2 GEARS 형식** (요구사항 층 `REQ-XXX`에만 적용): 0.3.0에서 바뀐 REQ는 REQ-VLD-013·014·016의 보조 항목과 REQ-VLD-016 본문의 괄호 보충뿐이다. REQ-VLD-016(L248)은 여전히 "The … response … shall expose …, and the frontend shall display …" 형태의 Ubiquitous 문장이다. 나머지 REQ 문장은 2회차와 같다. 수용 기준 층의 Given-When-Then은 정상 형식이므로 감점하지 않았다.
- [PASS] **MP-3 YAML 머리말**: spec.md:L2-L13에 필수 12필드가 있다. `version: "0.3.0"`(따옴표), `created`·`updated` 2026-12-02, `priority: P1`, `phase: "v0.6.0 target"`(생명주기 단계명 아님), `lifecycle: spec-anchored`, `tags` 쉼표 문자열. 거부 별칭은 없다. 선택 필드 `tier: L`(L15).
- [N/A] **MP-4 언어 중립성**: 이 저장소 전용(Python + TypeScript) 기능 SPEC이며 템플릿 대상이 아니다.
- [PASS] **MP-5 D7 교차 SPEC 조정**: 다섯 문서에서 뽑은 SPEC ID는 SECTOR-AGGREGATION-001, SECTOR-METRIC-UNIFY-001, SECTOR-UX-001(모두 `status: completed`)과 자기 자신(`draft`)뿐이다. 2회차의 미래 SPEC `SPEC-VALUE-LEADERS-002` 언급은 D-12 확정(단일 SPEC)으로 사라졌다. BLOCKING 없음.
- [PASS] **MP-6 D8 플랫폼 규율**: 다섯 문서의 `syscall` 등장 수 0/0/0/0/0.
- [PASS] **MP-7 명확화 게이트**: `grep -rn '\[NEEDS CLARIFICATION' plan.md research.md` → 0건. 같은 검사를 spec.md·acceptance.md·design.md·progress.md에도 돌려 0건이다. progress.md §E.1은 `open_decisions: []`, `resolved_decisions.ids` D-1~D-13(L14-L20)이다.

## 회귀 점검 (이전 회차 결함)

| 결함 | 판정 | 근거 |
| --- | --- | --- |
| D1 미해결 결정 표지 (1회차) | 해소 | 위 MP-7. plan.md §G(L165-L253)가 "확정된 결정"으로 바뀌었고, 13건 모두 결정일·출처·반영 위치를 가진다 |
| N1 기준선 픽스처 패치 누락 | 해소 | acceptance.md:L258-L272 경로 고정 표에 `backend.routers.stage.DAILY_DB_PATH`·`backend.routers.screen.DAILY_DB_PATH`·`sector_advanced.DEFAULT_DB_DAILY`가 들어갔다. 인용 행을 코드와 대조했다: `sectors.py:13`(import), `:63`(호출), `stage.py:7`, `:25`, `screen.py:9`, `:27`, `sector_advanced.py:166`(`daily_fallback = f"{DEFAULT_DB_DAILY}.db"`). HTTP 200 단언(L277)과 `sqlite3.connect` 감싸기 단언(L272)도 있다. `my_chart`·`backend`에 `from sqlite3 import` 형태가 없다는 주장은 grep 0줄로 확인했다. `my_chart.config.OUTPUT_DIR`(config.py:36)와 `stock_data_` 접두(config.py:43-44)도 실재한다 |
| N2 환경 변수와 전체 회귀 게이트의 모순 | 해소 | 캡처는 별도 스크립트로 분리되었다(acceptance.md:L278-L284, plan.md:L54). 덮어쓰기 거부(L282). 비교 테스트는 `VLD_BASELINE_DIR` 미설정 시 `pytest.skip`, 설정했는데 파일이 없으면 실패(L291-L292). 게이트 표(L392-L394)와 DoD(L466)의 명시 실행은 "건너뛴 수 0, 통과 수 1 이상"을 요구한다. 건너뛰기 방식이라 새 marker와 `pyproject.toml` 변경이 필요 없으므로 허용 목록 문제도 생기지 않는다 |
| N3 AC-VLD-012가 섹터 표에서 관측 불가 | 해소 | F3가 섹터마다 KOSPI 5 + KOSDAQ 5다(acceptance.md:L215-L216). `MIN_SECTOR_MEMBERS = 5`(`sector_metrics.py:58`)이고 제외 조건이 `len(members) < MIN_SECTOR_MEMBERS`(`:824`)이므로 5종목 섹터는 남는다. 기대값 표(L232-L242)는 아래 "검증한 사실" 2에서 전부 재계산해 일치했다 |
| N4 AC-VLD-014d 픽스처 세부 누락 | 해소 | acceptance.md:L321-L328에 x의 G1~G6 주봉 행·기준일 스냅숏 포함, T 쪽 비율 4.0과 3신호 미달 관측이 들어갔다. `sector_advanced.py:604`의 `if name not in price_data` 조건도 확인했다 |

세 회차에 걸쳐 그대로 남은 결함은 없다(정체 없음).

## 결정 반영의 일관성 (D-1~D-13)

조건부·선택지 의존 문안이 남았는지 다섯 문서와 progress.md를 `권장|잠정|조건부|다른 안이면|A안이면|D안|결정 대기|확정되면|확정 후|결정되면|선택지|미정|TBD|TODO`로 검색했다. 걸린 줄은 HISTORY 표의 과거 판 기록(spec.md:L25-L28), 카드 원문 인용(spec.md:L36), progress.md의 이력 서술(L34)뿐이다. 모두 과거 사실의 기록이라 정상이다. 규범 문안에는 조건부 표현이 남아 있지 않다.

결정별로 반영 위치를 대조했다.

- **D-1·D-6 기준값**: spec.md §1.5(L100-L111)가 "확정값" 열로 바뀌었다. acceptance.md 기대값(L230 "L = 50, θb = 50%, θx = 1.3")과 일치한다.
- **D-2 그룹 수준**: spec.md §1.4 "그룹"(L94), 가정 A4(L120), §4(L305)가 모두 "하위 업종은 후속 SPEC"이다. acceptance.md §5의 조건부 허용 경로가 금지 경로(L447)로 옮겨졌다. plan.md §B.2에 하위 업종 파일이 없다(L65).
- **D-7 이름**: spec.md §1.4(L95), REQ-VLD-016(L251), design.md §3(L54), acceptance.md AC-VLD-016a(L362)가 모두 "거래대금비중"·`tv_share_in_group`이다.
- **D-8 화면 배치**: plan.md:L215-L218, design.md §3.1(L56-L66), acceptance.md AC-VLD-016 (3)(L353-L356), plan.md §B.2 프론트 파일(L46-L50)이 같은 열 3 + 열 3 + 입력 1을 가리킨다.
- **D-9 필터 기본값**: spec.md REQ-VLD-013 보조 항목(L222), acceptance.md AC-VLD-016 (8)(L361).
- **D-11 창과 라벨**: spec.md 가정 A6(L123), REQ-VLD-016(L252), acceptance.md AC-VLD-016 (7)(L360).
- **D-12 분할**: spec.md `tier: L`, plan.md §F(L156-L163).
- **D-13 전환 알림 기준**: spec.md REQ-VLD-014(L229-L235), design.md §4.1-§4.2, acceptance.md 머리말(L7)과 AC-VLD-014·015. design.md §4.3(L91-L99)은 B·C·D안을 "기각안"으로 표시하고 "run 단계에서 구현하지 않는다"고 적었다. AC-VLD-003의 D안 예외 문장은 삭제되었다(acceptance.md:L94).

## 수량과 Tier

- REQ 16, AC 16(`grep -o "^### AC-VLD-0[0-9][0-9]" acceptance.md | sort -u | wc -l` → 16). spec.md §3.6(L256-L273)에서 REQ 16개가 모두 AC에 대응하고, 모든 AC가 실재 REQ를 가리킨다.
- 허용 목록 28줄(acceptance.md §5, awk로 계수)이고 첫 줄이 `CHANGELOG.md`(L411)다. plan.md §B.2 표 28행(awk로 계수)과 경로가 하나씩 일치한다. 서술(plan.md:L61 "코드 19 + 테스트 7 + 캡처 스크립트 1 + sync 문서 1 = 28")과도 맞는다.
- 파일 28개는 Tier L 안내(15개 초과)에 해당하고, REQ·AC 16개는 Tier L 상한 25 안이다. 산출물 5개가 모두 있다.

## 새로 발견한 결함 (모두 선택 사항)

O1. REQ와 확정 배치의 표시 범위 차이 — spec.md:L248(REQ-VLD-016) vs plan.md:L215-L218(D-8), design.md:L42-L43 — REQ-VLD-016은 REQ-VLD-001~013의 "모든" 지표를 프런트가 표시한다고 쓴다(display each present value). 그런데 확정된 D-8 배치에는 `avg_tv_60d`와 `tv_rank_in_group`을 보여 줄 자리가 없다. AC-VLD-016은 D-8의 열·입력만 검사하므로 검증 자체는 한 가지로 정해지지만, sync 감사에서 REQ 문면을 근거로 "60일 평균이 화면에 없다"는 논쟁이 생길 수 있다. 합리적인 구현자는 괄호 안의 배치를 따를 것이므로 명확성 0.75 구간의 경미한 모호성으로 본다. — Severity: minor — Class: optional — Required fix: REQ-VLD-016의 프런트 절을 "the frontend shall display, in the locations fixed by plan.md D-8, each metric assigned a location there"처럼 D-8에 자리가 있는 지표로 한정한다. 또는 `avg_tv_60d`를 "5일대금(억)" 칸 툴팁에 넣는다고 D-8 반영 문안에 적는다.

O2. 레지스트리 경로 패치가 한 곳만 덮음 — acceptance.md:L268(AC-VLD-013 경로 고정 표), `my_chart/analysis/sector_metrics.py:38`, `:709`, `:790` — 표는 `my_chart.registry.SECTORMAP_PATH`만 패치한다. 그러나 `_valid_universe`는 `registry_path`가 `None`일 때 `sector_metrics` 모듈이 import 시점에 복사한 자기 `SECTORMAP_PATH`를 쓴다(`:709`). 섹터 표 경로는 `registry_path`를 넘기지 않으므로(`:790`, 기본값 `None`) 동결 `daily.db`가 존재하는 한 유효 유니버스는 워크트리의 `Input/sectormap-original.xlsx`를 읽는다. 이 판단은 코드 판독에 근거한 추론이며 실행해 보지는 않았다. 이 파일은 git 추적 대상(마지막 변경 `43022e1`, 2026-11-19)이고 운영 DB가 아니므로 "운영 DB를 열지 않는다"는 약속은 깨지지 않는다. 또 캡처와 비교가 같은 트리에서 돌면 결과는 같다. 다만 캡처와 비교 사이에 main을 병합해 이 xlsx가 바뀌면 비교가 거짓 실패하고, `sqlite3.connect` 감싸기로는 이 읽기를 잡지 못한다. 기존 관용(`test_bubble_ranking_parity.py:51-58`)도 같은 상태라 새로 생긴 위험은 아니다. — Severity: minor — Class: optional — Required fix: 경로 고정 표에 `my_chart.analysis.sector_metrics.SECTORMAP_PATH` → 픽스처 `registry.xlsx`를 추가하고, 캡처 스크립트와 비교 테스트를 함께 고친다. 또는 "캡처와 비교 사이에 `Input/sectormap-original.xlsx`가 바뀌지 않았음을 `git diff --quiet <기준 SHA> -- Input/sectormap-original.xlsx`로 확인한다"를 DoD에 한 줄 더한다.

O3. 화면 결정 일부가 AC에 없음 — plan.md:L216(D-8), acceptance.md:L353-L361(AC-VLD-016) — D-8은 "그룹액션" 툴팁에 동반 상승 %와 배수 ×를, "쏠림" 칸에 θc 이상일 때 ⚠를 넣기로 확정했다. AC-VLD-016은 머리글·"—" 툴팁·★·단위만 검사하고 이 두 표시는 검사하지 않는다. — Severity: minor — Class: optional — Required fix: AC-VLD-016에 "(9) 그룹액션 칸의 `title`에 동반 상승 %와 배수 ×가 있다", "(10) `tv_concentrated`가 참인 섹터의 쏠림 칸에 ⚠가 있다"를 더한다.

O4. 인용 행 번호의 작은 어긋남 — acceptance.md:L328, spec.md:L89, research.md:L47-L49 — 동작에는 영향이 없다.
   - AC-VLD-014d가 3신호 규칙으로 인용한 `sector_advanced.py:1089`는 주석 줄이고, 조건문은 1090행(`if len(strength_signals) >= 3:`)이다.
   - spec.md §1.4가 구성원 조건으로 인용한 `sector_metrics.py:806-816`의 실제 위치는 807-818행(조건은 815-818행)이다.
   - research.md §1.4의 `all_members` 추가 "817행"은 실제 820행이다.

   — Severity: minor — Class: optional — Required fix: 다음 개정 때 행 번호를 고친다. 함수 이름이 함께 적혀 있어 run 단계의 추적에는 지장이 없다.

## 차원별 점수 (3회차)

| 차원 | 점수 | 기준 구간 | 근거 |
|------|------|-----------|------|
| 명확성 | 0.90 | 0.75~1.0 | 확정값(spec.md §1.5 L100-L111)과 확정 배치(design.md §3.1)로 조건부 해석이 사라졌다. REQ-VLD-014(L229)는 단일 기준안만 서술한다. 감점: O1(REQ-VLD-016의 표시 범위 문면) |
| 완전성 | 0.95 | 0.75~1.0 | Tier L 산출물 5개와 progress.md, HISTORY 0.3.0 행(L28), 가정, 제외 범위(`### Out of Scope — …` H3 4개, L279-L305), 엣지 케이스 E1~E16, 품질 게이트, 허용 목록 28개(CHANGELOG 포함), 금지 경로, DoD가 모두 있다. 감점: O2(경로 고정 표의 레지스트리 한 곳 누락) |
| 검증 가능성 | 0.90 | 0.75~1.0 | 2회차의 N1~N3이 모두 해소되어 AC가 적힌 대로 실행 가능하다. 손 계산 기대값(F1·F3)을 전부 재계산해 일치했다. RED 모양(AC-VLD-014)과 건너뛰기 규칙(AC-VLD-013)이 이분 판정 가능하다. 감점: O3(확정 표시 2개 미검사), O2(비교의 비밀폐 입력 1개) |
| 추적성 | 0.95 | 0.75~1.0 | REQ 16 ↔ AC 16 양방향 대응(spec.md §3.6). 결정 13건마다 "반영" 위치가 적혀 있고 실제 문안과 일치한다. 감점: AC-VLD-013이 REQ-VLD-013 쪽 스크린 기준선(AC-VLD-011a)까지 한 실행에 묶어 대응이 간접적인 점(2회차와 같음, 의도된 묶음) |

조화평균은 4 ÷ (1/0.90 + 1/0.95 + 1/0.90 + 1/0.95) = 0.924다. Tier L 기준 0.85를 넘고 must-pass 일곱 항목이 모두 통과(또는 N/A)이며 차단 결함이 없으므로 판정은 PASS다.

## 검증한 사실 (3회차, 직접 실행·판독)

1. **결정 반영 범위**: `git diff HEAD -- spec.md acceptance.md research.md`로 0.3.0 변경분만 따로 읽었다. HISTORY 0.3.0 행이 주장하는 변경 목록(§1.4, §1.5, A4, REQ-VLD-013·014·016, §4, AC-VLD-003·016·016a, §5, DoD)과 실제 diff가 일치한다. REQ 문장 자체의 변경은 REQ-VLD-016 본문의 괄호 보충 하나뿐이다.
2. **F3 기대값 재계산** (`python3`): `kospi` 분모 200, 1위 50.0000%, 대장 pa1, 동반 상승 0.4, 배수 1.0000, 액션 거짓. `kosdaq` 분모 100, 1위 40.0000%, 대장 없음, 동반 상승 0.6, 배수 1.8462, 액션 참. `all` 분모 300, 1위 33.3333%, 대장 pa1, 동반 상승 0.5, 배수 1.1803, 액션 거짓. P·KOSDAQ `avg60` 합 54.1667. 비중 변화 0.0000 / +16.6667 / +4.4444. 모두 acceptance.md:L232-L250과 일치한다.
3. **F1 기대값 재확인**: 섹터A 배수 1.1530과 오답 1.3805, AC-VLD-009의 −8.3221 / −5.5331 / +13.8552, AC-VLD-009b의 −15.1099 / −7.7708 / +22.8807이 문서와 일치한다.
4. **코드 대조**: `detect_sector_transitions(db_path, daily_db_path=None)`(969행), 거래대금 블록 1024-1032행, 결함 줄 1029·1050·1053·1082·1111행, 예외 삼킴 1007-1011·1017-1021·1030-1032행, `grid.dates[-5:]`(998행), `logging` import 없음(grep 0줄), docstring "삭제 금지" 문구 561-562행이 모두 문서 인용과 같다. `my_chart.registry`의 `_load_sectormap`(79행)·`_df_sector`(23행)·`_df_stock`(22행)·`get_sector_registry`(122행, `_df_sector` 캐시 경유)가 실재하므로 F2·F3의 레지스트리 고정 방식이 종목 표 경로에도 먹는다. 기존 픽스처 관용 `tests/test_sector_history_rank_alignment.py:114-119`도 문서 인용과 같다.
5. **API·프런트 경로**: `POST /screen`(screen.py:16), `GET /stage/overview`(stage.py:14, `market`만 받음). `FilterBar`는 `AppContent.tsx`에서 `chart-grid` 탭 영역에 있다(L11, L78-L79). `DEFAULT_SCREEN_REQUEST`(filter.ts:74-87)와 `isEqualScreenRequest`(utils.ts:112-130)의 필드 나열 구조가 문서 설명과 같다. 새 테스트가 들어갈 `__tests__` 디렉터리 3곳과 `filter-presets.test.ts`가 있다. `LiquidityFilter.tsx`와 캡처 스크립트는 아직 없다(신규 예정, 정상).
6. **pytest 설정**: `pyproject.toml`의 `testpaths = ["tests"]`(L57), `addopts = '-m "not live and not slow"'`(L60). N2 해소안(건너뛰기)은 이 설정을 바꿀 필요가 없다.

## 미검증 사항 (Gaps)

- pytest·vitest·tsc·eslint는 실행하지 않았다. `.venv`와 `frontend/node_modules`가 여전히 없다. O2의 "유효 유니버스가 `Input/sectormap-original.xlsx`를 읽는다"는 코드 판독에 근거한 추론이다.
- 레지스트리 기준 실제 U(m)과 쏠림 분포는 측정하지 않았다(research.md §3이 같은 미검증을 밝히고 있다).
- 교차 모델 감사(codex·GLM)는 하지 않았다. `.moai/config/` 아래에 `audit_model` 설정이 없다(grep 0건). 이 판정은 Claude 단독 감사다.
- research.md §2의 운영 DB 측정 20건은 이번 회차에 다시 실행하지 않았다(1회차에 3건 재현).

## 잔여 위험

- 결함 수정(REQ-VLD-014)은 시장 개요의 전환 알림 개수를 실제로 바꾼다(plan.md R3). 이는 의도된 변화지만, 수동 화면 확인(acceptance.md DoD L475-L479)은 병합 뒤에만 가능하다.
- θb 50%는 강세장에서 포화된다(plan.md R4, 12-01 기준 57%). 확정된 사용자 결정이므로 결함이 아니라 운영 관찰 대상이다.

## 권고

PASS이므로 Implementation Kickoff Approval로 넘어갈 수 있다. 선택 결함 O1~O4는 판정에 영향을 주지 않는다. 고친다면 우선순위는 다음과 같다.

1. O2: 경로 고정 표에 `my_chart.analysis.sector_metrics.SECTORMAP_PATH`를 더한다. run 단계 첫 파일인 캡처 스크립트가 이 표를 따르므로, 캡처 전에 고쳐야 효과가 있다.
2. O1: REQ-VLD-016의 프런트 표시 범위를 D-8에 자리가 있는 지표로 한정한다.
3. O3: AC-VLD-016에 그룹액션 툴팁과 쏠림 ⚠ 단언을 더한다.
4. O4: 다음 개정 때 행 번호를 고친다.

O1~O3를 반영하면 spec.md·acceptance.md가 바뀌어 plan-audit 캐시 해시가 달라진다. 그 경우 이번 판정은 0.3.0 문안에 대한 것임을 progress.md에 적고, 변경분만 범위로 하는 확인을 거치는 편이 안전하다.
