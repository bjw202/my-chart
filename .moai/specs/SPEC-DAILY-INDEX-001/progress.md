# SPEC-DAILY-INDEX-001 — 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

- **작성 시각**: 2026-12-02
- **원본**: 카드 t35(S3), 배경 보고서 `swing-scan-feedback-2026-12-01.md`(S3 결정 항목)
- **Tier**: L. 근거는 REQ 22건(Tier M 상한 16 초과)과 마일스톤 4개이며, 변경 파일 13개는 Tier L 지침(15개 초과)에 못 미치므로 파일 수는 근거가 아니다. 산출물 spec.md / plan.md / acceptance.md / design.md / research.md / progress.md (design.md는 1회차 감사 D6 반영으로 추가)
- **SPEC ID 정규식 자체 검사**: 실행 완료 — `PASS`
  ```
  ID="SPEC-DAILY-INDEX-001"
  [[ "$ID" =~ ^SPEC(-[A-Z][A-Z0-9]*)+-[0-9]{3}$ ]] && echo "ID_REGEX: PASS" || echo "ID_REGEX: FAIL"
  → ID_REGEX: PASS   (개정 2회차에도 재실행, 같은 출력)
  ```
- **ID 충돌 검사**: `ls .moai/specs | grep -c "^SPEC-DAILY-INDEX-001$"` → `0`(생성 전)
- **REQ 22건 / AC 22건** (Tier L 상한 각 25 이내)
- **미결정 3건 + 선택 1건**(Q1 코스닥 RS 기준, Q2 분산일·팔로스루 기준값, Q3 표시 화면, 선택 Q4 REQ-DIX-017·018 소비자 없음): plan.md §B. spec.md·acceptance.md는 권고 기본값으로 유효. `[NEEDS CLARIFICATION]` 표지는 plan.md 4곳(Q1~Q3 필수, Q4 선택)과 research.md 포인터 1곳이며 사용자 결정 항목이라 개정에서 지우지 않았다. spec.md·acceptance.md·design.md에는 표지가 없다
- **작업자 권고**: 저장은 별도 `index_prices` 테이블(b), Q1=B(새 열 추가), Q2=기본값 표(조정 중 판정 최소 낙폭 5% 행 추가), Q3=MarketPhaseCard
- plan_complete_at: 2026-12-02
- plan_status: audit-ready (개정 3회차 = spec.md 0.3.0, 3회차 확인 감사 대기. D15 사용자 결정 Q1~Q3 미해결)

### 반복 기록 (plan-auditor 1회차 → manager-spec 개정)

1회차: 점수 0.75 / FAIL(Tier L 기준 0.85, MP-2 위반). 보고서 `.moai/reports/plan-audit/SPEC-DAILY-INDEX-001-review-1.md`. 개정 버전 spec.md 0.1.0 → 0.2.0.

| 결함 | 처리 | 위치 |
| --- | --- | --- |
| D1 정의문 REQ | REQ-DIX-008·016·017·018을 `shall` 의무문(…해야 한다)으로 재작성. 공통 용어는 §3.0으로 분리 | spec.md §3.0, §3.2 REQ-DIX-008, §3.3 REQ-DIX-016~018 |
| D2 응답 vs 제외 범위 | REQ-DIX-014에 응답 필드(`regime`, `kospi`/`kosdaq` 항목, `correction` 포함)를 이름으로 확정. 종목별 REQ-017·018은 함수 계약으로만 두고 응답에서 제외(§2.4), 제외 범위 문구 정리. AC-DIX-013에 조정 구간 필드와 `kosdaq` 단언 추가 | spec.md §2.4, REQ-DIX-014, §6; acceptance.md AC-DIX-013 |
| D3 소속 시장 지수 | §3.0에 "소속 시장 지수" 정의, REQ-017·018이 KOSPI·KOSDAQ 종목에 각자의 지수 구간을 쓰도록 명시. AC-DIX-016·017에 KOSDAQ 종목·시장 구분 없는 종목 사례 추가 | spec.md §3.0, REQ-DIX-017·018; acceptance.md AC-DIX-016·017 |
| D4 조정 중 판정 | REQ-DIX-016에 판정식(고점일≠기준일이고 낙폭 ≤ −5%, 5%는 변경 가능 상수)과 고점일=기준일 처리를 정의. AC-DIX-015에 6개 사례(경계 포함, 임계값 변경, 동률, 252 창) | spec.md REQ-DIX-016, §2.3; acceptance.md AC-DIX-015; plan.md Q2 표 |
| D5 밀폐 | API 시험을 `tests/test_market_regime_api.py`로 이동, 라우터 경로 패치 방식과 `tmp_path` 가드 단언 명시, 공통 규칙 정정 | acceptance.md 공통 규칙, AC-DIX-013; plan.md §D |
| D6 design.md | design.md 신규(데이터 모델, 모듈 경계, 흐름, 오류 처리, 지연 추정). Tier L 근거를 REQ 예산으로 정정 | design.md; spec.md §4; plan.md §D 제목 |
| D7 프론트 회귀 | AC-DIX-022에 `frontend/node_modules/.bin/vitest run --root frontend src/components/MarketOverview`와 `npm --prefix frontend run typecheck`를 고정, AC-DIX-014 명령도 고정(이연 제거) | acceptance.md AC-DIX-014, AC-DIX-022 |
| D8 AC-022 모순 | `tests/test_rs_line.py`를 수정하지 않는 것으로 정리(새 시험은 `tests/test_index_prices.py`). 허용 변경은 `tests/test_daily.py` 열 수 단언 한 줄뿐이며 명령으로 확인. 심볼 구분 가짜 요구를 명시하고 plan.md §E 열린 질문을 닫음 | acceptance.md 공통 규칙, AC-DIX-019, AC-DIX-022; plan.md §D, §E |
| D9 `kosdaq` | AC-DIX-013 필드 목록에 기존 6개 필드 전부(`kosdaq` 포함) | acceptance.md AC-DIX-013 |
| D10 변이 산술 | 손으로 다시 계산: 정답 3, 거래량 조건 누락 4, 하락률 기준 누락 4, 둘 다 누락 5. 날짜 목록 단언으로 구분 | acceptance.md AC-DIX-007 |
| D11 인용 | `universe.py:131`을 오염 표에서 제외(`:126` 주봉 DB 연결), 호출부 `market_service.py:165`로 정정 | research.md §3; plan.md §H |
| D12 정확한 개수 | AC-DIX-011 건너뛴 거래일 수를 A·B 각각 정확히 1로 | acceptance.md AC-DIX-011 |
| D13 REQ 참조·번호 | AC-DIX-021·022 제목에 REQ·`spec.md §5` 참조 추가, Q1=A일 때 번호가 당겨짐을 spec.md §4와 plan.md §D에 명시. 추적표 추가 | acceptance.md AC-DIX-021·022, 추적표; spec.md §4; plan.md §D |
| D14 요청 지연 | 요청 경로에서 종목 단위 계산을 제거(§2.4)하고 지연 추정(미측정)을 design.md §5와 plan.md §E에 기록 | spec.md §2.4; design.md §5; plan.md §E |

**1회차 개정 중 새로 발견한 문제(감사 목록에 없던 것)**: REQ-DIX-018 원문은 KOSPI·KOSDAQ 지수를 도달 순서의 개체에 넣었으나, 지수의 고점은 최근 252거래일 종가 최고이므로 저점 이후 지수 종가가 그 값을 넘는 날이 정의상 없다(넘으면 그 날이 새 고점이 되어 조정 구간이 끝난다). 따라서 지수의 도달일은 항상 값 없음이고, 기존 AC-DIX-017의 "지수 D30" 사례는 REQ-DIX-016과 모순이었다. 지수를 개체에서 제외하고 AC-DIX-017을 다시 짰다(spec.md §2.4, REQ-DIX-018).

**1회차 개정에서 직접 실행한 검사**: SPEC ID 정규식 PASS, `moai spec lint spec.md` "No findings", `[NEEDS CLARIFICATION]` 4곳(plan.md 3, research.md 1) 유지·spec/acceptance/design 0건, REQ id 22종·AC 제목 22개, AC-DIX-021 정규식을 샘플 경로 14개(허용)·5개(거부)로 실행.

**1회차 개정에서 검증하지 못한 것(Gaps)**: 프론트엔드 명령(`vitest`, `tsc -b`)은 이 작업 트리에 `frontend/node_modules`가 없어 실행하지 못했다. 새 시험·구현은 아직 없어 AC 명령들은 계획 단계의 명세이며 실행 결과가 아니다. `ruff` 설치 여부와 `mock_sectormap` 외 등록부 패치 동작은 run 첫 단계에서 확인한다.

### 반복 기록 (plan-auditor 2회차 → manager-spec 개정 3회차, spec.md 0.2.0 → 0.3.0)

2회차: 산술평균 0.875 / 조화평균 0.857, 판정 FAIL(MP-7 청구 게이트 열림 + 일관성 결함 1건). 보고서 `.moai/reports/plan-audit/SPEC-DAILY-INDEX-001-review-2.md`. D1~D14는 전부 해소 확인.

| 결함 | 처리 | 위치 |
| --- | --- | --- |
| D15 청구 게이트 | **손대지 않음**(사용자 결정). Q1~Q3 표지 유지, orchestrator의 AskUserQuestion 라운드 대기. 답에 따른 번호 당김 규칙은 기존 그대로 | plan.md §B, research.md §9-10 |
| D16 건너뛴 거래일 | REQ-DIX-012에 정의: 창 안 거래일 중 자기 또는 직전 거래일 거래량이 무효(0·결측)인 날을 가격과 무관하게 한 번씩 센다. 무효 거래일 X는 합계 2(X와 다음 날), X가 기준일이면 1, X가 창 직전이면 1. 창 직전·시계열 첫 거래일은 센 대상 아님. §3.0에 "창과 센 대상"·"무효 거래량" 추가. AC-DIX-011을 A·B·B′·C 4개 시계열로 재작성하고 기대 개수 1·2·2·1을 손계산·스크립트로 확인. AC-DIX-013의 `skipped_days` 0은 거래량이 모두 유효하고 D1이 창 밖이라 정의와 일치 | spec.md §3.0, REQ-DIX-012; acceptance.md AC-DIX-011, 013 |
| D17 조정 구간 없음·252 기준점 | REQ-DIX-018에 (1) 소속 시장 지수에 조정 구간이 없으면 그 시장 종목 모두 값 없음, (2) 252거래일은 소속 시장 지수의 거래일로 세어 고점일을 마지막 날로 하는 구간으로 못박음. AC-DIX-017에 지수 종가 리터럴, (b) 조정 구간 없는 KOSPI 사례, (c) 300거래일 기준점 사례 추가(올바른 도달일 D295, 기준일 기준으로 잡으면 D291, 제한 없으면 값 없음) | spec.md REQ-DIX-018; acceptance.md AC-DIX-017 |
| D18 경계·허용 오차 | §3.0 "비율 비교 규칙": 경계 포함, 절대 허용 오차 1e-9, 반올림 없음, 거래량은 허용 오차 없는 엄격 비교. §2.3 상수 표에 행 추가. REQ-DIX-008·010·016이 규칙을 인용. AC-DIX-007에 0.2% 경계 R1(998.0 계수)·R2(998.1 비계수), AC-DIX-009에 1.25% 경계 V5(810.0 팔로스루)·V6(809.9 없음) 추가. 810÷800−1이 부동소수점으로 0.012499999999999956임을 직접 계산해 확인 | spec.md §2.3, §3.0, REQ-DIX-008·010·016; acceptance.md AC-DIX-007, 009 |
| D19 마무리 문장 | REQ-DIX-014·017·018·022의 마무리 문장을 "…담지 않아야 한다", "…제공해야 하며 … 내지 않아야 한다", "…추가하지 않아야 한다"로 | spec.md REQ-DIX-014·017·018·022 |
| D20 예외 격리·None | REQ-DIX-014에 조립 예외(경고 로그 후 `regime` null, 응답 정상)와 `daily_db_path` None(`regime` null, 기존 필드 현행 동일) 추가. AC-DIX-013에 단언 8(None 직접 호출)·9(읽기 함수 예외 패치, 200·null·로그) 추가. design.md §3.2·§4 반영 | spec.md REQ-DIX-014; acceptance.md AC-DIX-013; design.md §3.2, §4 |
| D21 소비자 없음 | plan.md §B에 선택 Q4 추가(옵션 A 권고: 함수 계약으로 이 SPEC에 둠 / B: 후속 SPEC으로 이동). 표지는 plan.md에만 두고 spec.md·acceptance.md에는 두지 않음. §D·§F·§J에 연동 문구 | plan.md §B Q4, §D, §F, §J |
| D22 인용 | `_make_stock_df`는 `tests/test_rs_line.py:140`, `_fetch_daily_stock` 정의는 `daily.py:122-125`로 정정(Read와 grep으로 재확인) | acceptance.md 공통 규칙, design.md §1.3, plan.md §E |

**개정 중 새로 발견해 함께 처리한 것**: (1) 이력이 26거래일 미만일 때 `skipped_days`가 정의되지 않았다. REQ-DIX-011이 이를 값 없음으로 내도록 하고 AC-DIX-010에 단언을 더했다(창이 덜 찬 상태의 개수가 숫자로 나가는 것을 막는다). (2) AC-DIX-013 (4)의 "(3)의 응답과 같다"는 참조 대상이 모호해 "`index_prices`가 있는 (1)~(3)의 응답"으로 고쳤다. (3) 허용 오차 규칙을 REQ-DIX-016(조정 중 5% 경계)에도 같이 적용했다. 다만 그 경계의 별도 AC는 두지 않았다(AC-DIX-015 (d)가 이진수로 정확한 25%로 포함 경계를 이미 확인한다).

**개정 3회차에서 직접 실행한 검사**: `moai spec lint spec.md` → "No findings"; `grep -o 'REQ-DIX-[0-9]{3}' spec.md | sort -u | wc -l` → 22, 정의 줄 22, AC 제목 22(001~022 연속); `grep -rn 'NEEDS CLARIFICATION'` → plan.md 4곳·research.md 1곳(progress.md 2곳은 산문), spec/acceptance/design 0건; 옛 인용(`:141`, `daily.py:123`) 0건. 파이썬 스크립트로 AC-DIX-007 R1·R2, AC-DIX-009 V5·V6, AC-DIX-011 A·B·B′·C, AC-DIX-017 (a)(c)의 기대값(개수·건너뛴 수·도달일·고점일·저점일·낙폭)을 정의대로 재계산해 문서와 일치 확인.

**3회차에서도 검증하지 못한 것(Gaps)**: 위 재계산은 정의를 옮긴 일회용 계산이며 실제 구현의 출력이 아니다. 프론트엔드 명령은 여전히 `frontend/node_modules`가 없어 실행하지 못했다. AC-DIX-013 단언 9가 패치할 읽기 함수의 이름은 run 단계에서 정해진다.

**남은 위험**: Q1~Q4가 열려 있어 답에 따라 번호 당김이 한 번 더 일어난다(Q1=A와 Q4=B가 겹치면 REQ 16·AC 17, Tier 재판단 필요). 건너뛴 거래일을 "가격과 무관하게 센다"는 정의는 감사 권고안(가격 조건을 충족한 날만 센다)과 다르다. 사용자가 지정한 방향(자기 또는 직전 거래량 무효인 날을 한 번씩)을 따랐으며 3회차 감사가 이 선택을 받아들이는지 확인이 필요하다.

## §E.2 Run-phase Evidence

_<pending run-phase>_

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
