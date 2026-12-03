# t52 — 신규 상장주 volume_ratio 결함 수정 (거래량 그 자체가 배수로 나옴)

브랜치 `WT-new-listing-volratio` (main 4a23a86 기반 워크트리
`/Users/byunjungwon/orca/workspaces/my_chart/t52`). SPEC 없는 카드 — 공통 규칙
`common-w8-nospec.md` 준수. GLM 작업자 세션에서 직접 구현(하위 에이전트 미사용).

## 결정: 필드 이름·사유 코드

- 필드 이름: `volume_ratio_missing_reason` (기존 `rs_missing_reason`·
  `stage_missing_reason`의 `<지표>_missing_reason` 명명과 같은 패턴)
- 사유 코드: `"insufficient_history"` (카드 예시는 `insufficient_volume_history`였으나,
  grep으로 기존 결측 사유 명명을 확인한 결과 `stage_missing_reason`이 같은 원인 —
  주봉 10주 이력 부족 — 에 이미 `insufficient_history` 단일 코드를 쓴다
  (`backend/schemas/stage.py` Literal). 어휘를 늘리지 않고 기존 코드를 재사용하기로
  정했다. 값 집합은 후속 확장을 위해 `Literal["insufficient_history"]`로 둔다.)
- 규칙: `VolumeSMA10`이 NULL 또는 0 이하 → `volume_ratio = null` + 사유.
  sector_advanced의 AC-SAG-028(NULL/0 → None)과 같은 규칙이고, 0 이하 조건은 카드
  결정문을 따른다. 양수 분모는 `vol / VolumeSMA10`(구 공식의 `max(...,1.0)` 안전
  분모 제거 — 정상 종목(≥1)은 값 불변).

## 기준선 (코드 수정 전 측정)

| 항목 | 결과 |
|---|---|
| `pytest tests -q` | 1374 passed, 1 skipped, 95 deselected — 실패 0 (리더 기준과 일치) |
| `pytest backend/tests -q` (내 새 시험 파일 제외 `--ignore`) | 4 failed, 788 passed, 52 errors — 56줄. 리더 목록
  `~/.moai/state/verify/9fda51a9-w6/t50-fail-set.txt`와 **한 줄 일치** (bubble ERROR 52 + minervini 등 FAIL 4) |
| `npm run test` (vitest 전체) | 1154 passed + 기존 수집 실패 1개(`e2e/preset-flow.spec.ts` — 공통 규칙 명시 기존 문제) |
| `tsc -p tsconfig.app.json` | 오류 0 |
| `tsc -p tsconfig.test.json` | 오류 0 (측정 시점에 내 미추적 신규 시험 파일 1건의 타입 오류만 별도 — 수정 후 0 확인) |

비고: `tests` 기준선 1회는 코드 수정과 겹쳐 실행될 수 있었으나(같은 값 1374 통과)
불확실성을 배제하려고 `backend/tests` 기준선은 stage_classifier.py를 원본으로
되돌린 상태에서 다시 측정했다(`git checkout --` 워크트리 파일 복원 → 측정 → 패치
재적용, 패치는 `.moai/state/verify/t52/classifier-edit.patch` 보관).

## 재현 — 고치기 전 관측 (`.moai/state/verify/t52/repro_before.out`)

VolumeSMA10=NULL인 픽스처(동원파츠·래블업 거래량 모사)에서:

```
신규상장: volume_ratio=1657078.0   ← 거래량 1,657,078주가 그대로 "1,657,078배"
신규상장2: volume_ratio=2423265.0
정상: volume_ratio=2.0
진입 후보에 들어간 신규 상장주: ['신규상장', '신규상장2']
```

원인(지시서 확인 일치): `stage_service.py` 459행·`stage_classifier.py` 84·342행이
`float(stock.get("VolumeSMA10", 0.0) or 0.0)`로 NULL을 0으로 접고
`vol / max(vol_sma, 1.0)`의 안전 분모 1.0이 분모를 만들어 배수 = 거래량 그 자체.
진입 후보 조건 4(`volume_ratio < 1.5` 탈락)를 신규 상장주가 거꾸로 통과해
`screen_stage2_entry` 결과에 들어감도 관측됐다.

## RED — 바람직한 동작을 단언한 새 시험 5건이 고치기 전 실패

`backend/tests/test_stage_volratio_null_t52.py` (신규 파일) —
`.moai/state/verify/t52/repro_red.out`: **5 failed** (null+사유·0 분모·후보 제외·
classify_stage None 2건 전부).

## 수정 내역

| 파일 | 변경 |
|---|---|
| `my_chart/analysis/stage_classifier.py` | `StageResult.volume_ratio: float \| None`; `classify_stage`(구 84행) — raw `VolumeSMA10`이 None·0 이하면 None, 양수면 `vol/raw`; `_screen_from_stocks`(구 342행) — 결측은 조건 4 미충족(continue). volume_ratio 계산만, 판정 규칙(스테이지 조건) 미변경(t56 대비) |
| `backend/services/stage_service.py` | all_stocks(구 458-476행) — 같은 규칙, `volume_ratio=None` + `volume_ratio_missing_reason="insufficient_history"`; stage2_candidates(구 421행) — `volume_ratio_missing_reason=None` 명시(후보는 결측이 없음) |
| `backend/schemas/stage.py` | `volume_ratio: float \| None`; `volume_ratio_missing_reason: Literal["insufficient_history"] \| None = None` 신설 |
| `frontend/src/types/stage.ts` | `volume_ratio: number \| null`; `volume_ratio_missing_reason?` 필드 신설 |
| `frontend/src/components/StockExplorer/StockTable.tsx` | (1) checklist `vol`: null → 미충족 (`c.volume_ratio != null && …`); (2) Vol배 td에 결측 사유 툴팁('–' 표시는 기존 MetricCell 결측 상태가 처리); (3) **병목 추가 발견·수정: Vol배 th에 onClick 배선이 없었다**(`SortKey`에 `volume_ratio`가 선언돼 있고 공용 정렬도 지원하지만 헤더 클릭이 없어 Vol배 정렬 자체가 도달 불가) — `onClick`+정렬 표시를 더했다. null 행은 기존 공용 규칙(REQ-NLS-010, null은 오름·내림 모두 맨 뒤)을 그대로 따른다 |
| 신규 시험 | 서버 5건(`backend/tests/test_stage_volratio_null_t52.py`), 프런트 부모 렌더 4건(`frontend/src/components/StockExplorer/__tests__/StockExplorer.volRatioNull.test.tsx` — StockExplorer 컨테이너를 렌더해 '–' 표시·양방향 정렬 맨 뒤·vol 체크 점 미충족·정상 행 불변을 관측) |

### 섹터 버블 타입 공유 확인 (카드 요구)

sector_advanced 응답을 쓰는 프런트 버블(`frontend/src/types/bubble.ts`의
`StockBubbleItem.volume_ratio`)은 stage 응답과 타입을 공유하지 않는 별도 인터페이스다.
버블용 백엔드(`sector_advanced.py` AC-SAG-028)는 이미 None을 내보내고, 프런트에서
`StockBubbleItem.volume_ratio`를 읽는 컴포넌트는 없다(grep 전수 확인). 이번 변경과
무관하므로 손대지 않았다.

## GREEN — 고친 뒤

- 서버 신규 5건: `5 passed`(`.moai/state/verify/t52/green_server.out`)
- 프런트 신규 4건: `4 passed`(`.moai/state/verify/t52/green_frontend.out`)

## 되돌림 RED (3건, 각각 한 줄 되돌려 관측 후 복원·diff 확인)

| 되돌린 줄 | 관측 |
|---|---|
| 서버 null 처리(`stage_service.py` all_stocks 분기 → 구 공식) | `test_volratio_null_all_stocks_null_with_reason` **FAILED** (`revert_red_server.out`) |
| 진입 후보 조건(`stage_classifier.py` 조건 4 → 결측 통과) | `test_volratio_null_excluded_from_entry_candidates` **FAILED** (`revert_red_entry.out`) |
| 프런트 정렬(null 맨뒤 규칙 1줄 제거) | "Vol배 열 정렬 오름·내림 어느 쪽에서도 null 행이 맨 뒤다" **FAILED** (`revert_red_sort.out`) |

## 허용된 기존 시험 수정 (카드 사전 허용 — 응답 키 집합 단언)

- `backend/tests/test_sector_explore_api.py` — BASE_KEYS 제외 집합에
  `volume_ratio_missing_reason` 추가(한 줄)
- `backend/tests/test_price_badges_api.py` — `PBG_STRIP_KEYS |= {…}` 한 줄 추가
- `backend/tests/test_value_leaders_api.py` — `TV_STRIP_KEYS |= {…}` 한 줄 추가
- `tests/fixtures/golden/minor-groups/default-keysets.json` —
  `stage2_candidates_item_keys`·`all_stocks_item_keys` 두 목록에
  `volume_ratio_missing_reason` 추가(정렬 위치 유지). 최초 전체 실행에서 이 골든
  불일치로 `test_ac_smg_008`이 실패해 갱신했고, `test_group_by_api.py` 단독 16건
  재통과를 확인한 뒤 전체를 다시 측정했다.

그 외 기존 시험은 수정하지 않았다.

## 운영 DB 읽기 전용 실측 (12-03 주봉, 서비스 함수 직접 호출·서버 기동 없음)

운영 DB `/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db`
(기준일 2026-12-03, 종목 2,537행). '고치기 전'은 파이썬 파일을 원본으로 되돌린
상태에서 측정(`all-py.patch` 보관 후 재적용, `git diff --stat` 복원 확인),
'고친 후'는 수정 상태에서 측정. 원출력: `opdb_before.out`·`opdb_after.out`.

**volume_ratio 상위 10 (all_stocks)**

| 순위 | 고치기 전(구 공식) | 배수 | 고친 후 | 배수 |
|---|---|---|---|---|
| 1 | 에이엘로봇 | 29,705,671 | 엠젠솔루션 | 8.25 |
| 2 | 영광와이케이엠씨 | 8,004,082 | 세림B&G | 7.86 |
| 3 | 인텔리빅스 | 2,522,885 | 케이씨티 | 7.78 |
| 4 | 영광 | 2,425,721 | 갤럭시아에스엠 | 7.72 |
| 5 | 래블업 | 2,423,265 | 애니플러스 | 6.60 |
| 6 | 동원파츠 | 1,657,078 | 티쓰리 | 6.47 |
| 7 | 엠젠솔루션 | 8.25 | 슈피겐코리아 | 6.23 |
| 8 | 세림B&G | 7.86 | 케이지에이 | 6.21 |
| 9 | 케이씨티 | 7.78 | 세명전기 | 5.97 |
| 10 | 갤럭시아에스엠 | 7.72 | 웹스 | 5.94 |

- 상위 6칸이 전부 분모 결측(거래량 그 자체)이던 것이 사라지고, 실제 최대 배수
  8.25배(엠젠솔루션)가 1위가 된다. 7위 이하는 전후 동일(정상 종목 불변).
  결측이 상위를 점거하던 6종목: 에이엘로봇·영광와이케이엠씨·인텔리빅스·영광·
  래블업·동원파츠.
- **null이 된 종목 수: 83건** — 원시 질의 분모 결측(NULL·0 이하) 83행과 정확히
  일치. 사유는 전부 `insufficient_history` (리더 조사의 83건과 일치).
- **진입 후보 수 변화: 없음 (21 → 21)** — 전체 이름 집합까지 완전 동일
  (`cand_before.txt`·`cand_after.txt` diff = 없음). 운영 데이터의 분모 결측
  83종목 중 SMA10·SMA40이 존재해 조건 4에 도달 가능한 종목은 77개지만, 이들 중
  진입 후보가 되는 종목은 없었다(다른 조건에서 이미 탈락). 픽스처 재현에서 관측된
  "조건 4 역류"는 분모만 결측이고 SMA·RS·CHG가 모두 충족될 때 발생하는 잠재 결함이며,
  코드 수정으로 그 경로가 막혔다(되돌림 RED로 실패 관측).

## 종료 후 회귀 비교

| 항목 | 기준선(수정 전) | 수정 후 | 판정 |
|---|---|---|---|
| `pytest tests -q` | 1374 passed, 실패 0 | 1374 passed, 실패 0 (141.38s) | 동일 ✓ |
| `pytest backend/tests -q` | 788 passed, 4 failed, 52 errors (56줄) | 793 passed(=788+신규5), 4 failed, 52 errors — 실패 집합 기준선과 한 줄 일치 (final-backend-tests.txt) | 실패 집합 동일 ✓ |
| 신규 시험 | — | 서버 5건 + 프런트 4건 전부 통과 | ✓ |
| `npm run test` | 1154 passed + 수집 실패 1개(기존) | 1158 passed(=1154+신규4) + 수집 실패 1개(동일) | ✓ |
| `tsc -p tsconfig.app.json` | 0 오류 | 0 오류 | ✓ |
| `tsc -p tsconfig.test.json` | 0 오류 | 0 오류 | ✓ |

backend/tests 최초 전체 실행에서 `test_ac_smg_008_default_stage_overview_keys_equal_golden`
1건이 골든 키 집합 불일치로 실패했다 — 새 사유 필드가 응답 키에 추가된 것을 골든
`tests/fixtures/golden/minor-groups/default-keysets.json`(`stage2_candidates_item_keys`·
`all_stocks_item_keys`)에 반영해 해소했고, `test_group_by_api.py` 단독 재실행 16건
통과를 확인한 뒤 전체를 다시 돌렸다. 이 골든 갱신도 응답 키 집합 단언 갱신(카드 사전
허용)이며 progress.md에 기록한다.

## 확인하지 못한 것 / 남은 것

- **화면 렌더는 서버 기동 금지 규칙으로 실제 브라우저에서 확인하지 않았다** — 공통
  규칙 §5(개발 서버 기동 금지)에 따라 StockExplorer 컨테이너를 Testing Library로
  렌더하는 시험으로 대체했다. 병합 뒤 리더의 화면 전수 확인이 남는다.
- 운영 DB 일봉(`daily_db_path`)을 넘기는 경로(거래대금·배지 계산)는 실측에서
  넘기지 않았다(주봉만). volume_ratio 계산은 일봉과 무관하다.
- `bubble.ts`의 `StockBubbleItem.volume_ratio: number`는 sector_advanced 응답의
  null(AC-SAG-028)과 타입이 어긋난 오래된 선언이지만, 이 필드를 읽는 컴포넌트가
  없고 stage 응답과 타입을 공유하지 않아 이번 범위 밖으로 두었다(카드는 "공유
  확인만"을 요구).
- 되돌림 RED 3건은 모두 관측했으나, 진입 후보 조건의 되돌림은 운영 DB가 아니라
  픽스처 DB에서 관측했다(운영 데이터로는 후보 변화가 없어 관측 불가 — 위 실측 참고).

## aside 공지용 — 응답 계약 변경 안내

`/api/stage/overview` 응답의 `StageStock.volume_ratio`가 **null을 가질 수 있게
되었다**(기존: 항상 숫자). 평균 거래량(10주선)이 없는 신규 상장주 등 83종목
(2026-12-03 기준)이 null이며, 대신 새 필드 `volume_ratio_missing_reason`이
`"insufficient_history"`(문자열)로 실린다(값이 있으면 null). 응답 소비처는
volume_ratio를 숫자로 가정하던 코드(null 처리 없는 연산·toFixed·정렬)를 null
가드로 고쳐야 한다. 진입 후보(stage2_candidates)는 여전히 항상 숫자를 가진다 —
결측 종목은 애초에 후보가 아니기 때문이다. 종목 표는 null을 '–'로 표시하고 Vol배
정렬에서 맨 뒤로 보낸다(이번 변경에 포함).
