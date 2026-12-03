# 카드 t44 진행 메모 — 시장·섹터·테마 표시 4건 (F22·F23·F25·I20)

브랜치: `WT-display-labels` (시작 main 5b3d4a9)
증거 파일: `.moai/state/verify/t44/` (git 무시 — baseline-vitest.txt, f22-*.txt, f23-*.txt, f25-*.txt, i20-*.txt)

## 2. 회귀 기준선 (코드 수정 전 측정)

- 프런트 전체: `npm run test` → **Test Files 1 failed | 124 passed (125), Tests 1080 passed (1080)**. 실패 1개 파일은 e2e/preset-flow.spec.ts 수집 실패(공통 규칙이 밝힌 기존 문제). 증거: `.moai/state/verify/t44/baseline-vitest.txt`
- tsc: `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` 오류 **0**, `-p tsconfig.test.json` 오류 **0** (둘 다 exit 0 직접 관측)
- 루트 `-p .`(files:[])와 `vitest --root`는 공통 규칙대로 쓰지 않았다.

## F22 — Breadth 상단 숫자를 현재 값으로

- 응답 조사: `breadth.kospi`(`backend/schemas/market.py` BreadthData)에는 **날짜 필드가 없다**. 서버 `compute_breadth`의 BreadthResult는 date를 갖지만 `_breadth_to_schema`가 스키마로 바꿀 때 버린다(서버 수정은 카드 범위 밖). 따라서 **응답 루트의 `w1_window_end`(일봉 t−5 창 마지막 거래일)를 기준일로 썼다** — 응답이 주는 날짜 필드 중 현재 값과 가장 가까운 것. 프런트 타입(`types/market.ts` MarketOverviewResponse.w1_window_end)에 이미 선언돼 있다. 카드 지시의 "없으면 무엇을 썼는지" 해당: breadth 전용 날짜 필드는 없음 → w1_window_end 대용.
- 재현 시험 먼저: `MarketOverviewBreadthCurrent.test.tsx` — 이력 마지막 점(40.5%)과 현재 값(65.5%)이 다른 응답으로 부모(MarketOverview)를 렌더. **RED 관측: 4 failed** (`.moai/state/verify/t44/f22-red.txt`) → 구현 후 **GREEN 4 passed + 기존 BreadthChart.test.tsx 10 passed** (f22-green.txt).
- 되돌림 RED: BreadthChart의 `shown = current ?? …`에서 current를 무시하는 한 줄로 되돌림 → **2 failed 관측** (f22-revert-red.txt; 기준일·툴팁 단언 2건은 되돌림과 무관해 통과) → 복원 후 GREEN 4 passed, `git diff`로 원상 확인.
- 설계: `current`·`basisDate`는 선택 prop이고 없으면 기존처럼 이력 마지막 점으로 대체 — 기존 BreadthChart 시험(현재 값 없는 경로)은 무수정 통과. MarketOverview가 `overview.breadth.kospi`·`overview.w1_window_end ?? null`을 넘긴다.

## F23 — 시장 판단 카드 라벨

- 시험 먼저: `MarketPhaseCardRegimeLabel.test.tsx` **RED 5 failed** (f23-red.txt) → 구현 후 **GREEN 5 passed, 기존 MarketPhaseCardRegime.test.tsx 7 + MarketPhaseCard.test.tsx 9 모두 무수정 통과(계 21)** (f23-green.txt).
- 구현: 지수 이름(`KOSPI`/`KOSDAQ`)을 `.regime-title` 제목으로, `분산일: N개`·`팔로스루: 날짜/없음`을 `.regime-line` 줄로 나눔. 분산일 날짜 목록(`distribution_dates`)은 화면 값으로 쓰지 않고 title 툴팁으로만 보인다. 국면 배지 옆 `.phase-basis-note` "KOSPI 기준" + 툴팁(국면은 KOSPI 주간 기준 판정 — market_service determine_cycle).
- 되돌림 RED: `팔로스루:` 라벨 한 줄 되돌림 → **2 failed 관측** (f23-revert-red.txt) → 복원 후 GREEN 11 passed.

## F25 — 섹터 순위 표 `RS 1M 방향` 이름

- 실제 계산 확인: `my_chart/analysis/weak_base.py` `collect_sector_rs_1m` — 격자 `dates[-1]`·`dates[-2]` 두 날짜의 `RS_1M_Rating` 중앙값 비교(진행 중인 주는 dates[-1]이 진행 주 대표 = 직전 금요일과 비교가 된다). 계산은 건드리지 않았다.
- 허용된 기존 시험 수정: `SectorRankingRs1m.test.tsx`의 열 이름 **단언 문자열 3곳만** 새 이름 `RS등급 변화(직전 주 대비)`로 고침(시험 서술·주석은 그대로). 먼저 단언만 고쳐 **RED 2 failed 관측** (f25-red.txt) → 컴포넌트 열 이름·머리글 툴팁·셀 툴팁을 의미대로 고친 뒤 **GREEN 4 passed** (f25-green.txt).
- 되돌림 RED: 열 이름 되돌림 → **2 failed 관측** (f25-revert-red.txt) → 복원 후 GREEN 4 passed.
- 방향 글자(상승/보합/하락) 표시는 유지. 결측 셀 툴팁 접두만 `RS 1개월 방향 결측` → `RS등급 변화 결측`으로 의미 정합(이유 문자열 단언은 그대로 통과).

## I20 — 테마 분석 수집 시각

- 구현: 순수 함수 4개를 ThemeAnalysis.tsx에 export(`toKstWall`·`formatKstClock`·`judgeMarketSession`·`kstDatePart`). 한국은 서머타임이 없어 KST=UTC+9 고정 오프셋 변환 — 브라우저 시간대와 무관. `/api/db/last-updated`의 `latest_data_date`를 이제 저장(`latestDataDate` 상태)해 수집일(한국 시간 날짜)과 비교, 다르면 `theme-date-mismatch` 경고(짧은 문구 `· 데이터 YYYY-MM-DD` + 툴팁에 양쪽 날짜).
- **표기 기준 변경 메모**: 수집 시각 표기를 기존 지역 시각 `formatLocalClock`(HH:mm)에서 한국 시간 고정 `formatKstClock`(MM-DD HH:mm)으로 바꿨다. 이유 — 장중 배지 판정과 표기 기준을 맞추는 것. 한국 사용자(TZ=Asia/Seoul)에게는 표시 결과가 같은 날짜·시각이고, 해외 브라우저에서도 배지와 표기가 어긋나지 않는다. 기존 `저장 HH:mm` 표기(savedDisplay)는 카드 지시 밖이라 그대로 뒀다.
- **공휴일 한계**: judgeMarketSession은 평일 09:00~15:30만 보므로 공휴일(평일이지만 휴장)은 `장중`으로 잘못 볼 수 있다. 카드 지시대로 공휴일을 다루지 않으며, 배지 툴팁에 "공휴일은 판정하지 않음"을 적었다. **15:30:59(초)는 분 단위 판정상 장중 쪽에 포함**된다.
- 시험: `ThemeCollectTime.test.tsx` 13건 — 판정 경계(08:59·09:00·15:30·15:31·주말·오프셋 표기 동치) 단위 시험 + 부모(ThemeAnalysis) 렌더로 표시 문구·장중 배지·경고·읽기 실패 시 무경고를 검증. 입력을 UTC 오프셋 명시 ISO로 만들어 기기 시간대 무관을 확인. **GREEN 13 passed** (i20-green.txt).
- 되돌림 RED: 표시를 기존 지역 시각(HH:mm)·배지 없음으로 되돌림 → **5 failed 관측** (i20-revert-red.txt; 신규 표시 4건 + 갱신된 ThemeFreshness 단언 1건) → 복원 후 **GREEN 42 passed**(ThemeCollectTime 13 + ThemeFreshness 15 + ThemeAnalysis 14).

## 기존 시험 영향 — 리더 결정 필요 (ask 보냄)

- `ThemeFreshness.test.tsx` AC-DFR-008 (a)(b)는 수집 시각 표시를 **기존 HH:mm 형식('11:39'·'12:00')으로 고정 단언**하는데, I20의 카드 지시(`MM-DD HH:mm` 표시)와 정확히 충돌해 **2 failed** 관측됐다 (i20-existing-impact.txt; 같은 파일 나머지 27건은 통과 — `저장 11:40`은 표기 변경 대상 밖).
- 공통 규칙 §4(미리 허용되지 않은 기존 시험 수정은 ask)에 따라 리더에게 ask. 제안: 두 단언 문자열만 새 형식으로 최소 갱신('12-02 11:39'·'12-02 12:00' — 같은 시점, 형식만 갱신, 강도 유지). F25의 사전 허용 전례와 같은 성격의 최소 수정이다.

## ask 결과 — 리더 승인 (msg_e1456352118c)

리더가 허용. 조건 3가지와 그 이행:

1. **같은 픽스처 시점·한국 시간 기준 날짜 확인** — (a) 픽스처 `collected_at = '2026-12-02T02:39:30+00:00'`(UTC)은 한국 시간으로 +9시간한 12-02 11:39:30 KST이고 표시·단언은 그 KST 결과('12-02 11:39'); (b) `'2026-12-02T03:00:00+00:00'`(UTC)은 12-02 12:00 KST. 두 픽스처 모두 UTC 오전 2~3시라 KST 변환(+9h)해도 같은 날짜(12-02) — 날짜 부분은 `formatKstClock`의 KST 변환(UTC+9 가산) 결과값이며 코드는 `toKstWall` 후 UTC 게터로 KST 구성요소를 읽는다. 단언 값은 픽스처와 같은 시점을 가리킨다.
2. **수정 전후 diff (두 줄)**:
   ```
   -    expect(screen.getByText('11:39')).toBeTruthy()          // 수집 시각(지역)
   +    expect(screen.getByText('12-02 11:39')).toBeTruthy()   // 수집 시각(한국 시간, I20)
   -    expect(screen.getByText('12:00')).toBeTruthy()  // KST 12:00
   +    expect(screen.getByText('12-02 12:00')).toBeTruthy()  // KST 12-02 12:00 (I20)
   ```
   이 2줄 외 ThemeFreshness.test.tsx의 나머지는 무수정(시험 이름·다른 단언 포함). 수정 후 `TZ=Asia/Seoul` 실행으로 해당 파일 **15 passed** 전부 통과.
3. **그 밖의 기존 시험 깨짐 여부** — 없음. 종료 후 전체 회귀에서 기준선과 비교(아래).

## 종료 후 회귀 (기준선과 같은 명령)

- `npm run test` → **Test Files 1 failed | 127 passed (128), Tests 1102 passed (1102)**. 실패 1개 파일은 기준선과 **동일한** e2e/preset-flow.spec.ts 수집 실패(기존 문제)다. 통과 수 기준선 1080 → 1102(+22: F22 4 + F23 5 + I20 13), 신규 실패 0. 증거: `.moai/state/verify/t44/final-vitest.txt`
- tsc: `-p tsconfig.app.json` 오류 **0**, `-p tsconfig.test.json` 오류 **0** (exit 0 직접 관측 — 기준선과 동일)
- 커밋: F22·F23 `ade1527`, F25 `ba95d8e`, I20 + progress.md (아래)

## 범위 확인

- 수정 파일: MarketOverview 3(BreadthChart·MarketOverview·MarketPhaseCard) + 신규 시험 3 + SectorRankingTable + SectorRankingRs1m.test + ThemeAnalysis + ThemeFreshness.test(리더 승인 2줄) + global.css(끝 추가만, t43 블록 미변경). 서버 코드·응답 모양 변경 없음.
- CHANGELOG·.claude/settings.json·세션 메모 미건드림. push·병합 없음(리더 몫).

## 검증 명령 재현 방법

```sh
cd /Users/byunjungwon/orca/workspaces/my_chart/t44/frontend
npx vitest run src/components/MarketOverview/__tests__/MarketOverviewBreadthCurrent.test.tsx \
  src/components/MarketOverview/__tests__/MarketPhaseCardRegimeLabel.test.tsx \
  src/components/SectorAnalysis/__tests__/SectorRankingRs1m.test.tsx \
  src/components/ThemeAnalysis/__tests__/ThemeCollectTime.test.tsx
TZ=Asia/Seoul npx vitest run src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx
./node_modules/.bin/tsc --noEmit -p tsconfig.app.json
./node_modules/.bin/tsc --noEmit -p tsconfig.test.json
```
