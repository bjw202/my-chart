# SPEC-STAGE-EARLY-SLOPE-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. plan 단계 산출물이며 코드를 바꾸지 않았다. **결정 D1~D6은 2026-12-04 확정되었다(`spec.md` §5).** run은 같은 웨이브의 t51·t52가 main에 병합된 뒤 시작한다. 모든 파일·줄 사실은 병합 main 기준으로 M0에서 다시 확인한다(§G).

## §A 맥락

### A.1 목표

기본 분기에서 `Close > 장기선` 이고 16주 기울기가 문턱(-10%, D3)보다 가파르게 내려가면 Stage 2 Early에서 빼 `Stage 4 Rebound`(D2)로 보낸다. 분류기 한 곳을 바꾸고 소비처는 자동으로 따라온다(research §6).

### A.2 Tier 판단 — M

- 소스 변경 1파일(`stage_classifier.py` 상수 1개 + 분기 1개), 새 시험 파일 3(`tests/test_stage_early_slope.py`, `backend/tests/test_stage_early_slope_api.py`, 프런트 1), 기존 시험 수정 예외 행 약 8(확정은 M0).
- REQ 14 / AC 16. Tier M 상한(16) 안. 새 하위 시스템 없음. Tier S(2파일)는 AC가 많아 맞지 않다.

### A.3 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|---|---|
| 우선순위 1~4 조건·상수 (`stage_classifier.py` 23-29행, 92-151행 — M0 병합 main 재측정) | REQ-ESL-004 |
| `classify_stage`·`classify_stage_or_none` 시그니처 | 호출처 다수(research §6) |
| `_load_stocks_for_classification`의 40주 NULL 접힘 (235행 — M0 병합 main 재측정) | 결정 D5 — 별도 카드 |
| `my_chart/analysis/stage_ma.py` | 30주 기울기 계산 불변 |
| `price_badges.py`, `stage_service.py`, `sector_*`, `screen_service.py` | 분류기를 따라 자동 변화. 코드 수정 없음(REQ-ESL-009) |
| `frontend/src/**` (소스) | REQ-ESL-011. 시험만 추가 |
| 운영 DB·테마 캐시, `.claude/settings.json`, `.moai/state/session-memo.md` | 쓰지 않는다 |

### A.4 수정 예정 파일 (다른 카드와 겹침 표시)

| 파일 | 변경 | 겹침 |
|---|---|---|
| `my_chart/analysis/stage_classifier.py` | 상수 1개 + 기본 분기 안 조건 1개 + 독스트링 우선순위 5 문구 | **t52와 같은 파일** — t52 병합 완료(35f864c). t52는 `volume_ratio`(classify_stage 84-90행·`_screen_from_stocks` 347-352행·StageResult 46행)와 응답 키 `volume_ratio_missing_reason`을 바꿨다. 이 SPEC은 상수 블록(23-29행)과 기본 분기(153-157행). volume_ratio 줄은 건드리지 않는다(M0 재측정) |
| `tests/test_stage_classifier.py` | 신규 단위 시험 추가(Rebound·경계·불변) | t52 병합 완료 — 같은 파일을 고친 흔적 없음(05ab3f2 stat). M0에서 현재 상태 확인 |
| `tests/test_stage_early_slope.py` (신규) | 30주·40주 경로·후보·NULL 접힘 시험 | 없음 |
| `backend/tests/test_stage_early_slope_api.py` (신규) | 분포·`stage_detail` 문자열 시험 | t52가 stage_service를 건드림 — 같은 파일이면 병합 후 확인 |
| `frontend/src/components/StockExplorer/__tests__/` 신규 파일 1 | Rebound 배지 시험 | t52가 StockTable 시험을 건드릴 수 있음 — 신규 파일로 겹침 회피 |
| `CHANGELOG.md` | sync가 한 항목 추가 | t51·t52도 쓸 수 있음 — 같은 `[Unreleased]` 구간, 병합 시 충돌 가능 |

t51(Sector Analysis 대분류 표 노출)은 이 SPEC의 파일과 겹치지 않는다(frontend MarketContext·SectorAnalysis).

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|---|---|---|
| R1 | 분포 숫자를 고정한 기존 시험(골든 기준선 등)이 깨진다 | acceptance §3 예외 행에 처음부터 넣고 M0에서 실측해 확정 |
| R2 | 섹터 Stage 2 %와 전환 감지(`stage2_delta`)가 한꺼번에 움직여 전환 신호가 일시적으로 튄다 | plan §H 회신에 명시. 전환 감지의 `stage2_pct`(sector_advanced 1018·1168행)는 집계(`sector_metrics.py` 342행 `classify_stage`)의 값을 옮긴 것이다. 기준일마다 같은 분류기로 다시 계산하는지(저장된 과거 값을 읽지 않는지)는 코드로 확인하지 못했다 — M0에서 `sector_metrics`의 기준일별 입력 경로를 확인하고, 저장값이 섞여 있으면 4주 전 비교가 새·옛 규칙을 섞는지 AC로 추가한다 |
| R3 | 문턱이 표본 구간 경계(-10%)에 걸려 있어 다른 값(-8%·-12%)이 더 나을 수 있다 | 문턱은 상수 1개라 후속 조정이 쉽다. 근거 한계는 research §3에 적었다 |
| R4 | `Stage 4 Rebound`가 `Stage 4 Late`와 같은 stage=4라 프런트가 둘을 구분하지 못한다 | 의도다. 구분은 aside가 `stage_detail`로 한다(REQ-ESL-011) |
| R5 | 병합된 main에서 줄 번호·상수가 바뀐다 | §G M0 |

## §C 마일스톤

### M0 — 병합 main 기준 재확인 (코드 변경 없음)

- `git log --oneline -8`로 t51·t52 병합을 확인하고 병합 main에서 `stage_classifier.py` 기본 분기 줄·상수 블록을 다시 읽는다. research §1의 줄 번호를 갱신한다.
- 기준선 측정: `.venv/bin/python -m pytest tests backend/tests -q -p no:cacheprovider` 실패 집합이 `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t50-fail-set.txt`(실패 4·오류 52)와 같은지, vitest 1154 통과, tsc app·test 오류 수를 측정해 `progress.md`에 기록(AC-014 기준선).
- 영향 시험 확정: acceptance §3의 후보 파일을 하나씩 돌려 "새 분기를 넣었을 때 깨질" 단언을 실제로 찾는다(분기를 넣은 뒤가 아니라 넣기 전에 fixture의 `close>SMA40 & slope<-0.10` 해당 여부를 grep).

### M1 — RED: 단위 시험 (`tests/test_stage_classifier.py`)

- AC-ESL-001~005·009 시험을 먼저 쓴다. RED 출력을 `progress.md` §E.2에 원문으로 남긴다.

### M2 — GREEN: 분류기 변경

- 상수 `_EARLY_REBOUND_SLOPE = -0.10`(한국어 주석에 근거 research §3)과 기본 분기 안 `if close > sma200_proxy` 아래 `sma40_slope < _EARLY_REBOUND_SLOPE` → `(4, "Stage 4 Rebound")` 한 조건. 독스트링 우선순위 5 문구 갱신.
- @MX:NOTE 한 줄(근거·단위). M1 시험 GREEN.

### M3 — 소비처 시험 (코드 변경 없음)

- 30주·40주 동일 문턱(AC-006), 후보 제외(AC-007), 분포·`stage_detail`(AC-008), 섹터 Stage 2 %(AC-010), 프런트 배지(AC-011), 기울기 0 불변(AC-012).
- 되돌림 RED를 하나씩 관측하고 복구한다(progress §E.2).

### M4 — 운영 DB 분포 재현 (읽기 전용)

- AC-ESL-013(run-time 증거 항목): `evidence/dist_overlay_12-03.py`와 같은 루프(규칙 덧씌우기 제거, 변경된 `classify_stage` 사용)를 다시 실행해 30주 S2 307·S4 2140, 40주 S2 316·S4 2117과 같은지 비교한다. 12-03 DB를 `mode=ro`로만 연다. 값이 다르면 원인을 적는다.

### M5 — 정리·검증

- tsc app·test 오류(AC-014), 회귀 기준선 비교(AC-015), 변경 파일·CHANGELOG(AC-016).
- 임시 파일 정리, `progress.md` §E.3 audit-ready.

## §D 시험 전략

- 단위: 합성 행(`_make_stock_row`) — `classify_stage` 직접.
- 경로: 합성 주봉 DB(30주 `tests/test_stage_ma.py` 방식, 40주 `tests/test_stage_classifier.py` 방식) — `classify_all`·`screen_stage2_entry`.
- 서비스: `backend/tests/test_stage_service.py` 방식.
- 프런트: vitest, 기존 StockTable 시험 방식.
- 새 prop·새 응답 필드가 없으므로 부모 컨테이너 렌더 시험은 해당 없음(REQ-ESL-013, 키 집합 불변을 AC-008이 단언).

## §E 되돌림 RED 원칙

모든 AC는 되돌릴 한 줄을 갖는다. run은 그 한 줄을 실제로 되돌려 시험이 RED가 되는 것을 관측한 뒤 복구하고 GREEN을 확인한 출력을 `progress.md` §E.2에 남긴다(교훈 #9).

## §F 롤백

분류기 상수·분기 한 곳이므로 한 커밋 되돌림으로 복구된다. 운영 DB·저장 열 변경이 없다.

## §G M0 재확인 조항 (병합 main 기준)

run 첫 마일스톤(M0)에서 t51·t52가 main에 병합된 뒤의 파일·줄을 다시 읽는다. 이 문서의 줄 번호(147-151행, 23-29행, 229행, 84행·342행)는 4a23a86 기준이며 어긋나면 그 자리에서 갱신하고 `progress.md`에 기록한다. 구체: `grep -n "Stage 2 Early" my_chart/analysis/stage_classifier.py`, `grep -n "volume_ratio" my_chart/analysis/stage_classifier.py`.

**M0 재측정 결과(2026-12-04, 병합 main 35f864c → merge fe77a4f 기준)**:
- 기본 분기(우선순위 5): 153-157행(구 147-151행). 상수 블록: 23-29행(변화 없음).
- 우선순위 1~4 조건: 92-151행(구 86-145행). 40주 NULL 접힘 `float(r[4] or 0.0)`: 235행(구 229행).
- t52 병합물: `stage_classifier.py` — StageResult.volume_ratio 46행, classify_stage volume_ratio 계산 84-90행, `_screen_from_stocks` volume_ratio 계산 347-352행·volume 조건 364행, 진입 조건 1(`stage_result.stage != 2`) 338행(이 줄들은 이 SPEC이 건드리지 않는다). `stage_service.py`(422-435·488-507행), `schemas/stage.py`(147·188-190행), `types/stage.ts`(37-38·76-78행), `StockExplorer/StockTable.tsx`, `backend/tests/test_stage_volratio_null_t52.py`(신규), `frontend/…/StockExplorer.volRatioNull.test.tsx`(신규), 골든 키 집합 `tests/fixtures/golden/minor-groups/default-keysets.json`(+2 — `volume_ratio_missing_reason` 관련).
- 참고: 이 SPEC의 M2 편집(상수·분기 추가 ~14줄) 이후 작업 트리에서 40주 NULL 접힘 줄은 249행으로 이동했다. 병합 main 기준 문서 표기는 235행이 맞다(재감사 D2 소명).
- 응답 키 집합은 t52가 이미 늘렸다(`volume_ratio_missing_reason`). AC-008의 "변경 전과 같다"는 **병합 main 35f864c 기준 키 집합**에 고정한다(이 SPEC은 키를 하나도 더하지 않는다).

## §H aside 회신용 변경 요약 (미리 작성)

> **계약 변경 — Stage 분류 (SPEC-STAGE-EARLY-SLOPE-001)**
> 장기선(30주 또는 40주)이 16주 전보다 10% 넘게 내려간 종목은, 종가가 장기선 위에 있어도 더 이상 `Stage 2 Early`가 아니다. `stage=4`, `stage_detail="Stage 4 Rebound"`로 내려간다(하락 추세 안의 반등). 기울기가 -10%보다 완만한 종목은 지금과 같다(`Stage 2 Early` 유지).
> 영향: ① Stage 2 개수가 줄고 Stage 4가 는다(12-03 운영 DB 기준 30주 Stage 2 571→307, 40주 393→316). ② 섹터 Stage 2 %가 같은 규칙으로 줄어든다. ③ Stage 2 진입 후보에서 해당 종목이 빠진다. ④ 응답 키 집합은 그대로이고 `stage_detail`에 새 문자열이 나타난다. ⑤ 기울기 자체는 기존 `stage_basis.sma40_slope_pct`(%)로 읽는다.
> 이전 판정을 유지하고 싶은 소비자는 `stage==4`이면서 `stage_detail=="Stage 4 Rebound"`인 행을 이전의 Stage 2 Early로 되돌려 읽으면 된다.
> (D1~D6 확정 내용 반영 완료: 2026-12-04)
