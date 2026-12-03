# t59 — 거래정지(최근 거래량 0) 종목의 거래량 배수 0.0 복귀

- 날짜: 2026-12-04
- 워크트리: /Users/byunjungwon/orca/workspaces/my_chart/t59 (브랜치 WT-halted-volratio-zero)
- 기준: main 35f864c (t51·t52 병합본)
- 결정: 2026-12-04 사용자 결정(카드 지시서) — SPEC 없음

## 결정 요약 (2026-12-04)

- VolumeSMA10 NULL → volume_ratio=null + "insufficient_history" (t52 규칙 유지)
- VolumeSMA10 ≤ 0 이고 Volume ≤ 0(또는 NULL, 거래정지) → volume_ratio=0.0, 사유 None (t52 병합 전 표시로 복귀)
- VolumeSMA10 ≤ 0 이고 Volume > 0(재개 직후) → null + "insufficient_history" 유지
- 응답 키·사유 코드 집합 불변. 프런트 변경 없음(0.0은 기존 숫자 표시 경로).

## 변경 파일 (git diff --numstat main..HEAD — 커밋 후)

- my_chart/analysis/stage_classifier.py — classify_stage의 volume_ratio 계산(84행 부근)과 _screen_from_stocks의 volume_ratio 계산(352행 부근)만. 판정 분기·상수는 건드리지 않음(t56과 충돌 방지).
- backend/services/stage_service.py — all_stocks의 vol_ratio 계산(463~476행)만.
- backend/tests/test_stage_volratio_null_t52.py — 결정에 따라 시험 분리(아래 목록).

## 재현 시험 (RED → GREEN)

- 새 시험: VolumeSMA10=0·Volume=0 종목이 0.0·사유 None으로 나와야 한다 — classify_stage와 stage overview 서비스 두 경로.
- 고치기 전 관측(증거: .moai/state/verify/t59/repro_before.out):

```
FAILED backend/tests/test_stage_volratio_null_t52.py::test_volratio_zero_denominator_halted_returns_zero
FAILED backend/tests/test_stage_volratio_null_t52.py::test_classify_stage_volume_ratio_zero_on_halted
=================== 2 failed, 5 passed, 1 warning in 10.54s ====================
```

- AssertionError 본문: `assert None == 0.0` — 고치기 전에는 거래정지도 null로 나옴.
- 고친 뒤(증거: .moai/state/verify/t59/repro_after.out):

```
======================== 7 passed, 1 warning in 11.02s =========================
```

## 되돌림 RED

- 0.0 분기 한 줄을 되돌림: stage_service.py `vol_ratio: float | None = 0.0 if halted else None` → `None`, stage_classifier.py classify_stage도 같은 줄 → `None`.
- 관측(증거: .moai/state/verify/t59/revert_red.out): 새 시험 2개 실패

```
FAILED backend/tests/test_stage_volratio_null_t52.py::test_volratio_zero_denominator_halted_returns_zero
FAILED backend/tests/test_stage_volratio_null_t52.py::test_classify_stage_volume_ratio_zero_on_halted
================= 2 failed, 5 deselected, 1 warning in 10.23s ==================
```

- 복원 후 `git diff --stat`: 3개 파일(지시서 범위)만, 재실행 7 passed.

## 바꾼 기존 시험 (카드 지시가 허용한 분리, 단언마다 한 줄)

1. `test_volratio_zero_denominator_also_null` → `test_volratio_zero_denominator_volume_stays_null_resume`로 이름·의미 변경: 평균제로 행(VolumeSMA10=0, Volume=900_000>0)은 재개 직후 케이스로 null + 사유 유지를 단언.
2. 같은 자리에 `test_volratio_zero_denominator_halted_returns_zero` 신설: 거래정지 행(VolumeSMA10=0, Volume=0)과 거래정지NULL 행(VolumeSMA10=0, Volume=NULL)이 0.0 + 사유 None을 단언.
3. `test_classify_stage_volume_ratio_none_on_zero_sma10`의 docstring·의미 변경: Volume=900_000>0(재개 직후)은 None 유지를 단언(단언문 자체는 동일).
4. 같은 자리에 `test_classify_stage_volume_ratio_zero_on_halted` 신설: Volume=0.0과 Volume=None 두 경우 모두 0.0을 단언.
5. 픽스처 `_make_db`에 거래정지(0,0)·거래정지NULL(NULL,0) 행 2개 추가(평균제로 행은 그대로, 주석만 보강).
6. 파일 머리 docstring에 t59 정정 배경 추가.

## 운영 DB 읽기 전용 실측 (12-03 기준, 증거: .moai/state/verify/t59/measure_production.{py,out,json})

방법: 운영 파일은 `sqlite3.connect("file:...?mode=ro", uri=True)`로만 조회. 서비스 함수(get_stage_overview)는 바이트 동일 임시 복사본에 직접 호출(서버 기동 없음, 운영 DB 쓰기 없음).

- SQL(mode=ro) 최신일 2026-12-03, stock_prices 행 2,539:
  - VolumeSMA10 NULL: 6개 — 동원파츠·래블업·에이엘로봇·영광·영광와이케이엠씨·인텔리빅스(리더 명단과 동일)
  - VolumeSMA10 ≤ 0 이고 Volume ≤ 0(또는 NULL): 77개 — 거래정지(DH오토넥스·EDGC·STX·금양 등)
  - VolumeSMA10 ≤ 0 이고 Volume > 0(재개 직후): 0건 — 카드 배경과 일치, 이 케이스는 현실에서 아직 없음
- 서비스(get_stage_overview, 고친 뒤 코드):
  - volume_ratio null: 83 → **6**(신규 상장만)
  - 거래정지 77개 전부 volume_ratio=0.0 + 사유 None(77/77 확인)
  - all_stocks volume_ratio==0.0 총 105개 = 거래정지 77 + 평균이 있고 당일 거래량 0인 종목 28(이 28개는 t52 전후로도 0.0이던 정상 나눗셈 경로 — t59와 무관하게 불변)
  - 진입 후보: **21개 유지, 명단 동일**(DB·KBI메탈·계룡건설·드림시큐리티·마녀공장·미원화학·빛과전자·삼현·슈피겐코리아·신일제약·아이씨티케이·에이플러스에셋·엑스게이트·윈스테크넷·육일씨엔에쓰·이글루·이엘씨·제이브이엠·탑코미디어·파커스·한국정보인증)
  - volume_ratio 상위 10: 변화 없음(엠젠솔루션 8.25, 세림B&G 7.86, 케이씨티 7.78, 갤럭시아에스엠 7.72, 애니플러스 6.6, 티쓰리 6.47, 슈피겐코리아 6.23, 케이지에이 6.21, 세명전기 5.97, 웹스 5.94) — SQL 원본 조회와 서비스 출력이 10개 모두 일치. t59는 SMA10>0 경로를 건드리지 않으므로 상위 10은 t52 이전과도 동일.

## 리더 검토 정정 (46fa565 → 2차 커밋, 2026-12-04)

리더가 46fa565를 검토해 결정과 다른 곳 1건을 지적했다: 세 경로 모두 `raw is None or raw <= 0` 한 분기에서 거래량 ≤ 0이면 0.0을 내므로, **VolumeSMA10 NULL + Volume ≤ 0(또는 NULL)인 종목도 0.0이 됐다**. 결정은 "VolumeSMA10 NULL → 거래량과 무관하게 null + insufficient_history"이고 0.0은 "VolumeSMA10이 0 이하(NULL 아님)"일 때만이다.

수정: 세 경로(classify_stage·_screen_from_stocks·get_stage_overview)를 네 갈래로 나눴다 — `raw is None` → null(+사유) / `raw ≤ 0 and volume ≤ 0` → 0.0(사유 None) / `raw ≤ 0 and volume > 0` → null(+사유) / 그 밖 → 나눗셈.

시험 정정(카드 지시 2항): 픽스처 '거래정지NULL' 행은 실제로 VolumeSMA10=0·Volume=NULL 행이라(이름이 Volume NULL을 뜻했음) 결정상 0.0이 맞다 — 이름을 '거래정지거래량NULL'로 바꾸고 0.0 단언을 유지해 결정의 "Volume ≤ 0(또는 NULL)" 절을 검증한다. 지시가 의도한 "VolumeSMA10 NULL + Volume 0 → null + 사유"는 새 픽스처 '신규상장거래0'(SMA10=None, Volume=0)과 `test_volratio_null_sma10_volume_zero_stays_null`로 단언한다. classify_stage 시험에도 SMA10=None + Volume=0 → null 단언을 추가했다(총 8시험).

- 고치기 전 RED 관측(증거: .moai/state/verify/t59/repro2_before.out): `test_volratio_null_sma10_volume_zero_stays_null`·`test_classify_stage_volume_ratio_zero_on_halted` 실패 — `volume_ratio=0.0`이 나옴(리더 진단 재현).
- 고친 뒤: `8 passed`.
- 되돌림 RED(증거: .moai/state/verify/t59/revert2_red.out): `raw is None` 분기를 0.0 쪽으로 병합 → 고친 시험 2개 실패(`2 failed, 1 passed, 5 deselected`) → 복원, `git diff --stat` 3파일만.
- 운영 DB 재실측(증거: .moai/state/verify/t59/measure_production2.out·measure_production.json): SQL SMA10 NULL + Volume ≤ 0 조합은 **0건**이라 정정이 라이브 값에 영향 없음 — null 6(명단 동일), 거래정지 77 → 0.0(77/77), 0.0 총 105, 진입 후보 21명단 동일, 상위 10(엠젠솔루션 8.25 등) 동일.
- 프런트 미변경으로 vitest·tsc 재실행 생략(카드 지시 허용).
- 정정 후 회귀 재실행(증거: .moai/state/verify/t59/{backend_after2.out,tests_after2.out}): backend/tests `4 failed, 796 passed, 8 skipped, 1 warning, 52 errors in 73.57s` — 실패 집합 기준선 56줄과 정렬 diff 완전 동일(통과 795→796은 신규 시험 1개분). tests `1374 passed, 1 skipped, 95 deselected, 1 xpassed` — 동일.

## 회귀 기준선 비교

- 기준선(리더, main 35f864c): backend/tests 실패 4·오류 52(56줄, .moai/state/verify/d5aaefbd-main-w8a/fail-set.txt), tests 1,374 통과, vitest 1,160 통과, tsc app·test 오류 0.
- 종료 후 실측(증거: .moai/state/verify/t59/{backend_after.out,tests_after.out,vitest_after.out,tsc_app.out,tsc_test.out}):
  - backend/tests: `4 failed, 795 passed, 8 skipped, 1 warning, 52 errors in 74.14s` — 실패 집합을 기준선 fail-set.txt와 정렬 후 diff → **56줄 완전 동일**(0 추가·0 감소).
  - tests: `1374 passed, 1 skipped, 95 deselected, 1 xpassed in 130.56s` — 기준선 1,374와 동일.
  - vitest: `Test Files 1 failed | 142 passed (143)`, `Tests 1160 passed (1160)` — 통과 1,160 기준선과 동일. 실패 스위트 1개는 `e2e/preset-flow.spec.ts`(0 test) 수집 실패로 공통 규칙 2항의 기존 문제다.
  - tsc: `tsconfig.app.json` exit 0, `tsconfig.test.json` exit 0, 오류 출력 0바이트 — 기준선 오류 0과 동일.

## 미관측·한계

- 화면 표시(0.0이 프런트 숫자 경로로 나가는 것)는 서버 기동 금지 규칙으로 이 카드에서 미관측 — 병합 뒤 리더가 화면 확인.
- 재개 직후 케이스(VolumeSMA10 ≤ 0 + Volume > 0)는 운영 DB에 0건이라 라이브 데이터로는 미관측 — 픽스처 시험(평균제로 행)으로만 관측됨.
