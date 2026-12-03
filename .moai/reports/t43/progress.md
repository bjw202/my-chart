# t43 — Chart Grid 버그·비교 표 (F20·F21·I18) 진행 기록

- 워크트리: `/Users/byunjungwon/orca/workspaces/my_chart/t43` (브랜치 `WT-chartgrid-fixes`, main b1ebe89에서 시작)
- 근거: aside 리뷰 계획 문서 §1(`/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/reports/aside-review-2026-12-03-plan.md`)
- SPEC 없음 — `/moai plan|run|sync` 미실행, 카드 지시대로 직접 구현

## 1. 회귀 기준선 (코드 변경 전, 2026-12-03)

명령: `npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t43/frontend run test`

```
 Test Files  1 failed | 124 passed (125)
      Tests  1072 passed (1072)
```

- 실패 1개는 수집 실패(`e2e/preset-flow.spec.ts` — Playwright describe 수집 오류)로 공통 규칙 §2가 인정한 기존 문제. 시험 자체 실패 0건.
- tsc: `./node_modules/.bin/tsc --noEmit -p tsconfig.app.json` → 오류 0 (exit 0), `-p tsconfig.test.json` → 오류 0 (exit 0).
- 전체 출력 끝부분: `.moai/state/verify/t43/baseline-vitest.txt`, tsc는 `baseline-tsc-app.txt`·`baseline-tsc-test.txt`.

## 2. F20 — 드롭다운으로 고른 섹터를 띠·필터·비교가 따르게 한다

### 재현 시험 RED (고치기 전)

재현 픽스처: 공통 FIXTURE(반도체 5·로봇 3·조선 2)를 2×2(4칸)로 봄 — 1쪽이 `[장비C(반도체 끝), 로봇1, 로봇2, 로봇3]`로 섹터 A 끝과 섹터 B 시작이 같은 쪽에 걸린다. 드롭다운에서 로봇을 고른 뒤 첫 칩·첫 "이 섹터만 보기"·비교 대상을 단언.

명령: `vitest run src/__tests__/SectorExploreApp.test.tsx -t "F20"` (고치기 전)

```
AssertionError: expected 'sector-strip-chip-반도체' to be 'sector-strip-chip-로봇'
 Tests  2 failed | 24 skipped (26)
```

→ 기계를 골라도 첫 칩·첫 "이 섹터만 보기"·비교가 반도체(첫 칸 섹터)를 따르던 버그가 그대로 재현됨.

### 구현 (ChartGrid.tsx·SectorStrip.tsx·global.css)

- `jumpedSector` 상태 + `jumpedSectorPageRef`(착지 쪽) 추가. `handleSectorJump`가 섹터와 착지 쪽을 기록한다.
- 지우기 규칙: 현재 쪽이 착지 쪽과 달라지면(이전/다음 페이지·필터 리셋·검색 주입 이동·격자 전환 등 — 전부 쪽 이동으로 귀결) 기억을 지운다.
- `pageChips`: 기억 섹터 칩이 이 쪽에 있으면 맨 앞으로 옮기고, 나머지는 첫 출현 순서 유지.
- `compareSector`: 기억 섹터가 이 쪽 칩에 있으면 그 섹터를, 아니면 기존대로 첫 칸 섹터.
- SectorStrip에 `focusSector` prop 추가 — 같은 칩에 `sector-explore-chip--focus` 클래스(강조 CSS는 global.css 끝 덧붙이기).
- 드롭다운 이동의 페이지 계산(`jumpPageOf`)은 바꾸지 않았다 — 카드 지시가 "바꾸지 않아도 된다"고 했고, 기억 방식만으로 세 증상이 모두 해소되기 때문.

### GREEN과 되돌림 RED

- GREEN: `vitest run src/__tests__/SectorExploreApp.test.tsx` → `Tests 26 passed (26)` — 새 F20 시험 2건 포함, 기존 AC-SEX-002 칩 순서 시험(다음 페이지 이동 뒤 반도체가 먼저)도 기억 지우기 덕에 그대로 통과.
- 되돌림 RED: `setJumpedSector(sector)` 한 줄을 `setJumpedSector(null)`로 되돌림 → `Tests 2 failed` (첫 칩 단언 실패) → 복원. `git diff`로 원래 줄 복원 확인.

## 3. F21 — 셀 머리글 잘림

### 방식 선택과 이유

**선택: 배지를 둘째 줄로 내린다** (마크업 두 줄화 — 위 줄 `chart-cell-title`에 종목명·섹터, 아래 줄 `chart-cell-badges`에 코드·등락·RS·Stage·가격구조 배지·시가총액).

이유:
1. "좁을 때 종목코드·시가총액부터 숨기는" 방식은 컨테이너 폭에 따른 조건부 숨김이 필요한데, 이는 container query/browser-only 튜닝이라 vitest로 어느 폭에서 뭐가 숨겨지는지 판정할 수 없다. 두 줄화는 마크업 구조 자체가 판정 대상이라 시험 가능하다(카드 지시도 "마크업 구조를 시험할 수 있으면 시험하라"고 안내).
2. 두 줄화는 배지 개수와 무관하게 모든 격자(2×2 포함)에서 종목명·섹터가 항상 읽힌다는 보장이 생긴다. 숨김 방식은 배지가 많으면 여전히 첫 줄이 꽉 찬다.
3. 배지가 아래 줄의 마지막에 배치돼 `overflow: hidden`에 의해 시가총액부터(끝쪽부터) 가려진다 — "좁을 때 시가총액부터 숨긴다"는 취지도 함께 충족.
4. 요소·버튼은 하나도 빼지 않았다(버튼 6개·기존 배지 전부 유지).

CSS는 공유 파일 추가 전용 규칙에 따라 global.css **끝에 덧붙여** 기존 규칙을 덮어썼다(19줄 추가·0삭제 — `.chart-cell-info`를 세로 flex로, 이름은 `flex-shrink: 0`, 섹터는 남은 폭 전부 사용).

### 마크업 시험과 화면 판정 한계

- 마크업 구조 시험(추가): `.chart-cell-title .chart-cell-name/.chart-cell-group`이 있고, `.chart-cell-badges`는 별도 요소로 이름을 갖지 않는 것을 단언.
- 되돌림 RED: `chart-cell-title` 클래스명을 임시 변경 → `Tests 1 failed`(querySelector 실패) → 복원, `git diff`로 복원 확인. GREEN: `Tests 1 passed`.
- **CSS 시각 판정은 vitest로 불가하다** — 잘림이 실제로 사라졌는지는 병합 뒤 리더가 2×2·3×3에서 화면으로 판정할 것(jsdom은 CSS를 적용하지 않음).

## 4. I18 — 비교 보기 표 열 3개·정렬·pt·code 키

### 구현과 시험

- SectorComparePanel: 열 3개 추가 — `5일 대금(억)`(avg_tv_5d, toFixed(1)), `대금 비중(%)`(tv_share_in_group, toFixed(1)+%), `50일 이격(%)`(overheat.from_sma50_pct, toFixed(1)+%). 결측은 `—` + td title 사유 툴팁(StockTable의 TV_REASON_TITLE과 같은 문구 지도 — 그쪽이 export하지 않아 같은 문구를 둔다).
- 머리글 클릭 정렬: 없음 → 오름(▲·aria-sort=ascending) → 내림(▼·descending) → 없음 순환. 결측(null)은 방향과 무관하게 맨 끝. 이름 열은 ko locale 비교.
- RS 변화: `+20pt` / `-20pt` (등급 점수 차 — 머리글 툴팁 정의에도 pt 명시 추가).
- 묶음 키: 종목명 → `code` (ChartGrid의 compareMap 키와 행 key 모두).
- 부모 렌더 시험(추가): ChartGrid를 실렌더해 새 열이 실제 값(12.3 / 45.0% / 81.8%)으로 나오는지, 결측 3상태(사유 코드 툴팁·키 자체 없음)가 `—`로 나오는지 단언. 정렬 시험(RS 변화 오름/내림·5일 대금 오름·▲▼·aria-sort), 동명 종목 2행 분리 시험.

RED (구현 전, `vitest run src/__tests__/SectorExploreApp.test.tsx -t "I18"`):

```
 Tests  4 failed | 26 skipped (30)
```

- 동명 종목 시험은 기존 이름 키에서 두 행이 모두 D00002 값(`-2%`, `-60`)으로 뒤섞이는 것까지 관측 — code 키 변경이 exactly 그 지점을 고친다.

되돌림 RED 3건 (각 한 줄 되돌림 → 새 시험 실패 관측 → 복원):
1. `compareMap.get(stock.code)` → `get(stock.name)` → 동명 종목 시험 `1 failed` → 복원.
2. 정렬 내림 전환 줄 제거(항상 asc) → 정렬 시험 `1 failed` → 복원.
3. `fromSma50Pct` 매핑을 `null`로 되돌림 → 새 열 값 시험 `1 failed` → 복원.
- 모든 복원 뒤 소스 내 임시 주석 0건 확인(`grep 되돌림` 0).

### 기존 시험 수정 (허용 범위)

- AC-SEX-010(비교 표 열 목록·셀 값 단언)만 허용 범위대로 최소 수정: 머리글 6개 → 9개(새 열 3개 뒤에 덧붙임), RS 변화 값에 pt, 새 열 결측 `—` 반영. 나머지 기존 시험은 수정하지 않았다.

## 5. 종료 회귀 비교

명령: `npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t43/frontend run test` (전체)

```
 Test Files  1 failed | 124 passed (125)
      Tests  1078 passed (1078)
```

- 기준선 1072 통과 → 종료 1078 통과(+6: F20 2건·F21 1건·I18 3건). 실패 집합 동일(수집 실패 `e2e/preset-flow.spec.ts` 1개뿐, 기존 문제).
- 타입 보강 1건: 비교 map 값 타입에 `code` 반영(`Omit<SectorCompareRow, 'name' | 'code'>`). 이후 tsc 재실행 + 영향 시험 133건 재통과.
- tsc 최종: `-p tsconfig.app.json` 오류 0, `-p tsconfig.test.json` 오류 0 (`final-tsc-app2.txt`·`final-tsc-test2.txt`).
- 중간 과정 파일: `final-vitest.txt`(타입 보강 전 전체 실행 — 1078 동일), `final-tsc-app.txt`·`final-tsc-test.txt`(타입 오류 1건을 잡아낸 실행).
- 공유 파일 규칙: `frontend/src/styles/global.css` 19줄 추가·0삭제(파일 끝 덧붙이기만), `frontend/src/types/stage.ts` 미변경, backend·StockTable.tsx 미변경 (`git diff --numstat main` 확인).
- 범위 외 파일 변경 없음 — 변경 파일 6개: ChartGrid.tsx·ChartCell.tsx·SectorStrip.tsx·SectorComparePanel.tsx·global.css·SectorExploreApp.test.tsx.

## 6. 확인하지 못한 것

- **F21의 시각 판정(CSS)** — jsdom은 CSS를 적용하지 않아 "잘림이 사라졌는지"는 시험할 수 없었다. 병합 뒤 리더가 2×2·3×3 화면에서 판정할 것. 마크업 구조(두 줄 분리)만 시험으로 관측했다.
- **F20 강조 칩의 대비** — `sector-explore-chip--focus`의 파란 배경/테두리가 실제 화면에서 충분히 눈에 띄는지도 화면 판정 몫이다.
- **운영 DB 조회 미실시** — 이 카드는 계산을 바꾸지 않았다(표시·정렬·키만). 공통 규칙 §3의 "계산을 바꾸면 운영 DB 조회" 조건이 발동하지 않아 조회하지 않았다.
- **정렬 상태의 접근성 속성 일부** — `aria-sort`와 ▲/▼ 글자만 두었다. 스크린리더 외 보조기기 검증은 하지 못했다.
- **e2e(브라우저) 검증 미실시** — 공통 규칙 §5(개발 서버 기동 금지)에 따라 브라우저 플로우는 리더 병합 뒤 확인 몫이다.

