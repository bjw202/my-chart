# SPEC-DAILY-INDEX-001 — 진행 기록

## §E.1 Plan-phase Audit-Ready Signal

- **작성 시각**: 2026-12-02 (개정 4회차: 사용자 결정 반영, spec.md 0.4.0)
- **원본**: 카드 t35(S3), 배경 보고서 `swing-scan-feedback-2026-12-01.md`(S3 결정 항목)
- **Tier**: L (`spec.md` frontmatter `tier: L`). 근거: REQ 19건·AC 20건이 둘 다 Tier M 상한 16을 넘는다. 규칙(`spec-workflow.md` § SPEC Complexity Tier)에서 두 상한은 서로 독립이며 Tier L 상한은 각 25다. 마일스톤 3개, 변경 파일 12개(Tier M 지침 5~15개 범위라 파일 수는 근거가 아님). 0.3.0(REQ 22·AC 22·마일스톤 4·파일 13)과 같은 Tier다. 산출물: spec.md / plan.md / acceptance.md / design.md / research.md / progress.md (Tier M이면 design.md는 선택이나 Tier L이라 유지)
- **SPEC ID 정규식 자체 검사**: 실행 완료 — `PASS`
  ```
  ID="SPEC-DAILY-INDEX-001"
  [[ "$ID" =~ ^SPEC(-[A-Z][A-Z0-9]*)+-[0-9]{3}$ ]] && echo "ID_REGEX: PASS" || echo "ID_REGEX: FAIL"
  → ID_REGEX: PASS
  ```
- **ID 충돌 검사**: `ls .moai/specs | grep -c "^SPEC-DAILY-INDEX-001$"` → `0`(생성 전)
- **REQ 19건 / AC 20건** (Tier L 상한 각 25 이내)
- **사용자 결정 4건 모두 반영(2026-12-02, 리더가 전달)**: Q1=A(일봉 RS_Line 기준 유지, 코스닥 기준 RS 열 만들지 않음, M4 삭제), Q2(기준값 확정 + 한 곳 정의 요구 REQ-DIX-019·AC-DIX-018 추가), Q3(`MarketPhaseCard`), Q4(REQ-DIX-017·018을 함수 계약으로 유지). plan.md §B의 미결정 표지 4곳과 research.md 포인터 1곳은 DECIDED 기록으로 대체됐다. 이 폴더(감사 보고서 `audit/` 제외)에는 미결정 표지 문자열이 남아 있지 않다
- **저장 구조**: 별도 `index_prices` 테이블(b) — 작업자 권고이며 사용자가 따로 결정한 항목은 아니다
- plan_complete_at: 2026-12-02
- plan_status: audit-ready (개정 4회차 = spec.md 0.4.0, 감사 재확인 대기. 미결정 질문 0건)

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

**1회차 개정에서 직접 실행한 검사**: SPEC ID 정규식 PASS, `moai spec lint spec.md` "No findings", 미결정 표지 4곳(plan.md 3, research.md 1) 유지·spec/acceptance/design 0건, REQ id 22종·AC 제목 22개, AC-DIX-021 정규식을 샘플 경로 14개(허용)·5개(거부)로 실행.

**1회차 개정에서 검증하지 못한 것(Gaps)**: 프론트엔드 명령(`vitest`, `tsc -b`)은 이 작업 트리에 `frontend/node_modules`가 없어 실행하지 못했다. 새 시험·구현은 아직 없어 AC 명령들은 계획 단계의 명세이며 실행 결과가 아니다. `ruff` 설치 여부와 `mock_sectormap` 외 등록부 패치 동작은 run 첫 단계에서 확인한다.

### 반복 기록 (plan-auditor 2회차 → manager-spec 개정 3회차, spec.md 0.2.0 → 0.3.0)

2회차: 산술평균 0.875 / 조화평균 0.857, 판정 FAIL(MP-7 청구 게이트 열림 + 일관성 결함 1건). 보고서 `.moai/reports/plan-audit/SPEC-DAILY-INDEX-001-review-2.md`. D1~D14는 전부 해소 확인.

| 결함 | 처리 | 위치 |
| --- | --- | --- |
| D15 청구 게이트 | **손대지 않음**(사용자 결정). Q1~Q3 미결정 표지 유지, orchestrator의 AskUserQuestion 라운드 대기. 답에 따른 번호 당김 규칙은 기존 그대로 | plan.md §B, research.md §9-10 |
| D16 건너뛴 거래일 | REQ-DIX-012에 정의: 창 안 거래일 중 자기 또는 직전 거래일 거래량이 무효(0·결측)인 날을 가격과 무관하게 한 번씩 센다. 무효 거래일 X는 합계 2(X와 다음 날), X가 기준일이면 1, X가 창 직전이면 1. 창 직전·시계열 첫 거래일은 센 대상 아님. §3.0에 "창과 센 대상"·"무효 거래량" 추가. AC-DIX-011을 A·B·B′·C 4개 시계열로 재작성하고 기대 개수 1·2·2·1을 손계산·스크립트로 확인. AC-DIX-013의 `skipped_days` 0은 거래량이 모두 유효하고 D1이 창 밖이라 정의와 일치 | spec.md §3.0, REQ-DIX-012; acceptance.md AC-DIX-011, 013 |
| D17 조정 구간 없음·252 기준점 | REQ-DIX-018에 (1) 소속 시장 지수에 조정 구간이 없으면 그 시장 종목 모두 값 없음, (2) 252거래일은 소속 시장 지수의 거래일로 세어 고점일을 마지막 날로 하는 구간으로 못박음. AC-DIX-017에 지수 종가 리터럴, (b) 조정 구간 없는 KOSPI 사례, (c) 300거래일 기준점 사례 추가(올바른 도달일 D295, 기준일 기준으로 잡으면 D291, 제한 없으면 값 없음) | spec.md REQ-DIX-018; acceptance.md AC-DIX-017 |
| D18 경계·허용 오차 | §3.0 "비율 비교 규칙": 경계 포함, 절대 허용 오차 1e-9, 반올림 없음, 거래량은 허용 오차 없는 엄격 비교. §2.3 상수 표에 행 추가. REQ-DIX-008·010·016이 규칙을 인용. AC-DIX-007에 0.2% 경계 R1(998.0 계수)·R2(998.1 비계수), AC-DIX-009에 1.25% 경계 V5(810.0 팔로스루)·V6(809.9 없음) 추가. 810÷800−1이 부동소수점으로 0.012499999999999956임을 직접 계산해 확인 | spec.md §2.3, §3.0, REQ-DIX-008·010·016; acceptance.md AC-DIX-007, 009 |
| D19 마무리 문장 | REQ-DIX-014·017·018·022의 마무리 문장을 "…담지 않아야 한다", "…제공해야 하며 … 내지 않아야 한다", "…추가하지 않아야 한다"로 | spec.md REQ-DIX-014·017·018·022 |
| D20 예외 격리·None | REQ-DIX-014에 조립 예외(경고 로그 후 `regime` null, 응답 정상)와 `daily_db_path` None(`regime` null, 기존 필드 현행 동일) 추가. AC-DIX-013에 단언 8(None 직접 호출)·9(읽기 함수 예외 패치, 200·null·로그) 추가. design.md §3.2·§4 반영 | spec.md REQ-DIX-014; acceptance.md AC-DIX-013; design.md §3.2, §4 |
| D21 소비자 없음 | plan.md §B에 선택 Q4 추가(옵션 A 권고: 함수 계약으로 이 SPEC에 둠 / B: 후속 SPEC으로 이동). 표지는 plan.md에만 두고 spec.md·acceptance.md에는 두지 않음. §D·§F·§J에 연동 문구 | plan.md §B Q4, §D, §F, §J |
| D22 인용 | `_make_stock_df`는 `tests/test_rs_line.py:140`, `_fetch_daily_stock` 정의는 `daily.py:122-125`로 정정(Read와 grep으로 재확인) | acceptance.md 공통 규칙, design.md §1.3, plan.md §E |

**개정 중 새로 발견해 함께 처리한 것**: (1) 이력이 26거래일 미만일 때 `skipped_days`가 정의되지 않았다. REQ-DIX-011이 이를 값 없음으로 내도록 하고 AC-DIX-010에 단언을 더했다(창이 덜 찬 상태의 개수가 숫자로 나가는 것을 막는다). (2) AC-DIX-013 (4)의 "(3)의 응답과 같다"는 참조 대상이 모호해 "`index_prices`가 있는 (1)~(3)의 응답"으로 고쳤다. (3) 허용 오차 규칙을 REQ-DIX-016(조정 중 5% 경계)에도 같이 적용했다. 다만 그 경계의 별도 AC는 두지 않았다(AC-DIX-015 (d)가 이진수로 정확한 25%로 포함 경계를 이미 확인한다).

**개정 3회차에서 직접 실행한 검사**: `moai spec lint spec.md` → "No findings"; `grep -o 'REQ-DIX-[0-9]{3}' spec.md | sort -u | wc -l` → 22, 정의 줄 22, AC 제목 22(001~022 연속); 미결정 표지 grep → plan.md 4곳·research.md 1곳(progress.md 2곳은 산문), spec/acceptance/design 0건; 옛 인용(`:141`, `daily.py:123`) 0건. 파이썬 스크립트로 AC-DIX-007 R1·R2, AC-DIX-009 V5·V6, AC-DIX-011 A·B·B′·C, AC-DIX-017 (a)(c)의 기대값(개수·건너뛴 수·도달일·고점일·저점일·낙폭)을 정의대로 재계산해 문서와 일치 확인.

**3회차에서도 검증하지 못한 것(Gaps)**: 위 재계산은 정의를 옮긴 일회용 계산이며 실제 구현의 출력이 아니다. 프론트엔드 명령은 여전히 `frontend/node_modules`가 없어 실행하지 못했다. AC-DIX-013 단언 9가 패치할 읽기 함수의 이름은 run 단계에서 정해진다.

**남은 위험**: Q1~Q4가 열려 있어(그 시점에는) 답에 따라 번호 당김이 한 번 더 일어난다(Q1=A와 Q4=B가 겹치면 REQ 16·AC 17, Tier 재판단 필요). 건너뛴 거래일을 "가격과 무관하게 센다"는 정의는 감사 권고안(가격 조건을 충족한 날만 센다)과 다르다. 사용자가 지정한 방향(자기 또는 직전 거래량 무효인 날을 한 번씩)을 따랐으며 3회차 감사가 이 선택을 받아들이는지 확인이 필요하다.

### 반복 기록 (사용자 결정 반영 → manager-spec 개정 4회차, spec.md 0.3.0 → 0.4.0)

사용자 결정 4건(Q1=A, Q2 기준값 확정, Q3=MarketPhaseCard, Q4=함수 계약 유지)을 리더가 2026-12-02에 전달했다. 3회차 감사의 선택 항목 D23~D26도 함께 처리했다. 주의: `audit/`와 `.moai/reports/plan-audit/`의 감사 보고서가 말하는 REQ-DIX-019~022·AC-DIX-018~022는 이 개정 이전의 옛 번호다.

| 항목 | 처리 | 위치 |
| --- | --- | --- |
| Q1=A | M4 삭제. 옛 REQ-DIX-019~022, 옛 AC-DIX-018~020 삭제. 옛 AC-DIX-021·022는 AC-DIX-019·020으로 번호가 당겨졌고 허용 목록 정규식에서 `tests/test_daily.py`·`RS_Line_KOSDAQ` 관련 예외가 빠졌다. 일봉·주봉 RS 기준 불일치를 만들지 않는다는 점을 spec §2.5·§5·§6, design §1.3, plan §B에 기록. AC-DIX-006에 RS_Line 값 리터럴 단언(2.0 / 2.0588 / 2.0, 코스닥 종목 포함)과 열 수 32 단언 추가 | spec.md; acceptance.md AC-DIX-006, 019, 020; plan.md §B, §D |
| Q2 | §2.3 기준값 확정 표. 새 REQ-DIX-019(기준값 7개를 `market_regime.py` 한 곳에서만 정의, 매개변수 덮어쓰기)와 새 AC-DIX-018(기본값 단언 + 덮어쓰기 8행 표 + 소수 기준값 grep). 덮어쓰기 기대값은 일회용 스크립트로 재계산해 일치 확인 | spec.md §2.3, §3.4; acceptance.md AC-DIX-018; design.md §2.1 |
| Q3 | REQ-DIX-015가 `MarketPhaseCard`를 이름으로 지정하고 카드 밖 표시를 금지. 대안·"권고 기준" 표현 제거 | spec.md; plan.md §B; acceptance.md AC-DIX-014 |
| Q4 | REQ-DIX-017·018을 함수 계약으로 유지. Tier L 근거에 영향 | plan.md §A.1, §B |
| D23 | REQ-DIX-010: 저점 정의와 "상승 1일째" 정의를 한 문장 흐름으로 정리, 후보에서 빠진 날 뒤의 첫 충족일 규칙 명시 | spec.md REQ-DIX-010 |
| D24 | 건너뛴 거래일도 상승 일수에 센다고 명시. AC-DIX-009 변형 V7(D12 거래량 0, 팔로스루 D15 유지, 건너뛴 수 2) 추가 | spec.md REQ-DIX-010; acceptance.md AC-DIX-009 |
| D25 | REQ-DIX-018: 기준 구간에 종목 종가가 하나도 없으면 값 없음. AC-DIX-017에 종목 T 추가 | spec.md REQ-DIX-018; acceptance.md AC-DIX-017 |
| D26 | AC-DIX-007·009의 시계열을 전부 리터럴로 고정(결정 아닌 날 포함). 20일 평균 비교 오구현이 실제로 틀린 결과(개수 2)를 내도록 D23 거래량 60, D24 거래량 80으로 설계 | acceptance.md AC-DIX-007, 009 |

**Tier 재판정(근거)**: `spec-workflow.md` § SPEC Complexity Tier를 직접 읽었다. 요구사항·인수 기준 상한은 각각 독립이며 Tier M 16, Tier L 25다. 개정 후 REQ 19건·AC 20건으로 둘 다 16을 넘으므로 Tier M으로 내릴 수 없고 Tier L 상한(25) 이내다. 파일 수(12)와 마일스톤(3)은 Tier M 지침 범위라 근거가 아니다. LOC는 추정하지 않았다. `spec.md` frontmatter `tier: L`로 기록했다.

**개정 4회차에서 직접 실행한 검사**:
- `moai spec lint spec.md` → `✓ No findings — all SPEC documents are valid`
- 미결정 표지 grep(`audit/` 제외): 미결정 표지 문자열(대문자 NEEDS 뒤 CLARIFICATION)을 SPEC 폴더에서 `audit/` 제외로 재귀 grep → 출력 없음, 종료 코드 1. `audit/` 안 보고서 3개에는 역사 기록으로 남아 있다(수정하지 않음).
- REQ 정의 줄 19, 서로 다른 REQ id 19, AC 제목 20(AC-DIX-001~020), acceptance.md가 인용하는 REQ id 중 spec.md에 없는 것 0.
- 허용 목록 정규식(AC-DIX-019): 허용 샘플 18개 모두 통과, 걸러져야 할 7개(`tests/test_rs_line.py`, `tests/test_daily.py`, `backend/tests/test_market_regime_api.py`, `my_chart/analysis/sector_advanced.py`, 기존 `MarketPhaseCard.test.tsx`, `ChartCell.tsx`, `ContextBar.tsx`) 모두 걸러짐.
- 일회용 파이썬 스크립트로 AC-DIX-007(정답 3 / 거래량 누락 4 / 하락률 누락 4 / 둘 다 누락 5 / 20일 평균 2), AC-DIX-009(V★·V7 `2026-11-06`, V1~V4 없음, V7 건너뛴 수 2, V5 있음·V6 없음), AC-DIX-018(덮어쓰기 표 8행)의 기대값을 정의대로 재계산해 문서와 일치 확인.
- t34(`SPEC-VALUE-LEADERS-001`) plan 문서를 직접 읽어 겹침 표 갱신: t34는 `daily.py`·`tests/test_daily.py`를 수정하지 않는다고 선언했고, `frontend/src/types/market.ts`와 `CHANGELOG.md`가 겹침 후보다.

**개정 4회차에서도 검증하지 못한 것(Gaps)**: 위 재계산은 정의를 옮긴 일회용 계산이며 구현 출력이 아니다. 프론트엔드 명령(`vitest`, `tsc -b`)은 이 작업 트리에 `frontend/node_modules`가 없어 실행하지 못했다. AC-DIX-006의 등록부 패치(`_load_sectormap` 패치와 `_df_stock` 초기화)가 실제로 동작하는지는 run 첫 단계에서 확인한다. t34는 코드 변경이 아직 없어 겹침은 선언 기준이다.

**남은 위험**: (1) 새 REQ-DIX-019·AC-DIX-018이 옛 번호(M4)와 같은 숫자를 재사용해, 옛 감사 보고서를 번호만 보고 읽으면 혼동한다. (2) AC-DIX-018의 grep은 소수 기준값만 가려내고 정수 기준값(25·252·5·4~7)은 덮어쓰기 시험에 의존한다. (3) 종목별 계산(REQ-DIX-017·018)은 소비자가 없는 함수 계약이다.

## §E.2 Run-phase Evidence

_<pending run-phase>_

## §E.3 Run-phase Audit-Ready Signal

_<pending run-phase>_

## §E.4 Sync-phase Audit-Ready Signal

_<pending sync-phase>_
