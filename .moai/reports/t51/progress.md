# t51 — Sector Analysis 단위 전환 중 다른 단위의 표가 보이지 않게 한다

- 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t51` (브랜치 `WT-minor-toggle-loading`, main `4a23a86`에서 시작)
- SPEC 없음 — 카드 지시서와 공통 규칙(`common-w8-nospec.md`) 기준으로 직접 구현.

## 구현 방식 결정 — 화면에서 비교 (컨텍스트 게이트 아님)

`sectorRanking`의 응답 단위(`sectorRanking?.group_by ?? 'major'`)와 현재 `groupBy`가 다르면
`SectorAnalysis` 화면에서 순위 표(`SectorRankingTable`)를 로딩 표시로 바꾼다(삼항 조건).
반대 방향(중분류 → 대분류)도 같은 규칙. 조회 실패 시 표는 로딩 표시에 머물고
DataStatusBar의 기존 오류 경로(stale-banner / load-error-banner + [다시 시도])가 그대로 보인다 —
잘못된 단위의 표가 되돌아오지 않는다.

**화면 비교를 선택한 이유 (grep 근거):** `sectorRanking`을 SectorAnalysis 밖에서도 같이 소비한다
(`frontend/src` 전체 grep, 시험 제외).
- `ContextBar.tsx:47` — 강/약 섹터 2+2 표시
- `MarketOverview.tsx:106,109,121` — MiniHeatmap·WeeklyHighlights
- `AppContent.tsx:71,172` → `ChartGrid.tsx:590` — SectorStrip 칩
컨텍스트(MarketContext)에서 단위 불일치 데이터를 걸면 이 세 화면까지 전환 중 공백이 생겨
카드 범위(표 1개)를 넘는다. 화면에서만 비교하면 다른 화면은 바이트 단위로 동일하게 유지된다.
또한 상세 패널은 질의 키가 `{sector, groupBy}`라 단위 전환 시 스스로 재조회하므로(AC-SMG-025
시험 존재) 가릴 필요가 없고, 제외 목록은 표 하단 영역이라 표를 가리면 함께 가려진다.
표만 가리는 것은 카드 원문("표에 쓰지 않고")의 범위이기도 하다.

## 로딩 표시

- 문구: `단위 전환 중 — 섹터 데이터 로딩 중...`
- 마크업: `<div class="sector-table-unit-loading" data-testid="sector-table-unit-loading">`
- 스타일: `global.css`에 bump-loading과 같은 계열(가운데 정렬, `--text-muted`, 13px, min-height 200px).

## 재현 시험 (고치기 전 RED)

`frontend/src/components/SectorAnalysis/__tests__/SectorAnalysis.unitTransition.test.tsx` (신규 2건)
- 실제 `AnalysisParamsProvider > DataLoadProvider > MarketProvider` 아래에서 `SectorAnalysis`를 렌더하고
  `fetchSectorRanking` 모의를 deferred 프로미스로 지연시켰다(자식 표에 값을 직접 넣지 않음).
  응답 단위 표지는 실제 서버 계약대로 — major 응답에는 `group_by` 키가 없고 minor에만 붙인다.
- 시험 1(대분류 → 중분류): 대분류 표 관측 뒤 중분류 클릭, 응답 지연 중 `대분류조선` 부재 +
  로딩 표시 존재 단언, 응답 도착 후 `중분류조선` 관측.
- 시험 2(중분류 → 대분류): 반대 방향 동일. major 재조회는 2인자 호출 단언 포함.

```
$ ./node_modules/.bin/vitest run src/components/SectorAnalysis/__tests__/SectorAnalysis.unitTransition.test.tsx
FAIL … > 대분류 → 중분류: …
AssertionError: expected <td style="text-align: left;">…(1)</td> to be null   ← 대분류조선 행이 남음
FAIL … > 중분류 → 대분류: …
AssertionError: expected <td style="text-align: left;">…(1)</td> to be null   ← 중분류조선 행이 남음
 Test Files  1 failed (1)   Tests  2 failed (2)
```
전문: `.moai/state/verify/t51/repro-red-before-fix.txt`

## 수정 후 GREEN

```
 Test Files  1 passed (1)   Tests  2 passed (2)
```
전문: `.moai/state/verify/t51/repro-green-after-fix.txt`

## 되돌림 RED (최종 코드 기준)

`unitMismatch = responseGroupBy !== groupBy` 한 줄을 `false`로 되돌림:

```
 Test Files  1 failed (1)   Tests  2 failed (2)   ← 두 시험 모두 이전 단위 행 잔존으로 실패
```
전문: `.moai/state/verify/t51/reversion-red-final.txt`. 복원 후 `grep -c "되돌림 RED 관측용" src/.../SectorAnalysis.tsx` → 0, 신규 시험 2/2 재통과.
(참고: 구조를 표 한정 삼항으로 확정하기 전 블록 게이트 버전 기준 관측도
`.moai/state/verify/t51/reversion-red.txt`에 남아 있다.)

## 회귀 기준선 대비 (공통 규칙 2)

| 항목 | 기준선(고치기 전, 워크트리 실측) | 종료 후 |
|---|---|---|
| vitest 전체 | 1,154 통과 (1,154), 파일 수집 실패 1 (`e2e/preset-flow.spec.ts` — 기존 문제) | **1,156 통과 (1,156)**, 수집 실패 1 (동일 파일) |
| tsc `-p tsconfig.app.json` | 오류 0 | 오류 0 |
| tsc `-p tsconfig.test.json` | 오류 0 | 오류 0 |

- 증가분 = 신규 시험 2건뿐. 기존 실패 집합 변화 없음.
- 중간 과정에서 기록된 디렉터리 단위 실행: `.moai/state/verify/t51/sector-dir-run.txt`(게이트 초안으로
  기존 2건 실패 관측) / `sector-dir-run-after-fix.txt`(38파일 327건 전부 통과).
- tsc test에서 잡힌 신규 시험 파일의 미사용 import(`ReactElement`) 1건은 같은 세션에서 제거해 0으로 회귀.

## 기존 시험 수정

**없음.** 초안(표+상세 패널까지 가리는 블록 게이트)에서는 AC-SMG-025의 major 되돌림 구간과
M7 회귀 게이트 R1 부재 스캔(원시 1건 고정)이 걸렸으나, (1) 게이트를 순위 표로 한정하고
(2) 신규 시험에서 카드가 요구하지 않는 '로딩 소멸' 부재 단언 2줄을 빼면서 두 건 모두
무수정으로 해소됐다. 단언을 뺀 이유: 게이트는 삼항 조건이라 새 표 관측이 곧 로딩 자리
소멸 관측이고, M7 AC-SUX-056-R1이 로딩 부재 단언 추가를 전수 스캔해 핀(1건) 갱신을 요구하기 때문.

## 확인하지 못한 것 / 남은 것

- 실제 브라우저 화면 확인은 하지 않았다(공통 규칙 5 — dev 서버 금지). 병합 뒤 리더 확인 대상.
- 재현 시험의 행 데이터는 모의 3행이다(실제 29줄 대분류 실데이터로는 검증하지 못함 —
  게이트는 행 수와 무관하게 응답 단위 표지만 비교한다).
- MarketOverview의 MiniHeatmap·WeeklyHighlights와 ContextBar도 전환 중 짧게 이전 단위
  이름을 보이는 동작은 그대로다 — 카드 범위 밖(다른 화면 영향 금지)이라 손대지 않았다.
